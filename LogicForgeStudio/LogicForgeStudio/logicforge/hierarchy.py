"""CircuitVerse legacy multi-scope SubCircuit support.

Builds a single flat combinational network for verification and preserves the
scope/instance interfaces for optional hierarchical Xschem views. The CV legacy
format stores an instance target id plus inputNodes/outputNodes indexes.
"""
import copy, json
from pathlib import Path
from .circuit import CircuitError, KINDS, normalize


def ref_id(inst,by_id=None):
    cd=inst.get('customData') or {}
    p=cd.get('constructorParamaters') or cd.get('constructorParameters') or []
    candidates=[cd.get('id'),inst.get('id')]
    candidates += [x.get('id') for x in p if isinstance(x,dict)]
    candidates += [x for x in p if isinstance(x,(str,int))]
    for candidate in candidates:
        if candidate is not None and (by_id is None or str(candidate) in by_id):return str(candidate)
    raise CircuitError('SubCircuit missing target scope id')


def ports(scope,tag):
    ports=scope.get(tag,[])
    pins=[]
    for obj in ports:
        nodes=obj.get('customData',{}).get('nodes',{})
        key='output1' if tag=='Input' else 'inp1'
        if key not in nodes:raise CircuitError(f'SubCircuit {scope.get("name")} {tag} missing node')
        pins.append((normalize(obj.get('label','')),nodes[key]))
    if any(not n for n,i in pins) or len({n for n,i in pins})!=len(pins):
        raise CircuitError(f'SubCircuit {scope.get("name")} requires unique named {tag} pins')
    return pins


def child_instances(scope,by_id):
    result=[]
    for j,obj in enumerate(scope.get('SubCircuit',[])):
        ident=ref_id(obj,by_id)
        if ident not in by_id:raise CircuitError(f'SubCircuit references absent scope {ident}')
        cd=obj.get('customData') or {}
        ns=cd.get('nodes') or {}
        ins=ns.get('inputNodes')
        outs=ns.get('outputNodes')
        if ins is None or outs is None:
            # legacy serialized customData has inputNodes/outputNodes at top level
            ins=cd.get('inputNodes',ins);outs=cd.get('outputNodes',outs)
        if not isinstance(ins,list) or not isinstance(outs,list):
            raise CircuitError('SubCircuit must declare customData.nodes.inputNodes/outputNodes')
        child=by_id[ident]
        if len(ins)!=len(ports(child,'Input')) or len(outs)!=len(ports(child,'Output')):
            raise CircuitError(f'SubCircuit {ident} port count does not match its scope')
        result.append({'index':j,'id':ident,'inputs':ins,'outputs':outs,
                       'input_names':[n for n,_ in ports(child,'Input')],
                       'output_names':[n for n,_ in ports(child,'Output')]})
    return result


def select_top_scope(scopes, project):
    """Choose the main design, not merely the last scope opened in the editor."""
    by_id={str(s.get('id',i)):s for i,s in enumerate(scopes)}
    explicit=[ident for ident,s in by_id.items() if s.get('verilogMetadata',{}).get('isMainCircuit') is True]
    if len(explicit)==1:return explicit[0]
    referenced=set()
    for scope in scopes:
        for inst in scope.get('SubCircuit',[]):
            referenced.add(ref_id(inst))
    roots=[ident for ident in by_id if ident not in referenced]
    focused=str(project.get('focussedCircuit') or '')
    if len(roots)==1:return roots[0]
    if focused in roots:return focused
    if roots:return roots[0]
    if focused in by_id:return focused
    return next(iter(by_id))


def prepare_project(path):
    """Return (flattened project, scope manifest). Strictly reject recursive scopes."""
    data=json.loads(Path(path).read_text())
    scopes=data.get('scopes',[])
    if not isinstance(scopes,list) or not scopes:raise CircuitError('No CircuitVerse scopes found')
    by_id={str(s.get('id',i)):s for i,s in enumerate(scopes)}
    if len(by_id)!=len(scopes):raise CircuitError('Duplicate CircuitVerse scope id')
    referenced={ref_id(inst,by_id) for scope in scopes for inst in scope.get('SubCircuit',[])}
    roots=set(by_id)-referenced
    # When a project has exactly one root, that root is the main design, even
    # if the user happened to be editing a child scope when saving.
    main=next(iter(roots)) if len(roots)==1 else str(data.get('focussedCircuit') or scopes[0].get('id',0))
    if main not in by_id:main=str(scopes[0].get('id',0))
    manifest={'main':main,'scopes':{},'instances':[]}
    allnodes=[]; primitive={kind:[] for kind in KINDS}
    topinputs=[];topoutputs=[]
    # Translate scopes to one global gate network with wired subcircuit boundaries.
    def expand(ident,ancestors,retain_ports=False):
        if ident in ancestors:raise CircuitError('Recursive CircuitVerse SubCircuit hierarchy detected: '+' -> '.join(ancestors+(ident,)))
        scope=by_id[ident]
        nodes=scope.get('allNodes',[])
        if not nodes:raise CircuitError(f'Empty or unsupported scope {ident}')
        if any(n.get('bitWidth',1)!=1 for n in nodes):raise CircuitError('Hierarchical buses must be flattened into individual 1-bit pins')
        base=len(allnodes)
        for i,node in enumerate(nodes):
            n=copy.deepcopy(node)
            n['connections']=[base+j for j in n.get('connections',[])]
            allnodes.append(n)
        for kind in KINDS:
            for original in scope.get(kind,[]):
                obj=copy.deepcopy(original)
                ns=obj['customData']['nodes']
                for key,val in list(ns.items()):
                    if isinstance(val,int):ns[key]=val+base
                    elif isinstance(val,list) and all(isinstance(x,int) for x in val):ns[key]=[base+x for x in val]
                primitive[kind].append(obj)
        current_instances=[]
        for inst in child_instances(scope,by_id):
            child_inputs,child_outputs=expand(inst['id'],ancestors+(ident,))
            for p,c in zip(inst['inputs'],child_inputs):
                allnodes[base+p].setdefault('connections',[]).append(c)
                allnodes[c].setdefault('connections',[]).append(base+p)
            for p,c in zip(inst['outputs'],child_outputs):
                allnodes[base+p].setdefault('connections',[]).append(c)
                allnodes[c].setdefault('connections',[]).append(base+p)
            current_instances.append(inst)
        manifest['scopes'][ident]={'name':scope.get('name',ident),'inputs':[n for n,i in ports(scope,'Input')],
             'outputs':[n for n,i in ports(scope,'Output')], 'children':current_instances,
             'primitive_gates':sum(len(scope.get(k,[])) for k in KINDS)}
        manifest['instances'].extend([{'parent':ident,'child':inst['id']} for inst in current_instances])
        if retain_ports:
            for tag,src in (('Input',topinputs),('Output',topoutputs)):
                for orig in scope.get(tag,[]):
                    obj=copy.deepcopy(orig)
                    ns=obj['customData']['nodes']
                    key='output1' if tag=='Input' else 'inp1'
                    ns[key]=base+ns[key]
                    src.append(obj)
        return [base+i for n,i in ports(scope,'Input')],[base+i for n,i in ports(scope,'Output')]
    expand(main,(),True)
    flat={'name':data.get('name','CircuitVerse'), 'scopes':[{'name':by_id[main].get('name','main'),'allNodes':allnodes,
          'Input':topinputs,'Output':topoutputs,**primitive}]}
    return flat,manifest


def scope_as_faux_project(scope,children):
    """Replace child port drivers with named temporary primary pins for drawing."""
    s=copy.deepcopy(scope)
    s.pop('SubCircuit',None)
    for inst in children:
        prefix=f'child_{inst["index"]}'
        for i,net in enumerate(inst['outputs']):
            s.setdefault('Input',[]).append({'label':f'{prefix}_out_{i}',
                'customData':{'nodes':{'output1':net}}})
        for i,net in enumerate(inst['inputs']):
            s.setdefault('Output',[]).append({'label':f'{prefix}_in_{i}',
                'customData':{'nodes':{'inp1':net}}})
    return {'name':s.get('name','scope'),'scopes':[s]}

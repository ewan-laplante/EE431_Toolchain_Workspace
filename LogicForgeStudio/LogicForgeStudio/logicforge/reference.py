"""Configurable, explicitly independent reference oracles and vector generation."""
from __future__ import annotations
import ast, csv, itertools, json, math, random, re, shutil, subprocess, tempfile
from pathlib import Path
from .circuit import CircuitError, choose_buses, decode_inputs, encode_outputs


SAFE_OPS = {
    ast.Add: lambda a,b:a+b, ast.Sub: lambda a,b:a-b, ast.Mult:lambda a,b:a*b,
    ast.FloorDiv:lambda a,b:a//b, ast.Mod:lambda a,b:a%b,
    ast.BitAnd:lambda a,b:a&b, ast.BitOr:lambda a,b:a|b, ast.BitXor:lambda a,b:a^b,
    ast.LShift:lambda a,b:a<<b, ast.RShift:lambda a,b:a>>b,
    ast.Eq:lambda a,b:int(a==b), ast.NotEq:lambda a,b:int(a!=b),
    ast.Lt:lambda a,b:int(a<b), ast.LtE:lambda a,b:int(a<=b),
    ast.Gt:lambda a,b:int(a>b), ast.GtE:lambda a,b:int(a>=b),
}
SAFE_UNARY = {ast.Invert:lambda a:~a, ast.USub:lambda a:-a,
              ast.UAdd:lambda a:a, ast.Not:lambda a:int(not a)}


def safe_expr(expression: str, variables: dict[str,int]):
    """Small bounded integer expression language; no eval(), calls, or attributes."""
    if len(expression)>512:
        raise CircuitError('Reference expression too long')
    root=ast.parse(expression,mode='eval')
    count=0
    def walk(n):
        nonlocal count
        count+=1
        if count>150:raise CircuitError('Expression AST too large')
        if isinstance(n,ast.Constant) and type(n.value) is int and abs(n.value)<2**128:
            return n.value
        if isinstance(n,ast.Name):
            if n.id not in variables:raise CircuitError(f'Unknown reference variable {n.id!r}')
            return int(variables[n.id])
        if isinstance(n,ast.BinOp) and type(n.op) in SAFE_OPS:
            a,b=walk(n.left),walk(n.right)
            if type(n.op) in (ast.LShift,ast.RShift) and not 0<=b<=256:
                raise CircuitError('Shift must be between 0 and 256')
            if type(n.op) in (ast.FloorDiv,ast.Mod) and b==0:
                raise CircuitError('Division/modulo by zero')
            val=SAFE_OPS[type(n.op)](a,b)
        elif isinstance(n,ast.UnaryOp) and type(n.op) in SAFE_UNARY:
            val=SAFE_UNARY[type(n.op)](walk(n.operand))
        elif isinstance(n,ast.Compare) and len(n.ops)==1 and type(n.ops[0]) in SAFE_OPS:
            val=SAFE_OPS[type(n.ops[0])](walk(n.left),walk(n.comparators[0]))
        elif isinstance(n,ast.IfExp):
            val=walk(n.body if walk(n.test) else n.orelse)
        elif isinstance(n,ast.BoolOp) and isinstance(n.op,(ast.And,ast.Or)):
            vals=[walk(v) for v in n.values]
            val=int(all(vals) if isinstance(n.op,ast.And) else any(vals))
        else:
            raise CircuitError(f'Unsupported expression syntax: {type(n).__name__}')
        if abs(val)>2**512:raise CircuitError('Reference output exceeds safe integer range')
        return val
    return int(walk(root.body))


def preset_outputs(name: str, vars:dict[str,int], input_buses, output_buses, binding:dict):
    def grab(default):
        key=binding.get(default,default)
        if key not in vars:raise CircuitError(f'Preset {name}: requires input group {key}; configure bus bindings')
        return vars[key]
    def count(default):
        key=binding.get(default,default)
        if key not in input_buses:raise CircuitError(f'Preset {name}: missing bus {key}')
        return len(input_buses[key])
    result={}
    if name in ('adder','subtractor','multiplier','bit_and','bit_or','bit_xor','bit_nand','bit_nor','bit_xnor'):
        a,b=grab('A'),grab('B')
        aw,bw=count('A'),count('B')
        cin=vars.get(binding.get('Cin','Cin'), vars.get('G_in', next((value for key,value in vars.items() if re.fullmatch(r'G\d+_0',key)),0)))
        if name=='adder': v=a+b+cin
        elif name=='subtractor':v=a-b-cin
        elif name=='multiplier':v=a*b
        elif name=='bit_and':v=a&b
        elif name=='bit_or':v=a|b
        elif name=='bit_xor':v=a^b
        elif name=='bit_nand':v=~(a&b)
        elif name=='bit_nor':v=~(a|b)
        else:v=~(a^b)
        o=binding.get('Y', 'S' if name in ('adder','subtractor') else 'Y')
        result[o]=v
        if name=='adder':
            res_width=len(output_buses.get(o,[])) or max(aw,bw)
            carry=int(v>>res_width)
            for alt in ('Cout','Carry','CARRY'):
                if alt in output_buses:result[alt]=carry
            # Support group generate and propagate on legacy prefix adders without hardcoding widths.
            for group in output_buses:
                if re.fullmatch(r'G\d+_0', group):result[group]=carry
                if re.fullmatch(r'P\d+_0', group):
                    # Prefix group propagate refers only to the local operand bits.
                    lower_propagate=vars.get(next((key for key in vars if re.fullmatch(r'P\d+_0',key)),''),1)
                    result[group]=int((a^b)==(1<<aw)-1)*lower_propagate
        if name=='subtractor':
            if 'Borrow' in output_buses:result['Borrow']=int(v<0)
    elif name=='bit_not':
        result[binding.get('Y','Y')]=~grab('A')
    elif name=='mux2':
        result[binding.get('Y','Y')]=grab('B') if grab('Sel') else grab('A')
    elif name=='comparator':
        a,b=grab('A'),grab('B')
        for n,r in [('EQ',a==b),('LT',a<b),('GT',a>b),('LE',a<=b),('GE',a>=b)]:
            key=binding.get(n,n)
            if key in output_buses:result[key]=int(r)
    elif name=='parity':
        result[binding.get('Y','Y')]=grab('A').bit_count()&1
    elif name=='decoder':
        result[binding.get('Y','Y')]=1<<grab('A')
    else:
        raise CircuitError(f'Unknown preset: {name}')
    return result


class Reference:
    def __init__(self, inputs, outputs, spec:dict|None, root:Path):
        self.inputs = inputs
        self.outputs = outputs
        self.spec = spec or {'type':'netlist'}
        self.kind = self.spec.get('type','netlist')
        self.root = root
        self.data={}
        if self.kind=='truth_table':
            p=self._path('file')
            with p.open(newline='') as f:
                reader=csv.DictReader(f)
                if not reader.fieldnames:raise CircuitError('Truth table CSV has no header')
                for row in reader:
                    key=tuple(int(row[n],0) if row[n].startswith(('0x','0b')) else int(row[n]) for n in inputs)
                    if any(v not in (0,1) for v in key):raise CircuitError('Truth table input pins must be 0/1')
                    if key in self.data:raise CircuitError(f'Truth table has duplicate inputs: {key}')
                    self.data[key]={n:int(row[n]) for n in outputs}
                    if any(v not in (0,1) for v in self.data[key].values()):
                        raise CircuitError('Truth table output pins must be 0/1')
            if not self.data:raise CircuitError('Truth table CSV is empty')
        elif self.kind not in ('preset','expressions','verilog','netlist'):
            raise CircuitError(f'Unknown reference type {self.kind}')
        elif self.kind=='verilog' and not self._path('file').is_file():
            raise CircuitError('Missing reference Verilog file')

    def _path(self,key):
        p=Path(self.spec[key]).expanduser()
        return p.resolve() if p.is_absolute() else (self.root / p).resolve()

    def generate(self, vectors:list[dict[str,int]], input_buses, output_buses, net_eval) -> list[dict[str,int]]:
        if self.kind=='verilog':return self._verilog_vectors(vectors,input_buses,output_buses)
        results=[]
        for bits in vectors:
            if self.kind=='netlist':
                results.append(net_eval(bits))
                continue
            if self.kind=='truth_table':
                key=tuple(bits[n] for n in self.inputs)
                if key not in self.data:raise CircuitError(f'Truth table missing test vector {key}')
                results.append(self.data[key]);continue
            v=decode_inputs(bits,input_buses)
            if self.kind=='preset':
                bus_values=preset_outputs(self.spec.get('name','adder'),v,input_buses,output_buses,self.spec.get('bindings',{}))
            else:
                exprs=self.spec.get('outputs') or {}
                if not exprs:raise CircuitError('Expression reference requires outputs mapping')
                bus_values={name:safe_expr(formula,v) for name,formula in exprs.items()}
            encoded=encode_outputs(bus_values,output_buses)
            missing=set(self.outputs)-set(encoded)
            if missing:
                raise CircuitError(f'Reference did not define output(s): {sorted(missing)}')
            results.append({name: encoded[name] for name in self.outputs})
        return results

    def _verilog_vectors(self,vectors,input_buses,output_buses):
        """Compile trusted reference HDL with Icarus; port names match configured bus groups."""
        if shutil.which('iverilog') is None or shutil.which('vvp') is None:
            raise CircuitError('Reference Verilog requires iverilog and vvp. Install Icarus Verilog first.')
        for groups in (input_buses,output_buses):
            for base in groups:
                if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',base):
                    raise CircuitError(f'Invalid Verilog bus name: {base}')
        module=self.spec.get('module','reference')
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',module):raise CircuitError('Invalid Verilog module name')
        ins=list(input_buses);outs=list(output_buses)
        def decl(port,bus):
            w=len(bus)
            return f'[{w-1}:0] {port}' if w>1 else port
        tb=['module tb;']
        tb += [f'reg {decl(n,input_buses[n])};' for n in ins]
        tb += [f'wire {decl(n,output_buses[n])};' for n in outs]
        tb.append(f'{module} dut (' + ', '.join(f'.{n}({n})' for n in ins+outs) + ');')
        tb.append('initial begin')
        for i,bits in enumerate(vectors):
            values=decode_inputs(bits,input_buses)
            for n in ins:
                tb.append(f"{n} = {len(input_buses[n])}'d{values[n]};")
            tb.append('#1;')
            fmt=' '.join('%b' for _ in outs)
            tb.append(f'$display("RESULT {i} {fmt}", '+', '.join(outs)+');')
        tb+=['$finish;','end','endmodule']
        with tempfile.TemporaryDirectory(prefix='logicforge_vref_') as d:
            p=Path(d); bench=p/'tb.v';bench.write_text('\n'.join(tb))
            c=subprocess.run(['iverilog','-g2012','-s','tb','-o',str(p/'run'),str(self._path('file')),str(bench)],capture_output=True,text=True,timeout=60)
            if c.returncode:raise CircuitError('Reference Verilog compile failed: '+c.stderr[:2500])
            run=subprocess.run(['vvp',str(p/'run')],capture_output=True,text=True,timeout=120)
            if run.returncode:raise CircuitError('Reference Verilog simulation failed: '+run.stderr[:2000])
        got={}
        for line in run.stdout.splitlines():
            m=re.fullmatch(r'RESULT (\d+) (.+)',line.strip())
            if not m:continue
            index=int(m.group(1));values=m.group(2).split()
            if len(values)!=len(outs):raise CircuitError('Malformed Verilog output')
            if any(re.search(r'[xXzZ]',v) for v in values):
                raise CircuitError(f'Reference HDL produced X/Z for vector {index}: {values}')
            got[index]=encode_outputs({n:int(v,2) for n,v in zip(outs,values)},output_buses)
        if len(got)!=len(vectors):raise CircuitError(f'Verilog reference returned {len(got)} / {len(vectors)} vectors')
        return [got[i] for i in range(len(vectors))]


def generate_vectors(inputs, mode, quick_count=128, full_limit_bits=12, seed=4821, ref:Reference|None=None):
    names=list(inputs)
    total=1<<len(names)
    if len(names)>256:raise CircuitError('Circuit has more than 256 input bits')
    if ref and ref.kind=='truth_table':
        v=[dict(zip(names,key)) for key in ref.data]
        return v[:quick_count] if mode=='quick' else v
    if mode=='full':
        if len(names)>full_limit_bits:
            raise CircuitError(f'Full verification exceeds configured {full_limit_bits}-input-bit cap; use quick mode')
        return [dict(zip(names,((n>>i)&1 for i in range(len(names))))) for n in range(total)]
    rng=random.Random(seed)
    sample=[];seen=set()
    def add(n):
        if n not in seen:seen.add(n);sample.append(dict(zip(names,((n>>i)&1 for i in range(len(names))))))
    mask=total-1
    for n in (0,mask,1,2,mask-1,mask//2,int('10'*((len(names)+1)//2),2)&mask,int('01'*((len(names)+1)//2),2)&mask):add(n)
    for i in range(len(names)):
        add(1<<i);add(mask ^ (1<<i))
        if len(sample)>=quick_count:break
    while len(sample)<min(quick_count,total):add(rng.getrandbits(len(names)))
    return sample[:quick_count]

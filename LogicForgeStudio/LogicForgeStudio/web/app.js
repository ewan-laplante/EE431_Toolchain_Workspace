/* LogicForge Studio, local-first browser GUI, no build pipeline required. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const pages = ['build','workflows','analysis','library','ai','help'];
  const query = name => document.querySelector(name);
  let info = {};
  let activeGates = null;
  const defaultCustom = {AndGate:'AND',OrGate:'OR',XorGate:'XOR',NandGate:'NAND',
    NorGate:'NOR',NotGate:'Inverter',XnorGate:'XNOR',Buffer:'BUF'};
  const unaryGates = new Set(['NotGate','Buffer']);
  const processInfo = () => info.processes?.[$('process-id').value] || {};
  const standardHint = kind => (processInfo().standard_prefix || '')+({
    AndGate:'and2_1',OrGate:'or2_1',XorGate:'xor2_1',NandGate:'nand2_1',
    NorGate:'nor2_1',NotGate:'inv_1',XnorGate:'xnor2_1',Buffer:'buf_1'}[kind] || '');
  function refreshMappingRows(){
    document.querySelectorAll('#gate-mappings tr').forEach(row=>{
      row.dataset.unused=String(!!activeGates && !activeGates.includes(row.dataset.kind) && !(row.dataset.kind==='Buffer'&&$('repeaters-on').checked));
    });
    $('mapping-status').textContent=activeGates ? activeGates.length+' gate types detected' : 'All gate types (inspect to filter)';
  }
  function createMappingRows(){
    const host=$('gate-mappings');host.replaceChildren();
    for(const kind of info.gate_types || Object.keys(defaultCustom)){
      const row=document.createElement('tr');row.dataset.kind=kind;
      const label=document.createElement('td');label.textContent=kind;
      const sourceCell=document.createElement('td');const source=document.createElement('select');source.className='input map-source';
      for(const value of ['custom','standard']){const opt=document.createElement('option');opt.value=value;opt.textContent=value==='custom'?'Custom .sch + .sym':'Standard .subckt';source.append(opt);}
      sourceCell.append(source);
      const cellName=document.createElement('td');const name=document.createElement('input');name.className='input map-name';name.value=defaultCustom[kind]||kind;name.setAttribute('aria-label',kind+' cell name');cellName.append(name);
      const inCell=document.createElement('td');const inputs=document.createElement('input');inputs.className='input map-inputs';inputs.value=unaryGates.has(kind)?'A':'A,B';inputs.setAttribute('aria-label',kind+' comma separated input pins');inCell.append(inputs);
      const outCell=document.createElement('td');const output=document.createElement('input');output.className='input map-output';output.value='Y';output.setAttribute('aria-label',kind+' output pin');outCell.append(output);
      source.addEventListener('change',()=>{
        if(source.value==='standard'){
          name.value=standardHint(kind);output.value=$('process-id').value==='sky130A'?'X':'Z';
        }else{name.value=defaultCustom[kind]||kind;output.value='Y';}
      });
      row.append(label,sourceCell,cellName,inCell,outCell);host.append(row);
    }
    refreshMappingRows();
  }
  function collectGateMappings(){
    const out={};
    for(const row of document.querySelectorAll('#gate-mappings tr')){
      if(row.dataset.unused==='true')continue;
      const kind=row.dataset.kind, source=row.querySelector('.map-source').value;
      const cell=row.querySelector('.map-name').value.trim();
      const inputs=row.querySelector('.map-inputs').value.split(',').map(v=>v.trim()).filter(Boolean);
      const output=row.querySelector('.map-output').value.trim();
      if(!cell || !output || inputs.length!==(unaryGates.has(kind)?1:2)){
        throw new Error(kind+': specify a cell, '+(unaryGates.has(kind)?'1':'2')+' input pins, and one output pin');
      }
      out[kind]=source==='standard'?{source,cell,inputs,output}:
        {source,cell,pins:{inputs,output,vdd:'VDD',gnd:'GND'}};
    }
    return out;
  }
  $('process-id').addEventListener('change',()=>{
    const proc=processInfo();$('vdd').value=proc.voltage||1.8;
    $('process-corner').value=proc.corner||'';
    for(const row of document.querySelectorAll('#gate-mappings tr')){
      if(row.querySelector('.map-source').value==='standard'){
        row.querySelector('.map-name').value=standardHint(row.dataset.kind);
        row.querySelector('.map-output').value=$('process-id').value==='sky130A'?'X':'Z';
      }
    }
  });
  $('repeaters-on').addEventListener('change',()=>{
    $('max-fanout').disabled=!$('repeaters-on').checked;refreshMappingRows();
  });
  function gatherProfile(){return {config:configFromForm(),cell_dir:$('cells-path').value.trim(),
    out:$('output-path').value.trim(),project_name:$('project').value.trim()};}
  async function updateProfiles(){
    const r=await fetch('/api/profiles').then(x=>x.json());const current=$('saved-profiles').value;
    $('saved-profiles').replaceChildren(new Option('Load saved profile…',''));
    for(const name of r.profiles||[])$('saved-profiles').append(new Option(name,name));
    if((r.profiles||[]).includes(current))$('saved-profiles').value=current;
  }
  $('save-profile').addEventListener('click',()=>withBusy($('save-profile'),async()=>{
    const name=$('profile-name').value.trim();if(!name)throw Error('Enter a profile name');
    const r=await api('profile-save',{name,data:gatherProfile()});await updateProfiles();
    $('saved-profiles').value=r.name;notify('Saved configuration: '+r.name);
  }));
  $('load-profile').addEventListener('click',()=>withBusy($('load-profile'),async()=>{
    const name=$('saved-profiles').value;if(!name)throw Error('Choose a saved profile');
    const r=await api('profile-load',{name});applyProfile(r.data);notify('Loaded '+name+' — select your .cv and reference file again');
  }));
  function applyProfile(data){
    const c=data.config||{},tb=c.testbench||{},proc=c.process||{};
    $('project').value=data.project_name||c.project_name||'';
    $('cells-path').value=data.cell_dir||'';$('output-path').value=data.out||'';
    $('process-id').value=proc.id||'sky130A';$('process-id').dispatchEvent(new Event('change'));
    $('process-model').value=proc.model_library||'';
    $('process-corner').value=proc.corner??processInfo().corner??'';
    $('process-model-mode').value=proc.model_mode||'lib';$('process-symbols').value=proc.xschem_library||'';
    $('rail-bindings').value=JSON.stringify(proc.supply_map||{});
    $('std-libs').value=(c.standard_cell_libraries||[]).join('\n');
    $('liberty-libs').value=(c.liberty_libraries||[]).join('\n');
    $('lef-libs').value=(c.lef_libraries||[]).join('\n');
    $('ref-kind').value=c.reference?.type||'';$('preset').value=c.reference?.name||'adder';
    $('bindings').value=JSON.stringify(c.reference?.bindings||{});$('expressions').value=JSON.stringify(c.reference?.outputs||{});
    $('verilog-module').value=c.reference?.module||'reference';refreshReference();
    $('buses').value=JSON.stringify(c.buses||{});$('cell-map').value=JSON.stringify(c.cell_map||{});
    $('cell-pins').value=JSON.stringify(c.cell_pins||{});
    $('quick-count').value=tb.quick_vectors||128;$('full-bits').value=tb.full_max_input_bits||12;
    $('vdd').value=tb.vdd||processInfo().voltage||1.8;$('period').value=tb.period_ns||100;
    $('repeaters-on').checked=!!c.repeaters?.enabled;
    $('step-reference').checked=c.steps?.reference_check!==false;
    $('step-testbench').checked=c.steps?.testbench!==false;
    $('step-proof').checked=c.steps?.formal_equivalence!==false;
    $('step-package').checked=c.steps?.package!==false;
    $('max-fanout').disabled=!$('repeaters-on').checked;$('max-fanout').value=c.repeaters?.max_fanout||4;
    $('repeater-strategy').value=c.repeaters?.strategy||'fanout';
    $('input-slew').value=c.repeaters?.input_slew_ns??0.05;
    $('min-gain').value=c.repeaters?.min_gain_ns??0.02;
    $('wire-cap').value=c.repeaters?.wire_cap_pf??0;
    $('output-cap').value=c.repeaters?.output_load_pf??0;
    for(const row of document.querySelectorAll('#gate-mappings tr')){
      const kind=row.dataset.kind, mapping=c.gate_implementations?.[kind];if(!mapping)continue;
      row.querySelector('.map-source').value=mapping.source||'custom';
      row.querySelector('.map-name').value=mapping.cell||defaultCustom[kind];
      row.querySelector('.map-inputs').value=(mapping.inputs||mapping.pins?.inputs||[]).join(',')||(unaryGates.has(kind)?'A':'A,B');
      row.querySelector('.map-output').value=mapping.output||mapping.pins?.output||'Y';
    }
    refreshMappingRows();
  }
  let busy = false;
  const notify = (message, bad=false) => {
    const el=$('toast'); el.textContent=message;
    el.style.background=bad?'#4e2c35':'#284d50';el.style.borderColor=bad?'#a45f6e':'#4da99b';
    el.classList.add('show');window.clearTimeout(notify.timer);
    notify.timer=window.setTimeout(()=>el.classList.remove('show'),5000);
  };
  const tab = name => {
    if(!pages.includes(name))return;
    document.querySelectorAll('.nav-item').forEach(item=>{
      const current=item.dataset.tab===name;
      item.classList.toggle('active',current);
      if(current)item.setAttribute('aria-current','page');
      else item.removeAttribute('aria-current');
    });
    pages.forEach(x=>$('page-'+x).classList.toggle('active',x===name));
    $('crumb-current').textContent={build:'WORKSPACE BUILDER',workflows:'STEPS & COMPARE',library:'CELL LIBRARY',ai:'AI LAB',analysis:'LOGIC ANALYSIS',help:'HELP'}[name];
    history.replaceState(null,'','#'+name);
    window.scrollTo({top:0,behavior:'smooth'});
  };
  document.querySelectorAll('.nav-item').forEach(el=>el.addEventListener('click',()=>tab(el.dataset.tab)));
  if(location.hash && pages.includes(location.hash.slice(1))) tab(location.hash.slice(1));
  $('theme').addEventListener('click',()=>{document.body.classList.toggle('light');$('theme').textContent=document.body.classList.contains('light')?'☀':'☾';});
  const parseJSON = (source,label) => {
    if(!source.trim())return {};
    try {const v=JSON.parse(source);if(v===null || Array.isArray(v) || typeof v!=='object')throw Error('Expected a JSON object');return v;}
    catch(err){throw new Error(label+': '+err.message);}
  };
  const readUpload = file => new Promise((resolve,reject)=>{
    if(!file){resolve(null);return;}
    if(file.size>30*1024*1024){reject(Error('File '+file.name+' exceeds 30 MB limit'));return;}
    const reader = new FileReader();
    reader.onload=()=>resolve({name:file.name,data:String(reader.result).split(',')[1]});
    reader.onerror=reader.onabort=()=>reject(Error('Unable to read '+file.name));
    reader.readAsDataURL(file);
  });
  const api = async (endpoint,data) => {
    const options=data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)};
    const response=await fetch('/api/'+endpoint,options);
    const payload=await response.json().catch(()=>null);
    if(!response.ok || !payload || payload.ok===false){
      const error=new Error(payload?.error || 'Request failed ('+response.status+')');
      error.status=response.status;
      throw error;
    }
    return payload;
  };
  const withBusy = async (button,task) => {
    if(busy)return;
    busy=true;const before=[...button.childNodes];
    button.disabled=true;button.setAttribute('aria-busy','true');button.textContent='Working…';
    try {await task();}
    catch(e){notify(e.message,true);console.error(e);}
    finally{button.disabled=false;button.removeAttribute('aria-busy');button.replaceChildren(...before);busy=false;}
  };
  $('cv-input').addEventListener('change',()=>{
    const f=$('cv-input').files?.[0];
    activeGates=null;refreshMappingRows();
    $('inspection').hidden=true;
    $('technology-analysis').hidden=true;
    renderAnalysis(null);
    if(f&&!$('project').value) $('project').value=f.name.replace(/\.cv$/i,'').replace(/[^a-zA-Z0-9_]+/g,'_').slice(0,62);
  });
  $('cells-zip').addEventListener('change',()=>{
    $('zip-name').textContent=$('cells-zip').files?.[0]?.name || 'Choose cell archive (.zip)';
  });
  function refreshReference(){
    const kind=$('ref-kind').value;
    $('preset-field').hidden=kind!=='preset';
    $('bindings-field').hidden=kind!=='preset';
    $('expressions-field').hidden=kind!=='expressions';
    $('verilog-module-field').hidden=kind!=='verilog';
    $('reference-file-field').hidden=!['truth_table','verilog'].includes(kind);
    $('reference-file').accept=kind==='truth_table'?'.csv':'.v,.sv';
  }
  $('ref-kind').addEventListener('change',refreshReference);refreshReference();
  function renderAnalysis(summary){
    const host=$('analysis-content');
    $('analysis-empty').hidden=!!summary;host.hidden=!summary;
    if(!summary)return;
    const metrics=$('analysis-metrics');metrics.replaceChildren();
    for(const [title,value] of [['Gates',summary.gates],['Levels',summary.depth],['Outputs',summary.outputs],['Subcircuits',summary.scopes]]){
      const tile=document.createElement('div');tile.className='metric';
      const number=document.createElement('strong');number.textContent=String(value);
      const label=document.createElement('span');label.textContent=title;
      tile.append(number,label);metrics.append(tile);
    }
    const chart=$('analysis-chart');chart.replaceChildren();
    const entries=Object.entries(summary.by_level||{}).sort((a,b)=>Number(a[0])-Number(b[0]));
    const max=Math.max(1,...entries.map(([,x])=>Number(x)));
    for(const [level,value] of entries){
      const col=document.createElement('div');col.className='stage';
      const bar=document.createElement('div');bar.className='stage-bar';bar.style.height=(25+110*Number(value)/max)+'px';
      const count=document.createElement('strong');count.textContent=String(value);
      const name=document.createElement('span');name.textContent='L'+level;
      bar.append(count);col.append(bar,name);chart.append(col);
    }
    const fanout=$('analysis-fanout');fanout.replaceChildren();
    for(const {net,loads} of summary.hotspots||[]){
      const row=document.createElement('div');row.className='fanout-row';
      const label=document.createElement('span');label.textContent=net;
      const count=document.createElement('b');count.textContent=String(loads)+' loads';
      row.append(label,count);fanout.append(row);
    }
    $('analysis-path').textContent=(summary.longest_path||[]).join(' → ')||'No path available';
  }
  function showTechnologyAnalysis(data, count, equivalence){
    const panel=$('technology-analysis');if(!panel)return;
    panel.hidden=false;
    const ns=data?.max_path_ns;
    $('timing-estimate').textContent=ns===null||ns===undefined
      ?'Path delay: no complete characterized path available. Add Liberty files to see an estimate.'
      :'Longest estimated output path: '+Number(ns).toFixed(3)+' ns (Liberty cell-delay model).';
    $('loading-estimate').textContent='Reported driver capacitance violations: '+(data?.cap_violations??'unknown');
    $('buffer-estimate').textContent='Buffers inserted: '+count+'. Export equivalence: '+(equivalence?.status||'not checked')+'.';
    $('estimated-critical-path').textContent=(data?.critical_path||[]).length
      ?'Estimated critical net chain: '+data.critical_path.join(' → ')
      :'Critical net chain is unavailable without characterized cell delays.';
    const bars=$('estimated-load-bars');bars.replaceChildren();
    const top=(data?.worst_loads||[]).slice(0,8);
    if(top.length){
      const heading=document.createElement('h4');heading.textContent='Largest estimated net loads';bars.append(heading);
      const max=Math.max(0.001,...top.map(item=>Number(item.estimated_cap_pf)||0));
      for(const item of top){
        const row=document.createElement('div');row.className='load-row';
        const name=document.createElement('span');name.textContent=String(item.net);
        const track=document.createElement('div');track.className='load-track';
        const fill=document.createElement('div');fill.className='load-fill';
        fill.style.width=(100*(Number(item.estimated_cap_pf)||0)/max)+'%';track.append(fill);
        const cap=document.createElement('small');cap.textContent=Number(item.estimated_cap_pf).toFixed(4)+' pF';
        row.append(name,track,cap);bars.append(row);
      }
    }

  }
  $('inspect').addEventListener('click',()=>withBusy($('inspect'),async()=>{
    const selected=$('cv-input').files?.[0];
    const cv=await readUpload(selected);if(!cv)throw Error('Choose a CircuitVerse .cv file');
    const result=await api('inspect',{cv});
    if(selected!==$('cv-input').files?.[0])return;
    activeGates=result.gate_types;refreshMappingRows();
    $('inspection').hidden=false;
    const node=$('inspection');node.replaceChildren();
    const title=document.createElement('b');title.textContent=result.name+' · '+result.gates+' gates · depth '+result.max_depth;node.append(title);
    const input=document.createElement('p');input.textContent='IN  '+result.inputs.join(', ');node.append(input);
    const output=document.createElement('p');output.textContent='OUT '+result.outputs.join(', ');node.append(output);
    renderAnalysis(result.analysis);
    notify('Circuit parsed successfully');
  }));
  function configFromForm(){
    const kind=$('ref-kind').value;
    if(!kind)throw new Error('Choose a verification method (preset, expressions, truth table, Verilog, or CV-only)');
    const reference=kind==='preset'?{type:'preset',name:$('preset').value,bindings:parseJSON($('bindings').value,'Preset bindings')}
      :kind==='expressions'?{type:kind,outputs:parseJSON($('expressions').value,'Expressions')}
      :kind==='verilog'?{type:kind,module:$('verilog-module').value.trim()}
      :{type:kind};
    const libs=$('std-libs').value.split('\n').map(x=>x.trim()).filter(Boolean);
    const proc={id:$('process-id').value,corner:$('process-corner').value.trim(),
      model_mode:$('process-model-mode').value};
    const rails=parseJSON($('rail-bindings').value,'Standard-cell rail bindings');
    if(Object.keys(rails).length)proc.supply_map=rails;
    if($('process-model').value.trim())proc.model_library=$('process-model').value.trim();
    if($('process-symbols').value.trim())proc.xschem_library=$('process-symbols').value.trim();
    return {project_name:$('project').value.trim(),reference,buses:parseJSON($('buses').value,'Bus configuration'),
      cell_map:parseJSON($('cell-map').value,'Cell mapping'),
      cell_pins:parseJSON($('cell-pins').value,'Cell pin mappings'),
      process:proc,standard_cell_libraries:libs,
      liberty_libraries:$('liberty-libs').value.split('\n').map(x=>x.trim()).filter(Boolean),
      lef_libraries:$('lef-libs').value.split('\n').map(x=>x.trim()).filter(Boolean),
      gate_implementations:collectGateMappings(),
      repeaters:{enabled:$('repeaters-on').checked,max_fanout:Number($('max-fanout').value),
        strategy:$('repeater-strategy').value,wire_cap_pf:Number($('wire-cap').value),output_load_pf:Number($('output-cap').value),input_slew_ns:Number($('input-slew').value),min_gain_ns:Number($('min-gain').value)},
      steps:{reference_check:$('step-reference').checked,testbench:$('step-testbench').checked,formal_equivalence:$('step-proof').checked,package:$('step-package').checked},
      testbench:{quick_vectors:Number($('quick-count').value),full_max_input_bits:Number($('full-bits').value),
        vdd:Number($('vdd').value),period_ns:Number($('period').value)}};
  }
  $('build-btn').addEventListener('click',()=>withBusy($('build-btn'),async()=>{
    const cv=await readUpload($('cv-input').files?.[0]);if(!cv)throw Error('Choose a .cv project');
    const cells_zip=await readUpload($('cells-zip').files?.[0]);
    const reference_file=await readUpload($('reference-file').files?.[0]);
    const data={cv,cells_zip,reference_file,cell_dir:$('cells-path').value.trim(),config:configFromForm(),
      out:$('output-path').value.trim(),overwrite:$('overwrite').checked};
    if(!activeGates){const inspected=await api('inspect',{cv});activeGates=inspected.gate_types;refreshMappingRows();data.config=configFromForm();}
    if(Object.values(data.config.gate_implementations).some(x=>x.source==='custom') && !data.cell_dir&&!cells_zip)
      throw Error('At least one gate uses a custom cell; provide .sch/.sym pairs');
    if(['truth_table','verilog'].includes(data.config.reference.type)&&!reference_file) throw Error('Choose the reference file');
    const r=await api('build',data);
    $('build-results').hidden=false;
    $('result-download').hidden=!r.download;
    $('result-title').textContent='Workspace generated';
    $('result-description').textContent=`${r.gate_count} original gates · ${r.lowered_instances} gate instances · ${r.repeater_count} repeaters · process ${r.process} · reference ${r.reference}${r.independently_verified?' (independent check passed)':' (not independently verified)'} · formal ${r.formal_equivalence?.status||'unknown'} · saved to ${r.workspace}`;
    if(r.download)$('result-download').href=r.download;
    showTechnologyAnalysis(r.analysis, r.repeater_count, r.formal_equivalence);
    $('log-output').textContent=JSON.stringify(r,null,2);
    $('log-output').hidden=true;
    $('build-results').scrollIntoView({behavior:'smooth',block:'center'});
    notify(r.download ? 'Build complete — download the workspace ZIP' : 'Build complete — saved to the output directory (ZIP skipped)');
  }));
  $('view-log').addEventListener('click',()=>{$('log-output').hidden=!$('log-output').hidden;});

  let edaRevision=0, edaPreview=null, edaWorkspace=null, edaJob=null;
  let edaBusy=false, edaPolling=false, edaPollTimer=null;
  const edaFile=id=>$(id).files?.[0];
  const edaPromptError=(message,id='eda-error')=>{
    $(id).textContent=message;
    $(id).hidden=!message;
  };

  function updateEdaControls(){
    $('eda-preview').disabled=edaBusy;
    $('eda-generate').disabled=edaBusy||!edaPreview?.ready||!!edaJob;
    $('eda-run').disabled=edaBusy||!edaWorkspace||!!edaJob;
    $('eda-stage').disabled=!!edaJob;
    $('eda-stop').disabled=edaBusy;
    $('eda-stop').hidden=!edaJob;
  }

  async function discoverEdaLibraries(){
    const status=$('eda-library-status');
    const select=$('eda-library');
    const process=$('eda-process').value;
    status.textContent='Checking the installed process libraries…';
    select.disabled=true;
    try{
      const results=await api('eda/libraries');
      const libraries=results.processes[process]||[];
      const previous=select.value;
      select.replaceChildren(...libraries.map(item=>{
        const name=typeof item==='string'?item:item.name;
        return new Option(name,name);
      }));
      if([...select.options].some(option=>option.value===previous))select.value=previous;
      status.textContent=libraries.length?'':'No supported standard-cell library is installed for this process.';
      select.disabled=!libraries.length;
    }catch(error){status.textContent=error.message;}
  }

  function refreshEdaForm(){
    const source=$('circuit-source').value;
    const legacy=source==='cv';
    const imported=$('physical-workflow').value==='import';
    const standard=$('eda-cell-source').value==='standard';
    $('eda-source-schematic').hidden=source!=='xschem';
    $('eda-source-csv').hidden=source!=='csv';
    $('legacy-source').hidden=!legacy;
    $('legacy-setup').hidden=!legacy;
    $('physical-setup').hidden=legacy;
    $('physical-workflow-field').hidden=legacy;
    $('eda-custom-cells').hidden=standard&&!imported;
    $('eda-standard-cells').hidden=!standard;
    $('eda-import-field').hidden=!imported;
    $('eda-routing').hidden=imported;
    if(!edaBusy)$('eda-preview').textContent=source==='xschem'?'Generate netlist and preview connectivity':'Preview connectivity';
    $('eda-cells-hint').textContent=standard
      ?'Optional. Upload child layouts referenced by the imported design.'
      :'Upload individual .mag cells or a ZIP with the full library. Include child layouts used by any cell.';
  }

  function invalidateEdaPreview(){
    edaRevision++;
    edaPreview=null;
    $('eda-preview-result').hidden=true;
    edaPromptError('');
    edaPromptError('','eda-generate-error');
    updateEdaControls();
  }

  async function edaRequest(){
    const source=$('circuit-source').value;
    const schematic=source==='xschem'?edaFile('eda-schematic'):null;
    const csv=source==='csv'?edaFile('eda-csv'):null;
    if(source==='xschem'&&!schematic)throw Error('Choose the primary Xschem schematic.');
    if(source==='csv'&&!csv)throw Error('Choose the CircuitVerse connectivity CSV.');
    const imported=$('physical-workflow').value==='import';
    const layout=imported?edaFile('eda-layout'):null;
    if(imported&&!layout)throw Error('Choose the top-level Magic layout to verify.');
    const cell_source=$('eda-cell-source').value;
    const library=cell_source==='standard'?$('eda-library').value:null;
    if(cell_source==='standard'&&($('eda-library').disabled||!library))throw Error('Select an available standard-cell library.');
    const cellFiles=cell_source==='custom'||imported?[...$('eda-cells').files]:[];
    const dependencyFiles=schematic?[...$('eda-dependencies').files]:[];
    const vectors=edaFile('eda-vectors');
    const routing={};
    if(!imported){
      for(const [id,key] of [['eda-columns','columns'],['eda-pitch','pitch_um']]){
        const input=$(id);
        if(!input.checkValidity())throw Error(input.labels[0].textContent+' must be '+(key==='columns'?'a whole number from 1 to 100.':'from 0.001 to 10000 µm.'));
        if(input.value)routing[key]=input.valueAsNumber;
      }
    }
    const request={source, name:$('eda-name').value.trim(), process:$('eda-process').value,
      cell_source, library, mapping:parseJSON($('eda-mapping').value,'Physical cell mapping'),routing};
    const total=[schematic,csv,layout,vectors,...cellFiles,...dependencyFiles].reduce((sum,file)=>sum+(file?.size||0),0);
    if(total>52*1024*1024)throw Error('The combined uploads exceed 52 MB. Use smaller dependency archives.');
    const [schUpload,csvUpload,layoutUpload,vectorsUpload,cells,dependencies]=await Promise.all([
      readUpload(schematic),readUpload(csv),readUpload(layout),readUpload(vectors),
      Promise.all(cellFiles.map(readUpload)),Promise.all(dependencyFiles.map(readUpload))
    ]);
    return {...request,schematic:schUpload,csv:csvUpload,layout:layoutUpload,vectors:vectorsUpload,cells,dependencies};
  }

  function edaDetail(container,label,value){
    const term=document.createElement('dt');term.textContent=label;
    const detail=document.createElement('dd');detail.textContent=value;
    const row=document.createElement('div');row.append(term,detail);container.append(row);
    return detail;
  }

  function renderEdaPreview(summary){
    const preview=$('eda-preview-result');
    const metrics=$('eda-metrics');metrics.replaceChildren();
    const details=$('eda-ports');details.replaceChildren();
    const portBindings=$('eda-port-bindings');portBindings.replaceChildren();
    const mappings=$('eda-mappings');mappings.replaceChildren();
    const issues=$('eda-preview-issues');issues.replaceChildren();
    const readiness=$('eda-readiness');
    readiness.dataset.ready=String(summary.ready===true);
    readiness.textContent=summary.ready?($('physical-workflow').value==='import'?'Ready for layout verification':'Ready for placement and routing'):'Review required';
    $('eda-circuit-name').textContent=summary.name;
    edaDetail(metrics,'Gate instances',summary.instances);
    edaDetail(metrics,'External ports',summary.ports);
    edaDetail(metrics,'Internal nets',summary.internal_nets);
    const rails=Object.entries(summary.power_nets||{}).map(([role,net])=>`${role} → ${net}`);
    edaDetail(details,'Power nets',rails.join(' · ')||'No rails reported');
    edaDetail(details,'Quick simulation',summary.simulation_ready?'Vectors available':'Vectors unavailable');
    for(const port of summary.ports_detail||[]){
      edaDetail(portBindings,port.name,port.name===port.net?port.direction:`${port.net} · ${port.direction}`);
    }
    $('eda-port-list').hidden=!portBindings.childElementCount;
    for(const entry of summary.mappings||[]){
      const row=document.createElement('tr');
      const pins=Object.entries(entry.pins||{}).map(([logical,physical])=>`${logical} → ${physical}`).join(' · ');
      for(const value of [entry.subcircuit,entry.cell||'Unresolved',pins]){
        const td=document.createElement('td');td.textContent=value;row.append(td);
      }
      mappings.append(row);
    }
    mappings.closest('.physical-table').hidden=!mappings.childElementCount;
    for(const issue of summary.errors||[]){
      const line=document.createElement('li');line.textContent=issue;issues.append(line);
    }
    issues.hidden=!issues.childElementCount;
    preview.hidden=false;
  }

  const edaStageLabels={all:'Complete workflow',route:'Place and route',routing:'Routing',placement:'Placement',
    verify:'Physical verification',drc:'Magic DRC',extract:'Magic extraction',extraction:'Magic extraction',
    connectivity:'Electrical connectivity',lvs:'Netgen LVS',simulate:'Quick simulation',simulation:'Quick simulation'};
  const edaStageName=stage=>edaStageLabels[stage]||(stage||'EDA job');

  function renderEdaJob(result){
    const log=$('eda-job-log');
    const logPath=$('eda-log-path');
    const details=$('eda-stage-results');details.replaceChildren();
    $('eda-job-status').textContent=`${edaStageName(result.stage)} · ${result.status||'STARTING'}${result.elapsed_seconds==null?'':` · ${result.elapsed_seconds} s`}`;
    log.textContent=result.log_tail||'';
    log.hidden=!result.log_tail;
    logPath.textContent=result.log_file||'';
    logPath.hidden=!result.log_file;
    for(const [stage,value] of Object.entries(result.results||{})){
      let state=value;
      if(value&&typeof value==='object')state=[value.status,value.message||value.error,value.violations==null?'':`${value.violations} violations`,value.report].filter(Boolean).join(' · ')||JSON.stringify(value);
      const detail=edaDetail(details,edaStageName(stage),state);
      detail.dataset.status=typeof value==='string'?value:value?.status||'';
    }
    details.hidden=!details.childElementCount;
  }

  async function pollEdaJob(){
    const job=edaJob;
    if(!job||edaPolling)return;
    edaPolling=true;
    let delay=1800;
    try{
      const result=await api('job/'+encodeURIComponent(job));
      renderEdaJob(result);
      if(['PASS','FAIL','CANCELLED'].includes(result.status)){
        edaJob=null;
        updateEdaControls();
      }
    }catch(error){
      if(error.status===404){
        edaJob=null;
        updateEdaControls();
        $('eda-job-status').textContent='Job status unavailable. '+error.message;
      }else{
        $('eda-job-status').textContent='Unable to refresh job status. Retrying. '+error.message;
        delay=5000;
      }
    }finally{
      edaPolling=false;
      if(edaJob)edaPollTimer=setTimeout(pollEdaJob,delay);
    }
  }

  async function edaAction(button,message,task,errorHost='eda-error'){
    if(edaBusy)return;
    edaBusy=true;
    const label=button.textContent;
    button.textContent=message;
    button.setAttribute('aria-busy','true');
    edaPromptError('',errorHost);
    updateEdaControls();
    try{await task();}
    catch(error){edaPromptError(error.message,errorHost);}
    finally{
      button.textContent=label;
      button.removeAttribute('aria-busy');
      edaBusy=false;
      refreshEdaForm();
      updateEdaControls();
    }
  }

  for(const id of ['circuit-source','physical-workflow','eda-cell-source','eda-process','eda-library','eda-schematic',
    'eda-csv','eda-dependencies','eda-cells','eda-layout','eda-name','eda-vectors','eda-columns','eda-pitch','eda-mapping']){
    const input=$(id);
    input.addEventListener(['textarea','text','number'].includes(input.type)?'input':'change',()=>{
      invalidateEdaPreview();
      refreshEdaForm();
      if(['eda-cell-source','eda-process'].includes(id)&&$('eda-cell-source').value==='standard')discoverEdaLibraries();
    });
  }
  $('eda-preview').addEventListener('click',()=>edaAction($('eda-preview'),'Preparing connectivity…',async()=>{
    invalidateEdaPreview();
    const revision=edaRevision;
    try{
      const result=await api('eda/preview',await edaRequest());
      if(revision!==edaRevision)return;
      edaPreview=result.summary;
      renderEdaPreview(edaPreview);
      $('eda-preview-result').scrollIntoView({block:'nearest'});
    }catch(error){if(revision===edaRevision)throw error;}
  }));
  $('eda-generate').addEventListener('click',()=>edaAction($('eda-generate'),'Generating workspace…',async()=>{
    const request=await edaRequest();
    const result=await api('eda/generate',request);
    const imported=!!request.layout;
    const stage=$('eda-stage');
    edaWorkspace=result.workspace;
    stage.querySelector('[value=route]').disabled=imported;
    stage.querySelector('[value=simulate]').disabled=!result.summary.simulation_ready;
    stage.value=imported?'verify':'all';
    $('eda-workspace-path').textContent=edaWorkspace;
    $('eda-workspace-result').hidden=false;
    edaPromptError('','eda-run-error');
    renderEdaJob({status:'Ready to run'});
    $('eda-job-status').textContent=result.summary.simulation_ready
      ?'Workspace generated. Select an EDA stage to run.'
      :`Workspace generated. Quick simulation is unavailable. ${result.simulation?.message||'See eda-status.json for details.'}`;
    $('eda-workspace-result').scrollIntoView({block:'nearest'});
  },'eda-generate-error'));
  $('eda-run').addEventListener('click',()=>edaAction($('eda-run'),'Starting job…',async()=>{
    const stage=$('eda-stage').value;
    const result=await api('eda/run',{workspace:edaWorkspace,stage});
    edaJob=result.job_id;
    renderEdaJob({...result,stage:result.stage||stage});
    await pollEdaJob();
  },'eda-run-error'));
  $('eda-stop').addEventListener('click',()=>edaAction($('eda-stop'),'Cancelling…',async()=>{
    const job=edaJob;
    if(!job)return;
    await api('job-stop',{job_id:job});
    if(edaJob===job){
      $('eda-job-status').textContent='Cancellation requested. Waiting for the process to exit.';
      clearTimeout(edaPollTimer);
      await pollEdaJob();
    }
  },'eda-run-error'));
  refreshEdaForm();
  updateEdaControls();

  const descriptions={
    'run-simulation':'Run only Xschem netlisting, ngspice simulation, saved-waveform checking, or the full sequence on a workspace you already have.',
    'verify-existing':'Checks the files already on disk. Add an existing waveform to verify the saved simulation without rebuilding.',
    'verify-waveform':'Compares an existing ngspice wrdata file against a user-supplied expected CSV. Does not need an Xschem workspace.',
    'verify-cv':'Checks your CircuitVerse logic against the chosen reference, without mapping cells or creating a schematic.',
    'add-testbench':'Uses an existing .sch/.sym module and your CV/reference to add a testbench. It does not overwrite the circuit.',
    'formal-existing':'Re-reads saved LogicForge gate wiring and compares it to the original CV. For hand-drawn transistor-level work, verify the waveform instead.',
    'analyze-existing':'Opens the last saved load and timing reports. These reflect the configuration at report generation time.',
    'compare':'Generates separate workspaces for the JSON variants and compares estimated critical path, load violations and buffer count.',
    'package-existing':'Archives a hand-edited workspace without rebuilding or running simulations.'
  };
  $('workflow-action').addEventListener('change',()=>{
    $('workflow-description').textContent=descriptions[$('workflow-action').value];
    $('workflow-variants').closest('.wide').hidden=$('workflow-action').value!=='compare';
  });
  $('workflow-action').dispatchEvent(new Event('change'));
  let activeJob=null,jobTimer=null;
  const clearJobTimer=()=>{if(jobTimer!==null)clearTimeout(jobTimer);jobTimer=null;};
  const pollJob=async()=>{
    if(!activeJob)return;
    try{
      const resp=await fetch('/api/job/'+encodeURIComponent(activeJob));
      const result=await resp.json();if(!resp.ok)throw Error(result.error||'Unable to read simulation log');
      $('workflow-json').textContent=result.log_tail||'No output yet';
      $('workflow-summary').textContent=result.stage+' / '+result.mode+' — '+result.status+' · '+result.elapsed_seconds+' seconds';
      if(result.status==='RUNNING'){jobTimer=setTimeout(pollJob,2000);return;}
      activeJob=null;$('workflow-stop').hidden=true;
      notify('Simulation stage '+result.status,result.status!=='PASS');
    }catch(error){activeJob=null;$('workflow-stop').hidden=true;notify(error.message,true);}
  };
  $('workflow-stop').addEventListener('click',()=>withBusy($('workflow-stop'),async()=>{
    if(!activeJob)return;await api('job-stop',{job_id:activeJob});clearJobTimer();await pollJob();
  }));
  $('workflow-run').addEventListener('click',()=>withBusy($('workflow-run'),async()=>{
    const action=$('workflow-action').value;
    if(activeJob)throw Error('Stop the current simulation job or wait for it to finish.');
    const needsCV=['verify-cv','add-testbench','compare'].includes(action);
    const cv=needsCV?await readUpload($('cv-input').files?.[0]):null;
    if(needsCV&&!cv)throw Error('Select a CircuitVerse .cv on Build workspace first');
    const needsConfig=needsCV;
    const cfg=needsConfig?configFromForm():{};
    const payload={action,stage:$('workflow-stage').value,workspace:$('workflow-workspace').value.trim(),cv,
      mode:$('workflow-mode').value.trim(),module:$('workflow-module').value.trim(),
      waveform:$('workflow-waveform').value.trim(),vector_csv:$('workflow-csv').value.trim(),
      period_ns:$('workflow-csv').value.trim()?Number($('workflow-period').value):null,
      vdd:$('workflow-csv').value.trim()?Number($('workflow-vdd').value):null,
      overwrite:$('workflow-overwrite').checked,write_report:true,
      out:$('output-path').value.trim(),config:cfg};
    if(action==='compare'){
      const v=JSON.parse($('workflow-variants').value);
      if(!Array.isArray(v))throw Error('Comparison variants must be a JSON array');
      payload.variants=v;payload.cell_dir=$('cells-path').value.trim();payload.cells_zip=await readUpload($('cells-zip').files?.[0]);
    }
    if(needsConfig&&['truth_table','verilog'].includes(cfg.reference?.type)){
      payload.reference_file=await readUpload($('reference-file').files?.[0]);
      if(!payload.reference_file)throw Error('Choose the reference file on Build workspace');
    }
    const r=await api('steps',payload);
    $('workflow-report').hidden=false;
    if(action==='run-simulation'){
      clearJobTimer();activeJob=r.job_id;$('workflow-stop').hidden=false;
      $('workflow-download').hidden=true;$('workflow-compare-table').hidden=true;
      $('workflow-json').textContent=r.log_tail||'Started. Checking log…';pollJob();
      $('workflow-report').scrollIntoView({behavior:'smooth',block:'nearest'});return;
    }
    $('workflow-summary').textContent=(r.status||'Done')+' — '+(r.note||r.workspace||r.comparison_folder||'Step completed.');
    $('workflow-json').textContent=JSON.stringify(r,null,2);
    const link=$('workflow-download');link.hidden=!r.download;if(r.download)link.href=r.download;
    const comp=$('workflow-compare-table');comp.hidden=action!=='compare';comp.replaceChildren();
    if(action==='compare'){
      const table=document.createElement('table');table.className='compare-table';
      const cols=['name','status','process','strategy','estimated_path_ns','load_violations','inserted_buffers'];
      const hdr=document.createElement('tr');cols.forEach(k=>{const th=document.createElement('th');th.textContent=k.replace(/_/g,' ');hdr.append(th);});table.append(hdr);
      for(const item of r.variants||[]){const row=document.createElement('tr');for(const k of cols){const td=document.createElement('td');td.textContent=item[k]===null||item[k]===undefined?'—':String(item[k]);row.append(td);}table.append(row);}
      comp.append(table);
    }
    $('workflow-report').scrollIntoView({behavior:'smooth',block:'nearest'});
    notify(r.status==='FAIL'?'Step failed. See the mismatch details below.':'Step finished. Review the result below.',r.status==='FAIL');
  }));
  $('scan-cells').addEventListener('click',()=>withBusy($('scan-cells'),async()=>{
    const cell_dir=$('library-path').value.trim();if(!cell_dir)throw Error('Enter a cell directory path');
    const r=await api('library',{cell_dir});
    const result=$('cells-result');result.replaceChildren();
    const summary=document.createElement('div');summary.className='result-card';
    const title=document.createElement('h3');title.textContent=`${r.count} complete cell pairs found`;
    const p=document.createElement('p');p.textContent=r.cells.map(c=>c.name).join('  ·  ');
    summary.append(title,p);result.append(summary);
    notify(r.count+' custom cells discovered');
  }));
  $('ai-generate').addEventListener('click',()=>withBusy($('ai-generate'),async()=>{
    const prompt=$('ai-prompt').value.trim();if(!prompt)throw Error('Describe a circuit first');
    const r=await api('ai',{prompt,model:$('ai-model').value.trim(),api_key:$('ai-key').value,
      filename:$('ai-filename').value.trim(),out:$('ai-out').value.trim()});
    const result=$('ai-result');result.replaceChildren();result.hidden=false;
    const h=document.createElement('h3');h.textContent='Experimental CircuitVerse file created';
    const p=document.createElement('p');p.textContent=`${r.gates} gates · ${r.inputs.length} input bits · ${r.outputs.length} output pins. Review and test the logic before using it for hardware.`;
    const a=document.createElement('a');a.href=r.download;a.className='button primary';a.textContent='↓ Download experimental .cv';
    result.append(h,p,a);result.scrollIntoView({behavior:'smooth'});
    $('ai-key').value=''; // never persist a key in the UI
    notify('Experimental CV generated; inspect it in CircuitVerse');
  }));
  fetch('/api/info').then(r=>r.json()).then(r=>{
    info=r;
    createMappingRows();
    $('cells-path').value||=r.default_cells;
    $('library-path').value||=r.default_cells;
    $('output-path').value||=r.default_output;
    $('ai-out').value||=r.default_output;
    updateProfiles().catch(e=>notify(e.message,true));
  }).catch(()=>notify('Unable to connect to the local Python server',true));
})();

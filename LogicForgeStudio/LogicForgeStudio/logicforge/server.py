"""Loopback-only LogicForge Studio browser UI. No external web services except opt-in AI."""
from __future__ import annotations
import base64, io, json, mimetypes, os, secrets, tempfile, threading, webbrowser, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from .builder import build_project, discover_cells
from .workflows import verify_cv, verify_existing, add_testbench, analyze_existing, compare_variants, package_existing, prove_existing_schematic, verify_waveform_csv
from .circuit import CircuitError, parse_cv, infer_buses
from .analysis import overview
from .ai_cv import generate_ai
from .processes import PROCESSES, GATES, default_standard_cell
from .profiles import all_profiles, save_profile, load_profile
from .jobs import start as start_job, start_physical, status as job_status, stop as stop_job
from .eda_workspace import prepare_workspace

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / 'web'
OUTPUT_ROOT = ROOT / 'outputs'
LEGACY_OUTPUT = OUTPUT_ROOT / 'workspaces'
DOWNLOADS={}
MAX_BYTES=36*1024*1024


def secure_unzip(blob:bytes,target:Path):
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        files=archive.infolist()
        if len(files)>500:raise CircuitError('Cell ZIP has more than 500 entries')
        if sum(f.file_size for f in files)>80*1024*1024:raise CircuitError('Uncompressed ZIP exceeds 80 MB')
        for info in files:
            p=Path(info.filename)
            if p.is_absolute() or '..' in p.parts or info.is_dir() and p.name=='.':
                raise CircuitError('Unsafe ZIP path')
            if not info.is_dir() and p.suffix not in ('.sch','.sym','.md','.txt'):
                continue
            dst=(target/p).resolve()
            if not dst.is_relative_to(target.resolve()):raise CircuitError('Unsafe ZIP path escape')
            if info.is_dir():dst.mkdir(parents=True,exist_ok=True)
            else:
                dst.parent.mkdir(parents=True,exist_ok=True)
                dst.write_bytes(archive.read(info))


def decode_file(value, target:Path):
    if not value:return None
    name=Path(str(value.get('name',''))).name
    if not name:raise CircuitError('Uploaded file missing name')
    content=base64.b64decode(value['data'],validate=True)
    if len(content)>MAX_BYTES:raise CircuitError('Uploaded file is too large')
    dest=target/name;dest.write_bytes(content)
    return dest


class Handler(BaseHTTPRequestHandler):
    def log_message(self,fmt,*args):
        if '/api' not in self.path:super().log_message(fmt,*args)

    def reply(self,obj,status=200):
        raw=json.dumps(obj,default=str).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-store')
        self.end_headers();self.wfile.write(raw)

    def do_GET(self):
        path=urlsplit(self.path).path
        if path=='/api/info':
            self.reply({'name':'LogicForge Studio','default_cells':str(ROOT/'examples/cells'),
                        'default_output':str(LEGACY_OUTPUT),
                        'processes':PROCESSES,'gate_types':GATES,
                        'presets':['adder','subtractor','multiplier','comparator','mux2','bit_and','bit_or','bit_xor','bit_nand','bit_nor','bit_xnor','bit_not','parity','decoder']})
            return
        if path=='/api/eda/libraries':
            from .physical_library import discover_physical_libraries
            try:
                libraries=discover_physical_libraries('sky130A')
                self.reply({'ok':True,'processes':{'sky130A':libraries}})
            except CircuitError as exc:
                self.reply({'ok':False,'error':str(exc)},400)
            return
        if path.startswith('/api/job/'):
            try:self.reply({'ok':True,**job_status(path.rsplit('/',1)[-1])})
            except CircuitError as exc:self.reply({'error':str(exc)},404)
            return
        if path=='/api/profiles':
            self.reply({'ok':True,'profiles':all_profiles()});return
        if path.startswith('/api/download/'):
            token=path.rsplit('/',1)[-1]
            p=DOWNLOADS.get(token)
            if not p or not p.is_file():self.reply({'error':'Download unavailable'},404);return
            if p.stat().st_size>100*1024*1024:self.reply({'error':'File exceeds download limit'},413);return
            contents=p.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type','application/zip' if p.suffix=='.zip' else 'application/octet-stream')
            self.send_header('Content-Disposition',f'attachment; filename="{p.name}"')
            self.send_header('Content-Length',str(len(contents)))
            self.send_header('Cache-Control','no-store')
            self.end_headers();self.wfile.write(contents);return
        static=WEB / ('index.html' if path=='/' else path.lstrip('/'))
        if not static.resolve().is_relative_to(WEB.resolve()) or not static.is_file():
            self.send_error(404);return
        content=static.read_bytes()
        ctype=mimetypes.guess_type(static.name)[0] or 'application/octet-stream'
        self.send_response(200);self.send_header('Content-Type',ctype+'; charset=utf-8')
        self.send_header('Content-Length',str(len(content)));self.end_headers();self.wfile.write(content)

    def do_POST(self):
        if not self.path.startswith('/api/'):
            self.reply({'error':'Invalid endpoint'},404);return
        origin=self.headers.get('Origin','')
        if origin and origin not in (f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'):
            self.reply({'error':'Invalid request origin'},403);return
        try:
            size=int(self.headers.get('Content-Length','0'))
        except ValueError:
            self.reply({'ok':False,'error':'Invalid request size'},400);return
        if size<=0 or size>MAX_BYTES*2:
            self.reply({'error':'Invalid or excessive request size'},413);return
        try:
            raw=self.rfile.read(size)
            req=json.loads(raw)
            if not isinstance(req,dict):
                raise CircuitError('Request must be a JSON object')
            path=urlsplit(self.path).path
            if path in ('/api/eda/preview','/api/eda/generate'):
                self.reply({'ok':True,**prepare_workspace(req,preview=path.endswith('/preview'))});return
            if path=='/api/eda/run':
                if not isinstance(req.get('workspace'),str) or not req['workspace']:
                    raise CircuitError('Choose a generated physical workspace')
                self.reply({'ok':True,**start_physical(req['workspace'],req.get('stage') or 'all')});return
            scratch=OUTPUT_ROOT/'.uploads'
            scratch.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(prefix='logicforge_',dir=scratch) as work:
                tmp=Path(work)
                if path=='/api/job-stop':
                    self.reply({'ok':True,**stop_job(req.get('job_id') or '')});return
                if path=='/api/profile-save':
                    name=save_profile(req.get('name'),req.get('data'))
                    self.reply({'ok':True,'name':name,'profiles':all_profiles()});return
                if path=='/api/profile-load':
                    self.reply({'ok':True,'data':load_profile(req.get('name'))});return
                if path=='/api/inspect':
                    cv=decode_file(req.get('cv'),tmp)
                    if not cv:raise CircuitError('Choose a CircuitVerse file first')
                    c=parse_cv(cv)
                    self.reply({'ok':True,'name':c.name,'gates':len(c.gates),
                                'gate_types':sorted({g.kind for g in c.gates}),
                                'inputs':c.input_pins,'outputs':c.output_pins,
                                'input_buses':infer_buses(c.input_pins),
                                'output_buses':infer_buses(c.output_pins),
                                'max_depth':max(g.depth for g in c.gates) if c.gates else 0,'analysis':overview(c)});return
                if path=='/api/library':
                    files=[]
                    folder=req.get('cell_dir','').strip()
                    if folder:files.append(Path(folder).expanduser())
                    data=req.get('cells_zip')
                    if data:
                        z=decode_file(data,tmp)
                        dest=tmp/'cells';dest.mkdir()
                        secure_unzip(z.read_bytes(),dest);files.append(dest)
                    if not files:raise CircuitError('Provide a custom cell folder or a ZIP')
                    discovered=discover_cells(files)
                    self.reply({'ok':True,'count':len(discovered),
                                'cells':[{'name':name,'schematic':str(entry['.sch']),'symbol':str(entry['.sym'])}
                                         for name,entry in sorted(discovered.items())]});return
                if path=='/api/steps':
                    action=req.get('action')
                    cfg=req.get('config') or {}
                    if req.get('reference_file'):
                        ref=decode_file(req['reference_file'],tmp)
                        cfg.setdefault('reference',{})['file']=str(ref)
                    if action in ('verify-cv','add-testbench','compare'):
                        cv=decode_file(req.get('cv'),tmp)
                        if not cv:raise CircuitError('Choose a CircuitVerse .cv file for this step')
                    if action=='run-simulation':
                        if not req.get('workspace'):raise CircuitError('Choose a workspace directory')
                        self.reply({'ok':True,**start_job(req['workspace'],req.get('mode') or 'quick',req.get('stage') or 'all')});return
                    if action=='verify-cv':
                        self.reply({'ok':True,**verify_cv(cv,cfg,req.get('mode') or 'quick')});return
                    if action=='verify-waveform':
                        if not req.get('waveform') or not req.get('vector_csv'):
                            raise CircuitError('Provide both a waveform .dat and expected vectors .csv')
                        self.reply({'ok':True,**verify_waveform_csv(req['vector_csv'],req['waveform'],
                            period_ns=float(req.get('period_ns') or 100),vdd=float(req.get('vdd') or 1.8),
                            sample_fraction=float(req.get('sample_fraction') or .65))});return
                    if action=='verify-existing':
                        root=req.get('workspace')
                        if not root:raise CircuitError('Choose an existing workspace directory')
                        self.reply({'ok':True,**verify_existing(root,req.get('mode') or None,req.get('waveform') or None,
                            req.get('vector_csv') or None,req.get('period_ns') or None,req.get('vdd') or None,
                            float(req.get('sample_fraction') or .65),bool(req.get('write_report',False)))});return
                    if action=='formal-existing':
                        if not req.get('workspace'):raise CircuitError('Choose an existing workspace directory')
                        explicit=decode_file(req.get('cv'),tmp) if req.get('cv') else None
                        self.reply({'ok':True,**prove_existing_schematic(req['workspace'],explicit)});return
                    if action=='analyze-existing':
                        if not req.get('workspace'):raise CircuitError('Choose an existing workspace directory')
                        self.reply({'ok':True,**analyze_existing(req['workspace'])});return
                    if action=='add-testbench':
                        if not req.get('workspace'):raise CircuitError('Choose an existing Xschem workspace directory')
                        self.reply({'ok':True,**add_testbench(req['workspace'],cv,cfg,req.get('mode') or 'quick',
                            req.get('module') or None,bool(req.get('overwrite',False)))});return
                    if action=='compare':
                        loc=[]
                        if req.get('cell_dir'):loc.append(Path(req['cell_dir']).expanduser())
                        if req.get('cells_zip'):
                            z=decode_file(req['cells_zip'],tmp);dest=tmp/'comparison_cells';dest.mkdir()
                            secure_unzip(z.read_bytes(),dest);loc.append(dest)
                        variants=req.get('variants')
                        result=compare_variants(cv,loc,req.get('out') or str(LEGACY_OUTPUT),cfg,variants)
                        token=secrets.token_urlsafe(18);DOWNLOADS[token]=Path(result['zip'])
                        result['download']='/api/download/'+token
                        self.reply({'ok':True,**result});return
                    if action=='package-existing':
                        if not req.get('workspace'):raise CircuitError('Choose an existing workspace directory')
                        result=package_existing(req['workspace'],req.get('out') or None,bool(req.get('include_waveforms',False)))
                        token=secrets.token_urlsafe(18);DOWNLOADS[token]=Path(result['zip'])
                        result['download']='/api/download/'+token
                        self.reply({'ok':True,**result});return
                    raise CircuitError('Unknown step: '+str(action))
                if path=='/api/build':
                    cv=decode_file(req.get('cv'),tmp)
                    if not cv:raise CircuitError('Choose a CircuitVerse file first')
                    paths=[]
                    cell_dir=req.get('cell_dir','').strip()
                    if cell_dir:paths.append(Path(cell_dir).expanduser())
                    data=req.get('cells_zip')
                    if data:
                        p=decode_file(data,tmp)
                        dest=tmp/'cells';dest.mkdir()
                        secure_unzip(p.read_bytes(),dest);paths.append(dest)
                    cfg=req.get('config') or {}
                    if req.get('reference_file'):
                        ref=decode_file(req['reference_file'],tmp)
                        if not cfg.get('reference'):cfg['reference']={}
                        cfg['reference']['file']=str(ref)
                    out=Path(req.get('out') or str(LEGACY_OUTPUT)).expanduser()
                    result=build_project(cv,paths,out,cfg,overwrite=bool(req.get('overwrite')),zip_project=True)
                    if result.get('zip'):
                        token=secrets.token_urlsafe(18)
                        DOWNLOADS[token]=Path(result['zip'])
                        result['download']='/api/download/'+token
                    else:
                        result['download']=None
                    self.reply({'ok':True,**result});return
                if path=='/api/ai':
                    target=tmp/'ai_generated.cv'
                    result=generate_ai(str(req.get('prompt','')),str(req.get('model') or 'gpt-6.2-sol'),str(req.get('api_key') or ''),target)
                    out=Path(req.get('out') or str(LEGACY_OUTPUT)).expanduser()
                    out.mkdir(parents=True,exist_ok=True)
                    persistent=out/(str(req.get('filename') or 'ai_generated').replace('/','_')+'.cv')
                    if persistent.exists():persistent=out/(persistent.stem+'_'+secrets.token_hex(3)+'.cv')
                    persistent.write_bytes(target.read_bytes())
                    token=secrets.token_urlsafe(18);DOWNLOADS[token]=persistent
                    self.reply({'ok':True,**result,'path':str(persistent),'download':'/api/download/'+token});return
                self.reply({'error':'Unknown endpoint'},404)
        except (CircuitError,ValueError,KeyError,FileNotFoundError,zipfile.BadZipFile) as e:
            self.reply({'ok':False,'error':str(e)},400)
        except Exception as e:
            # Do not print API keys; show succinct error without raw request body.
            self.reply({'ok':False,'error':f'{type(e).__name__}: {e}'},500)


def serve(host='127.0.0.1',port=8765,browser=True):
    server=ThreadingHTTPServer((host,port),Handler)
    print(f'LogicForge Studio running at http://{host}:{server.server_port}',flush=True)
    print('Only connections from this computer are accepted. Ctrl+C stops the app.',flush=True)
    if browser:threading.Timer(.4,lambda:webbrowser.open(f'http://{host}:{server.server_port}')).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

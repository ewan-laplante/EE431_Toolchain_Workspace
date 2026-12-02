#!/usr/bin/env python3
"""Import an actual DRC=0, LVS-matched completed eight-bit macro from a sibling Docker workspace.
No generated/old partial checkpoint is accepted. No source 8-bit files are modified.
"""
from pathlib import Path
import argparse, csv, hashlib, json, re, shutil, sys

CELL_NAMES=('AND','OR','XOR','NAND','NOR','inverter')
LOWER_NAME='Sklansky_8bit_Combined.mag'
HERE=Path(__file__).resolve().parent
WORK=HERE.parent.parent

def fail(cond,why):
    if not cond: raise RuntimeError(why)

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def instances(path):
    names={}
    for line in path.read_text().splitlines():
        match=re.match(r'^use\s+(\S+)\s+(\S+)$',line)
        if match:
            cell,inst=match.groups()
            fail(inst not in names, 'Duplicate physical instance '+inst)
            names[inst]=cell
    return names

def main():
    ap=argparse.ArgumentParser()
    # Search ancestor directories because the user may keep 16-bit inside a nested workspace.
    candidates=[p/'Sklansky_8bit_Adder'/'workspace' for p in WORK.parents]
    default8=next((p for p in candidates if p.is_dir()), candidates[2])
    ap.add_argument('--eight-workspace',type=Path,default=default8)
    ap.add_argument('--verified-run',type=Path)
    args=ap.parse_args()
    eight=args.eight_workspace.resolve()
    # Full16's xLOW8 must be the exact lower8 Xschem schematic used by the
    # original LVS-verified project. Never mix incompatible circuit revisions.
    parent8=eight/'sch'/'Sklansky_8bit_custom_SKY130.sch'
    nested8=WORK/'sch'/'Sklansky_8bit_custom_SKY130.sch'
    fail(parent8.is_file() and nested8.is_file() and sha(parent8)==sha(nested8),
         'The 16-bit lower8 Xschem is not identical to the verified 8-bit project; reconcile schematics first')
    completed=eight/'magic'/'completed_8bit'
    runs=eight/'magic'/'verification'/'runs'
    run=(args.verified_run.resolve() if args.verified_run else
         runs/'eight_20261202_042729_vdd_fullanchors')
    final=run/'final_lvs'
    lower=completed/LOWER_NAME
    if not lower.is_file(): lower=final/LOWER_NAME
    fail(lower.is_file(),f'Finished 8-bit layout missing: {lower}')
    drc=final/'magic_final.log';lvs=final/'lvs_report.txt'
    if not drc.is_file():drc=completed/'magic_final.log'
    if not lvs.is_file():lvs=completed/'lvs_report.txt'
    fail(drc.is_file() and re.search(r'INDEPENDENT_FINAL_DRC:\s*0\b',drc.read_text()),
         'Missing independent full-layout zero-DRC evidence for 8-bit macro')
    fail(lvs.is_file() and re.search(r'Final result:\s*Circuits match uniquely\.',lvs.read_text(),re.I),
         'Missing unique Netgen LVS match for the 8-bit macro')
    if (final/LOWER_NAME).is_file():
        fail(sha(final/LOWER_NAME)==sha(lower),'Completed layout differs from LVS-verified layout')
    physical=instances(lower)
    fail(len(physical)==54,f'Expected 54 placed lower gates; found {len(physical)}')
    full_gate_csv=run/'placement_map.csv'
    fail(full_gate_csv.is_file(),'Need original verified 8-bit placement_map.csv at '+str(full_gate_csv))
    with full_gate_csv.open(newline='') as f:rows=list(csv.DictReader(f))
    fail(len(rows)==54 and {r['magic_instance']:r['cell'] for r in rows}==physical,
         'Original 54-gate physical instance mapping does not match verified 8-bit layout')
    cell_sources={}
    for cell in CELL_NAMES:
        possible=[completed/(cell+'.mag'),final/(cell+'.mag'),run/(cell+'.mag')]
        src=next((p for p in possible if p.is_file()),None)
        fail(src is not None,'Missing verified gate master '+cell+'.mag')
        if (final/(cell+'.mag')).is_file():
            fail(sha(src)==sha(final/(cell+'.mag')),f'{cell} differs from LVS-verified master')
        cell_sources[cell]=src
    dest=WORK/'magic'/'blocks'/'lower8'
    dest.mkdir(parents=True,exist_ok=True)
    expected={LOWER_NAME:lower,'placement_map.csv':full_gate_csv,
              'magic_final.log':drc,'lvs_report.txt':lvs}
    expected.update({c+'.mag':v for c,v in cell_sources.items()})
    # Do not silently overwrite a different staged macro. Instead fail closed.
    for name,src in expected.items():
        target=dest/name
        fail(not target.is_file() or sha(target)==sha(src),
             f'Existing staged file differs: {target}; archive/remove it explicitly before reimport')
    for name,src in expected.items():shutil.copy2(src,dest/name)
    cells=WORK/'magic'/'cells';cells.mkdir(parents=True,exist_ok=True)
    for cell,src in cell_sources.items():
        # Preserve any differing pre-existing 16-bit gate master rather than
        # silently destroying the user's original custom cell layout.
        active=cells/(cell+'.mag')
        if active.is_file() and sha(active)!=sha(src):
            backup=WORK/'magic'/'cells_pre_verified8_import'
            backup.mkdir(exist_ok=True)
            saved=backup/(cell+'.mag')
            fail(not saved.is_file() or sha(saved)==sha(active),
                 'Previous custom-cell backup differs: '+str(saved))
            if not saved.is_file():shutil.copy2(active,saved)
        shutil.copy2(src,active)
    origin={
        'status':'IMPORTED_DRC_0_LVS_MATCH','source_8bit_workspace':str(eight),
        'verified_run':str(run),'lower_layout_sha256':sha(lower),
        'masters_sha256':{c:sha(src) for c,src in cell_sources.items()},
        'gate_count':54,'source_placement_map_sha256':sha(full_gate_csv),
    }
    (dest/'import_manifest.json').write_text(json.dumps(origin,indent=2)+'\n')
    # Preserve exact source router as a reference; do not claim it is directly reusable for 16 bits.
    source_router=eight/'magic'/'router'
    ref_router=HERE/'reference_8bit_router'
    ref_router.mkdir(exist_ok=True)
    for name in ('route_8bit.py','power_maze.py','shared.py','layout_data.py',
                 'spice_check.py','contact_recipe.py'):
        path=source_router/name
        if path.is_file(): shutil.copy2(path,ref_router/name)
    print('PASS: Imported exact LVS-verified 8-bit macro and its 54-gate placement map')
    print('TARGET:',dest)
    print('SHA256:',origin['lower_layout_sha256'])
    print('SOURCE ROUTER:',ref_router)
    print('Original 8-bit workspace unchanged.')

if __name__=='__main__':
    try:main()
    except (RuntimeError,OSError,ValueError) as ex:
        print('IMPORT STOPPED:',ex,file=sys.stderr);raise SystemExit(2)

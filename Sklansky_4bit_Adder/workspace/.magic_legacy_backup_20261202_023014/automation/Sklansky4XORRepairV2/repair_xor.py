#!/usr/bin/env python3
"""Attempt a DRC+extraction-gated contact repair to a *copy* of a Sklansky XOR.

SKY130A, the user-provided six-cell library and 22-cell placement only.
No changes to the user's source run, original cells, or completed signal route.
No global power routing or full-adder LVS is claimed.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from layout_data import read_layout, read_placement, TOP
from power_preflight import (
    TOP_IO, LIBS, OTHER, ALL_IO, INTERNAL, RC,
    assertions, patch_xor, sha, audit_xor_power,
    audit_xor_logic, verify_signal_io,
)

HERE = Path(__file__).resolve().parent

# All coordinates are in the supplied XOR.mag file's native 100-units/um grid.
# Previous V1 contacts at y=660..710 landed on the first NAND OUTPUT network
# (NAND_0/Y == NAND_2/A), NOT on XOR A.  Never reuse those candidates.
#
# Actual XOR A local-interconnect segment: x=150..780, y=480..520.
# NAND_0 A poly after +0,+950 transform: x=100..150, y=450..900.
# A new local-interconnect bridge is necessary to bring XOR A onto the poly
# surface around y=500; a polycont then creates the electrical transition.
# NAND_0 output LI occupies x<=100 at y>=550 and top XOR output LI is y>=650;
# candidate bridges must remain below y=535 and keep required spacing.
#
# (polycont rectangle, NEW top-level locali bridge rectangle).
# These are CANDIDATES, not DRC-certified. Sky130 Magic must accept one.
CANDIDATES = (
    ((110, 490, 140, 510), (100, 475, 210, 525)),
    ((110, 485, 140, 505), (100, 470, 210, 520)),
    ((110, 495, 140, 515), (100, 480, 210, 530)),
    ((112, 490, 138, 510), (102, 475, 220, 525)),
    ((110, 487, 140, 513), (100, 472, 220, 528)),
    ((112, 488, 138, 512), (100, 473, 210, 527)),
    ((110, 480, 140, 500), (100, 470, 205, 525)),
    ((112, 495, 138, 515), (100, 475, 210, 530)),
)

EXPECTED_XOR_SOURCE = sha(HERE / 'input' / 'XOR.mag')


def inside(r, outer):
    return outer[0] <= r[0] and outer[1] <= r[1] and r[2] <= outer[2] and r[3] <= outer[3]


def overlap(r, other):
    return r[0] < other[2] and other[0] < r[2] and r[1] < other[3] and other[1] < r[3]


def validate_contact_geometry(xor_file: Path, nand_file: Path, contact, bridge):
    """Conservative preflight: never place contact on NAND_0's output LI.

    These checks do not replace Magic DRC or electrical extraction.
    """
    labels, top = read_layout(xor_file)
    _, nand = read_layout(nand_file)
    assertions(all(isinstance(i,int) for r in (contact,bridge) for i in r)
               and all(r[0]<r[2] and r[1]<r[3] for r in (contact,bridge)),
               'Invalid contact/bridge dimensions')
    assertions(inside(contact,bridge), 'Contact must be enclosed by added locali bridge')
    assertions(contact[1]>=465 and contact[3]<=535 and bridge[3]<=535,
               'Contact or bridge outside selected XOR A access region')
    assertions('A' in labels and len(labels['A'])==1 and labels['A'][0].layer=='locali',
               'Missing unique XOR A local interconnect label')
    a_label=labels['A'][0]
    ax=(a_label.x1+a_label.x2)//2
    ay=(a_label.y1+a_label.y2)//2
    a_segments=[r for r in top.get('locali',())
                if r[0]<=ax<r[2] and r[1]<=ay<r[3]]
    assertions(len(a_segments)==1, 'Could not isolate the actual XOR A locali segment')
    a_segment=a_segments[0]
    assertions(a_segment==(150,480,780,520),
               f'Unknown XOR A segment {a_segment}; stop and inspect')
    assertions(overlap(bridge,a_segment), 'Bridge does not touch actual XOR A net')
    assertions(not any(overlap(bridge,r) for r in top.get('locali',()) if r!=a_segment),
               'Bridge overlaps other XOR local-interconnect paint')
    # Validate the actual NAND_0 transform and ensure contact is on its A poly.
    text=xor_file.read_text()
    match=re.search(
        r'(?m)^use NAND\s+NAND_0\s*\n(?:timestamp\s+\d+\s*\n)?transform\s+1\s+0\s+(-?\d+)\s+0\s+1\s+(-?\d+)',
        text)
    assertions(match is not None, 'Unexpected NAND_0 transform; stop before editing')
    tx,ty=map(int,match.groups())
    assertions((tx,ty)==(0,950),f'Unexpected NAND_0 offset {(tx,ty)}')
    poly=[(a+tx,b+ty,c+tx,d+ty) for a,b,c,d in nand.get('poly',())]
    a_poly=[r for r in poly if r[0]==100 and r[2]==150 and r[1]<=450 and r[3]>=900]
    assertions(len(a_poly)==1 and inside(contact,a_poly[0]),
               f'Contact {contact} not inside NAND_0/A input poly')
    assertions(not any(overlap(bridge,(a+tx,b+ty,c+tx,d+ty))
                       for a,b,c,d in nand.get('locali',())),
               'Bridge overlaps electrically unrelated NAND_0 local interconnect')
    # Avoid LI spacing hazards near the transistor-local connections.
    for a,b,c,d in nand.get('locali',()):
        r=(a+tx,b+ty,c+tx,d+ty)
        dx=max(0,r[0]-bridge[2],bridge[0]-r[2])
        dy=max(0,r[1]-bridge[3],bridge[1]-r[3])
        assertions(dx*dx+dy*dy>=17*17,
                   f'Bridge too close to existing NAND_0 local interconnect {r}')
    return {
        'candidate_contact':list(contact), 'added_locali_bridge':list(bridge),
        'NAND_0_transform':[tx,ty], 'verified_xor_A_segment':list(a_segment),
        'verified_nand0_A_poly':list(a_poly[0]),
        'note':'Geometric checks only; Magic DRC and extracted logic required.'
    }


def patch_contact(src: Path,dest:Path,nand_file:Path,contact,bridge):
    geometry=validate_contact_geometry(src,nand_file,contact,bridge)
    raw=src.read_text()
    assertions(raw.count('<< polycont >>')==1 and raw.count('<< locali >>')==1,
               'Unexpected XOR layout layer sections')
    contact_line='rect '+' '.join(map(str,contact))
    bridge_line='rect '+' '.join(map(str,bridge))
    assertions(contact_line not in raw and bridge_line not in raw,
               'New geometry already present')
    # Insert rect just before the *next* layer delimiter, within respective layer.
    raw=raw.replace('<< locali >>',contact_line+'\n<< locali >>',1)
    raw=raw.replace('<< metal1 >>',bridge_line+'\n<< metal1 >>',1)
    dest.write_text(raw)
    restored=dest.read_text().replace(contact_line+'\n','',1).replace(bridge_line+'\n','',1)
    assertions(restored==src.read_text(),'Contact edit changed unexpected XOR geometry')
    geometry['inserted_contact']=contact_line
    geometry['inserted_bridge']=bridge_line
    return geometry


def allocate(base):
    base.mkdir(parents=True, exist_ok=True)
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
    for n in range(100):
        p=base / (f'repair_{stamp}' + (f'_{n}' if n else ''))
        if not p.exists():
            p.mkdir()
            return p
    raise ValueError('Could not allocate output directory')


def magic_check(folder, cell, output_spice, magic_bin, magicrc, timeout):
    """Run a separate Magic process, avoiding stale DRC/extraction state."""
    tcl = ('\n'.join((
        f'load {cell}',
        'select top cell',
        'expand',
        'drc style drc(full)',
        'drc catchup',
        'puts "XOR_REPAIR_DRC: [drc list count total]"',
        'if {[drc list count total] > 0} {',
        '    puts "XOR_REPAIR_FIRST_ERROR: [drc list find 1]"',
        '}',
        'extract all',
        'ext2spice lvs',
        f'ext2spice -o {output_spice}',
        'puts "XOR_REPAIR_EXTRACTION_DONE"',
        'quit -noprompt',
    )) + '\n')
    log=folder / (cell + '_magic.log')
    try:
        p=subprocess.run([magic_bin, '-dnull','-noconsole','-rcfile',str(magicrc)],
                         cwd=folder,input=tcl,stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT,text=True,timeout=timeout,check=False)
        log.write_text(p.stdout)
        exitcode=p.returncode
    except subprocess.TimeoutExpired as err:
        log.write_text('Magic timed out: '+str(err)+'\n')
        exitcode=-999
    output=log.read_text(errors='replace')
    counts=re.findall(r'XOR_REPAIR_DRC:\s*(\d+)',output)
    spice=folder/output_spice
    drc=int(counts[-1]) if counts else None
    return {
        'passed': exitcode==0 and drc==0 and
                  'XOR_REPAIR_EXTRACTION_DONE' in output and spice.is_file(),
        'return_code': exitcode, 'drc': drc, 'spice':str(spice) if spice.is_file() else None,
        'first_error': (re.findall(r'XOR_REPAIR_FIRST_ERROR:\s*(.*)', output) or [None])[-1],
        'log':str(log),
    }


def validate_seed(seed):
    assertions(seed.is_dir(),f'Seed run does not exist: {seed}')
    progress=json.loads((seed/'io_progress.json').read_text())
    assertions(progress.get('status') == 'ALL_13_SIGNAL_PORTS_EXTRACTED',
               'Seed must be the completed 13-port I/O run')
    assertions(set(progress.get('accepted_ports',())) == set(ALL_IO),
               'Expected all 13 top-level I/O signal ports')
    assertions(progress.get('internal_signal_nets_verified') == 17,
               'Expected all 17 internal signal routes')
    files=[f'{name}.mag' for name in LIBS] + list(OTHER) + [f'{TOP_IO}.mag']
    for f in files:
        assertions((seed/f).is_file(), f'Missing seed file {f}')
    for f in [f'{name}.mag' for name in LIBS]+list(OTHER):
        assertions(sha(seed/f)==sha(HERE/'input'/f),
                   f'Seed source differs from expected verified input: {f}')
    assertions(sha(seed/'XOR.mag')==EXPECTED_XOR_SOURCE,
               'Unexpected XOR master version')
    assertions(read_placement(seed/f'{TOP_IO}.mag')==read_placement(seed/f'{TOP}.mag'),
               'Gate placement changed since verification')
    return files


def write_report(folder, report):
    (folder/'repair_report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')


def main(argv=None):
    parser=argparse.ArgumentParser(description='Safe two-shape XOR A-contact repair with Magic DRC + extraction gates')
    parser.add_argument('--seed-run',type=Path,required=True,
                        help='Previous completed I/O run containing Sklansky_4bit_IO_Routed.mag')
    parser.add_argument('--max-candidates',type=int,default=len(CANDIDATES))
    parser.add_argument('--magicrc',type=Path,default=RC)
    parser.add_argument('--timeout',type=int,default=180)
    parser.add_argument('--output',type=Path,default=HERE/'runs')
    parser.add_argument('--prepare-only',action='store_true',
                        help='Generate contact candidate copies but do not claim verification')
    args=parser.parse_args(argv)
    try:
        seed=args.seed_run.resolve()
        files=validate_seed(seed)
        assertions(1<=args.max_candidates<=len(CANDIDATES),
                   f'max-candidates must be 1..{len(CANDIDATES)}')
        run=allocate(args.output.resolve())
        report={'status':'UNVERIFIED','seed':str(seed),
                'created':datetime.now().isoformat(timespec='seconds'),
                'original_top_sha256':sha(seed/f'{TOP_IO}.mag'),
                'original_xor_sha256':sha(seed/'XOR.mag'),
                'candidate_attempts':[],'selected_candidate':None,
                'power_routed':False,'full_lvs_passed':False,
                'note':'Only candidate XOR master repair; no global power routing or full LVS.'}
        write_report(run,report)
        print(f'RUN: {run}',flush=True)
        print('SOURCE: 22 placements; 17 internal routes and 13 I/O signal ports accepted.',flush=True)
        print('ORIGINAL FILES: not modified; every candidate is in its own folder.',flush=True)
        magic_bin=shutil.which('magic')
        rc=args.magicrc.resolve()
        if not args.prepare_only:
            assertions(magic_bin is not None and rc.is_file(), 'Magic or sky130A.magicrc missing')
        for idx,(contact,bridge) in enumerate(CANDIDATES[:args.max_candidates],1):
            work=run/f'candidate_{idx:02d}'
            work.mkdir()
            for f in files:
                shutil.copy2(seed/f,work/f)
            # Work on new XOR master, preserve other five gate masters and top-level layout.
            orig=work/'XOR_original.mag'
            shutil.copy2(work/'XOR.mag',orig)
            power_edits=patch_xor(orig,work/'XOR_power_only.mag')
            contact_data=patch_contact(work/'XOR_power_only.mag',work/'XOR.mag',work/'NAND.mag',contact,bridge)
            assertions(sha(work/f'{TOP_IO}.mag')==report['original_top_sha256'],
                       'Original top-level routes were modified unexpectedly')
            attempt={'candidate':idx,'contact':list(contact),'locali_bridge':list(bridge),
                     'contact_geometry':contact_data,'power_edits':power_edits,
                     'folder':str(work),'status':'PREPARED_NOT_RUN'}
            report['candidate_attempts'].append(attempt)
            write_report(run,report)
            print(f'CANDIDATE {idx}: polycont {list(contact)}, A-locali bridge {list(bridge)}',flush=True)
            if args.prepare_only:
                continue
            # Verify the 4-NAND XOR itself before retesting the hierarchical adder.
            one=magic_check(work,'XOR','xor_extracted.spice',magic_bin,rc,args.timeout)
            attempt['xor_magic']=one
            if not one['passed']:
                attempt['status']='XOR_DRC_OR_EXTRACTION_FAILED'
                write_report(run,report)
                print(f'  REJECT: isolated XOR DRC={one["drc"]}; {one["first_error"] or "see log"}',flush=True)
                continue
            xp=work/'xor_extracted.spice'
            power=audit_xor_power(xp)
            logic=audit_xor_logic(xp)
            attempt['xor_power']=power
            attempt['xor_logic']=logic
            if not (power['passed'] and logic['passed']):
                attempt['status']='XOR_CONNECTION_FAILED'
                write_report(run,report)
                print(f'  REJECT: XOR logic={logic["issues"]} power={power["issues"]}',flush=True)
                continue
            print('  PASS: isolated XOR DRC=0, four-NAND XOR logic and supplies connected.',flush=True)
            # The master now has a fifth and fourth port; make sure this didn't
            # change one of the previously accepted top-level signal nets.
            whole=magic_check(work,TOP_IO,'full_signal_check.spice',magic_bin,rc,args.timeout)
            attempt['top_magic']=whole
            if not whole['passed']:
                attempt['status']='TOP_DRC_OR_EXTRACTION_FAILED'
                write_report(run,report)
                print(f'  REJECT: full layout DRC={whole["drc"]}; {whole["first_error"] or "see log"}',flush=True)
                continue
            signals=verify_signal_io(work/'full_signal_check.spice',work)
            attempt['signal_check']=signals
            if not signals['passed']:
                attempt['status']='TOP_SIGNAL_CONNECTIONS_CHANGED'
                write_report(run,report)
                print(f'  REJECT: existing signal connections changed: {signals["issues"][:3]}',flush=True)
                continue
            # Save a standalone complete file set.  The .mag top-level layout
            # is identical to the verified one; its referenced XOR master changes.
            accepted=run/'accepted'
            accepted.mkdir()
            for f in files:shutil.copy2(work/f,accepted/f)
            shutil.copy2(accepted/f'{TOP_IO}.mag',accepted/'Sklansky_4bit_IO_Routed_XOR_Repaired.mag')
            shutil.copy2(work/'xor_extracted.spice',accepted/'xor_extracted.spice')
            shutil.copy2(work/'full_signal_check.spice',accepted/'full_signal_check.spice')
            assertions(sha(seed/'XOR.mag')==report['original_xor_sha256'],
                       'Original XOR master was unexpectedly modified')
            assertions(sha(seed/f'{TOP_IO}.mag')==report['original_top_sha256'],
                       'Original I/O routing was unexpectedly modified')
            attempt['status']='ACCEPTED'
            report['status']='XOR_MASTER_REPAIRED_DRC_AND_EXTRACTION_VERIFIED'
            report['selected_candidate']=idx
            report['accepted_layout']=str(accepted/'Sklansky_4bit_IO_Routed_XOR_Repaired.mag')
            write_report(run,report)
            print('  PASS: complete adder DRC=0; 17 internal signal nets + 13 signal ports preserved.',flush=True)
            print(f'ACCEPTED: {report["accepted_layout"]}',flush=True)
            print('NOT YET DONE: global VDD/GND routing; full-adder LVS.',flush=True)
            print(f'REPORT: {run/"repair_report.json"}',flush=True)
            return 0
        if args.prepare_only:
            report['status']='PREPARED_ONLY_NOT_VERIFIED'
            print('PREPARED ONLY: run without --prepare-only to invoke Magic.',flush=True)
        else:
            report['status']='NO_CANDIDATE_PASSED'
            print('STOP: No legal candidate confirmed. Do not power-route or replace the XOR master.',flush=True)
        write_report(run,report)
        print(f'REPORT: {run/"repair_report.json"}',flush=True)
        return 0 if args.prepare_only else 4
    except (OSError,ValueError,KeyError,TypeError,json.JSONDecodeError) as err:
        print(f'ERROR: {err}',file=sys.stderr)
        return 2

if __name__=='__main__':sys.exit(main())

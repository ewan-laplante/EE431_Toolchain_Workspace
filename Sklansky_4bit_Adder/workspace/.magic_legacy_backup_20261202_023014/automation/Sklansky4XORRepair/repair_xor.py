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

# All coordinates in the supplied XOR.mag file's own 100-units/um grid.
# NAND_0 transform is +0,+950; its A gate poly (x=100..150,
# original y=-500..-50) runs through (100..150, 450..900).
# The XOR's A local-interconnect trace occupies x=100..950,y=650..720.
# The two layers overlap but the original design has no polycont there.
# Other verified XOR contacts use 30x20-unit polycont shapes.
CANDIDATE_CONTACTS = (
    (110, 670, 140, 690),
    (110, 665, 140, 695),
    (110, 660, 140, 700),
    (105, 665, 145, 695),
    (105, 660, 145, 700),
    (100, 660, 150, 710),
)

EXPECTED_XOR_SOURCE = sha(HERE / 'input' / 'XOR.mag')


def inside(r, outer):
    return outer[0] <= r[0] and outer[1] <= r[1] and r[2] <= outer[2] and r[3] <= outer[3]


def overlap(r, other):
    return r[0] < other[2] and other[0] < r[2] and r[1] < other[3] and other[1] < r[3]


def validate_contact_geometry(xor_file: Path, nand_file: Path, rect):
    """Only establish geometric plausibility, not DRC or electrical validity."""
    labels, top = read_layout(xor_file)
    _, nand = read_layout(nand_file)
    assertions(all(isinstance(i, int) for i in rect) and rect[0] < rect[2] and rect[1] < rect[3],
               'Invalid contact rectangle')
    assertions(any(inside(rect, p) for p in top.get('locali', ())),
               f'Candidate polycont {rect} not entirely within existing XOR A locali paint')
    # Validate actual NAND_0 poly position after its transform, rather than
    # relying on a freehand location chosen for a different gate version.
    text = xor_file.read_text()
    match = re.search(
        r'(?m)^use NAND\s+NAND_0\s*\n(?:timestamp\s+\d+\s*\n)?transform\s+1\s+0\s+(-?\d+)\s+0\s+1\s+(-?\d+)',
        text,
    )
    assertions(match is not None, 'Unexpected NAND_0 transform; stop before editing')
    tx, ty = map(int, match.groups())
    assertions((tx, ty) == (0, 950), f'Unexpected NAND_0 offset {(tx, ty)}')
    poly = [(a+tx, b+ty, c+tx, d+ty) for a,b,c,d in nand.get('poly', ())]
    assertions(any(inside(rect, r) for r in poly),
               f'Candidate polycont {rect} not entirely inside a NAND_0 poly region')
    # A is on the x=100..150 gate; B on x=-150..-100 gate.  The candidate
    # must be away from NAND_0's input B and the XOR's B wire.
    b_rects = [r for r in poly if r[0] < 0]
    assertions(not any(overlap(rect, b) for b in b_rects), 'Contact touches NAND_0/B polysilicon')
    assertions('A' in labels and 'B' in labels, 'Missing XOR A or B labels')
    return {'candidate_rect': list(rect), 'NAND_0_transform': [tx, ty],
            'locali_rectangles_intersecting': [list(r) for r in top['locali'] if overlap(rect, r)],
            'nand0_poly_rectangles_intersecting': [list(r) for r in poly if overlap(rect, r)]}


def patch_contact(src: Path, dest: Path, nand_file: Path, contact):
    geometry = validate_contact_geometry(src, nand_file, contact)
    raw = src.read_text()
    # Input XOR has a polycont section, so append there.  Do not introduce
    # new poly paths that could short NAND gate inputs.
    assertions(raw.count('<< polycont >>') == 1 and raw.count('<< locali >>') == 1,
               'Unexpected XOR layout layer sections')
    rectangle = 'rect ' + ' '.join(map(str, contact))
    assertions(rectangle not in raw, 'Contact already exists')
    separator = '<< locali >>'
    raw = raw.replace(separator, rectangle + '\n' + separator, 1)
    dest.write_text(raw)
    assertions(dest.read_text().replace(rectangle+'\n', '', 1)==src.read_text(),
               'Contact edit was not isolated to one rectangle')
    geometry['inserted'] = rectangle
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
    parser=argparse.ArgumentParser(description='Safe one-contact XOR repair with Magic DRC + extraction gates')
    parser.add_argument('--seed-run',type=Path,required=True,
                        help='Previous completed I/O run containing Sklansky_4bit_IO_Routed.mag')
    parser.add_argument('--max-candidates',type=int,default=len(CANDIDATE_CONTACTS))
    parser.add_argument('--magicrc',type=Path,default=RC)
    parser.add_argument('--timeout',type=int,default=180)
    parser.add_argument('--output',type=Path,default=HERE/'runs')
    parser.add_argument('--prepare-only',action='store_true',
                        help='Generate contact candidate copies but do not claim verification')
    args=parser.parse_args(argv)
    try:
        seed=args.seed_run.resolve()
        files=validate_seed(seed)
        assertions(1<=args.max_candidates<=len(CANDIDATE_CONTACTS),
                   f'max-candidates must be 1..{len(CANDIDATE_CONTACTS)}')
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
        for idx,contact in enumerate(CANDIDATE_CONTACTS[:args.max_candidates],1):
            work=run/f'candidate_{idx:02d}'
            work.mkdir()
            for f in files:
                shutil.copy2(seed/f,work/f)
            # Work on new XOR master, preserve other five gate masters and top-level layout.
            orig=work/'XOR_original.mag'
            shutil.copy2(work/'XOR.mag',orig)
            power_edits=patch_xor(orig,work/'XOR_power_only.mag')
            contact_data=patch_contact(work/'XOR_power_only.mag',work/'XOR.mag',work/'NAND.mag',contact)
            assertions(sha(work/f'{TOP_IO}.mag')==report['original_top_sha256'],
                       'Original top-level routes were modified unexpectedly')
            attempt={'candidate':idx,'contact':list(contact),
                     'contact_geometry':contact_data,'power_edits':power_edits,
                     'folder':str(work),'status':'PREPARED_NOT_RUN'}
            report['candidate_attempts'].append(attempt)
            write_report(run,report)
            print(f'CANDIDATE {idx}: polycont {list(contact)}',flush=True)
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

#!/usr/bin/env python3
"""Audit and optionally update exact old 4-NAND XOR.mag copies.

Only the known broken master hash is eligible. All replacements are backed up
in verification/xor_backups. No unrelated edits or unknown variants are touched.
"""
import argparse
from datetime import datetime
import hashlib
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
BAD='75544881d768b4fae2e475b54ccb71e0c3157e54fdfb98a7231ddf68f10fba1d'
GOOD='87f14387af3b87c3f6e626f86af68193c0177132e0034442c7f97cb9df30b152'

def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('workspace_root',type=Path,help='Directory to scan for XOR.mag copies')
    p.add_argument('--apply',action='store_true',help='Replace ONLY the exact outdated master, after backup')
    a=p.parse_args()
    verified=HERE.parent/'cells/XOR.mag'
    if not verified.is_file() or hashfile(verified)!=GOOD:
        sys.exit('ERROR: The local corrected XOR master does not match the verified SHA-256')
    root=a.workspace_root.expanduser().resolve()
    if not root.is_dir():sys.exit('No such directory: '+str(root))
    stale=[];good=[];other=[]
    for f in sorted(root.rglob('XOR.mag')):
        if any(x in f.parts for x in ('runs','checkpoints','trials','attempt_logs','candidate_01',
                                     'Sklansky4IncrementalRouter','Sklansky4IORouter','Sklansky4PowerRouter',
                                     'Sklansky4XORRepairV2','Sklansky4XORPreflight')):
            continue
        h=hashfile(f)
        if h==BAD:stale.append(f)
        elif h==GOOD:good.append(f)
        else:other.append((f,h))
    for f in stale:print('OUTDATED:',f)
    for f in good:print('CORRECT: ',f)
    for f,h in other:print('UNKNOWN (not touched):',f,h)
    print(f'SUMMARY: outdated={len(stale)} correct={len(good)} unknown={len(other)}')
    if a.apply and stale:
        backup=HERE/'xor_backups'/datetime.now().strftime('%Y%m%d_%H%M%S')
        for f in stale:
            relative=f.relative_to(root)
            old=backup/relative
            old.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(f,old)
            tmp=f.with_name(f.name+'.incoming')
            shutil.copy2(verified,tmp)
            if hashfile(f)!=BAD:
                tmp.unlink(missing_ok=True)
                sys.exit('Original XOR changed while updating; stop: '+str(f))
            tmp.replace(f)
            print('UPDATED:',f)
        print('Backups:',backup)
        print('NOTE: Existing saved layouts still refer to their local master snapshots. Re-run DRC/LVS for updated projects.')
    elif not a.apply:
        print('SCAN ONLY: use --apply to back up and replace the exact known faulty master.')
    return 0

if __name__=='__main__':sys.exit(main())

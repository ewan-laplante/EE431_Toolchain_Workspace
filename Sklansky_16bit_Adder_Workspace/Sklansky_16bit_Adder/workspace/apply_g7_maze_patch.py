#!/usr/bin/env python3
"""Guarded installer for the 16-bit G7_0 cross-block fanout maze fallback."""
from pathlib import Path
from datetime import datetime
import hashlib
import shutil
import sys
import tempfile

ORIGINAL_SHA256 = '45e89c718cb14f2abba9adb4576a95c20dc1e25506b464983b390723565797b5'
PATCHED_SHA256 = '13b873fbe3ca1ab5f1efc64d713644cd84cdfe5346c406befec4da450736a374'

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ws = Path.cwd().resolve()
    dest = ws / 'magic/pnr16/router'
    payload = Path(__file__).resolve().parent / 'patch_payload'
    assert ws.name == 'workspace', f'Run from the 16-bit workspace directory: {ws}'
    assert dest.is_dir(), f'Expected 16-bit router not found: {dest}'
    router = dest / 'route_16bit.py'
    assert router.is_file(), 'Missing current route_16bit.py'
    current = digest(router)
    if current == PATCHED_SHA256:
        print('Already patched; no source files changed.')
        return 0
    if current != ORIGINAL_SHA256:
        print('STOP: route_16bit.py differs from the uploaded version.')
        print('Expected:', ORIGINAL_SHA256)
        print('Actual:  ', current)
        print('No files modified. Share this output to reconcile changes.')
        return 2
    expected = [payload/'route_16bit.py', payload/'signal_maze.py', payload/'test_signal_maze.py']
    if not all(p.is_file() for p in expected) or digest(expected[0])!=PATCHED_SHA256:
        print('STOP: Patch payload incomplete or incorrect; no files modified.')
        return 2
    for p in expected:
        compile(p.read_text(),str(p),'exec')
    for basename in ('signal_maze.py','test_signal_maze.py'):
        installed = dest / basename
        if installed.exists() and digest(installed)!=digest(payload/basename):
            print(f'STOP: Existing {installed} differs; no files modified.')
            return 2
    backup = router.with_name(router.name+'.before_g7maze_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
    shutil.copy2(router,backup)
    for basename in ('route_16bit.py','signal_maze.py','test_signal_maze.py'):
        shutil.copy2(payload/basename,dest/basename)
    print('PASS: Installed cross-block G7_0 signal maze fallback.')
    print('Backup:',backup)
    print('Router SHA256:',digest(router))
    print('No placement, checkpoint, or 8-bit source files modified.')
    return 0

if __name__ == '__main__':sys.exit(main())

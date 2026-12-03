#!/usr/bin/env python3
"""Stream ngspice wrdata and verify each vector at its settled sample point.

Streaming avoids loading millions of analog samples into RAM on exhaustive
runs. This checks voltages against the saved CSV; whether the expected
values form an independent specification is recorded in docs/cv_audit.json.
"""
import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def verify(mode, path):
    modes = json.loads((ROOT / 'docs/sim_modes.json').read_text())
    if mode not in modes:
        raise ValueError(f'Unknown simulation mode {mode!r}; available: {", ".join(modes)}')
    spec = modes[mode]
    pins = spec['inputs'] + spec['outputs']
    with (ROOT / 'docs' / spec['vector_file']).open(newline='') as f:
        rows = list(csv.DictReader(f))
    if len(rows) != spec['cases'] or not rows:
        raise ValueError('Expected-vector CSV case count mismatch')
    for i, row in enumerate(rows):
        for pin in pins:
            if row.get(pin) not in ('0', '1'):
                raise ValueError(f'CSV vector {i}: expected binary 0/1 for {pin}')
    vdd = float(spec['vdd'])
    period = float(spec['period_ns']) * 1e-9
    if not math.isfinite(vdd) or not math.isfinite(period) or vdd <= 0 or period <= 0:
        raise ValueError('Invalid VDD or vector period in simulation metadata')
    sample_index = 0
    previous = None
    count = 0
    last_time = None
    with Path(path).open() as f:
        for line_no, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                values = [float(token.replace('D', 'e').replace('d', 'e'))
                          for token in line.split()]
            except ValueError:
                # ngspice may include a textual vector-name header.
                continue
            if len(values) != len(pins) + 1:
                raise ValueError(f'Waveform line {line_no}: found {len(values)} numeric columns, '
                                 f'expected {len(pins)+1}')
            if not all(math.isfinite(value) for value in values):
                raise ValueError(f'Waveform line {line_no}: NaN or infinite voltage/time')
            current_time = values[0]
            if last_time is not None and current_time <= last_time:
                raise ValueError(f'Waveform line {line_no}: non-increasing time')
            last_time = current_time
            count += 1
            if previous is not None:
                while sample_index < len(rows):
                    target = (sample_index + .65) * period
                    if target > current_time:
                        break
                    if target < previous[0]:
                        raise ValueError(f'Waveform missing sample for vector {sample_index}')
                    alpha = (target - previous[0]) / (current_time - previous[0])
                    measured = [a + alpha * (b - a)
                                for a, b in zip(previous[1:], values[1:])]
                    floating = [pin for pin, voltage in zip(pins, measured)
                                if vdd * .25 < voltage < vdd * .75]
                    if floating:
                        raise AssertionError(f'Vector {sample_index}: unsettled pins {floating[:10]}')
                    observed = {pin: int(voltage >= vdd / 2)
                                for pin, voltage in zip(pins, measured)}
                    bad = {pin: (int(rows[sample_index][pin]), observed[pin])
                           for pin in pins if int(rows[sample_index][pin]) != observed[pin]}
                    if bad:
                        raise AssertionError(f'Vector {sample_index}: expected/observed mismatch {bad}')
                    sample_index += 1
                if sample_index == len(rows):
                    break
            previous = values
    if count < 2 or sample_index != len(rows):
        raise ValueError(f'Waveform ended early: verified {sample_index}/{len(rows)} vectors')
    audit = json.loads((ROOT / 'docs/cv_audit.json').read_text())
    basis = 'independent reference' if audit.get('independent_reference') else 'CV netlist model only'
    print(f'PASS: {len(rows)} transistor-level {mode} vectors match {basis}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('waveform', type=Path)
    parser.add_argument('--mode', required=True)
    args = parser.parse_args()
    verify(args.mode, args.waveform)

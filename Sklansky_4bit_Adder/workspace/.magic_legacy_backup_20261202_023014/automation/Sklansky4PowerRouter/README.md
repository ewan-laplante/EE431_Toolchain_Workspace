# Sklansky 4-bit: experimental incremental VDD/GND router (SKY130A)

This is the **next step after Sklansky4XORRepairV2**. The input must be the **accepted** repaired XOR run that passed independent NAND topology, VDD/GND pin extraction, 17 internal nets, 13 signal ports, and Magic DRC.

## Safety

- Operates on fresh **copies** of all six Magic masters and the 22-gate signal-routed top. Neither the original 13-port layout nor the accepted repaired XOR is overwritten.
- Does **not** modify `XOR.mag` further. Requires the exact experimentally verified A-contact bridge and corrected power labels from XORRepairV2.
- Each proposed connection must pass fresh Magic **drc(full)**, `ext2spice lvs` extraction, all 17 internal net checks, all 13 operand/output port checks, no signal shorts, and all previously accepted supply-pin connections.
- Successful taps are checkpointed under `runs/power_*/checkpoints/`. Unsuccessful candidates do **not** replace the accepted `.mag`.
- **This is not full LVS, full physical signoff, power integrity verification, timing verification, or tapeout clearance.** It connects 44 gate supply terminals (22 VDD + 22 GND) and creates two top-level power ports.
- `magic` and the `sky130A.magicrc` must be present in the user's EE431 Docker environment. Not physically verified in the authoring environment.

## Install

Download `Sklansky4PowerRouter.zip` into the same `magic/automation` directory as `Sklansky4XORRepairV2`, then inside Docker:

```sh
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace/magic/automation
unzip -n Sklansky4PowerRouter.zip
cd Sklansky4PowerRouter
```

## First two power connections

```sh
REPAIR=../Sklansky4XORRepairV2/runs/repair_20261202_020617
ls -l "$REPAIR/accepted/XOR.mag" "$REPAIR/accepted/Sklansky_4bit_IO_Routed_XOR_Repaired.mag"
bash run.sh --repair-run "$REPAIR" --execute --max-connections 2 --max-candidates 20
```

Expected attempt order: `G0/VDD` then `G0/GND`. Results depend on the installed Magic tech and existing routing. A failure is diagnostic, not an instruction to change verified cells.

```sh
RUN=$(find runs -maxdepth 1 -type d -name 'power_*' | sort | tail -n 1)
python3 -m json.tool "$RUN/power_progress.json" | head -n 100
```

**If the first two taps pass**, continue:

```sh
bash run.sh --repair-run "$REPAIR" --execute --resume "$RUN" --max-connections 42 --max-candidates 20
```

Open the latest accepted checkpoint from inside the run directory:

```sh
cd "$RUN"
magic -rcfile /usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc Sklansky_4bit_Power_Routed
```

Press `v` to fit to screen. Ignore/reject candidates whose Magic DRC or extracted connectivity checks fail; debugging information is in `trials/*` and `power_progress.json`.

## Geometry and algorithm

At each supply terminal:

```
gate Metal1 supply pad
  | via1
Metal2 landing
  | via2
Metal3 landing
  | via3
Metal4 tap ------- Metal4 global vertical rail
```

- Uses existing **conductive Metal1** supply pad geometry in `AND.mag`, `OR.mag`, and the corrected `XOR.mag`, transformed into the top-level placement coordinates. Does not trust `space` labels.
- Tries up to 21 contact positions within the metal1 pad, not arbitrary poly or locali positions.
- VDD trunk at x=980 µm, GND trunk at x=-250 µm, separated on Metal4; top-level ports `VDD` and `GND` use index 14 and 15. Both sides have large spatial clearance outside the placed gate core.
- Routes one contact at a time, only committing if new Magic DRC, top port, all signal nets, and supply connectivity checks pass.
- Reports unexpected power-pin contact omissions, cross-signal shorts, supply-rail merges and candidate DRC violations.

## If a candidate fails

Print a concise diagnostic from `power_progress.json` and relevant logs:

```sh
python3 - <<'PY'
import json
from pathlib import Path
run=sorted(Path('runs').glob('power_*'))[-1]
r=json.loads((run/'power_progress.json').read_text())
print('STATUS:',r['status'])
print('ACCEPTED:',len(r['accepted_connections']))
for key,details in r['failures'].items():
    print(key,details)
PY
```

Do **not** replace the verified XOR master or edit the installed SKY130 technology file to suppress errors. Full-adder Netgen LVS against the Xschem reference remains necessary after physical supply routing.

# Sklansky 4-bit XOR repair v2 — correct XOR A access

This is a corrected, **non-destructive** version of the first XOR repair tool.

## Why v1 was rejected

All six v1 candidates placed a poly contact at **y=660..710**. The
local-interconnect strip there carries `NAND_0/Y` (the intermediate `t` net),
NOT the XOR primary `A` input. Magic extraction correctly showed the newly
shorted `NAND_0/A == NAND_0/Y` and rejected the candidates.

The actual XOR `A` LI segment is **x=150..780, y=480..520** and `NAND_0/A`
polysilicon is **x=100..150, y=450..900**. The v2 candidates add **two**
shapes to a *copy* of the XOR master: (1) an LI bridge from the actual A strip
to the NAND_0/A polysilicon; (2) a poly contact over that crossing, around
x=125,y=500. They deliberately avoid the first NAND output LI near y=550+.

The existing successful VDD/GND label correction is retained in the same
candidate copy. The script tests each candidate by invoking SKY130 Magic,
extracting the isolated four-NAND XOR, checking all 9 NAND signal terminals
and both supplies, and then checking full-layout DRC and 17 internal nets and
13 external signal ports. If no geometry passes, **no candidate is accepted**.

This is **experimental**: local Python unit tests do not substitute for your
Docker Magic installation.

## Install

Place `Sklansky4XORRepairV2.zip` in `magic/automation`, then in Docker:

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace/magic/automation
unzip -n Sklansky4XORRepairV2.zip
cd Sklansky4XORRepairV2
SEED=../Sklansky4IORouter_v1_1/Sklansky4IORouter/runs/io_20261202_015139
bash run.sh --seed-run "$SEED"
```

All candidate work is under `runs/repair_YYYYMMDD_HHMMSS/`. The original
seed run and verified source gate files are untouched. **Do not manually
overwrite** the original XOR library from unverified candidate copies.

## Inspect a rejected candidate

```bash
RUN=$(find runs -maxdepth 1 -type d -name 'repair_*' | sort | tail -n 1)
python3 -m json.tool "$RUN/repair_report.json" | head -n 100
grep -E 'XOR_REPAIR_DRC|XOR_REPAIR_FIRST_ERROR' "$RUN"/candidate_01/XOR_magic.log
```

## After acceptance

The full file set is stored at `"$RUN/accepted/"`, including the new `XOR.mag`,
top-level `Sklansky_4bit_IO_Routed_XOR_Repaired.mag` and extracted SPICE files.
Keep the repaired master with the top-level layout and reference the **same
folder** in Magic. Do not power-route until a candidate passes.

Global VDD/GND routing, power-rail integrity, complete Netgen LVS, and full
adder functional verification remain separate steps.

## Unit tests (software only)

```bash
python3 -m unittest discover -s tests -v
```

# CircuitVerse 8-bit extension — verified source and topology review

Source: `original_uploads/8_bit_Sklansky_Tree_Adder_Extension__11_22_2026__12_36_14_PM.cv`

## What the uploaded CV actually contains

The file is **only Bits 4–7**, not a standalone 8-bit adder. It has:

- Inputs: `A4,B4,A5,B5,A6,B6,A7,B7,G3_0,P3_0` (10 independent one-bit inputs).
- Outputs: `S4,S5,S6,S7,G7_0,P7_0` (six one-bit outputs).
- **16 AND**, **8 OR**, **8 XOR** gates (32 total). All gate outputs have unique drivers; all inputs and outputs are connected.
- The 4-bit lower module supplies `G3_0` (lower four-bit carry-out) and `P3_0` (lower group propagate).

## Functional test results

An independent evaluator reconstructed every connection from `allNodes[].connections` and evaluated the raw CircuitVerse gate graph (not a rewritten algebraic implementation):

- **PASS:** all 1,024 combinations of `A4..B7,G3_0,P3_0`, including logically independent `G3_0,P3_0` values.
- **PASS:** all 65,536 combinations of complete A/B eight-bit inputs using the verified lower-four-bit equations.
- `S4..S7` match the upper sum of `A[7:4] + B[7:4] + G3_0`; `G7_0` matches carry-out, and `P7_0` matches the group propagate condition.

`python3 scripts/verify_cv_logic.py` repeats these tests.

## Non-optimal prefix dependencies in the uploaded design

**These do NOT cause incorrect addition**, but can undermine the low-delay goal of a Sklansky adder:

1. Gate labeled `G 5:0` currently computes

   `G5_0 = G5_4 OR (P5_4 AND G4_0)`

   rather than the direct prefix combination

   `G5_0 = G5_4 OR (P5_4 AND G3_0)`.

   Due to XOR propagate semantics (`P4 AND G4 == 0`), both yield identical Boolean results, but the submitted design adds an unnecessary dependency through `G4_0`.

2. Gate labeled `G 6:0` currently computes

   `G6_0 = G6_4 OR (P6 AND G5_0)`.

   This is Boolean-correct, but it unnecessarily waits for `G5_0` instead of using the direct parallel-prefix grouping

   `G6_0 = G6_4 OR (P6_4 AND G3_0)`

   with `P6_4 = P6 AND P5_4`. The more direct form requires adding the `P6_4` grouping and its AND term.

**The generated Xschem extension preserves your CircuitVerse wiring exactly.** No optimization was silently applied. If your assignment requires a strict Sklansky prefix topology, change these gates and rerun functional and timing verification.

## Verification scope

The Boolean tests verify the CircuitVerse wiring, not physical performance. Real transistor-level ngspice runs, timing, Magic layout, DRC and LVS must be done in your EE431 SKY130 container. The included simulation scripts are prepared but were **not** executed against Xschem/ngspice in the packaging environment.

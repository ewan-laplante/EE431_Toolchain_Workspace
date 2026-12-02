# 4-bit Sklansky: experimental terminal-based Magic signal routing

This is a **separate tool**, not a LogicForge Studio integration. It continues directly from your working `Sklansky4MagicPlacement` run and preserves the **same named 22 instances** (`G0`, `P1_and_G0`, `S3`, etc.). It uses the original verified gate `.mag` snapshots and the actual 4-bit connectivity CSV, not a generic or guessed adder netlist.

**Scope:** This release prepares an authentic Magic `.net` intercell signal-routing file and optionally invokes Magic's built-in netlist-driven router. It is an **experimental routing attempt**, not a promised fully routed adder. It does **not** route VDD/GND, create top-level A/B/S/Cout pad ports, or perform top-level LVS. It must not be treated as a final physical design until you resolve those steps and verify extraction/LVS.

## What it knows from your 4-bit design

- 22 placed gate instances: 11 AND, 7 XOR, 4 OR.
- 17 internally driven gate-to-gate nets.
- 8 operand-input nets (`A0..A3`, `B0..B3`), which can tie gate input pins together but **have no outside source terminals yet**.
- 5 nets with only a gate output in the supplied connectivity map (these need top-level outputs or external connections).
- Total: **25 multi-terminal signal nets**, with **61 gate-pin terminals** in the initial inter-gate routing netlist. VDD and GND are not included in those numbers.

Magic's `.net` format is documented as a text file beginning with ` Netlist File`, followed by blank-line-separated lists of hierarchical terminals such as `G0/Y` and `P1_and_G0/B`. The user-supplied CircuitVerse labels are already the Magic instance identifiers, so the names carry through unchanged.

## Install (Ubuntu host -> EE431 Docker)

Download `Sklansky4MagicRouting.zip`, then copy it from your Ubuntu host into the shared workspace:

```bash
W=~/code/EE431/EE431_Toolchain/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace
cp ~/Downloads/Sklansky4MagicRouting.zip "$W/magic/automation/"
```

In **Docker**:

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace/magic/automation
unzip -n Sklansky4MagicRouting.zip
```

### 1. Safe audit and route-file generation (no Magic layout changes)

```bash
bash Sklansky4MagicRouting/run_routing.sh
```

The script finds the latest `magic/automation/placement_runs/placed_*` directory and writes **a separate new folder**:

```
magic/automation/routing_runs/route_YYYYMMDD_HHMMSS/
    Sklansky_4bit_Placed.mag             # copy of unchanged placed top cell
    AND.mag, OR.mag, XOR.mag, ...        # copies of placement's source cells
    pin_audit.csv                        # direct top-level Magic labels for each gate cell
    pin_audit.json                       # chosen pin mapping and status
    Sklansky_4bit_Signal_Routes.net      # actual 25-net router input
    routing_nets.json                    # readable connections per signal net
    route_signals.tcl                    # generated Magic routing script
```

The program **stops without creating the router script** if one of `AND.mag`, `OR.mag`, or `XOR.mag` lacks an unambiguous top-level label for A, B or Y. This is **not** a DRC/LVS failure: it means the router cannot find a physical terminal under the default pin convention.

Inspect pin names with:

```bash
R=$(find routing_runs -maxdepth 1 -type d -name 'route_*' | sort -r | head -n 1)
column -s, -t < "$R/pin_audit.csv"
cat "$R/Sklansky_4bit_Signal_Routes.net" | head -n 40
```

If your Magic cell uses `Z` rather than `Y`, or `IN1` instead of `A`, create `pins.json` in the automation folder, e.g.:

```json
{
  "AND": {"A": "A", "B": "B", "Y": "Z"},
  "OR": {"A": "A", "B": "B", "Y": "Y"},
  "XOR": {"A": "IN1", "B": "IN2", "Y": "OUT"}
}
```

Those are **illustrative aliases only**. Use the actual names from `pin_audit.csv`. Re-run:

```bash
bash Sklansky4MagicRouting/run_routing.sh --pin-map pins.json
```

If a required pin has *no top-level label* in a Magic gate cell, a JSON alias cannot invent it. You will need to expose a physical routing-accessible port/label (or create a separate compatible macro wrapper). This check deliberately avoids changing your verified transistor geometry.

### 2. Attempt automatic inter-gate signal routing

Only after the audit succeeds:

```bash
bash Sklansky4MagicRouting/run_routing.sh --route
```

This launches the Magic routing script against **new copies** of the placement files using your Docker's SKY130 Magic configuration. Output is under another unique `routing_runs/route_*` directory. It attempts to save:

```
Sklansky_4bit_Routing_Candidate.mag
magic_routing.log
```

Magic's built-in router is technology-sensitive and may not route everything successfully on the first attempt. It may report unavailable terminals, incomplete routing, or DRC violations. These are **not** reasons to bypass checks; inspect the log and resolve the cause.

If the router does not complete, review:

```bash
R=$(find routing_runs -maxdepth 1 -type d -name 'route_*' | sort -r | head -n 1)
tail -n 100 "$R/magic_routing.log"
```

If Magic reports 0 DRC violations, it means **only** that the routed candidate had 0 violations under the chosen rules; it does **not** establish that every specified net connected correctly, or that no undesired shorts exist. Full-adder extraction/LVS is required.

### 3. View the candidate (only if it was saved)

```bash
R=$(find routing_runs -maxdepth 1 -type d -name 'route_*' | sort -r | head -n 1)
cd "$R"
magic -rcfile /usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc Sklansky_4bit_Routing_Candidate
```

The candidate's 22 gate instance names should remain traceable to CircuitVerse.

## Next engineering stages

1. Confirm the signal router actually connected all 25 specified multi-terminal nets and did not short unrelated nets. Magic's netlist **Verify** workflow can help diagnose the router output, but is not a substitute for LVS.
2. Add top-level input/output pins for the operand bits, sums and carry output, preserving the signal names and electrical interfaces.
3. Implement VDD and GND distribution separately with verified power pins, rail dimensions, vias and DRC.
4. Run Magic DRC, extract the **full hierarchical routed adder**, and compare its extracted netlist to the Xschem adder through Netgen LVS.
5. Only after LVS passes, consider post-layout ngspice simulation and optimization (pitch reduction, timing, capacitance).

## Technical constraints

- Uses the exact `placement_map.csv` from the successful placement and cross-checks it against the bundled gate connection CSV. If the mapping was edited or the circuit changed, the tool refuses to silently use mismatched data.
- Requires `A`, `B`, and `Y` or explicitly mapped alternative top-level physical labels in `AND.mag`, `OR.mag`, and `XOR.mag`. Parsing a label **does not prove** it is on a good metal access region. Pins placed on diffusion/poly or inside dense subcells can be unroutable without adding legal access geometry.
- The legacy `route` command relies on routing support configured in the Magic technology file; it may not be able to route every SKY130 cell arrangement. The fallback is a purpose-built multilayer maze router or a digital detailed router with cell LEF/DEF.
- It never edits gate definitions or the previously placed layout in place; all attempts take place in a new, dedicated output directory.
- Source cell-level LVS was reported as already passed by the user, but this tool does not repeat those LVS runs.

References: Magic's `net(5)` format, Magic command reference for `route`, and Magic Tutorial 7 (Netlists and Routing).

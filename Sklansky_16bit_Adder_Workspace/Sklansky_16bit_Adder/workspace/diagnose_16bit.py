#!/usr/bin/env python3
"""Read-only diagnostics for the 16-bit Sklansky power router."""

import sys
import json
import time
import inspect
import re
from collections import Counter
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str((ROOT / "magic/pnr16/router").resolve()))

try:
    import power_maze as pm
    import route_16bit as rt
    from layout_data import read_layout, read_placement
    from shared import TOP, square
except Exception as exc:
    sys.exit(f"IMPORT ERROR: Run inside the 16-bit workspace: {exc}")


def head(title):
    print("\n" + "=" * 16 + " " + title + " " + "=" * 16,
          flush=True)


def um(n):
    return round(n / 100.0, 2)


def boxum(box):
    return tuple(um(v) for v in box)


def collision_counts(painted, index, limit=3, margin=120):
    counts = {}
    examples = {}

    for layer, number in (("metal4", 4), ("metal5", 5)):
        found = 0
        samples = []

        for a in painted.get(layer, []):
            for b in index.rects[number]:
                if (
                    a[0] < b[2] + margin
                    and b[0] < a[2] + margin
                    and a[1] < b[3] + margin
                    and b[1] < a[3] + margin
                ):
                    found += 1

                    if len(samples) < limit:
                        samples.append((boxum(a), boxum(b)))

        counts[layer] = found
        examples[layer] = samples

    return counts, examples


def compact_issues(attempt):
    detail = attempt.get("detail", {})

    if isinstance(detail, dict) and detail.get("failure"):
        print("    Audit:", detail["failure"])

    if isinstance(detail, dict) and isinstance(
        detail.get("audit"), dict
    ):
        audit = detail["audit"]
        print(
            "    DRC:", audit.get("drc"),
            "Magic exit:", audit.get("exit")
        )

    for _ in range(4):
        if not isinstance(detail, dict):
            break

        if isinstance(detail.get("issues"), list):
            issues = detail["issues"]
            types = Counter()
            samples = []

            for issue in issues:
                for key, value in issue.items():
                    if key == "signal" and isinstance(value, dict):
                        for kind, records in value.items():
                            if records:
                                types["signal." + kind] += (
                                    len(records)
                                    if isinstance(records, list)
                                    else 1
                                )

                                if len(samples) < 4:
                                    samples.append(
                                        f"{kind}: {str(records)[:230]}"
                                    )
                    else:
                        types[key] += 1

                        if len(samples) < 4:
                            samples.append(
                                f"{key}: {str(value)[:200]}"
                            )

            print("    Issues:", dict(types))

            for sample in samples:
                print("      ", sample)

            return

        detail = detail.get("detail")

    if attempt.get("reason"):
        print(
            "    Reason:", attempt["reason"],
            "Exit:", attempt.get("exit")
        )


def diagnostic_astar():
    """
    Instrument A* in memory to report why a search fails.
    The original Python file is NOT modified.
    """
    src = inspect.getsource(pm.astar_power)

    marker = "    return None\n"
    pos = src.rfind(marker)

    if pos < 0 or "expanded" not in src or "queue" not in src:
        print("A* instrumentation unavailable; using original function.")
        return pm.astar_power

    insert = (
        "    print('    Reason:', "
        "'expansion budget' if queue else 'search space exhausted',"
        " 'Expanded:', expanded, "
        "'Queue:', len(queue), flush=True)\n"
    )

    src = src[:pos] + insert + src[pos:]

    namespace = dict(vars(pm))
    exec(src, namespace)

    return namespace["astar_power"]



def audit_saved_power_attempts(run, state, failed, details):
    """Recheck saved candidate SPICE without running Magic."""
    from collections import Counter
    import re
    from shared import cells_and_nets, electrical, SIGNAL_IN, TOP
    from route_16bit import BASE_PORTS

    head("SAVED CANDIDATE AUDITS")

    if failed.get("stage") != "power":
        return

    inst, supply = failed["name"].split("/", 1)
    count = int(details.get("attempted") or 0)

    rows, placements, cells, nets, lower, remaining = cells_and_nets(run)

    committed = (
        set(lower)
        | set(state["routed_internal"])
        | set(SIGNAL_IN[:16])
        | set(state["routed_io"])
    )

    ports = BASE_PORTS | set(state["routed_io"])

    expected_power = {
        tuple(name.split("/"))
        for name in state["power_taps"]
    } | {(inst, supply)}

    kinds = Counter()

    for n in range(1, count + 1):

        tag = f"pwr_{inst}_{supply}_{n:02d}"

        genlog = run / (tag + ".magic.log")

        if not genlog.is_file():
            continue

        text = genlog.read_text(errors="replace")

        if "PWR_MAZE_SAVED" in text:
            kind = "MAZE"
        elif "PWR_TAP_SAVED" in text:
            kind = "FIXED"
        else:
            kind = "MAGIC_ERROR"

        kinds[kind] += 1

        # Analyze every maze candidate and a few direct-route examples.
        if kind != "MAZE" and n not in (1, 2, count - 1, count):
            continue

        logfile = run / (tag + ".log")

        matches = (
            re.findall(
                r"FULL_DRC:\s*(\d+)",
                logfile.read_text(errors="replace")
            )
            if logfile.is_file()
            else []
        )

        drc = matches[-1] if matches else "unknown"

        print(f"\nCANDIDATE {n:02d}: {kind}, DRC={drc}")

        spice = run / (tag + ".spice")

        if not spice.is_file():
            print("  No extracted SPICE available.")
            continue

        try:
            report = electrical(
                run,
                spice,
                rows,
                sorted(committed),
                ports,
                expected_power,
                run / (TOP + ".mag")
            )
        except Exception as exc:
            print("  Audit error:", repr(exc))
            continue

        print("  Connectivity passed:", report["passed"])

        for issue in report["issues"][:5]:

            if "signal" in issue:
                problems = {
                    k: v[:2]
                    for k, v in issue["signal"].items()
                    if v
                }
                print("  Signal issues:", str(problems)[:350])

            elif "power_pin" in issue:
                print(
                    "  Supply pin:",
                    issue["power_pin"],
                    "got:",
                    issue.get("got")
                )

            else:
                print("  Other issue:", str(issue)[:250])

    print("\nCANDIDATE SUMMARY:", dict(kinds))

    if kinds["MAZE"] == 0:
        print("WARNING: No maze candidates reached Magic.")

    print("Saved files examined; checkpoint unchanged.")


def main():
    root = ROOT / "magic/verification/runs"

    if len(sys.argv) > 1:
        run = Path(sys.argv[1]).resolve()
    else:
        available = list(root.glob("*/routing_progress.json"))

        if not available:
            sys.exit("No routing_progress.json found.")

        run = max(
            available,
            key=lambda f: f.stat().st_mtime
        ).parent

    progress = run / "routing_progress.json"
    layout = run / (TOP + ".mag")

    if not progress.is_file() or not layout.is_file():
        sys.exit(f"Missing progress or layout in {run}")

    state = json.loads(progress.read_text())

    failed = state.get("failed") or {}
    details = failed.get("details") or {}

    print("READ-ONLY 16-BIT ROUTING DIAGNOSTIC")
    print("Run:", run)

    # ---------------------------------------------------------
    # 1. CHECKPOINT STATUS
    # ---------------------------------------------------------

    head("CHECKPOINT")

    print("Status:", state.get("status"))
    print("Internal:", len(state.get("routed_internal", [])), "/67")
    print("I/O:", len(state.get("routed_io", [])), "/25")
    print("Power:", len(state.get("power_taps", [])), "/150")
    print("Power buses linked:", state.get("power_linked"))

    print(
        "Last successful power taps:",
        state.get("power_taps", [])[-5:]
    )

    for name in state.get("power_taps", [])[-3:]:
        result = state.get("attempts", {}).get(
            "power:" + name, {}
        )

        print(
            " ", name,
            "Mode:", result.get("mode"),
            "Trials:", result.get("trials"),
            "Maze expanded:", result.get("maze_expanded")
        )

    # ---------------------------------------------------------
    # 2. FAILURE REPORT
    # ---------------------------------------------------------

    head("FAILED ATTEMPTS")

    print("Failed:", failed.get("stage"), failed.get("name"))
    print("Attempts:", details.get("attempted"))

    if details.get("screened"):
        print("Screening:", details["screened"])

    attempts = details.get("last") or []

    for i, attempt in enumerate(attempts, 1):
        print(
            f"  Last attempt {i}:",
            f"mode={attempt.get('mode')}",
            f"anchor={attempt.get('anchor_um')}",
            f"track={attempt.get('track_offset_um')}",
            f"maze_nodes={attempt.get('maze_nodes')}",
            f"maze_expanded={attempt.get('maze_expanded')}"
        )

        compact_issues(attempt)

    if failed.get("stage") != "power":
        print("\nNo failed power connection recorded.")
        return

    if "/" not in str(failed.get("name")):
        print("Invalid failed power connection.")
        return

    inst, supply = failed["name"].split("/", 1)

    if supply not in ("VDD", "GND"):
        print("Unsupported supply:", supply)
        return

    # ---------------------------------------------------------
    # 3. MAGIC LOGS
    # ---------------------------------------------------------

    head("MAGIC ATTEMPT LOGS")

    prefix = f"pwr_{inst}_{supply}_"

    logs = sorted(run.glob(prefix + "*.magic.log"))

    print("Candidate generation logs:", len(logs))

    for path in logs[-5:]:
        lines = path.read_text(
            errors="replace"
        ).splitlines()

        markers = [
            s.strip()
            for s in lines
            if any(
                key in s
                for key in (
                    "ERROR",
                    "Error",
                    "error",
                    "TIMEOUT",
                    "PWR_MAZE_SAVED",
                    "PWR_TAP_SAVED"
                )
            )
        ]

        print(
            " ", path.name,
            "=>",
            markers[-1][:180]
            if markers else "(no error marker)"
        )

    audits = sorted(run.glob(prefix + "*.log"))
    full_drc = []

    for path in audits:
        if path.name.endswith(".magic.log"):
            continue

        data = path.read_text(errors="replace")

        if "FULL_DRC:" in data:
            matches = re.findall(
                r"FULL_DRC:\s*(\d+)", data
            )

            if matches:
                full_drc.append(
                    (path.name, matches[-1])
                )

    print("Recent DRC logs:", full_drc[-5:])

    # ---------------------------------------------------------
    # 4. LAYOUT GEOMETRY
    # ---------------------------------------------------------

    head("GEOMETRY AND TERMINAL")

    _, old = read_layout(layout)
    placements = read_placement(layout)

    print("Placed gates:", len(placements))

    print(
        "Top-level rectangles:",
        {
            layer: len(old.get(layer, []))
            for layer in (
                "metal2",
                "metal3",
                "metal4",
                "metal5"
            )
        }
    )

    if inst not in placements:
        print("Instance not found:", inst)
        return

    anchors = []

    for i in range(21):
        try:
            pt = rt.power_anchor(
                run,
                placements,
                inst,
                supply,
                i
            )
        except Exception as exc:
            print("Anchor lookup failed:", repr(exc))
            return

        if pt is not None and pt not in anchors:
            anchors.append(pt)

    print("Available unique anchors:", len(anchors))

    print(
        "First six anchors (um):",
        [(um(x), um(y)) for x, y in anchors[:6]]
    )

    if not anchors:
        return

    index = pm.RectangleIndex(old, supply)

    for pt in anchors[:4]:
        m2 = index.clear(
            2, square(*pt, 30), extra=35
        )

        m3 = index.clear(
            3,
            square(*pt, 34),
            extra=pm.CLEARANCE
        )

        via3 = index.via_clear(*pt, 3)

        print(
            " ", (um(pt[0]), um(pt[1])),
            "M2:", m2,
            "M3:", m3,
            "Via3:", via3
        )

    # ---------------------------------------------------------
    # 5. POWER BUS ACCESS
    # ---------------------------------------------------------

    head("POWER RAIL / GOAL")

    if supply == "VDD":
        gx, gy = pm.VDD_X, pm.VDD_Y

        print(
            "Configured VDD goal:",
            (um(gx), um(gy)),
            "um on Metal4"
        )

        print(
            "Recognized connected VDD rectangles:",
            len(index.vdd_m4)
        )

        inside = any(
            a <= gx <= c and b <= gy <= d
            for a, b, c, d in old.get("metal4", [])
        )

        print("Inside existing Metal4:", inside)

        print(
            "Goal clearance:",
            index.clear(
                4, square(gx, gy, 85)
            )
        )

        candidate_goals = []

        for x in range(
            gx - 20000,
            gx + 20001,
            500
        ):
            on_rail = any(
                a <= x <= c and b <= gy <= d
                for a, b, c, d in index.vdd_m4
            )

            if on_rail and index.clear(
                4, square(x, gy, 85)
            ):
                candidate_goals.append(
                    (um(x), um(gy))
                )

        print(
            "Accessible nearby VDD goals:",
            len(candidate_goals)
        )

        print(
            "First eight:",
            candidate_goals[:8]
        )

    else:
        print(
            "GND rail Y:",
            um(pm.GND_Y),
            "um on Metal5"
        )

        print(
            "Recognized GND rail rectangles:",
            sum(
                1
                for box in old.get("metal5", [])
                if index._known_bus(5, box)
            )
        )

    # ---------------------------------------------------------
    # 6. DIRECT ROUTE COLLISION TESTS
    # ---------------------------------------------------------

    head("FIXED ROUTE SCREENING")

    pt = anchors[0]

    tests = [
        ("m4", 0, 0),
        ("m5", 0, 0),
        ("m5", -10500, 0),
        ("m5", 10500, 0),
        ("m5_late", 0, 100000)
    ]

    for mode, offset, dy in tests:
        try:
            tcl = rt.build_power_tap(
                inst,
                supply,
                pt,
                mode,
                offset,
                dy
            )

            painted = rt._power_painted_high_layers(tcl)

            counts, samples = collision_counts(
                painted, index
            )

            prefilter = rt._power_high_layer_clear(
                tcl, old, supply
            )

            print(
                f"  {mode}",
                f"offset={um(offset)}um",
                f"rise={um(dy)}um",
                f"router_prefilter={prefilter}",
                f"obstacle_overlaps={counts}"
            )

            for layer in ("metal4", "metal5"):
                for proposed, existing in samples[layer][:1]:
                    print(
                        f"    {layer}",
                        f"proposed={proposed}",
                        f"existing={existing}"
                    )

        except Exception as exc:
            print(
                " ", mode,
                "generation failed:",
                repr(exc)
            )

    # ---------------------------------------------------------
    # 7. A* MAZE SEARCH
    # ---------------------------------------------------------

    head("A-STAR MAZE SEARCH")

    print(
        "Configured VDD target:",
        (um(pm.VDD_X), um(pm.VDD_Y))
    )

    search = diagnostic_astar()

    cases = [
        (anchors[0], 4),
        (anchors[0], 5)
    ]

    if len(anchors) > 1:
        cases.append((anchors[1], 4))

    budget = (
        400000 if supply == "VDD"
        else 110000
    )

    found = 0

    for pt, prefer in cases:
        print(
            "\nAnchor:",
            (um(pt[0]), um(pt[1])),
            "Preferred layer:",
            prefer,
            "Budget:",
            budget,
            flush=True
        )

        start = time.monotonic()

        try:
            route = search(
                old,
                supply,
                pt,
                prefer=prefer,
                via_penalty=(
                    4000 if prefer == 4
                    else 3000
                ),
                max_expansions=budget
            )
        except Exception as exc:
            print("A* ERROR:", repr(exc))
            continue

        elapsed = time.monotonic() - start

        print(
            "Elapsed:",
            round(elapsed, 2),
            "seconds"
        )

        if route is None:
            print("NO PATH")
            continue

        found += 1

        vias = sum(
            a[2] != b[2]
            for a, b in zip(
                route.points,
                route.points[1:]
            )
        )

        print("PATH FOUND")
        print("  Nodes:", len(route.points))
        print("  Expanded:", route.expanded)
        print("  Vias:", vias)

        print(
            "  Layers:",
            sorted({p[2] for p in route.points})
        )

        print(
            "  Endpoint:",
            (
                um(route.points[-1][0]),
                um(route.points[-1][1]),
                route.points[-1][2]
            )
        )

        try:
            tcl = pm.build_maze_power_tcl(
                inst, supply, pt, route
            )

            painted = rt._power_painted_high_layers(tcl)

            counts, samples = collision_counts(
                painted, index
            )

            print(
                "  M4/M5 obstacle overlaps:",
                counts
            )

            for layer in ("metal4", "metal5"):
                for proposed, existing in samples[layer][:2]:
                    print(
                        f"    {layer}",
                        f"proposed={proposed}",
                        f"existing={existing}"
                    )

        except Exception as exc:
            print(
                "Maze TCL generation failed:",
                repr(exc)
            )

    # ---------------------------------------------------------
    # 8. SUMMARY
    # ---------------------------------------------------------

    audit_saved_power_attempts(run, state, failed, details)
    head("INTERPRETATION")

    if supply == "VDD" and not index.vdd_m4:
        print(
            "ISSUE: Configured VDD destination is not "
            "recognized as part of the VDD rail."
        )

    if found:
        print(
            "A* generated candidate route(s)."
        )
        print(
            "These still require Magic DRC and "
            "extracted-connectivity validation."
        )
        print(
            "Compare maze candidates against the "
            "failed Magic attempt details."
        )

    else:
        print(
            "No A* path found for the tested "
            "anchors and expansion budgets."
        )
        print(
            "Inspect source clearance, destination "
            "access and A* stopping reasons."
        )

    print(
        "\nCheckpoint unchanged:",
        layout
    )

    print("\nDIAGNOSTIC COMPLETE", flush=True)


if __name__ == "__main__":
    main()

# MAZE_DRC_APPEND_V1
# Read-only reconstruction and independent Magic DRC inspection.
if __name__ == '__main__' and '--maze-drc' in sys.argv[2:]:
    import tempfile
    import shutil
    from shared import CELLS, TOP, CAND

    run_drc = Path(sys.argv[1]).resolve()
    status_drc = json.loads(
        (run_drc / 'routing_progress.json').read_text()
    )

    failure_drc = status_drc.get('failed') or {}

    head('MAZE DRC RULES AND LOCATIONS')

    if failure_drc.get('stage') != 'power':
        print('No failed power connection in this checkpoint.')

    else:
        instance_drc, supply_drc = failure_drc['name'].split('/', 1)

        layout_drc = run_drc / (TOP + '.mag')
        placements_drc = rt.read_placement(layout_drc)

        with tempfile.TemporaryDirectory(
            prefix='sk16_maze_drc_'
        ) as folder_drc:

            folder_drc = Path(folder_drc)

            # Copy accepted layout and gate masters.
            for cell_drc in (TOP,) + CELLS:

                src_drc = run_drc / (cell_drc + '.mag')

                if not src_drc.is_file():
                    raise FileNotFoundError(src_drc)

                shutil.copy2(
                    src_drc,
                    folder_drc / src_drc.name
                )

            candidates_drc = rt.power_maze_candidates(
                run_drc,
                placements_drc,
                instance_drc,
                supply_drc,
                max_paths=3
            )

            produced_drc = 0

            for produced_drc, (anchor_drc, route_drc) in enumerate(
                candidates_drc, 1
            ):

                print(
                    '\nMAZE CANDIDATE', produced_drc,
                    'anchor:',
                    tuple(round(x / 100, 2) for x in anchor_drc),
                    'nodes:', len(route_drc.points),
                    'expansions:', route_drc.expanded,
                    flush=True
                )

                (folder_drc / (CAND + '.mag')).unlink(
                    missing_ok=True
                )

                # Generate route in temporary layout.
                commands_drc = pm.build_maze_power_tcl(
                    instance_drc,
                    supply_drc,
                    anchor_drc,
                    route_drc
                )

                generation_drc = (
                    folder_drc / f'generate_{produced_drc}.log'
                )

                result_drc = rt.magic(
                    folder_drc,
                    commands_drc,
                    generation_drc,
                    rt.RC,
                    180
                )

                if result_drc or not (
                    folder_drc / (CAND + '.mag')
                ).exists():

                    print('Candidate generation failed:', result_drc)

                    print(
                        generation_drc.read_text(
                            errors='replace'
                        )[-1500:]
                    )

                    continue

                # Independently run full Magic DRC.
                tcl_drc = '\n'.join([
                    f'load {CAND}',
                    'select top cell',
                    'expand',
                    'drc style drc(full)',
                    'box values -500um -200um 8200um 2900um',
                    'drc check',
                    'drc catchup',
                    'puts "FULL_DRC: [drc list count total]"',
                    'set details [drc listall why]',
                    'set shown 0',
                    'foreach {reason boxes} $details {',
                    '  puts "DRC_RULE: $reason"',
                    '  foreach bb $boxes {',
                    '    puts "DRC_BOX: $bb"',
                    '    incr shown',
                    '    if {$shown >= 18} {break}',
                    '  }',
                    '  if {$shown >= 18} {break}',
                    '}',
                    'quit -noprompt',
                    ''
                ])

                report_drc = (
                    folder_drc / f'full_drc_{produced_drc}.log'
                )

                result_drc = rt.magic(
                    folder_drc,
                    tcl_drc,
                    report_drc,
                    rt.RC,
                    180
                )

                print('Magic exit code:', result_drc)

                output_drc = report_drc.read_text(
                    errors='replace'
                )

                selected_drc = [
                    line.strip()
                    for line in output_drc.splitlines()
                    if any(
                        token in line
                        for token in (
                            'FULL_DRC:',
                            'DRC_RULE:',
                            'DRC_BOX:',
                            'Error:',
                            'invalid command'
                        )
                    )
                ]

                if selected_drc:
                    print('\n'.join(selected_drc[:40]))
                else:
                    print('No DRC markers. Log tail:')
                    print(
                        '\n'.join(
                            output_drc.splitlines()[-20:]
                        )
                    )

            if not produced_drc:
                print('No maze candidates generated.')

    print(
        '\nTemporary candidate layouts deleted. '
        'Checkpoint unchanged.'
    )

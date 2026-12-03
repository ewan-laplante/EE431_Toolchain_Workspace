#!/usr/bin/env python3
"""Verify the custom CSV route, imported Magic layout and upload rejection paths."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import zipfile

from acceptance import (
    HERE, MAGIC_LAYOUTS, PROJECT, REFERENCES, SOURCES, execute, independent_verify,
    require, write_json,
)
from application_acceptance import (
    APP, independently_check_connections, prepare_inputs, request_for, upload, write_vectors,
)
from logicforge.circuit import CircuitError
from logicforge.eda_workspace import prepare_workspace


def create(run, request):
    preview = prepare_workspace(request, preview=True, output_root=run)
    write_json(run / "preview.json", preview)
    require(preview["summary"]["ready"], f"Preview failed: {preview}")
    prepared = prepare_workspace(request, output_root=run)
    write_json(run / "workspace-result.json", prepared)
    return Path(prepared["workspace"])


def stage(directory, workspace, step):
    env = {"PYTHONPATH": str(APP), "PYTHONDONTWRITEBYTECODE": "1", "LOGICFORGE_APP_DIR": str(APP)}
    return execute(["bash", str(workspace / "scripts" / "run_eda.sh"), "--stage", step],
                   workspace, directory / f"{step}.log", extra_env=env)


def _zip_masters(directory, name):
    path = directory / name
    with zipfile.ZipFile(path, mode="w", compression=zipfile.ZIP_DEFLATED) as result:
        for mag in sorted(directory.glob("*.mag")):
            result.write(mag, "custom-library/" + mag.name)
    return path


def custom_csv(directory):
    bits = 4
    _, masters = prepare_inputs(bits, directory)
    vectors = write_vectors(bits, directory / "inputs")
    archive = _zip_masters(masters, "masters.zip")
    csv = SOURCES[bits] / "docs" / "gate_connections.csv"
    request = {"name": "CircuitVerse_Custom_Magic", "source": "csv", "process": "sky130A",
               "csv": upload(csv), "cell_source": "custom", "cells": [upload(archive)],
               "ports": {"inputs": [f"{side}{idx}" for idx in range(4) for side in "AB"],
                         "outputs": ["S0", "S1", "S2", "S3", "G3_0", "P3_0"]},
               "vectors": upload(vectors), "simulation": {"period_ns": 50}}
    workspace = create(directory, request)
    graph = json.loads((workspace / "connectivity.json").read_text())
    stage(directory, workspace, "route")
    stage(directory, workspace, "verify")
    report = independent_verify(workspace / "magic" / "logicforge_layout.mag",
                                HERE / "baseline-4bit" / "reference.spice",
                                "Sklansky_4bit_custom_SKY130", directory / "independent-final")
    require(report["drc"] == 0 and report["lvs_unique"] and report["ports_match"],
            "CSV flow layout failed independent comparison to original Xschem")
    independently_check_connections(workspace, directory / "independent-final", graph)
    print("Original 4-bit CircuitVerse CSV, custom archive, DRC 0 and unique LVS", flush=True)
    stage(directory, workspace, "simulate")
    print("CircuitVerse transistor simulation passed", flush=True)


def imported_layout(directory):
    bits = 8
    raw, masters = prepare_inputs(bits, directory)
    vectors = write_vectors(bits, directory / "inputs")
    archive = _zip_masters(masters, "masters.zip")
    master = REFERENCES / "results" / f"{bits}bit" / "magic" / f"{MAGIC_LAYOUTS[bits]}.mag"
    request = request_for(bits, raw, masters, vectors)
    request["cells"] = [upload(archive)]
    request["layout"] = upload(master)
    request["name"] = "Imported_8bit_Verification"
    workspace = create(directory, request)
    stage(directory, workspace, "verify")
    statuses = json.loads((workspace / "eda-status.json").read_text())
    require("placement" not in statuses and "routing" not in statuses, "Imported layout triggered routing")
    require(statuses["drc"]["status"] == statuses["lvs"]["status"] == "PASS", "Imported layout failed")
    require((workspace / "magic" / master.name).read_bytes() == master.read_bytes(),
            "Imported layout changed during verification")
    print("Imported archived 8-bit layout independently extracted with DRC 0 and unique LVS", flush=True)


def rejected_upload(directory):
    bits = 4
    raw, masters = prepare_inputs(bits, directory)
    vectors = write_vectors(bits, directory / "inputs")
    request = request_for(bits, raw, masters, vectors)
    archive = directory / "bad.zip"
    with zipfile.ZipFile(archive, mode="w") as file:
        file.writestr("../bad.mag", "not a Magic file")
    request["cells"].append(upload(archive))
    try:
        prepare_workspace(request, output_root=directory, preview=True)
    except CircuitError as exc:
        require("Unsafe uploaded filename" in str(exc), f"Unexpected malformed ZIP diagnostic: {exc}")
        (directory / "rejection.log").write_text(str(exc) + "\n")
    else:
        raise RuntimeError("Malformed ZIP was accepted")
    print("Traversal ZIP rejected", flush=True)


if __name__ == "__main__":
    operations = {"csv": custom_csv, "import": imported_layout, "invalid": rejected_upload}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=operations)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    directory = args.directory.resolve()
    require(directory.is_relative_to(PROJECT), "Evidence must stay inside LogicForgeStudio")
    directory.mkdir(parents=True)
    operations[args.operation](directory)

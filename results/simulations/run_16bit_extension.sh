#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" >/dev/null && pwd -P)"
source "$script_dir/run_testbench.bash"
run_testbench 16bit_extension Sklansky_16bit_extension_tb sklansky16_extension_transient.dat --mode extension

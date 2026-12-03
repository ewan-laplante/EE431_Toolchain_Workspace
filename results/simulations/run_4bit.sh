#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" >/dev/null && pwd -P)"
source "$script_dir/run_testbench.bash"
run_testbench 4bit Sklansky_4bit_tb sklansky4_transient.dat

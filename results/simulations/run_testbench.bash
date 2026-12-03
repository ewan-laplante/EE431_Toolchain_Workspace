run_testbench() {
    local package="$1" bench="$2" waveform="$3"
    shift 3

    local schematic_dir="$script_dir/../xschem/$package"
    local output_base="$script_dir/outputs/$package"
    local run_dir tool model status
    if ! mkdir -p -- "$output_base" ||
        ! run_dir="$(mktemp -d -- "$output_base/run-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")"; then
        printf 'FAIL [%s] Could not create an output directory in %s\n' "$package" "$output_base" >&2
        return 1
    fi
    printf 'Output directory: %s\n' "$run_dir"

    for tool in xschem ngspice python3; do
        if ! command -v "$tool" >/dev/null; then
            report_failure "Required command is unavailable: $tool"
        fi
    done
    model="${SKY130_MODEL_FILE:-${SKY130A_ROOT:-${PDK_ROOT:-/usr/local/share/pdk}/sky130A}/libs.tech/ngspice/sky130.lib.spice}"
    if [[ "$model" != /* ]]; then
        model="$PWD/$model"
    fi
    if [[ ! -f "$model" || ! -r "$model" ]]; then
        report_failure "SKY130A model library is unavailable: $model"
    fi

    if ! mkdir -p -- "$run_dir/.xschem"; then
        report_failure 'Could not create the Xschem configuration directory.'
    fi
    if ! (
        cd -- "$schematic_dir" &&
        ulimit -c 0 &&
        XSCHEM_TMP_DIR="$run_dir" SKLANSKY_XSCHEM_CONF="$run_dir/.xschem" xschem -n -s -x -q \
            --rcfile ../xschemrc -o "$run_dir" "$bench.sch"
    ) >"$run_dir/xschem.log" 2>&1; then
        report_failure 'Xschem could not netlist the testbench.' xschem.log
    fi
    if grep -Eiq 'symbol not found|unable to open|overlapped instance|(^|[[:space:]])error:' "$run_dir/xschem.log" ||
        [[ ! -s "$run_dir/$bench.spice" ]] ||
        ! grep -Eiq '^\.subckt[[:space:]]+Sklansky_.*_custom_SKY130[[:space:]]' "$run_dir/$bench.spice"; then
        report_failure 'Xschem did not generate a complete testbench netlist.' xschem.log
    fi

    if ! python3 -E -B "$script_dir/prepare_netlist.py" "$run_dir/$bench.spice" \
        "$run_dir/ngspice.spice" "$model" >"$run_dir/netlist_prep.log" 2>&1; then
        report_failure 'Could not prepare the ngspice input.' netlist_prep.log
    fi

    if ! (cd -- "$run_dir" && ngspice -n -b ngspice.spice) >"$run_dir/ngspice.log" 2>&1; then
        report_failure 'ngspice returned a failure status.' ngspice.log
    fi
    if grep -Eiq '(^|[[:cntrl:]])[[:blank:]]*(error([[:space:]]|:)|fatal|panic)|simulation\(s\) aborted|timestep too small' "$run_dir/ngspice.log" ||
        [[ ! -s "$run_dir/$waveform" ]]; then
        report_failure 'ngspice reported an error or did not produce waveforms.' ngspice.log
    fi

    # The original 16-bit verifier uses assertions for incorrect results.
    if ! python3 -E -B "$schematic_dir/scripts/verify_waveforms.py" "$run_dir/$waveform" "$@" \
        >"$run_dir/verification.log" 2>&1; then
        report_failure 'Waveform verification failed.' verification.log
    fi
    cat -- "$run_dir/verification.log"
    status="PASS [$package] Waveform verification passed."
    printf '%s\n' "$status" | tee "$run_dir/status.txt"
}

report_failure() {
    local message="$1" log="${2:-}"
    if [[ -n "$log" && -r "$run_dir/$log" ]]; then
        tail -n 20 -- "$run_dir/$log" >&2
    fi
    printf 'FAIL [%s] %s\n' "$package" "$message" | tee "$run_dir/status.txt" >&2
    exit 1
}

"""Prepare an Xschem testbench netlist for ngspice batch mode."""

import re
import sys
from pathlib import Path


def main() -> None:
    source, destination, model = map(Path, sys.argv[1:])
    if any(char in str(model) for char in ('"', "\r", "\n")):
        raise SystemExit("SKY130 model path contains a quote or line break.")

    netlist = source.read_text()
    # Substitute the original TT model path in the generated deck only.
    netlist, libraries = re.subn(
        r"^\.lib[ \t]+\S*sky130\.lib\.spice[ \t]+tt[ \t]*$",
        lambda _: f'.lib "{model}" tt',
        netlist,
        flags=re.MULTILINE | re.IGNORECASE,
    )
    # The original .control block runs tran and wrdata. Quit there so batch
    # mode does not look for a second analysis after the waveform export.
    netlist, controls = re.subn(
        r"^\.endc[ \t]*$",
        "quit\n.endc",
        netlist,
        flags=re.MULTILINE | re.IGNORECASE,
    )
    if (libraries, controls) != (1, 1):
        raise SystemExit(f"Expected one TT library and one control block, found {libraries} and {controls}.")
    destination.write_text(netlist)
    print(f"SKY130A TT models: {model}")


if __name__ == "__main__":
    main()

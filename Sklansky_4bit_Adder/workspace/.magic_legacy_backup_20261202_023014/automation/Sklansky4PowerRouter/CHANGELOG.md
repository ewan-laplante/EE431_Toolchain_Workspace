# Power Router v1

- Uses the accepted result of Sklansky4XORRepairV2, not the earlier uncorrected XOR.
- DRC/extraction-gated incremental 44-tap metal1-via1-metal2-via2-metal3-via3-metal4 supply routing.
- Adds physically declared top-level VDD/GND metal4 ports.
- Preserves all existing 17 internal signal nets and 13 I/O signal ports after each accepted power connection.
- Enforces power-vs-signal and VDD-vs-GND short checks; rollback on failed attempts.
- Reports all intermediate candidates and accepted checkpoint layouts.

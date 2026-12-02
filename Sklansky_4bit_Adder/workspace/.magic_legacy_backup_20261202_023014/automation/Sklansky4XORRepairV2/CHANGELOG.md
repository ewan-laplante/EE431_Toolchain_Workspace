## v2

- Corrects the v1 mistaken identification of the NAND_0 output LI as XOR `A`.
- Adds an actual LI bridge to XOR `A` at y~500, plus a poly contact near x=125.
- Adds geometric exclusions for other NAND_0 LI and the NAND_0/Y region.
- Keeps the accepted power-label change and strict Magic DRC, extraction,
  XOR topology, supply, top-level integrity and signal I/O verification gates.
- Eight candidate geometries and no edits to the original seed/source.

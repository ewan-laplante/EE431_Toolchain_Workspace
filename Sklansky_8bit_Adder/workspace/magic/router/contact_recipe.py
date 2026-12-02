"""Conservative SKY130 signal-terminal escapes for the Sklansky4 router.

Coordinates are Magic file units (100 units per micrometre).  The contact
rectangles are not a DRC guarantee: every *saved* trial must pass a forced
full-area Magic DRC, extracted connectivity checks, and final Netgen LVS.

The old escape drew contacts but almost no conductor enclosure:
  polycont=17, viali=18, metal1=20, via1=18, metal2=22 (half widths).
This produced the observed li.5 / met1.4 / met1.5 / via.5a / licon.8
violations.  Keep contact cuts small and enlarge their drawn surrounds.

Key Sky130A checks (reported by Magic): licon.8 minimum poly overlap 0.05um,
licon.8a directional poly overlap 0.08um, li.5 directional 0.08um,
met1.4 minimum 0.03um, met1.5 directional 0.06um, via.5a 0.03um.
Extra margin is used so rounding cannot put a drawn surround on a limit.
"""
from __future__ import annotations

# Half widths, in 0.01 um file coordinates (NOT Magic lambda).
POLYCONT = 17   # 0.34 um square paint region
MCON = 18       # local interconnect / metal1 cut
VIA1 = 18       # metal1 / metal2 via
POLY_ENC = 28  # polycont + 0.11 um (>= 0.08 directional)
LI_ENC = 30    # polycont + 0.13 um (>= 0.08 directional)
M1_ENC = 30    # mcon + 0.12 um (>= 0.06 directional)
M2_ENC = 28    # via1 + 0.10 um (>= 0.03 directional)


def terminal_escape_layers(layer: str):
    """Ordered (Magic layer, half-width) squares about an existing pin.

    Conductive enclosures precede the respective contact cuts to avoid
    leaving a bare contact with insufficient surrounding conductor.
    Enlarging conductors can itself create spacing errors or shorts; the
    caller MUST reject failing DRC/extraction candidates (no auto-commit).
    """
    if layer == 'poly':
        return [
            ('poly', POLY_ENC),
            ('locali', LI_ENC),
            ('polycont', POLYCONT),
            ('viali', MCON),
            ('metal1', M1_ENC),
            ('via1', VIA1),
            ('metal2', M2_ENC),
        ]
    if layer == 'locali':
        return [
            ('locali', LI_ENC),
            ('viali', MCON),
            ('metal1', M1_ENC),
            ('via1', VIA1),
            ('metal2', M2_ENC),
        ]
    if layer == 'metal1':
        return [
            ('metal1', M1_ENC),
            ('via1', VIA1),
            ('metal2', M2_ENC),
        ]
    raise ValueError(f'No terminal escape recipe for layer {layer!r}')

"""SKY130 Magic geometry and contact recipes for channel routing.

The contact dimensions and collision approach originate in the EE431 pnr16
router. Coordinates below are centimicrometres, independent of .mag scale.
Magic DRC and extraction validate every placed/routed checkpoint.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from .circuit import CircuitError

Rect = tuple[int, int, int, int]
Shape = tuple[str, Rect]

# Short contacts through metal2, adapted from pnr16/router/contact_recipe.py.
ESCAPES = {
    'poly': (('poly', 28), ('locali', 30), ('polycont', 17), ('viali', 18),
             ('metal1', 30), ('via1', 18), ('metal2', 28)),
    'locali': (('locali', 30), ('viali', 18), ('metal1', 30), ('via1', 18), ('metal2', 28)),
    'metal1': (('metal1', 30), ('via1', 18), ('metal2', 28)),
    'metal2': (('metal2', 28),),
}
VIAS = {
    2: (('metal2', 34), ('via2', 20), ('metal3', 40)),
    3: (('metal3', 40), ('via3', 24), ('metal4', 55)),
    4: (('metal4', 145), ('via4', 60), ('metal5', 155)),
}


@dataclass(frozen=True)
class Label:
    layer: str
    box: Rect


@dataclass
class Master:
    bounds: Rect
    labels: dict[str, list[Label]]
    shapes: dict[str, list[Rect]]
    fixed_box: Rect | None


def translate(rect: Rect, dx: int, dy: int) -> Rect:
    x1, y1, x2, y2 = rect
    return x1 + dx, y1 + dy, x2 + dx, y2 + dy


def bounds(rectangles: list[Rect]) -> Rect:
    if not rectangles:
        raise CircuitError('Magic cell has no bounded geometry')
    return (min(r[0] for r in rectangles), min(r[1] for r in rectangles),
            max(r[2] for r in rectangles), max(r[3] for r in rectangles))


def read_master(path: Path) -> Master:
    """Read direct paint and port access positions from a staged Magic master."""
    scale = Fraction(1)
    layer = ''
    geometry = defaultdict(list)
    footprints = []
    ports = defaultdict(list)
    offset = (0, 0)
    matrix = None
    fixed_box = None
    previous = None
    for line in path.read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        cmd = fields[0]
        if cmd == 'magscale':
            scale = Fraction(int(fields[1]), int(fields[2]))
        elif cmd == '<<':
            layer = fields[1]
        elif cmd == 'rect' and len(fields) == 5:
            geometry[layer].append(tuple(round(int(v) * scale) for v in fields[1:]))
        elif cmd == 'transform' and len(fields) == 7:
            a, b, x, c, d, y = map(int, fields[1:])
            matrix = a, b, c, d
            offset = round(x * scale), round(y * scale)
        elif cmd == 'box' and len(fields) == 5 and matrix:
            x1, y1, x2, y2 = (round(int(v) * scale) for v in fields[1:])
            a, b, c, d = matrix
            x, y = offset
            points = [(a*i + b*j + x, c*i + d*j + y) for i in (x1, x2) for j in (y1, y2)]
            footprints.append((min(p[0] for p in points), min(p[1] for p in points),
                               max(p[0] for p in points), max(p[1] for p in points)))
            matrix = None
        elif cmd in ('rlabel', 'flabel'):
            index = 3 if len(fields) > 2 and fields[2] in ('s', 'n', 'e', 'w') else 2
            previous = (fields[-1].casefold(),
                        Label(fields[1], tuple(round(int(v) * scale) for v in fields[index:index+4])))
        elif cmd == 'port' and previous:
            name, label = previous
            ports[name].append(label)
        elif fields[:2] == ['string', 'FIXED_BBOX'] and len(fields) == 6:
            fixed_box = tuple(round(int(v) * scale) for v in fields[2:])
    return Master(bounds(footprints + [r for shapes in geometry.values() for r in shapes]),
                  dict(ports), dict(geometry), fixed_box)


def square(x: int, y: int, half: int) -> Rect:
    return x-half, y-half, x+half, y+half


def segment(x: int, y: int, u: int, v: int, half: int) -> Rect:
    if x != u and y != v:
        raise CircuitError('Magic route segment must be Manhattan')
    return min(x, u)-half, min(y, v)-half, max(x, u)+half, max(y, v)+half


def conflicts(a: Rect, b: Rect, margin: int) -> bool:
    return (a[0] < b[2] + margin and b[0] < a[2] + margin
            and a[1] < b[3] + margin and b[1] < a[3] + margin)


def local_conflict(shapes: list[Shape], other: list[Shape]) -> bool:
    """Guard unrelated upper-metal escapes before submitting a Magic trial."""
    margin = {'metal2': 25, 'metal3': 45}
    for layer, a in shapes:
        if layer in margin and any(layer == name and conflicts(a, b, margin[layer]) for name, b in other):
            return True
    return False


def stack(recipe: tuple, x: int, y: int) -> list[Shape]:
    return [(layer, square(x, y, half)) for layer, half in recipe]


def anchors(master: Master, pin: str, small: bool = False) -> list[tuple[str, int, int]]:
    """Find access on actual conductor at or near each Magic port label."""
    candidates = {}
    centers = []
    for label in master.labels.get(pin.casefold(), ()):
        if label.layer not in ESCAPES:
            continue
        a, b, c, d = label.box
        cx, cy = (a+c)//2, (b+d)//2
        if small:
            centers.append((label.layer, cx, cy))
        for x1, y1, x2, y2 in master.shapes.get(label.layer, ()):
            for dx, dy in ((0, 0), (0, 30), (0, -30), (30, 0), (-30, 0),
                           (0, 65), (0, -65), (65, 0), (-65, 0),
                           (-100, 0), (100, 0), (-150, 0), (150, 0)):
                edge = 8 if small else 20
                xlo, xhi = min(x1+edge, (x1+x2)//2), max(x2-edge, (x1+x2)//2)
                ylo, yhi = min(y1+edge, (y1+y2)//2), max(y2-edge, (y1+y2)//2)
                x, y = min(max(cx+dx, xlo), xhi), min(max(cy+dy, ylo), yhi)
                distance = abs(x-cx) + abs(y-cy)
                if distance > 155:
                    continue
                key = label.layer, x, y
                score = (distance, -min(x2-x1, y2-y1))
                candidates[key] = min(score, candidates.get(key, score))
    return list(dict.fromkeys([*centers, *sorted(candidates, key=candidates.__getitem__)]))[:24]


def fmt(value: int) -> str:
    return f'{value / 100:.3f}um'


def box(rect: Rect) -> str:
    return 'box values ' + ' '.join(map(fmt, rect))


def paint(shapes: list[Shape]) -> list[str]:
    return [command for layer, rect in shapes for command in (box(rect), f'paint {layer}')]

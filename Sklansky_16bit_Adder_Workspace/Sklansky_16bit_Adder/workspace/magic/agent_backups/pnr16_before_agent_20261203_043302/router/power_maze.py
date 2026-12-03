"""Bounded Metal4/Metal5 A* fallback for the SKY130 Sklansky power router.

All coordinates use the original layout convention (100 units = 1 um).
A returned route is an unverified PROPOSAL. The caller must run Magic full
DRC and extraction and must reject anything that fails either check.
"""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
import heapq
import itertools

from shared import TOP, CAND, square, segment, tcl_add_shape

STEP = 500                 # 5 um maze grid
CLEARANCE = 120            # conservative screening clearance in file units
VIA3_METAL3_HALF = 40
VIA3_METAL4_HALF = 55
VIA3_HALF = 24
M3_WIRE_HALF = 27
VIA4_METAL4_HALF = 145
VIA4_METAL5_HALF = 155
VIA4_HALF = 60
M4_WIRE_HALF = 40
M5_WIRE_HALF = 115
GND_Y = 220000
VDD_X, VDD_Y = 399000, 200000


@dataclass(frozen=True)
class MazeRoute:
    points: tuple[tuple[int, int, int], ...]  # (x,y,layer=3,4,5)
    cost: int
    expanded: int


class RectangleIndex:
    """Cheap spatial index for previously painted top-level high-metal shapes."""
    def __init__(self, old, supply, bucket=5000):
        if supply not in ('GND', 'VDD'):
            raise ValueError('Unknown power supply')
        self.supply = supply
        self.bucket = bucket
        # Use only *physically connected* Metal4 rectangles at the established
        # VDD landing point as same-net conductors.  Magic may fragment a
        # continuous rail into multiple rectangles; checking only rectangles
        # that directly contain (VDD_X, VDD_Y) incorrectly blocks the goal.
        # A disconnected Metal4 signal stays an obstacle, even if nearby.
        self.vdd_m4 = (self._connected_vdd_m4(old.get('metal4', ()))
                       if supply == 'VDD' else set())
        self.cells = {2: defaultdict(list), 3: defaultdict(list), 4: defaultdict(list), 5: defaultdict(list)}
        self.rects = {2: [], 3: [], 4: [], 5: []}
        for layer, name in ((2, 'metal2'), (3, 'metal3'), (4, 'metal4'), (5, 'metal5')):
            for box in old.get(name, ()):
                # The only legal exceptions are the already-connected buses
                # for this SAME power net; other existing conductors remain
                # obstacles even if geometric clearance would otherwise pass.
                if self._known_bus(layer, box):
                    continue
                box = tuple(box)
                index = len(self.rects[layer])
                self.rects[layer].append(box)
                for bx in range(box[0] // bucket, (box[2] - 1) // bucket + 1):
                    for by in range(box[1] // bucket, (box[3] - 1) // bucket + 1):
                        self.cells[layer][(bx, by)].append(index)

    @staticmethod
    def _connected_vdd_m4(boxes):
        """Find the same-layer M4 component touching the known VDD landing.

        Magic's `.mag` format subdivides connected conductors at corners and
        junctions.  The component is seeded ONLY by shapes containing the
        established bus location (4000, 2000)um, then expanded through M4
        rectangles that actually touch or overlap.  Nearby unconnected M4
        shapes (including signals) are never exempted from maze clearance.
        This is only a pathfinding screen; full Magic extraction still checks
        that the proposed connection is indeed VDD, not a signal short.
        """
        rects = [tuple(b) for b in boxes]
        seen = {i for i, (x1, y1, x2, y2) in enumerate(rects)
                if x1 <= VDD_X <= x2 and y1 <= VDD_Y <= y2}
        pending = list(seen)
        while pending:
            x1, y1, x2, y2 = rects[pending.pop()]
            for i, (a, b, c, d) in enumerate(rects):
                if i not in seen and x1 <= c and a <= x2 and y1 <= d and b <= y2:
                    seen.add(i)
                    pending.append(i)
        return {rects[i] for i in seen}

    def _known_bus(self, layer, b):
        if self.supply == 'GND':
            # Shared horizontal Metal5 GND rail, NOT arbitrary near-bus metal.
            return (layer == 5 and b[2] - b[0] >= 10000
                    and b[1] >= 219500 and b[3] <= 220500)
        return layer == 4 and tuple(b) in self.vdd_m4

    def clear(self, layer, region, extra=CLEARANCE):
        # SKY130 met5.2 requires at least 1.6 um Metal5 spacing.
        # Apply 1.75 um clearance around Metal5 wires and Via4 pads.
        # Other routing layers retain their existing clearance.
        if layer == 5:
            extra = max(extra, 175)

        x1, y1, x2, y2 = region
        x1 -= extra; y1 -= extra; x2 += extra; y2 += extra
        bucket = self.bucket
        ids = set()
        for bx in range(x1 // bucket, (x2 - 1) // bucket + 1):
            for by in range(y1 // bucket, (y2 - 1) // bucket + 1):
                ids.update(self.cells[layer].get((bx, by), ()))
        for i in ids:
            a, b, c, d = self.rects[layer][i]
            if x1 < c and a < x2 and y1 < d and b < y2:
                return False
        return True

    def wire_clear(self, layer, a, b):
        half = {3: M3_WIRE_HALF, 4: M4_WIRE_HALF, 5: M5_WIRE_HALF}[layer]
        return self.clear(layer, (min(a[0], b[0])-half,
                                  min(a[1], b[1])-half,
                                  max(a[0], b[0])+half,
                                  max(a[1], b[1])+half))

    def via_clear(self, x, y, low):
        if low == 3:
            return (self.clear(3, square(x, y, VIA3_METAL3_HALF))
                    and self.clear(4, square(x, y, VIA3_METAL4_HALF)))
        if low == 4:
            return (self.clear(4, square(x, y, VIA4_METAL4_HALF))
                    and self.clear(5, square(x, y, VIA4_METAL5_HALF)))
        raise ValueError('Only Via3 and Via4 are supported')


def _axes(anchor, supply, step=STEP, lateral=25000):
    x, y = anchor
    if supply == 'GND':
        xs = [x + i*step for i in range(-lateral//step, lateral//step + 1)
              if 350000 <= x+i*step <= 750000]
        ys = [y + i*step for i in range(-4, max(1, (GND_Y-y)//step)+1)
              if y-2*step <= y+i*step < GND_Y]
        ys.append(GND_Y)
    else:
        # VDD needs to reach a fixed, existing Metal4 bus connection.
        # Coarser steps bound the state space for distant gates.
        span = abs(x-VDD_X)
        step = max(step, 1000 if span > 150000 else step)
        left, right = min(x,VDD_X)-5000, max(x,VDD_X)+5000
        xs = [x + i*step for i in range((left-x)//step, (right-x)//step+2)
              if left <= x+i*step <= right]
        xs.append(VDD_X)
        ylo, yhi = min(y,VDD_Y)-2000, max(y,VDD_Y)+2000
        ys = [y + i*step for i in range((ylo-y)//step, (yhi-y)//step+2)
              if ylo <= y+i*step <= yhi]
        ys.append(VDD_Y)
    return sorted(set(xs+[x])), sorted(set(ys+[y]))


def astar_power(old, supply, anchor, *, prefer=4, via_penalty=4000,
                margin=CLEARANCE, lateral=25000, max_expansions=110000):
    """Find a sparse Manhattan route through M4/M5 avoiding existing metals.

    Preference and penalty parameters produce alternative proposed paths.
    A successful result is NOT a DRC or connectivity certification.
    """
    if prefer not in (4,5):
        raise ValueError('Unknown routing preference')
    if supply not in ('GND','VDD'):
        raise ValueError('Unsupported supply')
    index = RectangleIndex(old, supply)
    xs, ys = _axes(anchor, supply, lateral=lateral)
    ix = xs.index(anchor[0]); iy = ys.index(anchor[1])
    start = (ix,iy,3,0,0) # x-index, y-index, layer, last axis, via count
    # Source pin is Metal1. It escapes through via1/via2 onto Metal3;
    # postpone Via3 until a CLEAR Metal4 access point is found.
    if (not index.clear(2, square(*anchor,30),extra=35)
            or not index.clear(3,square(*anchor,34),extra=margin)):
        return None
    target_y = GND_Y if supply == 'GND' else VDD_Y

    def goal(node):
        xx,yy,layer,_,_ = node
        if supply == 'GND':
            return layer == 5 and ys[yy] == GND_Y
        return layer == 4 and xs[xx] == VDD_X and ys[yy] == VDD_Y

    def heuristic(node):
        xx,yy,layer,_,_ = node
        if supply == 'GND':
            return abs(target_y - ys[yy]) + (via_penalty * (5-layer) if layer < 5 else 0)
        return (abs(VDD_X-xs[xx])+abs(VDD_Y-ys[yy])
                + (via_penalty * abs(4-layer)))

    counter = itertools.count()
    queue = [(heuristic(start), 0, next(counter), start)]
    scores = {start:0}
    came = {}
    expanded = 0
    while queue and expanded < max_expansions:
        _, cost, _, state = heapq.heappop(queue)
        if scores.get(state) != cost:
            continue
        expanded += 1
        if goal(state):
            points=[];cur=state
            while cur is not None:
                xx,yy,layer,_,_ = cur
                points.append((xs[xx],ys[yy],layer))
                cur=came.get(cur)
            points.reverse()
            return MazeRoute(tuple(points),cost,expanded)
        xi,yi,layer,last_axis,vias=state
        x,y = xs[xi], ys[yi]
        options=[]
        # Sparse grid: orthogonal neighbors; every edge is checked along its
        # entire swept width, not just its endpoints.
        for ni,nj,axis in ((xi-1,yi,1),(xi+1,yi,1),
                           (xi,yi-1,2),(xi,yi+1,2)):
            if ni<0 or ni>=len(xs) or nj<0 or nj>=len(ys):
                continue
            nx,ny = xs[ni],ys[nj]
            if not index.wire_clear(layer,(x,y),(nx,ny)):
                continue
            step = abs(nx-x)+abs(ny-y)
            bend = 450 if last_axis and axis != last_axis else 0
            layer_bias = step//3 if layer == 3 else (step//10 if layer != prefer else 0)
            options.append(((ni,nj,layer,axis,vias), step+bend+layer_bias))
        if vias < 4:
            for next_layer in (layer-1, layer+1):
                if next_layer < 3 or next_layer > 5:
                    continue
                if index.via_clear(x,y,min(layer,next_layer)):
                    options.append(((xi,yi,next_layer,0,vias+1),via_penalty))
        for nxt,inc in options:
            ng=cost+inc
            if ng >= scores.get(nxt,10**20):
                continue
            scores[nxt]=ng
            came[nxt]=state
            heapq.heappush(queue,(ng+heuristic(nxt),ng,next(counter),nxt))
    return None



def _m2_source_escapes(old, supply, anchor, *, max_distance=5000,
                       step=250, max_exits=4):
    """Find safe Metal2 paths to a nearby clear Via2 landing.

    Geometric proposals only. Magic DRC and electrical extraction
    must independently verify every candidate.
    """
    idx = RectangleIndex(old, supply)

    if not idx.clear(2, square(*anchor, 30), extra=35):
        return

    pending = deque([anchor])
    came = {anchor: None}
    exits = []

    while pending and len(exits) < max_exits:
        x, y = pending.popleft()

        if (x, y) != anchor and idx.clear(3, square(x, y, 34)):
            if all(abs(x-a) + abs(y-b) >= 500 for a, b in exits):

                path = []
                p = (x, y)

                while p is not None:
                    path.append(p)
                    p = came[p]

                exits.append((x, y))
                yield tuple(reversed(path))

        for nxt in (
            (x-step, y),
            (x+step, y),
            (x, y-step),
            (x, y+step)
        ):
            nx, ny = nxt

            if nxt in came:
                continue

            distance = (
                abs(nx-anchor[0]) +
                abs(ny-anchor[1])
            )

            if distance > max_distance:
                continue

            if not idx.clear(
                2,
                segment(x, y, nx, ny, 30),
                extra=35
            ):
                continue

            came[nxt] = (x, y)
            pending.append(nxt)


def maze_variants(old, supply, anchor, limit=4):
    """Try alternate layer preferences and via costs; avoid duplicate paths."""
    seen=set();count=0
    for prefer,penalty in ((4,4000),(5,3000),(4,6000),(4,2500),
                           (5,7000),(4,12000),(5,1500)):
        result=astar_power(old,supply,anchor,prefer=prefer,via_penalty=penalty,
                           max_expansions=400000 if supply=='VDD' else 110000)
        if result is None:
            continue
        key=result.points
        if key in seen:
            continue
        seen.add(key)
        yield result
        count+=1
        if count>=limit:
            return


    # Fallback: escape on Metal2 when the source Metal3 is blocked.
    idx = RectangleIndex(old, supply)

    if idx.clear(3, square(*anchor, 34)):
        return

    for m2path in _m2_source_escapes(old, supply, anchor):

        exit_pt = m2path[-1]

        for prefer, penalty in ((4,4000), (5,3000)):

            continuation = astar_power(
                old,
                supply,
                exit_pt,
                prefer=prefer,
                via_penalty=penalty,
                max_expansions=(
                    400000 if supply == "VDD"
                    else 110000
                )
            )

            if continuation is None:
                continue

            points = (
                tuple((x,y,2) for x,y in m2path)
                + ((exit_pt[0], exit_pt[1], 3),)
                + continuation.points[1:]
            )

            if points in seen:
                continue

            seen.add(points)

            yield MazeRoute(
                points,
                continuation.cost,
                continuation.expanded
            )

            count += 1

            if count >= limit:
                return


def _compress(points):
    """Remove collinear intermediate grid points, preserving every via."""
    if len(points)<=2:
        return points
    result=[points[0]]
    for a,b,c in zip(points,points[1:],points[2:]):
        if (a[2]==b[2]==c[2] and
            (a[0]==b[0]==c[0] or a[1]==b[1]==c[1])):
            continue
        result.append(b)
    result.append(points[-1])
    return result


def build_maze_power_tcl(inst,supply,anchor,route):
    """Convert a proposed A* path into legal-size Magic paint operations."""
    pts=_compress(route.points)
    if not pts or pts[0] not in ((*anchor,2),(*anchor,3)):
        raise ValueError('Maze path does not start on source M2/M3 pin')
    if supply=='GND' and not (pts[-1][2]==5 and pts[-1][1]==GND_Y):
        raise ValueError('Maze GND route does not end at its Metal5 bus')
    if supply=='VDD' and pts[-1]!=(VDD_X,VDD_Y,4):
        raise ValueError('Maze VDD route does not end at its Metal4 bus')
    x,y=anchor
    tcl=[f'load {TOP}','select top cell',f'# A-star power {inst}/{supply}']
    def paint(layer,r): tcl_add_shape(tcl,layer,r)
    # Match the existing, previously validated lower-level supply escape.
    for layer,half in (('metal1',28),('via1',18),('metal2',30)):
        paint(layer,square(x,y,half))
    if pts[0][2] == 3:
        for layer,half in (('via2',20),('metal3',34)):
            paint(layer,square(x,y,half))
    for a,b in zip(pts,pts[1:]):
        x,y,layer=a; nx,ny,nlayer=b
        if layer == nlayer:
            if x!=nx and y!=ny:
                raise ValueError('Diagonal maze segment')
            paint({2:'metal2',3:'metal3',4:'metal4',5:'metal5'}[layer],
                  segment(x,y,nx,ny,{2:30,3:M3_WIRE_HALF,4:M4_WIRE_HALF,5:M5_WIRE_HALF}[layer]))
        else:
            if (x,y)!=(nx,ny) or abs(layer-nlayer)!=1:
                raise ValueError('Invalid maze via transition')
            if min(layer,nlayer)==2:
                recipe=(('metal2',30),('via2',20),('metal3',34))
            elif min(layer,nlayer)==3:
                recipe=(('metal3',VIA3_METAL3_HALF),('via3',VIA3_HALF),
                        ('metal4',VIA3_METAL4_HALF))
            elif min(layer,nlayer)==4:
                recipe=(('metal4',VIA4_METAL4_HALF),('via4',VIA4_HALF),
                        ('metal5',VIA4_METAL5_HALF))
            else:
                raise ValueError('Unsupported transition')
            for kind,r in recipe:
                paint(kind,square(x,y,r))
    if supply=='VDD':
        paint('metal4',square(VDD_X,VDD_Y,85))
    tcl.extend([f'save {CAND}',f'puts "PWR_MAZE_SAVED {inst}/{supply}"',
                'quit -noprompt',''])
    return '\n'.join(tcl)

"""Cross-block fanout router: bounded high-metal A* from a verified lower block
Metal3 port to upper block gate inputs. Generates candidates only; DRC and
extracted connectivity MUST be checked by route_16bit before commit.
"""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
import bisect
import heapq
import itertools
from shared import TOP,CAND,rect,square,segment,tcl_add_shape
from contact_recipe import terminal_escape_layers

GRID=2000                  # 20 um global grid
BUCKET=5000
M3_HALF=27
M4_HALF=40
M5_HALF=115
VIA3_M3_HALF=40
VIA3_M4_HALF=55
VIA4_M4_HALF=145
VIA4_M5_HALF=155
CLEARANCE=120              # conservative 1.2 um halo

class Obstacles:
    def __init__(self, old, margin=CLEARANCE):
        self.margin=margin
        self.rects={layer:list(old.get('metal'+str(layer),())) for layer in (3,4,5)}
        self.index={layer:defaultdict(list) for layer in (3,4,5)}
        for layer, boxes in self.rects.items():
            for n,(x1,y1,x2,y2) in enumerate(boxes):
                for i in range(x1//BUCKET,(x2-1)//BUCKET+1):
                    for j in range(y1//BUCKET,(y2-1)//BUCKET+1):
                        self.index[layer][(i,j)].append(n)
        self.cache={}
    def clear(self, layer, box, *, extra=None):
        pad=self.margin if extra is None else extra
        x1,y1,x2,y2=box
        x1-=pad;y1-=pad;x2+=pad;y2+=pad
        key=(layer,x1,y1,x2,y2)
        if key in self.cache:return self.cache[key]
        inds=set()
        for i in range(x1//BUCKET,(x2-1)//BUCKET+1):
            for j in range(y1//BUCKET,(y2-1)//BUCKET+1):
                inds.update(self.index[layer].get((i,j),()))
        good=all(not(x1<b[2] and b[0]<x2 and y1<b[3] and b[1]<y2) for k in inds for b in [self.rects[layer][k]])
        if len(self.cache)>250000:self.cache.clear()
        self.cache[key]=good
        return good
    def wire(self,l,a,b):
        h={3:M3_HALF,4:M4_HALF,5:M5_HALF}[l]
        return self.clear(l,segment(a[0],a[1],b[0],b[1],h))
    def via(self,l,x,y):
        if l==3:
            return self.clear(3,square(x,y,VIA3_M3_HALF)) and self.clear(4,square(x,y,VIA3_M4_HALF))
        if l==4:
            return self.clear(4,square(x,y,VIA4_M4_HALF)) and self.clear(5,square(x,y,VIA4_M5_HALF))
        raise ValueError('Via only between M3/M4 and M4/M5')

@dataclass(frozen=True)
class FoundPath:
    points: tuple[tuple[int,int,int], ...]
    expansions: int


def _coordinates(source, sinks, spacing=GRID, halo=5000):
    # Cover the full fanout including nearby escape corridors.
    allx=[source[0]]+[t.x for t in sinks]
    ally=[source[1]]+[t.y for t in sinks]
    xlo=min(allx)-halo;xhi=max(allx)+halo
    ylo=min(ally)-halo;yhi=max(ally)+halo
    xs=set(range(xlo//spacing*spacing,xhi+spacing,spacing))
    ys=set(range(ylo//spacing*spacing,yhi+spacing,spacing))
    for x in allx:
        xs.update(x+v for v in (0,-300,300,-500,500,-1000,1000,-1500,1500,-3000,3000))
    for y in ally:
        ys.update(y+v for v in (0,-300,300,-500,500,-1000,1000,-1500,1500,-3000,3000))
    return tuple(sorted(v for v in xs if xlo<=v<=xhi)),tuple(sorted(v for v in ys if ylo<=v<=yhi))


def astar_connection(obs, start, goal, xs, ys, *, via_penalty=3000,max_expansions=180000):
    sx,sy=start;gx,gy=goal
    xi=xs.index(sx);yi=ys.index(sy);tx=xs.index(gx);ty=ys.index(gy)
    # Last field is recent travel axis, encourages fewer unnecessary bends.
    st=(xi,yi,3,0,0);terminal=(tx,ty,4)
    def heuristic(n):
        i,j,l,_,_=n
        return abs(xs[i]-gx)+abs(ys[j]-gy)+via_penalty*abs(l-4)
    q=[(heuristic(st),0,0,st)]
    best={st:0};back={};order=itertools.count(1)
    expanded=0
    while q and expanded<max_expansions:
        f,g,_,node=heapq.heappop(q)
        if best.get(node)!=g:continue
        expanded+=1
        i,j,l,axis,vias=node
        if (i,j,l)==terminal:
            pts=[]
            while True:
                ii,jj,ll,_,_=node;pts.append((xs[ii],ys[jj],ll))
                if node not in back:break
                node=back[node]
            return FoundPath(tuple(reversed(pts)),expanded)
        x,y=xs[i],ys[j]
        moves=[]
        for ni,nj,di in ((i-1,j,1),(i+1,j,1),(i,j-1,2),(i,j+1,2)):
            if ni<0 or ni>=len(xs) or nj<0 or nj>=len(ys):continue
            xx,yy=xs[ni],ys[nj]
            if not obs.wire(l,(x,y),(xx,yy)):continue
            length=abs(xx-x)+abs(yy-y)
            bias=length//8 if l==3 else length//20 if l==5 else 0
            bend=150 if axis and axis!=di else 0
            moves.append(((ni,nj,l,di,vias),length+bias+bend))
        if vias<4:
            for other in (l-1,l+1):
                if other<3 or other>5:continue
                if obs.via(min(l,other),x,y):
                    moves.append(((i,j,other,0,vias+1),via_penalty))
        for nxt,weight in moves:
            ng=g+weight
            if ng>=best.get(nxt,10**18):continue
            best[nxt]=ng;back[nxt]=node
            heapq.heappush(q,(ng+heuristic(nxt),ng,next(order),nxt))
    return None


def _simplify(points):
    if len(points)<3:return list(points)
    out=[points[0]]
    for a,b,c in zip(points,points[1:],points[2:]):
        if a[2]==b[2]==c[2] and (a[0]==b[0]==c[0] or a[1]==b[1]==c[1]):continue
        out.append(b)
    out.append(points[-1]);return out


def crossblock_signal_candidate(old, net, sink_terms, source_port, *, max_expansions=180000):
    """Propose a fanout connected to an existing, electrically verified M3 port.

    Source must be a METAL3 port on the original lower block. The top-level
    port label is removed in the extension, but its existing M3 wire remains.
    Avoids painting the previous lower-block output's existing metal2/M5,
    which are not safe to assume are conductively connected to one another.
    """
    sx,sy=source_port
    obs=Obstacles(old)
    if not obs.clear(4,square(sx,sy,VIA3_M4_HALF)):
        return None,None,{'reason':'Source via3 M4 landing blocked'}
    xs,ys=_coordinates(source_port,sink_terms)
    paths=[]
    expansions=[]
    for sink in sink_terms:
        if not obs.clear(3,square(sink.x,sink.y,34)):
            return None,None,{'reason':'Sink M3 terminal blocked','terminal':f'{sink.inst}/{sink.pin}'}
        route=astar_connection(obs,(sink.x,sink.y),source_port,xs,ys,max_expansions=max_expansions)
        if route is None:
            return None,None,{'reason':'A* exhausted','terminal':f'{sink.inst}/{sink.pin}', 'routed_branches':len(paths)}
        paths.append(_simplify(route.points));expansions.append(route.expansions)
    tcl=[f'load {TOP}','select top cell',f'puts "CROSSBLOCK_MAZE {net}"']
    shapes=defaultdict(list)
    def paint(layer,region):
        shapes[layer].append(region)
        tcl_add_shape(tcl,layer,region)
    # The existing lower output metal3 port is the OWNED source conductor.
    # Only paint a local Via3 landing; its M3 conductor already exists.
    paint('metal3',square(sx,sy,VIA3_M3_HALF))
    paint('via3',square(sx,sy,24))
    paint('metal4',square(sx,sy,VIA3_M4_HALF))
    for term,pts in zip(sink_terms,paths):
        for layer,half in terminal_escape_layers(term.layer):
            paint(layer,square(term.x,term.y,half))
        paint('metal2',square(term.x,term.y,34))
        paint('via2',square(term.x,term.y,20))
        paint('metal3',square(term.x,term.y,40))
        for a,b in zip(pts,pts[1:]):
            x,y,layer=a;xx,yy,l2=b
            if layer==l2:
                paint({3:'metal3',4:'metal4',5:'metal5'}[layer],
                      segment(x,y,xx,yy,{3:M3_HALF,4:M4_HALF,5:M5_HALF}[layer]))
            else:
                if (x,y)!=(xx,yy) or abs(layer-l2)!=1:raise ValueError('Invalid maze path')
                recipe=((('metal3',40),('via3',24),('metal4',55)) if min(layer,l2)==3
                        else (('metal4',145),('via4',60),('metal5',155)))
                for kind,half in recipe:paint(kind,square(x,y,half))
    tcl.extend([f'save {CAND}',f'puts "CROSSBLOCK_MAZE_SAVED {net}"','quit -noprompt',''])
    return '\n'.join(tcl),shapes,{'expansions':expansions,'branches':len(paths),
                            'total_path_nodes':sum(len(p) for p in paths)}

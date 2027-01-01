"""One-sided joins and interior landmarks of all active source boundaries.

Absolute coordinates belong to the identified source. Add the occurrence's
'at' vector to place them in the actual output. All on-curves are real.
Additional events are analytical observations, never extra outline nodes.
"""
from detail import cross, differential, edges
from math import atan2, degrees
import json, gzip, pickle, sys
from pathlib import Path
from collections import Counter
from fontTools.misc.bezierTools import calcCubicArcLength,solveQuadratic


def interior(arc):
    if len(arc)==2:return []
    a,b,c,d=arc
    p=b-a
    q=2*(a-2*b+c)
    r=3*(b-c)+d-a
    events={}
    for label,u,v,w in (
            ('x',r.real,q.real,p.real),
            ('y',r.imag,q.imag,p.imag),
            ('bend',cross(q,r),2*cross(p,r),cross(p,q))):
        for t in solveQuadratic(u,v,w):
            if not 1e-7<t<1-1e-7:continue
            value,dir0,k=differential(arc,t)
            if abs(p+t*(q+t*r))<1e-8:
                kind='stationary'
            elif label=='bend':
                # A double curvature root is a flattening, not a reversal.
                kind='inflection' if abs(2*u*t+v)>1e-7 else 'flat'
            else:
                h=2*u*t+v
                kind=label+(' min' if h>1e-7 else ' max' if h<-1e-7 else ' stationary')
            key=round(t,8)
            if key not in events:
                events[key]=[key,round(value.real,4),round(value.imag,4),[]]
            if kind not in events[key][-1]:events[key][-1].append(kind)
    return [events[k] for k in sorted(events)]


def angle(q):
    return round(degrees(atan2(q.imag,q.real)),5) if q else None


def measure(z):
    arcs=list(edges(z))
    out=[]
    pos=0
    for j,(k,arc) in enumerate(arcs):
        incoming=arcs[j-1][1]
        point,v1,bend1=differential(incoming,1.)
        p,v2,bend2=differential(arc,0.)
        assert point==p
        turn=angle(v1.conjugate()*v2)
        if bend1 is None or bend2 is None or turn is None:state='check stationary'
        elif abs(turn)<.3:state='tangent'
        elif abs(turn)<22:state='change in direction'
        else:state='angle'
        length=(abs(arc[-1]-p) if len(arc)==2 else calcCubicArcLength(*[(a.real,a.imag) for a in arc],tolerance=1e-6))
        elem=[k,'L' if len(arc)==2 else 'C',p.real,p.imag,round(pos,4),round(length,4),
              angle(v1),angle(v2),turn,*[round(t,8) if t is not None else None for t in (bend1,bend2)],state,interior(arc)]
        out.append(elem)
        pos+=length
    return out


def run(snapshot,folder):
    F,P=pickle.load(snapshot.open('rb'))[:2]
    counts=Counter()
    columns='command type x y s length incoming outgoing turn kIncoming kOutgoing junction events'.split()
    with gzip.open(folder/'landmarks.jsonl.gz','wt',compresslevel=3) as f:
        print(json.dumps(dict(columns=columns,events=['t','x','y','type'])),file=f)
        for owner,z in sorted(P.items()):
            data=measure(z)
            counts['owners']+=1
            counts['edges']+=len(data)
            for row in data:
                counts[row[-2]]+=1
                for event in row[-1]:counts.update(event[-1])
            print(json.dumps([owner,data],separators=(',',':'),allow_nan=False),file=f)
    counts['placedEdges']=sum(len(P[k])-int(P[k][-1][-2:]==P[k][0]) for gs in F.values()for width,ps in gs.values()for k,_,_ in ps)
    (folder/'landmark-summary.json').write_text(json.dumps(counts,indent=2))
    print(dict(counts))


if __name__=='__main__':run(*map(Path,sys.argv[1:]))

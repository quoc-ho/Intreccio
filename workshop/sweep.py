"""Independent CFF sweep. No catalogue, glyph exceptions or comparison required.
Usage: python workshop/sweep.py build/otf work/sweep [workers]
"""
from pathlib import Path
import math, cmath, sys, csv, gzip, json, hashlib, itertools
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from shapely.geometry import Polygon
from shapely.affinity import translate

def angle(a,b):
    return math.degrees(cmath.phase(b/a)) if a and b else 0

def cross(a,b):
    return a.real*b.imag - a.imag*b.real

def roots(a,b,c):
    if abs(a)<1e-10:
        if abs(b)>1e-10:yield -c/b
    else:
        d=b*b-4*a*c
        if d>=0:
            q=-.5*(b+math.copysign(math.sqrt(d),b))
            yield q/a
            if q:yield c/q

def flatten(p,out,depth=0):
    a,b,c,d=p
    if depth>=15 or (max(abs(cross(b-a,d-a)),abs(cross(c-a,d-a)))<=.08*abs(d-a)
                  and abs(b-a)+abs(c-b)+abs(d-c)-abs(d-a)<.015):
        out.append(d)
        return
    u,v,w=(a+b)/2,(b+c)/2,(c+d)/2
    s,t=(u+v)/2,(v+w)/2
    m=(s+t)/2
    flatten((a,u,s,m),out,depth+1)
    flatten((m,t,w,d),out,depth+1)

def classify(edges):
    # Each endpoint is addressed by the incoming command. Closure has an
    # explicit entry, including the return from the final curve to the move.
    out=[]; path=[edges[0][0]]
    short=1e9; worst=0; where=0; kmax=0; failures=0; flags=[]
    for j,e in enumerate(edges):
        a=e[0];d=e[-1];delta=d-a
        if not delta:flags.append((j,'zero chord',a,0))
        if len(e)==2:
            path.append(d)
            t0=t1=delta; k0=k1=0
        else:
            a,b,c,d=e
            v=b-a;u=c-b;w=d-c
            t0=v or u or w
            t1=w or u or v
            k0=2*cross(v,u)/(3*abs(v)**3) if v else 0
            k1=2*cross(u,w)/(3*abs(w)**3) if w else 0
            if not v or not w:flags.append((j,'collapsed handle',a if not v else d,0))
            A=v-2*u+w; B=2*(u-v); C=v
            ts={i/12 for i in range(13)}
            for attr in ['real','imag']:
                ts.update(t for t in roots(*[getattr(r,attr) for r in (A,B,C)]) if 0<t<1)
            ts.update(t for t in roots(-cross(A,B),2*cross(C,A),cross(C,B)) if 0<t<1)
            vals=[]
            for t in sorted(ts):
                direction=t*t*A+t*B+C
                loc=a+3*v*t+1.5*B*t*t+A*t*t*t
                if abs(direction)<1e-7:
                    if t and t<1:flags.append((j,'stationary interior',loc,t))
                    continue
                k=cross(direction,2*A*t+B)/(3*abs(direction)**3)
                vals.append((loc,direction,k))
                kmax=max(kmax,abs(k))
            if len(vals)>1:
                rotations=[angle(v[1],w[1]) for v,w in zip(vals,vals[1:])]
                opposition=sum(map(abs,rotations))-abs(sum(rotations))
                if opposition>60 and abs(delta)<20:flags.append((j,'short opposing turn',vals[len(vals)//2][0],opposition))
                if max(map(abs,rotations))>135:flags.append((j,'interior reversal',max(vals,key=lambda v:abs(v[2]))[0],max(map(abs,rotations))))
            flatten(e,path)
        short=min(short,abs(delta))
        out.append((t0,t1,k0,k1,abs(delta),len(e)))
    # Rank likely disturbances by tangent mismatch, lever length, *and*
    # material curvature on either flank. Include all sharp joins in counters.
    for j,r in enumerate(out):
        s=out[(j+1)%len(out)]
        t=angle(r[1],s[0])
        if abs(t)>150:flags.append((j,'sharp reversal',edges[j][-1],t))
        if abs(t)>=32:continue
        lever=min(abs(r[1]),abs(s[0]),32)
        score=abs(math.sin(math.radians(t)))*lever
        if t*r[3]<0 and t*s[2]<0: score*=1.6
        if score>worst:worst,where=score,j
        if r[5]==s[5]==2 and .25<abs(t)<8 and min(r[4],s[4])>18:
            flags.append((j,'drifting flat',edges[j][-1],t))
        elif score>4 and min(r[4],s[4])>20:
            flags.append((j,'tangent excursion',edges[j][-1],t))
        elif abs(t)<3 and abs(r[3]-s[2])>.18 and min(r[4],s[4])>15:
            flags.append((j,'abrupt bend',edges[j][-1],abs(r[3]-s[2])))
    poly=Polygon([(z.real,z.imag) for z in path])
    if not poly.is_valid:flags.append((0,'non-simple',path[0],0))
    if poly.area<12:flags.append((0,'tiny component',path[0],poly.area))
    return poly,flags,(len(edges),short,worst,kmax)

@lru_cache(maxsize=26000)
def measured(raw):
    start=raw[0][0];current=start;edges=[]
    for r in raw[1:]:
        edges.append((current,*r));current=r[-1]
    if current!=start:edges.append((current,start))
    return classify(edges)

def sweep(task):
    f,folder=task
    face=f.stem
    seen=0
    font=TTFont(f)
    gs=font.getGlyphSet()
    with gzip.open(folder/(face+'.csv.gz'),'wt',encoding='utf-8',compresslevel=2) as out, gzip.open(folder/(face+'.events.csv.gz'),'wt',encoding='utf-8',compresslevel=2) as fo:
        w=csv.writer(out);e=csv.writer(fo)
        w.writerow('instance gid rings holes components segments shortest_chord tangent_rank peak_k events'.split())
        e.writerow('id instance contour endpoint issue x y measure'.split())
        for gid,name in enumerate(font.getGlyphOrder()):
            key=face+'/'+name
            p=RecordingPen();gs[name].draw(p)
            chains=[];polys=[];signs=[];stats=[];hits=[]
            active=False
            for op,points in p.value:
                if op=='closePath':
                    assert active
                    active=False
                    continue
                assert op in ('moveTo','lineTo','curveTo')
                if op=='moveTo':
                    assert not active
                    chains.append([]);active=True
                assert active
                chains[-1].append(tuple(complex(*v) for v in points))
            assert not active
            for ci,raw in enumerate(chains):
                off=raw[0][0]
                poly,flags,metrics=measured(tuple(tuple(q-off for q in r) for r in raw))
                stats.append(metrics)
                poly=translate(poly,off.real,off.imag)
                signs.append(poly.exterior.is_ccw)
                for j,issue,place,v in flags:
                    hits.append((ci,j,issue,place+off,v))
                for k,other in enumerate(polys):
                    if not poly.is_valid or not other.is_valid:continue
                    if not poly.intersects(other):continue
                    if poly.contains(other) or other.contains(poly):
                        if poly.exterior.is_ccw==other.exterior.is_ccw:
                            hits.append((ci,0,'nested same winding',off,k))
                    elif poly.intersects(other):
                        piece=poly.intersection(other)
                        point=piece.representative_point()
                        hits.append((ci,0,'contact' if piece.area<.01 else 'overlap',complex(point.x,point.y),k))
                polys.append(poly)
            # A nested frame can contain an island of the same winding
            # two levels down. Verify immediate containment separately.
            for ci,poly in enumerate(polys):
                containers=[(p.area,i) for i,p in enumerate(polys)
                            if ci!=i and poly.is_valid and p.is_valid and p.contains(poly)]
                if not containers:continue
                _,other=min(containers)
                if signs[ci]==signs[other]:
                    hits.append((ci,0,'direct winding conflict',chains[ci][0][0],other))
            for ci,j,issue,place,v in hits:
                sig='|'.join([key,str(ci),str(j),issue])
                if issue in ('nested same winding','contact','overlap','direct winding conflict'):
                    sig+='|'+str(v)
                e.writerow([hashlib.blake2s(sig.encode(),digest_size=8).hexdigest(),key,ci,j,issue,round(place.real,3),round(place.imag,3),round(v,4)])
            w.writerow([key,gid,len(chains),signs.count(False),signs.count(True),sum(v[0] for v in stats),
                        round(min([v[1] for v in stats] or [0]),3),round(max([v[2] for v in stats] or [0]),4),
                        round(max([v[3] for v in stats] or [0]),5),len(hits)])
            seen+=1
    return face,seen

if __name__=='__main__':
    folder=Path(sys.argv[2]);folder.mkdir(parents=True,exist_ok=True)
    inputs=sorted(Path(sys.argv[1]).glob('*.otf'))
    with ProcessPoolExecutor(max_workers=int(sys.argv[3]) if len(sys.argv)>3 else 3) as pool:
        for row in pool.map(sweep,((p,folder) for p in inputs)):
            print(*row,flush=True)

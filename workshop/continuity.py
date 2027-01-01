"""Adjudicate paired straight runs through the *filled* drawing.

Candidates are proposals of a single continuing stroke, not source links.
Use opposite sides, then test the intervening corridor. Never infer a
physical Bézier edge in the gap. IDs also key the corresponding manifest.
"""
import csv, gzip, json, pickle, sys
from collections import Counter,defaultdict
from pathlib import Path
from math import hypot
from hashlib import sha256
from tree import translate
from outlines import path
from functools import lru_cache

def point(z,i):
    return complex(*z[i%len(z)][-2:])

def probe(ink,z,i):
    a=point(z,i-1);b=point(z,i)
    v=(b-a)/abs(b-a)
    m=(a+b)/2
    def test(p):return int(ink.contains((p.real,p.imag)))
    # A nearly straight cubic may sag away from its chord.
    if len(z[i%len(z)])==6:
        x,y,u,vv,_,_=z[i]
        m=(a+3*complex(x,y)+3*complex(u,vv)+b)/8
    for d in (2,4,8):
        side=test(m+d*1j*v)-test(m-d*1j*v)
        if side:return a,b,v,side
    return a,b,v,0

def assess(raw,ink,v):
    (i,j),(k,l)=[(int(v['contour'+x]),int(v['cmd'+x])) for x in 'AB']
    a,b,e,side=probe(ink,raw[i],j)
    c,d,f,other=probe(ink,raw[k],l)
    A,B=[float(v['width'+s] or 0) for s in 'AB']
    delta,miss,turn=abs(A-B),abs(float(v['offset'])),abs(float(v['angle']))
    if not side or not other:return 'unresolved','Exposed flank is occluded or ambiguous',0,0,0,0
    if side!=other:return 'rejected','Opposite ink sides',0,0,0,0
    normal=side*1j*(e+f)/abs(e+f)
    # Verify the opposite edge hit is across ink. A width reconstructed
    # into a neighbouring stroke or the exterior does not support a join.
    ok=[]
    for u,t,h in [(a,b,A),(c,d,B)]:
        if not h:ok.append(False);continue
        def filled(p):return ink.contains((p.real,p.imag))
        ok.append(all(filled((u+t)/2+normal*h*q) for q in (.22,.5,.78)))
    default=min((x for x in (A,B,32) if x>0))
    def line(t,r):
        h=(A or default)*(1-t)+(B or default)*t
        p=b*(1-t)+c*t+normal*h*r
        return int(ink.contains((p.real,p.imag)))
    samples=[j/16 for j in range(1,16)]
    grid=[[line(t,r) for t in samples] for r in (.2,.5,.8)]
    filled_rows=[sum(row) for row in grid]
    dark=sum(x==3 for x in map(sum,zip(*grid)))
    white=sum(x==0 for x in map(sum,zip(*grid)))
    shoulders=sum(line(t,-.08)+line(t,1.08) for t in samples)
    widths=bool(A and B and all(ok))
    metrics=dark,white,shoulders,sum(ok)
    if white>=2 and (widths or white>=8):
        return 'rejected','White interval interrupts all three interior tracks',*metrics
    if not widths:
        return 'unresolved','Normal does not establish both flanks',*metrics
    if max(float(v['spread'+x]) for x in 'AB')>max(5,min(A,B)*.095):
        return 'unresolved','One exposed width varies',*metrics
    if max(delta,miss)>max(3,min(A,B)*.105) or turn>2.1:
        return 'unresolved','Taper, offset or directional change needs a local model',*metrics
    if dark==15 and shoulders>=3:
        return 'confirmed','Continuous ink with matched opposite flanks through a crossing or branch',*metrics
    if dark==15 and shoulders<3:
        return 'confirmed','Both flanks continue over an uninterrupted interval',*metrics
    return 'unresolved','Partial occlusion or narrow interruption',*metrics

def rescue(raw,ink,v,initial):
    """Check tentative pairs again, without relying on the first width fit."""
    if initial[0]!='unresolved':return initial+('',)*3
    (i,j),(k,l)=[(int(v['contour'+x]),int(v['cmd'+x])) for x in 'AB']
    a,b,e,side=probe(ink,raw[i],j)
    c,d,f,other=probe(ink,raw[k],l)
    if not side or side!=other:return initial+('',)*3
    def inside(p):return ink.contains((p.real,p.imag))
    def widths(a,b,n):
        result=[]
        for part in (.14,.22,.36,.5,.64,.78,.86):
            p=a+(b-a)*part
            if not inside(p+3*n) or inside(p-3*n):continue
            low=3
            for high in range(6,225,3):
                if not inside(p+high*n):
                    for _ in range(6):
                        mid=(high+low)/2
                        if inside(p+mid*n):low=mid
                        else:high=mid
                    result.append((part,(low+high)*.5));break
                low=high
        # A single short hit near a join is not the opposite flank.
        for ref in sorted(u for t,u in result):
            clean=[(t,u) for t,u in result if abs(u-ref)<max(1.3,.035*ref)]
            if len(clean)<4 or clean[-1][0]-clean[0][0]<.4:continue
            if abs(clean[-1][1]-clean[0][1])>.08*abs(b-a)*(clean[-1][0]-clean[0][0]):continue
            return round(sum(u for t,u in clean)/len(clean),3)
    wa=widths(a,b,e*1j*side);wb=widths(c,d,f*1j*side)
    # A real break cuts across and beyond the putative stroke. This can
    # be decided even if only one flank supplies a stable width.
    n=side*1j*(e+f)/abs(e+f)
    dark=0;clear=0
    for q in range(1,24):
        t=q/24
        p=b*(1-t)+c*t
        width=(wa or wb or 40)*(1-t)+(wb or wa or 40)*t
        if all(inside(p+n*width*r) for r in (.15,.35,.5,.65,.85)):dark+=1
        if not any(inside(p+n*x) for x in (-2,1.5,4,8,12,16,24,32,40,48,64,80,100,120,150,180,210)):
            clear+=1
    meta=(wa,wb,dark)
    if clear>=3 and clear*abs(b-c)/24>=6:
        return ('rejected','Independent full-width sections cross an open gap',*initial[2:],*meta)
    if wa and wb and min(wa,wb)>7 and abs(wa-wb)<max(1.5,.075*min(wa,wb)):
        if dark==23 and abs(float(v['angle']))<1.6 and abs(float(v['offset']))<max(1.75,.08*min(wa,wb)):
            return ('confirmed','Two repeated first-exit widths and 23 complete interior sections',*initial[2:],*meta)
    return initial+meta

def appeal(raw,ink,row,decision):
    """Challenge missing widths with either a local blank or a continuous opposite side.

    An unrelated bar above the interval can defeat a ray that runs to 210
    units. Check the local ink band without letting the bar hide a white
    interruption. A positive finding needs a real, reverse-running side.
    """
    if decision[0]!='unresolved':return decision
    (i,j),(k,l)=[(int(row['contour'+x]),int(row['cmd'+x])) for x in 'AB']
    a,b,e,side=probe(ink,raw[i],j)
    c,d,f,other=probe(ink,raw[k],l)
    if not side or side!=other:return decision
    forward=(e+f)/abs(e+f);normal=forward*1j*side
    def inside(p):return ink.contains((p.real,p.imag))
    def project(z):return (z*forward.conjugate()).real
    def across(z):return (z*normal.conjugate()).real
    length=project(c-b)
    if length<=0:return decision
    angle=abs(float(row['angle']));skew=abs(across(c-b))
    if decision[3]>=2 and length>=15:
        widths=[float(q) for q in (row['widthA'],row['widthB'],decision[-3],decision[-2]) if q]
        radius=max(widths+[32 if widths else 80])+skew+6
        run=best=0
        # Use the local band only for an essentially straight connection.
        if angle<=2.5 and skew<=6:
            for q in range(1,33):
                p=b+(c-b)*(q/33)
                blank=not any(inside(p+normal*u) for u in range(-8,int(radius+3),2))
                run=run+1 if blank else 0
                best=max(best,run)
            if best>=3 and (best-1)*length/33>=9:
                return ('rejected','Blank across the local width band for at least nine units. A more distant stroke cannot bridge the gap.',*decision[2:])
    if decision[2]!=15 or angle>1.5 or skew>3:return decision
    for z in raw:
        for index in range(1,len(z)+1):
            u=point(z,index-1);v=point(z,index)
            if project(u-c)<9 or project(b-v)<9:continue
            wa=across(u-c);wb=across(v-b)
            width=(wa+wb)/2
            if width<10 or width>185 or abs(wa-wb)>max(2,.04*width):continue
            if len(z[index%len(z)])==6 and any(abs(across(complex(x,y)-b)-width)>max(2,.04*width) for x,y in zip(z[index%len(z)][::2],z[index%len(z)][1::2])):continue
            if any(abs(float(value)-width)>.1*width+1.5 for value in decision[-3:-1] if value):continue
            # The opposite edge must be exposed, with ink on the near side.
            delta=max(3,width*.065)
            stations=[b+(c-b)*t/24 for t in range(25)]
            if not all(inside(p+normal*u*width) for p in stations for u in (.12,.38,.62,.88)):continue
            if any(inside(p+normal*(width+delta)) for p in stations):continue
            if not all(inside(p+normal*(width-delta)) for p in stations):continue
            return ('confirmed','Unbroken opposite edge extends past both ends. Four interior tracks and one exterior track agree at 25 stations.',*decision[2:])
    return decision

def run(snapshot,cat):
    F,P=pickle.load(open(snapshot,'rb'))[:2]
    counts=Counter();cache={};last=None
    with (cat/'junctions.csv').open() as f,gzip.open(cat/'continuity.csv.gz','wt',newline='') as out:
        wr=csv.writer(out)
        wr.writerow('junction instance contourA cmdA contourB cmdB decision reason filled15 white15 flank30 endpoints independentA independentB full23'.split())
        for row in csv.DictReader(f):
            rid=row['instance']
            if last!=rid:
                face,g=rid.split('/')
                pieces=F[face][g][1]
                raw=[translate(P[k],x,y) for k,x,y in pieces]
                ink=path(raw)
                last=rid
            loc=[rid]+[row[x] for x in ('contourA','cmdA','contourB','cmdB')]
            result=appeal(raw,ink,row,rescue(raw,ink,row,assess(raw,ink,row)))
            counts[result[0]]+=1
            code='J-'+sha256('/'.join(loc).encode()).hexdigest()[:16]
            wr.writerow([code,*loc,*result])
    print('Interrupted edge proposals',counts)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

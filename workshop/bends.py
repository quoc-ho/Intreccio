"""Measure curvature landmarks inside every cubic in a generated tree.

This pass is independent of labels and sampling grids. The numerator of
signed curvature is a quadratic. Critical points of curvature are real
roots of a polynomial of degree at most five. Refine near-zero speed
locations separately. Keep parameters relative to their original cubic.
No part of a drawing is rewritten. Compare this table with the continuous
arc-length scans in scan.py, relative.py and flanks.py.

    python workshop/bends.py work/after.pkl work/catalogue
"""
import csv, gzip, json, math, pickle, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

def roots(coeffs):
    """Real roots strictly inside the parameter range. Coefficients run low to high."""
    if not np.any(coeffs):return []
    scale=max(abs(k) for k in coeffs)
    k=len(coeffs)-1
    while k and abs(coeffs[k])<=1e-13*scale:k-=1
    if k==0:return []
    if k==1:candidates=[-coeffs[0]/coeffs[1]]
    elif k==2:
        c,b,a=coeffs[:3]
        disc=b*b-4*a*c
        if disc<0:return []
        q=-.5*(b+math.copysign(math.sqrt(disc),b))
        candidates=[q/a,c/q] if q else [0.]
    else:
        candidates=[float(v.real) for v in np.roots(coeffs[:k+1][::-1]) if abs(v.imag)<2e-7]
    output=[]
    for t in sorted(candidates):
        if 1e-8<t<1-1e-8 and (not output or t-output[-1]>1e-7):
            output.append(float(t))
    return output

def diff(a):
    return [x*i for i,x in enumerate(a) if i]

def dot(a,b):return a.real*b.real+a.imag*b.imag
def cross(a,b):return a.real*b.imag-b.real*a.imag
def evaluate(a,b,c,d):
    # v(t) = a0 + a1 t + a2 t² is B', n = v × v', q = |v|².
    u=3*(b-a)
    v=6*(a-2*b+c)
    w=3*(d-a+3*(b-c))
    n=[cross(u,v),2*cross(u,w),cross(v,w)]
    q=[dot(u,u),2*dot(u,v),dot(v,v)+2*dot(u,w),2*dot(v,w),dot(w,w)]
    critical=2*np.convolve(diff(n),q)-3*np.convolve(n,diff(q))
    extrema=roots(critical); inflections=roots(n)
    slow=roots(diff(q))
    def pos(t):return a+t*(u+t*(v*.5+t*w/3))
    def vel(t):return u+t*(v+t*w)
    def curvature(t):
        speed=abs(vel(t))
        if speed<1e-7:return None
        return (n[0]+t*(n[1]+t*n[2]))/speed**3
    def tangent(t,incoming):
        r=vel(t)
        if abs(r)<1e-7:r=(v+2*t*w)*(-1 if incoming else 1)
        return r if r else w
    poles=[0.,*slow,1.]
    minimum,speed_t=min((abs(vel(t)),t) for t in poles)
    # Split at the coordinate-axis crossings of the tangent. Angles no
    # longer depend on wrapped phase or treatment of a near vertical edge.
    events=sorted(set(poles+extrema+inflections+
              roots([u.real,v.real,w.real])+roots([u.imag,v.imag,w.imag])))
    net=total=0.
    for a0,a1 in zip(events,events[1:]):
        left=tangent(a0,False);right=tangent(a1,True)
        turn=math.degrees(math.atan2(cross(left,right),dot(left,right)))
        net+=turn;total+=abs(turn)
    ks=[(curvature(t),t) for t in [0.,*extrema,1.]]
    peak,at=max(((abs(k),t) for k,t in ks if k is not None),default=(0.,0.))
    # Reversals of projection onto the chord expose tiny hooks even if
    # the two end tangents happen to agree. A real loop can intentionally
    # turn through more than 90 degrees relative to its chord.
    chord=d-a
    axis=chord/abs(chord) if chord else 1+0j
    limits=[0.,*roots([dot(vv,axis) for vv in (u,v,w)]),1.]
    recoil=sum(max(0.,dot(pos(i)-pos(j),axis)) for i,j in zip(limits,limits[1:]))
    seq=[z for z,t in ks if z is not None]
    variation=sum(abs(y-x) for x,y in zip(seq,seq[1:]))
    excess=max(0.,total-abs(net))
    return (minimum,speed_t,net,total,excess,recoil,peak,at,variation,inflections,ks)

def run(src,out):
    with open(src,'rb') as stream:f,p=pickle.load(stream)[:2]
    instances=defaultdict(list)
    for face,glyphs in f.items():
        for glyph,(_,parts) in glyphs.items():
            for name,x,y in parts:instances[name].append((face+'/'+glyph,x,y))
    stats=Counter()
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    with gzip.open(out/'bends.csv.gz','wt',compresslevel=4) as table:
        wr=csv.writer(table)
        wr.writerow('owner command example users x0 y0 x1 y1 speed tSpeed net absolute excess backtrack kPeak tPeak variation inflections curvatureByParameter'.split())
        for name,rows in p.items():
            count=len(instances[name])
            first,x,y=instances[name][0]
            for j,row in enumerate(rows[1:],1):
                if len(row)!=6:continue
                start=rows[j-1][-2:]
                measurements=evaluate(complex(*start),*(complex(x,y) for x,y in zip(row[::2],row[1::2])))
                speed,at,net,absolute,excess,recoil,peak,t,variation,inflections,ks=measurements
                stats['source cubics']+=1;stats['placed cubics']+=count
                if speed<1e-7:stats['zero speed']+=1
                if len(inflections)>1:stats['multiple inflections']+=1
                if excess>3:stats['opposing over 3 degrees']+=1
                if recoil>.25:stats['recoil over one quarter unit']+=1
                wr.writerow([name,j,first,count,start[0]+x,start[1]+y,row[4]+x,row[5]+y,
                    *[round(q,7) for q in measurements[:9]],
                    ' '.join(f'{h:.7f}' for h in inflections),
                    ' '.join(f'{h:.7f}='+('undefined' if k is None else f'{k:.8f}') for k,h in ks)])
    print(dict(stats),flush=True)
    (out/'bends.json').write_text(json.dumps(stats,indent=2))
if __name__=='__main__':run(*sys.argv[1:])

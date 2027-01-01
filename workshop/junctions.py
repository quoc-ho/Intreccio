"""Propose interrupted straight edges, independently of pre-existing stroke widths.
Match directions and projected offset first. Then compare both exposed flanks
using the three normal cuts, discarding oblique hits and very long rays.
"""
from tree import *
from math import hypot,atan2,degrees
import gzip,csv,itertools
def spans(z):
    for j,(a,b) in enumerate(zip(z,z[1:]+[z[0]]),1):
        x,y=a[-2:];dx=b[-2]-x;dy=b[-1]-y
        length=hypot(dx,dy)
        if length<48:continue
        u,v=dx/length,dy/length
        if len(b)>2 and max(abs((b[i]-x)*v-(b[i+1]-y)*u) for i in [0,2])>min(4,.032*length):continue
        yield j,x,y,b[-2],b[-1],u,v
def candidates(pieces,pool):
    flanks={(i,j):s for i,(src,x,y) in enumerate(pieces) for j,*s in spans(translate(pool[src],x,y))}
    for key,(x,y,X,Y,u,v) in flanks.items():
        for other,(h,k,H,K,t,w) in flanks.items():
            if key==other or u*t+v*w<.989:continue
            gap=(h-X)*u+(k-Y)*v
            if not 7<gap<300:continue
            a=(h-X)*v-(k-Y)*u
            b=(h-X)*w-(k-Y)*t
            if max(abs(a),abs(b))>min(32,12+gap*.11):continue
            yield key,other,round(gap,2),round(degrees(atan2(u*w-v*t,u*t+v*w)),3),round((a+b)/2,2)
def thickness(record):
    if not record:return None,None,''
    valid=[(float(record['width'+s]),record['other'+s]+'.'+record['command'+s]) for s in ('30','50','70') if float(record['angle'+s])<9 and 3<float(record['width'+s])<220]
    if len(valid)<2:return None,None,''
    widths,edges=zip(*valid)
    return round(sum(widths)/len(widths),2),round(max(widths)-min(widths),2),' '.join(edges)
def run(data,cat):
    F,P=data[:2]
    groups=Counter()
    with gzip.open(cat/'normals.csv.gz','rt') as inp,(cat/'junctions.csv').open('w') as out:
        w=csv.writer(out)
        w.writerow('instance contourA cmdA contourB cmdB length angle offset widthA spreadA oppositeA widthB spreadB oppositeB change condition'.split())
        for rid,records in itertools.groupby(csv.DictReader(inp),lambda v:v['id']):
            face,g=rid.split('/',1);raw=F[face][g][1]
            probes={(int(v['contour']),int(v['command'])):v for v in records}
            for a,b,gap,ang,dist in candidates(raw,P):
                A=thickness(probes.get(a));B=thickness(probes.get(b))
                delta=None if A[0] is None or B[0] is None else round(B[0]-A[0],2)
                if delta is None:state='insufficient clean samples'
                elif max(A[1],B[1])>5:state='variable'
                elif abs(delta)>6 or abs(dist)>7 or abs(ang)>3:state='compare'
                else:state='close'
                groups[state]+=1
                w.writerow([rid,*a,*b,gap,ang,dist,*A,*B,delta,state])
    print(groups)
if __name__=='__main__':run(pickle.load(open(sys.argv[1],'rb')),Path(sys.argv[2]))

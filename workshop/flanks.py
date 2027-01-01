"""Look for a small turn against the prevailing turn of both flanks.

Run on the immutable tree from workshop/tree.py. The test follows contours
through the seam. It uses signed vector bearings to avoid both axis bias and
dependence on the arbitrary number of segments within a smooth flank.
Distances are in native design units. A flag is a request for visual review.
"""
import csv, math, pickle, sys, gzip
from bisect import bisect_right
from pathlib import Path
from hashlib import blake2s
from collections import defaultdict

def angle(a,b):
    z=a.conjugate()*b
    return math.degrees(math.atan2(z.imag,z.real))

def tangent(seg):
    return next((p-seg[0] for p in seg[1:] if p!=seg[0]),0j)

def sample(seg, out, depth=0):
    if len(seg)==2:
        out.append(seg[-1])
        return
    a,b,c,d=seg
    err=abs(a-b)+abs(b-c)+abs(c-d)-abs(d-a)
    if depth>15 or (err<.002 and (abs(a-d)<6 or err<1e-9)):
        out.append(d)
        return
    r,s,t=(a+b)/2,(b+c)/2,(c+d)/2
    u,v=(r+s)/2,(s+t)/2
    m=(u+v)/2
    sample((a,r,u,m),out,depth+1)
    sample((m,v,t,d),out,depth+1)

def locate(rows):
    a=complex(*rows[0])
    pts=[a]; marks=[]; edges=[]
    for r in rows[1:]+([rows[0]] if rows[-1][-2:]!=rows[0] else []):
        seg=(pts[-1],*(complex(x,y) for x,y in zip(r[::2],r[1::2])))
        marks.append(len(pts)-1)
        edges.append(seg)
        sample(seg,pts)
    s=[0.]
    for p,q in zip(pts,pts[1:]):s.append(s[-1]+abs(q-p))
    length=s[-1]
    def at(t):
        t%=length
        j=bisect_right(s,t)-1
        if j==len(pts)-1:return pts[-1]
        return pts[j]+(pts[j+1]-pts[j])*((t-s[j])/(s[j+1]-s[j]))
    # A join can be a small, deliberate beak. Test both sides even then.
    for j,i in enumerate(marks):
        left,right=edges[j-1],edges[j]
        ti,to=-tangent(left[::-1]),tangent(right)
        a=pts[i];d=s[i]
        jump=angle(ti,to)
        kind=('L' if len(left)==2 else 'C')+('L' if len(right)==2 else 'C')
        if not ti or not to:
            yield j,a,kind,'stationary',0.,0.,0.,0.,0.
            continue
        if abs(jump)<.16:continue
        best={}
        for w in [6,14,28,55]:
            if length<=w*4:continue
            pre,post=a-at(d-w),at(d+w)-a
            earlier,following=at(d-w)-at(d-2*w),at(d+2*w)-at(d+w)
            lf,rf=angle(pre,ti),angle(to,post)
            adv=angle(pre,post)
            env=max(abs(angle(earlier,pre)),abs(angle(post,following)))
            if min(abs(pre),abs(post))<w*.85:continue
            excursion=abs(jump)*w/57.29578
            if lf*jump<0 and rf*jump<0 and min(abs(lf),abs(rf))>.1 and max(abs(lf),abs(rf))<45:
                key='opposed'
            elif max(abs(lf),abs(rf))<1.1 and env<1.5 and abs(jump)<12:
                key='straight'
            elif abs(jump)<16 and max(abs(lf),abs(rf))<18 and env<15:
                key='isolated'
            else:continue
            score=excursion/(1+env*.06)
            if key not in best or score>best[key][0]:
                best[key]=(score,w,lf,rf)
        for key,(score,w,lf,rf) in best.items():
            if score>=.25:yield j,a,kind,key,jump,w,lf,rf,score

def run(tree,target):
    with open(tree,'rb') as stream:faces,parts=pickle.load(stream)[:2]
    uses=defaultdict(list)
    for f,ns in faces.items():
        for g,(_,vv) in ns.items():
            for k,x,y in vv:uses[k].append((f+'/'+g,x,y))
    with gzip.open(target,'wt',compresslevel=3) as out:
        w=csv.writer(out);w.writerow('id instance x y source vertex type kind tangent window left right score'.split())
        count=0
        for k,v in parts.items():
            for j,p,kind,key,*values in locate(v):
                for rid,x,y in uses[k]:
                    d=blake2s(f'{rid}|{k}|{j}|{key}|{x}|{y}'.encode(),digest_size=8).hexdigest()
                    w.writerow([d,rid,x+p.real,y+p.imag,k,j,kind,key,*[round(q,4) for q in values]])
                    count+=1
    print(len(faces),len(parts),count)
if __name__=='__main__':run(*sys.argv[1:])

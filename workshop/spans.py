"""Measure authored intervals, including both joins with the surrounding contour."""
from tree import *
from math import atan2,degrees
import csv
def angle(z,w):
    v=w*z.conjugate()
    return degrees(atan2(v.imag,v.real)) if z and w else 0
def audit(snapshot,out):
    F,P,T=pickle.load(snapshot.open('rb'))[:3];U=users(F)
    counter=Counter()
    def points(r):return [complex(*k) for k in zip(r[::2],r[1::2])]
    with (out/'spans.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow('source owner example uses role start stop dx dy first_angle last_angle entry_turn exit_turn internal_max_corner approximate_length'.split())
        for owner,spans in T.items():
            if not spans:continue
            edges=[];r=P[owner];prev=points(r[0])[0]
            for i,row in enumerate(r[1:]+[r[0]],1):
                z=[prev]+points(row);prev=z[-1]
                if len(z)==2 and z[0]==z[1]:continue
                a=next(pt-z[0] for pt in z if pt!=z[0])
                b=next(z[-1]-pt for pt in reversed(z) if pt!=z[-1])
                if len(z)==2:length=abs(a)
                else:
                    start,p,q,end=z;L=start;length=0
                    for m in range(1,17):
                        t=m/16;u=1-t
                        e=u**3*start+3*t*u*u*p+3*t*t*u*q+t**3*end
                        length+=abs(e-L);L=e
                edges.append((i,z[0],z[-1],a,b,length))
            for parent,lo,hi,role in spans:
                indices=[idx for idx,e in enumerate(edges) if lo<=e[0]<hi]
                if not indices:
                    counter['move only']+=1;continue
                i,j=indices[0],indices[-1];start=edges[i];end=edges[j]
                d=end[2]-start[1]
                vals=[d.real,d.imag,angle(1,start[3]),angle(1,end[4]),angle(edges[i-1][4],start[3]),
                      angle(end[4],edges[(j+1)%len(edges)][3]),
                      max([abs(angle(edges[h-1][4],edges[h][3])) for h in indices[1:]] or [0]),sum(edges[k][5] for k in indices)]
                w.writerow([parent,owner,U[owner][0],len(U[owner]),role,lo,hi,*[round(t,4) for t in vals]])
                counter['measured']+=1
                if parent.startswith('Serifs.json') or any(t in role.lower() for t in ['ledge','bracket','head','foot','serif']):counter['named serif intervals']+=1
    print(counter)
if __name__=='__main__':audit(*map(Path,sys.argv[1:]))

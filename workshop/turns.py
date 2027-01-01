"""Independent junction and segment scan, including the wraparound.
Reports tangent errors in degrees and geometric deviation estimates for
straight runs and round turns. Fast candidate ranking, not a design decision.
"""
from tree import *
import csv,math,cmath
def inspect(rows):
    prev=complex(*rows[0]);start=prev
    edges=[]
    for j,row in enumerate(rows[1:]+[rows[0]],1):
        target=complex(*row[-2:])
        if len(row)==2 and prev==target:continue
        v=[prev]+[complex(x,y) for x,y in zip(row[::2],row[1::2])]
        edges.append((j,v))
        prev=target
    for i,(j,u) in enumerate(edges):
        k,v=edges[(i+1)%len(edges)]
        A=u[-1]-u[-2];B=v[1]-v[0]
        if not (A and B):continue
        turn=math.degrees(cmath.phase(B/A))
        a,b=abs(u[-1]-u[0]),abs(v[-1]-v[0])
        arm=min(abs(A),abs(B))
        def bend(u):
            a=u[1]-u[0];b=u[-1]-u[-2]
            return math.degrees(cmath.phase(b/a)) if a and b else 0
        c,d=bend(u),bend(v)
        desc='curve' if len(v)==4 else 'line'
        desc=('curve' if len(u)==4 else 'line')+'-'+desc
        kind='ordinary'
        if (min(a,b)<6 and abs(turn)>20):kind='short ledge'
        elif abs(turn)>153:kind='acute'
        elif desc=='line-line' and .5<abs(turn)<9:kind='bent straight'
        elif 1.2<abs(turn)<34 and min(a,b)>12:kind='join'
        elif desc=='curve-curve' and c*d>0 and c*turn<0 and abs(turn)>.4:kind='reversal'
        elif min(a,b)<9:kind='short'
        if kind=='ordinary':continue
        score=math.sin(math.radians(abs(turn)))*min(arm,35)
        yield j,k,round(u[-1].real,3),round(u[-1].imag,3),desc,kind,*map(lambda a:round(a,4),[turn,c,d,min(a,b),arm,score])
def scan(data,path):
    f,p=data[:2];U=users(f)
    with path.open('w') as fo:
        w=csv.writer(fo);w.writerow('owner example count incoming outgoing x y type kind corner before after chord arm displacement'.split())
        for k,z in p.items():
            for row in inspect(z):w.writerow([k,U[k][0],len(U[k]),*row])
if __name__=='__main__':scan(pickle.load(open(sys.argv[1],'rb')),Path(sys.argv[2]))

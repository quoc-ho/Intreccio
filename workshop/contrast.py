"""Width distributions independent of segment boundaries and path direction.

Use as a triage aid. At a counter a genuine flank must reach the opposite
boundary of that same band. Avoid measurements into branches. Never compare
the values for unrelated contours or equate a serif with a bowl.
"""
import csv,gzip,sys,pickle
from pathlib import Path
from ctypes import CDLL,c_int,c_void_p,c_double
import numpy as np
from tree import translate
def run(src,out):
    F,P=pickle.load(open(src,'rb'))[:2]
    op=CDLL(str(Path(__file__).with_name('contrast.so'))).bands
    op.argtypes=[c_int,c_void_p,c_void_p,c_int]
    cap=100000
    buf=(c_double*(10*cap))()
    out.mkdir(exist_ok=True,parents=True)
    with gzip.open(out/'width.csv.gz','wt',compresslevel=3) as output, gzip.open(out/'samples.csv.gz','wt',compresslevel=3) as details:
        w=csv.writer(output);s=csv.writer(details)
        w.writerow('face glyph band count good thin light mid heavy thick ratio thinContour thinCommand x y direction oppositeContour oppositeCommand'.split())
        s.writerow('face glyph contour command x y direction width angle otherContour otherCommand step'.split())
        for name,gs in F.items():
            number=0
            for g,(_,parts) in gs.items():
                raw=[]
                for key,dx,dy in parts:
                    z=translate(P[key],dx,dy)
                    for i,r in enumerate(z+[z[0]]):
                        raw.extend([len(r) if i else 0,*r,*([0]*(6-len(r)))])
                if not raw:continue
                n=op(len(raw)//7,(c_double*len(raw))(*raw),buf,cap)
                if n<0:raise ValueError((name,g,'overflow'))
                number+=n
                rows=np.ctypeslib.as_array(buf)[:10*n].reshape(-1,10)
                valid=(rows[:,6]<=12)&(rows[:,5]>1.)&(rows[:,5]<230)
                angle=np.abs((rows[:,4]+90)%180-90)
                for label,test in [('all',valid),('rise',valid&(angle>70)),('level',valid&(angle<20)),('opposite',valid&(rows[:,0]!=rows[:,7]))]:
                    good=rows[test]
                    if len(good)<6:continue
                    i=np.argsort(good[:,5])
                    r=good[i[int(.05*(len(i)-1))]]
                    t=[good[i[int(p*(len(i)-1))],5] for p in (.05,.15,.5,.85,.95)]
                    w.writerow([name,g,label,n,len(good),*np.round(t,3),round(t[-1]/t[0],3),int(r[0]),int(r[1]),*np.round(r[2:5],2),int(r[7]),int(r[8])])
                if g in ('O','o','H','n','e','s','four','T_h','B','P','R','X','W','y','v','w','x','p.sc','d.sup','t.sup','h.sup','s.sup','B.sup','P.sup','R.sup','O.sup','D.sup'):
                    s.writerows([name,g,*r] for r in np.round(rows,3))
            print(name,number,flush=True)
if __name__=='__main__':run(*map(Path,sys.argv[1:3]))

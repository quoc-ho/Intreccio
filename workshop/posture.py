"""Measure sustained paired runs in the full inventory, including closure.

Build posture.cpp as a shared object first. Supply a tree snapshot and
an output directory. All coordinates are unscaled and relative to the
native origin. A warning is a prompt to inspect a drawing.
"""
from tree import translate
from pathlib import Path
from ctypes import CDLL,c_int,c_double,c_void_p
import csv,pickle,sys,json,gzip
from collections import Counter

def measure(data,dest):
    F,P=data[:2]
    dest.mkdir(parents=True,exist_ok=True)
    op=CDLL(str(Path(__file__).with_name('posture.so'))).posture
    op.argtypes=[c_int,c_void_p,c_void_p,c_int]
    buf=(c_double*(23*512))()
    stats={}
    with gzip.open(dest/'runs.csv.gz','wt',compresslevel=3) as out,open(dest/'status.csv','w') as ledger:
        w=csv.writer(out);record=csv.writer(ledger)
        w.writerow('face glyph low high left right y angle_l angle_r angle width dev_l dev_r trimmed ci_l cmd_l ci_r cmd_r w19 diff19 w50 diff50 w81 diff81 verified location_l location_r'.split())
        record.writerow('face glyph runs stable over120'.split())
        for name,gs in F.items():
            c=Counter()
            for g,(advance,parts) in gs.items():
                raw=[]
                for key,x,y in parts:
                    z=translate(P[key],x,y)
                    for i,r in enumerate(z+[z[0]]):
                        raw.extend([len(r) if i else 0,*r,*([0]*(6-len(r)))])
                n=op(len(raw)//7,(c_double*len(raw))(*raw),buf,512) if raw else 0
                if n<0:raise ValueError((name,g))
                stable=longest=0
                for i in range(n):
                    r=buf[i*23:(i+1)*23]
                    if r[22]>=2 and r[11]<.35:
                        stable+=1
                        if r[1]-r[0]>=120:longest+=1
                    w.writerow([name,g,*[int(x) if x.is_integer() else round(x,5) for x in r],
                                parts[int(r[12])][0],parts[int(r[14])][0]])
                record.writerow([name,g,n,stable,longest])
                c.update(dict(glyphs=1,scanned=int(bool(parts)),runs=n,stable=stable,long=longest))
            stats[name]=c
    (dest/'summary.json').write_text(json.dumps(stats,indent=2))
if __name__=='__main__':
    measure(pickle.load(open(sys.argv[1],'rb')),Path(sys.argv[2]))

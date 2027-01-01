"""Slide cumulative-angle windows scaled by qualified normal probes.
Run after tools/review.py. The distance to the width donor is reported.
A negative distance denotes use of a 40-unit reference where no paired
probe exists. Coordinates remain in the native glyph frame.
"""
from pathlib import Path
from ctypes import CDLL,c_int,c_void_p,c_double
from collections import Counter
import json,csv,pickle,gzip,itertools,sys,subprocess
from statistics import median
from tempfile import TemporaryDirectory
from tree import translate

def groups(file):
    for rid,rows in itertools.groupby(csv.DictReader(file),lambda r:r['id']):
        result={}
        for row in rows:
            if row['condition']!='paired':continue
            values=[float(row['width'+s]) for s in ('30','50','70')]
            if min(values)>3 and max(values)<230 and max(float(row['angle'+s]) for s in ('30','50','70'))<10:
                result[int(row['contour']),int(row['command'])]=median(values)
        yield rid,result

def inspect(work,lib):
    faces,pool=pickle.load((work/'after.pkl').open('rb'))[:2]
    path=work/'catalogue'
    func=CDLL(str(lib)).relative
    func.argtypes=[c_int,c_void_p,c_void_p]
    counts=Counter()
    with gzip.open(path/'normals.csv.gz','rt') as f,gzip.open(path/'relative.csv.gz','wt',compresslevel=4) as out:
        wr=csv.writer(out)
        wr.writerow('id contour length paired_vertices sampled_vertices'.split()+
                    [item+scale for scale in ['20','65','160'] for item in ('excess','command','x','y','width','distance','signed','absolute')])
        it=groups(f)
        match,data=next(it,(None,{}))
        vals=(c_double*27)()
        for face,glyphs in faces.items():
            for g,(w,pieces) in glyphs.items():
                rid=face+'/'+g
                widths=data if rid==match else {}
                for i,(source,x,y) in enumerate(pieces):
                    z=translate(pool[source],x,y)
                    raw=[v for j,row in enumerate(z+[z[0]]) for v in (len(row),*row,*([0]*(6-len(row))),widths.get((i,j),0))]
                    n=func(len(z),(c_double*len(raw))(*raw),vals)
                    if n<3:raise ValueError((rid,i,n))
                    wr.writerow([rid,i]+[int(v) if v.is_integer() else round(v,4) for v in vals])
                    counts['contours']+=1
                    counts['sampled vertices']+=n
                    counts['with local scale' if vals[1] else 'reference scale']+=1
                    counts['excess over 24 at 0.2 widths']+=vals[3]>24.0
                counts['glyphs']+=1
                if rid==match:match,data=next(it,(None,{}))
            print(face,counts,flush=True)
        assert match is None
    (path/'relative.json').write_text(json.dumps(counts,indent=2))

if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        lib=Path(tmp)/'relative.so'
        subprocess.run(['g++','-O3','-fPIC','-std=c++17','-shared',Path(__file__).with_suffix('.cpp'),'-o',lib],check=True)
        inspect(Path(sys.argv[1]),lib)

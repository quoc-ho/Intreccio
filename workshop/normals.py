from scan import *
import gzip
def run(data,out):
    F,P=data[:2];lib=CDLL(str(Path(__file__).with_name('normals.so')))
    normals=lib.normals;normals.argtypes=[c_int,c_void_p,c_void_p,c_int]
    buf=(c_double*(17*20000))();counts=Counter()
    with gzip.open(out/'normals.csv.gz','wt',compresslevel=1) as file:
        w=csv.writer(file)
        w.writerow('id contour command width30 angle30 other30 command30 x y tangent width50 angle50 other50 command50 width70 angle70 other70 command70 condition'.split())
        for name,glyphs in F.items():
            for g,(advance,pieces) in glyphs.items():
                raw=[]
                for k,x,y in pieces:
                    z=translate(P[k],x,y)
                    for j,r in enumerate(z+[z[0]]):raw.extend([len(r) if j else 0]+r+[0]*(6-len(r)))
                if not raw: continue
                n=normals(len(raw)//7,(c_double*len(raw))(*raw),buf,20000)
                assert n>=0
                for i in range(n):
                    r=buf[i*17:i*17+17]
                    widths=[r[t] for t in [2,9,13]]
                    if min(widths)<=0:status='obscured'
                    elif max(r[3],r[10],r[14])>18:status='turn or junction'
                    elif len(set([r[4],r[11],r[15]]))>1:status='opposite changes'
                    elif max(widths)-min(widths)>.18*max(widths):status='varying'
                    else:status='paired'
                    counts[status]+=1
                    w.writerow([name+'/'+g]+[int(v) if v.is_integer() else round(v,2) for v in r]+[status])
            print(name,counts,flush=True)
    dump(out/'width-counts.json',counts)
if __name__=='__main__':run(pickle.load(open(sys.argv[1],'rb')),Path(sys.argv[2]))

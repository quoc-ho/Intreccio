"""Inspect the transverse ink bands on both sides of each MATH splice.

Profile the physical ends, independent of the recorded full advance. Also
retain the latter and its difference from the two ink extrema. A physical
edge can include a deliberate sidebearing or extend past an assembly seam.
"""
import csv,sys,math
from pathlib import Path
from functools import lru_cache
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from sweep import flatten

def boundary(g):
    pen=RecordingPen()
    g.draw(pen)
    out=[]
    for op,pts in pen.value:
        if op=='moveTo':out.append([complex(*pts[0])])
        elif op=='lineTo':out[-1].append(complex(*pts[0]))
        elif op=='curveTo':flatten((out[-1][-1],*(complex(*p) for p in pts)),out[-1])
        else:
            assert op=='closePath'
            out[-1].append(out[-1][0])
    return out

def inspect(folder,out):
    with (out/'splices.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow('face axis glyph order part next lengthA lengthB overlap samples bandA bandB drift check separated'.split())
        for file in sorted(folder.glob('IntreccioMath*.otf')):
            tt=TTFont(file)
            data=tt['MATH'].table.MathVariants
            gs=tt.getGlyphSet()
            @lru_cache(None)
            def outline(name):return boundary(gs[name])
            for a in ['Vert','Horiz']:
                @lru_cache(None)
                def sections(name):
                    lines=outline(name)
                    if a=='Horiz':lines=[[complex(p.imag,p.real)for p in z]for z in lines]
                    vertices=[p for z in lines for p in z]
                    return min(p.imag for p in vertices),max(p.imag for p in vertices),lines
                def bands(k,d,positive,rail=False):
                    lo,hi,lines=sections(k.glyph)
                    y=hi-d if positive else lo+d
                    xs=[]
                    # Report detached ink separately if it does not run
                    # as deep as the advertised connector (e.g. an index).
                    stop=hi-k.EndConnectorLength+.5 if positive else lo+k.StartConnectorLength-.5
                    for points in lines:
                        if rail and not min(p.imag for p in points)<=stop<=max(p.imag for p in points):continue
                        for p,q in zip(points,points[1:]):
                            if (p.imag>y)==(q.imag>y):continue
                            xs.append(p.real+(q.real-p.real)*(y-p.imag)/(q.imag-p.imag))
                    return sorted(round(u,2)for u in xs)
                coverage=getattr(data,a+'GlyphCoverage').glyphs
                for g,s in zip(coverage,getattr(data,a+'GlyphConstruction'),strict=True):
                    if not s.GlyphAssembly:continue
                    members=s.GlyphAssembly.PartRecords
                    assert any(x.PartFlags&1 for x in members)
                    def residual(p):
                        low,high,_=sections(p.glyph)
                        return round(high-low-p.FullAdvance,2)
                    for repeat in (0,1,2):
                        sequence=[p for p in members for _ in range(repeat if p.PartFlags&1 else 1)]
                        for i,(p,q) in enumerate(zip(sequence,sequence[1:])):
                            cap=min(p.EndConnectorLength,q.StartConnectorLength)
                            least=data.MinConnectorOverlap
                            records=[];isolated=set()
                            for distance in (1.125,least/4,least*.5,least*.85):
                                x=bands(p,distance,True);y=bands(q,distance,False)
                                if len(x)!=len(y):
                                    u=bands(p,distance,True,True);v=bands(q,distance,False,True)
                                    if u and v and len(u)==len(v):
                                        isolated.update(set(x)-set(u));isolated.update(set(y)-set(v))
                                        x,y=u,v
                                err=max((abs(h-k) for h,k in zip(x,y)),default=1e6) if len(x)==len(y) else 1e6
                                records.append((err,x,y))
                            error,x,y=max(records)
                            verdict='compare' if cap<least or error>2 else 'close'
                            w.writerow([file.stem,a,g,str(repeat)+'/'+str(i),p.glyph,q.glyph,residual(p),residual(q),
                                        cap,len(records),x,y,round(error,2) if error<1e6 else 'different band count',verdict,sorted(isolated)])
            print(file.stem,flush=True)
if __name__=='__main__':
    folder,out=map(Path,sys.argv[1:3])
    out.mkdir(exist_ok=True,parents=True)
    inspect(folder,out)

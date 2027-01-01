"""Check ink contact when an accent must be attached by GPOS.

Use the actual shaped substitute for every ASCII letter with sups active.
The second pass disables recomposition in a diagnostic copy, so a working
precomposed glyph cannot hide the absence of a base anchor. Never use the
diagnostic copy as a release font. The regular O/U comparison includes
small caps. For the overlays verify the relative origin independently.
"""
import csv
import string
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.transformPen import TransformPen
from attachment_paths import hb, shape, force
import pathops

def inspect(file,out):
    tt=TTFont(file, recalcTimestamp=False)
    gs=tt.getGlyphSet()
    order=tt.getGlyphOrder()
    cmap=tt.getBestCmap().copy()
    live=hb.Font(hb.Face(file.read_bytes()))
    separated=force(tt)
    counts=Counter()

    @lru_cache(None)
    def ink(g,x=0,y=0):
        p=pathops.Path()
        gs[g].draw(TransformPen(p.getPen(),(1,0,0,1,x,y)))
        return p

    samples=[('sups',c,mark) for c in string.ascii_letters for mark in ('\u0327','\u0328')]
    samples += [(ft,c,'\u031b') for ft in ('sups','smcp','c2sc','normal') for c in 'oOuU']
    samples += [(ft,'=','\u0338') for ft in ('sups','normal')]
    for mode,font in [('stock',live),('separated',separated)]:
        for ft,c,m in samples:
            flags={} if ft=='normal' else {ft:1}
            run=shape(font,c+m,flags)
            if len(run)==1:
                counts['composed']+=1
                out.writerow([file.stem,mode,ft,c,cmap[ord(m)],order[run[0][0]],'','','','','composed'])
                continue
            if len(run)!=2 or not all(x[0] for x in run):
                raise ValueError((file,c,m,run))
            (a,w,x,y),(b,wb,xb,yb)=run
            dx,dy=w+xb-x,yb-y
            base,mark=order[a],order[b]
            p=ink(base);q=ink(mark,dx,dy)
            overlap=abs(pathops.op(p,q,pathops.PathOp.INTERSECTION).area)
            if wb!=0:raise ValueError((file,base,mark,'nonzero advance'))
            held=''
            if m in ('\u0327','\u0328'):
                height=q.bounds[3]
                held=all(p.contains((xx,yy)) for xx,yy in q.points if abs(yy-height)<.1)
            if m=='\u031b':
                points=list(q.points)
                held=all(p.contains(pt) for pt in (points[0],points[-1]))
            status='separate' if overlap<.1 else 'check end' if held is False else 'joined'
            counts[status]+=1
            out.writerow([file.stem,mode,ft,c,mark,base,dx,dy,round(overlap,3),held,status])
    return counts


def run(root,dst):
    results=Counter()
    with dst.open('w') as f:
        out=csv.writer(f)
        out.writerow('face mode feature input mark base x y overlap cap_inside status'.split())
        for file in sorted(root.glob('*.otf')):
            if 'Math' in file.stem:continue
            counts=inspect(file,out)
            results.update(counts);f.flush()
            print(file.stem,dict(counts),flush=True)
    print('Total',dict(results))
    return results

if __name__=='__main__':run(*map(Path,sys.argv[1:]))

"""Check operator roles, the centre line of each row and matching forms."""
from functools import lru_cache
from pathlib import Path
import sys
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
import uharfbuzz as hb


def check(path):
    t=TTFont(path)
    f=hb.Font(hb.Face(path.read_bytes()))
    gs=t.getGlyphSet()
    order=t.getGlyphOrder()
    def shape(s,**opt):
        b=hb.Buffer()
        b.add_str(s)
        b.guess_segment_properties()
        hb.shape(f,b,opt)
        return [order[i.codepoint] for i in b.glyph_infos]
    @lru_cache(None)
    def bbox(g):
        pen=BoundsPen(gs)
        gs[g].draw(pen)
        return pen.bounds
    def outline(m):
        pen=RecordingPen()
        gs[m].draw(pen)
        return tuple((op,tuple((x-bbox(m)[0],y) for x,y in pts)) for op,pts in pen.value)
    def axis(m):
        a,b,r,t=bbox(m)
        return (b+t)/2
    for text in ('⁰⁺⁻⁼','₀₊₋₌'):
        n,p,m,e=shape(text)
        for g in (p,m,e):
            x,b,r,h=bbox(g)
            assert abs(axis(g)-axis(n))<=1,(path,text,g,axis(n),axis(g))
            assert abs(x+r-t['hmtx'][g][0])<=1,(path,text,g)
        assert abs((bbox(e)[2]-bbox(e)[0])-(bbox(p)[2]-bbox(p)[0]))<=1
        assert bbox(m)[3]-bbox(m)[1]>30
    if 'MATH' not in t:
        for text,g in zip('+=',shape('⁺⁼')):
            alt,=shape(text,sups=1)
            assert outline(alt)==outline(g),(path,text,g,alt)
        if path.stem.endswith('Italic'):
            l,r=shape('<>',sups=1)
            assert abs(axis(l)-axis(r))<=1
            for mark in (l,r):
                assert abs(axis(mark)-axis(shape('⁰')[0]))<=1
    dot=t.getBestCmap()[0x22c5]
    assert abs(axis(dot)-250)<=2,(path,axis(dot))
    if 'MATH' not in t:
        assert dot!=shape('.',sups=1)[0]
        assert dot!=t.getBestCmap()[0xb7]
    print(path.stem,'two operator rows and dot passed',flush=True)


if __name__=='__main__':
    files=sorted(Path(sys.argv[1]).glob('Intreccio*.otf'))
    assert len(files)==20
    for path in files:check(path)

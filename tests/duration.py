"""Exercise the actual Unicode route of every duration angle.

Plain text in the Math face is a separate path from TeX operator layout.
Use only alphabetic or decimal bases, canonical singletons, and two open
neighbours. Check both ordinary and script forms in the shipped binaries.
"""
from collections import defaultdict
from functools import lru_cache
from math import ceil, floor
from pathlib import Path
import sys
import unicodedata as ud

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
import uharfbuzz as hb


def check(path):
    tt = TTFont(path)
    font = hb.Font(hb.Face(path.read_bytes()))
    gs = tt.getGlyphSet()
    order = tt.getGlyphOrder()
    marks = set(m for m in order if m.startswith("uni20E7."))
    assert len(marks) == 20 and tt.getBestCmap()[0x20E7] == 'uni20E7'

    @lru_cache(None)
    def bounds(g):
        pen = BoundsPen(gs)
        gs[g].draw(pen)
        a,b,c,d = pen.bounds
        return floor(a), floor(b), ceil(c), ceil(d)

    def bars(m):
        p = RecordingPen()
        gs[m].draw(p)
        assert [x for x,_ in p.value] == ['moveTo'] + ['lineTo']*5 + ['closePath']
        x,y = zip(*(arg[0] for op,arg in p.value if arg))
        l,u,r = sorted(set(x))
        b,k,t = sorted(set(y))
        return r-u, t-k

    width, thick = bars('uni20E7')
    for m in marks:
        assert bars(m) == (width,thick)
        assert tt['hmtx'][m][0] == 0
        assert tt['GDEF'].table.GlyphClassDef.classDefs[m] == 3

    def shape(text, size, mark=True):
        b = hb.Buffer()
        b.add_str(text)
        b.guess_segment_properties()
        b.script = 'math'
        hb.shape(font,b,{'ssty':size, 'mark':mark})
        return [(order[g.codepoint], p.x_advance, p.x_offset, p.y_offset)
                for g,p in zip(b.glyph_infos, b.glyph_positions)]

    use = defaultdict(list)
    for cp in sorted(tt.getBestCmap()):
        s = chr(cp)
        if not (s.isalpha() or s.isdecimal()) or len(ud.normalize("NFD",s))>1:
            continue
        for size in (0,1,2):
            text = '+'+s+'⃧+'
            run = shape(text,size)
            if len(run)!=4 or run[2][0] not in marks:
                continue
            (p,pw,px,_), (g,w,bx,by), (m,mw,mx,my), (q,_,qx,_) = run
            l,b,r,t = bounds(g)
            a,u,c,v = bounds(m)
            dx = w + mx - bx
            dy = my - by
            assert a+dx <= l and dx-r >= 53, (text,run,l,r,a)
            assert dy+v-thick-t == 53 and dy < t, (text,run,t,v)
            assert mw == 0 and a+mx+w-(bounds(p)[2]+px-pw) >= 12
            assert bounds(q)[0]+qx-(c+mx) >= 12
            use[m].append((s,size,g,dx-r,t-dy))
    assert set(use) == marks, (path,marks-set(use))
    for s in ('x','𝑛','3','ω','W','∂'):
        for text in (s+'⃧', 'T'+s+'⃧+', '+'+s+'⃧T', '+'+s+'⃧̂+', '+'+s+'⃧+⃥'):
            assert not any(g[0] in marks for g in shape(text,0)), (path,text)
    print(path.stem,len(use),'forms',sum(map(len,use.values())),'placements',flush=True)
    return use


if __name__ == '__main__':
    paths=sorted(Path(sys.argv[1]).glob('IntreccioMath*-Regular.otf'))
    assert len(paths)==4
    for path in paths:
        check(path)


def standard_substitutions(tt):
    """Check and peel off the single permitted cut-specific ccmp branch.

    Recover the original table in memory. Its compiled bytes must still
    match across cuts and the original frozen build. All original feature,
    script and lookup references must have stayed in the same order.
    """
    from copy import deepcopy
    table = deepcopy(tt['GSUB'])
    tree = table.table
    variants = {m for m in tt.getGlyphOrder() if m.startswith('uni20E7.')}
    if not variants:
        return table.compile(tt)
    assert len(variants) == 20
    features = tree.FeatureList.FeatureRecord
    records = tree.LookupList.Lookup
    end = len(records)-1
    first = end-len(variants)
    feature = features.pop(0)
    tree.FeatureList.FeatureCount -= 1
    assert feature.FeatureTag == 'ccmp' and feature.Feature.LookupListIndex == [end]
    chain = records[-1]
    assert chain.LookupType == 7 and chain.SubTableCount == len(variants)+1
    seen = set()
    for k,extension in enumerate(chain.SubTable):
        assert extension.ExtensionLookupType == 6
        rule = extension.ExtSubTable
        assert rule.Format == 3 and rule.BacktrackGlyphCount == 2
        assert rule.InputGlyphCount == 1 and rule.InputCoverage[0].glyphs == ['uni20E7']
        if k==0:
            assert rule.SubstCount == 0 and rule.LookAheadGlyphCount == 2
            continue
        assert rule.LookAheadGlyphCount == 1 and rule.SubstCount == 1
        sub, = rule.SubstLookupRecord
        assert sub.SequenceIndex == 0 and sub.LookupListIndex == first+k-1
        target = records[sub.LookupListIndex]
        assert target.LookupType == 1 and target.SubTableCount == 1
        body, = target.SubTable
        assert set(body.mapping) == {'uni20E7'}
        seen.add(body.mapping['uni20E7'])
    assert seen == variants
    del records[first:]
    tree.LookupList.LookupCount = len(records)
    for rec in tree.ScriptList.ScriptRecord:
        script=rec.Script
        for lang in [script.DefaultLangSys]+[l.LangSys for l in script.LangSysRecord]:
            if not lang:continue
            if lang.ReqFeatureIndex!=0xffff:
                assert lang.ReqFeatureIndex > 0
                lang.ReqFeatureIndex -= 1
            if rec.ScriptTag in ('DFLT','math','latn','grek'):
                assert lang.FeatureIndex.pop(0)==0
                lang.FeatureCount-=1
            assert 0 not in lang.FeatureIndex
            lang.FeatureIndex=[n-1 for n in lang.FeatureIndex]
    return table.compile(tt)

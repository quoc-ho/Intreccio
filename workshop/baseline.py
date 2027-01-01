"""Read the comparison endpoint from compiled OTFs. No archived source tree is needed."""
from pathlib import Path
import pickle
import sys

from fontTools.ttLib import TTFont
from tree import spec
from validate import compiled


def prior_names(font,current):
    """Align the two newly separated combining codes without inventing a path.

    Every old glyph must survive at its actual GID. The additional two
    records compare to the glyph selected by the SAME Unicode value in
    the old font. A fresh same-version comparison takes the normal route.
    """
    old,new=font.getGlyphOrder(),current.getGlyphOrder()
    if old == new:
        return {g:g for g in new}
    remap={0x1ddd:('l.sup','uni1DDD'),0x1de6:('z.sup','uni1DE6')}
    if 'uni1DDD' in old:remap={}
    if 'uni22C5' in new and 'uni22C5' not in old:
        remap[0x22c5]=('period.sup','uni22C5')
    forms=[n for n in new[len(old):] if n.startswith(('uni20E7.low','uni20E7.high'))]
    if forms:
        if (len(forms)!=20 or 'MATH' not in current or 'uni20E7' not in old or
            any(current['hmtx'][m][0] for m in forms)):
            raise ValueError('Check the new duration angles')
    # Only new, unencoded MATH variants or terminal pieces may use the
    # previous parent for comparison. The source ID is not an old slot.
    horizontal={}
    if 'MATH' in current:
        v=current['MATH'].table.MathVariants
        for base,group in zip(v.HorizGlyphCoverage.glyphs,v.HorizGlyphConstruction,strict=True):
            if base not in old:continue
            members={r.VariantGlyph for r in group.MathGlyphVariantRecord}
            if group.GlyphAssembly:members.update(p.glyph for p in group.GlyphAssembly.PartRecords)
            for g in members:
                if g.startswith(base+'.') and g not in font['hmtx'].metrics:
                    horizontal[g]=base
    if old+[n for g,n in remap.values()]+forms+[n for n in new if n in horizontal] != new:
        raise ValueError('Unexplained change of glyph inventory')
    before,after=font.getBestCmap(),current.getBestCmap()
    for cp,pair in remap.items():
        if (before.get(cp),after.get(cp))!=pair:
            raise ValueError('Check alias U+%04X'%cp)
    return {**{g:g for g in old},**{n:g for g,n in remap.values()},
            **{n:'uni20E7' for n in forms},**{n:horizontal[n] for n in new if n in horizontal}}


def snapshot(before, after, target):
    faces, pool = {}, {}
    for name, _, _ in spec():
        faces[name] = {}
        with TTFont(before / "otf" / (name + ".otf")) as font, \
             TTFont(after / "otf" / (name + ".otf")) as current:
            paired = prior_names(font,current)
            glyphs = font.getGlyphSet()
            for glyph, source in paired.items():
                parts = []
                for drawing in compiled(font, glyphs, source):
                    key = len(pool)
                    pool[key] = drawing
                    parts.append((key, 0, 0))
                faces[name][glyph] = (font["hmtx"][source][0], parts)
    with target.open("wb") as out:
        pickle.dump((faces, pool, {}, {}, {}, set()), out)


if __name__ == "__main__":
    snapshot(*map(Path, sys.argv[1:]))

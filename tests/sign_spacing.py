"""Shape two real characters, then intersect the translated outlines.

Exercise superscript operators next to the top of T and the accents of i.
The fraction slash approaches the two rows from different directions.
Also check independent neighbours and the opposite ordering in web fonts.
"""
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import sys

from fontTools.ttLib import TTFont
from fontTools.pens.transformPen import TransformPen
from fontTools.misc.transform import Transform
import pathops
import uharfbuzz as hb


def audit(path):
    f = TTFont(path, recalcTimestamp=False)
    f.flavor = None
    out = BytesIO()
    f.save(out)
    font = hb.Font(hb.Face(out.getvalue()))
    alphabet = f.getBestCmap()
    gs = f.getGlyphSet()
    marks = "⁺⁻⁼₊₋₌"
    near = "\"'7FT¯ºßäîïāĉĩīĭĵŢŤťŦȚ⁄"
    controls = "AVWYfjìịỹộẮŘοΨ147895đᶠ"

    @lru_cache(None)
    def ink(gid, x, y):
        p = pathops.Path()
        glyph = gs[f.getGlyphName(gid)]
        glyph.draw(TransformPen(p.getPen(), Transform().translate(x,y)))
        return p

    buf = hb.Buffer()
    failures = []
    tests = 0
    for mark in marks:
        assert ord(mark) in alphabet, (path, mark)
        for char in dict.fromkeys(near+controls):
            if ord(char) not in alphabet:
                continue
            for text in (char+mark, mark+char):
                buf.reset()
                buf.add_str(text)
                buf.guess_segment_properties()
                hb.shape(font, buf, {'kern':True})
                a,b = buf.glyph_infos
                u,v = buf.glyph_positions
                left = ink(a.codepoint, u.x_offset, u.y_offset)
                right = ink(b.codepoint, u.x_advance+v.x_offset, u.y_advance+v.y_offset)
                tests += 1
                if left.bounds[2] <= right.bounds[0]:
                    continue
                area = abs(pathops.op(left, right, pathops.PathOp.INTERSECTION).area)
                if area:
                    failures.append((text, round(area,4)))
    if 'MATH' in f:
        # The loop of the partial derivative extends to the right only in
        # this alternate. Test the actual feature route at three heights.
        for level, suffix in enumerate(('', '.s', '.ss')):
            for op in ('⁺','⁻','⁼'):
                buf.reset()
                buf.add_str(chr(0x1D74F)+op)
                buf.guess_segment_properties()
                buf.script = 'math'
                hb.shape(font,buf,{'ss02':True, 'ssty':level, 'kern':True})
                a,b = buf.glyph_infos
                assert f.getGlyphName(a.codepoint) == 'u1D74F.x'+suffix
                u,v = buf.glyph_positions
                one = ink(a.codepoint, u.x_offset, u.y_offset)
                two = ink(b.codepoint, u.x_advance+v.x_offset, u.y_advance+v.y_offset)
                tests += 1
                assert not pathops.op(one,two,pathops.PathOp.INTERSECTION).area, (path,op,level)
    assert not failures, (path,failures)
    return tests


if __name__ == '__main__':
    root = Path(sys.argv[1])
    paths = sorted((root/'otf').glob('Intreccio*.otf')) + sorted((root/'web').glob('Intreccio*.woff2'))
    assert len(paths) == 36
    print(sum(map(audit,paths)), 'shaped operator pairs clear.')

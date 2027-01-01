"""Check positions actually shipped by LuaHBTeX. PDF CIDs are the source
glyph IDs for the CFF runs used here. Check representative glyph names
on the probes and the Unicode pair at the specimen regression site.
"""
from itertools import combinations
from functools import lru_cache
import pymupdf
import pathops
from fontTools.ttLib import TTFont
from fontTools.pens.transformPen import TransformPen


def shapes(page, directory):
    @lru_cache(None)
    def load(name):
        # MuPDF can truncate the face name in a trace to 24 bytes.
        file = min(directory.glob(name + "*.otf"), key=lambda p:len(p.stem))
        font = TTFont(file)
        return font.getGlyphOrder(), font.getGlyphSet()

    for span in page.get_texttrace():
        name = span["font"]
        if not name.startswith("Intreccio"):
            continue
        names, glyphs = load(name)
        size = span["size"] / 1000
        for code, gid, (x, y), _ in span["chars"]:
            if gid < 0:
                continue
            glyph = names[gid]
            path = pathops.Path()
            glyphs[glyph].draw(TransformPen(path.getPen(), (size, 0, 0, size, x, -y)))
            if path:
                yield glyph, path, size, code


def check_probes(file, directory):
    with pymupdf.open(file) as book:
        letters = list(shapes(book[-1], directory))
        names = [n for n, *_ in letters]
        assert {"p", "bracketleft", "f", "i", "Q", "j"}.issubset(names), names
        # The bold tail and the foot of a square bracket face one another.
        # In Display, the original projected clearance was only 13 units.
        # Restrict this test to the ordinary, unsized closing bracket.
        gaps = [(q.bounds[0] - p.bounds[2]) / s
                for (a,p,s,_), (b,q,_,_) in zip(letters, letters[1:])
                if a.split(".")[0] == "u1D410" and b == "bracketright"]
        assert gaps and min(gaps) > 24, ("bold Q to bracket", gaps)
        for (a,p,_,_), (b,q,_,_) in combinations(letters, 2):
            l,s,r,t = p.bounds
            x,y,u,v = q.bounds
            if l < u and r > x and s < v and t > y:
                overlap = pathops.op(p, q, pathops.PathOp.INTERSECTION)
                assert overlap.area < .0001, (a,b,overlap.area)


def check_specimen(book, directory):
    """Check both the sized and ordinary fences in Heat on a circle."""
    page = next(page for page in book if page.get_text().startswith("Heat on a circle"))
    seq = list(shapes(page, directory))
    tested = set()
    for i in range(3, len(seq)):
        if [a[0] for a in seq[i-3:i]] != ["e", "x", "p"] or not seq[i][0].startswith("parenleft"):
            continue
        _, p, s, c = seq[i-1]
        name, q, _, d = seq[i]
        assert (c, d) == (112, 40)
        gap = (q.bounds[0] - p.bounds[2]) / s
        assert 60 < gap < 220, (name, gap)
        tested.add("ordinary" if name == "parenleft" else "sized")
        print(f"Page {page.number + 1}, exp to {name} clearance {gap:.1f} units")
    assert tested == {"ordinary", "sized"}, tested

"""Check combining Latin l and z, their spacing donors and CFF hint positions.

Run python tests/combining_letters.py build [previous/otf].
"""
from functools import lru_cache
from io import BytesIO
from math import floor
from pathlib import Path
import sys
import unicodedata as ud

from fontTools.misc.roundTools import otRound
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
import uharfbuzz as hb

LETTERS = {0x1DDD: ("l.sup", "uni1DDD"), 0x1DE6: ("z.sup", "uni1DE6")}
SPECIAL = {0x20D2, 0x20E5, 0x20E6, 0x20E9, 0x20EA}


def hints(cs, dx=0, dy=0):
    """Translate initial stem origins, keeping all subsequent deltas and masks."""
    cs.decompile()
    args, records = [], []
    for op in cs.program:
        if isinstance(op, (int, float)):
            args.append(op)
        elif op in ("rmoveto", "vmoveto", "hmoveto"):
            break
        elif op in ("hstem", "hstemhm", "vstem", "vstemhm", "hintmask", "cntrmask"):
            stems = args[len(args) % 2:]  # omit the optional advance
            if stems:
                stems[0] += dy if op in ("hstem", "hstemhm") else dx
                records.append((op, stems))
            args = []
    masks = [o for o in cs.program if isinstance(o, bytes)]
    return records, masks


def check(path, previous=None):
    tt = TTFont(path)
    if tt.flavor:
        stream = BytesIO()
        tt.flavor = None
        tt.save(stream)
        data = stream.getvalue()
    else:
        data = path.read_bytes()
    font = hb.Font(hb.Face(data))
    math = "MATH" in tt
    cmap = tt.getBestCmap()
    glyphs = tt.getGlyphSet()
    order = tt.getGlyphOrder()
    gdef = tt["GDEF"].table.GlyphClassDef.classDefs
    widths = tt["hmtx"]
    cff = tt["CFF "].cff.topDictIndex[0].CharStrings
    if math:
        # The horizontal MATH series is appended after the complete 8244-slot master.
        assert len(order)==10008 and not set(order[8244:]).intersection(cmap.values())
        order=order[:8244]
        variants=[n for n in order if n.startswith(('uni20E7.low','uni20E7.high'))]
        assert len(variants)==20 and order[-20:]==variants
        order=order[:-20]
    extra = {}
    if not math and path.stem.endswith('-Regular'):
        assert order[-1]=='uni22C5'
        extra[0x22c5]=order[-1]
        order=order[:-1]
        assert cmap[0x22c5]=='uni22C5' and gdef['uni22C5']==1
    assert order[-2:] == [name for _, name in LETTERS.values()]
    if previous:
        old = TTFont(previous / (path.stem + ".otf"))
        assert order[:-2] == old.getGlyphOrder()
        before = old.getBestCmap()
        assert {cp: before[cp] for cp in LETTERS} == {cp: g for cp, (g, _) in LETTERS.items()}
        assert cmap == before | {cp: g for cp, (_, g) in LETTERS.items()} | extra
        for base, _ in LETTERS.values():
            assert old["hmtx"][base] == widths[base]
    # These Math symbols follow their own layout rules.
    spacing = {cp for cp, g in cmap.items()
               if ud.category(chr(cp)) == "Mn" and widths[g][0] != 0}
    assert spacing == (SPECIAL if math else set()), spacing

    def draw(name):
        pen = RecordingPen()
        glyphs[name].draw(pen)
        return pen.value

    @lru_cache(None)
    def box(name):
        pen = BoundsPen(glyphs)
        glyphs[name].draw(pen)
        return pen.bounds

    def run(text, **features):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        if math:
            buf.script = "math"
        hb.shape(font, buf, features)
        return [(order[g.codepoint], p.x_advance, p.x_offset, p.y_offset)
                for g, p in zip(buf.glyph_infos, buf.glyph_positions)]

    count = 0
    for cp, (source, target) in LETTERS.items():
        assert cmap[cp] == target and gdef[target] == 3 and widths[target][0] == 0
        assert widths[source][0] > 0 and gdef.get(source) != 3
        old, new = draw(source), draw(target)
        x, y = old[0][1][0]
        a, b = new[0][1][0]
        dx, dy = a - x, b - y
        assert dx == int(dx) and dy == int(dy)
        assert [(op, tuple((x + dx, y + dy) for x, y in pts))
                for op, pts in old] == new
        assert hints(cff[source], dx, dy) == hints(cff[target])
        assert floor(box(target)[1]) == 500 and widths[target][1] == otRound(box(target)[0])
        mark = chr(cp)
        if math:
            for base in "aAxβι𝑥":
                for size in range(3):
                    text = "⟨" + base + mark + "⟩"
                    shaped = run(text, ssty=size)
                    off = run(text, ssty=size, mark=False)
                    assert shaped[:2] == off[:2] and shaped[3:] == off[3:]
                    (left, pw, px, _), (g, w, _, _), (m, mw, x, y), (right, _, qx, _) = shaped
                    assert (m, mw) == (target, 0)
                    l, b, r, t = box(m)
                    assert b + y - box(g)[3] >= 53, (path, text, size, shaped)
                    assert w + x + l - (box(left)[2] + px - pw) >= 12
                    assert box(right)[0] + qx - (x + r) >= 12, (path, text, size, shaped)
                    count += 1
            continue

        assert run(source[0], sups=True) == [(source, widths[source][0], 0, 0)]
        cases = [(s, {}) for s in ("a", "A", "x", "o", "i", "e", "α", "𝑥", "Th", "ffi")]
        cases += [("a", {"smcp": True}), ("x", {"sups": True})]
        for base, features in cases:
            shaped = run(base + mark, **features)
            assert shaped[:-1] == run(base, **features), (path, base, shaped)
            (g, w, _, _), (m, mw, x, y) = shaped
            assert (m, mw) == (target, 0) and x != 0
            assert box(m)[1] + y > box(g)[3], (path, base, shaped)
            count += 1
        for pair in (mark + "\u0301", "\u0301" + mark, mark * 2):
            (_, _, _, _), (m, mw, _, y), (n, nw, _, z) = run("x" + pair)
            assert (mw, nw) == (0, 0)
            assert box(m)[3] + y < box(n)[1] + z, (path, pair, y, z)
            count += 1
    return count


if __name__ == "__main__":
    root = Path(sys.argv[1])
    files = sorted((root / "otf").glob("Intreccio*.otf"))
    web = sorted((root / "web").glob("Intreccio*.woff2"))
    assert len(files) == 20 and len(web) in (0, 16)
    previous = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    total = sum(check(file, previous) for file in files + web)
    print(len(files), "OTFs,", len(web), "WOFF2s,", total, "combining-letter positions")

"""Check real post-substitution pairs in both desktop and web text fonts."""
from io import BytesIO
from pathlib import Path
import sys
from unicodedata import normalize

import uharfbuzz as hb
from fontTools.ttLib import TTFont

# All eight intervals in small-cap INTRECCIO, then TR, T+r.sc, w.sc+f.sc,
# iogonek.sc+j.sc, gf, ν comma, final sigma period, Cy, ce, ry and Wh.
# These are net advances with kerning, relative to the same shaped run without it.
EXPECTED = {
    "Caption-Regular": ((0, -34, 0, 10, -40, -27, 0, 0), 0, -23, 0, 112, 9, -24, 0, 6, -18, 9, 0),
    "Caption-Italic": ((-5, 11, 0, 63, -16, -6, -6, -6), 0, -21, 23, 145, 119, -42, -28, -15, -32, -26, 17),
    "Caption-Bold": ((0, 0, 5, 14, -24, -28, 0, 0), 0, -20, 10, 121, 0, -26, 0, -10, -10, 22, 3),
    "Caption-BoldItalic": ((0, 15, 4, 61, -9, -5, -5, -5), 10, -19, 30, 131, 118, -40, -24, -15, -24, -31, 48),
    "-Regular": ((0, -23, 0, 4, -40, -27, 0, 0), 0, -34, 0, 118, 9, -30, 0, 0, -18, 5, 0),
    "-Italic": ((-5, 11, 0, 57, -16, -6, -6, -6), 0, -34, 23, 144, 113, -54, -36, -15, -32, -27, 19),
    "-Bold": ((0, 0, 5, 14, -22, -28, 0, 0), 0, -30, 18, 131, 0, -34, 0, -24, -10, 21, 3),
    "-BoldItalic": ((0, 15, 4, 61, -5, -5, -5, -5), 9, -29, 30, 135, 118, -52, -30, -15, -22, -25, 48),
    "Subhead-Regular": ((0, -26, 0, 8, -40, -27, 0, 0), 0, -35, 0, 114, 9, -32, 0, 0, -18, 6, 0),
    "Subhead-Italic": ((-5, 11, 0, 57, -16, -6, -6, -6), 0, -36, 23, 142, 117, -60, -40, -15, -32, -26, 17),
    "Subhead-Bold": ((0, 0, 5, 18, -22, -28, 0, 0), 0, -28, 20, 129, 0, -38, 0, -26, -10, 22, 3),
    "Subhead-BoldItalic": ((0, 19, 4, 61, -3, -5, -5, -5), 11, -34, 30, 135, 120, -56, -34, -15, -22, -24, 56),
    "Display-Regular": ((0, -21, 0, 12, -40, -27, 0, 0), 0, -42, 0, 118, 17, -34, 0, 0, -18, 15, -3),
    "Display-Italic": ((-5, 19, 4, 57, -16, -6, -6, -6), 4, -36, 27, 139, 121, -54, -36, -15, -32, -25, 9),
    "Display-Bold": ((0, 0, 9, 26, -16, -28, 0, 0), 0, -39, 28, 131, 0, -36, 0, -30, -10, 23, 11),
    "Display-BoldItalic": ((4, 23, 8, 61, -3, -5, -5, -5), 17, -42, 36, 131, 124, -52, -32, -15, -19, -23, 54),
}


def check(path, goals):
    t = TTFont(path, recalcTimestamp=False, recalcBBoxes=False)
    data = BytesIO()
    t.flavor = None
    t.save(data)
    font = hb.Font(hb.Face(data.getvalue()))

    def shape(word, **features):
        b = hb.Buffer()
        b.add_str(word)
        b.guess_segment_properties()
        hb.shape(font, b, features)
        return [(t.getGlyphName(g.codepoint), p.x_advance, p.x_offset, p.y_offset)
                for g, p in zip(b.glyph_infos, b.glyph_positions, strict=True)]

    def fit(word, **features):
        on = shape(word, kern=True, **features)
        off = shape(word, kern=False, **features)
        assert [g[0] for g in on] == [g[0] for g in off], (path, word)
        return tuple(a[1] - b[1] for a, b in zip(on, off, strict=True))

    word = "intreccio"
    small = shape(word, smcp=True)
    assert [r[0] for r in small] == [ch + ".sc" for ch in word]
    assert small == shape(word.upper(), c2sc=True)
    assert small == shape(word.title(), smcp=True, c2sc=True)
    assert fit(word, smcp=True) == (*goals[0], 0), path
    for text, options, names in [
        ("Tr", {}, ["T", "r"]), ("TR", {}, ["T", "R"]),
        ("Tr", {"smcp": True}, ["T", "r.sc"]),
        ("tr", {"smcp": True}, ["t.sc", "r.sc"]),
    ]:
        assert [r[0] for r in shape(text, **options)] == names, (path, text)
    assert fit("tr", smcp=True)[0] == goals[0][2]
    pairs = ("TR", "Tr", "wf", "įj", "gf", "ν,", "ς.", "Cy", "ce", "ry", "Wh")
    for text, expected in zip(pairs, goals[1:], strict=True):
        value = fit(text, smcp=text in ("Tr", "wf", "įj"))[0]
        assert value == expected, (path, text, value, expected)
    for text in ("Tết", "Trần", "Trường", "į́j", "Įgula", "ḡf", "Ąžuolas"):
        for sc in (True, False):
            assert shape(text, smcp=sc) == shape(normalize("NFD", text), smcp=sc)
    for text, sc in (("ḡf", False), ("į́j", True)):
        marked = shape(text, smcp=sc)
        assert len(marked) == 3 and marked[1][1] == 0, (path, text, marked)
        # The upright Regular g–f has a +9 adjacency rule in its master.
        # The italic lower loops must stay apart across the interrupting mark.
        skip = 9 if not sc and path.stem.endswith("-Regular") else 0
        assert fit(text, smcp=sc)[0] == fit(text[0] + text[2], smcp=sc)[0] - skip, (path, text)
    assert fit("Tl̅", smcp=True)[0] > fit("Tl", smcp=True)[0]
    assert shape("Tl̅", smcp=True)[-1][1] == 0


if __name__ == "__main__":
    root = Path(sys.argv[1])
    for stem, row in EXPECTED.items():
        for folder, ext in [("otf", ".otf"), ("web", ".woff2")]:
            check(root / folder / ("Intreccio" + stem + ext), row)
    print("Verified 32 font files with small caps, text pairs and raw marks")

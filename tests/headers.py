"""Read actual small-cap origins from the rendered pages and compare them with HarfBuzz."""

from pathlib import Path
import sys
import uharfbuzz as hb
from fontTools.ttLib import TTFont

HEADS = [
    "the family",
    "memoir",
    "memoir",
    "hồi ký",
    "editorial",
    "editorial",
    "popular science",
    "popular science",
    "recipe",
    "analysis",
    "analysis",
    "number theory",
    "number theory",
    "higher category theory",
    "higher category theory",
    "geometric representation theory",
    "geometric representation theory",
]
EXTRA = {
    3: ["chapter one"],
    5: ["chương hai"],
    6: ["the editorial board"],
    9: ["pluck position", "frequency in hertz"],
    10: ["makes", "prep", "chill", "bake"],
}


def origins(live, order, word):
    b = hb.Buffer()
    b.add_str(word)
    b.guess_segment_properties()
    hb.shape(live, b, {"smcp": 1, "kern": 1})
    x = 0
    out = []
    for g, p in zip(b.glyph_infos, b.glyph_positions):
        if order[g.codepoint] != "space":
            assert order[g.codepoint].endswith(".sc")
            out.append((g.codepoint, x + p.x_offset, g.cluster))
        x += p.x_advance
    return out


def examine(book, folder, strict=True):
    path = Path(folder) / "Intreccio-Regular.otf"
    order = TTFont(path).getGlyphOrder()
    live = hb.Font(hb.Face(path.read_bytes()))
    out = []
    for pg, right in enumerate(HEADS, 2):
        spans = book[pg - 1].get_texttrace()
        for j, title in enumerate(["intreccio", right] + EXTRA.get(pg, [])):
            ref = origins(live, order, title)
            runs = [
                s
                for s in spans
                if s["font"] == "Intreccio-Regular"
                and [z[1] for z in s["chars"]] == [r[0] for r in ref]
            ]
            assert len(runs) == 1, (pg, title, len(runs))
            run = runs[0]
            glyphs = run["chars"]
            assert "".join(chr(z[0]) for z in glyphs) == title.replace(" ", "")
            if j < 2:
                x, y = glyphs[0][2]
                assert (
                    abs(y - 15.1 * 72 / 25.4) < 0.02
                    and abs(run["size"] - 10.3 * 72 / 72.27) < 0.002
                )
                assert x > 200 if j else abs(x - 18.5 * 72 / 25.4) < 0.02
            for a, b, g, h in zip(glyphs, glyphs[1:], ref, ref[1:]):
                # A TeX word space is already part of the shaped advance. LetterSpace
                # adds one increment to the interword glue, like a normal letter gap.
                diff = (b[2][0] - a[2][0]) * 1000 / run["size"] - (h[1] - g[1])
                out.append(
                    [
                        pg,
                        title,
                        g[2],
                        order[g[0]],
                        order[h[0]],
                        h[1] - g[1],
                        round(diff, 2),
                    ]
                )
                if strict:
                    assert abs(diff - 90) < 1.6, (pg, title, g, h, diff)
    return out


if __name__ == "__main__":
    import pymupdf as pdf

    family = Path(sys.argv[1])
    with pdf.open(family / "doc/Intreccio-Specimen.pdf") as book:
        print(len(examine(book, family / "otf")), "tracked intervals passed")

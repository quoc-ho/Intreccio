"""Usage: python tests/text_integrity.py path/to/build. Requires the project's requirements.txt."""

import itertools
import sys
import unicodedata as ud
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont


def check_widths(font):
    # A short final hmtx record inherits the preceding advance and owns its LSB.
    order = font.getGlyphOrder()
    n = font["maxp"].numGlyphs
    m = font["hhea"].numberOfHMetrics
    assert 0 < m <= n and len(font.reader["hmtx"]) == 4 * m + 2 * (n - m)
    top = font["CFF "].cff.topDictIndex[0]
    assert n == len(order) == len(top.CharStrings) == len(font["hmtx"].metrics)
    from fontTools.pens.basePen import NullPen

    pen = NullPen()
    for g in order:
        cs = top.CharStrings[g]
        cs.draw(pen)
        assert cs.width == font["hmtx"][g][0], g


def check_carets(font):
    gdef = font["GDEF"].table
    expected = {n for n, c in gdef.GlyphClassDef.classDefs.items() if c == 2}
    carets = gdef.LigCaretList
    assert (
        set(carets.Coverage.glyphs) == expected
        and carets.LigGlyphCount == len(expected) == 16
    )
    count = 0
    for n, entry in zip(carets.Coverage.glyphs, carets.LigGlyph, strict=True):
        values = [v.Coordinate for v in entry.CaretValue if v.Format == 1]
        widths = [font["hmtx"][c][0] for c in n.replace("_", "")]
        w = font["hmtx"][n][0]
        assert len(values) == entry.CaretCount == len(widths) - 1
        assert 0 < min(values) < w and max(values) < w and values == sorted(set(values))
        # Work backwards from the final advance, independently of GPOS.
        join = (sum(widths) - w) / (len(widths) - 1)
        for i, coord in enumerate(values, 1):
            assert (
                abs(w - sum(widths[i:]) + join * (len(widths) - i - 1) - coord) <= 0.5
            ), n
        count += len(values)
    assert count == 23


def test(path):
    font = TTFont(path, recalcBBoxes=False, recalcTimestamp=False)
    font.flavor = None
    data = BytesIO()
    if path.suffix == ".woff2":
        font.save(data)
    else:
        data.write(path.read_bytes())
    hbfont = hb.Font(hb.Face(data.getvalue()))

    def shape(text, language="en", **ft):
        b = hb.Buffer()
        b.add_str(text)
        b.guess_segment_properties()
        b.language = language
        hb.shape(hbfont, b, ft)
        return [
            (font.getGlyphName(g.codepoint), p.x_advance, p.x_offset)
            for g, p in zip(b.glyph_infos, b.glyph_positions)
        ]

    def names(text, language="en", **ft):
        return [s[0] for s in shape(text, language, **ft)]

    cmap = font.getBestCmap()
    assert font["hmtx"][cmap[32]][0] == font["hmtx"][cmap[160]][0] > 0, path
    for table in ["GPOS", "GSUB"]:
        for rec in font[table].table.ScriptList.ScriptRecord:
            for lang in rec.Script.LangSysRecord:
                assert not lang.LangSysTag.startswith(" "), (path, lang.LangSysTag)
    meta = font["OS/2"]
    assert meta.version >= 4 and meta.fsSelection & 256, path
    assert not any(font["name"].getDebugName(i) for i in (16, 17, 21, 22))
    advances = [a for a, _ in font["hmtx"].metrics.values() if a]
    assert meta.xAvgCharWidth == sum(advances) // len(advances)
    labels = {"ss02": "Alternate sharp S", "ss09": "Alternate question mark"}
    found = set()
    for rec in font["GSUB"].table.FeatureList.FeatureRecord:
        if rec.FeatureTag in ("ss02", "ss09"):
            found.add(rec.FeatureTag)
            key = rec.Feature.FeatureParams.UINameID
            assert font["name"].getDebugName(key) == labels[rec.FeatureTag], path
    assert found == labels.keys()
    for rec in font["GSUB"].table.ScriptList.ScriptRecord:
        if rec.ScriptTag == "cyrl" and not path.stem.endswith("-Regular"):
            assert {"MKD ", "SRB "} <= {l.LangSysTag for l in rec.Script.LangSysRecord}
    assert names("ßẞ?") == ["germandbls", "uni1E9E", "question"]
    check_carets(font)
    check_widths(font)
    for lang in ["en", "de"]:
        assert names("ßẞ?", lang, ss02=True) == [
            "germandbls.ss02",
            "uni1E9E.ss02",
            "question",
        ], path
        assert names("ßẞ?", lang, ss09=True) == [
            "germandbls",
            "uni1E9E",
            "question.alt",
        ], path
        assert names("ßẞ?", lang, ss02=True, ss09=True) == [
            "germandbls.ss02",
            "uni1E9E.ss02",
            "question.alt",
        ], path
    for extra in [{}, {"tnum": 1}, {"tnum": 1, "lnum": 1}, {"tnum": 1, "onum": 1}]:
        single = [shape(str(i), **extra)[0] for i in range(10)]
        assert len({v[1] for v in single}) == 1, (path, extra, single)
        for x, y in itertools.product(range(10), repeat=2):
            s = str(x) + str(y)
            assert (
                shape(s, **extra) == shape(s, kern=0, **extra) == [single[x], single[y]]
            ), (path, extra, s)
    for feature in ("lnum", "onum"):
        tab = names("0123456789", tnum=1, **{feature: 1})
        prop = names("0123456789", pnum=1, **{feature: 1})
        assert tab != prop and len({font["hmtx"][g][0] for g in prop}) > 1
    text = "abcdefghijklmnopqrstuvwxyzđ" + "".join(
        ud.normalize("NFC", v + tone)
        for v in "aăâeêioôơuưy"
        for tone in ("", "\u0300", "\u0301", "\u0303", "\u0309", "\u0323")
    )
    for char in set(text):
        for c, tag in [(char, "smcp"), (char.upper(), "c2sc")]:
            assert ord(c) in cmap
            gs = names(c, "vi", **{tag: 1})
            assert len(gs) == 1 and gs[0].endswith(".sc"), (path, c, gs)
            assert names(ud.normalize("NFD", c), "vi", **{tag: 1}) == gs, (path, c)
    print(path.name, "OK")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    root = Path(sys.argv[1])
    for directory, extension in [("otf", "otf"), ("web", "woff2")]:
        paths = sorted(
            p
            for p in (root / directory).glob("Intreccio*." + extension)
            if "Math" not in p.name
        )
        assert len(paths) == 16
        for path in paths:
            test(path)
    maths = sorted((root / "otf").glob("IntreccioMath*.otf"))
    assert len(maths) == 4
    for path in maths:
        with TTFont(path, recalcBBoxes=False, recalcTimestamp=False) as font:
            check_widths(font)

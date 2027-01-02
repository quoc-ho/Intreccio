"""Shape both real text and glyph sequences that bypass canonical composition."""
from pathlib import Path
import sys
from unicodedata import normalize
import json
from fontTools.ttLib import TTFont
import uharfbuzz as hb
from pairs import mapped


def shape(font, text, features, script="Latn", lang="en"):
    b = hb.Buffer()
    b.add_str(text)
    b.direction, b.script, b.language = "ltr", script, lang
    hb.shape(font, b, features)
    return tuple((g.codepoint, g.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
                 for g, p in zip(b.glyph_infos, b.glyph_positions, strict=True))


def examples(math):
    words = [
        ("en", "Latn", "tj t̄j Tr Tř city fifty ft fj ffi office The th lg fi fl bus bass"),
        ("vi", "Latn", "Quốc Hồ, Đến rồi! Tưởng nhớ thuở ấy. Hồi ký. Ắ Ầ ệ ữ ự"),
        ("en", "Latn", "m̂́ i̋L fǎ n̈ Yc̆ T̄r̈ Tṛ̂ Tr̄ į́j ḡf t̄j f̣i̋"),
        ("el", "Grek", "Άνοιξη και ήλιος, αΐδιος, ΐ ΰ ΐ ΰ, τύπος"),
        ("en", "Latn", "‘ế’ “A” o'clock o’clock A’A ‘Việt’ d’Art V. P, T– “W 1⁄2 ½"),
        ("de", "Latn", "Straße ßẞ TR QA Quartett Qiy QUẪN 1234567890 10.000,00"),
        ("en", "Latn", "intreccio the family memoir editorial popular science number theory"),
        ("vi", "Latn", "intreccio hồi ký chương hai “Đến rồi!”"),
        ("tr", "Latn", "İzmir I ı i İ ği şı"),
    ]
    if math:
        words = [("en", "Math", s) for s in (
            "exp(x) exp( log(x) Tor(X,Y) Tr(a) sin(t) lim sup df f′ γ′",
            "𝑓𝛾𝐴123 𝑇𝑟 𝐍𝑥𝕫 ℝ ∬ ∏ √∇ ∑ ⟶ ⟹ 1′′ 𝑥̂ 𝑦⃗ ∫₀¹",
            "𝑥̄𝑡 𝛼̂ 𝒜⃗ 𝑏̣ 𝑓⃛ f̂x ℏ Θ̃ ΑΒΓ ζ̈ ΰ",
        )] + words
    flags = [{}, {"kern": 0}, {"mark": 0, "mkmk": 0}, {"liga": 0}, {"kern": 1, "liga": 0}]
    flags += ([{"ssty": 1}, {"ssty": 2}, {"dtls": 1}] if math else [
        {"smcp": 1}, {"c2sc": 1, "smcp": 1, "ss02": 1}, {"swsh": 1}, {"frac": 1},
        {"sups": 1}, {"subs": 1}, {"tnum": 1, "lnum": 1}, {"tnum": 1, "onum": 1},
        {"pnum": 1, "onum": 1}, {"smcp": 1, "kern": 0}, {"dlig": 1, "liga": 1},
    ])
    for lang, script, line in words:
        for text in sorted({normalize(n, line) for n in ("NFC", "NFD")}):
            for features in flags:
                yield text, features, script, lang


def test(old, new):
    fonts = [hb.Font(hb.Face(p.read_bytes())) for p in (old, new)]
    real = contexts = miss = 0
    math = "Math" in old.stem
    for args in examples(math):
        a, b = (shape(f, *args) for f in fonts)
        assert a == b, (old.name, args, a, b)
        real += 1
    if old.stem == "Intreccio-Regular":
        for text, expected in [("tj", 0), ("t̄j", -3), ("Tr", -112), ("city", 3)]:
            for f in fonts:
                on, off = (sum(x[2] for x in shape(f, text, {"kern": k})) for k in (1, 0))
                assert on - off == expected, (text, on, off)
    if not math:
        # Private cmap, GSUB disabled. Retain GDEF so IgnoreMarks still works.
        tables = [TTFont(p, lazy=True) for p in (old, new)]
        ids = tables[0].getReverseGlyphMap()
        maps = [mapped(t) for t in tables]
        style = old.stem.split("-")[-1]
        master = Path(__file__).resolve().parents[1] / "src/Intreccio/masters" / style
        rules = json.loads((master / "mark-kerning.json").read_bytes())
        seqs = {(a, b, c) for a, row in rules.items() for b, c, _ in row}
        assert all("space" not in seq for seq in seqs)
        for seq in sorted(seqs):
            text = "".join(chr(0xe000 + ids[g]) for g in seq)
            blank = chr(0xe000 + ids["space"])
            for s in (text, blank + text[1:], text[0] + blank + text[2], text[:2] + blank):
                a, b = (shape(f, s, {}, "Latn", "vi") for f in maps)
                assert a == b, (old.name, seq, s, a, b)
                assert tuple(g[0] for g in a) == tuple(ord(c) - 0xe000 for c in s)
                contexts += s == text
                miss += s != text
    return real, contexts, miss


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run with assertions enabled")
    old, new = map(Path, sys.argv[1:])
    entries = sorted((old / "otf").glob("*.otf"))
    assert len(entries) == 20
    results = []
    for path in entries:
        result = test(path, new / "otf" / path.name)
        print(path.stem, *result, flush=True)
        results.append(result)
    print("Real runs, triples and near misses", *map(sum, zip(*results)))

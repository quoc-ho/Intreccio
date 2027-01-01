"""Check an expanded build, including mappings, shapes, mark composition and web parity."""

from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import normalize
import shutil
import sys
import json

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
import pathops
import uharfbuzz as hb
from greek import check as check_greek

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from verify import FACES, shape, verify_coverage, verify_shared
from family import box, original

SIZES = {"Caption": (0, 8.5), "Subhead": (13, 20), "Display": (20, 65535 / 20)}

# These small letters use the native, earlier turn in Caption. Other
# cuts share the revised foot, including the t inside the peseta sign.
REDUCED_T = {
    name + suffix
    for name in ("t", "u1D42D", "u1D461", "u1D495")
    for suffix in (".s", ".ss")
} | {"u1D42D.eb", "u1D42D.sb", "u1D495.eb", "u1D495.sb", "uni20A7"}


def native_math_form(name):
    """Read the paths and left bearing before applying a return profile."""
    parts = original("IntreccioMath-Regular/" + name)
    if name in {"u1D495.sb", "u1D495.eb"}:
        # Caption keeps the native return. Check its complete geometry
        # in the same italic frame as the reworked Body counterpart.
        from weight_axes import frame
        from dataclasses import replace
        f = frame("IntreccioMath-Regular/" + name)
        parts = [replace(p, rows=f.register(p.rows)) for p in parts]
    if name=='uni20A7':
        # Caption retains the complete native P, t and counter. The s
        # uses the Caption drawing in the original sign's slot.
        from family import linked,bounds
        from upright_s import fitted
        j=max(range(len(parts)),key=lambda i:bounds(parts[i].rows)[0])
        parts[j]=fitted(linked('IntreccioCaption-Regular/s')[0],bounds(parts[j].rows),'letter s')
    pen = RecordingPen()
    for part in parts:
        pen.moveTo(tuple(part.rows[0]))
        for row in part.rows[1:]:
            if len(row) == 2:
                pen.lineTo(tuple(row))
            else:
                pen.curveTo(*zip(row[::2], row[1::2]))
        pen.closePath()
    return pen.value, round(box(parts)[0])


def strokes(tt, name):
    pen = RecordingPen()
    tt.getGlyphSet()[name].draw(pen)
    return pen.value


def check_raised_t(font, desktop):
    """The lower left of the superior must clear the preceding bowl."""
    glyphs = desktop.getGlyphSet()
    for letter in "QØǾ":
        for kern in (False, True):
            left, right = shape(font, letter + "ᵗ", kern=kern)
            assert desktop.getGlyphName(right[0]) == "t.sup"
            bowl, raised = pathops.Path(), pathops.Path()
            glyphs[desktop.getGlyphName(left[0])].draw(bowl.getPen())
            glyphs["t.sup"].draw(raised.getPen())
            dx = left[1] + right[3] - left[3]
            dy = left[2] + right[4] - left[4]
            shifted = raised.transform(1, 0, 0, 1, dx, dy)
            overlap = pathops.op(bowl, shifted, pathops.PathOp.INTERSECTION)
            assert not len(overlap), (desktop["name"].getDebugName(6), letter, kern)


def check_text(otf, web, desktop):
    font = hb.Font(hb.Face(otf.read_bytes()))
    if otf.stem in {"IntreccioDisplay-Italic", "IntreccioDisplay-BoldItalic"}:
        check_raised_t(font, desktop)
    count = 0
    for root in "aăâeêioôơuưy":
        for tone in ("", "\u0301", "\u0300", "\u0309", "\u0303", "\u0323"):
            for letter, features in (
                (root, {}),
                (root.upper(), {}),
                (root, {"smcp": True}),
                (root.upper(), {"c2sc": True}),
            ):
                word = normalize("NFC", letter + tone)
                pair = shape(font, word, **features)
                assert len(pair) == 1 and pair[0][0] != 0
                assert pair == shape(font, normalize("NFD", word), **features)
                count += 1
    for suffix in ("", ".taboldstyle"):
        base = desktop.getBestCmap()
        assert len({desktop["hmtx"][base[cp] + suffix][0] for cp in range(48, 58)}) == 1
    for lig in ("Th", "fi", "fl", "ffi", "ffl"):
        assert len(shape(font, lig, liga=True)) < len(shape(font, lig, liga=False)), lig
    if web:
        buf = BytesIO()
        with TTFont(web) as woff:
            assert woff.flavor == "woff2"
            for tag in ("CFF ", "GSUB", "GDEF", "GPOS", "cmap", "hmtx", "name", "OS/2"):
                assert desktop.reader[tag] == woff.reader[tag], (web.name, tag)
            woff.flavor = None
            woff.save(buf)
        other = hb.Font(hb.Face(buf.getvalue()))
        for line in (
            "The office of Quang",
            "AVATAR Tw Wé",
            "o’clock, o's & lilies",
            "Bên dòng sông Nhật Lệ",
            "Αθήνα καΐκι",
            "𝑑𝑓 + ℏℓ",
            "1234567890",
        ):
            assert shape(font, line) == shape(other, line)
    return count


def check_math(tt, base, folder, cut):
    verify_coverage(tt, ROOT / "src/IntreccioMath/master")
    verify_shared(tt, folder)
    h = strokes(tt, "uni210E")
    mi = tt["MATH"].table.MathGlyphInfo
    acc = mi.MathTopAccentAttachment
    seats = dict(
        zip(acc.TopAccentCoverage.glyphs, acc.TopAccentAttachment, strict=True)
    )
    for n in ("uni210F", "uni210F.bar"):
        symbol = strokes(tt, n)
        # The new shoulder fillet precedes the first bar. Remove the two six-segment bar insertions. The Display wedge
        # has one fewer segment than the bracket in the other cuts.
        assert len(symbol) == len(h) + 12
        assert symbol[:14] + symbol[20:-8] + symbol[-2:] == h
        assert symbol[-2:] == h[-2:]
        assert tt["hmtx"][n][0] == tt["hmtx"]["uni210E"][0]
        assert seats[n].Value == seats["uni210E"].Value
    kern = mi.MathKernInfo
    records = dict(
        zip(kern.MathKernCoverage.glyphs, kern.MathKernInfoRecords, strict=True)
    )
    masters = ROOT / "src/Opticals/masters"
    adjustments = json.loads((masters / cut / "Math/corners.json").read_text("utf-8"))
    from upright_s import math_anchors
    math_anchors(tt['name'].getDebugName(6), {}, adjustments)
    for n, sides in adjustments.items():
        for side, (heights, values) in sides.items():
            row = getattr(records[n], side + "MathKern")
            assert [h.Value for h in row.CorrectionHeight] == heights
            assert [v.Value for v in row.KernValue] == values
            assert len(values) == len(heights) + 1
    assert REDUCED_T.issubset(tt.getGlyphOrder())
    for n in tt.getGlyphOrder():
        if n.endswith((".s", ".ss")) or n in REDUCED_T:
            advance, bearing = base["hmtx"][n]
            if cut == "Caption" and n in REDUCED_T:
                expected, bearing = native_math_form(n)
            else:
                expected = strokes(base, n)
            assert strokes(tt, n) == expected, (cut, n)
            assert tt["hmtx"][n] == (advance, bearing), (cut, n)
    digits = [tt.getBestCmap()[cp] for cp in range(48, 58)]
    for suffix in ("", ".s", ".ss"):
        assert len({tt["hmtx"][n + suffix][0] for n in digits}) == 1
    for label in ("VertGlyphConstruction", "HorizGlyphConstruction"):
        structures = [getattr(f["MATH"].table.MathVariants, label) for f in (base, tt)]
        for a, b in zip(*structures, strict=True):
            assert a.GlyphAssembly == b.GlyphAssembly
            assert a.MathGlyphVariantRecord == b.MathGlyphVariantRecord
            if a.GlyphAssembly:
                for part in a.GlyphAssembly.PartRecords:
                    assert strokes(base, part.glyph) == strokes(tt, part.glyph)


def check(root, web):
    names = set()
    samples = 0
    for cut, limits in SIZES.items():
        with TemporaryDirectory(prefix="check-opticals-") as tmp:
            folder = Path(tmp)
            for style, count in FACES.items():
                initial = "IntreccioMath" if style == "Math" else "Intreccio"
                suffix = "-Regular.otf" if style == "Math" else f"-{style}.otf"
                path = root / "otf" / (initial + cut + suffix)
                body = root / "otf" / (initial + suffix)
                with TTFont(path) as tt, TTFont(body) as source:
                    ps = tt["name"].getDebugName(6)
                    assert ps == path.stem and ps not in names
                    names.add(ps)
                    assert (
                        tt["name"].getDebugName(1)
                        == source["name"].getDebugName(1) + " " + cut
                    )
                    assert tt["CFF "].cff.fontNames == [ps]
                    assert len(tt.getGlyphOrder()) == count
                    assert tt.getGlyphOrder() == source.getGlyphOrder()
                    assert tt.getBestCmap() == source.getBestCmap()
                    if style=="Math":
                        from duration import standard_substitutions
                        assert standard_substitutions(tt)==standard_substitutions(source)
                    else:
                        assert tt.reader["GSUB"] == source.reader["GSUB"]
                    meta = tt["OS/2"]
                    assert (
                        meta.version == 5
                        and (meta.usLowerOpticalPointSize, meta.usUpperOpticalPointSize)
                        == limits
                    )
                    assert meta.fsType == source["OS/2"].fsType
                    if style == "Math":
                        check_math(tt, source, folder, cut)
                    else:
                        shutil.copyfile(path, folder / body.name)
                        assert strokes(tt, "e") != strokes(source, "e")
                        woff = root / "web" / path.with_suffix(".woff2").name
                        samples += check_text(path, woff if web else None, tt)
        if web:
            check_greek(ROOT, build=root, cut=cut)
        print(cut, "passed", flush=True)
    print(f"{len(names)} additional fonts, {samples} Vietnamese composition checks")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable the checks")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build")
    parser.add_argument("--web", action="store_true")
    args = parser.parse_args()
    check(args.out.resolve(), args.web)

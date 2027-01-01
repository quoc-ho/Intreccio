"""Read product facts from the staged release and test the typeset user guide."""
import re

from fontTools.ttLib import TTFont
import pymupdf as pdf


def math_text(page):
    return [(chr(code), x) for span in page.get_texttrace()
            if span["type"] == 0 and span["font"].startswith("IntreccioMath")
            for code, _, (x, _), _ in span["chars"]]


def script_gaps(path):
    with pdf.open(path) as doc:
        chars = math_text(doc[4])
        assert "".join(c for c, _ in chars) == "𝐲𝑗𝕪𝑗𝐱𝑖", path
        # Relative to the corresponding base. The entire plate is re-centred.
        return [(chars[i+1][1] - chars[i][1]) * 72.27 / 72 for i in (0, 2, 4)]


def write_data(folder, version):
    from build_version import check_stamp, tex_declaration
    sty = (folder / "intreccio.sty").read_text()
    assert tex_declaration(version) in sty
    # The text SizeFeatures tables and the choice of math face must agree
    # before we can describe them with one table of size ranges.
    sizes = re.findall(r"\\ifdim\\intreccio@basept pt<([\d.]+)pt", sty)
    assert len(sizes) == 3, "Review optical size selection in the guide"
    cuts = ("Caption", "", "Subhead", "Display")
    ranges = list(zip([""] + sizes, sizes + [""], cuts))
    for style in ("Regular", "Italic", "Bold", "BoldItalic"):
        for lower, upper, cut in ranges:
            assert f"Size={lower}-{upper},Font=Intreccio{cut}-{style}" in sty, style
    sets = set(re.findall(r"\\setrow\{(ss\d\d)\}", (folder / "intreccio.tex").read_text()))
    counts, widths, seen = {}, set(), set()
    for cut in ("", "Caption", "Subhead", "Display"):
        for face in ("Regular", "Italic", "Bold", "BoldItalic", "Math"):
            name = (f"IntreccioMath{cut}-Regular" if face == "Math" else f"Intreccio{cut}-{face}")
            path = folder / (name + ".otf")
            seen.add(path)
            with TTFont(path) as font:
                check_stamp(font, version, name)
                n = font["maxp"].numGlyphs
                assert counts.setdefault(face, n) == n, f"Break out {name} in the guide table"
                if face == "Math":
                    tags = {r.FeatureTag for t in ("GSUB", "GPOS") if t in font
                            for r in font[t].table.FeatureList.FeatureRecord
                            if re.fullmatch(r"ss\d\d", r.FeatureTag)}
                    assert tags == sets, (name, tags ^ sets)
                    v = font["MATH"].table.MathVariants
                    constructions = dict(zip(v.HorizGlyphCoverage.glyphs, v.HorizGlyphConstruction))
                    cmap = font.getBestCmap()
                    for ch in "→⇒↦↪⇀↽⃗":
                        row = constructions[cmap[ord(ch)]]
                        assert row.GlyphAssembly, (name, ch)
                        widths.add(row.MathGlyphVariantRecord[-1].AdvanceMeasurement /
                                   font["head"].unitsPerEm)
    assert set(folder.glob("*.otf")) == seen
    assert len(widths) == 1, f"Document separate arrow limits: {widths}"
    with pdf.open(folder / "plain.pdf") as plain:
        assert "\u20d7" in {c for c, _ in math_text(plain[8])}
    off = script_gaps(folder / "nosub.pdf")
    on = script_gaps(folder / "default.pdf")
    assert off[0] > on[0] and off[1] > on[1] and abs(off[2] - on[2]) < .005, (off, on)
    counts["Total"] = sum(counts.values())
    data = {"ArrowLimit": f"{widths.pop():g}",
            "ShiftYJ": f"{off[0] - on[0]:.2f}"}
    data.update(dict(zip(("BodyStart", "SubheadStart", "DisplayStart"), sizes)))
    data.update({"Count" + k: f"{v:,}" for k, v in counts.items()})
    (folder / "guide-data.tex").write_text("".join(
        f"\\def\\{key}{{{value}}}\n" for key, value in data.items()))


def check_guide(path):
    folder = path.parent
    sty = (folder / "intreccio.sty").read_text()
    options = set(re.findall(r"\\DeclareOption\{(\w+)\}", sty))
    switches = set(re.findall(r"IntreccioSkip[A-Za-z]+", sty))
    with pdf.open(path) as doc:
        toc = doc.get_toc()
        assert [p for _, _, p in toc] == list(range(1, len(doc)+1)), toc
        text = "\n".join(page.get_text() for page in doc)
        controls = options | switches | {"IntreccioFontPath", "annuity"}
        missing = {c for c in controls if not re.search(r"\b" + c + r"\b", text)}
        assert not missing, ("Missing from typeset guide", missing)
        pages = {title: doc[p-1] for _, title, p in toc}
        for i, page in enumerate(doc, 1):
            assert re.search(r"/\s*%02d\b" % i, page.get_text()), i
        examples = "".join(c for c, _ in math_text(pages["Labelled arrows and vectors"]))
        assert set("→⇒↦↪⇀↽\u20d7\u20e1\u20ee") <= set(examples), examples
        bold = "".join(c for c, _ in math_text(pages["What the package changes"]))
        assert bold.count("𝐱𝑖+𝐲𝑗") == 2, bold
        print(f"Guide checked: {len(doc)} pages, {len(options)} options, "
              f"{len(switches)} switches, native arrows and bold controls.", flush=True)

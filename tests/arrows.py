"""Check the continuous rails and the semantic text in real LuaLaTeX PDFs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import sys

import pymupdf as pdf
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen


SYMBOLS = {
    "xRightarrow": "⇒", "xLeftarrow": "⇐", "xLeftrightarrow": "⇔",
    "xrightarrow": "→", "xleftarrow": "←", "xleftrightarrow": "↔",
    "xlongrightarrow": "⟶", "xlongleftarrow": "⟵",
    "xLongrightarrow": "⟹", "xLongleftarrow": "⟸",
    "xleftharpoonup": "↼", "xleftharpoondown": "↽",
    "xrightharpoonup": "⇀", "xrightharpoondown": "⇁",
    "xrightleftharpoons": "⇀↽", "xleftrightharpoons": "↼⇁",
    "xmapsto": "↦", "xhookleftarrow": "↩", "xhookrightarrow": "↪",
}
ACCENTS = {
    "overrightarrow": "\u20d7", "overleftarrow": "\u20d6", "overleftrightarrow": "\u20e1",
    "underrightarrow": "\u20ef", "underleftarrow": "\u20ee", "underleftrightarrow": "\u034d",
    "overrightharpoon": "\u20d1", "overleftharpoon": "\u20d0",
    "underrightharpoondown": "\u20ec", "underleftharpoondown": "\u20ed",
}
CASES = (r"{}", r"{f}", r"[g]{abc}", r"[abcdefghi]{x}",
         r"{\ s\alpha r\ }", r"[k]{abcdefghijklmnop}")
CUTS = (("Caption", 7.5), ("", 10), ("Subhead", 16), ("Display", 28))


DOUBLE = set("⇐⇒⇔⟸⟹⟺")
FIXED = set("←→↔⇐⇒⇔⟵⟶⟷⟸⟹⟺↼↽⇀⇁↤↦⟻⟼↩↪")
LEGACY = {"xhookleftarrow","xhookrightarrow","xmapsto"}

# mathtools 1.29 (Ubuntu 24.04) has the single long arrows but lacks both
# long double arrows. Exercise the same MATH slots and six label cases there
# using LuaTeX directly. A missing command in 1.30+ must still fail.
LONG_MACROS = {"xLongrightarrow": "ProbeLongRight", "xLongleftarrow": "ProbeLongLeft"}
LONG_DOUBLES = r"""
\def\ProbeLongRight{\xLongrightarrow}
\def\ProbeLongLeft{\xLongleftarrow}
\IfPackageAtLeastTF{mathtools}{2024/03/11}{}{%
  \ifdefined\xLongrightarrow\else\ifdefined\xLongleftarrow\else
    \typeout{INTRECCIO-NATIVE-LONG-DOUBLES}%
    \NewDocumentCommand\ProbeNative{m O{} m}{%
      \mathrel{\mathop{\Uoverdelimiter 0 "#1\relax
        {\hphantom{\substack{\;#2\;\\\;#3\;}}}}\limits_{#2}^{#3}}}%
    \def\ProbeLongRight{\ProbeNative{27F9}}%
    \def\ProbeLongLeft{\ProbeNative{27F8}}%
  \fi\fi}
"""


def edges(gs, name):
    """Read flat spans from compiled CFF, including the closing line."""
    pen = RecordingPen()
    gs[name].draw(pen)
    result = []
    for op, args in pen.value:
        if op == "moveTo":
            first = prev = args[0]
            continue
        xy = first if op == "closePath" else args[-1]
        if op != "closePath":
            assert prev != xy, (name, xy)
        if op in ("lineTo","closePath") and prev[1] == xy[1] and prev[0]!=xy[0]:
            l,r = sorted((prev[0],xy[0]))
            result.append((l,r,xy[1]))
        prev = xy
    return result


def geometry(font):
    gs = font.getGlyphSet()
    v = font["MATH"].table.MathVariants
    rows = dict(zip(v.HorizGlyphCoverage.glyphs, v.HorizGlyphConstruction, strict=True))
    cmap = font.getBestCmap()
    def levels(glyph, minimum):
        return sorted(y for l,r,y in edges(gs, glyph) if r-l>=minimum)
    minus = levels(cmap[0x2212],300)
    equal = levels(cmap[61],300)
    assert minus == [223,277] and equal == [140,188,312,360]
    checked = set()
    for ch in sorted(FIXED | set(ACCENTS.values())):
        key = cmap[ord(ch)]
        row = rows[key]
        if ch in ACCENTS.values():
            want = [600,644] if ch in "⃐⃑⃖⃗⃡" else [-194,-150]
        else:
            want = equal if ch in DOUBLE else minus
            assert row.MathGlyphVariantRecord[0].VariantGlyph == key
        last = 0
        for record in row.MathGlyphVariantRecord:
            glyph = record.VariantGlyph
            w = record.AdvanceMeasurement
            assert last < w == font["hmtx"][glyph][0]
            # A single uninterrupted line per edge from one terminal to the other.
            actual = levels(glyph,max(65,w-(460 if ch in ACCENTS.values() else 845)))
            assert actual == want, (glyph,actual,want)
            last = w
            checked.add(glyph)
        assert last >= 16000
        first,mid,end = row.GlyphAssembly.PartRecords
        assert [p.PartFlags for p in (first,mid,end)] == [0,1,0]
        for p in (first,mid,end):
            assert p.FullAdvance == font["hmtx"][p.glyph][0]
            for l,r in [(0,p.StartConnectorLength),(p.FullAdvance-p.EndConnectorLength,p.FullAdvance)]:
                if l==r:
                    continue
                assert r-l>=v.MinConnectorOverlap
                # Both sides of every permitted overlap must be flat through
                # the whole joining interval, even when the part repeats.
                found = sorted(y for a,b,y in edges(gs,p.glyph) if a<=l and b>=r)
                assert found == want, (key,p.glyph,l,r,found,want)
            checked.add(p.glyph)
    assert set(font.getGlyphOrder()[8244:]) <= checked
    print(font["name"].getDebugName(6),len(checked),"glyphs in 32 horizontal constructions")


def propagation(font):
    """Perturb operator edges and shared accent ends without writing the fonts.

    Derive the expected consumers from compiled MATH, independently of
    the constructor. Compare every output control and advance on each run.
    """
    import json
    import sys
    src=Path(__file__).resolve().parents[1]/'src'
    sys.path.insert(0,str(src))
    import math_arrows
    v=font["MATH"].table.MathVariants
    cmap=font.getBestCmap()
    roles=dict(zip(v.HorizGlyphCoverage.glyphs,v.HorizGlyphConstruction,strict=True))
    inputs={'equal','minus'}
    groups={'equal':set(),'minus':set()}
    for code in FIXED:
        g=cmap[ord(code)]
        inputs.add(g)
        row=roles[g]
        users=groups['equal' if code in DOUBLE else 'minus']
        users.update(part.glyph for part in row.GlyphAssembly.PartRecords)
        users.update(rec.VariantGlyph for rec in row.MathGlyphVariantRecord)
    for code in ACCENTS.values():
        row=roles[cmap[ord(code)]]
        for tip in row.GlyphAssembly.PartRecords[::2]:
            inputs.add(tip.glyph)
            groups.setdefault(tip.glyph,set()).update(r.VariantGlyph for r in row.MathGlyphVariantRecord)
    gs=font.getGlyphSet()

    def read(g):
        pen=RecordingPen()
        gs[g].draw(pen)
        return tuple((op[0].upper(),tuple(v for xy in args for v in xy))
                     for op,args in pen.value if op!='closePath')

    master={g:read(g) for g in inputs}
    def expand(probe=None):
        paths={g:list(data) for g,data in master.items()}
        if probe in ('minus','equal'):
            # Widen the double channel or thicken the single rail about its axis.
            paths[probe]=[(op,tuple(v+((1 if v>250 else -1) if i%2 else 0)
                               for i,v in enumerate(data))) for op,data in paths[probe]]
        elif probe:
            # Move one genuine curvature handle, away from both joins.
            i=next(i for i,(op,data) in enumerate(paths[probe]) if op=='C')
            _,data=paths[probe][i]
            paths[probe][i]=('C',(data[0]+1,)+data[1:])
        # For operator profiles, only horizontal line levels enter the build.
        slots={g:[font['hmtx'][g][0],0,[(g,0,0)]] for g in master}
        c=json.loads((src/'IntreccioMath/master/construction.json').read_bytes())
        made=math_arrows.apply(slots,paths,{},c)
        return {g:(slots[g][0],tuple(tuple(paths[k]) for k,x,y in slots[g][2])) for g in made}
    base=expand()
    for key,expected in groups.items():
        result=expand(key)
        assert result.keys()==base.keys()
        observed={g for g in base if base[g]!=result[g]}
        assert observed==expected and observed, (key,observed^expected)
    assert expand()==base
    print(len(groups),"independent source edits,",len(base),"results per edit, clean restoration")


def stream(page):
    for span in page.get_texttrace():
        assert span["type"] != 3, "Hidden text in arrow proof"
        if span["font"].startswith("IntreccioMath"):
            for c,gid,xy,_ in span["chars"]:
                yield chr(c),gid,span["font"],xy


def check_book(book):
    for title, target in (("Turning a square", "⇒"*6), ("An idempotent from a curve", "→"*2)):
        page, = (p for p in book if p.get_text().startswith(title))
        index = page.number
        seq = list(stream(page))
        arrows = [(c,gid,face,xy) for c,gid,face,xy in seq if c in "⇒→" and gid>=8244]
        assert "".join(r[0] for r in arrows) == target, (index+1,arrows)
        assert all(face.startswith("IntreccioMath-") for _,_,face,_ in arrows), arrows
        print("Specimen page", index+1, len(arrows), "native arrow variants")

def source(face, size, raw):
    # Vary package order. With a 28 pt base, use a large sheet so the
    # rows have the same contents and spacing in ems across all four cuts.
    main = r"\usepackage[" + (face.lower() or "body") + r"math]{intreccio}"
    ams = r"\usepackage{mathtools,amscd}"
    packages = (main, ams) if face in ("Caption", "Subhead") else (ams, main)
    if raw:
        packages=(r"\usepackage{mathtools,unicode-math}",
                  r"\setmathfont{IntreccioMath"+face+r"-Regular.otf}[Path=./]")
    rows = [r"\documentclass{article}",
            r"\usepackage[paperwidth=1800pt,paperheight=3450pt,margin=40pt]{geometry}",
            r"\usepackage{xcolor}", r"\def\IntreccioFontPath{./}", *packages, LONG_DOUBLES,
            r"\pagestyle{empty}\tracinglostchars=3\begin{document}",
            rf"\fontsize{{{size}}}{{{size*3.4}}}\selectfont"]
    for command in SYMBOLS:
        if raw and command in LEGACY:
            continue
        macro = LONG_MACROS.get(command, command)
        row = [r"A\,\%s%s\,B" % (macro, arg) for arg in CASES]
        rows.append(r"\noindent$" + r"\quad ".join(row) + r"$\par")
    for command in ACCENTS:
        rows.append(r"\noindent$\%s{PQRS}\qquad X_{\%s{PQRSTUV}}$\par"
                    % (command, command))
    rows.extend([r"\[\begin{CD} A @>abcdef>> B @<<< C \end{CD}\]",
                 r"\noindent$\color{red}X_{\xrightarrow{abc}}"
                 r"\quad Z^{T_{\xLeftarrow[f]{g}}}\quad\color{black}"
                 r"\rightarrow\Leftarrow\longrightarrow\mapsto\Rightarrow$",
                 r"\end{document}"])
    if raw:
        rows = [r for r in rows if "begin{CD}" not in r]
    return "\n".join(rows)


def probe(root, face, size, raw):
    mode = "unicode-math" if raw else "intreccio"
    name = "IntreccioMath"+face+"-Regular"
    with TemporaryDirectory() as tmp, TTFont(root/(name+".otf")) as font:
        wd = Path(tmp)
        if raw:
            geometry(font)
            if not face:
                propagation(font)
            shutil.copy(root/(name+".otf"),wd)
        else:
            for file in [*root.glob("*.otf"), root/"intreccio.sty"]:
                shutil.copy(file, wd)
        (wd/"test.tex").write_text(source(face, size, raw))
        result = subprocess.run(["lualatex", "-halt-on-error", "-file-line-error", "-interaction=nonstopmode",
                                 "test.tex"], cwd=wd, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        if result.returncode:
            raise RuntimeError(f"{name} at {size} pt, {mode}, LuaLaTeX failed\n{result.stdout}")
        native = "INTRECCIO-NATIVE-LONG-DOUBLES" in result.stdout
        for problem in ("Overfull","Missing character","Unknown AMS arrow format"):
            assert problem not in result.stdout
        with pdf.open(wd/"test.pdf") as book:
            assert len(book)==1
            page=book[0]
            seq=list(stream(page))
            assert all(n.startswith("IntreccioMath"+face+"-") for c,gid,n,xy in seq), (name,set(n for c,gid,n,xy in seq))
            text="".join(s[0] for s in seq)
            assert not set("7@").intersection(text)
            assert text.endswith("→⇐⟶↦⇒"), text[-18:]
            labels=[(c,font.getGlyphName(g)) for c,g,*_ in seq
                    if c in FIXED or c in ACCENTS.values()]
            wanted=""
            at=0
            for command,symbols in SYMBOLS.items():
                if raw and command in LEGACY:
                    continue
                if raw:
                    symbols={"⇔":"⇐⇒","↔":"←→"}.get(symbols,symbols)
                wanted+=symbols*len(CASES)
                if not raw or (native and command in LONG_MACROS):
                    widths=[font["hmtx"][g][0] for _,g in
                            labels[at:at+len(CASES)*len(symbols):len(symbols)]]
                    assert widths[-1]>widths[3]>widths[2]>=widths[0], (command,widths)
                at+=len(CASES)*len(symbols)
            wanted+="".join(s*2 for s in ACCENTS.values())
            if not raw:
                wanted+="→←"  # amscd uses its own leaders
            wanted+="→⇐→⇐⟶↦⇒"
            actual="".join(c for c,g in labels)
            assert actual==wanted, (name,mode,actual,wanted)
            for c,g in labels:
                base=font.getBestCmap()[ord(c)]
                assert g==base or g.startswith(base+".w"), (c,g)
                if c in ACCENTS.values():
                    assert ".w" in g
            if not raw:
                assert not set("−=").intersection(text[:text.index(next(iter(ACCENTS.values())))])
            route = "native MATH" if native else "mathtools"
            print(face or "Body", size, "pt",mode,len(labels),"visible arrow signs",
                  f"(long doubles via {route})",flush=True)


if __name__ == "__main__":
    for cut, pt in CUTS:
        for raw in (True,False):
            probe(Path(sys.argv[1]),cut,pt,raw)

"""Build all static Intreccio faces, the LuaLaTeX package and the examples."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import os
from pathlib import Path
import shutil
from hashlib import sha256
from html import escape
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from build_version import resolve, tex_declaration, web_header
from compiler import compile_face, read
from optical import body, materialize, CUTS, STYLES


def render(cut, style, stage, web, version):
    with TemporaryDirectory(prefix="intreccio-master-") as tmp:
        if cut == "Body":
            master = body(style)
            names = read(master, "settings")["names"]
        else:
            master = Path(tmp) / style
            names = materialize(cut, style, master)
        target = stage / "otf" / (names["6"] + ".otf")
        compile_face(master, target, math=style == "Math", version=version)
    if web and style != "Math":
        from fontTools.ttLib.woff2 import compress

        output = stage / "web" / target.with_suffix(".woff2").name
        compress(target, output)
        with output.open("r+b") as fh:
            web_header(fh, version)
    return target.name


def build(destination, jobs=2, web=True, version=None):
    version = resolve(version)
    print(f"Intreccio build {version}", flush=True)
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".stage-", dir=destination) as tmp:
        stage = Path(tmp)
        samples = ROOT / "samples"
        for folder in ("otf", "samples/tex", "web", "samples/web"):
            (stage / folder).mkdir(parents=True)
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            tasks = [pool.submit(render, cut, style, stage, web, version)
                     for cut in ("Body", *CUTS) for style in STYLES]
            for job in tasks:
                print(job.result(), flush=True)
        if len(list((stage / "otf").glob("*.otf"))) != 20:
            raise RuntimeError("Incomplete desktop family")
        (stage / "VERSION.txt").write_text(version + "\n", encoding="utf8")
        fonts = sorted([*stage.glob("otf/*.otf"), *stage.glob("web/*.woff2")])
        (stage / "fonts.sha256").write_text("".join(
            f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(stage).as_posix()}\n"
            for p in fonts), encoding="ascii")
        license_text = (ROOT / "OFL.txt").read_text(encoding="utf8")
        license_text = license_text.replace("Intreccio and Intreccio Math\n",
                                            f"Intreccio and Intreccio Math {version}\n", 1)
        (stage / "otf/OFL.txt").write_text(license_text, encoding="utf8")
        declaration = tex_declaration(version)
        (stage / "otf/Intreccio-version.tex").write_text(declaration + "\n", encoding="utf8")
        # Keep the installed .sty self-contained. In the checkout the source
        # instead reads the version next to the newly built desktop files.
        sty = (samples / "intreccio.sty").read_text(encoding="utf8")
        marker = r"\InputIfFileExists{../build/otf/Intreccio-version.tex}{}{\def\IntreccioVersion{development}}"
        if sty.count(marker) != 1:
            raise ValueError("Missing package version declaration")
        for location in ("otf", "samples/tex"):
            (stage / location / "intreccio.sty").write_text(
                sty.replace(marker, declaration), encoding="utf8")
        shutil.copyfile(samples / "tracked-labels.tex", stage / "samples/tex/tracked-labels.tex")
        shutil.copytree(samples / "specimen", stage / "samples/tex/specimen")
        # Only permanent sample documents belong in the distribution.
        for name in ("Specimen", "Glyphs", "Paper"):
            path = samples / f"Intreccio-{name}.tex"
            (stage / "samples/tex" / path.name).write_text(
                path.read_text(encoding="utf8").replace("../build/otf/", "../../otf/"),
                encoding="utf8")
        if web:
            if len(list((stage / "web").glob("*.woff2"))) != 16:
                raise RuntimeError("Incomplete web family")
            shutil.copyfile(stage / "otf/OFL.txt", stage / "web/OFL.txt")
            shutil.copyfile(ROOT / "src/Intreccio.css", stage / "web/Intreccio.css")
            html = (samples / "Intreccio.html").read_text(encoding="utf8")
            (stage / "samples/web/Intreccio.html").write_text(
                html.replace("../build/web/", "../../web/").replace(
                    "<!-- build-version -->", escape(version)), encoding="utf8")
        # Atomically replace each file only once the entire family has compiled.
        for file in sorted(stage.rglob("*")):
            if file.is_file():
                target = destination / file.relative_to(stage)
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(file, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="Build label, defaulting to the current UTC date and time")
    parser.add_argument("--out", type=Path, default=ROOT / "build")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--web", action=argparse.BooleanOptionalAction, default=True)
    # Kept for use with scripts that previously opted into the full family.
    parser.add_argument("--opticals", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    try:
        version = resolve(args.version)
    except ValueError as exc:
        parser.error(str(exc))
    build(args.out.resolve(), args.jobs, args.web, version)

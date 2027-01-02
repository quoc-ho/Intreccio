"""Run the release checks in private staging directories and publish approved assets."""
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from functools import partial
from html import escape
import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import os
import re
import shutil
import subprocess
import sys
import time

import pymupdf as pdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(1, str(ROOT / "src"))
from build_version import resolve, reference_digest, tex_declaration
from arrows import check_book
from guide_data import check_guide, write_data
from math_spacing import check_specimen
from headers import examine as check_headers

DIST = ROOT / "dist"
WORKERS = min(4, max(1, int(os.environ.get("JOBS", "3"))))
EPOCH = int(os.environ.get("SOURCE_DATE_EPOCH", "1798502400"))
FONT_LIST = ROOT / "tests/fonts.sha256"
ARCHIVE = "Intreccio-Fonts.zip"
DOWNLOAD = "https://github.com/quoc-ho/Intreccio/releases/latest/download/"
ASSETS = ["Intreccio-Specimen.pdf", "Intreccio-Poster.pdf", "Intreccio-Glyphs.pdf"]


def run(*cmd, cwd=ROOT):
    print("Running", *cmd, flush=True)
    result = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    output = result.stdout.decode("utf-8", errors="replace")
    if result.returncode:
        # A nested TeX error can precede the Python traceback by many lines.
        print("Failed", *cmd, "\n" + output, flush=True)
        result.check_returncode()
    return output


def tex(folder, job, source, passes=1):
    for _ in range(passes):
        text = run("lualatex", "-halt-on-error", "-interaction=nonstopmode",
                   "-file-line-error", "-jobname=" + job, source, cwd=folder)
    if re.search(r"Missing character:|Overfull \\[hv]box|undefined references|"
                 r"Reference .+ undefined|There were multiply-defined labels", text):
        raise RuntimeError(job + "\n" + "\n".join(line for line in text.splitlines()
                           if any(t in line for t in ("Missing", "Overfull", "undefined", "multiply"))))
    print(job, "compiled", flush=True)
    return folder / (job + ".pdf")


def guide(work, family):
    folder = work / "guide"
    shutil.copytree(family / "otf", folder)
    shutil.copy(family / "samples/tex/tracked-labels.tex", folder)
    for source in (ROOT / "doc").glob("*.tex"):
        shutil.copy(source, folder)
    for mode in ("plain", "nofit", "nosub", "default"):
        tex(folder, mode, r"\def\panels{}\def\mode" + mode + r"{}\input{intreccio.tex}")
    write_data(folder, build_label(family))
    path = tex(folder, "intreccio", "intreccio.tex")
    check_guide(path)
    shutil.copy(path, family / "doc")


def sample(work, family, job):
    # Test the exact user paths from the packaged samples/tex directory.
    folder = work / job / "samples/tex"
    shutil.copytree(family / "samples/tex", folder)
    shutil.copytree(family / "otf", folder.parents[1] / "otf")
    path = tex(folder, job, job + ".tex", 1 if job.endswith("Paper") else 2)
    shutil.copy(path, family / "doc")


def build_label(family):
    return (family / "VERSION.txt").read_text(encoding="utf8").rstrip("\n")


def documents(family):
    version = build_label(family)
    folder = family / "doc"
    with pdf.open(folder / ASSETS[0]) as book, pdf.open() as printfile:
        # The specimen has nine linked examples and a separate mathematics bookmark.
        starts = [3, 5, 6, 8, 10, 11, 13, 15, 17]
        assert len(book) == 18
        assert version in book.metadata["title"] and version in book.get_toc()[0][1]
        for i in (0, 1):
            assert "".join(version.split()) in "".join(book[i].get_text().split()), (i, version)
        assert [p for _, _, p in book.get_toc()] == [1, 2, *starts[:5], starts[5], *starts[5:]]
        targets = {link.get("page") for link in book[1].get_links()}
        assert all(page - 1 in targets for page in starts)
        assert "for literary and scientific works" in book[0].get_text()
        assert "Quoc Ho" in book[1].get_text()
        assert all("Quoc Ho" not in page.get_text() for page in book if page.number != 1)
        memoir = " ".join(book[4].get_text().split())
        assert memoir.startswith("chương hai Tên một màu xanh"), memoir[:100]
        assert "Xanh váy Hạnh." in memoir
        check_book(book)
        check_specimen(book, family / "otf")
        check_headers(book, family / "otf")
        for index in range(2, len(book)):
            page = book[index]
            assert sum(link.get("page") == 1 for link in page.get_links()) >= 2, index + 1
            # The specimen uses near-black #161116 for its running text.
            runs = page.get_texttrace()
            dark = sum(len(r["chars"]) for r in runs if max(r["color"]) < .12)
            assert dark > .70 * sum(len(r["chars"]) for r in runs), (index + 1, "body ink")
        for page in book:
            assert page.get_text().strip() and "??" not in page.get_text()
        # Place the vector cover on ISO A3, without rasterizing the letters or curves.
        page = printfile.new_page(width=297*72/25.4, height=420*72/25.4)
        page.show_pdf_page(page.rect, book, 0, keep_proportion=False)
        printfile.set_metadata({"title": f"Intreccio | A3 poster {version}", "author": ""})
        printfile.save(folder / ASSETS[1], garbage=4, deflate=True, no_new_id=True)
    with pdf.open(folder / "intreccio.pdf") as guide_pdf:
        urls = {link.get("uri") for link in guide_pdf[0].get_links()}
        for name in (ARCHIVE, *ASSETS):
            assert DOWNLOAD + name in urls, ("Missing guide download", name)
    for path, minimum in (("intreccio.pdf", 11), (ASSETS[1], 1), (ASSETS[2], 20),
                          ("Intreccio-Paper.pdf", 1)):
        with pdf.open(folder / path) as doc:
            assert len(doc) >= minimum, path
            key = "subject" if path == "Intreccio-Paper.pdf" else "title"
            assert version in doc.metadata[key], (path, doc.metadata[key], version)
            if path != "Intreccio-Paper.pdf":
                assert "".join(version.split()) in "".join(doc[0].get_text().split()), path
            assert all(page.get_text().strip() for page in doc), path
            print(path, len(doc), "pages", flush=True)


def check_files(family, expected_version=None):
    version = build_label(family)
    if expected_version is not None:
        assert version == expected_version, (version, expected_version)
    expected = {path: digest for digest, path in
                (line.split() for line in FONT_LIST.read_text().splitlines())}
    actual = {p.relative_to(family).as_posix(): sha256(p.read_bytes()).hexdigest()
              for p in family.rglob("*") if p.suffix in (".otf", ".woff2")}
    manifest = {path: digest for digest, path in
                (line.split() for line in (family / "fonts.sha256").read_text().splitlines())}
    assert len(expected) == 36 and actual == manifest and actual.keys() == expected.keys()
    # Validate the version fields before restoring the reference metadata
    # in memory. Never regenerate the independent approval list here.
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        restored = pool.map(partial(reference_digest, version=version),
                            [family / name for name in expected])
        for name, digest in zip(expected, restored):
            assert digest == expected[name], ("Changed reference font", name, digest)
    assert tex_declaration(version) in (family / "otf/intreccio.sty").read_text()
    assert tex_declaration(version) == (family / "otf/Intreccio-version.tex").read_text().strip()
    assert escape(version) in (family / "samples/web/Intreccio.html").read_text()
    css = (family / "web/Intreccio.css").read_text()
    urls = re.findall(r'url\("([^"]+)"\)', css)
    assert len(urls) == 16 and {"web/"+s for s in urls} == {n for n in actual if n.endswith(".woff2")}
    assert (family / "otf/intreccio.sty").read_bytes() == (family / "samples/tex/intreccio.sty").read_bytes()
    assert '../../web/Intreccio.css' in (family / "samples/web/Intreccio.html").read_text()
    assert (family / "samples/tex/tracked-labels.tex").read_bytes() == (ROOT / "samples/tracked-labels.tex").read_bytes()
    for path in (family / "samples/tex").glob("Intreccio-*.tex"):
        assert "../../otf/" in path.read_text()
    print(f"Verified {version} and all 36 file hashes. Reference font hashes match.", flush=True)


def release_readme(family):
    """Keep the ZIP download live. Link the bundled PDFs and examples locally."""
    source = (ROOT / "readme.md").read_text(encoding="utf8")
    intro, marker, _ = source.partition("## Building from source")
    assert marker and DOWNLOAD + ARCHIVE in intro
    title, body = intro.rstrip().split("\n", 1)
    for name in ASSETS:
        assert DOWNLOAD + name in body, name
        body = body.replace(DOWNLOAD + name, "doc/" + name)
    body = body.replace("](samples/Intreccio-Paper.tex)", "](samples/tex/Intreccio-Paper.tex)")
    for name in ("doc/intreccio.pdf", "samples/web/Intreccio.html"):
        body = body.replace(f"`{name}`", f"[`{name}`]({name})")
    for path in re.findall(r"\]\(([^)]+)\)", body):
        if not path.startswith("https://"):
            assert (family / path).is_file(), f"Missing release README target: {path}"
    version = escape(build_label(family))
    return f"{title}\n\nVersion <code>{version}</code>\n{body}\n"


def package(work, family):
    shutil.copy(family / "otf/OFL.txt", family)
    (family / "readme.md").write_text(release_readme(family), encoding="utf8")
    archive = work / ARCHIVE
    with ZipFile(archive, "w") as out:
        for path in sorted(family.rglob("*")):
            if path.is_file():
                name = path.relative_to(family).as_posix()
                item = ZipInfo(name, time.gmtime(EPOCH)[:6])
                item.external_attr = 0o100644 << 16
                out.writestr(item, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(archive) as check:
        assert check.testzip() is None
        for name in check.namelist():
            assert check.read(name) == (family / name).read_bytes()
            assert Path(name).suffix in {".pdf", ".woff2", ".otf", ".sty", ".css", ".tex",
                                         ".html", ".txt", ".md", ".sha256"}
    DIST.mkdir(exist_ok=True)
    for source in [archive, *(family / "doc" / p for p in ASSETS)]:
        shutil.copyfile(source, DIST / source.name)
        print(source.name, sha256(source.read_bytes()).hexdigest(), flush=True)


def main(work, version):
    family = work / "family"
    run(sys.executable, "build.py", "--jobs", str(WORKERS), "--out", family,
        "--version=" + version)
    check_files(family, version)
    (family / "doc").mkdir()
    otf = family / "otf"
    checks = [
        ("tests/versions.py",),
        ("tests/packing.py", otf),
        ("tests/text_integrity.py", family),
        ("src/verify.py", otf),
        ("tests/approved.py", family),
        ("tests/s_family.py", family),
        ("tests/combining_letters.py", family),
        ("tests/raised_digits.py", otf),
        ("tests/eng_shapes.py", otf),
        ("tests/small_eng.py", otf),
        ("tests/micro_sign.py", otf),
        ("tests/ascii_wave.py", otf),
        ("tests/propagation.py",),
        ("tests/placements.py",),
        ("tests/attached.py", otf),
        ("tests/raw_accents.py", otf),
        ("tests/duration.py", otf),
        ("tests/primes.py", otf),
        ("tests/oldstyle.py", family),
        ("tests/lining.py", family),
        ("tests/math_inclination.py", otf),
        ("tests/sans_epsilon.py", otf),
        ("tests/indexed_ops.py", otf),
        ("tests/sign_spacing.py", family),
        ("tests/overlays.py", otf),
        ("tests/horns.py", otf),
        ("tests/enclosures.py", otf),
        ("tests/clearances.py", otf),
        ("tests/optical_sizes.py", "--web", "--out", family),
        ("tests/feature_routes.py", family),
        ("tests/ligature_marks.py", "--web", "--out", family),
        ("tests/spacing_regression.py", otf),
        ("tests/reading.py", family),
        ("tests/small_caps.py", family),
        ("tests/modulation.py", otf),
        ("tests/stroke_balance.py", "--web", "--out", family),
        ("tests/right_brackets.py", otf),
        ("tests/components_check.py", family),
        ("tests/arrows.py", otf),
        ("tests/selection.py", otf),
    ]
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        tasks = [pool.submit(sample, work, family, source.stem)
                 for source in sorted((family / "samples/tex").glob("Intreccio-*.tex"))]
        tasks.append(pool.submit(guide, work, family))
        for script, *args in reversed(checks):
            tasks.append(pool.submit(run, sys.executable, script, *args))
        for future in tasks:
            result = future.result()
            if result:
                for line in result.splitlines():
                    if any(key in line for key in ("outside the original target", "selections,", "visible arrow signs")):
                        print(line, flush=True)
    documents(family)
    package(work, family)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Python assertions are required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="Build label, defaulting to the current UTC date and time")
    args = parser.parse_args()
    try:
        version = resolve(args.version)
    except ValueError as exc:
        parser.error(str(exc))
    with TemporaryDirectory(prefix="intreccio-ci-") as tmp:
        main(Path(tmp), version)

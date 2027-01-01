"""Turn the validated review inventory into a standalone single-glyph reader.

Only the current drawing enters the page. A small searchable index maps each
individual (PostScript name, glyph name) to a compressed block and row.
"""
import argparse
from base64 import b64encode
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import string

from fontTools.ttLib import TTFont
from generate import compact, row_stream

HERE = Path(__file__).resolve().parent
BLOCK = 384
PRIORITY = {name: i for i, name in enumerate(string.ascii_uppercase + string.ascii_lowercase)}
PRIORITY.update({name: i + 52 for i, name in enumerate(
    "zero one two three four five six seven eight nine".split())})
CUTS = ("Body", "Caption", "Subhead", "Display")
STYLES = ("Regular", "Italic", "Bold", "Bold Italic")


def encode(value):
    return b64encode(gzip.compress(compact(value).encode("utf-8"), 6, mtime=0)).decode("ascii")


def build(work):
    directory = work / "catalogue"
    hashes = json.loads((directory / "hashes.json").read_bytes())["after"]
    with (directory / "outlines.csv").open(encoding="utf-8", newline="") as stream:
        proofs = {r["instance"]: r["after"] for r in csv.DictReader(stream)}
    with (work / "data.json").open("rb") as data, (directory / "manifest.json").open("rb") as meta:
        first, sep, row = data.readline().partition(b',"rows":[')
        if not sep:
            raise ValueError("Expected the line-oriented review inventory")
        header = json.loads(first + b"}")
        if sha256(compact(hashes).encode()).hexdigest() != header["after"]:
            raise ValueError("Catalogue and review payload refer to different builds")
        faces, inventory = {}, {}
        for face in header["faces"]:
            name = face["id"]
            if name in faces or face["after"] != hashes["otf/" + name + ".otf"]:
                raise ValueError(f"Unexpected face identity {name}")
            faces[name] = {k: face[k] for k in ("id", "family", "cut", "style", "upm", "after")}
            inventory[name] = []
        for glyph in row_stream(row, data):
            key = glyph["id"]
            name, face = glyph["name"], glyph["face"]
            record, = json.loads(b"{" + meta.readline()[1:] + b"}").items()
            rid, item = record
            if key != rid or key != face + "/" + name or item["gid"] != len(inventory[face]):
                raise ValueError(f"Unexpected glyph order for {key}")
            if item["unicode"] != glyph["unicode"] or item["advance"] != glyph["aw"]:
                raise ValueError(f"Metadata mismatch for {key}")
            # Unchanged rows store their drawing in b. Empty ink is a valid drawing.
            path = glyph["b"] if glyph["a"] is None else glyph["a"]
            path = re.sub(r"(?<=\d)\.0(?=[^0-9]|$)", "", path)
            digest = sha256(path.encode()).hexdigest() if path else ""
            if digest != proofs.pop(key):
                raise ValueError(f"Outline mismatch for {key}")
            sources = dict.fromkeys(ref for part in item["occurrences"]
                                    for ref in (part.get("placement"), part.get("source")) if ref)
            inventory[face].append(([name, item["gid"], item["unicode"]],
                                    [path, item["advance"], item["route"], list(sources), digest]))
        if proofs or meta.read().strip() != b"}":
            raise ValueError("The review did not cover the complete catalogue")

    def order(face):
        style = len(STYLES) if face["family"] == "Math" else STYLES.index(face["style"])
        return CUTS.index(face["cut"]), style

    ordered = sorted(faces.values(), key=order)
    index, chunks, chunk = [], [], []
    for i, face in enumerate(ordered):
        rows = inventory.pop(face["id"])
        # Latin letters and figures first. The remainder preserves native glyph order.
        rows.sort(key=lambda pair: PRIORITY.get(pair[0][0], 100))
        for summary, detail in rows:
            index.append([i, *summary])
            chunk.append(detail)
            if len(chunk) == BLOCK:
                chunks.append(encode(chunk))
                chunk.clear()
    if chunk:
        chunks.append(encode(chunk))
    return dict(schema="intreccio-enlarged-2", revision=header["revision"],
                build=header["after"], block=BLOCK, faces=ordered, entries=index), chunks


def with_metrics(index, otf):
    """Add display metadata without changing any drawing or CSV identity."""
    faces = []
    top, bottom = 0, 0
    for face in index["faces"]:
        path = otf / (face["id"] + ".otf")
        if sha256(path.read_bytes()).hexdigest() != face["after"]:
            raise ValueError(f"Font does not match the reviewed build: {path}")
        with TTFont(path, lazy=True) as font:
            head, os2 = font["head"], font["OS/2"]
            em = head.unitsPerEm
            if em != face["upm"]:
                raise ValueError(f"Unexpected units per em: {path}")
            metrics = dict(ascender=os2.sTypoAscender, capHeight=os2.sCapHeight,
                           xHeight=os2.sxHeight, baseline=0, descender=os2.sTypoDescender)
            if "MATH" in font:
                metrics["axis"] = font["MATH"].table.MathConstants.AxisHeight.Value
            # Use the same em frame at 100% for all cuts. Text extents include
            # stacked accents. Tall math assemblies can be fitted on demand.
            top = max(top, os2.sTypoAscender / em)
            bottom = min(bottom, os2.sTypoDescender / em)
            if face["family"] == "Text":
                top = max(top, head.yMax / em)
                bottom = min(bottom, head.yMin / em)
            faces.append(dict(face, metrics=metrics))
    return dict(index, faces=faces, frame=dict(top=top, bottom=bottom))


def render(index, chunks, target, otf=HERE.parent / "build" / "otf"):
    index = with_metrics(index, otf)
    shell = (HERE / "enlarged-review.html").read_text(encoding="utf-8")
    lead, tail = shell.split("<!-- source-only -->")
    shell = lead + tail.split("<!-- /source-only -->")[1]
    shell = shell.replace("/*STYLE*/", (HERE / "enlarged.css").read_text(encoding="utf-8"))
    shell = shell.replace("/*SCRIPT*/", (HERE / "enlarged.js").read_text(encoding="utf-8"))
    lead, tail = shell.split("<!-- inventory -->")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="\n") as out:
        out.write(lead)
        for i, code in enumerate([encode(index), *chunks]):
            out.write(f'<script id="block{i}" type="application/octet-stream">{code}</script>\n')
        out.write(tail)
    print(f"{len(index['entries']):,} glyphs, {len(index['faces'])} faces, {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="directory generated by tools/review.py")
    parser.add_argument("output", nargs="?", type=Path)
    parser.add_argument("--otf", type=Path, default=HERE.parent / "build" / "otf",
                        help="matching current OTF directory for metric guides")
    args = parser.parse_args()
    render(*build(args.work), args.output or args.work / "enlarged-review.html", args.otf)

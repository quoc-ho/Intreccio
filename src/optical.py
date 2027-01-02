"""Resolve optical masters before compiling any face."""

import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent / "Opticals"
SRC = HERE.parent
from compiler import expand_path, read

STYLES = ("Regular", "Italic", "Bold", "BoldItalic", "Math")
CUTS = ("Caption", "Subhead", "Display")


def write(directory, stem, rows):
    path = directory / (stem + ".json")
    path.write_text(
        json.dumps(rows, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )


def body(style):
    if style == "Math":
        return SRC / "IntreccioMath/master"
    return SRC / "Intreccio/masters" / style


def position_marks(path, locations):
    """Replace explicit anchors by role, glyph name and class number."""
    groups = {
        "MarkBasePos": (("Mark", "MarkAnchor", "mark"), ("Base", "BaseAnchor", "base")),
        "MarkMarkPos": (
            ("Mark1", "MarkAnchor", "mkmk"),
            ("Mark2", "Mark2Anchor", "stack"),
        ),
    }
    tree = ET.parse(path)
    seen = set()
    for sub in tree.getroot().iter():
        for tag, anchor_tag, role in groups.get(sub.tag, ()):
            for item, record in zip(
                sub.find(tag + "Coverage"), sub.find(tag + "Array"), strict=True
            ):
                for anchor in record.findall(anchor_tag):
                    cls = record.find("Class")
                    slot = (
                        cls.get("value")
                        if cls is not None
                        else anchor.get("index", "0")
                    )
                    key = f"{role}/{item.attrib['value']}/{slot}"
                    if key not in locations:
                        continue
                    seen.add(key)
                    for axis, val in zip(("X", "Y"), locations[key], strict=True):
                        anchor.find(axis + "Coordinate").set("value", str(val))
    if locations.keys() - seen:
        raise ValueError(f"Unknown anchors {sorted(locations.keys() - seen)[:4]}")
    tree.write(path, encoding="utf8", xml_declaration=True)


def materialize(cut, style, directory):
    """Resolve editable source overrides into an ordinary temporary master."""
    master = body(style)
    shutil.copytree(master, directory)
    folder = HERE / "masters" / cut
    layer = folder / style
    paths = "contours" if style == "Math" else "outlines"
    cfg = read(master, "settings")
    for table, values in read(layer, "settings").items():
        if table == "private":
            cfg[table] = values
        else:
            cfg[table].update(values)
    write(directory, "settings", cfg)

    glyphs = read(master, "glyphs")
    overrides = read(layer, "glyphs")
    if overrides.keys() - glyphs.keys():
        raise ValueError(f"Orphan optical glyph in {layer}")
    glyphs.update(overrides)
    write(directory, "glyphs", glyphs)
    pool = read(folder, "paths")
    brackets = read(folder, "brackets")
    pts = read(master, paths)
    for _, _, parts in overrides.values():
        for key, _, _ in parts:
            if not key.startswith("opt/"):
                raise ValueError(f"Expected an optical path, found {key}")
            pts[key] = expand_path(pool[key[4:]], brackets)
    write(directory, paths, pts)

    files = ["hints"]
    if style == "Math":
        files.extend(("constants", "accents", "corners", "italic"))
    else:
        files.extend(("math-bases", "math-marks"))
        position_marks(directory / "layout.ttx", read(layer, "anchors"))
    for stem in files:
        rows = read(master, stem)
        patch = read(layer, stem)
        # A new corner record can be needed on a previously unkerned
        # glyph, e.g. the dagger beside a superscript in Display.
        allowed = glyphs if stem == "corners" else rows
        if patch.keys() - allowed.keys():
            raise ValueError(f"Unknown {stem} entry in {layer}")
        rows.update(patch)
        write(directory, stem, rows)
    shutil.copyfile(layer / "kerning.json", directory / "kerning.json")
    return cfg["names"]

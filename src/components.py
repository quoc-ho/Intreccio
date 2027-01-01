"""Apply shared contour corrections after optical master expansion."""
from functools import lru_cache
from pathlib import Path
import json

from fontTools.pens.boundsPen import BoundsPen
from fontTools.misc.roundTools import otRound

ROOT = Path(__file__).resolve().parent / "Components"


@lru_cache(maxsize=1)
def components():
    with (ROOT / "Contours.json").open() as f:
        return json.load(f)


def expand(part):
    from parts import expand as expand_fragments
    if part.startswith("@"):
        from sources import contour
        values = contour("Shared.json#" + part[1:], False)[0]
    else:
        values = expand_fragments(components()[part])
    commands = [("M", values[0])]
    for row in values[1:]:
        commands.append(({2: "L", 6: "C"}[len(row)], row))
    return commands


def profile(paths, parts):
    return [op for key, _, _ in parts for op, _ in paths[key]]


def extent(paths, parts):
    pen = BoundsPen(None)
    horizontal, vertical = set(), set()
    for key, dx, dy in parts:
        for op, coords in paths[key]:
            pts = [(x + dx, y + dy) for x, y in zip(coords[::2], coords[1::2])]
            vertical.add(otRound(pts[-1][0]))
            horizontal.add(otRound(pts[-1][1]))
            if op == "M":
                pen.moveTo(pts[0])
            elif op == "L":
                pen.lineTo(pts[0])
            else:
                pen.curveTo(*pts)
        pen.closePath()
    return otRound(pen.bounds[0]), horizontal, vertical


def matching(stems, values):
    """Only retain disjoint pairs still bounded by explicit edges."""
    out = []
    for start, width in stems:
        if width <= 0 or start not in values or start + width not in values:
            continue
        if not out or start > sum(out[-1]):
            out.append([start, width])
    return out


def apply(name, glyphs, paths, hints):
    with (ROOT / (name + ".json")).open() as handle:
        patch = json.load(handle)
    remapped = 0
    for glyph, (assembly, parts) in patch.items():
        width, lsb, before = glyphs[glyph]
        if not assembly and len(before) != len(parts):
            raise ValueError(f"{name} {glyph} changed component count")
        after = []
        for i, data in enumerate(parts):
            if data is None:
                after.append(before[i])
            else:
                key, dx, dy = data
                if key not in paths:
                    paths[key] = expand(key)
                after.append((key, dx, dy))
        left, ys, xs = extent(paths, after)
        glyphs[glyph] = (width, left, after)
        # A complete replacement can supply just the frame. Stem
        # positions for the finished ink must be checked after assembly.
        if assembly and "commands" not in hints[glyph]:
            from family import inventory
            spec = inventory()["bindings"][name + "/" + glyph]
            if spec["method"] != "payload" or not spec.get("frame"):
                raise ValueError("Unresolved frame hints for " + glyph)
            continue
        new = profile(paths, after)
        if assembly or new != profile(paths, before):
            # Local masks and flex positions are indexed by command.
            # Never use stale indices after redrawing a contour.
            old = hints[glyph]
            hints[glyph] = dict(commands=len(new),
                                h=matching(old["h"], ys),
                                v=matching(old["v"], xs))
            remapped += 1
    print(f"{name} — {len(patch)} corrected, {remapped} remapped hint records")

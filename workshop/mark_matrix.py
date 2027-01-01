#!/usr/bin/env python3
"""Compare raw Unicode mark placement in two sets of Intreccio Math OTFs.

    python mark_matrix.py before/otf after/otf --out proof

Requires fonttools, uharfbuzz and skia-pathops. No build sources or prior
reports are read. Each four-codepoint string is shaped in its own buffer.
The modeled positions in residuals.csv are diagnostics only. They do not
contribute to the measurements of either font.
"""

import argparse
from collections import Counter
import csv
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from math import ceil, floor
from pathlib import Path
from string import ascii_letters
from typing import NamedTuple
import unicodedata as ud

import fontTools
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
import pathops
import uharfbuzz as hb


CUTS = ("Body", "Caption", "Subhead", "Display")
SIZES = (0, 1, 2)
BASES = (tuple(map(ord, ascii_letters))
         + tuple(c for c in range(0x391, 0x3AA) if c != 0x3A2)
         + tuple(range(0x3B1, 0x3CA)))
LEFT, RIGHT = 0x27E8, 0x27E9
SIDES = ("left", "base", "right")
THRESHOLD = 0.1
PRECISION = 3
# Existing slots keep their IDs. The two upper letters formerly mapped
# to spacing superiors and now occupy new zero-width slots at the end.
LETTERS = {0x1DDD: ("l.sup", "uni1DDD"), 0x1DE6: ("z.sup", "uni1DE6")}

# The text fallback permits 37 units of projection only when both visible
# neighbours have at least 49 units available, leaving a 12-unit reserve.
OPEN_BEARING, MIN_GAP = 49, 12
PROJECTION = OPEN_BEARING - MIN_GAP
MODEL_FIELDS = ("reason", "seat_x", "mark_radius", "allowed_radius", "shortfall",
                "model_dx", "model_dy", "model_left_gap", "model_right_gap",
                "model_gap_at_49", "model_max_area")


def code(cp):
    return f"U+{cp:04X}"


class Glyph(NamedTuple):
    name: str
    cluster: int
    advance: int
    dx: int
    dy: int


class Face:
    """Keep geometry and caches local to the exact binary that was shaped."""

    def __init__(self, path):
        data = path.read_bytes()
        self.digest = sha256(data).hexdigest()
        self.tt = TTFont(BytesIO(data))
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.upem = self.tt["head"].unitsPerEm
        self.font = hb.Font(hb.Face(data))
        self.font.scale = (self.upem, self.upem)
        cmap = self.tt.getBestCmap()
        required = set(BASES) | {LEFT, RIGHT}
        if not required <= cmap.keys():
            raise ValueError(f"{path.name} lacks one or more base letters or delimiters")
        self.marks = sorted(cp for cp, g in cmap.items()
                            if ud.combining(chr(cp)) in (220, 230)
                            and self.tt["hmtx"][g][0] == 0)
        anchors = self.tt["MATH"].table.MathGlyphInfo.MathTopAccentAttachment
        self.axes = {name: record.Value for name, record in
                     zip(anchors.TopAccentCoverage.glyphs, anchors.TopAccentAttachment)}
        self.paths = {}
        self.boxes = {}
        self.intersections = {}

    def shape(self, base, mark, size):
        buf = hb.Buffer()
        buf.add_codepoints([LEFT, base, mark, RIGHT])
        buf.direction, buf.script, buf.language = "ltr", "math", "und"
        hb.shape(self.font, buf, {"ssty": size})
        run = []
        for item, pos in zip(buf.glyph_infos, buf.glyph_positions):
            if not item.codepoint or pos.y_advance:
                raise ValueError("Missing glyph or unexpected vertical advance")
            run.append(Glyph(self.order[item.codepoint], item.cluster,
                             pos.x_advance, pos.x_offset, pos.y_offset))
        return run

    def outline(self, name):
        if name not in self.paths:
            path = pathops.Path()
            self.glyphs[name].draw(path.getPen())
            self.paths[name] = path
        return self.paths[name]

    def bounds(self, name):
        if name not in self.boxes:
            pen = BoundsPen(self.glyphs)
            self.glyphs[name].draw(pen)
            self.boxes[name] = pen.bounds
        return self.boxes[name]

    def overlap(self, glyph, mark, x, y):
        key = glyph, mark, x, y
        if key in self.intersections:
            return self.intersections[key]
        l, b, r, t = self.bounds(glyph)
        a, u, c, v = self.bounds(mark)
        if c+x <= l or r <= a+x or v+y <= b or t <= u+y:
            return 0.0
        moved = self.outline(mark).transform(1, 0, 0, 1, x, y)
        shape = pathops.op(self.outline(glyph), moved, pathops.PathOp.INTERSECTION)
        area = round(abs(shape.area), PRECISION)
        self.intersections[key] = area
        return area

    def areas(self, run):
        # Use the shaped pen positions. No nominal widths or inferred offsets.
        pen, origins = 0, []
        for glyph in run:
            origins.append((pen + glyph.dx, glyph.dy))
            pen += glyph.advance
        x, y = origins[2]
        return tuple(self.overlap(run[i].name, run[2].name,
                                  x-origins[i][0], y-origins[i][1])
                     for i in (0, 1, 3))

    def placement_test(self, run, cp):
        """Model the top/bottom seat only, without changing any recorded run."""
        if cp == 0x20E7:
            return {"reason": "annuity"}
        first, base, mark, last = run
        l, b, r, t = self.bounds(base.name)
        a, u, c, v = self.bounds(mark.name)
        center = round((floor(l) + ceil(r)) / 2)
        top = ud.combining(chr(cp)) == 230
        x = self.axes.get(base.name, center) if top else center
        y = ceil(t) + 53 - floor(u) if top else floor(b) - 56 - ceil(v)
        axis = self.axes.get(mark.name, 0)
        radius = max(axis-floor(a), ceil(c)-axis)
        limit = min(x, base.advance-x) + PROJECTION
        # The bracket walls and mark may reach their extrema at different
        # heights. Signed box gaps and actual outline intersections differ.
        left_extent = x - axis + floor(a)
        right_extent = x - axis + ceil(c)
        left_wall = first.advance + base.dx - first.dx - ceil(self.bounds(first.name)[2])
        right_wall = base.advance + last.dx - base.dx + floor(self.bounds(last.name)[0])
        projected = run.copy()
        projected[2] = mark._replace(dx=base.dx+x-axis-base.advance, dy=base.dy+y)
        return {
            "reason": "width" if radius > limit else "context",
            "seat_x": x, "mark_radius": radius, "allowed_radius": limit,
            "shortfall": radius-limit,
            "model_dx": projected[2].dx, "model_dy": projected[2].dy,
            "model_left_gap": left_wall + left_extent,
            "model_right_gap": right_wall - right_extent,
            "model_gap_at_49": OPEN_BEARING + min(left_extent, base.advance-right_extent),
            "model_max_area": max(self.areas(projected)),
        }


def check_extra_space(before, after, key, old, new, cp):
    """Verify both projections, the actual attachment and untouched metrics."""
    left, g, m, right = new
    nominal = after.tt['hmtx'][g.name][0]
    if nominal != before.tt['hmtx'][g.name][0] or old[1].dy != g.dy or m.advance:
        raise ValueError(f"{key} changed nominal width or vertical position")
    l, b, r, t = after.bounds(g.name)
    a, u, c, v = after.bounds(m.name)
    dx = g.advance + m.dx - g.dx
    dy = m.dy - g.dy
    if cp != 0x20E7:
        top = ud.combining(chr(cp)) == 230
        center = round((floor(l)+ceil(r))/2)
        seat = after.axes.get(g.name,center) if top else center
        axis = after.axes.get(m.name,0)
        if (dx != seat-axis or dy != (ceil(t)+53-floor(u) if top else floor(b)-56-ceil(v))
                or max(axis-floor(a),ceil(c)-axis) <= min(seat,nominal-seat) + PROJECTION):
            raise ValueError(f"{key} changed a fitting accent or moved its axis")
    else:
        # The annuity sign has an inner corner and a leg to the right.
        xs, ys = (sorted(set(z)) for z in zip(*after.outline(m.name).points))
        if (len(xs) != 3 or len(ys) != 3 or xs[1]+dx <= r or ys[1]+dy <= t):
            raise ValueError(f"{key} annuity sign cuts across the base")
    pad_left = max(0, -floor(a)-dx-PROJECTION)
    pad_right = max(0, ceil(c)+dx-nominal-PROJECTION)
    if (g.dx-old[1].dx != pad_left or g.advance-old[1].advance != pad_left+pad_right
            or left.advance + g.advance + m.dx + a - left.dx - after.bounds(left.name)[2] < MIN_GAP
            or right.dx + after.bounds(right.name)[0] - m.dx - c < MIN_GAP):
        raise ValueError(f"{key} incorrect spacing or flank clearance: {old} -> {new}")


def measure(before, after, cut, size, base, mark):
    key = f"{cut}-s{size}-{base:04X}-{mark:04X}"
    old = before.shape(base, mark, size)
    new = after.shape(base, mark, size)
    promoted = mark in LETTERS and mark not in before.marks
    if promoted:
        original, appended = LETTERS[mark]
        if not (len(old) == len(new) == 4 and old[2].name == original
                and old[2].advance > 0 and new[2].name == appended
                and new[2].advance == 0 and old[2].cluster == new[2].cluster):
            raise ValueError(f"{key} invalid combining letter: {old} -> {new}")
    elif mark==0x20E7 and len(old)==len(new)==4 and new[2].name.startswith('uni20E7.'):
        if old[2].cluster!=new[2].cluster or old[1].name!=new[1].name:
            raise ValueError('Check duration mark and base '+key)
    elif [g[:2] for g in old] != [g[:2] for g in new]:
        raise ValueError(f"{key} changed glyphs or clusters: {old} -> {new}")
    if len(old) == 3 and old == new and [g.cluster for g in old] == [0, 1, 3]:
        return {"runs": 1, "composed": 1}, None
    if (len(old) != 4 or new[2].advance or old[:1] != new[:1] or old[3] != new[3]
            or [g.cluster for g in old] != [0, 1, 1, 3]):
        raise ValueError(f"{key} unexpected run: {old} -> {new}")
    expanded = old[1] != new[1]
    if expanded:
        check_extra_space(before, after, key, old, new, mark)
    start, end = before.areas(old), after.areas(new)
    was, now = max(start) > THRESHOLD, max(end) > THRESHOLD
    changed = old[2] != new[2] or expanded
    counts = {
        "runs": 1, "composed": 0, "separate": 1, "repositioned": int(changed),
        "expanded": int(expanded),
        "unchanged_without_contact": int(not changed and not now),
        "changed_area_with_contact": int(now and start != end),
        "before": int(was), "after": int(now), "cleared": int(was and not now),
        "introduced": int(now and not was), "repositioned_with_contact": int(changed and now),
    }
    if promoted:
        counts["converted_from_spacing"] = 1
    if not now:
        return counts, None
    row = {
        "case_id": key, "cut": cut, "ssty": size, "base": code(base),
        "mark": code(mark), "letter": chr(base), "mark_name": ud.name(chr(mark)),
        "base_glyph": new[1].name, "mark_glyph": new[2].name, "advance": new[1].advance,
        "before_dx": old[2].dx, "before_dy": old[2].dy,
        "after_dx": new[2].dx, "after_dy": new[2].dy,
        "contacts": "+".join(label for label, area in zip(SIDES, end) if area > THRESHOLD),
    }
    for stage, areas in (("before", start), ("after", end)):
        row.update({f"{stage}_{side}": area for side, area in zip(SIDES, areas)})
    row.update(after.placement_test(new, mark))
    return counts, row


def audit(baseline, candidate):
    report = {
        "versions": {"fonttools": fontTools.__version__, "uharfbuzz": hb.__version__,
                     "harfbuzz": hb.version_string(), "pathops": pathops.__version__,
                     "unicode": ud.unidata_version},
        "probe": {
            "codepoints": [code(LEFT), "base", "mark", code(RIGHT)],
            "script": "math", "direction": "ltr", "language": "und", "ssty": SIZES,
            "units_per_em": 1000, "area_decimal_places": PRECISION,
            "contact_when_any_area_exceeds": THRESHOLD,
            "bases": list(map(code, BASES)), "combining_classes": [220, 230],
            "mark_advance": 0,
        },
        "totals": Counter(), "circumflex_and_caron": Counter(),
        "cuts": {}, "marks": {},
    }
    marks, rows = None, []
    for cut in CUTS:
        filename = f"IntreccioMath{'' if cut == 'Body' else cut}-Regular.otf"
        before, after = Face(baseline / filename), Face(candidate / filename)
        if marks is None:
            marks = after.marks
        added = [cp for cp in marks if cp not in before.marks]
        order = before.order + [LETTERS[cp][1] for cp in added if cp in LETTERS]
        angles=[n for n in after.order[len(order):] if n.startswith(('uni20E7.low','uni20E7.high'))]
        if angles:
            assert len(angles)==20 and 'uni20E7' in before.order
            order.extend(angles)
        if not (len(BASES) == 101 and len(set(marks) - LETTERS.keys()) == 73
                and 0x20E7 in marks and len(marks) in (73, 75)
                and (not added or added == list(LETTERS))
                and sorted(before.marks + added) == marks == after.marks
                and before.upem == after.upem == 1000 and order == after.order):
            raise ValueError(f"Unexpected repertoire, glyph order or scale in {filename}")
        result = {
            "file": filename, "before_sha256": before.digest, "after_sha256": after.digest,
            "totals": Counter(), "ssty": {},
        }
        report["cuts"][cut] = result
        for size in SIZES:
            group = Counter()
            result["ssty"][str(size)] = group
            for base, mark in product(BASES, marks):
                counts, row = measure(before, after, cut, size, base, mark)
                group.update(counts)
                report["marks"].setdefault(code(mark), Counter()).update(counts)
                if mark in (0x0302, 0x030C):
                    report["circumflex_and_caron"].update(counts)
                if row:
                    rows.append(row)
            result["totals"].update(group)
        report["totals"].update(result["totals"])
        print(cut, dict(result["totals"]), flush=True)
    report["residuals_by_contact"] = Counter(r["contacts"] for r in rows)
    report["residuals_by_reason"] = Counter(r["reason"] for r in rows)
    # The model is separate from the observed area counts above.
    width = [r for r in rows if r["reason"] == "width"]
    intersect = sum(r["model_max_area"] > THRESHOLD for r in width)
    fits = sum(min(r["model_left_gap"], r["model_right_gap"]) >= MIN_GAP for r in width)
    report["modeled_width_cases"] = {
        "tested": len(width), "still_intersects": intersect,
        "clear_but_below_box_reserve": len(width) - intersect - fits,
        "clears_with_box_reserve": fits,
        "clears_with_49_on_both_sides": sum(r["model_gap_at_49"] >= MIN_GAP for r in width),
    }
    if report["totals"]["runs"] != len(CUTS)*len(BASES)*len(marks)*len(SIZES) or len({r["case_id"] for r in rows}) != len(rows):
        raise ValueError("Incomplete matrix or duplicate case IDs")
    return report, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="Directory containing the starting OTFs")
    parser.add_argument("candidate", type=Path, help="Directory containing the integrated OTFs")
    parser.add_argument("--out", type=Path, default=Path.cwd(), help="Output directory")
    args = parser.parse_args()
    report, rows = audit(args.baseline, args.candidate)
    args.out.mkdir(parents=True, exist_ok=True)
    columns = ["case_id", "cut", "ssty", "base", "mark", "letter", "mark_name",
               "base_glyph", "mark_glyph", "advance", "before_dx", "before_dy",
               "after_dx", "after_dy", "contacts"]
    columns.extend(f"{stage}_{side}" for stage in ("before", "after") for side in SIDES)
    columns.extend(MODEL_FIELDS)
    with (args.out / "residuals.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    (args.out / "matrix.json").write_text(text + "\n", encoding="utf-8")
    print("Total", dict(report["totals"]), flush=True)
    if report["totals"]["introduced"] or report["totals"]["repositioned_with_contact"]:
        raise SystemExit("One or more new or repositioned contacts need inspection")


if __name__ == "__main__":
    main()

"""Trace real HarfBuzz lookups and the source stages behind the final fit."""
import argparse
from io import BytesIO
from pathlib import Path
import re
import sys

from fontTools.ttLib import TTFont
import uharfbuzz as hb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from compiler import read
from fit import install
from optical import body, HERE
from sources import style
from spacing import resolve


def match(table, names, i):
    """Decode context calls in the text kern feature, after lookup filtering."""
    if table.Format == 2:
        if names[i] not in table.Coverage.glyphs or i + 2 >= len(names):
            return
        group = table.InputClassDef.classDefs.get(names[i], 0)
        ahead = [table.LookAheadClassDef.classDefs.get(g, 0) for g in names[i+1:i+3]]
        for rule in table.ChainPosClassSet[group].ChainPosClassRule:
            if rule.LookAhead == ahead:
                return rule.PosLookupRecord
    elif table.Format == 1:
        if names[i] in table.Coverage.glyphs and i+2 < len(names):
            group = table.Coverage.glyphs.index(names[i])
            for rule in table.ChainPosRuleSet[group].ChainPosRule:
                if rule.LookAhead == names[i+1:i+3]:
                    return rule.PosLookupRecord
    else:
        start = i - len(table.BacktrackCoverage)
        tests = [*reversed(table.BacktrackCoverage), *table.InputCoverage, *table.LookAheadCoverage]
        if 0 <= start and start + len(tests) <= len(names):
            if all(names[start+j] in cov.glyphs for j, cov in enumerate(tests)):
                return table.PosLookupRecord


def inherited(master, pairs, indices):
    """Show the editable (pre-packing) subtable key and class coordinates."""
    sparse = read(master, "exceptions") if (master / "exceptions.json").exists() else {}
    classes = read(master, "classes")
    keys = sorted(sparse.keys() | classes.keys(), key=lambda k: tuple(map(int, k.split("."))))
    for a, b in pairs:
        seen = set()
        for key in keys:
            index = int(key.split(".")[0])
            if index not in indices or index in seen or (a, b) not in indices[index]:
                continue
            if key in sparse:
                value = sparse[key].get(a, {}).get(b)
                if value is None:
                    continue
                label = "exceptions.json#" + key
            else:
                spec = classes[key]
                if a not in spec["coverage"]:
                    continue
                i, j = (next((n for n, row in enumerate(spec[k]) if g in row), 0)
                        for k, g in (("left", a), ("right", b)))
                value = spec["values"][i][j]
                label = f"classes.json#{key}[{i},{j}]"
            seen.add(index)
            print(f"  {a}/{b} {label} {value:+d}")


def source(font, names, active, marks):
    face = font["name"].getDebugName(6)
    cut, st = style(face)
    master, layer = body(st), HERE / "masters" / cut / st
    lookups = font["GPOS"].table.LookupList.Lookup
    indices = {}
    for index in active:
        lookup = lookups[index]
        filtered = [a for a in names if not (lookup.LookupFlag & 8 and a in marks)]
        indices[index] = list(zip(filtered, filtered[1:]))
    pairs = sorted({pair for row in indices.values() for pair in row})
    print("Source", master.relative_to(HERE.parent), "cut", cut)
    inherited(master, pairs, indices)
    if len(lookups)-1 not in indices:
        return
    last = dict.fromkeys(indices[len(lookups)-1], 0)
    def observe(label, rows):
        for a, b in last:
            value = rows.get(a, {}).get(b, 0)
            delta = value - last[a,b]
            if delta:
                print(f"  {a}/{b} {label} {delta:+d} -> {value:+d}")
                last[a,b] = value
    if cut != "Body":
        observe("spacing.json", resolve(master, selected={a for a, _ in last}))
    rows = resolve(master, layer)
    observe("spacing.json" if cut == "Body" else f"{cut}/{st}/kerning.json", rows)
    install(font, rows, compiled=True, observe=observe)


def trace(path, text, features, lang, script):
    tt = TTFont(path, lazy=True)
    raw = path.read_bytes()
    if tt.flavor:
        tt.flavor = None
        stream = BytesIO()
        tt.save(stream)
        raw = stream.getvalue()
    live = hb.Font(hb.Face(raw))
    b = hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    b.language = lang
    if script:
        b.script = script
    print(path.name, repr(text), b.script, b.language, features, "units/em", live.face.upem)
    order = tt.getGlyphOrder()
    marks = {g for g, v in tt["GDEF"].table.GlyphClassDef.classDefs.items()
             if v == 3} if "GDEF" in tt else set()
    active = []
    names, previous, table = [], (), None

    def positions():
        return [(p.x_advance, p.y_advance, p.x_offset, p.y_offset) for p in b.glyph_positions or []]

    def message(msg):
        nonlocal previous, table, names
        if msg.startswith("start table "):
            table = msg.split()[2]
            print(msg)
            if table == "GPOS":
                names = [order[g.codepoint] for g in b.glyph_infos]
                print("  Nominal hmtx", [(g, tt["hmtx"][g][0]) for g in names])
        event = re.match(r"(start|end) lookup (\d+) feature '([^']+)'", msg)
        if not event or table not in ("GPOS", "GSUB"):
            return True
        edge, number, feature = event.groups()
        index = int(number)
        lookup = tt[table].table.LookupList.Lookup[index]
        state = positions() if table == "GPOS" else [order[g.codepoint] for g in b.glyph_infos]
        if edge == "start":
            previous = state
            return True
        tabs = [getattr(st, "ExtSubTable", st) for st in lookup.SubTable]
        kind = type(tabs[0]).__name__
        print(f"  {index} {feature} {kind} flags={lookup.LookupFlag:#x}", end="")
        if table == "GSUB":
            if previous != state:
                print(" ", previous, "->", state, end="")
        else:
            for j, (a, z) in enumerate(zip(previous, state)):
                if a != z:
                    delta = tuple(v-u for u, v in zip(a, z))
                    print(f"  {names[j]}[{j}] {delta}", end="")
            if feature == "kern":
                active.append(index)
                if kind == "ChainContextPos":
                    filtered = [g for g in names if not (lookup.LookupFlag & 8 and g in marks)]
                    for i, g in enumerate(filtered):
                        for sub in tabs:
                            links = match(sub, filtered, i)
                            if links:
                                label = ("mark-kerning.json" if sub.Format < 3 else
                                         "punctuation.json" if sub.BacktrackCoverage else "fit.mark_relief")
                                for link in links:
                                    print(f"  {g} -> {link.LookupListIndex} ({label})", end="")
                                break
                elif index == len(tt[table].table.LookupList.Lookup)-2:
                    print("  Clearance.json", end="")
        print()
        return True

    b.set_message_func(message)
    hb.shape(live, b, features)
    print("Final gid/name, cluster, x/y advance, x/y offset")
    for g, pos in zip(b.glyph_infos, positions()):
        print(f"  {g.codepoint}/{order[g.codepoint]} {g.cluster}", *pos)
    if active:
        source(tt, names, active, marks)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("font", type=Path)
    p.add_argument("text", nargs="+")
    p.add_argument("--lang", default="en")
    p.add_argument("--script")
    p.add_argument("--features", default="", help="smcp=1,liga=0")
    args = p.parse_args()
    flags = {k: int(v) for k,v in (s.split("=") for s in args.features.split(",") if s)}
    for line in args.text:
        trace(args.font, line, flags, args.lang, args.script)

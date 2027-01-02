"""Compare two same-version builds, independent of the source and packer.

python tests/layout_equivalence.py old new
Uses OpenType first-match semantics within each lookup. No-match is not zero.
"""
from array import array
from collections import Counter, defaultdict
from pathlib import Path
import sys

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot


def contents(lookup):
    return [getattr(w, "ExtSubTable", w) for w in lookup.SubTable]


def pair_rows(subtables, ids, counts):
    """One complete second-glyph vector per covered first, including class 0."""
    # A 32-bit sentinel outside int16 distinguishes explicit zero from a miss.
    miss = 65536
    empty = array("i", [miss]) * len(ids)
    rows, complete = {}, set()
    for st in subtables:
        assert isinstance(st, ot.PairPos) and (st.ValueFormat1, st.ValueFormat2) == (4, 0)
        coverage = st.Coverage.glyphs
        assert [ids[g] for g in coverage] == sorted({ids[g] for g in coverage})
        if st.Format == 1:
            for left, group in zip(coverage, st.PairSet, strict=True):
                row = rows.setdefault(left, empty[:])
                last = -1
                for item in group.PairValueRecord:
                    j = ids[item.SecondGlyph]
                    assert last < j
                    last = j
                    if row[j] == miss:
                        row[j] = item.Value1.XAdvance
                        counts["explicit"] += 1
                        counts["zero"] += row[j] == 0
                    else:
                        counts["unreachable"] += 1
        else:
            assert st.Format == 2
            vectors = {}
            for left in coverage:
                if left in complete:
                    counts["unreachable"] += len(ids)
                    continue
                k = st.ClassDef1.classDefs.get(left, 0)
                if k not in vectors:
                    vals = [cell.Value1.XAdvance for cell in st.Class1Record[k].Class2Record]
                    v = array("i", [vals[0]]) * len(ids)
                    for name, j in st.ClassDef2.classDefs.items():
                        v[ids[name]] = vals[j]
                    vectors[k] = v
                vec = vectors[k]
                if left in rows:
                    # Earlier explicit hits take precedence, even at zero.
                    prev = rows[left]
                    for i, x in enumerate(prev):
                        if x == miss:
                            prev[i] = vec[i]
                        else:
                            counts["equal_overrides" if x == vec[i] else "overrides"] += 1
                else:
                    rows[left] = vec
                complete.add(left)
    return rows


def calls(subtables):
    """Expand the actual tables, including both lookahead positions."""
    out = {}
    for st in subtables:
        assert st.Format in (1, 2)
        if st.Format == 2:
            members = defaultdict(list)
            for g, index in st.LookAheadClassDef.classDefs.items():
                members[index].append(g)
        for i, a in enumerate(st.Coverage.glyphs):
            if st.Format == 1:
                rules = st.ChainPosRuleSet[i].ChainPosRule
            else:
                slot = st.InputClassDef.classDefs.get(a, 0)
                rules = st.ChainPosClassSet[slot].ChainPosClassRule
            for r in rules:
                assert not r.Backtrack and not r.Input and r.InputGlyphCount == 1
                b, c = r.LookAhead
                ref, = r.PosLookupRecord
                assert ref.SequenceIndex == 0
                if st.Format == 2:
                    assert b and c and members[b] and members[c]
                for second in ([b] if st.Format == 1 else members[b]):
                    for third in ([c] if st.Format == 1 else members[c]):
                        key = (a, second, third)
                        assert key not in out, ("Duplicate context", key)
                        out[key] = ref.LookupListIndex
    return out


def layout(old, new):
    ids = old.getReverseGlyphMap()
    assert ids == new.getReverseGlyphMap()
    t, u = (f["GPOS"].table for f in (old, new))
    assert t.Version == u.Version == 0x10000
    assert t.ScriptList == u.ScriptList and t.FeatureList == u.FeatureList
    stats = Counter()
    for i, (l, m) in enumerate(zip(t.LookupList.Lookup, u.LookupList.Lookup, strict=True)):
        assert l.LookupFlag == m.LookupFlag
        assert getattr(l, "MarkFilteringSet", None) == getattr(m, "MarkFilteringSet", None)
        a, b = contents(l), contents(m)
        assert type(a[0]) == type(b[0])
        if isinstance(a[0], ot.PairPos):
            before, after = Counter(), Counter()
            x, y = pair_rows(a, ids, before), pair_rows(b, ids, after)
            assert x.keys() == y.keys(), (i, x.keys() ^ y.keys())
            for left, row in x.items():
                if row != y[left]:
                    j = next(k for k, value in enumerate(row) if value != y[left][k])
                    raise AssertionError((i, left, old.getGlyphName(j), row[j], y[left][j]))
            assert not after["unreachable"], ("Shadowed explicit pair or matrix row", i)
            assert not after["equal_overrides"], ("Redundant pair override", i)
            for prefix, counts in (("before_", before), ("after_", after)):
                stats.update({prefix + k: v for k, v in counts.items()})
            stats["domains"] += len(ids) ** 2
            stats["covered"] += len(x) * len(ids)
            stats["pair_lookups"] += 1
        elif isinstance(a[0], ot.ChainContextPos) and a[0].Format in (1, 2):
            original, candidate = calls(a), calls(b)
            assert original == candidate, (i, next(iter(original.items() ^ candidate.items())))
            stats["triples"] += len(original)
        else:
            assert a == b, ("Changed lookup", i)
    return stats


def compare(old, new, name):
    def font(folder, web=False):
        path = folder / ("web/" + name + ".woff2" if web else "otf/" + name + ".otf")
        return TTFont(path, checkChecksums=2, lazy=False)
    a, b = font(old), font(new)
    assert set(a.reader.keys()) == set(b.reader.keys())
    for tag in a.reader.keys():
        if tag != "GPOS":
            x, y = a.reader[tag], b.reader[tag]
            if tag == "head":
                x, y = x[:8] + x[12:], y[:8] + y[12:]
            assert x == y, (name, tag)
    if "Math" not in name:
        for folder, f in ((old, a), (new, b)):
            w = font(folder, True)
            assert set(f.reader.keys()) == set(w.reader.keys())
            for tag in f.reader.keys():
                if tag != "head":
                    assert f.reader[tag] == w.reader[tag], (name, tag)
            h = w.reader["head"]
            # WOFF2 sets head.flags bit 11 when reconstructing the font.
            desktop = bytearray(f.reader["head"])
            desktop[16] |= 8
            assert h[:8] + h[12:] == desktop[:8] + desktop[12:]
    return layout(a, b)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run with assertions enabled")
    old, new = map(Path, sys.argv[1:3])
    names = sorted(p.stem for p in (old / "otf").glob("*.otf"))
    if len(sys.argv) == 3:
        assert len(names) == 20 and names == sorted(p.stem for p in (new / "otf").glob("*.otf"))
    total = Counter()
    for name in sys.argv[3:] or names:
        stats = compare(old, new, name)
        print(name, dict(stats), flush=True)
        total.update(stats)
    print("TOTAL", dict(total))

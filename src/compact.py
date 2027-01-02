"""Lossless kerning storage. Preserve lookup order and precedence."""

from collections import defaultdict
from fontTools.otlLib.builder import buildValue
from fontTools.ttLib.tables import otTables as ot


def bitset(ids):
    return sum(1 << n for n in ids)


def ordered_rows(adjustments, ids):
    """Group identical left rows, then put rows with similar support together."""
    grouped = defaultdict(list)
    for left, row in adjustments.items():
        key = tuple(sorted((ids[b], v) for b, v in row.items() if v))
        if key:
            grouped[key].append(ids[left])
    rows = []
    for key, left in grouped.items():
        values = dict(key)
        mask = bitset(values)
        starts = bitset(i for i, v in key if values.get(i - 1) != v)
        ends = (mask << 1) & ~mask
        rows.append((key, tuple(sorted(left)), mask, starts | ends))
    # Break ties by glyph ID. A nearest-neighbour walk uses integer bitsets
    # for the support and the locations at which a new class run begins.
    rows.sort(key=lambda r: (-len(r[0]), r[1]))
    remaining = {i: (r[2], r[3]) for i, r in enumerate(rows)}
    order = []
    i = 0
    while remaining:
        mask, changes = remaining.pop(i)
        order.append(rows[i])
        if remaining:
            i = min(
                remaining,
                key=lambda j: (mask ^ remaining[j][0]).bit_count()
                + (changes ^ remaining[j][1]).bit_count(),
            )
    return order


def partitions(rows, size):
    """Minimize estimated byte cost along the row order. No rounding or thresholds on values."""
    best = [0] + [float("inf")] * len(rows)
    prev = [None] * len(best)
    for i in range(len(rows)):
        # A shared explicit PairSet costs two bytes for the count and
        # four per record. Budget coverage and offsets per left glyph.
        values, names, _, _ = rows[i]
        explicit = 2 + 4 * len(values) + 6 * len(names)
        if best[i] + explicit < best[i + 1]:
            best[i + 1], prev[i + 1] = best[i] + explicit, -1
        # Incrementally refine columns by their new row value. Entries
        # absent from this row keep their old class, possibly class zero.
        group = [0] * size
        counts = [size]
        columns = 1
        mask = changes = nleft = 0
        for j in range(i, min(len(rows), i + 48)):
            values, names, support, boundaries = rows[j]
            refined = {}
            for glyph, delta in values:
                old = group[glyph]
                key = old, delta
                new = refined.get(key)
                if new is None:
                    new = refined[key] = len(counts)
                    counts.append(0)
                    columns += 1
                group[glyph] = new
                counts[new] += 1
                counts[old] -= 1
                if old and not counts[old]:
                    columns -= 1
            nleft += len(names)
            mask |= support
            changes |= boundaries
            # Either contiguous ClassDef1 format or ranges in format 2.
            span = mask.bit_length() - (mask & -mask).bit_length() + 1
            right = min(6 + 2 * span, 4 + 6 * (changes & mask).bit_count())
            cost = 38 + 8 * nleft + right + 2 * columns * (j + 1 - i)
            if cost > 60000:
                break
            if best[i] + cost < best[j + 1]:
                best[j + 1], prev[j + 1] = best[i] + cost, i
    result, singles = [], []
    j = len(rows)
    while j:
        i = prev[j]
        if i is None:
            raise ValueError("A single kerning row exceeds the subtable budget")
        if i == -1:
            singles.append(rows[j - 1])
            j -= 1
        else:
            result.append(rows[i:j])
            j = i
    return singles[::-1], result[::-1]


def class_pairs(sub, source):
    """Class zero includes unlisted glyphs. Coverage limits the left side."""
    sub.Coverage.glyphs = source["coverage"]
    for attr, key in (("ClassDef1", "left"), ("ClassDef2", "right")):
        classes = {}
        for idx, members in enumerate(source[key]):
            for name in members:
                if name in classes:
                    raise ValueError(f"{name}: duplicate {key} kerning class")
                classes[name] = idx
        setattr(sub, attr, ot.ClassDef())
        getattr(sub, attr).classDefs = classes
    sub.Class1Count = len(source["left"])
    sub.Class2Count = len(source["right"])
    if len(source["values"]) != sub.Class1Count:
        raise ValueError("Horizontal kerning matrix has the wrong number of rows")
    cells = {}
    sub.Class1Record = []
    for row in source["values"]:
        if len(row) != sub.Class2Count:
            raise ValueError(
                "Horizontal kerning matrix has the wrong number of columns"
            )
        first = ot.Class1Record()
        first.Class2Record = []
        for advance in row:
            if advance not in cells:
                cell = cells[advance] = ot.Class2Record()
                cell.Value1, cell.Value2 = buildValue({"XAdvance": advance}), None
            first.Class2Record.append(cells[advance])
        sub.Class1Record.append(first)


def explicit_tables(rows, glyphs, ids):
    """Split between first glyphs, keeping all their exceptions together."""
    from fontTools.otlLib.builder import buildPairPosGlyphs

    pairs = {}
    for a in sorted(rows):
        if len(pairs) + len(rows[a]) > 10000:
            yield from buildPairPosGlyphs(pairs, ids)
            pairs = {}
        for b, value in rows[a].items():
            pairs[glyphs[a], glyphs[b]] = (buildValue({"XAdvance": value}), None)
    if pairs:
        yield from buildPairPosGlyphs(pairs, ids)


def columns(block, exceptions):
    """Merge nearby columns only with exact, higher-priority overrides."""
    n = len(block)
    values = defaultdict(lambda: [0] * n)
    for i, (row, *_) in enumerate(block):
        for g, v in row:
            values[g][i] = v
    groups = defaultdict(list)
    for g, column in values.items():
        groups[tuple(column)].append(g)

    # A distinct bit per (row, value). XOR counts each changed cell twice.
    codes = {}
    zero = (0,) * n
    retained = {}
    result = defaultdict(list)
    for col, rights in [(zero, [])] + sorted(groups.items(), key=lambda item: -len(item[1])):
        mask = bitset(codes.setdefault(key, len(codes)) for key in enumerate(col))
        base = col
        if n > 3 * len(rights) and retained:
            distance, key = min(((mask ^ k).bit_count(), k) for k in retained)
            # One column costs 2n bytes. Budget six per exception (four
            # for the pair plus a share of the PairSet and coverage).
            if 3 * distance * len(rights) < 2 * n:
                base = retained[key]
        if base == col:
            retained[mask] = col
        else:
            for i, (actual, default) in enumerate(zip(col, base)):
                if actual != default:
                    for a in block[i][1]:
                        for b in rights:
                            exceptions[a][b] = actual  # zero also overrides
        result[base].extend(rights)
    # Unclassified seconds automatically select zero, including the tail
    # represented entirely by exceptions. Similar columns compress together.
    result[zero] = []
    return [zero] + sorted(result.keys() - {zero}), result


def optical_tables(adjustments, ids, prefix=()):
    """Disjoint left domains. A sparse row still gets a class-zero fallback."""
    glyphs = sorted(ids, key=ids.__getitem__)
    singles, blocks = partitions(ordered_rows(adjustments, ids), len(ids))
    explicit = defaultdict(dict)
    matrices = []
    for block in blocks:
        order, groups = columns(block, explicit)
        left = [[glyphs[g] for g in names] for _, names, _, _ in block]
        right = [[glyphs[g] for g in groups[col]] for col in order]
        table = ot.PairPos()
        table.Format, table.ValueFormat1, table.ValueFormat2 = 2, 4, 0
        table.Coverage = ot.Coverage()
        coverage = sorted((a for row in left for a in row), key=ids.get)
        left[0] = []  # Coverage supplies implicit class zero.
        class_pairs(table, dict(coverage=coverage, left=left, right=right,
                                values=list(zip(*order))))
        matrices.append(table)
    # No two matrices can claim the same first glyph. Hit common Latin
    # letters early without changing the order of any overlapping matches.
    matrices.sort(key=lambda t: -sum(len(a) == 1 and a.isalpha() for a in t.Coverage.glyphs))
    if singles:
        for values, names, _, _ in singles:
            for a in names:
                explicit[a] = dict(values)
        coverage = [glyphs[g] for g in sorted(g for _, names, _, _ in singles for g in names)]
        fallback = ot.PairPos()
        fallback.Format, fallback.ValueFormat1, fallback.ValueFormat2 = 2, 4, 0
        fallback.Coverage = ot.Coverage()
        class_pairs(fallback, dict(coverage=coverage, left=[[]], right=[[]], values=[[0]]))
        matrices.append(fallback)
    if prefix:
        # Resolve authored exceptions against the actual stored fallback.
        # Never emit a generated pair hidden behind an earlier explicit hit.
        fallback = {a: t for t in matrices for a in t.Coverage.glyphs}
        seen = set()
        for t in prefix:
            for a, pairs in zip(t.Coverage.glyphs, t.PairSet, strict=True):
                base = fallback.get(a)
                for r in pairs.PairValueRecord:
                    b, value = r.SecondGlyph, r.Value1.XAdvance
                    if (a, b) in seen:
                        raise ValueError(f"Shadowed pair {a} {b}")
                    seen.add((a, b))
                    if base is not None:
                        row = base.Class1Record[base.ClassDef1.classDefs.get(a, 0)]
                        cell = row.Class2Record[base.ClassDef2.classDefs.get(b, 0)]
                        if cell.Value1.XAdvance == value:
                            explicit[ids[a]].pop(ids[b], None)
                            continue
                    explicit[ids[a]][ids[b]] = value
    return [*explicit_tables(explicit, glyphs, ids), *matrices]


def pack_class_tail(lookup, ids):
    """Keep explicit exceptions first. Repartition only disjoint class rows."""
    from fontTools.otlLib.builder import buildLookup

    tables = [getattr(w, "ExtSubTable", w) for w in lookup.SubTable]
    if len(tables) < 3 or not all(isinstance(t, ot.PairPos) for t in tables):
        return
    first = next((i for i, t in enumerate(tables) if t.Format == 2), len(tables))
    if len(tables) - first < 2:
        return
    adjustments = {}
    for t in tables[first:]:
        if t.Format != 2 or t.ValueFormat1 != 4 or t.ValueFormat2:
            return
        for a in t.Coverage.glyphs:
            row = t.Class1Record[t.ClassDef1.classDefs.get(a, 0)].Class2Record
            if a in adjustments or row[0].Value1.XAdvance:
                return
            values = {
                b: row[j].Value1.XAdvance
                for b, j in t.ClassDef2.classDefs.items()
                if row[j].Value1.XAdvance
            }
            if not values:
                return
            adjustments[a] = values
    if any(t.ValueFormat1 != 4 or t.ValueFormat2 for t in tables[:first]):
        return
    packed = optical_tables(adjustments, ids, tables[:first])
    replacement = buildLookup(packed, table="GPOS", extension=lookup.LookupType == 9)
    lookup.SubTable = replacement.SubTable
    lookup.SubTableCount = len(lookup.SubTable)


def context_order(rules):
    """Place shared lookahead records in the same 16-bit offset domain."""
    codes, masks = {}, {}
    for name, items in rules.items():
        masks[name] = bitset(
            codes.setdefault(tuple(rule), len(codes)) for rule in items
        )
    if not masks:
        return
    key = max(masks, key=lambda n: masks[n].bit_count())
    while masks:
        mask = masks.pop(key)
        yield key
        if masks:
            key = min(masks, key=lambda n: (mask ^ masks[n]).bit_count())


def mark_tables(rules, references, ids, *, limit=3000):
    """Split on first glyphs only. Preserve every call and its input position."""
    block = {}
    count = 0
    for first in context_order(rules):
        row = rules[first]
        if not row or len({(b, c) for b, c, _ in row}) != len(row):
            raise ValueError(f"Empty or repeated mark context for {first}")
        # 18 bytes per rule including the rule offset. Reserve space for
        # coverage and class maps in the same 16-bit domain.
        if len(row) > 3000:
            raise ValueError(f"Mark row exceeds subtable budget for {first}")
        if block and count + len(row) > limit:
            yield mark_block(block, references, ids)
            block, count = {}, 0
        block[first] = row
        count += len(row)
    if block:
        yield mark_block(block, references, ids)


def mark_block(rules, references, ids):
    """Group only substitutable glyphs in both positions of the shared ClassDef."""
    from fontTools.otlLib.builder import buildCoverage

    roles = defaultdict(list)
    for a, row in rules.items():
        for b, c, value in row:
            roles[b].append((0, a, c, value))
            roles[c].append((1, a, b, value))
    classes, ahead = {}, {}
    for name in sorted(roles, key=ids.get):
        # Lookahead zero is the complement. It must never match.
        signature = tuple(sorted(roles[name]))
        ahead[name] = classes.setdefault(signature, len(classes) + 1)

    table = ot.ChainContextPos()
    table.Format = 2
    table.Coverage = buildCoverage(rules, ids)
    table.BacktrackClassDef = None
    table.InputClassDef, table.LookAheadClassDef = ot.ClassDef(), ot.ClassDef()
    table.LookAheadClassDef.classDefs = ahead
    groups, firsts = {}, {}
    for a in table.Coverage.glyphs:
        row = {(ahead[b], ahead[c], value) for b, c, value in rules[a]}
        # Coverage restricts the first glyph, so input class zero is usable.
        firsts[a] = groups.setdefault(tuple(sorted(row)), len(groups))
    table.InputClassDef.classDefs = {a: i for a, i in firsts.items() if i}
    table.ChainPosClassSet = []
    for row in groups:
        group = ot.ChainPosClassSet()
        group.ChainPosClassRule = []
        for b, c, value in row:
            rule = ot.ChainPosClassRule()
            rule.Input, rule.Backtrack, rule.LookAhead = [], [], [b, c]
            rule.InputGlyphCount, rule.BacktrackGlyphCount, rule.LookAheadGlyphCount = 1, 0, 2
            link = ot.PosLookupRecord()
            link.SequenceIndex, link.LookupListIndex = 0, references[value]
            rule.PosLookupRecord, rule.PosCount = [link], 1
            group.ChainPosClassRule.append(rule)
        group.ChainPosClassRuleCount = len(row)
        table.ChainPosClassSet.append(group)
    table.ChainPosClassSetCount = len(groups)
    return table

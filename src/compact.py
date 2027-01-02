"""Lossless kerning storage. Preserve lookup order and precedence."""

from collections import defaultdict
from fontTools.otlLib.builder import buildPairPosClassesSubtable, buildValue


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


def partitions(rows, size, *, sparse=False):
    """Minimize estimated byte cost along the row order. No rounding or thresholds on values."""
    best = [0] + [float("inf")] * len(rows)
    prev = [None] * len(best)
    for i in range(len(rows)):
        # A shared explicit PairSet costs two bytes for the count and
        # four per record. Budget coverage and offsets per left glyph.
        # The optional path is limited to the final text lookup.
        if sparse:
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
        for j in range(i, min(len(rows), i + 128)):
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


def sparse_rows(rows, glyphs, ids):
    """Keep explicit matches first, including a zero fallback per covered row."""
    from fontTools.otlLib.builder import buildCoverage, buildPairPosGlyphs
    from fontTools.ttLib.tables import otTables as ot

    if not rows:
        return []
    result, pairs, covered = [], {}, []
    for values, names, _, _ in rows:
        for left in names:
            # Keep complete rows together. Leave ample offset space for
            # Coverage, the PairSet offsets and the record counts.
            if len(pairs) + len(values) > 11000:
                result.extend(buildPairPosGlyphs(pairs, ids))
                pairs = {}
            a = glyphs[left]
            covered.append(a)
            for right, delta in values:
                pairs[a, glyphs[right]] = (buildValue({"XAdvance": delta}), None)
    result.extend(buildPairPosGlyphs(pairs, ids))

    # A class matrix matches every second glyph, even at zero. Restore
    # this behaviour for all omitted cells with a single 1 × 1 matrix.
    zero = ot.PairPos()
    zero.Format = 2
    zero.Coverage = buildCoverage(covered, ids)
    zero.ValueFormat1, zero.ValueFormat2 = 4, 0
    zero.ClassDef1, zero.ClassDef2 = ot.ClassDef(), ot.ClassDef()
    zero.ClassDef1.classDefs, zero.ClassDef2.classDefs = {}, {}
    zero.Class1Count = zero.Class2Count = 1
    row, cell = ot.Class1Record(), ot.Class2Record()
    cell.Value1, cell.Value2 = buildValue({"XAdvance": 0}), None
    row.Class2Record = [cell]
    zero.Class1Record = [row]
    return result + [zero]


def optical_tables(adjustments, ids, *, sparse=False):
    """Disjoint left coverage preserves all matches, including zero adjustments."""
    glyphs = sorted(ids, key=ids.__getitem__)
    singles, blocks = partitions(ordered_rows(adjustments, ids), len(ids), sparse=sparse)
    result = sparse_rows(singles, glyphs, ids)
    for block in blocks:
        columns = defaultdict(list)
        for i, (values, _, _, _) in enumerate(block):
            for g, v in values:
                columns[g].append((i, v))
        groups = defaultdict(list)
        for g, column in columns.items():
            groups[tuple(column)].append(glyphs[g])
        lefts = [tuple(glyphs[g] for g in names) for _, names, _, _ in block]
        pairs = {}
        for column, group in groups.items():
            right = tuple(group)
            for i, v in column:
                pairs[lefts[i], right] = (buildValue({"XAdvance": v}), None)
        result.append(buildPairPosClassesSubtable(pairs, ids))
    return result


def pack_class_tail(lookup, ids):
    """Keep explicit exceptions first. Repartition only disjoint class rows."""
    from fontTools.otlLib.builder import buildLookup
    from fontTools.ttLib.tables import otTables as ot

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
    packed = tables[:first] + optical_tables(adjustments, ids)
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

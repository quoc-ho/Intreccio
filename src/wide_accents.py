"""Allow a single overwide accent to retain its axis in plain Math text.

The ink of a qualifying neighbour leaves 49 units even after pair fitting.
Borrow up to 37 at each side. Add any remaining shortage to the base run
and carry the base and its attached mark over by the left shortage.
"""
from collections import defaultdict
from fontTools.otlLib.builder import (
    buildAnchor, buildCoverage, buildLookup, buildMarkBasePosSubtable,
    buildSinglePosSubtable, buildValue,
)
from fontTools.ttLib.tables import otTables as ot


def layouts(font, boxes, axes, letters, above, below, left, right, combining, first, plan):
    ids = font.getReverseGlyphMap()
    metrics = font['hmtx'].metrics
    fits = defaultdict(dict)
    anchors = []
    for top, marks in ((True, above), (False, below)):
        # Keep spacing variants out of the raw zero-advance fallback.
        available = {m for m in marks if metrics[m][0] == 0}
        record = {m: (0, buildAnchor(axes.get(m, 0), boxes[m][1 if top else 3]))
                  for m in available}
        base = {}
        for g in sorted(letters):
            l, b, r, t = boxes[g]
            center = round((l+r)/2)
            x = axes.get(g, center) if top else center
            width = metrics[g][0]
            broad = min(x, width-x) + 37
            for m, (_, mark) in record.items():
                a, _, c, _ = boxes[m]
                axis = mark.XCoordinate
                if max(axis-a, c-axis) <= broad:
                    continue
                # Different side projections often permit a one-sided fit.
                # The old radius check is deliberately symmetric. A zero
                # deficit on both sides requires only attachment here.
                start = max(0, axis-a-x-37)
                end = max(0, x+c-axis-width-37)
                fits[m][g] = start, end
                base[g] = {0: buildAnchor(x, t+53 if top else b-56)}
        if base:
            anchors.append(buildMarkBasePosSubtable(
                {m: record[m] for m in available if m in fits}, base, ids))
    special = defaultdict(dict)
    for g, (m, dx, dy) in plan.items():
        if (g not in boxes or m not in combining or m in above or m in below
                or metrics[m][0] or g in special[m]):
            raise ValueError('Invalid special accent seat for '+g+' '+m)
        a, _, c, _ = boxes[m]
        start = max(0, -a-dx-37)
        end = max(0, c+dx-metrics[g][0]-37)
        fits[m][g] = start, end
        special[m][g] = {0: buildAnchor(dx, dy)}
    for m, seats in sorted(special.items()):
        anchors.append(buildMarkBasePosSubtable(
            {m: (0, buildAnchor(0, 0))}, seats, ids))
    if not anchors:
        return []
    lookups = [buildLookup(anchors, table='GPOS', extension=True)]
    # Group marks sharing identical projections. This also groups the
    # lower single and double lines when their bearings agree.
    groups = defaultdict(set)
    for m, values in fits.items():
        groups[tuple(sorted(values.items()))].add(m)
    rules = []
    def context(bases, marks, tail, steps):
        rule = ot.ChainContextPos()
        rule.Format = 3
        rule.BacktrackCoverage = [buildCoverage(left, ids)]
        rule.InputCoverage = [buildCoverage(bases, ids), buildCoverage(marks, ids)]
        rule.LookAheadCoverage = [buildCoverage(s, ids) for s in tail]
        rule.BacktrackGlyphCount = 1
        rule.InputGlyphCount = 2
        rule.LookAheadGlyphCount = len(tail)
        rule.PosLookupRecord = []
        for seq, idx in steps:
            rec = ot.PosLookupRecord()
            rec.SequenceIndex = seq
            rec.LookupListIndex = idx
            rule.PosLookupRecord.append(rec)
        rule.PosCount = len(rule.PosLookupRecord)
        rules.append(rule)
    # A mark on the next letter can itself overhang into this gap.
    context(set().union(*fits.values()), set(fits), (right, combining), ())
    for data, marks in sorted(groups.items()):
        values = {g: buildValue({'XPlacement': start, 'XAdvance': start+end})
                  for g, (start, end) in data}
        steps = []
        if any(start+end for _, (start, end) in data):
            steps.append((0, first+len(lookups)))
            lookups.append(buildLookup([buildSinglePosSubtable(values, ids)],
                                       table='GPOS', extension=True))
        steps.append((1, first))
        context(values.keys(), marks, (right,), steps)
    lookups.append(buildLookup(rules, table='GPOS', extension=True))
    return lookups


def check(lookups, start, branch):
    """Check private positioning and the two-glyph context before removal."""
    mark = lookups[start]
    assert mark.LookupFlag == 0 and all(s.ExtensionLookupType == 4 for s in mark.SubTable)
    rules = [s.ExtSubTable for s in lookups[branch].SubTable]
    assert all(isinstance(s, ot.ChainContextPos) and s.Format == 3
               and s.BacktrackGlyphCount == 1 and s.InputGlyphCount == 2 for s in rules)
    assert rules[0].LookAheadGlyphCount == 2 and rules[0].PosCount == 0
    index = start + 1
    for rule in rules[1:]:
        assert rule.LookAheadGlyphCount == 1 and rule.PosCount in (1, 2)
        if rule.PosCount == 2:
            rec = rule.PosLookupRecord[0]
            assert (rec.SequenceIndex, rec.LookupListIndex) == (0, index)
            sub, = lookups[index].SubTable
            assert sub.ExtensionLookupType == 1 and sub.ExtSubTable.ValueFormat == 5
            assert sub.ExtSubTable.Coverage.glyphs == rule.InputCoverage[0].glyphs
            index += 1
        rec = rule.PosLookupRecord[-1]
        assert (rec.SequenceIndex, rec.LookupListIndex) == (1, start)
    assert index == branch

"""Single combining accents on alphabetic bases in ordinary Math text.

Use MATH's own top axis when one exists. Keep the text fallback separate
from the layout engine's choice of variant, stretch, and stacked accents.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import floor, ceil
import unicodedata as ud

from fontTools.otlLib.builder import buildAnchor, buildCoverage, buildLookup, buildMarkBasePosSubtable
from fontTools.ttLib.tables import otTables as ot

SCRIPTS = ('DFLT', 'grek', 'latn', 'math')


def extents(glyphs, paths):
    from family import bounds

    @lru_cache(None)
    def piece(key):
        return bounds([coords for op, coords in paths[key]])

    boxes = {}
    for g, (_, _, parts) in glyphs.items():
        if parts:
            rows = [tuple(n + shift for n, shift in zip(piece(k), (x,y,x,y)))
                    for k, x, y in parts]
            l,b,r,t = zip(*rows)
            boxes[g] = floor(min(l)), floor(min(b)), ceil(max(r)), ceil(max(t))
    return boxes


def targets(font):
    cmap = font.getBestCmap()
    advances = font['hmtx'].metrics
    def closure(group):
        old = set()
        while old != group:
            old = group.copy()
            for lookup in font['GSUB'].table.LookupList.Lookup:
                for st in lookup.SubTable:
                    st = getattr(st, 'ExtSubTable', st)
                    for a, b in getattr(st, 'mapping', {}).items():
                        if a in group:
                            group.add(b)
                    for a, alts in getattr(st, 'alternates', {}).items():
                        if a in group:
                            group.update(alts)
        return group

    # Canonically composed bases can contain the first member of a stack.
    combining = closure({g for cp, g in cmap.items() if ud.category(chr(cp)).startswith('M')})
    blocked = combining | closure({g for cp, g in cmap.items() if len(ud.normalize('NFD', chr(cp))) > 1})
    bases = closure({g for cp, g in cmap.items() if chr(cp).isalpha()}) - blocked
    # The annuity sign has a long leg alongside the base. Lifting its
    # entire bounding box above the base would strand that leg in the air.
    marks = [closure({g for cp, g in cmap.items() if ud.combining(chr(cp)) == ccc
                      and cp != 0x20E7 and advances[g][0] == 0}) for ccc in (230, 220)]
    return bases, marks, combining


def margins(font, boxes):
    """Bound possible ink inside the two edges of each base's advance."""
    from clearance import read_pairs
    widths = font['hmtx'].metrics
    pairs = Counter()
    for lookup in font['GPOS'].table.LookupList.Lookup:
        for pair, k in read_pairs(lookup).items():
            if k < 0:
                pairs[pair] -= k

    def side(direction):
        before = direction == 0
        bearings = {g: widths[g][0]-r if before else l for g, (l,b,r,t) in boxes.items()}
        # Exclude overhangs and neighbours with many deep pair adjustments.
        # For every remaining pair, charge the full intrusion to the base.
        debt = [(p[direction], p[1-direction], k-bearings[p[direction]]) for p,k in pairs.items()]
        frequent = Counter(g for g, _, d in debt if d > 0)
        skip = {g for g, (w, _) in widths.items()
                if not w or bearings.get(g, w) < 8 or frequent[g] > 32}
        reserve = Counter()
        for g, base, d in debt:
            if g not in skip:
                reserve[base] = max(reserve[base], d)
        # An extra seat can borrow 37 units from either side when
        # even this neighbour's most negative pair leaves 49 clear.
        tight = skip | {g for g, (w, _) in widths.items() if bearings.get(g, w) < 49}
        tight.update(g for g, _, d in debt if d > -49)
        return skip, reserve, widths.keys()-tight
    return side(0), side(1)


def attach(font, boxes, axes, assembly_only=frozenset()):
    ids = font.getReverseGlyphMap()
    letters, (above, below), combining = targets(font)
    (before, left, open_left), (after, right, open_right) = margins(font, boxes)
    # Unencoded horizontal variants do not occur in the shaping buffer.
    for group in (before, after, open_left, open_right):
        group.difference_update(assembly_only)
    from annuity import install
    plan = install(font,boxes,letters,combining,open_left-before-combining,open_right-after-combining)
    before.update(combining | {'.notdef'})
    after.update(combining | {'.notdef'})
    tables, accepted = [], set()
    exceptions = defaultdict(set)
    from combining_letters import records
    raised = set(records(font['name'].getDebugName(6)))
    for marks in (above, below):
        top = marks is above
        seats = {}
        for g in marks:
            l,b,r,t = boxes[g]
            x = axes.get(g, 0)
            seats[g] = (max(x-l, r-x), buildAnchor(x, b if top else t))
        groups = defaultdict(dict)
        letter_seats = defaultdict(dict)
        for g in sorted(letters):
            l,b,r,t = boxes[g]
            center = round((l+r)/2)
            x = axes.get(g, center) if top else center
            y = t+53 if top else b-56
            limit = min(x-left[g], font['hmtx'][g][0]-x-right[g]) - 12
            broad = min(x, font['hmtx'][g][0]-x) + 37
            subset = tuple(sorted(m for m in marks if seats[m][0] <= broad))
            # A raised Latin letter has a body of its own. On asymmetric
            # bases, allow its optical centre to move by up to the 12-unit
            # reserve. The same open-neighbour rule still applies. Preserve
            # every mathematical accent's axis and the native MATH table.
            additional = False
            for m in sorted(raised & marks):
                radius = seats[m][0]
                if radius <= broad:
                    continue
                start = radius - 37
                end = font['hmtx'][g][0] - start
                seat = min(end, max(start, x))
                if start <= end and abs(seat - x) <= 12:
                    letter_seats[m][g] = {0: buildAnchor(seat, y)}
                    additional = True
            if additional or any(seats[m][0] > limit for m in subset):
                blocked = tuple(sorted(m for m in marks if seats[m][0] > limit))
                exceptions[blocked].add(g)
            if subset:
                groups[subset][g] = {0: buildAnchor(x, y)}
        for m, bases in sorted(letter_seats.items()):
            groups[(m,)].update(bases)
        for subset, bases in sorted(groups.items()):
            ms = {g: (0, seats[g][1]) for g in subset}
            tables.append(buildMarkBasePosSubtable(ms, bases, ids))
            accepted.update(bases)

    gp = font['GPOS'].table
    index = len(gp.LookupList.Lookup)-1  # keep optical spacing last

    from upright_s import neck_seats
    tables.insert(0,neck_seats(font))
    def context(back, ahead, mask=above|below|{'uni0327'}, apply=False):
        rule = ot.ChainContextPos()
        rule.Format = 3
        rule.BacktrackCoverage = [buildCoverage(s, ids) for s in back]
        rule.LookAheadCoverage = [buildCoverage(s, ids) for s in ahead]
        rule.InputCoverage = [buildCoverage(mask, ids)]
        rule.BacktrackGlyphCount = len(back)
        rule.LookAheadGlyphCount = len(ahead)
        rule.InputGlyphCount = 1
        rule.PosLookupRecord = []
        if apply:
            rec = ot.PosLookupRecord()
            rec.SequenceIndex = 0
            rec.LookupListIndex = index
            rule.PosLookupRecord.append(rec)
        rule.PosCount = len(rule.PosLookupRecord)
        return rule

    rules = [context([accepted, before], []), context([accepted], [after])]
    for blocked, group in sorted(exceptions.items()):
        # Only use the additional room when both neighbours are present.
        rules.append(context([group, open_left], [open_right], blocked, True))
        rules.append(context([group], [], blocked))
    rules.append(context([accepted], [], apply=True))
    new = [buildLookup(tables, table='GPOS', extension=True),
           buildLookup(rules, table='GPOS', extension=False)]
    from wide_accents import layouts
    wide = layouts(font, boxes, axes, letters, above-raised, below-raised,
                   open_left-before, open_right-after, combining, index+len(new), plan)
    new.extend(wide)
    overlay_start = index+len(new)
    from math_overlays import layouts as overlays
    new.extend(overlays(font,boxes,axes,letters,combining,before,after,left,right,overlay_start))
    gp.LookupList.Lookup[index:index] = new
    gp.LookupList.LookupCount += len(new)
    kern, = gp.FeatureList.FeatureRecord
    assert kern.FeatureTag == 'kern' and kern.Feature.LookupListIndex[-1] == index
    kern.Feature.LookupListIndex[-1] += len(new)
    rec = ot.FeatureRecord()
    rec.FeatureTag = 'mark'
    rec.Feature = ot.Feature()
    rec.Feature.FeatureParams = None
    rec.Feature.LookupListIndex = [index+1]
    if wide:
        rec.Feature.LookupListIndex.append(overlay_start-1)
    rec.Feature.LookupListIndex.append(index+len(new)-1)
    rec.Feature.LookupCount = len(rec.Feature.LookupListIndex)
    gp.FeatureList.FeatureRecord.append(rec)
    gp.FeatureList.FeatureCount += 1
    for r in gp.ScriptList.ScriptRecord:
        if r.ScriptTag in SCRIPTS:
            lang = r.Script.DefaultLangSys
            assert lang.FeatureIndex == [0]
            lang.FeatureIndex.append(1)
            lang.FeatureCount += 1


def remove_checked(tt):
    """Undo just these attachment lookups in a disposable comparison font."""
    gp = tt['GPOS'].table
    kern, mark = gp.FeatureList.FeatureRecord
    assert (kern.FeatureTag, mark.FeatureTag) == ('kern', 'mark')
    branch, *extra = mark.Feature.LookupListIndex
    tail = branch
    if len(extra)==2:
        from math_overlays import check
        check(tt,extra[0]+1,extra[1])
        tail=extra[1]
        from wide_accents import check
        check(gp.LookupList.Lookup,branch+1,extra[0])
    elif extra:
        from wide_accents import check
        tail, = extra
        check(gp.LookupList.Lookup, branch+1, tail)
    count = tail-branch+2
    start = branch-1
    base, chain = gp.LookupList.Lookup[start:branch+1]
    assert all(s.ExtensionLookupType == 4 for s in base.SubTable)
    rules = [getattr(s, 'ExtSubTable', s) for s in chain.SubTable]
    assert all(isinstance(s, ot.ChainContextPos) for s in rules)
    assert len(rules) > 3 and len(rules) % 2 == 1
    assert [(r.BacktrackGlyphCount, r.LookAheadGlyphCount, r.PosCount)
            for r in rules] == [(2,0,0), (1,1,0)] + [(2,1,1), (1,0,0)]*((len(rules)-3)//2) + [(1,0,1)]
    assert all(rec.LookupListIndex == start for r in rules for rec in r.PosLookupRecord)
    assert not set(range(start,tail+1)).intersection(kern.Feature.LookupListIndex)
    kern.Feature.LookupListIndex = [k-count if k > tail else k for k in kern.Feature.LookupListIndex]
    for r in gp.ScriptList.ScriptRecord:
        lang = r.Script.DefaultLangSys
        if r.ScriptTag in SCRIPTS:
            assert lang.FeatureIndex == [0, 1]
            lang.FeatureIndex.pop()
            lang.FeatureCount -= 1
        else:
            assert 1 not in lang.FeatureIndex
    gp.FeatureList.FeatureRecord.pop()
    gp.FeatureList.FeatureCount -= 1
    del gp.LookupList.Lookup[start:tail+1]
    gp.LookupList.LookupCount -= count

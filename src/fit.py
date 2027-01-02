"""Text pair adjustments and optical targets.

Targets are final adjustments. Named text groups carry signed deltas.
Resolve the unaltered base, exception and
punctuation lookups before fitting the last optical lookup. This also
keeps any deliberately different spacing around projecting accent marks.
"""
from collections import defaultdict
from unicodedata import normalize
from sources import load


def targets(face):
    return load('Fit.json')['targets'].get(face,{})


def relatives(font):
    cmap = font.getBestCmap()
    groups = defaultdict(set)
    for cp, glyph in cmap.items():
        if cp < 128:
            continue
        decomp = normalize('NFD',chr(cp))
        if len(decomp) > 1 and decomp[0].isascii() and decomp[0].isalpha():
            groups[decomp[0]].add(glyph)
    for master, names in load('Fit.json')['variants'].items():
        groups[master].update(set(names).intersection(font.getGlyphOrder()))
    return groups


def pair_value(lookups):
    # A zero in a matrix is a match. A missing glyph in a sparse pair
    # set leaves the following subtable eligible.
    blocks = []
    for lookup in lookups:
        tables = []
        for sub in lookup.SubTable:
            st = getattr(sub,'ExtSubTable',sub)
            if st.__class__.__name__ == 'PairPos':
                tables.append((st,{g:i for i,g in enumerate(st.Coverage.glyphs)}))
        if tables:
            blocks.append(tables)
    def value(left,right):
        adjustment = 0
        for tables in blocks:
            for st,ids in tables:
                if left not in ids:
                    continue
                if st.Format == 1:
                    pair = next((p for p in st.PairSet[ids[left]].PairValueRecord
                                 if p.SecondGlyph == right),None)
                    if pair is None:
                        continue
                else:
                    i = st.ClassDef1.classDefs.get(left,0)
                    j = st.ClassDef2.classDefs.get(right,0)
                    pair = st.Class1Record[i].Class2Record[j]
                adjustment += getattr(getattr(pair,'Value1',None),'XAdvance',0)
                break
        return adjustment
    return value


def text_deltas(face):
    """Disjoint facing profiles, resolved independently in each optical cut."""
    from sources import style
    cut, posture = style(face)
    if posture == 'Math':
        return
    plan = load('Fit.json')['textDeltas']
    groups, cuts = plan['groups'], plan['cuts']
    column = cuts.index(cut)
    seen = set()
    for key, values in plan['pairs'].items():
        if posture not in values:
            continue
        row = values[posture]
        if len(row) != len(cuts) or not all(isinstance(v, int) for v in row):
            raise ValueError(('Invalid text deltas', face, key))
        left, right = key.split()
        for a in groups.get(left, [left]):
            for b in groups.get(right, [right]):
                if (a, b) in seen:
                    raise ValueError(('Overlapping text profiles', face, a, b))
                seen.add((a, b))
                if row[column]:
                    yield a, b, row[column]


def mark_relief(face):
    """Keep a separate upper mark clear of the preceding T arm or f hook.

    Upright rows follow the tightened pairs. Italic rows address existing
    conflicts independently. A second amount replaces the first when
    intervening marks interrupt the master's three-glyph allowance.
    """
    from sources import style
    cut, posture = style(face)
    if posture == "Math":
        return
    plan = load("Fit.json")["textDeltas"]
    column = plan["cuts"].index(cut)
    italic = posture in ("Italic", "BoldItalic")
    tighter = {(a, b) for a, b, delta in text_deltas(face) if delta < 0}
    below = ["uni0323", "uni0326", "uni0327", "uni0328", "uni0330", "uni0332"]
    on_cap = ["uni%04X" % code for code in range(0x300, 0x30D)]
    on_cap += ["uni0310", "uni0312", "uni0315", "uni031A", "uni031B"] + below
    # A separately marked first glyph can suppress an inherited allowance,
    # even when the same mark after the second base does not. Keep the
    # paths disjoint. A two-accent stack must precede its shorter prefix.
    on_first = [([on_cap], []), ([on_cap], [below])]
    below_only = [([], [below])]
    interrupted_paths = on_first + below_only
    paths = {
        "direct": [([], [])],
        "onFirst": on_first,
        "belowOnly": below_only,
        "interrupted": interrupted_paths,
        "all": [([], [])] + interrupted_paths,
        "afterAcute": [([], [["uni0301"]]), ([on_cap], [["uni0301"]])],
    }
    # A mixed initial can tuck over the shoulder of a small capital.
    # Keep the former fit if a wide, independently positioned mark
    # occupies that space. Group only identical corrections, including
    # paths interrupted by a mark on the initial or below the second base.
    initials = plan["groups"]["initialT"]
    entries = defaultdict(list)
    for (left, right), value in (
        (key.split(), row[posture][column])
        for key, row in plan["pairs"].items() if posture in row
    ):
        if left == "initialT" and value < 0:
            entries[-value].extend(plan["groups"][right])
    wide = ["uni0304", "uni0305", "uni0310", "uni1DE6", "uni1DDD"]
    wide += ["uni20" + suffix for suffix in
             ("D0", "D1", "D6", "D7", "DB", "DC", "E1", "E7", "E9", "F0")]
    # A narrow i or l can put even a standard overline under the crossbar.
    # Use the stack itself as the condition. Do not open the plain pair.
    narrow = plan["groups"]["scNarrow"]
    short, long = plan["narrowMarks"][posture]
    accents = [m for m in on_cap if m not in below and m != "uni0305"]
    accents += ["uni1DDD", "uni1DE6"]
    for marks, amount in [(accents, short[column]), (["uni0305"], long[column])]:
        if amount:
            for lead, trail in paths["all"]:
                yield initials, lead + [narrow] + trail + [marks], amount

    # A raw mark may intercept the earlier W allowance. Keep the
    # established interrupted fit when tucking the h ascender.
    tuck = -plan["pairs"]["wideW hRise"].get(posture, [0] * 4)[column]
    if tuck:
        left, right = (plan["groups"][key] for key in ("wideW", "hRise"))
        marks = sorted(set(on_cap + wide))
        yield left, [marks, right], tuck
        yield left, [right, marks], tuck

    # The combining annuity sign descends next to the following letter.
    # Where it interrupts a new tuck, leave the original fit in force.
    # A four-dot accent above a diagonal can also reach the upper C.
    for key in ("openC lowVWY", "lowVWY openSmallC"):
        amount = -plan["pairs"][key].get(posture, [0] * 4)[column]
        if amount:
            left, right = (plan["groups"][name] for name in key.split())
            yield left, [["uni20E7"], right], amount
            yield left, [right, wide], amount

    for key in ("V fullA", "lowR lowY"):
        amount = -plan["pairs"][key].get(posture, [0] * 4)[column]
        if amount:
            left, right = key.split()
            yield plan["groups"].get(left, [left]), [["uni20E7"], plan["groups"][right]], amount

    for amount, small in entries.items():
        yield initials, [["uni20E7"], small], amount
        for lead, trail in paths["all"]:
            yield initials, lead + [small] + trail + [wide], amount

    posture_key = "Italic" if italic else "Upright"
    for group, path, right, kind, values in plan["stackedEntries"][posture_key]:
        if len(values) != len(plan["cuts"]) or min(values) < 0:
            raise ValueError(("Invalid stacked entry", face, group, kind))
        if values[column]:
            marks = plan["accentGroups"].get(kind, [kind])
            for lead, trail in paths[path]:
                yield plan["groups"][group], lead + [right] + trail + [marks], values[column]

    rows = plan["markRelief"]
    if italic:
        rows = [("Tarm", *row) for row in plan["italicRelief"]]
    seen = set()
    for group, following, kind, values, *other in rows:
        first = plan["groups"][group]
        marks = plan["accentGroups"].get(kind, [kind])
        if len(other) > 1 or any(len(row) != len(plan["cuts"]) or min(row) < 0
                                 for row in [values, *other]):
            raise ValueError(("Invalid mark relief", face, group, kind))
        interrupted = other[0] if other else values
        if not (values[column] or interrupted[column]):
            continue
        right = [b for b in following if italic or all((a, b) in tighter for a in first)]
        if not right:
            continue
        for a in first:
            for b in right:
                for mark in marks:
                    if (a, b, mark) in seen:
                        raise ValueError(("Repeated mark relief", face, a, b, mark))
                    seen.add((a, b, mark))
        if values[column]:
            yield first, [right, marks], values[column]
        if group != "Tarm" or not interrupted[column]:
            continue
        # A raw accent on T or a below mark on the second letter interrupts
        # the master's three-glyph rule. In that case the overline, macron,
        # tilde and dieresis over r need the full allowance here.
        layers = [(marks, interrupted[column])]
        if right == ["r"] and kind == "wideR":
            special = [(plan["accentGroups"].get(key, [key]), row[column])
                       for key, row in plan["interruptedR"]]
            exceptions = {mark for subset, _ in special for mark in subset}
            if not exceptions.issubset(marks):
                raise ValueError(("Unknown interrupted accent", face, exceptions))
            layers = [([m for m in marks if m not in exceptions], values[column]), *special]
        for subset, amount in layers:
            for lead, trail in interrupted_paths:
                yield first, lead + [right] + trail + [subset], amount


def install(font, adjustments, compiled=False, *, observe=None):
    """Resolve one optical lookup. An observer can inspect each in-place stage."""
    face = font['name'].getDebugName(6)
    names = font.getReverseGlyphMap()
    for a, row in adjustments.items():
        if a not in names or not row.keys() <= names.keys():
            raise ValueError(("Unknown spacing member", face, a, row.keys() - names.keys()))
    if face.startswith('IntreccioMath'):
        prime_spacing(face, adjustments)
    if observe:
        observe("fit.py/prime_spacing", adjustments)
    from encoded_superiors import pairs
    pairs(face, adjustments)
    if observe:
        observe("encoded_superiors.py", adjustments)
    # Apply measured clearances in every posture. These deltas include the
    # existing slash fit and precede the separate italic letter targets.
    for a,row in load('Fit.json')['clearances'].get(face,{}).items():
        for b,inc in row.items():
            if not inc or a not in names or b not in names:
                raise ValueError(('Invalid clearance',face,a,b))
            v = adjustments.setdefault(a,{})
            v[b] = v.get(b,0)+inc
    if observe:
        observe("Fit.json/clearances", adjustments)
    from upright_s import fit_pairs
    fit_pairs(font, face, adjustments)
    if observe:
        observe("upright_s.py", adjustments)
    # These profiles are additive within the existing last PairPos lookup.
    # Never obscure a reading correction with an absolute italic target.
    directed = set()
    for a, b, delta in text_deltas(face):
        if a not in names or b not in names:
            raise ValueError(('Unknown text profile member', face, a, b))
        row = adjustments.setdefault(a, {})
        row[b] = row.get(b, 0) + delta
        directed.add((a, b))
    if observe:
        observe("Fit.json/textDeltas", adjustments)
    plans = targets(face)
    if not plans:
        return
    table = font['GPOS'].table
    indices, = {tuple(r.Feature.LookupListIndex)
                for r in table.FeatureList.FeatureRecord if r.FeatureTag=='kern'}
    if compiled:
        # The complete font additionally contains the clearance and
        # optical lookups, in this order. Both are checked separately.
        indices = indices[:-2]
    first = pair_value(table.LookupList.Lookup[i] for i in indices)
    related = relatives(font)
    done = directed
    for a, row in plans.items():
        for b, goal in row.items():
            available = first(a,b) + adjustments.get(a,{}).get(b,0)
            difference = goal-available
            for left in [a]+sorted(related[a]):
                for right in [b]+sorted(related[b]):
                    if (left,right) in done or left not in names or right not in names:
                        raise ValueError(('Check optical pair',face,left,right))
                    done.add((left,right))
                    v = adjustments.setdefault(left,{})
                    v[right] = v.get(right,0) + difference
    if observe:
        observe("Fit.json/targets", adjustments)
    from italic_eng import fit as fit_eng
    fit_eng(face,names,adjustments,first)
    if observe:
        observe("italic_eng.py", adjustments)


PRIME_GROUPS = (('minute', 'uni2033', 'uni2034', 'uni2057'),
                ('primereversed', 'uni2036', 'uni2037'))


def prime_spacing(face, rows):
    """Give consecutive primes the same spacing as a compound prime.

    Read the translation between the two contours in the double sign.
    The single, triple and quadruple use the same component. Guard both
    outer bearings and each placement before inheriting the interval.
    Keep the two directions and three script sizes independent.
    """
    from sources import placements
    for suffix in ('', '.s', '.ss'):
        for group in PRIME_GROUPS:
            names = [name + suffix for name in group]
            width, single, _ = placements(face, names[0])
            _, double, _ = placements(face, names[1])
            component, x, y, _, _ = single[0]
            step = double[1][1] - double[0][1]
            if not 0 < step < width:
                raise ValueError('Check prime interval in ' + face)
            for count, left in enumerate(names, 1):
                advance, parts, _ = placements(face, left)
                expected = [(component, x + i * step, y) for i in range(count)]
                if (advance != width + (count - 1) * step or
                        [p[:3] for p in parts] != expected):
                    raise ValueError('Check compound prime ' + face + '/' + left)
                row = rows.setdefault(left, {})
                for right in names:
                    if right in row:
                        raise ValueError('Duplicate prime spacing ' + left + '/' + right)
                    row[right] = count * step - advance

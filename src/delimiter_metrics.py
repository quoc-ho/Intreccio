"""Check MATH end pieces against the ink and their entire overlap surfaces."""
from copy import deepcopy
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen


def revisions():
    """Bind a correction to the named parent and part, including shared users."""
    changes = {}
    def set_part(direction, parents, part, old, new):
        for parent in parents.split():
            changes[direction, parent, part] = old, new
    set_part('Horiz', 'uni23B4 uni20E9', 'uni23B4.rt', 2350, 2570)
    set_part('Horiz', 'uni23B5', 'uni23B5.rt', 2350, 2570)
    for name in ('uni23DC', 'uni23DD'):
        set_part('Horiz', name, name+'.lft', 1562, 2562)
        set_part('Horiz', name, name+'.rt', 1572, 2572)
    set_part('Vert', 'parenleft parenleft.altwt', 'uni239B', 2376, 2736)
    set_part('Vert', 'parenright', 'uni239E', 2376, 2736)
    for name in ('uni27E6', 'uni27E7'):
        set_part('Vert', name, name+'.tp', 2359, 2453)
    # These two values were swapped in just the left square bracket.
    set_part('Vert', 'bracketleft bracketleft.altwt', 'uni23A3', 2359, 2357)
    set_part('Vert', 'bracketleft bracketleft.altwt', 'uni23A1', 2357, 2359)
    return changes


def affected(math):
    variants = math.table.MathVariants
    parents = {(d, n) for d, n, _ in revisions()}
    for direction in ('Horiz', 'Vert'):
        names = getattr(variants, direction+'GlyphCoverage').glyphs
        records = getattr(variants, direction+'GlyphConstruction')
        for name, record in zip(names, records, strict=True):
            if (direction, name) in parents:
                parts = record.GlyphAssembly.PartRecords
                assert [p.PartFlags for p in parts] == [0, 1, 0], name
                yield direction, name, parts


def straight_edges(gs, part, axis, start, end):
    """Find both edges of every stroke through the full advertised seam."""
    pen = RecordingPen()
    gs[part.glyph].draw(pen)
    edges = []
    for op, args in pen.value:
        if op == 'moveTo':
            anchor = prev = args[0]
            continue
        cur = anchor if op == 'closePath' else args[-1]
        if op in ('lineTo', 'closePath') and prev[1-axis] == cur[1-axis]:
            lo, hi = sorted((prev[axis], cur[axis]))
            if lo <= start and hi >= end:
                edges.append(prev[1-axis])
        prev = cur
    assert len(edges) in (2, 4), (part.glyph, edges)
    return sorted(edges)


def check(tt):
    math = tt['MATH']
    gs = tt.getGlyphSet()
    expected = revisions()
    for direction, parent, parts in affected(math):
        axis = int(direction == 'Vert')
        for p in parts:
            key = direction, parent, p.glyph
            if key in expected:
                assert p.FullAdvance == expected.pop(key)[1], key
            pen = BoundsPen(gs)
            gs[p.glyph].draw(pen)
            # The right ends of the curved over- and under-parentheses
            # overshoot the nominal edge by 1.691 units.
            lo, hi = pen.bounds[axis::2]
            assert abs(lo) < 1 and abs(hi - p.FullAdvance) < 2, (key, lo, hi)
            if not axis:
                assert p.FullAdvance == tt['hmtx'][p.glyph][0], key
        a, ext, b = parts
        for left, right in [(a, ext), (ext, ext), (ext, b)]:
            length = min(left.EndConnectorLength, right.StartConnectorLength)
            assert length >= math.table.MathVariants.MinConnectorOverlap
            end = left.FullAdvance
            assert straight_edges(gs, left, axis, end-length, end) == straight_edges(
                gs, right, axis, 0, length
            ), (parent, left.glyph, right.glyph)
    assert not expected, expected


def compare(previous, current):
    """Allow the verified assembly and alphabet changes and check every other byte."""
    check(current)
    if previous.reader['MATH'] == current.reader['MATH']:
        return
    undo = deepcopy(current['MATH'])
    changes = revisions()
    selected = {(d, base, p.glyph): p for d, base, parts in affected(undo)
                for p in parts if (d, base, p.glyph) in changes}
    assert selected.keys() == changes.keys()
    # A comparison may start after the assembly registration.
    lengths = {(d, base, p.glyph): p.FullAdvance
               for d, base, parts in affected(previous['MATH'])
               for p in parts if (d, base, p.glyph) in changes}
    assert lengths in [{k:v[i] for k,v in changes.items()} for i in (0,1)]
    for key, p in selected.items():
        p.FullAdvance = lengths[key]
    from weight_axes import check as verify_axes
    verify_axes(current, undo)
    assert undo.compile(current) == previous.reader['MATH'], 'unrelated MATH change'

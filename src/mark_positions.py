"""Attach separate below marks to small caps and raised letters.

The regular attachment lookup has its own class numbering. Its cedilla
and ogonek classes must not be confused with overhanging Math accents.
"""
from math import ceil, floor
from fontTools.otlLib.builder import buildAnchor
import pathops


def outline(glyphs, name):
    result = pathops.Path()
    glyphs[name].draw(result.getPen())
    return result


def cap(ink):
    """The cut of the joining neck, relative to the mark origin."""
    top = ink.bounds[3]
    xs = [x for x, y in ink.points if abs(y - top) < .1]
    if len(xs) < 2 or max(xs) - min(xs) < 4:
        raise ValueError("Expected the joining cut of a below mark")
    return min(xs), max(xs), top


def seat(ink, cut, hook):
    """Locate a stable interval in the feet or lower arc of the base."""
    l, b, r, t = ink.bounds
    a, u, y = cut
    center = (a + u) / 2
    # A mark below a pair of feet can only attach to one. The ogonek
    # prefers the right. The cedilla prefers the axis, allowing for its
    # leftward exit below the neck.
    aim = l + (.81 if hook else .54) * (r - l)
    options = []
    for height in (20, 15, 25, 11, 30, 7, 35, 4, 40, 46, 52):
        dy = round(b + height - y)
        row = dy + y
        start = None
        for x in range(floor(l), ceil(r) + 2):
            if ink.contains((x, row)):
                if start is None:
                    start = x
                continue
            if start is None:
                continue
            left, right, start = start, x - 1, None
            if right - left < 6:
                continue
            lo, hi = ceil(left - a + 1), floor(right - u - 1)
            target = (left + right) / 2 - center - (0 if hook else 7)
            if lo <= hi:
                dx = round(min(max(lo, target), hi))
            else:
                # Prefer an honest projection on each side of a stem that
                # is finer than the cut. Avoid exposing just one corner.
                dx = round((right+left-a-u)/2)
            exposed = max(0, left - a - dx) + max(0, dx + u - right)
            cost = 40 * exposed + abs(dx + center - aim) + 2.5 * abs(height - 20)
            options.append((cost, dx, dy))
    if not options:
        raise ValueError('No ink at the bottom of the reduced base')
    _, dx, dy = min(options)
    # Handle a very narrow, sloping stem where the cut fits only
    # between two scan lines. Test the complete neck at the final
    # integer anchor. Limit the correction to the same local foot.
    def enclosed(x, y0):
        return all(ink.contains((x+k, y0+y)) for k in (a, center, u))
    if not enclosed(dx, dy):
        moves = sorted((2*abs(i)+3*abs(j),i,j) for i in range(-18,19)
                       for j in range(-20,25) if 3 <= dy+j+y-b <= 60)
        for _, i, j in moves:
            if enclosed(dx+i, dy+j):
                return dx+i, dy+j
        raise ValueError("Check the neck of the reduced mark")
    return dx, dy


def reduced_anchors(font, original):
    glyphs = font.getGlyphSet()
    primary = set(original.BaseCoverage.glyphs)
    names = ('uni0327', 'uni0328', 'uni031B')
    marks = {g: (names.index(g), rec.MarkAnchor)
             for g, rec in zip(original.MarkCoverage.glyphs, original.MarkArray.MarkRecord)
             if g in names}
    if len(marks) != len(names):
        raise ValueError('Missing below marks')
    cuts = {g: cap(outline(glyphs, g)) for g in names[:2]}
    horn_ink = outline(glyphs, 'uni031B')
    def attach_horn(ink, preferred=None):
        x, y = horn(ink, horn_ink, preferred)
        ref = marks['uni031B'][1]
        return buildAnchor(x + ref.XCoordinate, y + ref.YCoordinate)
    # Existing entries for the round bases are relative to the right
    # edge of the bounding box. At horn height the outside of the
    # shoulder can be considerably farther in. U already has a serif
    # or a straight shoulder to carry the ordinary attachment.
    for g, record in zip(original.BaseCoverage.glyphs, original.BaseArray.BaseRecord):
        if g in ('O', 'o', 'o.sc', 'U', 'u', 'u.sc'):
            body = outline(glyphs, g)
            # Retain an existing location when the tip of the joining
            # stroke is safely inside the ink on both sides.
            old = record.BaseAnchor[2]
            ref = marks['uni031B'][1]
            dx,dy = old.XCoordinate - ref.XCoordinate, old.YCoordinate - ref.YCoordinate
            pts = list(horn_ink.points)
            if not all(body.contains((x+dx,y+dy)) for x,y in (pts[0],pts[-1])):
                old_position = (dx, dy) if g.startswith(("u", "U")) else None
                record.BaseAnchor[2] = attach_horn(body, old_position)
    letters = {g for cp, g in font.getBestCmap().items() if chr(cp).isalpha()}
    sub = font['GSUB'].table
    targets = set()
    for item in sub.FeatureList.FeatureRecord:
        if item.FeatureTag not in ('sups', 'smcp', 'c2sc'):
            continue
        for i in item.Feature.LookupListIndex:
            for wrapper in sub.LookupList.Lookup[i].SubTable:
                table = getattr(wrapper, 'ExtSubTable', wrapper)
                targets.update(out for src, out in getattr(table, 'mapping', {}).items()
                               if src in letters and out not in primary)
    bases = {}
    for name in sorted(targets):
        ink = outline(glyphs, name)
        base = {}
        for mark, (i, anchor) in marks.items():
            if mark == 'uni031B':
                if name.split('.')[0] in ('O', 'o', 'U', 'u'):
                    base[i] = attach_horn(ink)
                continue
            x, y = seat(ink, cuts[mark], i == 1)
            base[i] = buildAnchor(x + anchor.XCoordinate, y + anchor.YCoordinate)
        bases[name] = base
    return marks, bases


def horn(ink, accent, preferred=None):
    """The small horn joins the exposed upper right edge of O or U."""
    left, low, right, top = ink.bounds
    # The closing edge bridges the two ends of the joining cut.
    a = list(accent.points)
    cuts = a[0],a[-1]
    if abs(cuts[0][0] - cuts[1][0]) > 45:
        raise ValueError("Expected the joining cut of the horn")
    if preferred is not None:
        old_x, old_y = preferred
        # Preserve the position at the top of the shoulder on U/u.
        # Find the shortest step that buries both ends of the closing cut.
        for _, shift, drop in sorted((i*i+j*j,i,j) for i in range(-30,31) for j in range(-28,13)):
            if all(ink.contains((old_x+shift+x+margin, old_y+drop+y+lift))
                   for x,y in cuts for margin,lift in ((-2,0),(2,0),(0,-2),(0,2))):
                return old_x+shift, old_y+drop
    root_y = sum(y for x,y in cuts) / 2
    dy = round(top - min(88, (top - low)*.175) - root_y)
    def right_edge(y):
        return next(x for x in range(ceil(right),floor(left),-1) if ink.contains((x,y)))
    dx = floor(min(right_edge(dy+y) - x for x,y in cuts)) - 7
    return dx, dy

"""Register italic shafts on a native model in the same cut.

The reduced one follows its four. The small capitals follow their I.
The micro sign takes the inclination of both stems from the Greek mu.
Compare the longest exposed flank on each side. Crotches, the aperture
of the P and the terminal on the F arm are outside this pair.
"""
from math import hypot
from family import (Part, build, box, inventory, linked, original, profile_for,
                    transform)
from outlines import segments
from letters import top_arm, principal


def flanks(parts):
    l, b, r, t = box(parts)
    candidates = []
    for p in parts:
        for a, c in segments(p.rows):
            if len(c) != 2:
                continue
            dx, dy = c[0] - a[0], c[1] - a[1]
            if abs(dy) > .22 * (t - b) and .12 < dx / dy < .32:
                candidates.append((a, c))
    # The leftmost upright pair excludes the vertical end of the F arm.
    def x_mid(pair):
        a, c = pair
        return a[0] + ((t + b) / 2 - a[1]) * (c[0]-a[0])/(c[1]-a[1])
    x0 = min(map(x_mid, candidates))
    def longest(up):
        items = [s for s in candidates if (s[1][1] > s[0][1]) == up
                 and x_mid(s) - x0 < .41 * (r-l)]
        if not items:
            raise ValueError('Missing shaft flank')
        return max(items, key=lambda s:abs(s[0][1]-s[1][1]))
    pair = longest(False), longest(True)
    if not .08 * (t-b) < x_mid(pair[1])-x_mid(pair[0]) < .30 * (t-b):
        raise ValueError('Unexpected shaft width')
    return pair


def slope(pair):
    return sum((c[0]-a[0]) / (c[1]-a[1]) for a, c in pair) / 2


def paired_axis(parts):
    """Average all four straight sides by exposed height.

    Use only the shafts entering the heads. Ignore both the exit and
    the short straight segments where the bowls meet the descender.
    """
    top = box(parts)[3]
    sides = [(a, c) for p in parts for a, c in segments(p.rows)
             if len(c)==2 and max(a[1], c[1])>.8*top
             and abs(c[1]-a[1])>.2*top
             and .12<(c[0]-a[0])/(c[1]-a[1])<.32]
    if len(sides)!=4 or sum(c[1]>a[1] for a,c in sides)!=2:
        raise ValueError('Check the four shaft edges of the micro sign and mu')
    return (sum(abs(c[0]-a[0]) for a,c in sides) /
            sum(abs(c[1]-a[1]) for a,c in sides))


def construct(rid, spec):
    from letters import compose_letter
    pieces = (compose_letter(rid, dict(spec,method='head'))
              if 'base' in spec else original(rid))
    guide, = spec['letters']
    if spec.get('paired_shafts'):
        target = paired_axis(build(guide))
        current = paired_axis(pieces)
    else:
        target = slope(flanks(build(guide)))
        current = slope(flanks(pieces))
    ref = spec['profile']
    key = profile_for(ref)
    profile = inventory()['profiles'][ref]
    l,b,r,t = box(pieces)
    # Pivot at the optical centre of the drawing. Project the
    # measured normal stem weight onto the new horizontal sections.
    pivot = b + profile['pivot'] * (t-b)
    centre = (l+r) / 2
    ratio = hypot(1,target) / hypot(1,current)
    shear = target - ratio * current
    offset = (1-ratio)*centre - shear*pivot
    out = []
    for p in pieces:
        rows = transform(p.rows,dx=offset,sx=ratio,slant=shear)
        spans = p.spans
        if 'aperture' in spec:
            # Offset the complete mouth on the CFF grid after the optical
            # tilt. The thorn follows this very bevel, down to 1/64 unit.
            from design import read, small_p_aperture
            aperture = spec['aperture']
            settings = read('Design.json')['profiles'][aperture]
            run, = small_p_aperture(rows, settings)
            spans = (*spans, ('Design.json#profiles#' + aperture, *run))
        if 'base' in spec:
            # Use the unmodified E bracket at the new point of contact.
            donor = principal(linked(spec['base']))
            rows, run = top_arm(rows, donor.rows)
            spans = ((spec['base'],*run),)
        label = ('inclination of the four shaft edges' if spec.get('paired_shafts')
                 else 'inclination of the two flanks')
        spans = (*spans,(guide,0,len(rows),label),
                 (key,0,len(rows),'registration on the local shaft'))
        out.append(Part(rows,p.role,(*p.parents,guide,key),spans))
    return out


def retain(rid, spec, old, result, prior):
    """Follow vertical hint edges through the transform and keep the masks.

    Horizontal levels are invariant. The F joins the E through a different
    number of curves, so its sole vertical pair uses the exterior bounds.
    Reduced 1 and the two fractions use the actual thickness of the foot.
    """
    from fontTools.misc.roundTools import otRound as rnd
    bindings = inventory()['bindings']
    def inclined(name):
        return bindings.get(name,{}).get('method') == 'inclined stem'
    method = spec['method']
    marked = method == 'marked' and inclined(spec['base'])
    fraction = method == 'payload' and inclined(spec['items'][0][0])
    if not (inclined(rid) or marked or fraction):
        return None
    count = sum(len(p.rows) for p in result)
    h = list(prior['h'])
    v = []
    if fraction or (inclined(rid) and 'figures' in spec['profile']):
        # Outside the letter, select only the numeral over the slash.
        one, = [p for p in result if not fraction or p.role == 'numerator 1']
        l,b,r,t = box([one])
        top = min(c[-1] for c in one.rows if c[-1] > b + .05*(t-b))
        if not .06 < (top-b)/(t-b) < .16:
            raise ValueError(('Check numeral foot',rid))
        h = [[rnd(b),rnd(top)-rnd(b)]]
        if fraction:
            if prior.get('masks') or prior.get('flex') or prior['h'] or prior['v']:
                raise ValueError(('Check preexisting fraction hints',rid))
            return dict(h=h,v=[],commands=count)
    if method == 'inclined stem' and 'base' in spec:
        if prior.get('masks') or prior.get('flex'):
            raise ValueError(('Changing F topology',rid))
        l,b,r,t = box(result)
        v = [[rnd(l),rnd(r)-rnd(l)]]
    else:
        if [list(map(len,z)) for z in old] != [list(map(len,p.rows)) for p in result]:
            raise ValueError(('Mismatched stem landmarks',rid))
        positions = {}
        # The micro sign carries vertical hints on its lower turn and
        # exit. A crown can share one of those x coordinates by chance.
        ceiling = box(result)[3]/2 if spec.get('paired_shafts') else None
        for z,p in zip(old,result):
            for a,c in zip(z,p.rows):
                if ceiling is None or a[-1] < ceiling:
                    positions.setdefault(rnd(a[-2]),set()).add(rnd(c[-2]))
        for x,w in prior['v']:
            start, = positions[x]
            stop, = positions[x+w]
            if stop <= start:
                raise ValueError(('Reversed stem',rid))
            v.append([start,stop-start])
    return dict(prior,h=h,v=v,commands=count)

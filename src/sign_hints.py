"""Fit the whole pair or label to a common edge. A ring has two opposite strokes."""
from family import box, bounds
from fontTools.misc.roundTools import otRound


def fit(policy, parts):
    if policy=='indexed operator':
        from indexed_ops import hints
        return hints(parts)
    l, b, r, t = map(otRound, box(parts))
    if policy == 'wave':
        # Original masks belong to a different topology. Both crests
        # can be hinted directly from their two horizontal tangencies.
        wave, = parts
        low, inner_low, inner_high, high = sorted({otRound(r[-1]) for r in wave.rows})
        h, v = [[low,inner_low-low],[inner_high,high-inner_high]], [[l,r-l]]
    elif policy == 'chevrons':
        h, v = [[t, -20]], [[l, r-l]]
    elif policy in ('phonogram','open stop'):
        rim, inner = sorted([p for p in parts if p.role == 'enclosure'],
                            key=lambda p: bounds(p.rows)[0])
        a, i, c, z = map(otRound, bounds(inner.rows))
        h, v = [[b, i-b], [z, t-z]], [[l, a-l], [c, r-c]]
    elif policy == 'raised diagonal':
        # The two projections can sit at slightly different levels.
        # Hint the whole upper and lower bands from the actual serif depth.
        from crossings import recipes
        from outlines import segments
        part, = parts
        key, = [k.split('#')[-1] for k in part.parents
                if k.startswith('Crossings.json#profiles#serif.')]
        profile = recipes()['profiles'][key]
        h = [[b, profile['foot']], [t-profile['head'], profile['head']]]
        # The descending stem of Y takes its own vertical pair. X uses
        # the outside edges of the feet, as in the original master.
        mid = (b+t)/2
        stem = sorted(a[0] for a, row in segments(part.rows)
                      if max(a[1], row[-1]) < mid and abs(a[0]-row[-2]) < 5
                      and abs(a[1]-row[-1]) > 50)
        if stem:
            left, right = map(otRound, stem)
            v = [[left, right-left]]
        else:
            v = [[l, r-l]]
    elif policy == 'label':
        h, v = [[b, t-b]], []
    else:
        raise ValueError(policy)
    return dict(commands=sum(len(p.rows) for p in parts), h=h, v=v)

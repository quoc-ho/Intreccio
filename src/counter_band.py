"""Register a closed raised bowl to its master and local serif depth.

Open P and the bold italic reconstruction have their own upper turns.
Only the upper counter is fitted. The exterior including both brackets,
the middle bar, lower counter and the leg retain their optical drawings.
"""
from family import Part, original, inventory
from outlines import segments, parents
from crossings import recipes


def levels(parts):
    """Use explicit on-curve levels. CFF stem hints land on these edges."""
    def top(part):
        return max(r[-1] for r in part.rows)
    ordered = sorted(parts, key=top, reverse=True)
    if len(parts) not in (2,3):
        raise ValueError('Expected one or two closed bowls')
    shell, eye = ordered[:2]
    return shell, eye, top(shell), top(eye)


def fit(parts, serif, tag, model):
    """Keep the Body crown's weight relative to the local head serif."""
    master, aperture, roof, arch = levels(original(model))
    ref = inventory()['bindings'][model]['serif']
    head = recipes()['profiles'][ref]['head']
    weight = roof - arch + serif['head'] - head
    shell, eye, high, start = levels(parts)
    floor = min(r[-1] for r in eye.rows)
    height = high - weight - floor
    scale = height / (start - floor)
    if not (17 < weight < 40 and 93 < height < 205 and .79 < scale < 1.28):
        raise ValueError('Check raised counter height for ' + model)

    # Work in a frame whose left edge is the actual rising shaft. Holding
    # the right pole on its vertical keeps the bowl weight there. One affine
    # map takes every control with its tangent and preserves the floor level.
    (a,b), = [(a,b) for a,b in segments(eye.rows)
              if len(b)==2 and b[-1]-a[1] > 76 and abs(b[0]-a[0]) < 45]
    slope = (b[0]-a[0]) / (b[1]-a[1])
    def distance(x,y):
        return x - a[0] - slope*(y-a[1])
    px, py = max((r[-2:] for r in eye.rows), key=lambda pt: pt[0])
    span = distance(px,py)
    if not 100 < span < 215:
        raise ValueError('Check raised counter width for ' + model)
    def project(x,y):
        v = (y-floor)*(scale-1)
        pole = (py-floor)*(scale-1)*distance(x,y)/span
        return x+slope*(v-pole), y+v
    rows = [[c for xy in zip(r[::2],r[1::2]) for c in project(*xy)]
            for r in eye.rows]
    owner = 'counter_band.py#fit'
    sources = (*parents(eye,shell,master,aperture),tag,
               'Crossings.json#profiles#'+ref,owner)
    spans = (*eye.spans,(owner,1,len(rows),'upper counter on its rising stem'),
             (tag,1,len(rows),'weight at the crown'))
    result = Part(rows,'fitted upper counter',sources,spans)
    return [result if p is eye else p for p in parts]


def stems(hints,parts):
    """Reattach the upper hstem after selecting surviving native stems.

    Applies to the text drawings and their placements in Math. CFF has
    no remaining masks in this group after the existing serif refit.
    """
    from fontTools.misc.roundTools import otRound
    _, eye, high, start = levels(parts)
    floor = min(r[-1] for r in eye.rows)
    h = [[a,b] for a,b in hints['h'] if a < floor]
    h.append([otRound(start),otRound(high)-otRound(start)])
    if hints.get('masks') or hints.get('flex'):
        raise ValueError('Check position-sensitive hints on raised upper counter')
    return dict(hints,h=h)

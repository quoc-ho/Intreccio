"""Bold guillemets use the single chevron at the outer edge.

The shorter inside member retains its own heavier cut and opening.
Both members pivot around their far edges so the pair keeps its fit.
"""
from family import (Part, box, bounds, inventory, linked, original, placement,
                    positioned, profile_for, transform)


def construct(rid, spec):
    key = profile_for(spec['profile'])
    width = inventory()['profiles'][spec['profile']]['width']
    outer, inner = sorted(original(rid), key=lambda p: bounds(p.rows)[1])
    l, b, r, t = bounds(outer.rows)
    a, u, c, v = bounds(inner.rows)
    if not (b < u < v < t and .85 < width <= 1):
        raise ValueError('Unexpected chevron pair in ' + rid)
    left = l < a
    donor, = linked(spec['base'])
    x, y, h, k = box([donor])
    sx, sy = width * (r-l)/(h-x), (t-b)/(k-y)
    dx, dy = (l-sx*x if left else r-sx*h), b-sy*y
    outside = Part(transform(donor.rows, dx, dy, sx, sy), 'outer chevron',
                   (*donor.parents, *outer.parents, key), donor.spans,
                   placement=positioned(donor, dx, dy, sx, sy))
    # The original member is already translated to the pair origin.
    shift = (c if left else a) * (1-width)
    owner, src, (m, _, _, n, tx, ty), reverse = inner.placement
    inside = Part(transform(inner.rows, shift, 0, width), 'inner chevron',
                  (*inner.parents, key), inner.spans,
                  placement=placement(owner,src,width*tx+shift,ty,width*m,n,reverse))
    return [outside, inside] if left else [inside, outside]

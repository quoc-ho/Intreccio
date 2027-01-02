"""Join Unicode superscript digits to the matching OpenType figures.

Some styles keep a separate glyph ID for an encoded raised digit. Resolve
that slot in the same face as its sups alternate, including its final
advance and hints, optical pairs, and the positions of attached marks.
"""
from functools import lru_cache


@lru_cache(None)
def sources(face):
    from sources import load
    links = {}
    for rid, spec in load('Family.json')['bindings'].items():
        if spec['method'] != 'encoded superior' or not rid.startswith(face + '/'):
            continue
        _, glyph = rid.split('/')
        family, donor = spec['base'].split('/')
        if family != face or not donor.endswith('.superior') or donor == glyph:
            raise ValueError('Invalid superior source ' + rid)
        links[glyph] = donor
    return links


def metrics(face, glyphs, hints):
    # Run after every donor has received its final masks, regardless of
    # binding order. The positions are identical in absolute coordinates.
    for glyph, donor in sources(face).items():
        width, bearing, _ = glyphs[donor]
        glyphs[glyph] = width, bearing, glyphs[glyph][2]
        hints[glyph] = hints[donor].copy()


def anchors(font, bases):
    # Retain the extra centred overlay available on the Unicode symbol.
    from fontTools.otlLib.builder import buildAnchor
    from fontTools.pens.boundsPen import BoundsPen
    for glyph, donor in sources(font['name'].getDebugName(6)).items():
        pen = BoundsPen(None)
        font.getGlyphSet()[donor].draw(pen)
        l, b, r, t = pen.bounds
        bases[glyph] = dict(bases[donor])
        bases[glyph][2] = buildAnchor(round((l+r)/2), round((b+t)/2))


def pairs(face, rows):
    """Extend both axes of the optical lookup, including digit pairs.

    The raised digits in these styles have no earlier class or exception
    kerning. The fraction slash has a separate clearance lookup. Account
    for the difference without modifying the protected slash classes.
    """
    links = sources(face)
    if not links:
        return
    from clearance import expected
    if links.keys() & rows.keys() or any(links.keys() & r.keys() for r in rows.values()):
        raise ValueError(f"{face}: edit the superior donor instead of its encoded alias")
    for row in rows.values():
        for glyph, donor in links.items():
            if donor in row:
                row[glyph] = row[donor]
    for glyph, donor in links.items():
        rows[glyph] = rows.get(donor, {}).copy()
    slash = expected(face)
    for glyph, donor in links.items():
        for a, b in ((glyph, 'fraction'), ('fraction', glyph)):
            difference = slash.get((links.get(a,a),links.get(b,b)),0) - slash.get((a,b),0)
            if difference:
                row = rows.setdefault(a,{})
                row[b] = row.get(b,0) + difference

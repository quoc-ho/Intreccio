"""Combine medieval Latin l and z while retaining the spacing superiors.

One local raised letter supplies both glyphs. Integer translations preserve
the CFF drawing, hint masks and flex indices, including in optical cuts.
"""
from math import ceil, floor, radians, tan

from fontTools.misc.roundTools import otRound


def records(face):
    from family import inventory
    return {rid.split('/')[1]:spec
            for rid,spec in inventory()['bindings'].items()
            if spec['method']=='combining letter' and rid.startswith(face+'/')}


def profile(spec):
    from family import inventory
    return inventory()['profiles'][spec['profile']]


def construct(rid, spec):
    from family import build, box, linked, profile_for
    from sources import layers, load
    face = rid.split('/')[0]
    donor = spec['base']
    if not donor.startswith(face+'/'):
        raise ValueError('A combining letter requires its own optical model')
    l,b,r,t = box(build(donor))
    setting = layers(face)[0].replace('glyphs.json', 'settings.json')
    angle = load(setting)['post']['italicAngle']
    slope = tan(radians(-angle))
    # Position the mark's lower centre at x=0. The visible centre follows
    # the inclined axis to half the height of the letter.
    dx = otRound((slope*(t-b) - (l+r))/2)
    dy = profile(spec)['baseline'] - floor(b)
    parts = linked(donor, 'combining letter', dx, dy)
    for p in parts:
        p.parents += (profile_for(spec['profile']),)
    return parts


def hints_for(face, hints):
    from family import build
    for glyph, spec in records(face).items():
        donor = spec['base'].split('/')[1]
        deltas = {p.placement[2][4:] for p in build(face+'/'+glyph)}
        (dx,dy), = deltas
        source = hints[donor]
        hints[glyph] = dict(source,
            h=[[y+dy,w] for y,w in source['h']],
            v=[[x+dx,w] for x,w in source['v']])


def position(font):
    """Include both letters in top accents and, in text, mark stacks."""
    from family import build, box
    from fontTools.otlLib.builder import buildAnchor, buildMarkRecord, buildMark2Record
    from fontTools.ttLib.tables import otTables as ot
    face = font['name'].getDebugName(6)
    records_here = records(face)
    classes = font['GDEF'].table.GlyphClassDef.classDefs
    classes.update(dict.fromkeys(records_here,3))
    if face.startswith('IntreccioMath'):
        # math_accents.attach supplies contextual attachment on the MATH axis.
        return {}
    stack, = [st for lookup in font['GPOS'].table.LookupList.Lookup
              for s in lookup.SubTable
              for st in [getattr(s,'ExtSubTable',s)]
              if isinstance(st,ot.MarkMarkPos) and 'uni0301' in st.Mark1Coverage.glyphs]
    if stack.ClassCount!=1:
        raise ValueError('Check the upper mark class')
    slope = tan(radians(-font['post'].italicAngle))
    # Both new glyphs are appended, so existing coverage indices are stable.
    top = {}
    for g in sorted(records_here,key=font.getGlyphID):
        settings = profile(records_here[g])
        y = settings['baseline']
        high = ceil(box(build(face+'/'+g))[3])+settings['gap']
        top[g] = [0,0,y]
        stack.Mark1Coverage.glyphs.append(g)
        stack.Mark1Array.MarkRecord.append(buildMarkRecord(0,buildAnchor(0,y)))
        stack.Mark1Array.MarkCount += 1
        stack.Mark2Coverage.glyphs.append(g)
        apex = buildAnchor(otRound(slope*(high-y)),high)
        stack.Mark2Array.Mark2Record.append(buildMark2Record([apex]))
        stack.Mark2Array.Mark2Count += 1
    return top

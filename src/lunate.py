"""Distinguish the mathematical sans epsilon symbol from the two-lobed letter.

Use the open sans c in the same mathematical alphabet. Trim its inner
curve to the two shoulders of the corresponding Greek lunate tongue,
keeping its terminal slope and allowing extra air under the upper lip.
"""
from fontTools.misc.bezierTools import splitCubic
from fontTools.misc.roundTools import otRound
from family import Part, build, original, box, transform, inventory, profile_for


def tongue(rows):
    # A long level stroke to the right, a tilted end, then the rising
    # weight of the upper edge as it goes out from the bowl.
    run, = [(a[-2:], b, c, d) for a, b, c, d in zip(
        rows, rows[1:], rows[2:], rows[3:])
        if len(b)==len(c)==len(d)==2 and a[-1]==b[1] and
        b[0]>a[-2] and a[-1]<d[1]<c[1] and d[0]<b[0]<c[0]]
    return run


def cut(rows, y):
    """Find the ascending inside of the bowl and split on a true section."""
    i, = [i for i, r in enumerate(rows[1:], 1)
          if len(r)==6 and rows[i-1][-1]<y<r[-1]]
    r=rows[i]
    a,b=splitCubic(tuple(rows[i-1][-2:]), *zip(r[::2], r[1::2]), y, True)
    def edge(p):
        return [v for point in p[1:] for v in point]
    lower=edge(a)
    lower[-1]=y
    return rows[:i]+[lower], [b[0][0],y], [edge(b)]+rows[i+1:]


def construct(rid, spec):
    c,=build(spec['base'])
    greek,=build(spec['letters'][0])
    frame,=original(rid)
    left,_,right,_=box([frame])
    a,_,b,_=box([c])
    ratio=(right-left)/(b-a)
    if not .9<ratio<1.0:
        raise ValueError('Unexpected lunate epsilon width '+rid)
    bowl=transform(c.rows, left-ratio*a, sx=ratio)
    root,tip,head,shoulder=tongue(greek.rows)
    # Bring the bar toward the optical centre of the sans bowl. The
    # smaller cuts also need more room between the two open terminals.
    key=profile_for(spec['profile'])
    optical=inventory()['profiles'][spec['profile']]
    dy=-optical['drop']
    first,_,_=cut(bowl,root[1]+dy)
    _,join,last=cut(bowl,shoulder[1]+dy)
    # Register the tip against the outer aperture. Carry the Greek nib
    # through the new stem intact, including the oblique's steeper cut.
    dx=right-box([greek])[2]-optical['inset']
    bar=transform([tip,head],dx,dy)+[join]
    z=first+bar+last
    parents=(spec['base'],c.id,spec['letters'][0],greek.id,key,*frame.parents)
    i=len(first)
    spans=((c.id,0,i,'outer sweep and lower lip'),
           (greek.id,i,i+3,'Greek tongue'),
           (key,i,i+3,'aperture'),
           (c.id,i+3,len(z),'inner shoulder'))
    return [Part(z,'lunate epsilon',parents,spans)]


def hints(result):
    """One mask throughout the bowl. Measure at the inner tangencies."""
    part,=result
    z=part.rows
    root,tip,head,shoulder=tongue(z)
    x,b,_,t=map(otRound,box(result))
    inner=[a[-1] for a,r in zip(z,z[1:])
           if len(r)==6 and a[-1]==r[1] and b<a[-1]<t]
    floor,roof=min(inner),max(inner)
    if not b<floor<root[1]<shoulder[1]<roof<t:
        raise ValueError('Missing lunate epsilon horizontals')
    return dict(commands=len(z),h=[[b,floor-b],[root[1],shoulder[1]-root[1]],[roof,t-roof]],
                v=[[x,otRound(root[0])-x]])

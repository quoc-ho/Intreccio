"""Native horizontal construction for Intreccio Math.

An end is an open chain from one horizontal edge to the other. Coordinates
are absolute on the left and in a 1000-unit reference cell on the right.
All changes in length go between the ends, never through an arrowhead.
The double head has two chains, one of which bounds the white channel.
"""
from fontTools.pens.boundsPen import BoundsPen

# Encoded base, left end, right end, optional encoded longer form.
SPECS = (
    ('arrowright', 'tail', 'head', 'uni27F6'),
    ('arrowleft', 'head', 'tail', 'uni27F5'),
    ('arrowboth', 'head', 'head', 'uni27F7'),
    ('arrowdblright', 'pair', 'double', 'uni27F9'),
    ('arrowdblleft', 'double', 'pair', 'uni27F8'),
    ('arrowdblboth', 'double', 'double', 'uni27FA'),
    ('uni21C0', 'tail', 'up', None), ('uni21C1', 'tail', 'down', None),
    ('uni21BC', 'up', 'tail', None), ('uni21BD', 'down', 'tail', None),
    ('uni21A6', 'bar', 'head', 'uni27FC'), ('uni21A4', 'head', 'bar', 'uni27FB'),
    ('uni21AA', 'hook', 'head', None), ('uni21A9', 'head', 'hook', None),
)
ACCENTS = ('uni034D','uni20D0','uni20D1','uni20D6','uni20D7','uni20E1',
           'uni20EC','uni20ED','uni20EE','uni20EF')
# Finer increments where a half-letter changes the apparent measure most.
WIDTHS = (*range(500,3001,100), *range(3200,5001,200), 5250,5500,5750,
          *range(6000,16001,500))


def move(rows, dx=0, dy=0):
    return [tuple(v+(dx if i%2==0 else dy) for i,v in enumerate(r)) for r in rows]


def turn(rows, horizontal=True):
    """Mirror and reverse. Keep CFF winding, including in the inner channel."""
    rev = [rows[-1][-2:]]
    for a,b in reversed(list(zip(rows,rows[1:]))):
        rev.append(b[2:4]+b[:2]+a[-2:] if len(b)==6 else a[-2:])
    return [tuple((1000-v if horizontal else 500-v)
                  if (i%2==0)==horizontal else v for i,v in enumerate(r)) for r in rev]


def profiles(glyphs, paths):
    # The stock AMS leader cells are separately typeset minus and equal.
    # Read their actual rule surfaces, not the widths of the old arrows.
    def levels(g):
        edges = []
        for key,x,y in glyphs[g][2]:
            prev = None
            for op,pts in paths[key]:
                if op=='L' and prev[1]==pts[1] and abs(prev[0]-pts[0])>300:
                    edges.append(y+pts[1])
                prev=pts[-2:]
        return sorted(edges)
    lo,hi = levels('minus')
    a,b,c,d = levels('equal')
    if lo+hi!=500 or a+d!=500 or b+c!=500 or not (a<b<lo<hi<c<d):
        raise ValueError('Check the horizontal operator axis')
    return (lo,hi),(a,b,c,d)


def ends(single, twin):
    lo,hi = single
    a,b,c,d = twin
    def tail(top, bottom):
        return [(81,top),(64,top,50,bottom+24,50,bottom+14),
                (50,bottom+6,53,bottom,63,bottom)]
    # Preserve the sweep of the long right arrow. Slightly round the two
    # reentrant corners. The left head uses the same drawing in reverse.
    wing = [(794,lo),(801,lo,804,lo-3,798,lo-9),
            (763,179,730,132,710,81),(706,74,711,70,719,70),
            (727,70,739,74,746,81),(809,146,861,197,937,237)]
    tip = (954,246,954,254,937,263)
    head = wing+[tip]+turn(wing,False)[1:]
    up = [(932,lo),(944,lo,950,229,950,239),
          (950,249,946,257,937,263)]+turn(wing,False)[1:]
    # The wider white channel needs a little more flare at the outer
    # shoulder. A short diagonal runs out of each concave turn.
    outer = [(735,a),(741,a,743,a-3,739,a-10),(706,68),
             (702,61,707,57,716,57),(726,57,736,61,744,69),
             (806,135,865,197,937,237)]
    outside = outer+[(946,242,950,246,950,250),(950,254,946,258,937,263)]+turn(outer,False)[1:]
    inside = [(764,c),(774,c,778,c-3,785,c-10),(821,263),
              (830,253,830,247,821,237),(785,b+10),(778,b+3,774,b,764,b)]
    # Hook and bar terminals meet the same two horizontal tangents.
    hook = [(409,hi),(177,hi,104,302,104,387),(104,464,170,482,246,482),
            (271,482,282,500,282,516),(282,524,278,530,266,530),
            (140,530,50,496,50,384),(50,255,168,lo,409,lo)]
    bar = [(108,hi),(100,hi,98,hi+3,98,hi+11),(98,417),
           (98,428,93,434,84,434),(66,434,50,419,50,402),
           (50,86),(50,76,54,70,64,70),(80,70,98,85,98,101),
           (98,lo-11),(98,lo-3,100,lo,108,lo)]
    left = {'tail':[tail(hi,lo)], 'pair':[tail(d,c),tail(b,a)], 'hook':[hook], 'bar':[bar]}
    right = {'head':[head], 'double':[outside,inside], 'up':[up], 'down':[turn(up,False)]}
    for name,v in list(left.items()):
        right[name] = [turn(t) for t in v]
    for name,v in list(right.items()):
        left[name] = [turn(t) for t in v]
    return left,right


def join(left,right,width):
    """Walk the boundary, crossing the straight span at matching y levels."""
    unused = {chain[0][1]:chain for chain in left+[move(r,width-1000) for r in right]}
    if len(unused)!=len(left)+len(right):
        raise ValueError('Duplicate rail')
    while unused:
        first = next(iter(unused))
        rows = list(unused.pop(first))
        while rows[-1][-1]!=first:
            rows.extend(unused.pop(rows[-1][-1]))
        yield rows


def accent_end(rows, side):
    # Remove only the vertical closing edge at the attachment. Rotate an
    # existing outline around that seam without fitting or splitting curves.
    starts=[r[-2:] for r in rows]
    for i,pt in enumerate(starts):
        if pt[0]==starts[i-1][0]==side and len(rows[i])==2:
            chain = rows[i:]+rows[:i]
            # The closing point may be explicit. It becomes an internal
            # zero-length line after rotation unless it is removed here.
            chain = [r for j,r in enumerate(chain)
                     if not j or len(r)!=2 or r!=chain[j-1][-2:]]
            while len(chain[1])==2 and chain[1][1]==chain[0][1]:
                chain=chain[1:]
            while len(chain[-1])==2 and chain[-2][-1]==chain[-1][1]:
                chain=chain[:-1]
            return chain
    raise ValueError('Missing accent connector')


def apply(glyphs, paths, hints, construction):
    single,twin = profiles(glyphs,paths)
    left,right = ends(single,twin)
    variants = construction['horizGlyphVariants']
    assemblies = construction['horizGlyphAssembly']
    made = set()
    def put(name,width,contours,bands):
        if name in made:
            raise ValueError(name)
        made.add(name)
        pen = BoundsPen(None)
        pieces=[]
        count=0
        for j,rows in enumerate(contours):
            key='math-arrow/'+name+'/'+str(j)
            commands=[]
            for i,r in enumerate(rows):
                op = 'M' if not i else 'C' if len(r)==6 else 'L'
                commands.append((op,r))
                if not i: pen.moveTo(r)
                elif op=='C': pen.curveTo(r[:2],r[2:4],r[4:])
                else: pen.lineTo(r)
            pen.closePath()
            paths[key]=commands
            pieces.append([key,0,0])
            count+=len(rows)
        glyphs[name]=[width,round(pen.bounds[0]),pieces]
        hints[name]={'commands':count,'h':[[y,t-y] for y,t in zip(bands[::2],bands[1::2])],'v':[]}
    def segment(name):
        (key,x,y), = glyphs[name][2]
        return move([pts for op,pts in paths[key]],x,y)
    for base in ACCENTS:
        (first,ext,last),_ = assemblies[base]
        start=accent_end(segment(first[0]),first[-1])
        end=move(accent_end(segment(last[0]),0),1000-last[-1])
        bands=sorted((start[0][-1],start[-1][-1]))
        items=[]
        for w in WIDTHS:
            if w < first[-1]+last[-1]-min(first[3],last[2]): continue
            name=f'{base}.w{w}'
            put(name,w,join([start],[end],w),bands)
            items.append([name,w])
        variants[base]=items
    # Assembly end advances include their side bearings. A full connector
    # is straight on BOTH edges, including when the hook is the left end.
    endpoint = {
      ('tail',0):'arrowright.tl', ('tail',1):'arrowleft.tl',
      ('pair',0):'arrowdblright.tl', ('pair',1):'arrowdblleft.tl',
      ('head',0):'arrowleft.hd', ('head',1):'arrowright.hd',
      ('double',0):'arrowdblleft.hd', ('double',1):'arrowdblright.hd',
    }
    for extender,bands in [('uniE010',single),('uniE011',twin)]:
        put(extender,200,[[(0,b),(0,a),(200,a),(200,b)] for a,b in zip(bands[::2],bands[1::2])],bands)
    for base,l,r,longer in SPECS:
        bands=twin if l in ('pair','double') else single
        a,b=left[l],right[r]
        natural=glyphs[base][0]
        put(base,natural,join(a,b,natural),bands)
        if longer:
            put(longer,glyphs[longer][0],join(a,b,glyphs[longer][0]),bands)
        parts=[]
        for side,role,chains in [(0,l,a),(1,r,b)]:
            key=endpoint.get((role,side),base+('.rt' if side else '.lf')+'Ext')
            width={'tail':300,'pair':300,'hook':550,'bar':300}.get(role,500)
            if key not in made:
                z=[]
                for chain in chains:
                    if side:
                        z.append([(0,chain[0][1])]+move(chain,width-1000)+[(0,chain[-1][-1])])
                    else:
                        z.append([(width,chain[0][1])]+chain+[(width,chain[-1][-1])])
                # Close each rail separately across its own thickness.
                # Closing the outside and inside separately would leave
                # coincident opposite edges through the white channel.
                if role=='double':
                    z=[z[0]+z[1]]
                put(key,width,z,bands)
            parts.append([key,0,70*side,70*(1-side),width])
        parts.insert(1,['uniE011' if bands==twin else 'uniE010',1,200,200,200])
        assemblies[base]=[parts,0]
        # Keep text extraction stable at every width. The long Unicode
        # series reuses the same pieces and hints with its own glyph names.
        by_width = {natural:base}
        if longer:
            by_width[glyphs[longer][0]]=longer
        for series in (base,longer):
            if not series:
                continue
            minimum=glyphs[series][0]
            items=[[series,minimum]]
            for w in WIDTHS:
                if w<=minimum:
                    continue
                name=f'{series}.w{w}'
                if w in by_width:
                    original=by_width[w]
                    glyphs[name]=glyphs[original]
                    hints[name]=hints[original]
                    made.add(name)
                else:
                    put(name,w,join(a,b,w),bands)
                    by_width[w]=name
                items.append([name,w])
            variants[series]=items
            assemblies[series]=assemblies[base]
    return made

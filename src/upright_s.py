"""The upright lowercase s. Coordinates are in the font's own design space.

The two sides of the broad pen turn in opposite directions. At the waist,
each edge passes through its own inflection on a common writing slope.
Closed joins and terminal cuts have different continuity requirements.
"""
from math import hypot
from family import Part, original, profile_for, inventory, bounds, build, linked, transform, shift, q


def beaks(rows):
    """Recover the two chisel cuts, the rakes and the scallop under the foot."""
    lines = [(prev[-2:], tip, end) for prev, tip, end in zip(rows, rows[1:], rows[2:])
             if len(tip) == len(end) == 2 and len(prev) == 6]
    if len(lines) != 2:
        raise ValueError('Expected a wedge at either end of s')
    top, bottom = sorted(lines, key=lambda z: -z[1][1])
    return top, bottom


def bend(x, y, end, radius, reach, reverse=False):
    """A quarter turn between two extrema. Retain the two different radii."""
    u, v = end
    if reverse:
        return [x, y+(v-y)*radius, u+(x-u)*reach, v, u, v]
    return [x+(u-x)*reach, y, u, v+(y-v)*radius, u, v]


def spine(a, b, point, slope, into, out):
    """Both handles meet the waist tangent. Intersect it with the two
    pole tangents to make the curvature fall to zero at the inflection.
    """
    x, y = point
    def ray(u):
        return [u, y+slope*(x-u)]
    p, r = a[0], b[0]
    return [ray(p)+ray(x+(p-x)*into)+[x, y],
            ray(x+(r-x)*out)+ray(r)+list(b)]


def contour(model, old, ref):
    left, low, right, high = model['box']
    w, h = right-left, high-low
    def point(rx, ry):
        return [round(left+rx*w), round(low+ry*h)]
    center = .5*(left+right)
    slope = model['slope']
    top, bottom = beaks(old.rows)
    def beak(source, tip):
        x, y = source[1]
        return [[tip[0]+p[0]-x, tip[1]+p[1]-y] for p in source]
    a, b, c = beak(top, [right-model['setback'], top[1][1]+model.get('tipY',0)])
    d, e, f = beak(bottom, [left+model['inset'], bottom[1][1]])
    if 'tipScale' in model:
        a[0]=b[0]+round(model['tipScale']*(a[0]-b[0]))
        d[0]=e[0]+round(model['tipScale']*(d[0]-e[0]))
    upper, lower = model['bowl']
    hair, foot = model['hair']
    outer_left = [left,0]
    outer_right = [right,0]
    in_left = [left+upper,round(low+model['throat'][0]*h)]
    in_right = [right-lower,round(low+model['throat'][1]*h)]
    crest = point(.533,1)
    base = point(.465,0)
    it = [round(center-.022*w),high-hair]
    ib = [round(center-.012*w),low+foot]
    half = .5*model['pen']*hypot(1,slope)
    cy = round(low+h*model['waist'])
    hi = (round(center+.038*w),cy+half-.038*w*slope)
    lo = (round(center-.047*w),cy-half+.047*w*slope)
    # Put the two outside poles between the waist tangent and the
    # extrema of the ovals. Keep both shoulders generous in heavy cuts.
    outer_right[1] = round((cy+half-(right-center)*slope+.495*low)/1.495)
    outer_left[1] = round((cy-half+(center-left)*slope+.491*high)/1.491)
    z = [base]
    spans = []
    ends = {}
    def put(label, *edges, source=ref):
        start=len(z)
        z.extend(edges)
        ends[label]=len(z)-1
        spans.append((source,start,len(z),label))
    put('outer lower bowl',bend(*base,outer_right,.515,.556))
    put('upper edge of spine',*spine(outer_right,in_left,hi,slope,.487,.439))
    put('inner crown',bend(*in_left,it,.557,.563,True))
    def return_to_tip(p,t):
        x,y=p
        u,v=t
        return [x+.43*(u-x),y, u+.157*(x-u),v+.505*(y-v),u,v]
    put('upper bracket',return_to_tip(it,a))
    put('upper cut and face',b,c,source=old.id)
    x,y=crest
    put('outer crown',[c[0]-.34*(c[0]-x),c[1]+.67*(y-c[1]),x+.325*(c[0]-x),y,x,y],
        bend(*crest,outer_left,.515,.556))
    put('lower edge of spine',*spine(outer_left,in_right,lo,slope,.486,.445))
    put('inner lower bowl',bend(*in_right,ib,.558,.573,True))
    put('lower bracket',return_to_tip(ib,d))
    put('lower cut and face',e,f,source=old.id)
    # The little rise inside the foot belongs to Intreccio. Carry it
    # intact, and let the longer base run out to a horizontal tangent.
    spur, = [row for prev,row in zip(old.rows,old.rows[1:]) if prev==bottom[2]]
    lip = transform([spur],f[0]-bottom[2][0],f[1]-bottom[2][1])[0]
    put('foot serif rise',lip,source=old.id)
    x,y=lip[-2:]
    run=base[0]-x
    put('base return',[x+run*.29,y,base[0]-run*.44,low,*base])
    # Endpoints are named in this construction. No host glyph point
    # number is used to find an extremum or to seat a terminal.
    joins = [('outer lower bowl',1,1), ('upper edge of spine',1,0),
             ('inner crown',0,.32), ('outer crown',1,1),
             ('lower edge of spine',1,0), ('inner lower bowl',0,.33),
             ('foot serif rise',0,0), ('base return',0,1)]
    pairs=[(ends[k],ends[k]+1 if ends[k]+1<len(z) else 1,axis,bias)
           for k,axis,bias in joins]
    crown=ends['outer crown']
    fair(z, pairs+[(crown-1,crown,0,.64)])
    return Part(z,'upright s',(ref,*old.parents),tuple(spans))

def fair(z, joins):
    """Balance one-sided curvature at horizontal/vertical extrema.
    Use handle lengths on the beaks and bowls. Preserve the straight
    tangent across both inflections and the little serif at the foot.
    """
    for _ in range(9):
        for prev, nxt, axis, bias in joins:
            tip=z[prev][-2:]
            a,b=z[prev],z[nxt]
            # In (1, 0) or (0, 1) coordinates, 3/2 times end curvature
            # is the far handle's normal distance over squared near reach.
            ha=a[2+axis]-tip[axis]
            hb=b[axis]-tip[axis]
            assert ha*hb<0
            ca=abs(a[1-axis]-tip[1-axis])
            cb=abs(b[3-axis]-tip[1-axis])
            ratio=(ca/cb)**.5*abs(hb/ha)
            a[2+axis]=tip[axis]+ha*ratio**bias
            b[axis]=tip[axis]+hb*ratio**(bias-1)


def fitted(donor, target, label):
    from family import positioned
    a,b,c,d = bounds(donor.rows)
    l,y,r,t = target
    sx,sy=(r-l)/(c-a),(t-y)/(d-b)
    dx,dy=l-sx*a,y-sy*b
    return Part(transform(donor.rows, dx,dy,sx,sy),label,donor.parents,donor.spans,
                placement=positioned(donor,dx,dy,sx,sy))


def cut_at_x(start, arc, x):
    """Split a monotone cubic where a stroke interrupts its visible edge."""
    from fontTools.misc.bezierTools import splitCubicAtT
    assert min(start[0],arc[-2]) < x < max(start[0],arc[-2])
    points=[start,*zip(arc[::2],arc[1::2])]
    lo,hi=0.,1.
    for _ in range(36):
        mid=(lo+hi)/2
        head,tail=splitCubicAtT(*points,mid)
        if (tail[0][0]<x)==(start[0]<arc[-2]):lo=mid
        else:hi=mid
    return [v for p in head[1:] for v in p],[v for p in tail[1:] for v in p]


def visible_arcs(base, result):
    """Match the two ends of the retained path at any contour seam."""
    from math import dist
    z=base.rows
    p=result.rows
    limit=len(p)+int(p[-1][-2:]!=p[0])
    used={i for _,a,b,_ in result.spans for i in range(a,b)}
    arcs=[]
    for i in range(1,limit):
        if i in used:continue
        start=p[i-1][-2:]
        end=p[i%len(p)][-2:]
        candidates=[j for j in range(1,len(z))
                    if dist(start,z[j-1][-2:])<.04 or dist(end,z[j][-2:])<.04]
        if i==len(p) and not candidates and min(start[1],end[1]) < -27:
            arcs.append((result.spans[0][0],i,i+1,"cedilla neck"))
            continue
        j,=candidates
        owner,_,_,role=next(c for c in base.spans if c[1]<=j<c[2])
        if dist(start,z[j-1][-2:])>.04 or dist(end,z[j][-2:])>.04:
            role+=' to neck'
        if arcs and arcs[-1][2:]==(i,role):
            arcs[-1]=(owner,arcs[-1][1],i+1,role)
        else:arcs.append((owner,i,i+1,role))
    return tuple(arcs)


def hook(base, old, left):
    """Keep the original hook below its two tangent rails. Both branches
    meet the true outer curve. There is no interior cap to peek through.
    """
    z=old.rows
    below=[i for i,r in enumerate(z) if r[-1]<-45]
    first,last=min(below),max(below)
    assert last-first>=4 and first>0
    row=z[first:last+1]
    l,b,r,t=bounds(base.rows)
    s=base.rows
    if left:
        _,(x,y),(u,v)=beaks(s)[1]
        dx=x+(u-x)*(row[0][-1]-y)/(v-y)-row[0][-2]
        foot=transform([row[0][-2:],*row[1:]],dx)
        foot[1][0]=x+(u-x)*(foot[1][1]-y)/(v-y)
        _,j,_,_ = next(a for a in base.spans if a[-1]=='lower cut and face')
        _,k,_,_ = next(a for a in base.spans if a[-1]=='base return')
        head,tail=cut_at_x(s[k-1][-2:],s[k],foot[-1][-2])
        rows=s[:j+1]+foot+[head[-2:],tail]
        spans=[(key,a,min(c,j+1),label) for key,a,c,label in base.spans if a<=j]
        spans.extend([(old.id,j+1,len(rows)-1,'descending retroflex hook'),
                      (base.parents[1],len(rows)-1,len(rows),'restricted base return')])
    else:
        dx=round(r-.135*(r-l)-row[-1][-2])
        foot=transform([row[0][-2:],*row[1:]],dx)
        _,j,_,_ = next(a for a in base.spans if a[-1]=='outer lower bowl')
        head,_=cut_at_x(s[j-1][-2:],s[j],foot[0][0])
        end,tail=cut_at_x(s[j-1][-2:],s[j],foot[-1][-2])
        rows=s[:j]+[head]+foot+[end[-2:],tail]+s[j+1:]
        gap=len(foot)+2
        spans=[(key,a+gap,c+gap,label) for key,a,c,label in base.spans if a>j]
        spans.extend([(old.id,j+1,j+gap,'descending palatal hook'),
                      (base.parents[1],j,j+1,'lower bowl into hook'),
                      (base.parents[1],j+gap,j+gap+1,'hook into bowl')])
    return Part(rows,'s with hook',(*base.parents,*old.parents),tuple(spans))


def ligature(base,old):
    """Reuse the loop and t between the two crown contacts. Fit the s
    underneath. The two contacts are branches, not a broken bowl.
    """
    z=old.rows
    if old.role=='t return':
        # The foot recipe moves the seam onto t. Return to the bottom
        # of s and keep the foot's independently addressable intervals.
        assert z[0]==z[-1][-2:]
        low=min((r for r in z[1:] if r[-2]<240),key=lambda r:r[-1])
        seam=z.index(low)
        z=[low[-2:]]+z[seam+1:]+z[1:seam+1]
    peak=max(i[-1] for i in z)
    xlimit=bounds(z)[2]*.39
    # The loop crosses the crown, rises, travels through the whole t
    # and returns from the left. Locate the two entry points from height.
    ia,ib=[i for i,a in enumerate(z) if a[-2]<xlimit and .55*peak<a[-1]<.69*peak
           and any(k[-1]>.7*peak for k in (z[i-1],z[i+1]))]
    apex=z[ia][-2:]
    entry=z[ib][-2:]
    s=fitted(base,[bounds(z)[0],bounds(z)[1],
                   max(r[-2] for r in z[:ia]),apex[1]],'s under bridge')
    crown,=[(a,b) for _,a,b,role in s.spans if role=='outer crown']
    i,j=crown
    top=s.rows[i][-2:]
    delta=top[0]-apex[0]
    arc=s.rows[i+1]
    contact,tail=cut_at_x(top,arc,entry[0]+delta)
    bridge=[r.copy() for r in z[ia+1:ib+1]]
    bridge[0][0]+=delta
    for k in (2,4):
        bridge[-1][k]+=contact[-2]-entry[0]
        bridge[-1][k+1]+=contact[-1]-entry[1]
    rows=s.rows[:i+1]+bridge+[tail]+s.rows[j:]
    extra=len(bridge)
    spans=[(old.id or old.parents[0],i+1,i+1+extra,'loop and linked t')]
    if old.role=='t return':
        origin=i+1+len(z)-1-seam-ia-1
        spans.extend((k,origin+a,origin+b,label) for k,a,b,label in old.spans)
    for key,a,b,role in s.spans:
        if role=='outer crown':
            spans.extend([(key,i,i+1,'crown into loop'),(key,i+1+extra,j+extra,'loop into crown')])
        else:
            shift=extra if a>=j else 0
            spans.append((key,a+shift,b+shift,role))
    return Part(rows,'joined st',(*s.parents,*old.parents),tuple(spans))


def construct(rid,spec):
    method=spec['method']
    old=original(rid)
    if method=='upright s':
        key=spec['profile']
        model=inventory()['profiles'][key]
        donor=old[0]
        if 'base' in spec:
            donor,=linked(spec['base'])
            donor.id=donor.parents[1]
        return [contour(model,donor,profile_for(key))]
    if method=='accented s':
        base=linked(spec['base'],'base s')
        marks=[shift(p,growth(spec)//2,role='upper mark' if bounds(p.rows)[1]>0 else 'lower mark')
               for p in old if bounds(p.rows)[1]>460 or bounds(p.rows)[3]<-30]
        if len(marks)+1!=len(old):
            raise ValueError('Check mark positions in '+rid)
        return base+marks
    donor,=linked(spec['base'])
    if spec.get('fitted'):
        import t_return
        old=t_return.construct(rid,spec)
    if method=='s ligature':
        return [ligature(donor, old[0])]
    if method=='hooked s':
        l,b,r,t=bounds(old[0].rows)
        x,_,u,_=bounds(donor.rows)
        return [hook(shift(donor,round((l+r-x-u)/2)),old[0],spec['side']=='left')]
    if method=='s in symbol':
        # Retain the hand-fitted slot beside the oblique rule or t.
        body=max(old,key=lambda p:bounds(p.rows)[0])
        x,y,r,t=bounds(body.rows)
        margin=spec.get('spread',0)
        return [fitted(donor,[x-margin,y,r+margin,t],'lowercase s') if p is body
                else shift(p,role=p.role if p.role=='t return' else role) for p,role in zip(old,spec['parts'],strict=True)]
    raise ValueError(method)


def growth(spec):
    return inventory()['profiles'][spec['s metrics']]['growth']


def advance_delta(spec):
    if 's metrics' not in spec:return 0
    extra=inventory()['profiles'][spec['s metrics']]['reserve'] if spec.get('overhang reserve') else 0
    return growth(spec)+extra


def fit_pairs(font,face,rows):
    """Set back the advance reserve in front of ordinary letters. The
    overhanging Bold AE foot needs its full space with kerning disabled.
    Optical adjustments are shared with NFD relatives. Keep any accent
    exceptions already included in individual lookups.
    """
    from fit import relatives
    spec=inventory()['bindings'].get(face+'/s')
    if not spec or spec['method']!='upright s':return
    reserve=advance_delta(spec)-growth(spec)
    group=relatives(font)
    forms=group['s']|{'s'}
    def add(left,right,d):
        if d:
            row=rows.setdefault(left,{})
            row[right]=row.get(right,0)+d
    if reserve:
        import unicodedata
        ordinary={g for cp,g in font.getBestCmap().items()
                  if cp<0x2000 and ('LATIN' in unicodedata.name(chr(cp),'')
                  or unicodedata.category(chr(cp))[0] in 'PN')}
        ordinary-=set(group['AE'])|{'AE','AEacute','AEmacron','uni01E2'}
        for a in sorted(forms):
            for b in sorted(ordinary):add(a,b,-reserve)
    # Open lower-left feet and top-right diagonals in the tighter cuts.
    cut=spec['profile'].split('.')[1]
    bold=face.endswith('-Bold')
    for left,right,delta in [('A','s',4 if bold or cut=='Display' else 0),
                             ('s','y',5 if bold else 0),
                             ('s','s',-2 if not bold else 0),
                             ('k','s',3 if cut=='Display' else 0),
                             ('K','s',3 if cut=='Display' else 0)]:
        for a in sorted(group[left]|{left}):
            for b in sorted(group[right]|{right}):add(a,b,delta)


def stems(rid, spec, result, prev):
    """Derive CFF hints from final extrema. No mask inherits a command
    index across a change of topology. Align a mark in its own y range.
    """
    from components import matching
    from fontTools.misc.roundTools import otRound
    count=sum(len(p.rows) for p in result)
    symbol=spec['method'] in ('s in symbol','payload') or spec.get('s symbol')
    if symbol:
        donor,=[p for p in result if p.role in ('enclosed s','lowercase s')]
    elif spec['method'] in ('hooked s','s ligature'):
        donor,=linked(spec['base'])
        if spec['method']=='hooked s':
            donor=shift(donor,bounds(result[0].rows)[0]-bounds(donor.rows)[0])
        if spec['method']=='s ligature':
            left,bottom,right,top=bounds(result[0].rows)
            z=result[0].rows
            first=next(a for _,a,b,k in result[0].spans if k=='loop and linked t')
            donor=fitted(donor,[left,bottom,max(r[-2] for r in z[:first]),z[first-1][-1]],'s')
    else:
        face=rid.split('/')[0]
        donor=build(rid if spec['method']=='upright s' or spec.get('s direct')
                    else face+'/s')[0]
    z=donor.rows
    l,b,r,t=map(otRound,bounds(z))
    def end(role):
        k,=[stop-1 for _,start,stop,name in donor.spans if name==role]
        return tuple(map(otRound,z[k][-2:]))
    li=end('upper edge of spine')[0]
    ri=end('lower edge of spine')[0]
    h=[[b,end('inner lower bowl')[1]-b],[end('inner crown')[1],t-end('inner crown')[1]]]
    v=[[l,li-l],[ri,r-ri]]
    if symbol:
        # The letter and its frame have unrelated stems. Switch at the
        # live moveto instead of applying the small letter's hints to a ring.
        rest=[p for p in result if p is not donor]
        x={otRound(r[-2]) for p in rest for r in p.rows}
        y={otRound(r[-1]) for p in rest for r in p.rows}
        hh=matching(prev['h'],y)
        vv=matching(prev['v'],x)
        axes=[sorted(set(map(tuple,ls))) for ls in (hh+h,vv+v)]
        def mask(horizontal,vertical):
            return [i for i,s in enumerate(axes[0]) if list(s) in horizontal]+[
                len(axes[0])+i for i,s in enumerate(axes[1]) if list(s) in vertical]
        masks=[]
        pos=0
        for p in result:
            active=mask(h,v) if p is donor else mask(hh,vv)
            if not masks or active!=masks[-1][-1]:masks.append([pos,'hint',active])
            pos+=len(p.rows)
        return dict(commands=count,h=axes[0],v=axes[1],masks=masks)
    if spec['method'] in ('s ligature','hooked s') or rid.endswith('/scedilla'):
        # Clipping can remove a pole or the low point.
        x={otRound(row[-2]) for p in result for row in p.rows}
        y={otRound(row[-1]) for p in result for row in p.rows}
        v=matching(v,x)
        h=matching(h,y)
        for a,d in matching(prev['h'],y):
            if (a+d<b or a>t) and all(a+d<i or a>i+j for i,j in h):h.append([a,d])
        if spec['method']=='s ligature':
            v.extend([a,d] for a,d in matching(prev['v'],x) if a>r)
    for p in result[1:]:
        l0,b0,r0,t0=map(otRound,bounds(p.rows))
        if t0<b-5 or b0>t+5:
            for a,d in prev['h']:
                if d>0 and b0<=a<a+d<=t0 and all(a+d<i or a>i+j for i,j in h):
                    h.append([a,d])
    return dict(commands=count,h=sorted(h),v=sorted(v))


def centers(face):
    return {key.split('/')[1]:growth(spec)//2 for key,spec in inventory()['bindings'].items()
            if key.startswith(face+'/') and 's metrics' in spec}


def place_anchors(font):
    """Move the original anchor system once. Right-edge seats are made
    afterwards, from the new extremum in compiler.text_symbols."""
    shifts=centers(font['name'].getDebugName(6))
    seen=set()
    for lookup in font['GPOS'].table.LookupList.Lookup:
        for st in lookup.SubTable:
            st=getattr(st,'ExtSubTable',st)
            if not hasattr(st,'BaseCoverage'):continue
            for g,row in zip(st.BaseCoverage.glyphs,st.BaseArray.BaseRecord):
                if g not in shifts:continue
                for a in row.BaseAnchor:
                    if a and id(a) not in seen:
                        a.XCoordinate+=shifts[g]
                        seen.add(id(a))


def symbol_anchors(font, bases):
    for g,dx in centers(font['name'].getDebugName(6)).items():
        if g in bases:
            for i in range(0,6,2):bases[g][i]+=dx


def math_anchors(face, accents, corners):
    for g,dx in centers(face).items():
        if g in accents:
            x,_,r,_=bounds(build(face+'/'+g)[0].rows)
            accents[g]=round((x+r)/2)
        if g in corners:
            # The crown now reaches closer to the advance, particularly
            # in the two script sizes. Retire some of the right-side tuck.
            for k in ('TopRight','BottomRight'):
                if k in corners[g]:
                    heights,values=corners[g][k]
                    assert not heights and len(values)==1
                    values[0]=min(0,values[0]+(7 if k=='TopRight' else 3))


def neck_seats(font):
    """Seat a raw combining cedilla under upright s, including U+1D42C.
    The mark has positive overlap. Put its cut inside the lower hairline,
    using the real width of the upright or sloping mark from this file.
    """
    from fontTools.otlLib.builder import buildAnchor,buildMarkBasePosSubtable
    from outlines import path
    face=font['name'].getDebugName(6)
    keys=inventory()['bindings']
    mark,=build(face+'/uni0327')
    p,q=mark.rows[0],mark.rows[-1][-2:]
    assert p[1]==q[1] and q[0]>p[0]
    anchor=round((p[0]+q[0])/2)
    bases={}
    for g in ('s','u1D42C','s.s','s.ss','u1D42C.s','u1D42C.ss','u1D42C.sb','u1D42C.eb'):
        rid=face+'/'+g
        if 's metrics' not in keys.get(rid,{}):continue
        b,=build(rid)
        j,=[i for _,i,_,n in b.spans if n=='outer lower bowl']
        x,y=b.rows[j-1][-2:]
        top=round(y+min(16,inventory()["profiles"][keys[rid]["s metrics"]]["hair"][1]/2))
        x=round(x)
        ink=path([b.rows])
        assert all(ink.contains((x+i-anchor,top+dy)) for i in (p[0]-1,q[0]+1)
                   for dy in (-1,1)),rid
        bases[g]={0:buildAnchor(x,top)}
    return buildMarkBasePosSubtable({'uni0327':(0,buildAnchor(anchor,round(p[1])))},
                                    bases,font.getReverseGlyphMap())



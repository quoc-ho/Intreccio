"""Functional landmarks and shared construction of the family of threes.

The authored outer lobes, stress, height, top flag and bottom terminal
remain style-specific. The inner descent, wedge and return form one
continuous run. Find that run in drawing space, including across closure.
"""
from family import (q,placement,positioned,original,Part,transform,inventory,profile_for,linked,box,bounds,centered)
from outlines import segments,path,revised,span_by_location,parents
from math import hypot

def flipped(z):
    a=segments(z)
    return [a[-1][1][-2:]]+[r[2:4]+r[:2]+u if len(r)==6 else u for u,r in reversed(a)]

def rotate(z,start):
    edges=segments(z)
    i=next(i for i,(u,v) in enumerate(edges) if u==start)
    return [start]+[v for u,v in edges[i:]+edges[:i]]

def inside(z):
    l,b,r,t=bounds(z);w=r-l;h=t-b
    ends=[u for u,v in segments(z)]
    # The leftmost point in the waist selects the tongue. The lead-in
    # of the upper bowl and the crown of the lower bowl bracket it.
    tongue=min((u for u in ends if .33<(u[1]-b)/h<.62 and .09<(u[0]-l)/w<.55),
               key=lambda a:a[0])
    z=rotate(z,tongue)
    # The first inner apex following the wedge is a y maximum.
    lower=next(i for i,k in enumerate(z[:-1]) if i and k[-1]>=z[i-1][-1] and
               k[-1]>=z[i+1][-1] and k[-2]>tongue[0]+w*.085 and k[-1]<b+h*.69)
    bottom=next(i for i,k in enumerate(z[:-1]) if i>lower and k[-1]<b+h*.19 and
                k[-1]<=z[i+1][-1])
    # Start at the summit inside the upper bowl and retain the optical
    # character of its turn into the diagonal, even in a descending form.
    top=max(i for i,k in enumerate(z[:-1]) if i>bottom and k[-1]>b+h*.71 and
               k[-1]>=z[i+1][-1] and k[-1]>=z[i-1][-1])
    east=max(range(top,len(z)-1),key=lambda i:z[i][-2])
    if not east>top:raise ValueError('Upper counter has no return')
    old=[z[i][-2:] for i in (top,east,0,lower,bottom)]
    if not (.36*w<old[1][0]-l and old[1][1]>old[2][1] and
            old[3][0]>old[2][0] and old[4][1]<old[2][1]):
        raise ValueError(('Check three landmarks',old))
    return z,top,east,lower,bottom

def three(p,a,key):
    z=p.rows
    reverse=path([z]).clockwise
    if reverse:z=flipped(z)
    z,top,east,lower,bottom=inside(z)
    l,b,r,t=bounds(z);w=r-l;h=t-b
    # Radius and weight additions are design proportions. Register the
    # resulting drawing once on the CFF grid, after placing both handles.
    rad=a['radius']*h
    spread=a['spread']*w
    stem=a['ink']*w
    depth=a['depth']*h
    changes={top:(0,-depth*.62),east:(-stem,0),lower:(-stem*.3,-depth),
             bottom:(0,depth*.57)}
    side=max(range(lower+1,bottom),key=lambda i:z[i][-2])
    changes[side]=(-stem,0)
    def moved(i):
        dx,dy=changes.get(i,(0,0));px,py=changes.get(i-1,(0,0))
        row=z[i]
        if len(row)==2:return [row[0]+dx,row[1]+dy]
        a,b,c,d,e,f=row
        return [a+px,b+py,c+dx,d+dy,e+dx,f+dy]
    upper=moved(east);south=moved(lower)
    x,y=z[0];x-=spread
    u,v=upper[-2:];s,f=south[-2:]
    # Tangency at the east shoulder comes from the actual incoming
    # stroke. The tip is a rounded, oblique cut with a continuous sweep
    # into the lower lobe. The two diagonals have independent slopes.
    dx,dy=(u-upper[2],v-upper[3]) if len(upper)==6 else (0,-1)
    angle=a['slope']
    rad=min(rad,(s-x)*.338)
    y=min(y,f+rad*.32)
    lo=(x+1.30*rad,y-rad*.82)
    hi=(x+.61*rad,y+rad*.91)
    inv=hypot(dx,dy)
    lead=(v-hi[1])*.54/inv
    end=(u-hi[0])*.41
    k=(s-lo[0])*.38
    v0=max(.2,min(.64,(f-lo[1])/(s-lo[0])*1.12))
    steps=[[u+dx*lead,v+dy*lead,hi[0]+end,hi[1]+end*angle,*hi],
           [hi[0]-.45*rad,hi[1]-.45*rad*angle,x,y+.423*rad,x,y],
           [x,y-.68*rad,lo[0]-.57*rad,lo[1]-.57*rad*v0,*lo],
           [lo[0]+k,lo[1]+k*v0,s-k,f,s,f]]
    # Ensure that the departing flank of the lower bowl is tangent to
    # the crown, including a reduced form that had only a shallow cusp.
    rest=[moved(i) for i in range(lower+1,east+1)]
    if len(rest[0])==6:rest[0][1]=f
    z=transform([[u,v],*steps,*rest])
    if reverse:z=flipped(z)
    first=1 if not reverse else len(z)-4
    return Part(z,'three',(*p.parents,key),((key,first,first+4,'inner diagonal and wedge'),))

def five(p,key,a):
    # A straight flag ends in a rising terminal. Replace the bumpy crown
    # between the rising edge and the level bar with a single short turn
    # and one eased transition into the bar.
    l,b,r,t=bounds(p.rows);w=r-l;h=t-b
    edges=segments(p.rows)
    bar=max(((u,v) for u,v in edges if abs(v[-1]-u[1])<.009*h
             and v[-1]>t-.1*h and u[0]>v[-2]),key=lambda pair:pair[0][0]-pair[1][-2])
    z=rotate(p.rows,bar[0])
    i=max(i for i,k in enumerate(z[:-1]) if k[-1]<t-.045*h and k[-2]>l+w*.65)
    x,y=z[i][-2:]
    bx,by=z[0];drop=t-by
    if drop<=0 or x<=bx:raise ValueError('No five terminal')
    # Keep the authored cut at the end of the flag. Its crown rolls
    # over with matching tangents and no reverse step.
    dx=x-z[i-1][-2];dy=y-z[i-1][-1]
    if len(z[i])==6:dx=x-z[i][2];dy=y-z[i][3]
    if dy<=0:raise ValueError('Unexpected five ascender')
    slope=max(-.2,min(.44,dx/dy))
    t=by+drop*a['rise']
    cap=y+a['terminal']*(t-y)
    u=x+(cap-y)*slope
    nose=u-min((x-bx)*.28,.021*h)
    trail=(nose-bx)*.41
    z=z[:i+1]+[[u,cap],[u+(t-cap)*slope*.63,cap+(t-cap)*.63,nose+(u-nose)*.71,t,nose,t],
               [nose-trail,t,bx+trail,by,bx,by]]
    return Part(transform(z),'five flag',(*p.parents,key),((key,i+1,i+4,'rising flag terminal'),))

def compose_figure(rid,spec):
    method=spec['method']
    if method=='payload':return payload(rid,spec)
    ref=spec['profile'];key=profile_for(ref)
    a=inventory()['profiles'][ref]
    p,=original(rid)
    if method=='three':return [three(p,a,key)]
    if method=='five':return [five(p,key,a)]
    if method=='seven':return [seven(p,a,key)]
    raise KeyError(method)

def seven(p,a,key):
    """Continue the diagonal down to a single quiet, rounded cut."""
    z=p.rows
    l,b,r,t=bounds(z);h=t-b
    edges=segments(z)
    before=next(u for u,v in edges if u[1]>b+h*.62 and v[-1]<b+h*.14 and len(v)==2)
    z=rotate(z,before)
    after=next(i for i,v in enumerate(z) if i>1 and v[-1]>b+h*.62 and len(v)==2 and z[i-1][-1]<b+h*.14)
    def at(y,u,v):
        x=u[-2]+(v[-2]-u[-2])*(y-u[-1])/(v[-1]-u[-1])
        return x
    left=lambda y:at(y,z[0],z[1])
    right=lambda y:at(y,z[after-1],z[after])
    w=right(b)-left(b)
    if w<20 or w>160:raise ValueError('Check downstroke width')
    y=b+min(w*.31,a*h)
    if y-b<4:raise ValueError('Check foot depth')
    c=(y-b)*.43+b
    z=[z[0],[left(y),y],[left(c),c,left(b)+.065*w,b,left(b)+.28*w,b],
       [left(b)+.64*w,b],[left(b)+.87*w,b,right(c),c,right(y),y],*z[after:]]
    return Part(transform(z),'seven diagonal',(*p.parents,key),((key,2,5,'seven foot'),))

def payload(rid,spec):
    """Place cut-specific letters or figures in a fixed frame. Reverse the
    winding when set white on a disc. A repeated digit has its own matrix.
    """
    cx=cy=0
    owners=()
    if 'enclosureFrom' in spec:
        # A live frame supplies the origin for the local letter matrix.
        # Only the two ring contours participate, independently of the
        # donor's own letter and its optical placement.
        from family import build
        frame=[Part(p.rows,p.role,(p.id,),p.spans,placement=placement(spec["enclosureFrom"],p.id))
               for p in build(spec['enclosureFrom']) if p.role=='enclosure']
        if len(frame)!=2 or len({path([p.rows]).clockwise for p in frame})!=2:
            raise ValueError('Expected one ring and one counter for '+rid)
        l,b,r,t=box(frame)
        cx,cy=(l+r)/2,(b+t)/2
        owners=parents(*frame)
    else:
        frame=[p for p in original(rid) if p.id in spec['frame']]
        if not frame:raise ValueError('No enclosure for '+rid)
    role='radical' if spec['items'][0][1].startswith('root index') else 'enclosure'
    if spec['items'][0][1].startswith('numerator'):role='fraction slash'
    out=[Part(p.rows,role,p.parents,p.spans,placement=p.placement) for p in frame]
    offset=(0,0)
    if 'profile' in spec:
        ref=spec['profile']
        profile=inventory()['profiles'][ref]
        offset=profile['offset']
        if 'optics' in profile:
            from sources import style
            cut,_=style(rid.split('/')[0])
            extra=profile['optics'].get(cut,(0,0))
            offset=(offset[0]+extra[0],offset[1]+extra[1])
        owners+=(profile_for(ref),)
    for item in spec['items']:
        src,role=item[:2]
        ink=linked(src)
        if len(item)==3:
            # A circled letter has only a size and an optical centre.
            # The same optical centre works for ink and knockout. Measure
            # the live curves, including off-axis extrema and the tail.
            sx=sy=item[2]
            x,y=centered(frame,ink,sx,sy)
            owners+=parents(*frame)
        else:
            sx,sy,x,y=item[2:]
            x+=cx
            y+=cy
        x+=offset[0]
        y+=offset[1]
        for p in ink:
            z=transform(p.rows,x,y,sx,sy)
            spans=p.spans
            if spec.get('reverse'):
                z=flipped(z)
                # MoveTo is not an edge. Reverse edge numbers before
                # dropping any explicit line that returns to the start.
                spans=tuple((key,len(z)-stop+1,len(z)-max(start,1)+1,label)
                            for key,start,stop,label in spans if stop>1)
                if spec.get('implicit') and z[-1]==z[0]:
                    # A straight closing edge can be implicit in a CFF path.
                    z.pop()
            out.append(Part(z,role,(*p.parents,*owners),spans,
                            placement=positioned(p,x,y,sx,sy,spec.get('reverse'))))
    return out


def tabular_hints(face, glyphs, hints):
    """Place a copied oldstyle figure's final hint program in its column.

    Do this after constructing the proportional source. Its final masks and
    flex positions belong to precisely the same contour sequence. The column
    keeps its own advance and optical fit, including asymmetric sidebearings.
    """
    lining_one_hints(face, hints)
    for glyph in glyphs:
        if not glyph.endswith('.taboldstyle'):
            continue
        spec = inventory()['bindings'].get(face + '/' + glyph)
        if not spec or spec['method'] != 'copy':
            continue
        donor = glyph.removesuffix('.taboldstyle') + '.onum'
        dx, dy = spec['offset']
        if spec['base'] != face + '/' + donor or dy or dx != int(dx):
            raise ValueError('Check oldstyle figure placement ' + face + '/' + glyph)
        record = hints[donor]
        hints[glyph] = dict(record, v=[[x+dx,w] for x,w in record['v']])


def lining_one_hints(face, hints):
    """The serifed upright one shares a single stem in text and math."""
    from family import build
    from fontTools.misc.roundTools import otRound
    for name in ('one', 'one.pnum', 'u1D7CF'):
        key = face + '/' + name
        spec = inventory()['bindings'].get(key, {})
        if spec.get('role') != 'lining one':
            continue
        part, = build(key)
        # Recover the actual pair of long vertical edges after placement.
        a, b = sorted(otRound(q[0]) for p, q in zip(part.rows, part.rows[1:])
                      if len(q) == 2 and p[-2] == q[0] and abs(p[-1] - q[1]) > 300)
        hints[name] = dict(commands=len(part.rows), h=[], v=[[a, b-a]])

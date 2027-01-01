"""Symbols with multiple owners. All dimensions are native font units.

The composition order is significant. A currency sign consumes a finished
letter. A double quote consumes one finished, positioned quote twice.
Neither method edits the letter or single quote in place.
"""
import math
from family import (Part,transform,original,linked,shift,build,q,bounds,box,
                    inventory,profile_for,placement,positioned,centered)
from outlines import (path,contours,parents,merge,circle,rect,stroke,segments,
                      span_by_location,revised)

def star(a,key):
    # Make the bisector of each valley a reflection axis. Two cubics turn
    # over the tip and two continue into the next valley without a flat.
    x,y,r,h,t=a
    z=[];spans=[]
    for j in range(5):
        angle=j*math.tau/5
        def xy(u,v):
            return [x+u*math.cos(angle)-v*math.sin(angle),
                    y+u*math.sin(angle)+v*math.cos(angle)]
        w=h*math.sin(math.pi/5)
        b=h*math.cos(math.pi/5)
        if not j:z.append(xy(w,b))
        first=len(z)
        z.extend([xy(w*.73,b+.33*(r-b))+xy(t*1.33,r-t*2.6)+xy(t,r-t),
                  xy(t*.86,r-t*.33)+xy(t*.6,r)+xy(0,r),
                  xy(-t*.6,r)+xy(-t*.86,r-t*.33)+xy(-t,r-t),
                  xy(-t*1.33,r-t*2.6)+xy(-w*.73,b+.33*(r-b))+xy(-w,b)])
        spans.append((key,first,len(z),'radial arm'))
    return [Part(transform(z),'five radial arms',(key,),tuple(spans))]

def rings(a,key):
    # Three counters. The common lens is outside the ink of both annuli.
    x,y,d,r,weight=a
    def ring(c):
        return path([circle(c,y,r),circle(c,y,r-weight,True)])
    import pathops
    together=pathops.op(ring(x-d),ring(x+d),pathops.PathOp.UNION,
                        fix_winding=True,keep_starting_points=True,clockwise=False)
    result=[]
    for z in contours(together):
        spans=[]
        for side,c in [('left',x-d),('right',x+d)]:
            for label,k in [('inner',r-weight),('outer',r)]:
                def on(p):return abs(math.hypot(p[0]-c,p[1]-y)-k)<.08
                spans+=span_by_location(z,lambda a,b:on(a) and on(b[-2:]),key,side+' ring '+label)
        result.append(Part(z,'ring counter' if path([z]).clockwise else 'interlocked rings',
                           (key,),tuple(spans)))
    if len(result)!=4:raise ValueError('Ring separation would close the lens')
    return result

def yen_shoulders(z):
    """Keep each bracket tangent to the compressed diagonal.

    The fork falls inside the stem protection zone and the heads fall
    outside it. Their different scales rotate the two inner edges.
    Sliding the control parallel to the upper tangent preserves the
    curvature at the other end of the bracket.
    """
    forks=[]
    for i in range(2,len(z)-2):
        a,b,c,d=z[i-1:i+3]
        if (len(a)==len(d)==6 and len(b)==len(c)==2 and
            b[0]<a[-2] and b[0]>c[0] and min(a[-1],c[1])-b[1]>150 and
            z[i-2][-1]>a[-1] and d[-1]>c[1]):
            forks.append(i)
    if len(forks)!=1:raise ValueError("Missing interior fork on the yen")
    i=forks[0]
    for left in (True,False):
        if left:
            x,y=z[i+1]
            arc=z[i+2]
            u,v,r,s,l,h=arc
        else:
            arc=z[i-1]
            r,s,u,v,x,y=arc
            l,h=z[i-2][-2:]
        m=(x-z[i][0])/(y-z[i][1])
        n=(l-r)/(h-s)
        if abs(m-n)<.3 or not y<v<h or not y<s<h:
            raise ValueError('Unexpected bracket on the yen')
        # A and B measure the vertical runs to the tangent intersection.
        A=(l-x-n*(h-y))/(m-n)
        B=h-y-A
        lead=(u-x-n*(v-y))/(m-n)
        if not (0<lead<A and 0<h-s<B):
            raise ValueError('Reversed shoulder on the yen')
        # Keep a generous turn. If a control is very short or long,
        # compensate at the other end by the square root of the change
        # in normal distance, retaining the original curvature.
        a=min(.70*A,max(.49*A,lead))
        b=(h-s)*math.sqrt((A-a)/(A-lead))
        if b>.90*B:
            b=.90*B
            a=A-(A-lead)*(b/(h-s))**2
        start=[q(x+m*a),q(y+a)]
        finish=[q(l-n*b),q(h-b)]
        arc[:4]=start+finish if left else finish+start


def crossed(rid,spec,key,a):
    name=spec['sign']
    base=linked(spec['base'],name+' letter',*spec.get('offset',(0,0)))
    x,y,u,v=box(base);w=u-x;h=v-y
    def bar(z,role='transverse rule'):return Part(z,role,(key,))
    if name=='cent':
        low,high,slope,weight,middle,*fit=a
        if fit:
            for p in base:
                p.rows=transform(p.rows,(x+u)*(1-fit[0])/2,sx=fit[0])
            x,y,u,v=box(base);w=u-x
        cx=x+middle*w
        return merge(base,[bar(stroke(cx+(low-215)*slope,low,cx+(high-215)*slope,high,weight),
                               'crossing stem')],name)
    if name in ('baht','guarani'):
        fraction,weight,low,high=a
        if 'fit' in spec:
            # The Math sign has a narrower advance. Preserve the vertical
            # metrics and restore equal flank clearance about the local G.
            scale=spec['fit']
            for p in base:p.rows=transform(p.rows,(x+u)*(1-scale)*.5,sx=scale)
            x,y,u,v=box(base);w=u-x
        cx=x+fraction*w
        return merge(base,[bar(rect(cx-weight/2,low,weight,high-low,2),'crossing stem')],name)
    if name=='naira':
        weight,*levels=a
        return merge(base,[bar(rect(x+.027*w,b-weight/2,w*.946,weight,1)) for b in levels],name)
    if name=='lira':
        # Recover the visible left and right ends of sterling's bar from
        # its two horizontal runs. Bridge them in the hidden region and
        # use precisely those terminals again at the second height.
        runs=[]
        for u0,v0 in segments(base[0].rows):
            if not all(57 < yy < 110 for yy in (u0[1],v0[-1])):continue
            if not runs or runs[-1][-1][-2:]!=u0:runs.append([u0])
            runs[-1].append(v0)
        if len(runs)!=2:raise ValueError('Two exposed arms required '+rid)
        left,right=sorted(runs,key=lambda z:bounds(z)[0])
        if left[0][1]<=left[-1][-1] or right[0][1]>=right[-1][-1]:
            raise ValueError('Unexpected crossbar direction '+rid)
        repeat=transform(left+right,*a)
        return merge(base,[bar(repeat,'repeated bar')],name)
    if name=='colón':
        xx=x+w*.54
        return merge(base,[bar(rect(xx-a/2,y-66,a,h+132,3),'vertical rule')],name)
    if name=='peso':
        return merge(base,[bar(rect(x+.055*w,136-a/2,w*.835,a,1))],name)
    if name=='won':
        return merge(base,[bar(rect(x+w*.09,b-a/2,w*.82,a,2)) for b in (223,338)],name)
    if name=='yen':
        # A compact currency width. Condense about the local axis of
        # inclination. The vertical stem retains its own thickness.
        sx,slant,axis,thick,rule,target=a
        def adjust(xx,yy):
            t=xx-axis-slant*yy
            return q(target+slant*yy+t*sx+(1-sx)*max(-thick,min(thick,t)))
        for p in base:
            p.rows=[[v for xx,yy in zip(row[::2],row[1::2]) for v in (adjust(xx,yy),yy)]
                    for row in p.rows]
            p.parents+=(key,)
        if len(base)!=1:raise ValueError("Expected a single Y on the yen")
        yen_shoulders(base[0].rows)
        length=spec['length']
        return merge(base,[bar(rect(target+slant*b-length/2,b-rule/2,length,rule,1))
                           for b in (222,445)],name)
    if name=='prescription':
        return merge(base,[bar(stroke(x+.605*w,-47,x+1.046*w,233,a),'oblique rule')],name)
    if name=='response':
        # The lozenge is the upper terminal of the diagonal.
        z=transform([[250,-152],[542,297],[542,311,518,325,524,341],
              [535,367,556,407,573,410],[587,411,611,379,611,359],
              [611,340,600,319,588,300],[282,-171],[265,-197,235,-175,250,-152]],sx=a)
        return merge(base,[bar(z,'headed diagonal')],name)
    if name=='versicle':
        z=transform([[151,-52],[112,34,130,81,160,174],[288,503],
                     [295,521,295,528,264,549],[261,565,282,614,296,631],
                     [303,642,314,645,322,636],[337,621,353,591,353,578],
                     [353,556,341,529,331,502],[193,152],[170,92,151,48,186,-34],
                     [191,-46,187,-68,176,-78],[166,-89,157,-66,151,-52]],sx=a)
        # The added paths are built left edge first. Their winding is
        # independent of the base until the final union.
        return merge(base,[bar(z,'headed diagonal')],name)
    if name=='dong':
        return base+[bar(rect(x+7,y-91,w-10,a,1),'underline')]
    raise KeyError(name)

def fax(spec,key,a):
    # Advances and pair adjustments of the shaped small caps are stored
    # in the optical profile. The tests re-shape them at release time.
    scale,x,y,advance=a
    out=[]
    for src,step in zip(spec['letters'],advance,strict=True):
        for p in linked(src):
            z=transform(p.rows,x,y,scale,scale)
            out.append(Part(z,'small cap '+src.split('/')[1][0].upper(),(*p.parents,key),p.spans,
                            placement=positioned(p,x,y,scale,scale)))
        x+=scale*step
    return out

def swash(rid,spec,key):
    bowl=linked(spec['base'],'oval')
    p=max(original(rid),key=lambda p:bounds(p.rows)[2])
    a,b,c,d=box(bowl)
    # Locate the tail at the run beneath the baseline, not a path index.
    edges=segments(p.rows)
    tail=[(u,r) for u,r in edges if max(u[1],r[-1])<d*.1 and
          (min(u[1],r[-1])<-d*.065 or max(u[0],r[-2])>c)]
    if len(tail)<3:raise ValueError('Tail not found '+rid)
    start=next(u for u,r in tail if not any(k[-2:]==u for _,k in tail))
    z=[start]
    while tail:
        u,r=next(item for item in tail if item[0]==z[-1][-2:])
        tail.remove((u,r))
        z.append(r)
    # Extend into the lower black band. Only the contact with the oval
    # is clipped, leaving the long sweeps and tip at native scale.
    z[0]=[start[0]-48,start[1]+27]
    z[-1]=z[-1][:-2]+[z[-1][-2]-45,z[-1][-1]+17]
    # Treat the tail as a branch of the outer edge. A construction
    # overlap can reach past a thin lower stroke, especially in Display.
    # Cut the untouched O counter last, retaining its native owner.
    outer=[p for p in bowl if not path([p.rows]).clockwise]
    counters=[p for p in bowl if path([p.rows]).clockwise]
    if len(outer)!=1 or len(counters)!=1:raise ValueError('Expected a two-contour oval '+rid)
    joined=merge(outer,[Part(z,'swash',(*p.parents,key))],'oval and swash')
    if len(joined)!=1:raise ValueError('Disconnected swash '+rid)
    return joined+counters

def cross_rules(cx,cy,width,height,a,key):
    l,b,r,t=cx-width/2,cy-height/2,cx+width/2,cy+height/2
    sw,rw=a['stem'],a['rule']
    end=a['radius']
    # Trace one corner at a time. Concave and convex radii are independent.
    x0,x1=cx-sw/2,cx+sw/2;y0,y1=cy-rw/2,cy+rw/2
    pts=[(x0,b),(x1,b),(x1,y0),(r,y0),(r,y1),(x1,y1),
         (x1,t),(x0,t),(x0,y1),(l,y1),(l,y0),(x0,y0)]
    z=[];spans=[]
    for i,(x,y) in enumerate(pts):
        rad=a['join'] if x in (x0,x1) and y in (y0,y1) else end
        if not rad:
            z.append([x,y])
            spans.append((key,len(z),len(z)+1,'straight rule'))
            continue
        u,v=pts[i-1];c,d=pts[(i+1)%len(pts)]
        l1=math.hypot(x-u,y-v);l2=math.hypot(c-x,d-y)
        dx,dy=(x-u)/l1*rad,(y-v)/l1*rad
        tx,ty=(c-x)/l2*rad,(d-y)/l2*rad
        k=1-.55228474983
        z.extend([[x-dx,y-dy],[x-k*dx,y-k*dy,x+k*tx,y+k*ty,x+tx,y+ty]])
        spans.append((key,len(z)-1,len(z),'internal join' if rad==a['join'] else 'terminal turn'))
    return z,tuple(spans)


def operator(rid,spec,key,a):
    # Use a single rule end and a symmetric through-stem for text operators.
    # Math has separate axis, size and attachment requirements.
    name=spec['operator']
    parts=original(rid)
    if name=='asciitilde':
        # In both italics the crest, trough and outer approach share
        # a pen frame. Refit the inner turn and sweep for the light stroke.
        p,=linked(spec['base'])
        x,y,u,v=bounds(p.rows)
        run=u-x
        cut,entry,spine,exit,opposite,*back=p.rows[1:]
        if (len(cut)!=2 or len(opposite)!=2 or cut[1]!=y or opposite[1]!=v
                or len(back)!=3 or exit[-2:]!=[u,v] or spine[-1]!=y
                or abs(cut[0]-x-(u-opposite[0]))>1/64):
            raise ValueError('Check both level ends of the italic tilde')
        l,b,r,t=box(parts)
        width=r-l
        height,weight,tip=a['height'],a['weight'],a['cut']
        start,finish=a['sweep']
        scale=width/run
        crown=t-weight
        low=t-height
        crest=l+scale*(entry[-2]-x)
        trough=l+scale*(spine[-2]-x)
        # Retain the tip approach as a fraction of the pen weight.
        rise=weight*(entry[1]-y)/(v-entry[-1])
        half=[[l+tip,low],
              [l+tip+scale*(entry[0]-cut[0]),low+rise,
               l+scale*(entry[2]-x),crown,crest,crown],
              [crest+width*start,crown,trough-width*finish,low,trough,low],
              [l+scale*(exit[0]-x),low,l+scale*(exit[2]-x),
               low+height*(exit[3]-y)/(v-y),r,t]]
        # Rotate about the centre. Both level ends carry the same weight.
        z=[[l,low],*half,*transform(half,l+r,low+t,-1,-1)]
        spans=((spec['base'],0,len(z),'crest and trough proportions and terminal approach'),
               (key,0,len(z),'wave height, weight, cut and sweep'))
        return [Part(z,'optical tilde',(*parents(*parts,p),key),spans)]
    if name=='plusminus':
        p=max(parts,key=lambda p:bounds(p.rows)[3])
        b=min(parts,key=lambda p:bounds(p.rows)[3])
        up=linked(spec['base'],'raised plus')
        u=box(up);v=bounds(p.rows)
        top=shift(up[0],q((v[2]+v[0]-u[2]-u[0])/2),q(v[3]-u[3]))
        x,y,r,t=bounds(b.rows)
        return [top,Part(rect(x,y,r-x,t-y,a['radius']),'lower rule',(*b.parents,key))]
    if name=='plus':
        p=parts[0]
        l,b,r,t=bounds(p.rows)
        cx,cy=(r+l)/2,(b+t)/2
        z,spans=cross_rules(cx,cy,r-l,t-b,a,key)
        return [Part(z,'two crossed rules',(*p.parents,key),tuple(spans))]
    if name=='divide':
        p=max(parts,key=lambda p:bounds(p.rows)[2]-bounds(p.rows)[0])
        l,b,r,t=bounds(p.rows)
        rule=Part(rect(l,b,r-l,t-b,a['radius']),'division rule',(*p.parents,key))
        center=(l+r)/2
        dots=[]
        for dot in parts:
            if dot is p:continue
            x,y,u,v=bounds(dot.rows)
            dots.append(Part(circle(center,(y+v)/2,a['dot'],steps=8),'division dot',(*dot.parents,key)))
        return [rule,*dots]
    raise KeyError(name)


def fit_enclosed(rid,spec,profile,key):
    """Place a second enclosure's letter using both circles as reference frames.

    Ring origins are independent of the letter and of the advance. The R retains
    its donor's optical bias. The small translation clears the descending leg.
    """
    frame=[shift(p,role='enclosure') for p in original(rid) if p.id in spec['frame']]
    donor=build(spec['base'])
    rims=[p for p in donor if p.role=='enclosure']
    letter=[p for p in donor if p.role=='enclosed character']
    def center(parts):
        l,b,r,t=box(parts)
        if abs((r-l)-(t-b))>.125:raise ValueError('Expected circular frame '+rid)
        return (l+r)/2,(b+t)/2
    if len(frame)!=2 or len(rims)!=2 or len(letter) not in (1,2) or len(donor)!=len(letter)+2:
        raise ValueError('Unexpected enclosure '+rid)
    x,y=center(frame)
    a,b=center(rims)
    if 'height' in profile:
        # The phonogram symbol has one outer diameter and one P height
        # across Math sizes. Its stem and bowl come from the cut's text P.
        l,bottom,r,top=box(letter)
        if len(letter)!=1 or top<=bottom:raise ValueError(rid)
        s=profile['height']/(top-bottom)
        dx=dy=0
    else:
        if len(letter)!=2:raise ValueError(rid)
        s=profile['scale']
        dx,dy=profile['offset']
    basis=(*parents(*frame),spec['base'],*(p.id for p in rims),key)
    return frame+[Part(transform(p.rows,x+dx-a*s,y+dy-b*s,s,s),
                       p.role,(*basis,p.id),p.spans,
                       placement=placement(spec['base'],p.id,x+dx-a*s,y+dy-b*s,s,s)) for p in letter]

def compose_symbol(rid,spec):
    method=spec['method']
    ref=spec.get('profile')
    key=profile_for(ref) if ref else 'motifs.py#'+method
    a=inventory()['profiles'][ref] if ref else None
    if method=='reflection':
        # Reflect the complete form, including any internal positioning.
        # Reversal keeps exterior and hole winding consistent with CFF.
        from figures import flipped
        parts = linked(spec["base"])
        if spec.get("reverse_order"):
            # Preserve left-to-right contour order in multiple primes.
            parts.reverse()
        return [Part(flipped(transform(p.rows,spec['sumX'],sx=-1)),
                     'reflected '+p.role,p.parents,
                     placement=positioned(p,spec['sumX'],0,-1,1,True)) for p in parts]
    if method=='ideographic stop':
        # Use the local full stop twice, keeping the baseline and leaving
        # room on the right of both existing punctuation measures.
        from figures import flipped
        dot,=linked(spec['base'])
        l,b,r,t=bounds(dot.rows)
        if r-l!=t-b or not 0<2*a['stroke']<a['diameter']:
            raise ValueError('Unexpected ideographic stop proportions '+rid)
        result=[]
        for inner in (False,True):
            pad=a['stroke'] if inner else 0
            scale=(a['diameter']-2*pad)/(r-l)
            dx=a['left']+pad-l*scale
            dy=b+pad-b*scale
            rows=transform(dot.rows,dx,dy,scale,scale)
            result.append(Part(flipped(rows) if inner else rows,'enclosure',
                               (*dot.parents,key),
                               placement=positioned(dot,dx,dy,scale,scale,inner)))
        return result
    if method=='linked rings':
        # The three Math signs use the same optical diameter and inset.
        # Preserve both counters when welding the bridge across the gap.
        first,y,d,r,weight=a
        face,g=rid.split('/')
        from sources import placements
        x=placements(face,g)[0]/2
        left=first-d
        right=2*x-left
        if right-left<=2*r:raise ValueError('No room for bridge')
        loops=[]
        for side,center in [('left',left),('right',right)]:
            for inner in (False,True):
                z=circle(center,y,r-weight*inner,inner)
                label=side+(' counter' if inner else ' ring')
                loops.append(Part(z,label,(key,),((key,1,len(z),label),)))
        thick=round(weight*2/3) if spec['divider'] else weight
        edge=left+r-weight*.5
        lines=[Part(rect(edge,y-thick/2,2*(x-edge),thick),'bridge',(key,))]
        if spec['divider']:
            lines.append(Part(rect(x-weight/2,y-r,weight,2*r),'divider',(key,)))
        result=merge(loops,lines,'linked rings')
        if len(result)!=3:raise ValueError('Ring counter obstructed')
        return result
    if method=='separate rings':
        x,y,_,r,weight=a
        dx=spec['offsetX'];rx=spec['radiusX']
        divider=next(p for p in original(rid) if p.id==spec['divider'])
        l,b,u,t=bounds(divider.rows)
        x=(l+u)/2
        if dx-rx<.5*(u-l)+10:raise ValueError('Insufficient divider clearance')
        parts=[shift(divider,role='divider')]
        for sign in (-1,1):
            for inner in (False,True):
                z=circle(0,0,r-weight*inner,inner)
                ratio=(rx-weight*inner)/(r-weight*inner)
                parts.append(Part(transform(z,x+sign*dx,y,sx=ratio),
                                  'ring counter' if inner else 'separated ring',(key,)))
        return parts
    if method=='star':return star(a,key)
    if method=='rings':return rings(a,key)
    if method=='crossed':return crossed(rid,spec,key,a)
    if method=='fax':return fax(spec,key,a)
    if method=='letter group':
        parts=[]
        if 'slots' in spec:
            fitted=dict(zip(spec['slots'],spec['letters'],strict=True))
            # A flattened letter within an assembly can share its live
            # drawing. Keep the original placement, winding and order.
            seen=set()
            for slot in original(rid):
                src=fitted.get(slot.id)
                if not src:
                    parts.append(slot)
                    continue
                seen.add(slot.id)
                donor,=linked(src)
                x,y,r,t=bounds(slot.rows)
                l,b,u,v=bounds(donor.rows)
                sx,sy=(r-x)/(u-l),(t-y)/(v-b)
                if not (.7<sx<1.1 and .8<sy<1.1):raise ValueError('Check letter fit '+rid)
                z=transform(donor.rows,x-l*sx,y-b*sy,sx,sy)
                parts.append(Part(z,'letter '+src.split('/')[1],
                                  (*donor.parents,*slot.parents),donor.spans,
                                  placement=positioned(donor,x-l*sx,y-b*sy,sx,sy)))
            if seen!=set(fitted):raise ValueError('Missing fitted letter '+rid)
            return parts
        for src,sx,sy,x,y in spec['items']:
            for p in linked(src):
                parts.append(Part(transform(p.rows,x,y,sx,sy),'letter '+src.split('/')[1],
                                  p.parents,p.spans,placement=positioned(p,x,y,sx,sy)))
        for p in original(rid):
            if p.id in spec.get('retained',[]):parts.append(shift(p,role='underline'))
        return parts
    if method=='operator':return operator(rid,spec,key,a)
    if method=='swash':return swash(rid,spec,key)
    if method=='double':
        result=[]
        for dx,dy in spec['origins']:
            result+=linked(spec['base'],'quotation mark',dx,dy)
        return result
    if method=='low quote':
        # In the low quotation mark the ball and tail share the curve
        # of the closing mark, fitted into the existing optical envelope.
        x,y,r,t=box(original(rid))
        base=linked(spec['base'])
        l,b,u,v=box(base)
        sx,sy=(r-x)/(u-l),(t-y)/(v-b)
        return [Part(transform(p.rows,x-l*sx,y-b*sy,sx,sy),'lowered quote',
                     (*p.parents, *parents(*original(rid))),p.spans,
                     placement=positioned(p,x-l*sx,y-b*sy,sx,sy)) for p in base]
    if method=='enclosed':
        if 'base' in spec:return fit_enclosed(rid,spec,a,key)
        # Copyright, registered and the sound recording symbol contain
        # locally drawn letters. Use the same optical centre as their
        # alphabetic counterparts, preserving the original upright design.
        rims=[p for p in original(rid) if p.id in spec['frame']]
        ink=[p for p in original(rid) if p.id not in spec['frame']]
        x,y=centered(rims,ink)
        dx,dy=a['offset']
        result=[]
        for p in original(rid):
            if p.id in spec['frame']:
                result.append(shift(p,role='enclosure'))
            else:
                z=shift(p,x+dx,y+dy,'enclosed character')
                z.parents=(*z.parents,*parents(*rims),key)
                result.append(z)
        return result
    if method=='round terminal':
        p,=original(rid)
        x,y,r,t=bounds(p.rows)
        # Between the lower extremum of the ball and its outgoing crest.
        candidates=[(u,v) for u,v in segments(p.rows) if min(u[0],v[-2])>x+.87*(r-x)
                    and min(u[1],v[-1])>y+.82*(t-y)]
        begin=min(candidates,key=lambda ab:ab[0][1])[0]
        end=max(candidates,key=lambda ab:ab[1][-1])[1][-2:]
        if not begin[0]<r or end[1]<t-2:raise ValueError('Terminal extrema '+rid)
        def curve(start,stop,f=.5523):
            u,v=start;c,d=stop
            return [u+f*(c-u),v,c,d-f*(d-v),c,d]
        mid=[r,begin[1]+(end[1]-begin[1])*.48]
        z=[];omit=False
        for row in p.rows:
            if not omit:z.append(row)
            if row[-2:]==begin:
                # A script master may reach the ball with positive
                # slope. Finish at its lower pole on a horizontal tangent.
                if len(row)==6:
                    z[-1]=row[:2]+[begin[0]-.65*(r-begin[0]),begin[1],*begin]
                z.extend([curve(begin,mid),[r,mid[1]+(end[1]-mid[1])*.57,
                                           end[0]+(r-end[0])*.57,end[1],*end]])
                omit=True
            if row[-2:]==end:omit=False
        return [revised(p,z,'script N ball terminal',key,
                        lambda u,v:min(u[0],v[-2])>=end[0] and min(u[1],v[-1])>=begin[1])]
    raise KeyError(method)

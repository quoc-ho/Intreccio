"""Letter parts used with a different neighbour or in reduced capitals."""
from family import (Part,q,transform,original,linked,build,bounds,box,inventory,
                    profile_for,shift)
from outlines import segments,parents
from terminals import retip
from figures import rotate
from crossings import recipes
from math import hypot

def principal(parts):
    return max(parts,key=lambda p: (bounds(p.rows)[2]-bounds(p.rows)[0])*(bounds(p.rows)[3]-bounds(p.rows)[1]))

def head_run(z):
    l,b,r,t=bounds(z)
    w=r-l;h=t-b
    u,v=max(((a,c) for a,c in segments(z) if min(a[1],c[-1])>t-.1*h),
            key=lambda ac:ac[0][0]-ac[1][-2])
    if u[0]-v[-2]<w*.32:raise ValueError('No arm over the head')
    rows=rotate(z,u)
    # The long descending stroke begins at the end of the head turn.
    j=next(i for i,p in enumerate(rows[1:],1)
           if p[-1]<t-.55*h and p[-2]<l+.5*w)
    return rows,j

def top_arm(target,donor):
    z,stop=head_run(target)
    src,end=head_run(donor)
    # Register on the long edge of the stem. Keep the native length of
    # the arm and the exact drop of the shared turn.
    def x_at(p,a,b):
        return a[-2]+(b[-2]-a[-2])*(p-a[-1])/(b[-1]-a[-1])
    dx=q(x_at(src[end-1][-1],z[stop-1],z[stop])-src[end-1][-2])
    turn=transform(src[1:end],dx)
    z=[z[0],*turn,*z[stop:]]
    return z,(1,1+len(turn),'left head and bracket')

def diagonal(z):
    l,b,r,t=bounds(z)
    edges=segments(z)
    pick=max([(a,c) for a,c in edges if c[-2]<a[0] and c[-1]>a[1]],
             key=lambda ac:(ac[0][0]-ac[1][-2])*(ac[1][-1]-ac[0][1]))
    z=rotate(z,pick[1][-2:])
    i=max(range(1,len(z)),key=lambda j:max(z[j][-2]-z[j-1][-2],0)*max(z[j-1][-1]-z[j][-1],0))
    if z[i][-2]-z[i-1][-2]<(r-l)*.25:raise ValueError('Missing N diagonal')
    return z,i

def eng(target,donor):
    z,j=diagonal(target)
    src,i=diagonal(donor)
    # Preserve the small-cap N's left stem, both projections and the
    # two take-offs. The actual descender and right-side stress stay local.
    def shaft(rows,after):
        # The closing diagonal can have greater rise than the shaft.
        # Only a near-vertical line can carry the bracket above the hook.
        candidates=[]
        for k in range(after+1,len(rows)-1):
            if len(rows[k])!=2:
                continue
            x,y=rows[k-1][-2:]
            u,v=rows[k]
            if v-y>=120 and 3*abs(u-x)<v-y:
                candidates.append(k)
        if len(candidates)!=1:
            raise ValueError('Check outer right shaft on eng')
        return candidates[0]
    p=shaft(z,j);q1=shaft(src,i)
    # The stem is straight above the hook. Place the N head at its
    # native inclination and continue back into the diagonal.
    dx=q(z[p][-2]-src[q1][-2])
    right=transform(src[q1:-1],dx)
    result=src[:i]+z[j:p]+right+[src[0]]
    return transform(result),(1,i,'N stem and serifs')

def landing(z):
    l,b,r,t=bounds(z)
    w=r-l;h=t-b
    left=max(((a,c) for a,c in segments(z) if c[-1]<b+.26*h and
              c[-2]<l+w*.35 and a[1]>b+.27*h),key=lambda ac:ac[0][1]-ac[1][-1])
    z=rotate(z,left[1][-2:])
    i=next(i for i,k in enumerate(z[1:],1) if k[-1]>b+h*.26 and k[-2]>z[i-1][-2])
    return z,i

def ae(target,donor):
    z,j=landing(target)
    src,i=landing(donor)
    # The take-off is the re-entry into the diagonal, with the two
    # counter-side endpoints placed on the extant edge.
    def xat(p,u,v):return u[-2]+(v[-2]-u[-2])*(p-u[-1])/(v[-1]-u[-1])
    dx=q(xat(src[0][1],z[0],z[-2])-src[0][0])
    x=q(xat(src[i-1][-1],z[j-1],z[j]))
    rows=transform(src[:i],dx)
    error=x-rows[-1][-2]
    # Adjust the last shoulder as a unit. This does not alter the cut.
    if abs(error)>38:raise ValueError(('Unexpected AE offset',error))
    joint=max(range(1,len(rows)),key=lambda j:rows[j][-2]-rows[j-1][-2])
    rows[joint:]=transform(rows[joint:],error)
    last=rows[-1]
    if len(last)==6:
        last[2]=q(xat(last[3],z[j-1],z[j]))
    first=rows[1]
    if len(first)==6:first[0]=q(xat(first[1],z[0],z[-2]))
    return rows+z[j:-1]+[rows[0]],(1,i,'A foot and return')

def double_v(z):
    """Regular raised W has a flat-bottomed opening on the right and an acute one on the left.
    Carry the left valley depth and sole width across. Keep the upper junctions in place.
    Call before forming the brackets so the new diagonal supplies the final tangent.
    """
    floor=min(a[-1] for a in z)
    soles=[i for i in range(1,len(z)) if z[i-1][-1]==z[i][-1]==floor and len(z[i])==2]
    sharp=[b for a,b,c in zip(z,z[1:],z[2:]) if len(b)==len(c)==2 and
           a[-1]-b[1]>110 and c[1]-b[1]>180 and b[0]<a[-2] and c[0]<b[0]]
    valley=[i for i in range(2,len(z)-1) if (len(z[i-1]),len(z[i]),len(z[i+1]))==(2,6,2)
            and z[i-2][-1]-z[i-1][-1]>180 and z[i+1][-1]-z[i][-1]>110
            and 27<z[i-1][-2]-z[i][-2]<48 and abs(z[i-1][-1]-z[i][-1])<6]
    if len(soles)!=2 or len(sharp)!=1 or len(valley)!=1:
        raise ValueError('Unrecognized double V')
    i,j=soles
    k=valley[0]
    left=z[i][0]-z[i-1][0]
    start,finish=z[j-1][0],z[j][0]
    trim=(finish-start-left)/2
    # Midpoint between projected flanks at the height of the left valley.
    y=sharp[0][1]
    def x_at(a,b):return a[-2]+(b[-2]-a[-2])*(y-a[-1])/(b[-1]-a[-1])
    x=(x_at(z[k-2],z[k-1])+x_at(z[k],z[k+1]))/2
    if not (18<left<33 and 5<trim<13 and 70<y-floor<110 and start<x<finish and
            10<z[k][-1]-y<30 and x-sharp[0][0]>190):
        raise ValueError('Unexpected raised W flanks')
    rows=[list(r) for r in z]
    rows[j-1][0]+=trim
    rows[j][0]-=trim
    tip=[q(x),y]
    edited=[tip,rows[j-1][-2:],rows[j][-2:]]
    rows[k-1:k+1]=[tip]
    return rows,edited

def compose_letter(rid,spec):
    pieces=original(rid);target=principal(pieces)
    out=[]
    if spec['method']=='reduced':
        key=spec['serif']
        profile=recipes()['profiles'][key]
        tag='Crossings.json#profiles#'+key
        rows,marks=double_v(target.rows) if spec.get('paired_valleys') else (target.rows,[])
        reserve=spec.get('shallow_heads')
        if reserve:rows=head_room(rows,profile,reserve)
        if spec.get('diagonal_ledge'):rows=diagonal_ledge(rows,profile)
        rule=spec.get('profile')
        projection=inventory()['profiles'][rule] if rule else spec.get('projection')
        if spec.get('arms'):
            donor=principal(linked(spec['base']))
            rows=raised_arms(rows,donor.rows)
        z,spans=retip(rows,profile,spec['ends'],projection)
        if projection and len(spans)!=projection['expected']:
            raise ValueError(('Missing projected serif',rid,spans))
        if spec.get('diagonal_ledge') and len(spans)!=spec['diagonal_ledge']:
            raise ValueError('Unfinished diagonal head '+rid)
        if reserve and sum(role.startswith('head') for _,_,role in spans)!=reserve:
            raise ValueError('Missing raised head '+rid)
        if not spans:raise ValueError('Missing serif '+rid)
        arcs=tuple((tag,*s) for s in spans)
        sources=(*target.parents,tag,'terminals.py#half')
        if spec.get('diagonal_ledge'):sources+=('letters.py#diagonal_ledge',)
        if projection:
            sources+=('terminals.py#crown',)
            if rule:
                sources+=(profile_for(rule),)
                arcs+=tuple((profile_for(rule),*s) for s in spans)
            if projection.get('root'):
                from outlines import span_by_location
                # Map the two flanks that meet the light arm and the heavy leg.
                ref='terminals.py#arm_root'
                sources+=(ref,)
                l,b,u,t=bounds(z)
                contacts=span_by_location(z,lambda a,r:(
                    min(a[0],r[-2])<l+.38*(u-l) and
                    (b+.33*(t-b)<a[1]<t-.29*(t-b) or
                     b+.33*(t-b)<r[-1]<t-.29*(t-b))),
                    ref,'arm and leg contact with stem')
                if not contacts:raise ValueError(rid)
                arcs+=contacts
        if reserve:sources+=('letters.py#head_room',)
        if marks:
            from outlines import span_by_location
            sources+=('letters.py#double_v',)
            arcs+=span_by_location(z,lambda a,b:a in marks or b[-2:] in marks,
                                   sources[-1],'right valley and foot')
        if spec.get('arms'):
            from outlines import span_by_location
            sources+=(*donor.parents,'letters.py#raised_arms')
            l,b,u,t=bounds(z)
            runs=span_by_location(z,lambda a,r:max(a[0],r[-2])>l+.61*(u-l)
                      and min(a[1],r[-1])>b+.24*(t-b) and abs(r[-2]-a[0])<170,
                      spec['base'],'shared arm and cut')
            if len(runs)!=2:raise ValueError('Check raised F '+rid)
            arcs+=runs
        repl=Part(z,'reduced letter',sources,arcs)
    else:
        base=spec['base']
        donor=principal(linked(base))
        fn={'head':top_arm,'eng':eng,'AE':ae}[spec['method']]
        z,span=fn(target.rows,donor.rows)
        repl=Part(z,'adapted letter',parents(target,donor),((base,*span),))
    for p in pieces:out.append(repl if p is target else p)
    if 'counter_model' in spec:
        from counter_band import fit
        return fit(out,profile,tag,spec['counter_model'])
    if 'bowl' in spec:return raised_bowl(out,profile,tag,spec['bowl'])
    return out


def head_room(z,p,count):
    """Seat a shallow head a little farther along its own stem.

    The upper ledge and both diagonal arms stay put. Reserve room for a
    bracket on each near-vertical before retip fits the profile to it.
    """
    rows=[list(r) for r in z]
    top=max(r[-1] for r in z)
    hits=0
    for a,b in zip(rows,rows[1:]):
        if abs(b[-1]-a[-1])<185 or abs(b[-2]-a[-2])>25:continue
        if a[-1]>b[-1]:
            join=a
            x,y=b[:2]
        else:
            join=b
            x,y=b[2:4] if len(b)==6 else a[-2:]
        u,v=join[-2:]
        if not 0<top-v-p['head']<16 or v-y<28 or abs((x-u)/(y-v))>.08:continue
        seat=top-p['head']-.60*p['depth']
        if seat-y<10:raise ValueError('Shallow head has too little stem')
        join[-2:]=[u+(x-u)*(seat-v)/(y-v),seat]
        hits+=1
    if hits!=count:raise ValueError(('Unexpected short heads',hits,count))
    return rows


def raised_minim(rid,spec):
    """Fitted arches with shorter facing brackets for the upright Bold modifiers."""
    from terminals import half,reverse
    source,=original(rid)
    z=source.rows
    p=inventory()['profiles'][spec['profile']]
    owner=profile_for(spec['profile'])
    l,b,r,t=bounds(z)
    def require(test):
        if not test:raise ValueError('Check the reduced arch in '+rid)
    # Select the horizontal inner and outer summits by direction and height.
    peaks=[i for i in range(1,len(z)-1) if len(z[i])==len(z[i+1])==6
           and z[i][3]==z[i][5]==z[i+1][1] and z[i+1][5]<z[i][5]-19]
    inner=[i for i in peaks if z[i][4]>z[i-1][-2]+30 and 175<z[i][5]-b<202]
    outer=sorted([i for i in peaks if z[i][4]<z[i-1][-2]-40 and 221<z[i][5]-b<251],
                 key=lambda i:z[i][4])
    require(len(inner)==len(outer)==spec['arches'] and z[-1][-2:]==z[0])
    # The right descending edge inside each counter determines its next stem.
    shafts=[(a,c) for a,c in segments(z) if a[1]-c[-1]>91 and
            c[-2]<l+72 and 65<c[-1]-b<100]
    require(len(shafts)==1)
    _,stem=shafts[0]
    left=[stem[-2]]+[z[i+1][-2] for i in inner]
    right=[z[i-2 if len(z[i-1])==6 else i-1][-2] for i in inner]
    outerstem=[(a,c) for a,c in segments(z) if a[0]>r-74 and c[-1]-a[1]>51 and
               a[1]<b+82 and c[-1]>b+115]
    require(len(outerstem)==1)
    u,v=outerstem[0]
    right.append(v[-2] if len(outer)==1 and t-b<300 else u[0])
    # Keep the outer edge on the optical stem when the original
    # bracket ended a unit either side of that edge.
    right[-1]+=spec.get('outerShift',0)
    widths=[a-c for a,c in zip(right,left)]
    gaps=[a-c for a,c in zip(left[1:],right)]
    require(all(78<w<98 for w in widths) and all(96<w<117 for w in gaps))
    # Native upper flag and its terminal. Straighten the short entry into
    # the first upright under the n flag, which previously bowed outwards.
    j=outer[0]+1
    if t-b>300:
        k=z.index(stem)
        top=z[j+1:k]
    else:
        ends=[i for i in range(j+1,len(z)-1) if z[i][-2]<l+19 and
              189<z[i][-1]-b<211 and z[i+1][-2]-z[i][-2]>9 and
              z[i][-2]>z[i-1][-2]]
        require(len(ends)==1)
        k=ends[0]
        top=z[j+1:k+1]
        x,y=top[-1][-2:]
        h=left[0]-x
        require(27<h<43)
        slope=(y-top[-1][3])/(x-top[-1][2])
        top.append([x+.70*h,y+.70*h*slope,left[0],y-.14*h,left[0],y-.55*h])
    # Keep the original crest levels and stem widths. The rising stroke
    # and the downstroke use the same geometry for both arches of m.
    rows=[top[-1][-2:]]
    spans=[]
    def draw(part,role):
        spans.append((owner,len(rows),len(rows)+len(part),role))
        rows.extend(part)
    y=round(b)+int(len(inner)==1)
    if t-b>300:p=dict(p,foot=p['ascenderFoot'])
    for j,(a,c) in enumerate(zip(left,right)):
        reach=p['reach']
        x0=a-gaps[j-1]*reach if j else l
        x1=c+gaps[j]*reach if j<len(gaps) else r
        def side(x,d,sign):
            return transform(half(p,False,d,p['depth']),x,y,sign,1)
        draw(reverse(side(x0,a-x0,1))+side(x1,x1-c,-1),'bracketed foot')
        if j==len(inner):break
        i=inner[j];apex=z[i][5];w=gaps[j]
        x=c+w*p['crest'];u=left[j+1]-x
        rise=w*p['rise'];drop=w*p['drop']
        draw([[c,apex-rise],[c+.34*(x-c),apex-.45*rise,x-.32*(x-c),apex,x,apex],
              [x+.67*u,apex,left[j+1],apex-.39*drop,left[j+1],apex-drop]],'inside shoulder')
    j=outer[-1]
    x,y=z[j][-2:]
    d=widths[-1]*1.07
    draw([[right[-1],y-d],[right[-1],y-.38*d,x+.68*(right[-1]-x),y,x,y]],'outer shoulder')
    # Keep the original outer rise, saddle of m and clearance to the head.
    draw(z[j+1:outer[0]+2],'outer rise')
    draw(top,'entry and head')
    return [Part(transform(rows),'raised letter',(*source.parents,owner,'terminals.py#half'),tuple(spans))]


def diagonal_ledge(z,p):
    """Make room for the left head on a raised V or W before retipping.
    An inner vertical pole needs clearance below the serif. The sloped
    outer arm instead needs projection beyond the extended diagonal."""
    l,b,r,t=bounds(z)
    heads=[i for i in range(1,len(z)) if len(z[i])==2 and z[i-1][-2]-z[i][0]>166
           and abs(z[i-1][-1]-z[i][1])<3 and z[i][1]>t-7 and z[i][0]<l+45]
    if len(heads)!=1:raise ValueError('Check raised diagonal head')
    i=heads[0];rows=[list(s) for s in z]
    start=rows[i-1];end=rows[i]
    poles=[a for a in rows[:i-1] if len(a)==6 and a[2]==a[4]
           and 15<start[-2]-a[4]<53 and -17<=start[-1]-a[5]-p['head']<=23
           and a[5]-a[3]>=4 and a[4]<l+.48*(r-l)]
    if len(poles)!=1:raise ValueError('Check inner pole')
    pole=poles[0]
    # Leave a short vertical entry below the ledge. The stock W return
    # was only two units deep in Caption. Contract the complete rounding
    # around its departure from the diagonal so the tangent eases into
    # the pole without a flat spot. Keep the counter and crest in place.
    drop=max(0,p['head']+12+pole[5]-start[-1])
    if drop>14:raise ValueError('Unexpected diagonal drop')
    anchor=rows[rows.index(pole)-1][-2:]
    rise=pole[5]-anchor[1]
    if not 11<rise-drop<=41:raise ValueError('Check upper diagonal')
    for k,val in enumerate(pole):
        pole[k]=val-(val-anchor[k%2])*drop/rise
    start[-2]=max(start[-2],pole[4]+25)
    # A shallow projection can fall just short of the bracket threshold.
    # Extend the head by the actual shortage measured on the outer flank.
    after=[(a,c) for a,c in segments(z) if c[-1]-a[1]<-260 and a[0]<l+116]
    if len(after)!=1:raise ValueError('Check outer diagonal')
    point,arm=after[0]
    run=(arm[-2]-point[0])/(arm[-1]-point[1])
    x=point[0]+run*(end[1]-p['head']-point[1])
    end[0]=min(end[0],x-26)
    return rows

def small_thorn_stems(rows):
    """Fit the two serifs and both bowl edges to the new, disjoint flats."""
    from fontTools.misc.roundTools import otRound
    levels=set()
    for (_,y),edge in segments(rows):
        tangent=edge[-3] if len(edge)==6 else y
        if edge[-1]==tangent:
            levels.add(otRound(tangent))
    ordered=sorted(levels)
    stems=[[lo,hi-lo] for lo,hi in zip(ordered[::2],ordered[1::2])]
    if len(ordered)!=8 or any(not 16<w<45 for _,w in stems):
        raise ValueError('Check the four small thorn bands')
    return stems

def borrow_ends(rid,spec):
    """Fit the donor's two foot brackets independently to the receiving stem.
    Keep the local bottom level, left extent, width, lean and bowl."""
    base=spec['base']
    donor=principal(linked(base))
    pieces=original(rid)
    original_part=principal(pieces)
    targets=[original_part,donor]
    def require(ok):
        if not ok:raise ValueError('Unexpected terminal geometry in '+rid)
    def shaft(z):
        l,b,r,t=bounds(z)
        candidates=[(start,edge) for start,edge in segments(z) if len(edge)==2
                    and start[1]-edge[1]>65 and edge[1]<b+150 and edge[0]>l+45 and edge[0]<l+.34*(r-l)
                    and .12<(start[0]-edge[0])/(start[1]-edge[1])<.27]
        require(len(candidates)==1)
        return rotate(z,candidates[0][1])
    z=shaft(original_part.rows)
    d=shaft(donor.rows)
    l,b,r,t=bounds(z)
    dy=0 if spec.get("one_side") else b-bounds(d)[1]
    def project(a,c,y):
        return a[-2]+(y-a[-1])*(c[-2]-a[-2])/(c[-1]-a[-1])
    def right(rows):
        return next(i for i in range(2,len(rows)) if len(rows[i])==2
                    and rows[i][1]-rows[i-1][-1]>60)
    def flat(rows):
        return next(i for i in range(2,len(rows)) if len(rows[i])==2
                    and rows[i][0]-rows[i-1][-2]>125 and abs(rows[i][1]-rows[i-1][-1])<=2)
    # Keep the receiving left sidebearing, even with a narrower projection.
    k=flat(d)
    a=d[0][1]+dy
    left=transform(d[:k],l-d[k-1][-2],dy)
    require(len(left[1])==6 and len(left[-1])==2)
    left[0][0]=project(z[0],z[-2],a)
    left[1][0]=project(z[0],z[-2],left[1][1])
    # Scale the donor's return arm by the available projection. Keep it
    # on the bowl side of the two tangent intersection.
    ret=left[1]
    ratio=(left[0][0]-ret[4])/(d[0][0]-d[1][4])
    require(.70<ratio<1.3)
    ret[2]=min(ret[4]+ratio*(ret[2]-ret[4]),project(z[0],z[-2],ret[3])-.25)
    if spec.get('one_side'):
        j=flat(z)
        require(0<b<6 and 360<z[j][0]-l<480)
        z=left+z[j:-1]+[left[0]]
        end=len(left)
        turn=z[end+1]
        require(len(turn)==6)
        turn[1]=z[end][1]+(turn[0]-z[end][0])*(z[end][1]-z[end-1][1])/(z[end][0]-z[end-1][0])
    else:
        i=right(z);j=right(d)
        x=project(z[i-1],z[i],d[j-1][-1]+dy)
        other=transform(d[k:j],x-d[j-1][-2],dy)
        require(len(other[-1])==6 and 180<other[0][0]-l<380)
        other[-1][2]=project(z[i-1],z[i],other[-1][3])
        end=len(left)+len(other)
        z=left+other+z[i:-1]+[left[0]]
    spans=[(base,1,end,'fitted foot')]
    if spec.get('head'):
        if spec.get('letters'):
            # The long return above the small bowl is drawn in one sweep
            # in the optical cuts. Land it on a horizontal tangent before
            # rounding up into the head, as in the two-part Body drawing.
            turns=[i for i in range(1,len(z)) if len(z[i])==6 and
                   z[i-1][-2]-z[i][4]>150 and 30<z[i][5]-z[i-1][-1]<55
                   and z[i][2]==z[i][4] and z[i][3]<z[i][5]-20]
            if turns:
                require(len(turns)==1)
                j=turns[0]
                u,v=z[j-1][-2:];a,h,x,w,_,y=z[j]
                t1=.62;s=1-t1
                level=v*s**3+3*h*s*s*t1+3*w*s*t1*t1+y*t1**3
                reach=(u-x)*.19
                apex=x+reach
                entry=u+(a-u)*(level-v)/(h-v)
                require(8<y-level<28 and apex<entry<u)
                z[j:j+1]=[[entry,level,(entry+apex)*.5,level,apex,level],
                          [x+.42*reach,level,x,level,x,y]]
            else:
                require(any(len(g)==len(h)==6 and g[3]==g[5]==h[1]==h[3]
                        and h[2]==h[4] and 8<h[5]-h[3]<28 for g,h in zip(z,z[1:])))
        # Read both bevels from the live donor. The shorter bracket above
        # the bowl and the one above the slash keep their own shape.
        def head(rows):
            peaks=[i for i in range(2,len(rows)-2) if len(rows[i])==2 and
                   rows[i-1][-2]-rows[i][0]>175 and rows[i][-1]>t-8]
            require(len(peaks)==1)
            return peaks[0]
        i=head(d)
        right_cut=[d[i-2][-2]-d[i-1][-2],d[i-2][-1]-d[i-1][-1]]
        left_cut=[d[i+1][-2]-d[i][-2],d[i+1][-1]-d[i][-1]]
        j=head(z)
        top=z[j][1]
        first,second=z[j-3],z[j+3]
        require(-16<right_cut[0]<0 and -16<left_cut[0]<0 and
                len(first)==6 and len(z[j-3])==len(z[j-2])==len(z[j+1])==len(z[j+2])==6)
        first[3]=first[5]=top+right_cut[1]
        if first[1]>first[3]:
            require(first[1]-first[3]<3)
            first[0]-=1.5
            first[1]-=3
        right_tip=[first[4]-right_cut[0],top]
        low=[z[j+2][-2],top+left_cut[1]]
        left_tip=[low[0]-left_cut[0],top]
        if len(second)==2:second[1]=low[1]
        bracket=z[j+4] if len(second)==2 else second
        require(len(bracket)==6 and abs(bracket[1]-low[1])<8)
        bracket[1]=low[1]
        if spec.get('one_side'):
            z[j-2:j+3]=[right_tip,left_tip,low]
        else:
            # Use the donor's return too, aligning its run-out on the
            # long left flank. The right side keeps its shorter bowl join.
            require(len(d[i+2:-1])==2 and len(z[-2])==6)
            height=top-d[i][1]
            x=project(z[-2],z[-1],d[-2][-1]+height)
            turn=transform(d[i+2:-1],x-d[-2][-2],height)
            require(len(turn)==2 and len(turn[0])==len(turn[1])==6)
            turn[0][0]=low[0]+(turn[0][2]-low[0])*.55
            turn[-1][2]=project(z[-2],z[-1],turn[-1][3])
            z=z[:j-2]+[right_tip,left_tip,low]+turn+[z[-1]]
        spans.append((base,j-3,j+3,'fitted head'))
    if spec.get('letters'):
        mouth=spec['letters'][0]
        cap=principal(linked(mouth))
        targets.append(cap)
        bevel=[(a[0]-edge[0])/(a[1]-edge[1]) for a,edge in segments(cap.rows)
               if len(edge)==2 and 16<a[1]-edge[1]<40 and a[1]>130 and a[1]<250]
        require(len(bevel)==1 and .21<bevel[0]<.37)
        # Keep the open side as wide as in the round drawing, but use the
        # same cut angle as P. The inside curve now lands on a tangent.
        tips=[i for i in range(2,len(z)-3) if len(z[i-1])==len(z[i])==len(z[i+1])==6
              and 98<z[i][-1]<116 and 180<z[i][-2]-l<210 and len(z[i+2])==2]
        require(len(tips)==1)
        j=tips[0]
        above,turn,below=z[j-1:j+2]
        x=turn[4];thickness=above[5]-below[5]
        require(16<thickness<41 and above[4]-x>thickness*bevel[0]+1)
        above[3]=above[5]
        z[j:j+2]=[[x+thickness*bevel[0],above[5]],[x,below[5]]]
        spans.append((mouth,j-1,j+2,'open bowl cut'))
    repl=Part(transform(z),'fitted terminals',parents(*targets),tuple(spans))
    return [repl if p is original_part else p for p in pieces]


def raised_bowl(parts,serif,tag,key):
    """Fit the eye of B and R between the native crossbar and head band."""
    from math import sqrt
    from crossings import split
    p=inventory()['profiles'][key]
    ref=profile_for(key)
    outer=shell=principal(parts)
    holes=[part for part in parts if part is not shell]
    if len(holes) not in (1,2):raise ValueError('Expected the eye of B or R')
    single=len(holes)==1
    eye=max(holes,key=lambda part:bounds(part.rows)[3])
    left,_,right,high=bounds(eye.rows)
    low=min(row[-1] for row in eye.rows)
    ceiling=bounds(shell.rows)[3]
    if not (95<high-low<160 and 146<right-left<208 and 17<ceiling-high<58):
        raise ValueError('Unexpected raised eye')
    # The shaft fixes both the direction and the new start of the shoulder.
    (a,line),=[(u,r) for u,r in segments(eye.rows) if len(r)==2 and
               r[1]-u[1]>80 and .14<(r[0]-u[0])/(r[1]-u[1])<.36]
    z=rotate(eye.rows,a)
    knee,=[r for start,r in segments(z) if r[-1]==high and r[-2]>line[0]]
    pole=max((row[-2:] for row in z),key=lambda pt:pt[0])
    seat,=[r for start,r in segments(z) if r[-1]==low and r[-2]<left+20]
    if (len(z) not in (6,7) or len(knee)!=6 or len(seat)!=6 or knee[3]!=high or
        seat[3]!=low or z[-1][-2:]!=a or len(z[-1])!=6):
        raise ValueError('Missing counter shelf')
    y=ceiling-serif['head']-(2 if single else 0)
    inc=y-high
    lean=(line[0]-a[0])/(line[1]-a[1])
    stem=[line[0]+inc*lean,line[1]+inc]
    x=knee[-2]+inc*lean*(1 if single else .3)
    turn=[knee[0]+inc*lean,knee[1]+inc,knee[2]+x-knee[-2],y,x,y]
    # Keep the larger lower spread of the R, and the shorter return of B.
    # Equal normal acceleration on both sides of the right-hand pole.
    # B has less room above the middle bar. When the roof thickens
    # at the shortest size return some of the space on the right.
    px=pole[0] if single else pole[0]+max(0,-inc)*p['spread']
    py=y-(y-low)*p['leg' if single else 'waist']
    lean=p['tilt']
    arm=p['R' if single else 'B']
    a1=x+(px-x)*arm['rise']
    a2=seat[-2]+(px-seat[-2])*arm['fall']
    ratio=sqrt((px-a2+lean*(py-low))/(px-a1-lean*(y-py)))
    u=min((y-py)*arm['round'],.92*(py-low)/ratio)
    v=u*ratio
    crown=[a1,y,px-lean*u,py+u,px,py]
    fall=[[px,py],[px+lean*v,py-v],[a2,low],seat[-2:]]
    if not (0<y-stem[1]<10 and x>stem[0] and y-low>94 and a1<px-lean*u):
        raise ValueError('Shallow upper bowl')
    # Retain the original number of arcs on the return.
    if len(z)==7:
        first,last=split(fall,.43)
        lower=[[v for pt in arc[1:] for v in pt] for arc in (first,last)]
    else:
        lower=[sum(fall[1:],[])]
    new=[a,stem,turn,crown,*lower,z[-1]]
    fields=['tilt','leg','R'] if single else ['tilt','waist','B']
    if not single and inc<0:fields.append('spread')
    tags=(*eye.parents,*shell.parents,tag,ref,'letters.py#raised_bowl',
          *(ref+'#'+f for f in fields))
    repl=Part(new,'raised upper eye',tags,((ref,1,len(new)-1,'shoulder and return'),(tag,1,4,'roof weight')))
    if single:
        # Carry the R's inner stem into one level underside. The leg still
        # leaves at the original oblique corner and retains its own flare.
        z=transform(shell.rows)
        j,=[i for i,r in enumerate(z[1:],1) if len(r)==6 and
           low-40<r[-1]<low-24 and 30<r[-2]-z[i-1][-2]<50 and 2<r[-1]-z[i-1][-1]<7]
        stem=z[j-1]
        rise=z[j][-1]-stem[-1]
        if len(stem)!=6 or stem[-1]<=stem[3]:
            raise ValueError('Missing inside shaft')
        x=stem[-2]+rise*(stem[-2]-stem[2])/(stem[-1]-stem[3])
        z[j][:4]=[x,z[j][-1],x+rise*1.8,z[j][-1]]
        shell=Part(z,shell.role,(*shell.parents,ref,'letters.py#raised_bowl'),
                   (*shell.spans,(ref,j,j+1,'inside stem into leg')))
    return [shell if a is outer else repl if a is eye else a for a in parts]


def eye_stem(old,parts,hints):
    """Keep the horizontal CFF pair on the roof of the upper counter."""
    tops=sorted(bounds(z)[3] for z in old)
    start,top=tops[-2:]
    eye,=[bounds(p.rows)[3] for p in parts if p.role=='raised upper eye']
    return dict(hints,h=[[eye,top-eye] if a==start and a+w==top else [a,w]
                         for a,w in hints['h']])


def raised_i(rid,spec):
    """Use the raised n's lead-in and last return at their original size.
    Fit the two ends to the old sidebearings. The j supplies the dot.
    """
    from math import sqrt
    def check(test):
        if not test:raise ValueError('Unexpected raised italic geometry in '+rid)
    def crest(p):
        x,y,u,v=bounds(p.rows)
        points=[a for a,c in segments(p.rows) if a[1]==v and c[1]==v and a[0]<x+(u-x)*.5]
        check(len(points)==1)
        return points[0]
    # Read only the two ends of the n. A change to the n's branch must
    # neither deform the i nor list it as a user of that branch.
    from sources import placements,contour
    from design import construct
    (src,dx,dy,place,alias),=placements(*spec['base'].split('/'))[1]
    raw,_=contour(src,False)
    fitted,tags=construct(src,raw,methods={'raisedHeel'})
    check(tags and not alias)
    shared=src+'#entry and return'
    n=Part(transform(fitted,dx,dy),'entry and return',(place,shared))
    stem,mark=sorted(linked(spec['letters'][0]),key=lambda p:bounds(p.rows)[1])
    old,old_dot=sorted(original(rid),key=lambda p:bounds(p.rows)[1])
    l,b,r,t=bounds(old.rows)
    nl,nb,nr,nt=bounds(n.rows)
    jx,jy=max((a for a,c in segments(stem.rows)),key=lambda a:a[1])
    gap=bounds(mark.rows)[1]-jy
    check(145<r-l<185 and 53<t-nt<91 and 13<nt-jy<23 and 39<gap<52)
    # Follow the two long descents to distinguish the entry from the
    # return. The return runs to the pole below the outside shoulder.
    z=rotate(n.rows,crest(n))
    desc=[i for i in range(1,len(z)) if len(z[i])==2 and z[i-1][-1]-z[i][1]>100]
    check(len(desc)==2)
    first,last=desc
    stop=next(i for i in range(last+1,len(z)) if z[i][-1]>nt-52)
    check(z[first][0]<nl+16 and z[last][0]>nr-168 and
          32<nt-z[stop][-1]<49 and len(z[stop])==6)
    # Leave nearly the j's full clearance and keep both dots on one line.
    y=round(jy+.38*(nt-jy))
    head=transform(z[:first],l-nl,y-nt)
    foot=transform([z[last],*z[last+1:stop+1]],r-nr,b-nb)
    check(len(head[-1])==2 and len(foot[1])==len(head[1])==6)
    # Extend the short upstroke on its tangent to meet the left stem.
    u,v=head[-1]
    x0,y0=foot[0]
    s=(u-head[-2][-2])/(v-head[-2][-1])
    lean=(z[first-1][-2]-z[first][0])/(z[first-1][-1]-z[first][1])
    check(.45<s<.68 and .16<lean<.20)
    rise=(lean*(v-y0)-(u-x0))/(s-lean)
    check(0<rise<20)
    head[-1]=[u+rise*s,v+rise]
    foot[1][0]=x0+(foot[1][1]-y0)*lean
    # Continue the return with its exact tangent. At the crown, match
    # the curvature on the n side of the common horizontal tangent.
    a,d=foot[-1][-2:]
    run=(a-foot[-1][2])/(d-foot[-1][3])
    x=head[0][0]
    h=y-d
    check(.15<run<.2 and 15<a-x<36 and 20<h<45)
    arm=(x-head[1][0])*sqrt(.46*h/(y-head[1][3]))
    check(0<arm<a-x)
    cap=[a+run*.54*h,d+.54*h,x+arm,y,x,y]
    top=len(head)
    rows=transform(head+foot+[cap])
    spans=((shared,1,top,'raised entry'),
           (shared,top,len(rows)-1,'stem and raised return'))
    main=Part(rows,'raised stem',parents(old,n,stem),spans)
    dot=shift(mark,q(x-jx),0,'dot')
    dot.parents=parents(dot,old,n,stem)
    return [main,dot]


def raised_arms(rows,donor):
    """Use the E's two chisel cuts on the corresponding arms of a reduced F.
    The raised F retains its own projection on both arms and its native stem.
    """
    def check(ok):
        if not ok:raise ValueError('Check raised arm profiles')
    def arms(raw):
        l,b,r,t=bounds(raw)
        check(350<t-b<390)
        starts=[a for a,v in segments(raw) if len(v)==2 and
                24<t-v[1]<40 and 75<v[0]-a[0]<135 and abs(a[1]-v[1])<3]
        check(len(starts)==1)
        z=rotate(raw,starts[0])
        def lines(s,out):
            return [i for i in range(1,len(z)) if len(z[i])==2 and
                    abs(z[i][1]-z[i-1][-1])<4 and s*(z[i][0]-z[i-1][-2])>77
                    and (abs(z[i][1]-t)<4 if out else 134<t-z[i][1]<231)]
        high,=lines(-1,True)
        inside,=lines(1,False)
        outside,=lines(-1,False)
        check(1<high<inside<outside)
        return z,high,inside,outside
    z,h,a,b=arms(rows)
    d,j,k,m=arms(donor)
    check(len(z[-1])==6 and len(z[-2])==len(z[-3])==2 and
          [len(v) for v in d[1:j]]==[2,6,2,2] and
          [len(v) for v in d[k:m]]==[2,6,2,2,2,6])
    # Locate each terminal at the old extremity. Keep the donor's bevel,
    # reach into the arm and vertical separation from the upper cut.
    top=transform(d[1:j],bounds(z)[2]-d[j-1][0],z[h][1]-d[j][1])
    def reach(z,a,b):return bounds([z[a-1][-2:]]+z[a:b])[2]
    mid=transform(d[k:m],reach(z,a,b)-reach(d,k,m),z[b][1]-d[m][1])
    # Seat the arm on the stem. The short inside return follows the same
    # stem on its way to the upper horizontal, without a diagonal step.
    x,y=z[a-1]
    u,v=z[a-2][-2:]
    lift=mid[0][1]-y
    check(abs(lift)<6 and 90<y-v<125)
    seat=[x+lift*(x-u)/(y-v),y+lift]
    x,y=z[-2]
    slope=(x-z[-3][0])/(y-z[-3][1])
    tx,ty=z[0]
    check(.15<slope<.21 and 4<ty-y<11 and 10<tx-x<20)
    rise=ty-y
    lead=(top[0][1]-ty)/(top[0][0]-tx)
    join=[x+.7*rise*slope,y+.7*rise,tx-.56*(tx-x),ty-.56*(tx-x)*lead,tx,ty]
    return transform([z[0]]+top+z[h:a-1]+[seat]+mid+z[b:-1]+[join])

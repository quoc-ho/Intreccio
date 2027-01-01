"""Shared projecting ends for small-scale capitals.

A local frame follows the flat ledge from the outside tip into the letter.
The second axis points into the height of the letter. Both handednesses
use precisely the same profile. Sloped shafts supply their own tangent.
"""
from math import hypot

def half(p,head,reach,depth,lean=0,bevel=0):
    """From the outer edge to a tangent on the stem, in the local frame."""
    k=p['head' if head else 'foot'];r=p['tip']
    # An inward diagonal can end behind its tip. Test the horizontal
    # room at the underside of the ledge where the bracket actually starts.
    if min(reach-depth*lean,depth,k)<1:raise ValueError('Serif has no room')
    v=p['vertical'];b=p['horizontal']
    travel=reach-depth*lean
    if r:
        rows=[[r,0],[.45*r,0,0,.45*r,0,r],[0,k-r],
              [0,k-.45*r,.45*r,k,r,k]]
    else:rows=[[0,0],[0,k]]
    rows.append([r+(travel-r)*b,k,reach-depth*v*lean,k+depth*(1-v),reach,k+depth])
    return [[x+bevel*y if i%2==0 else y for x,y in zip(row[::2],row[1::2]) for i in range(2)]
            for row in rows]

def reverse(rows):
    back=[rows[-1][-2:]]
    for row,prev in zip(rows[:0:-1],rows[-2::-1]):
        back.append(row[2:4]+row[:2]+prev[-2:] if len(row)==6 else prev[-2:])
    return back

def end_pair(p,head,reach):
    k=p['head' if head else 'foot'];d=p['depth']+(3 if head else 0)
    l=reach-p['tuck'] if head else reach
    w=p['stem'];outside=[]
    for right in (False,True):
        sign=-1 if right else 1
        bx=w+l if right else -l
        shift=p['bevel']*sign
        # Keep the actual shaft directly over its original x position.
        local=half(p,head,l-shift*(k+d),d,-shift,shift)
        rows=[[v for x,y in zip(r[::2],r[1::2]) for v in (bx+sign*x,y)] for r in local]
        outside+=rows if right else reverse(rows)
    return outside

def retip(z,p,which,projection=None):
    """Find an exterior ledge and walk to the end of its bracket.

    Candidate selection depends on local travel and direction, not command
    numbering. Preserve narrow transitions where a complete turn cannot fit.
    """
    from outlines import segments
    from family import bounds,transform,q
    if projection:z=crown(z,p,projection)
    edges=segments(z)
    n=len(edges)
    l,b,r,t=bounds(z)
    edits={};occupied=set()
    def end(i):return edges[i%n][0]
    def run(i,s):
        a,row=edges[(i if s==1 else i-1)%n]
        return row if s==1 else (row[2:4]+row[:2]+a if len(row)==6 else a)
    # Each selected ledge is addressed by position, from left to right.
    # All other ends keep the ordinary fitted bracket.
    arms={}
    if projection:
        for role,top in [('head',True),('foot',False)]:
            selected=projection.get(role)
            if not selected:continue
            ledges=sorted((a[0],j) for j,(a,d) in enumerate(edges)
                           if len(d)==2 and (a[0]-d[0] if top else d[0]-a[0])>40
                           and abs(d[1]-a[1])<5 and (a[1]>t-12 if top else a[1]<b+12))
            if len(ledges)!=len(selected):raise ValueError(('Check ledges',role,ledges,selected))
            for (_,j),sides in zip(ledges,selected):arms[j]=sides
    for idx,(start,row) in enumerate(edges):
        x,y=start;xx,yy=row[-2:]
        if abs(x-xx)<(39 if idx in arms else min(75,.115*(r-l))) or abs(yy-y)>min(11,.1*abs(x-xx)):continue
        head=xx<x
        if ('head' if head else 'foot') not in which:continue
        if head and min(yy,y)<t-26:continue
        if not head and max(yy,y)>b+27:continue
        if len(row)==6 and max(abs(row[1]-y),abs(row[3]-y))>11:continue
        for s in [1,-1]:
            at=idx+1 if s==1 else idx
            tx,ty=end(at)
            signY=-1 if head else 1
            signX=-s*signY
            def local(u):
                return (u[0]-tx)*signX,(u[1]-ty)*signY
            k=p['head' if head else 'foot']
            # Find the cubic whose far handle is tangent to the shaft.
            side='left' if signX==1 else 'right'
            arm=arms.get(idx) in (side,'both')
            endpos=None
            if arm:
                endpos,u,v,lean,extra=extended_arm(
                    run,at,s,local,k,projection.get('min_flank',57))
            else:
                for step in range(1,min(10,n)):
                    row=run(at+(step-1)*s,s)
                    u,v=local(row[-2:])
                    if v< -5 or v>k+100 or abs(u)>156:break
                    if v<=k+7:continue
                    if len(row)!=6 or u<22:break
                    ax,ay=local(row[2:4])
                    if v-ay<4 or abs(u-ax)>.82*(v-ay):break
                    endpos=step
                    break
            if not endpos:continue
            last=at+s*endpos
            # The final tangent is supplied by the continuing edge.
            nextrow=run(last,s)
            nx,ny=local(nextrow[:2])
            if arm:
                v+=extra;u+=extra*lean
            else:
                if ny-v<1 or abs(nx-u)>.82*(ny-v):continue
                if abs((nx-u)/(ny-v)-(u-ax)/(v-ay))>.27:continue
                lean=(nx-u)/(ny-v)
            h0,h1=sorted([at,last])
            span=set(range(h0,h1))
            if {j%n for j in span}&occupied:continue
            going=u-(v-k)*lean
            if arm:
                if not 14<going<130 or not 10<v-k<90:
                    raise ValueError(('Unexpected arm projection',tx,ty,going,v-k))
            elif not 23<going<150 or not 10<v-k<100:continue
            bevel=(p['slant']+p['bevel'])*signX*signY
            # Preserve the outer endpoint of the ledge throughout, so
            # the neighbouring bowl, diagonal or crosspiece never moves.
            raw=half(p,head,u+p['tip']-v*bevel,v-k,lean-bevel,bevel)
            part=[[val for a,c in zip(rr[::2],rr[1::2]) for val in
                   (tx+signX*(a-p['tip']),ty+signY*c)] for rr in raw]
            if arm and extra and s<0:
                # The shortened straight flank precedes this reversed bracket.
                prior=edges[(last-1)%n][1]
                if len(prior)!=2:raise ValueError('Curved inner flank')
                prior[:]=part[-1][-2:]
            if not arm or not extra:
                assert all(abs(a-c)<.01 for a,c in zip(part[-1][-2:],end(last)))
            if s<0:part=reverse(part)
            edits[h0%n]=(endpos,part,'head' if head else 'foot')
            occupied.update(i%n for i in span)
    if not edits:return z,[]
    start=next(j for j in range(n) if j not in occupied and (not projection or (j-1)%n not in occupied))
    result=[end(start)];spans=[]
    step=0
    while step<n:
        i=(step+start)%n
        if i in edits:
            count,run1,role=edits[i]
            spans.append((len(result),len(result)+len(run1)-1,role+' serif and bracket'))
            result.extend(run1[1:])
            step+=count
        else:
            result.append(edges[i][1]);step+=1
    return transform(result),spans

def crown(z,p,projection):
    """Unite the pieces of a split ledge before the two brackets are fitted."""
    from figures import rotate
    from family import bounds
    from outlines import segments
    low,high=bounds(z)[1::2]
    point=next(a for a,r in segments(z) if len(r)==2 and abs(r[1]-a[1])>80)
    z=[list(c) for c in rotate(z,point)]
    if projection.get("root"):arm_root(z,p,projection["root"])
    out=[z[0]]
    last=0
    for a,b in zip(z,z[1:]):
        x,y=a[-2:]
        u,v=b[-2:]
        level=1 if y<low+8 and u>x+12 else -1 if y>high-8 and u<x-12 else 0
        if max(abs(d-y) for d in b[1::2])>4:level=0
        if level and level==last:out.pop()
        out.append([u,v] if level else b)
        last=level
    if projection.get('diagonal_corner'):
        # The short ledge at the upper left of N begins at a curve. Keep
        # that diagonal and carry it onto the flat with a short round.
        hits=[i for i,(a,g,c,d) in enumerate(zip(out,out[1:],out[2:],out[3:]))
              if len(g)==len(d)==2 and len(c)==6 and g[1]-a[-1]>200
              and d[1]>high-8 and 0<d[1]-g[1]<5 and c[4]-d[0]>40]
        if len(hits)!=1:raise ValueError('Check diagonal shoulder')
        i=hits[0]
        a,g,c,d=out[i:i+4]
        slope=(g[0]-a[-2])/(g[1]-a[-1])
        rise=6
        x=g[0]+(d[1]-rise-g[1])*slope
        g[:]=[x,d[1]-rise]
        c[:]=[x+slope*rise*.70,d[1]-.30*rise,x-8,d[1],x-16,d[1]]
    return out

def extended_arm(run,at,s,local,k,min_flank=57):
    """Seat a bracket on the first long flank, even when it meets the
    underside of the serif before it leaves room for a turn."""
    for step in range(1,9):
        u,v=local(run(at+(step-1)*s,s)[-2:])
        far=run(at+step*s,s)
        x,y=local(far[-2:])
        if y-v<min_flank:continue
        if len(far)==6:
            # Optical K has a gently curved stem in the large cuts.
            if y-v<175 or v-k<12:continue
            x,y=local(far[:2])
            if y-v<50 or abs(x-u)>22:continue
        lean=(x-u)/(y-v)
        if not (k-3<v<k+90 and abs(lean)<2.35):break
        # Keep the long straight flank collinear. Set aside a short depth
        # for the tight returns on the insides of X, Y and K.
        return step,u,v,lean,max(0,12+k-v)
    raise ValueError('Raised arm does not have a suitable diagonal')

def arm_root(z,p,factor):
    """Spread the contacts of a raised K along their own stem flanks.
    The outer corner, the tip of the leg and the stem angles stay fixed."""
    lower=[i for i in range(1,len(z)-2) if len(z[i])==len(z[i+1])==2
           and 115<z[i][1]-z[i-1][-1]<145 and 185<z[i+1][0]-z[i][0]<225
           and 155<z[i][1]-z[i+1][1]<182 and len(z[i+2])==6]
    upper=[i for i in range(1,len(z)-1) if len(z[i])==len(z[i+1])==2
           and 225<z[i-1][-2]-z[i][0]<260 and 115<z[i-1][-1]-z[i][1]<145
           and 88<z[i+1][1]-z[i][1]<122]
    if len(lower)!=1 or len(upper)!=1:raise ValueError('Missing arm or leg')
    i,j=lower[0],upper[0]
    a,b=z[i],z[j]
    width=b[1]-a[1]
    rise=(factor*p['head']-width)/2
    if not (4<=width<=14 and 1<=b[0]-a[0]<=5 and 5<rise<13):
        raise ValueError('Unexpected arm width')
    for point,stem,d in [(a,z[i-1],-rise),(b,z[j+1],rise)]:
        point[0]+=d*(point[0]-stem[-2])/(point[1]-stem[-1])
        point[1]+=d
    # Continue the lower diagonal into the existing round at its foot.
    end,rounding=z[i+1:i+3]
    slope=(end[1]-a[1])/(end[0]-a[0])
    rounding[1]=end[1]+(rounding[0]-end[0])*slope
    # Bound the return by the tangent intersection so it never curls back.
    hip=end[0]+(rounding[5]-end[1])/slope
    rounding[2]=max(rounding[2],hip+.35)
    if not end[0]<rounding[0]<hip<rounding[2]<rounding[4]:
        raise ValueError('Unexpected diagonal foot')

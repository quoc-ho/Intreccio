"""The lower return of t. Native x,y coordinates, y up.

Locate both flanks below the crossbar. The open foot of t has one
low point followed by a rising edge and a short backward cut. This
distinguishes it from either of the two feet of f in a ligature.
"""
from family import Part, bounds, inventory, profile_for, original, linked, transform, positioned
from outlines import segments

SHAFT_HANDLE = .40


def returns(z):
    edges = segments(z)
    for i, (start, down) in enumerate(edges):
        fall = start[1] - down[-1]
        if fall < 82 or abs(start[0] - down[-2]) > .48 * fall:
            continue
        # Follow the whole turn, including the closing edge. The two
        # flanks must go back to the same crossbar.
        arc = []
        for j in range(1, len(edges)):
            u, up = edges[(i+j) % len(edges)]
            arc.append(u)
            if up[-1] > start[1]-55:
                break
        if len(up) != 2 or len(arc) < 4 or abs(up[1]-start[1]) > 50:
            continue
        if up[1]-u[1] < 80 or abs(up[0]-u[0]) > .48*(up[1]-u[1]):
            continue
        if up[0] < start[0]+25:
            continue
        tip = max(arc, key=lambda a:a[0])
        low = min(arc, key=lambda a:a[1])
        if any(v[1] >= u[1] for u,v in zip(arc,arc[1:arc.index(low)+1])):
            continue
        if tip[0] < u[0]+40 or low[1] > tip[1]-25:
            continue
        # The heel must turn to the right. Reject a leftward serif.
        if low[0] <= down[-2] or arc.index(low) >= arc.index(tip):
            continue
        back = arc[arc.index(tip)+1:]
        if not back or back[0][1] <= tip[1]:
            continue
        yield i, j, start, up, low, tip, back[0], min(back,key=lambda a:a[1])


def arc(x,y,stem,height,lean,u,v,slope):
    """One continuous turn from a stem to an ascending terminal.

    Match curvature on both sides of the low tangent. For a cubic
    with first handle h the curvature there is 2*d/(3*h*h), where
    d is the normal distance to its second control. Keep the other
    handle on the convex side of the cut tangent.
    """
    width = x-stem
    dx,dy = u-x,v-y
    ratio = (.54*dy/(SHAFT_HANDLE*height))**.5
    left = min(.57*width, .47*dx/ratio)
    right = left*ratio
    m = max(slope, dy/(dx-1.05*right))
    return [[stem+height*lean,y+height],
            [stem+SHAFT_HANDLE*height*lean,y+SHAFT_HANDLE*height, x-left,y,x,y],
            [x+right,y,u-.46*dy/m,v-.46*dy,u,v]]


def foot(profile, start, top, low, tip, cut, seat, fitted):
    b = low[1]
    lean = profile['lean']
    # Work from the crossbar. Preserve the two live junctions and the
    # optical weight instead of normalizing the whole letter.
    left = start[0] - (start[1]-b)*lean
    right = top[0] - (top[1]-b)*lean
    outside,inside = profile['bend']
    if fitted:
        # A reduced or alternate design has its own reach, overshoot,
        # reinforcement and cut. Keep those landmark dimensions.
        tx,ty = tip
        cx,cy = cut
        x = low[0]
        ix,iy = seat
    else:
        x = left + profile['heel']
        ix = right + profile['seat']
        iy = b + profile['weight']
        tx = left + profile['reach']
        ty = b + profile['lift']
        dx,dy = profile['cut']
        cx,cy = tx-dx,ty+dy
    # The short italic pocket needs enough room to round the corner
    # after the shaft is projected to its real depth.
    if lean:
        ix = max(ix, right+(iy-b)*lean + 10)
    if not (left < x < tx and right < ix < cx and b < iy < cy and ty < cy):
        raise ValueError(('Invalid return',start,top,low,tip,cut,seat))
    outer,inner = profile['slope']
    exterior = arc(x,b,left,outside,lean,tx,ty,outer)
    pocket = arc(ix,iy,right+(iy-b)*lean,inside,lean,cx,cy,inner)
    from terminals import reverse
    return transform(exterior+reverse(pocket))



def raised_head(rows, profile):
    """Balance the raised italic head over the new return.

    The shoulder has its own lean above the bar. Hold the left spur
    and the cut of the foot. Keep the right bracket tangent to the
    ascending flank, and fit the shoulder between the two terminals.
    """
    (_,_,start,end,*other),=returns(rows)
    lx,ly=start
    rx,ry=end
    ((u,v),(x,y)),=[(a[-2:],b) for a,b in zip(rows,rows[1:])
                   if len(b)==2 and a[-1]>ly+20 and b[-1]>a[-1]+35]
    cap_shift=profile['lean head']-(x-u)/(y-v)
    setback=profile['setback']
    def move(x,y):
        if y<ry-20:
            return x
        if y>v:
            return x-setback+cap_shift*(y-v)
        if x>rx+36:
            return x-setback*.45
        if x<lx-18:
            return x
        return x-setback
    new=[]
    for a,b in zip(rows[-1:]+rows,rows):
        z=[v for x,y in zip(b[::2],b[1::2]) for v in (move(x,y),y)]
        if len(b)==6 and a[-2:]==end:
            z[0]=rx-setback+profile['lean']*(b[1]-ry)
        if len(b)==6 and a[-2:]==[x,y]:
            z[0]=move(x,y)+profile['lean head']*(b[1]-y)
        if len(b)==6 and b[-2]<lx-18 and b[-1]>ly+8:
            z[2:4]=b[2:4]
        new.append(z)
    return transform(new)


def raised_hints(old,result,prior):
    """Follow the two switches at the exit and inner seat across a new seam."""
    from fontTools.misc.roundTools import otRound
    part,=result
    z=part.rows
    (i,j,start,end,low,tip,cut,seat),=returns(z)
    # The high cuts already use the two surviving horizontal pairs.
    # For the lower cuts retain the explicit switch at the terminal.
    levels={otRound(r[-1]):k for k,r in enumerate(z)}
    masks=[]
    for pos,kind,active in prior['masks']:
        k=levels[otRound(old[0][pos][-1])] if pos else 0
        masks.append([k,kind,active])
    h=[list(pair) for pair in prior['h']]
    h[1]=[otRound(tip[1]),otRound(cut[1])-otRound(tip[1])]
    l,r=map(otRound,(z[i+1][-2],z[i+j][-2]))
    if r<=l or len(h)!=3:
        raise ValueError('Unexpected raised t hints')
    return dict(h=h,v=[[l,r-l]],masks=masks,commands=len(z))

def construct(rid,spec):
    key = profile_for(spec['profile'])
    profile = inventory()['profiles'][spec['profile']]
    parts = original(rid).copy()
    if 'lean head' in profile:
        from dataclasses import replace
        p,=parts
        parts=[replace(p,rows=raised_head(p.rows,profile))]
    matches = [(k,match) for k,p in enumerate(parts) for match in returns(p.rows)]
    if len(matches)!=1:
        raise ValueError(('Ambiguous t return',rid,matches))
    k,(i,j,start,top,*landmarks) = matches[0]
    p = parts[k]
    edges = segments(p.rows)
    if spec.get('fit_shaft'):
        # A reduced italic can have an incurved flank. Projecting the
        # main slope all the way down would erode its left sidebearing.
        # Bound the first handle by the original flank, measured through
        # the heel, and use the same inclination on the two stem edges.
        low = landmarks[0]
        flank = [start]
        for _, edge in (edges[i:]+edges[:i])[:j]:
            flank.append(edge)
            if edge[-2:] == low:
                break
        run = start[0] - bounds(flank)[0]
        fall = start[1] - low[1] - SHAFT_HANDLE*profile['bend'][0]
        if run <= 0 or fall <= 0 or flank[-1][-2:] != low:
            raise ValueError(('Unresolved italic shaft',rid))
        profile = dict(profile, lean=min(profile['lean'],run/fall))
    turn = foot(profile,start,top,*landmarks,spec.get('fitted',False))
    # Start the contour on the shaft. The last segment closes the
    # contour on the other side of the bar, wherever the old seam was.
    rest = (edges[i:]+edges[:i])[j:]
    rows = [start]+turn+[r for _,r in rest]
    if rows[-1]==start:
        rows.pop()
    spans = ((key,1,3,'shaft and heel'),(key,3,6,'rising stroke and cut'),
             (key,6,7,'inside return'))
    if 'lean head' in profile:
        spans+=((key,7,len(rows),'raised crossbar and shoulder'),)
    parts[k] = Part(rows,'t return',(*p.parents,key),spans)
    return parts


def placed(spec):
    """Rotate the complete letter for the phonetic turned t."""
    sx,sy,x,y = spec['matrix']
    return [Part(transform(p.rows,x,y,sx,sy),'turned t',p.parents,p.spans,
                 placement=positioned(p,x,y,sx,sy))
            for p in linked(spec['base'])]

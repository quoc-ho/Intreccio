"""Small CFF construction primitives for shared, live joins in the design layer."""
import math
import pathops
from family import Part,transform,q,bounds,box,shift,profile_for,inventory

def parents(*parts):
    return tuple(dict.fromkeys(k for p in parts for k in p.parents))

def path(contours):
    a=pathops.Path()
    for z in contours:
        a.moveTo(*z[0])
        for r in z[1:]:
            if len(r)==2:a.lineTo(*r)
            else:a.cubicTo(*r)
        a.close()
    return a

def contours(a):
    out=[]
    for verb,points in a.segments:
        if verb=='closePath':
            if len(z[-1])==2 and z[-1]==z[0]:z.pop()
            if len(z)>=2:out.append(z)
            continue
        if verb=='moveTo':z=[]
        if verb=='qCurveTo':
            from fontTools.pens.basePen import decomposeQuadraticSegment
            for (x,y),(u,v) in decomposeQuadraticSegment(points):
                ax,ay=z[-1][-2:]
                z.append([q((ax+2*x)/3),q((ay+2*y)/3),q((u+2*x)/3),q((v+2*y)/3),q(u),q(v)])
            continue
        if verb not in ('lineTo','curveTo','moveTo'):raise ValueError(verb)
        r=[q(v) for p in points for v in p]
        if z and r[-2:]==z[-1][-2:]:
            if len(r)>2 and max(math.dist(r[j:j+2],r[-2:]) for j in [0,2])>0.1:
                raise ValueError('Collapsed cubic')
            continue
        if z and len(r)==6 and (r[:2]==z[-1][-2:] or r[2:4]==r[-2:] or r[:2]==r[2:4]):
            a0=z[-1][-2:];d=r[-2:]
            if math.dist(a0,d)>2:raise ValueError('Check very short handle')
            r=d
        z.append(r)
    return out

def intact_counter(z, original, additions):
    """A Boolean union can split an untouched curve at an extremum.

    A result near the same bounds is a candidate only. Restore a counter
    solely when no added ink enters the original hole. Do not refit, split
    or round any of the original control points.
    """
    candidate=path([z])
    if not candidate.clockwise:
        return None
    for part in original:
        donor=path([part.rows])
        if not donor.clockwise:
            continue
        if any(abs(a-b)>1/64 for a,b in zip(candidate.bounds,donor.bounds)):
            continue
        if any(pathops.op(donor,path([p.rows]),pathops.PathOp.INTERSECTION).area
               for p in additions):
            continue
        if abs(pathops.op(donor,candidate,pathops.PathOp.XOR).area)>1:
            continue
        return part
    return None


def merge(original,additions,role,extra=()):
    p=path([o.rows for o in original])
    for stroke in additions:
        p=pathops.op(p,path([stroke.rows]),pathops.PathOp.UNION,fix_winding=True,
                     keep_starting_points=True,clockwise=False)
    sources=parents(*original,*additions)+tuple(extra)
    pieces=contours(p)
    result=[]
    # Preserve ownership of completely untouched contours, especially counters.
    for z in pieces:
        preserved=next((o for o in original+additions if o.rows==z),None)
        if preserved is None:
            preserved=intact_counter(z,original,additions)
        if preserved:
            result.append(preserved)
        else:
            side='counter' if path([z]).clockwise else 'boundary'
            result.append(Part(z,role+' '+side,sources))
    return result

def circle(x,y,r,reverse=False,steps=12):
    a=math.tau/steps*(-1 if reverse else 1);k=4/3*math.tan(a/4)
    z=[[x+r,y]]
    for i in range(steps):
        t=i*a;u=(i+1)*a
        c,s=math.cos(t),math.sin(t)
        m,n=math.cos(u),math.sin(u)
        z.append([x+r*(c-k*s),y+r*(s+k*c),x+r*(m+k*n),y+r*(n-k*m),x+r*m,y+r*n])
    return transform(z)

def rect(x,y,w,h,r=0):
    if not r:return [[x,y],[x+w,y],[x+w,y+h],[x,y+h]]
    r=min(r,w/2,h/2)
    if r*2 in (w,h):raise ValueError('A corner consumes an edge')
    k=r*.55228474983
    l=x;b=y;t=b+h;a=l+w
    return transform([[l+r,b],[a-r,b],[a-r+k,b,a,b+r-k,a,b+r],[a,t-r],
           [a,t-r+k,a-r+k,t,a-r,t],[l+r,t],[l+r-k,t,l,t-r+k,l,t-r],
           [l,b+r],[l,b+r-k,l+r-k,b,l+r,b]])

def stroke(x,y,u,v,w):
    dx=u-x;dy=v-y;f=w/(2*math.hypot(dx,dy));nx=-dy*f;ny=dx*f
    return transform([[x-nx,y-ny],[u-nx,v-ny],[u+nx,v+ny],[x+nx,y+ny]])

def segments(z):
    return [(z[j-1][-2:],row) for j,row in enumerate(z[1:],1)]+(
           [(z[-1][-2:],z[0])] if z[-1][-2:]!=z[0] else [])

def span_by_location(z,select,parent,label):
    spans=[]
    for i,(a,r) in enumerate(segments(z),1):
        if i==len(z):break
        if select(a,r):
            if spans and spans[-1][2]==i:
                spans[-1]=(parent,spans[-1][1],i+1,label)
            else:spans.append((parent,i,i+1,label))
    return tuple(spans)

def revised(p,rows,role,parent,select=None):
    spans=span_by_location(rows,select,parent,role) if select else ()
    return Part(rows,role,(*p.parents,parent),spans)

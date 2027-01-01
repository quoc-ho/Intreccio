"""Interior joins of the parallel arrow signs, in a local rightward frame."""
from family import Part, original, profile_for, inventory, transform, q
from outlines import segments, span_by_location
from figures import rotate


def bridge(p,spec,key,settings):
    ex,ey=spec['direction']
    if (ex,ey) not in ((1,0),(-1,0),(0,1),(0,-1)):
        raise ValueError('Arrow direction')
    def local(x,y):
        return x*ex+y*ey,y*ex-x*ey
    def world(x,y):
        return [x*ex-y*ey,y*ex+x*ey]

    # Each shaft supplies two long straight edges. Find their leading ends.
    runs=[]
    for a,r in segments(p.rows):
        if len(r)!=2:continue
        u,v=local(*a)
        x,y=local(*r)
        if v==y and abs(x-u)>500:
            runs.append((y,r if x>u else a,x>u))
    runs.sort()
    count=spec['count']
    if count not in (2,3) or len(runs)!=2*count:raise ValueError('Arrow shafts')
    # Begin on a shaft so no new joint crosses the closing seam.
    z=rotate(p.rows,runs[0][1])
    spans=[];edits=[]
    for row in range(count):
        bottom,top=runs[2*row:2*row+2]
        if not (bottom[2] and not top[2] and 35<top[0]-bottom[0]<55):
            raise ValueError('Opposed shaft edges required')
        if not row:continue
        prior=runs[2*row-1]
        # A small curved turn off each shaft gives the start of the wing.
        i,=[k+1 for k,r in enumerate(z[:-1]) if r[-2:]==bottom[1]]
        j,=[k-1 for k,r in enumerate(z[:-1]) if r[-2:]==prior[1]]
        u,t=local(*z[i][-2:])
        v,b=local(*z[j][-2:])
        if not (i+4<j and 180<t-b<240 and abs(u-v)<3 and len(z[i])==len(z[j+1])==6
                and 4<bottom[0]-t<12 and 4<b-prior[0]<12):
            raise ValueError('Check arrow shoulders '+p.id)
        a,c=local(*z[i][2:4]);d,f=local(*z[j+1][:2])
        if not (a-u==c-t>0 and d-v==b-f>0):raise ValueError('Check arrow tangents')

        # Continue the diagonal tangents. Round one tip between the wings.
        # Quantize the common anchor first to keep both tangent ratios.
        y=(t+b)*.5
        pin=q((u+v)*.5-settings['depth']*(t-b)*.5)
        corner=settings['turn']
        lead=(t-b)*.14
        shoulder=round((t-b)*.53)/4
        slope=settings['slope']
        reach=corner*5/6
        lines=[
            world(u-lead,t-lead)+world(pin+shoulder*slope,y+corner+shoulder)+world(pin,y+corner),
            world(pin-reach*slope,y+corner-reach)+world(pin-reach*slope,y-corner+reach)+world(pin,y-corner),
            world(pin+shoulder*slope,y-corner-shoulder)+world(v-lead,b+lead)+world(v,b)]
        edits.append((i,j,lines))

    result=[];start=0
    for i,j,lines in sorted(edits):
        if i<start:raise ValueError('Overlapping arrow joints')
        result.extend(z[start:i+1])
        spans.append((key,len(result),len(result)+len(lines),'interior arrowhead joint'))
        result.extend(lines)
        start=j+1
    result.extend(z[start:])
    # Carry surviving shared shaft and terminal references through rotation.
    runs=segments(p.rows)
    for src,a,b,label in p.spans:
        old=runs[a-1:b-1]
        spans.extend(span_by_location(result,lambda u,r:(u,r) in old,src,label))
    return Part(transform(result),'parallel arrows',(*p.parents,key),tuple(spans))


def parallel_arrows(rid,spec):
    p,=original(rid)
    ref=spec['profile']
    return [bridge(p,spec,profile_for(ref),inventory()['profiles'][ref])]

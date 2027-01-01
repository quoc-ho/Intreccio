"""Two common horizontal edges for the MATH overbrace and underbrace parts."""
from family import Part, inventory, original, profile_for
from outlines import segments


def stem(spec):
    p=inventory()['profiles'][spec['profile']]
    return [p[spec['side']],p['thickness']]


def align(part,spec):
    base,weight=stem(spec)
    key=profile_for(spec['profile'])
    if not 48<=weight<=80:raise ValueError('Check brace weight')
    # Each connector has two long edges. Locate both through the seam.
    arms=[(i,a,b) for i,(a,b) in enumerate(segments(part.rows),1)
          if len(b)==2 and abs(a[0]-b[0])>900]
    count=spec['connectors']
    if count not in (1,2) or len(arms)!=2*count:raise ValueError('Check brace connectors')
    moved={}
    spans=list(part.spans)
    levels=[0,0]
    for i,a,b in arms:
        side=int((a[1]+b[1])/2>base+weight/2)
        y=base+weight*side
        levels[side]+=1
        if abs(a[1]-b[1])>2 or max(abs(a[1]-y),abs(b[1]-y))>16:
            raise ValueError('Check brace position')
        for point in a,b:moved[tuple(point)]=y
        spans.append((key,i,i+1,'brace connector'))
    if levels!=[count,count]:raise ValueError('Unpaired brace edges')
    z=[]
    for idx,row in enumerate(part.rows):
        p=tuple(row[-2:])
        y=moved.get(p,p[1])
        if len(row)==2:z.append([p[0],y])
        else:
            # Carry both handles with their own anchors. The center tip,
            # outer terminals and all other portions stay as drawn.
            prev=tuple(part.rows[idx-1][-2:])
            u,v,x,t=row[:4]
            z.append([u,v+moved.get(prev,prev[1])-prev[1],x,t+y-p[1],p[0],y])
    return Part(z,'brace assembly',(*part.parents,key),tuple(spans))


def connector(rid,spec):
    part,=original(rid)
    return [align(part,spec)]


def long_arm(a,r):
    return len(r)==6 and abs(r[-2]-a[0])>1200


def offsets(rows):
    shifts=[0]
    for a,r in zip(rows,rows[1:]):
        shifts.append(shifts[-1]+(2 if long_arm(a[-2:],r) else 0))
    return [0]+[i+delta for i,delta in enumerate(shifts,1)]


def remap(hints,before,after):
    # The retained endpoints identify the original hint transitions.
    z=offsets(before)
    if (hints['commands']!=len(before) or hints.get('flex') or z[-1]!=len(after)
        or any(row[-2:]!=after[z[i+1]-1][-2:] for i,row in enumerate(before))):
        raise ValueError('Check brace sweep hint positions')
    out=dict(hints,commands=len(after))
    if 'masks' in hints:out['masks']=[[z[i],op,active] for i,op,active in hints['masks']]
    return out


def sweep(rid,spec):
    """Hold the long arm level briefly, then carry its full rise to the center."""
    p,=original(rid)
    key=profile_for(spec['profile'])
    settings=inventory()['profiles'][spec['profile']]
    lead=settings['level']
    handle=settings['handle']
    if not 0<lead<.2 or not 0<handle<.2:raise ValueError('Check brace sweep')
    z=[p.rows[0]]
    index=offsets(p.rows)
    spans=[(src,index[a],index[b],label) for src,a,b,label in p.spans]
    count=0
    for r in p.rows[1:]:
        x,y=z[-1][-2:]
        if not long_arm((x,y),r):
            z.append(r)
            continue
        u,v=r[-2:]
        if r[1]!=y or r[3]!=v or not 6<=abs(y-v)<=9:
            raise ValueError('Check brace arm tangents '+rid)
        start=x+round((u-x)*lead)
        end=u-round((u-x)*lead)
        step=round((u-x)*handle)
        spans.append((key,len(z),len(z)+3,'long brace sweep'))
        z.extend([[start,y],[start+step,y,end-step,v,end,v],[u,v]])
        count+=1
    if count!=4:raise ValueError('Missing long brace arm '+rid)
    return [Part(z,'brace sweep',(*p.parents,key),tuple(spans))]

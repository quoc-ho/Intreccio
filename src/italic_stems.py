"""Local optical corrections for italic small J and selected raised stems.

Identify the two boundaries in the letter's own pen frame. The free shelf
ends, remote bowls and the tips of E/F keep their own angles and positions.
The local axis correction reaches full strength across the entire stem.
"""
from math import tan, radians


def register(contours, profile):
    """Change inclination inside the stroke with fixed outside terminals.

    Find the longest straight of each requested orientation. Where an
    arm or a bowl interrupts the other edge, include its shorter sections
    in proportion to their vertical run. Keep optical taper and the weight
    across the central horizontal. Use the same registration for counters.
    """
    edges = []
    for z in contours:
        for a,b in zip(z,z[1:]+z[:1]):
            dy = b[-1]-a[-1]
            if len(b)!=2 or abs(dy)<60:
                continue
            slope = (b[0]-a[-2])/dy
            if .12 < slope < .37:
                edges.append((a[-2:],b,slope,dy))
    reverse = profile.get('reference')=='rise'
    choices = [e for e in edges if (e[3]>0)==reverse]
    a,b,lean,run = max(choices,key=lambda e:abs(e[3]))
    if abs(run)<profile['depth']:
        raise ValueError('Missing extended flank')
    pivot = (a[1]+b[1])/2
    x0 = (a[0]+b[0])/2
    if profile.get('holdEntry'):
        # Fix the entry under the cross stroke of a preceding K.
        pivot = max(a[1],b[1])+16
        x0 = a[0]+lean*(pivot-a[1])
    def distance(point):
        return (point[0]-x0-lean*(point[1]-pivot))*(-1 if reverse else 1)
    mates = [(s,abs(dy),(distance(u)+distance(v))/2) for u,v,s,dy in edges
             if dy*run<0 and 43<distance(u)<120 and 43<distance(v)<120
             and abs(s-lean)<.05]
    if not mates:
        raise ValueError('Missing inside flank')
    length = sum(t for _,t,_ in mates)
    width = sum(t*w for _,t,w in mates)/length
    slope = (lean + sum(s*t for s,t,_ in mates)/length)/2
    # A flared ascender's shorter inside flank gauges taper. The
    # long, continuous outside edge establishes the apparent angle.
    if profile.get('flared'):
        slope=lean
    target = tan(radians(profile['degrees']))
    change = target-slope
    if not .006 < abs(change) < .155:
        raise ValueError(('Unexpected stem inclination',slope))
    # The register stays constant through both edges, bracket roots and
    # nearby controls. It falls to zero before the distant ledges and
    # terminals. Carry the derivative at each end through its cubic handle.
    reach = profile['reach']
    def shift(point,control):
        x,y = point
        u,v = control
        q = distance(point)
        gap = max(-q,q-width)-profile['margin']
        t = max(0,min(1,gap/reach))
        f = 1-t*t*(3-2*t)
        dx = f*(v-pivot)
        if v==y:
            d=distance(control)
            m=max(0,min(1,(max(-d,d-width)-profile['margin'])/reach))
            dx=(1-m*m*(3-2*m))*(v-pivot)
        return [u+change*dx,v]
    result=[]
    for z in contours:
        rows=[]
        for prev,r in zip(z[-1:]+z,z):
            end = r[-2:]
            head = [] if len(r)==2 else shift(prev[-2:],r[:2])+shift(end,r[2:4])
            rows.append(head+shift(end,end))
        result.append(rows)
    # A line spans both endpoint neighborhoods. Turn the adjoining
    # handle with that line at a smooth transition. Preserve its length
    # and the polarity of the join. Leave level contacts horizontal.
    for z,new in zip(contours,result):
        n=len(z)-1 if z[0]==z[-1][-2:] else len(z)
        for i in range(n):
            prev,j=(i-1)%n,(i+1)%n
            tip,z0,z1=z[i],z[prev],z[j]
            if len(tip)==len(z1):continue
            if len(tip)==2:
                anchor=tip
                old=z0[-2:]
                changed=new[prev][-2:]
                handle=z1[:2]
                curve,slot=j,0
            else:
                anchor=tip[-2:]
                old=z1
                changed=new[j]
                handle=tip[2:4]
                curve,slot=i,2
            def vec(a,b):return complex(a[0]-b[0],a[1]-b[1])
            direction=vec(old,anchor)
            if abs(direction)<2 or handle[1]==anchor[1]:continue
            if abs(direction)>90 and handle==new[curve][slot:slot+2] and anchor==new[i][-2:]:continue
            fraction=vec(handle,anchor)/direction
            if fraction.real>=0 or abs(fraction.imag)>.04*abs(fraction):continue
            transformed=vec(changed,new[i][-2:])
            actual=vec(new[curve][slot:slot+2],new[i][-2:])
            goal=fraction*transformed
            if abs(actual)>.01 and abs(goal)>.01:
                new[curve][slot]=new[i][-2]+goal.real*abs(actual)/abs(goal)
                new[curve][slot+1]=new[i][-1]+goal.imag*abs(actual)/abs(goal)
    return result


def small_j(rows, profile):
    """One optical J shaft for the small cap and its three dependents."""
    new, = register([rows], profile)
    spans=[]
    for i,(old,r) in enumerate(zip(rows,new)):
        if old!=r:
            if spans and spans[-1][1]==i:
                spans[-1][1]+=1
            else:
                spans.append([i,i+1,'small J shaft and adjoining turns'])
    rows[:] = new
    return spans


def raised(parts, key):
    """Resolve both sides together after the bowl and serif recipes."""
    from family import inventory, profile_for, Part
    profile = inventory()['profiles'][key]
    ref = profile_for(key)
    contours = register([part.rows for part in parts],profile)
    def part(p,z):
        links = (*p.parents,ref,'italic_stems.py#raised')
        return Part(z,p.role,links,(*p.spans,(ref,1,len(z),'raised italic stem and counter')))
    return [part(p,z) for p,z in zip(parts,contours)]


def native(rid,spec):
    """Unchanged recipe, including the existing serif and bowl makers."""
    from family import original, compose
    if spec['method']=='raised stem':
        return original(rid)
    local = dict(spec)
    del local['incline'],local['profile']
    return compose(rid,local)


def keep_hints(rid,spec,old,result,prev):
    """Retain horizontal choices, mask slots and vertical ownership.

    Recreate the native terminal recipe's hint selection before moving
    stroke edges. Map a moved vertical edge through its own boundary.
    A repeated x elsewhere cannot substitute for a missing boundary.
    """
    from family import matching, transform
    from fontTools.misc.roundTools import otRound
    before = [transform(p.rows) for p in native(rid,spec)]
    if before!=old:
        ys={otRound(r[-1]) for z in before for r in z}
        xs={otRound(r[-2]) for z in before for r in z}
        h,v=matching(prev['h'],ys),matching(prev['v'],xs)
        shape=lambda c:[[len(r) for r in z] for z in c]
        if shape(old)!=shape(before) or h!=prev['h'] or v!=prev['v']:
            prev=dict(commands=sum(map(len,before)),h=h,v=v)
    shifts={}
    for z,part in zip(before,result,strict=True):
        for a,b in zip(z,part.rows,strict=True):
            if a[-1]!=b[-1] or len(a)!=len(b):
                raise ValueError('Changed raised contour topology')
            shifts.setdefault(otRound(a[-2]),set()).add(otRound(b[-2]))
    def edge(x):
        choices=shifts.get(x,{x})
        if len(choices)>1 and x not in choices:
            raise ValueError(('Ambiguous moved stem',rid,x,choices))
        return x if x in choices else next(iter(choices))
    stems = [[edge(a),edge(a+b)-edge(a)] for a,b in prev['v']]
    if any(width<=0 for a,width in stems):
        raise ValueError(('Reversed vertical edge',rid))
    return dict(prev,v=stems)

"""Through-rules for Latin barred letters. Measure the donor stem in the
actual face, including its inclination, then project the rule across it.
"""
from family import Part,profile_for,transform,inventory,linked,box,style,q
from outlines import merge,rect,segments,span_by_location
from fontTools.misc.bezierTools import solveCubic

def intersections(parts,y):
    """Real intersections with y on the open part of a stem, left to right."""
    hits=[]
    for p in parts:
        for u,r in segments(p.rows):
            if len(r)==2:
                if min(u[1],r[1])<=y<max(u[1],r[1]):
                    hits.append(u[0]+(y-u[1])*(r[0]-u[0])/(r[1]-u[1]))
            else:
                y0,y1,y2,y3=u[1],*r[1::2]
                if not min(y0,y1,y2,y3)<=y<=max(y0,y1,y2,y3):continue
                for t in solveCubic(y3-3*y2+3*y1-y0,3*y2-6*y1+3*y0,3*(y1-y0),y0-y):
                    if 0<=t<1:
                        a=1-t
                        hits.append(a*a*a*u[0]+3*a*a*t*r[0]+3*a*t*t*r[2]+t*t*t*r[4])
    return sorted(hits)

def rule(rid,spec):
    shape=spec['sign']
    key=profile_for(spec['profile'])
    a=inventory()['profiles'][spec['profile']]
    base=linked(spec['base'],'letter',*spec.get('offset',(0,0)))
    if 'inset' in spec:
        # Preserve full stem and bowl weights. In a narrow italic D the
        # two flanks move as units and only the intervening space shortens.
        l,b,r,t=box(base);w=r-l
        def placed(x,y):
            u=max(0,min(1,((x-l)/w-.35)/.45))
            return q(x+spec['inset']*(1-u*u*(3-2*u)))
        for p in base:
            p.rows=[[v for x,y in zip(row[::2],row[1::2]) for v in (placed(x,y),y)] for row in p.rows]
    cx=a['axis'];weight=a['weight']
    def stem(y):
        hits=intersections(base,y)
        if len(hits)!=(4 if shape in ['D stroke','H stroke'] else 2):
            raise ValueError(('Unexpected ink at rule',rid,round(y,2),hits))
        return hits[0],hits[1 if shape=='D stroke' else -1]
    x0,x1=stem(cx)
    step=weight*.51
    p=stem(cx-step);t=stem(cx+step)
    lean=(sum(t)-sum(p))/(4*step)
    if abs(lean)>.4:raise ValueError(('Unstable interval',rid,lean))
    if abs(lean)<.035:lean=0
    l=x0-a['left']
    w=x1-x0+a['left']+a['right']
    low=cx-weight/2
    z=transform(rect(0,0,w,weight,a['radius']),l-lean*weight/2,low,slant=lean)
    parts=merge(base,[Part(z,'bar',(key,))],shape)
    if len(parts)!=len(base)+int(shape=='H stroke'):
        raise ValueError(('Unexpected topology',rid,len(base),len(parts)))
    for p in parts:
        if key not in p.parents:continue
        p.spans=span_by_location(p.rows,lambda u,v:min(u[1],v[-1])>=low-.02 and
                                 max(u[1],v[-1])<=low+weight+.02,key,'visible bar')
    return parts

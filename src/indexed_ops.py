"""Operators beside superior or inferior digits.

A single raised or lowered zero fixes the centre line at the current size.
Retain the individual text, Unicode and Math advances. The encoded minus
has a short slot. The same mark may serve as a raised hyphen in Regular.
"""
from math import hypot
from fontTools.misc.roundTools import otRound
from family import Part, box, bounds, build, inventory, profile_for
from sources import placements
from outlines import rect


def construct(rid,spec):
    from motifs import cross_rules
    face,glyph=rid.split('/')
    advance,_,(_,where)=placements(face,glyph)
    shape=spec['operator']
    key=profile_for(spec['profile'])
    model=inventory()['profiles'][spec['profile']]
    rule,stem,h=model['rule'],model['stem'],model['height']
    radius=model['radius']
    base=spec['base']
    _,b,_,t=box(build(base))
    x,y=advance/2,otRound((b+t)/2)
    width=model['reach']
    if shape=='minus':
        width=otRound(width*.64)
    if shape!='bar' and width+36>advance:
        raise ValueError('Reduced sign requires greater clearance '+rid)
    origin=(where,base,key)
    def piece(z,role,work=()):
        spans=work or ((key,1,len(z),role),)
        return Part(z,role,origin,spans)
    def band(cy,role):
        return piece(rect(x-width/2,cy-rule/2,width,rule,radius),role)
    if shape=='equal':
        step=model['separation']/2
        return [band(y+step,'upper rule'),band(y-step,'lower rule')]
    if shape=='minus':
        return [band(y,'minus rule')]
    if shape=='plus':
        z,spans=cross_rules(x,y,width,h,model,key)
        return [piece(z,'two crossed rules',spans)]
    if shape=='bar':
        return [piece(rect(x-stem/2,y-h*.75,stem,h*1.5,radius),'vertical rule')]
    if shape not in ('less','greater'):
        raise ValueError(shape)
    # Offset the two arms in their normal direction. Keep a short outer
    # bevel to support the acute join and a single sharp inner vertex.
    lip=rule*.43
    pitch=(h/2-lip)/width
    offset=rule*hypot(1,pitch)
    inner=h/2-offset
    notch=width-inner/pitch
    if not 0<notch<.4*width:
        raise ValueError('Pinched comparison sign '+rid)
    points=[(0,lip),(0,-lip),(width,-h/2),(width,-inner),
            (notch,0),(width,inner),(width,h/2)]
    mirror=1 if shape=='less' else -1
    z=[[x+mirror*(u-width/2),y+mirror*v] for u,v in points]
    return [piece(z,'comparison arms',((key,1,2,'outside bevel'),
            (key,2,5,'first arm to vertex'),(key,5,8,'second arm to bevel')))]


def hints(parts):
    h=[];v=[]
    for p in parts:
        a,b,r,t=map(otRound,bounds(p.rows))
        if p.role=='two crossed rules':
            # Find the two long flats in each direction, avoiding
            # shoulders, rounded joins and the shorter terminal cuts.
            from outlines import segments
            edges=segments(p.rows)
            x1,x2=sorted(set(otRound(a[0]) for a,z in edges
                  if len(z)==2 and a[0]==z[0] and abs(z[1]-a[1])>80))
            y1,y2=sorted(set(otRound(a[1]) for a,z in edges
                  if len(z)==2 and a[1]==z[1] and abs(z[0]-a[0])>85))
            v.append((x1,x2-x1));h.append((y1,y2-y1))
        elif p.role=='comparison arms':
            h.extend(((b,-21),(t,-20)))
            v.append((a,r-a))
        else:
            h.append((b,t-b));v.append((a,r-a))
    return dict(commands=sum(len(p.rows) for p in parts),h=[list(v) for v in sorted(set(h))],
                v=[list(x) for x in sorted(set(v))])

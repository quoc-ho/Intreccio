"""Carry the one-unit fall of a cap, foot or divider through one cubic."""
from family import Part, original, inventory, profile_for, q
from outlines import segments


def role(a,b):
    if len(b)!=2:return
    (x,y),(u,v)=sorted((a,b))
    if y-v!=1:return
    if 730<u-x<840 and 670<v<680:return 'top'
    if 320<u-x<370 and -10<v<-3:return 'foot'
    if 660<u-x<710 and 240<v<260:return 'divider'


def construct(rid,spec):
    ref=spec['profile']
    key=profile_for(ref)
    reach=inventory()['profiles'][ref]['reach']
    if not .5<reach<.8:raise ValueError('Check shallow curve reach')
    out=[]
    found=[]
    for p in original(rid):
        z=p.rows.copy()
        spans=list(p.spans)
        for i,(a,b) in enumerate(segments(p.rows),1):
            label=role(a,b)
            if not label:continue
            found.append(label)
            x,y=a
            u,v=b
            # Equal reaches preserve signed area. End slopes are level.
            # For a reach below one, the midpoint dx is strictly positive
            # along the direction of travel, even with crossed handles.
            run=q((u-x)*reach)
            curve=[x+run,y,u-run,v,u,v]
            if i==len(z):z.append(curve)  # CFF implicit closing line
            else:z[i]=curve
            spans.append((key,i,i+1,label))
        if len(spans)==len(p.spans):
            out.append(p)
        else:
            out.append(Part(z,'shallow curve',(*p.parents,key),tuple(spans)))
    if sorted(found)!=sorted(spec['edges']):
        raise ValueError('Unexpected shallow edges in '+rid)
    return out


def retain(hints,old,result):
    """Both ghost and regular stems stay at the original anchor levels."""
    if hints.get('masks') or hints.get('flex') or hints['commands']!=sum(map(len,old)):
        raise ValueError('Check positional hints on shallow edges')
    for z,p in zip(old,result,strict=True):
        a=[(u,v[-2:]) for u,v in segments(z)]
        b=[(u,v[-2:]) for u,v in segments(p.rows)]
        if a!=b:raise ValueError('Moved anchor on shallow edge')
    return dict(hints,commands=sum(len(p.rows) for p in result))

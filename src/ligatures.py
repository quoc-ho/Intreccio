"""Continue an italic shaft below a single or double f bridge."""
from math import tan, radians
from family import Part, original, linked, inventory, profile_for, translate, bounds, q
from penwork import load, fixed, stem, foot, hook, head
from fontTools.misc.roundTools import otRound


def contact(z):
    """Find the last descending and ascending stem pair by their x at midbody."""
    seen={True:[],False:[]}
    for i,r in enumerate(z):
        a=z[i-1][-2:]
        if len(r)!=2 or abs(r[1]-a[1])<200:continue
        s=(r[0]-a[0])/(r[1]-a[1])
        if .12<s<.24 and min(a[1],r[1])<200<max(a[1],r[1]):
            seen[r[1]>a[1]].append((r[0]+(200-r[1])*s,i))
    x,i=max(seen[False])
    y,j=max(seen[True])
    if not (55<y-x<128 and i<j):
        raise ValueError('Check the receiving stem of the ligature')
    return i,j


def shoulder(cap, curve, y, depth):
    """Shorten the t shoulder to meet a continuous f bar.

    Use the original parametric curve down to the start of the rounding.
    Turn along its tangent before meeting the bar horizontally. The last
    handle sits inside the free space between the shoulder and f.
    """
    from fontTools.misc.bezierTools import splitCubicAtT
    c=[tuple(cap),*zip(curve[::2],curve[1::2])]
    if not c[0][1]>y+depth>c[-1][1]:
        raise ValueError('Missing t shoulder interval')
    lo,hi=0.,1.
    for _ in range(36):
        t=(lo+hi)/2
        left,_=splitCubicAtT(*c,t)
        if left[-1][1]>y+depth:lo=t
        else:hi=t
    a,b=left[-2:]
    reach=depth*(b[0]-a[0])/(b[1]-a[1])
    corner=b[0]-reach
    landing=corner-reach
    return [[fixed(v) for p in left[1:] for v in p],
            [fixed(b[0]-.55*reach),fixed(b[1]-.55*depth),
             fixed(landing+.55*reach),y,fixed(landing),y]]


def construct(rid,spec):
    if spec['method']=='Dutch IJ':
        return [p for base,dx in zip(spec['letters'],spec['origins'],strict=True)
                for p in linked(base,'placed capital',dx)]
    bank=spec['bank']
    letter=spec['base'].split('/')[1]
    d=load()[bank+'.'+letter]
    at=stem(d)
    source='Writing.json#'+bank+'.'+letter
    axis='Writing.json#axis'
    carrier,=original(spec.get('carrier',rid))
    z=carrier.rows
    i,j=contact(z)
    y=z[i-1][-1]
    u=z[j][-1]
    # Keep the location of the old bridge at the middle of the new
    # stroke. Re-evaluate the origin on each side at the native height.
    dx=q(.5*(z[i-1][-2]+z[j][-2]-at(y)[0]-at(u,1)[0]))
    tail=hook(at,d['hook']) if letter=='j' else foot(at,d['foot'])
    below=[at(y)]+tail+[at(u,1)]
    labels=[(source,i,i+len(tail),'joined '+('descender' if letter=='j' else 'heel')),
            (axis,i-1,j+1,'terminal stroke at the bridge')]
    parents=[*carrier.parents,source,axis]
    if letter!='j':
        ref='Writing.json#'+d['foot']['use']
        parents.append(ref)
        labels.append((ref,i,i+len(tail)-1,'shared heel and terminal landmarks'))
    if letter=='t':
        # The trial's free left spur is concealed by the bridge.
        # Derive the shoulder from the same t until it reaches that bridge.
        profile=profile_for(spec['profile'])
        permitted=inventory()['profiles'][spec['profile']]
        top=z[j+2][-1]
        if z[j+3][-1]!=top or z[j+8][-1]!=top:
            raise ValueError('Check bar levels '+rid)
        shape=head(at,dict(d['head'],bar=[y,top]))
        cap,curve=shape[5:7]
        above=shape[1:6]+shoulder(cap,curve,top,permitted['depth'])
        below+=above
        parents.append(profile)
        labels.extend([(source,j+1,j+7,'shared bar end, cap and shoulder'),
                       (profile,j+6,j+8,'shoulder to bridge')])
        j+=7
    receiver=translate(below,dx,0)
    out=z[:i-1]+receiver+z[j+1:]
    if len(out)!=len(z):raise ValueError('Check ligature landmarks '+rid)
    return [Part(out,'bridged letters',tuple(parents),tuple(labels))]


def keep(old,result,hints):
    """Keep local switches, flex and the heights of the f bridge."""
    count=sum(len(p.rows) for p in result)
    if len(old)>1:
        # The freestanding J has one more ledge, after all switch points.
        if any(i>=len(old[0])-5 for i,kind,mask in hints.get('masks',[])):
            raise ValueError('Check IJ masks near the head')
        left=min(bounds(p.rows)[0] for p in result)
        right=max(bounds(p.rows)[2] for p in result)
        return dict(hints,commands=count,v=[[otRound(left),otRound(right)-otRound(left)]])
    if count!=hints['commands']:raise ValueError('Ligature hint count changed')
    return hints

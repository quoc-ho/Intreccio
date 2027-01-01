"""Register the two alternate italic alphabets and selected script capitals.

The Greek letters with Latin shapes are already substitutions to these
masters. The remaining Greek drawings have their own axes. The frame for
curves, oblique arms and bowls follows the associated shaft, retaining
taper and any difference in lean between the two edges of that shaft.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import hypot, radians, tan
from fontTools.misc.roundTools import otRound
from family import (Part, bounds, box, build, inventory, linked, original,
                    placements, profile_for, transform)

BODY = 'IntreccioMath-Regular'


def native(rid,spec):
    # The heavier t uses the existing return. In Caption the foot is
    # shorter and its unmodified native profile is the correct source.
    if spec['method']=='t return':
        from t_return import construct
        return construct(rid,spec)
    return original(rid)


@dataclass(frozen=True)
class Frame:
    sx: float
    slant: float
    dx: float
    pivot: float

    def project(self,x,y):
        return self.sx*x+self.slant*y+self.dx

    def register(self,rows):
        return transform(rows,self.dx,sx=self.sx,slant=self.slant)


@lru_cache(None)
def frame(rid):
    """Keep the normal width of the pen and the horizontal writing levels."""
    from inclination import flanks,slope
    spec=inventory()['bindings'][rid]
    profile=inventory()['profiles'][spec['math_axis']]
    if 'native' in profile:
        source=tan(radians(profile['native']))
    else:
        source=slope(flanks(native(rid,spec)))
    target=tan(radians(profile['degrees']))
    pivot=profile['pivot']
    centre=placements(*rid.split('/'))[0]/2
    ratio=hypot(1,target)/hypot(1,source)
    change=target-ratio*source
    return Frame(ratio,change,(1-ratio)*centre-change*pivot,pivot)


def tail(rows,width,setback):
    """Bring the Q terminal in under its bowl, away from a following j.

    The sweep has two long adjoining curves on each side. Shorten their
    horizontal run, moving the rising tip as a unit. The cut, the join to
    the oval and both ends of the turn keep their original tangencies.
    """
    start,stop=.29*width,.76*width
    def pull(pt):
        x,y=pt
        if y>=-44:return 0
        return setback*min(1,max(0,(x-start)/(stop-start)))
    changed=[]
    for before,r in zip(rows[-1:]+rows,rows):
        a,b=pull(before[-2:]),pull(r[-2:])
        shift=[a,b,b] if len(r)==6 else [b]
        changed.append([v for d,x,y in zip(shift,r[::2],r[1::2])
                        for v in (x-d,y)])
    if sum(a!=b for a,b in zip(rows,changed))<6:
        raise ValueError('Check the Q tail')
    return transform(changed)


def construct(rid,spec):
    key=profile_for(spec['math_axis'])
    width=placements(*rid.split('/'))[0]
    f=frame(rid)
    out=[]
    for p in native(rid,spec):
        if 'dot' in spec and bounds(p.rows)[1]>460:
            # The dot on j comes from i. Translate its already registered
            # boundary, retaining the original optical offset of the dot.
            donor=spec['dot']
            dot,=[v for v in original(donor) if bounds(v.rows)[1]>460]
            a,b=p.rows[0]
            dx,dy=a-dot.rows[0][0],b-dot.rows[0][1]
            if transform(dot.rows,dx,dy)!=p.rows:
                raise ValueError('Expected the shared i and j dot')
            x=f.project(a,b)-frame(donor).project(*dot.rows[0])
            placed,=[v for v in linked(donor,'dot',round(x),dy)
                     if bounds(v.rows)[1]>460]
            out.append(placed)
            continue
        rows=f.register(p.rows)
        roles=(*p.spans,(key,0,len(rows),'normal width and italic axis'))
        if 'tail' in spec and bounds(p.rows)[1]<-200:
            rows=tail(rows,width,spec['tail'])
        sources=(*p.parents,key,'weight_axes.py#construct')
        if spec['method']=='t return':
            sources=(*sources,'t_return.py#construct')
        out.append(Part(rows,p.role,sources,roles))
    return out


def return_hints(before,after,prior):
    """Follow the t heel and two bar switches across the wrapped start."""
    from t_return import returns
    from outlines import segments
    (i,j,start,top,low,tip,cut,seat),=returns(after)
    masks=prior['masks']
    if len(before)!=len(after):
        events={}
        # The heel sometimes falls exactly on the old closing edge.
        # Cyclically move the seam to the new first point on the return.
        (_,_,entry,*_),=returns(before)
        seam=next(k for k,p in enumerate(before) if p[-2:]==entry)
        active=None
        for k,kind,indices in prior['masks']:
            if kind!='hint':raise ValueError('Expected a t hint switch')
            if k<=seam:active=indices
            x,y=before[k][-2:]
            pos,=[m for m,r in enumerate(after) if y==r[-1]]
            events[pos]=indices
        masks=[[0,'hint',active]]
        for k,indices in sorted(events.items()):
            if indices!=masks[-1][2]:
                masks.append([k,'hint',indices])
    # The broad weight uses the two outside extrema. The narrower
    # weight uses the left edges of both sides of the return.
    ((left,width),)=prior['v']
    if width>250:
        l,_,r,_=bounds(after)
    else:
        e=segments(after)
        foot=[start]+[r for a,r in (e[i:]+e[:i])[:j]]
        mid=next(k for k,p in enumerate(foot) if p[-2:]==cut)
        l=bounds(foot[:mid])[0]
        r=bounds([cut]+foot[mid+1:])[0]
    return dict(prior,v=[[otRound(l),otRound(r)-otRound(l)]],
                masks=masks,commands=len(after))


def hints(rid,spec,old,result,prior):
    """Carry the horizontal hints, all switches, and the vertical stem pairs.

    Exterior and interior extrema move with their own Beziers. Some hints
    are horizontal sections across diagonals without explicit endpoints.
    Project these widths at the same pivot as the letter.
    """
    base=spec.get('base',rid)
    f=frame(base)
    after=[p.rows for p in result]
    shape=lambda z:[list(map(len,p)) for p in z]
    if 'return_hints' in inventory()['bindings'][base]:
        return return_hints(old[0],after[0],prior)
    if shape(old)!=shape(after):
        raise ValueError(('Changed alphabet topology',rid))
    # Map the same extremum on each individual curve before and after.
    positions={}
    def add(x,y):
        positions.setdefault(otRound(x),set()).add(otRound(y))
    for z,t in zip(old,after):
        for a,b,c,d in zip(z,z[1:],t,t[1:]):
            if len(b)==6:
                for x,y in zip(bounds([a[-2:],b])[::2],bounds([c[-2:],d])[::2]):
                    add(x,y)
        for a,b in zip(z,t):
            add(a[-2],b[-2])
    before=box([Part(z,'') for z in old])
    current=box(result)
    def edge(x):
        for a,b in zip(before[::2],current[::2]):
            if abs(a-x)<1.2:return otRound(b)
        candidates=positions.get(x,())
        projected=otRound(f.project(x,f.pivot))
        return min(candidates,key=lambda v:(abs(v-projected),v)) if candidates else projected
    v=[]
    for x,w in prior['v']:
        l,r=edge(x),edge(x+w)
        if w<220 and abs((r-l)-w*f.sx)>.22*w:
            # Project a diagonal pair as one width where only one
            # end was an explicit landmark in the original drawing.
            if x in positions and x+w not in positions:
                r=l+otRound(w*f.sx)
            elif x+w in positions and x not in positions:
                l=r-otRound(w*f.sx)
        if r<=l:
            raise ValueError(('Check projected vertical hint',rid,x,w,l,r))
        v.append([l,r-l])
    result=dict(prior,v=v)
    # The loop and eye of g now sit more directly above one another.
    # Their X intervals overlap. Switch off the lower bowl while the
    # two sides of the top counter are active, then restore its stem.
    if spec.get('loop') or inventory()['bindings'][base].get('loop'):
        h=len(prior['h'])
        order=sorted(range(len(v)),key=v.__getitem__)
        assert len(v)==5 and v[1][0]<sum(v[0])
        result['v']=[v[i] for i in order]
        def select(indices):
            keep=[i for i in indices if i!=h or h+1 not in indices]
            return sorted(i if i<h else h+order.index(i-h) for i in keep)
        result['masks']=[[k,kind,select(ids)] for k,kind,ids in prior['masks']]
    v=result['v']
    h=len(prior['h'])
    for _,kind,ids in result.get('masks',[(0,'hint',range(h+len(v)))]):
        active=[v[i-h] for i in ids if i>=h]
        if kind=='hint' and any(sum(p)>=q[0] for p,q in zip(active,active[1:])):
            raise ValueError(('Overlapping active italic hints',rid,active))
    return result


def sources():
    for rid,spec in inventory()['bindings'].items():
        if rid.startswith(BODY+'/') and 'math_axis' in spec:
            yield rid.split('/')[1],rid


def metadata(accents,corners):
    """Register the accent axis and corner kerns exactly once.

    Kern values measure the signed gap beyond the left or right advance
    edge. Follow the registered upper and baseline planes respectively.
    The other side of a script pair uses the opposite sign.
    """
    for name,rid in sources():
        f=frame(rid)
        height=box(build(rid))[3]
        if accents is not None:
            accents[name]=otRound(f.project(accents[name],height))
        width=placements(BODY,name)[0]
        for side,(levels,values) in corners.get(name,{}).items():
            if levels or len(values)!=1:
                raise ValueError(('Expected a single corner',name,side))
            y=height if side.startswith('Top') else 0
            if side.endswith('Left'):
                values[0]=otRound(-f.project(-values[0],y))
            else:
                x=width+values[0]
                values[0]=otRound(f.project(x,y)-width)
                if side=='TopRight' and name in ('u1D473.sb','u1D473.eb'):
                    # The upturned foot of L reaches 184 and 203 units.
                    # LuaTeX can sample both the foot and the cap serif
                    # for a single low superscript. Both sample positions
                    # follow that foot. Keep the closer normal seat in
                    # the open shoulder between them.
                    tip=max(r[-1] for p in build(rid) for r in p.rows
                            if r[-2]>.90*width and r[-1]<height/2)
                    if not 160<tip<220:
                        raise ValueError(('Check the foot of L',name,tip))
                    seat=otRound(f.project(x,tip)-width)
                    corners[name][side]=[[224,600],[seat,values[0],seat]]


def check(tt,undo=None):
    """Audit the entire projection and optionally restore only these records."""
    from copy import deepcopy
    from sources import load
    def tables(math):
        info=math.table.MathGlyphInfo
        top=info.MathTopAccentAttachment
        k=info.MathKernInfo
        return (dict(zip(top.TopAccentCoverage.glyphs,top.TopAccentAttachment,strict=True)),
                dict(zip(k.MathKernCoverage.glyphs,k.MathKernInfoRecords,strict=True)))
    labels=set(dict(sources()))
    assert len(labels)==114
    before=load('IntreccioMath/master/accents.json')
    old=load('IntreccioMath/master/corners.json')
    expected,values=before.copy(),deepcopy(old)
    metadata(expected,values)
    axes,kerns=tables(tt['MATH'])
    if undo is not None:
        out,records=tables(undo)
    corrections=tt['MATH'].table.MathGlyphInfo.MathItalicsCorrectionInfo
    assert not labels.intersection(corrections.Coverage.glyphs)
    for n in labels:
        assert axes[n].Value==expected[n],n
        assert (n in kerns)==(n in old),n
        if undo is not None:
            out[n].Value=before[n]
        for side,(levels,numbers) in values.get(n,{}).items():
            row=getattr(kerns[n],side+'MathKern')
            assert [v.Value for v in row.CorrectionHeight]==levels,(n,side)
            assert [v.Value for v in row.KernValue]==numbers,(n,side)
            if undo is not None:
                prior=getattr(records[n],side+'MathKern')
                heights,original=old[n][side]
                assert not heights and len(original)==1
                prior.HeightCount=0
                prior.CorrectionHeight=[]
                prior.KernValue=prior.KernValue[:1]
                prior.KernValue[0].Value=original[0]

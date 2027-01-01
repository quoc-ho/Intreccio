"""Optically fitted plain digamma in the italic text styles.

The capital shares the local italic F, including both brackets and the foot.
Bring the two ends back independently to fit the narrower Greek measure.
The small letter keeps its upright donor's turned head and hooked tail.
"""
from math import tan, radians
from fontTools.misc.roundTools import otRound
from family import Part, build, original, box, inventory, profile_for
from sources import placements


def construct(rid, spec):
    key=profile_for(spec['profile'])
    pars=inventory()['profiles'][spec['profile']]
    capital='base' in spec
    if capital:
        source=spec['base']
        part,=build(source)
        parents=(source,part.id,key,*original(rid)[0].parents)
    else:
        part,=original(rid)
        source=part.id
        parents=(*part.parents,key)
    left,bottom,right,top=box([part])
    if capital:
        advance=placements(*rid.split('/'))[0]
        take=advance-right-pars['cap inset']
        # Preserve the old measure of the left foot next to R and a slash.
        edge=box(original(rid))[0]-left+2
        def region(x,y):
            # The exposed top and middle shelves cross this dividing line.
            # Each terminal and all its curves move together.
            if y<.10*top and x-left <.1*(right-left):
                return 'foot'
            if x-y*.18>0.5*(right-left) and y>.30*top:
                return 'head' if y>.71*top else 'middle'
            return 'shaft'
        shifts={'head':take,'middle':take+pars['middle reach']-spec.get('shorten',0),
                'shaft':pars['cap shift'],'foot':edge}
        def adjust(x,y,which):
            return [x+shifts[which],y]
    else:
        # Keep the separate entry cut and the low return. Carry the shaft
        # inclination through each flank and its tangent controls, ending
        # at the horizontal tangents where it turns into the hook.
        slope=tan(radians(pars['degrees']))
        def region(x,y):
            if y<0:
                return 'hook'
            if x>right*.70:
                return 'head' if y>.70*top else 'middle'
            return 'shaft'
        def adjust(x,y,which):
            offset={'head':-top,'middle':-pars['midline']*top,
                    'shaft':pars['underhang']}
            return [x if which=='hook' else x+slope*(y+offset[which]),y]
    rows=[]
    spans=[]
    for i,(a,b) in enumerate(zip(part.rows[-1:]+part.rows,part.rows)):
        u,v=region(*a[-2:]),region(*b[-2:])
        if len(b)==6:
            rows.append(adjust(*b[:2],u)+adjust(*b[2:4],v)+adjust(*b[4:],v))
        else:
            rows.append(adjust(*b,v))
        if spans and spans[-1][3]==v:
            spans[-1][2]=i+1
        else:
            spans.append([source,i,i+1,v])
    if {s[3] for s in spans} != ({'shaft','head','middle','foot'} if capital else
                                {'shaft','head','middle','hook'}):
        raise ValueError('Incomplete Greek construction '+rid)
    spans.append([key,0,len(rows),'arm reach and register'])
    return [Part(rows,'digamma',parents,tuple(map(tuple,spans)))]


def hints(spec, result, previous, bank):
    """Keep the donor hint masks and the measured arm widths.

    The lower shaft slopes for the full height. Its hint refers to the
    horizontal section at the beginning of its left straight.
    """
    after,=result
    if 'base' in spec:
        donor=spec['base']
        before,=build(donor)
        prev=bank[donor.split('/')[1]]
        if [len(r) for r in before.rows]!=[len(r) for r in after.rows]:
            raise ValueError('Unexpected F topology')
        bounds=box(result)
        if len(prev['v'])==1:
            l,b,r,t=map(otRound,bounds)
            vert=[[l,r-l]]
        else:
            moves={}
            for a,b in zip(before.rows,after.rows):
                moves.setdefault(otRound(a[-2]),set()).add(otRound(b[-2]))
            vert=[]
            for x,w in prev['v']:
                a,=moves[x]
                b,=moves[x+w]
                vert.append([a,b-a])
    else:
        prev=previous
        (x,w),=prev['v']
        a,b=max(((a,b) for a,b in zip(after.rows,after.rows[1:])
                 if len(b)==2),key=lambda ab:ab[0][-1]-ab[1][-1])
        if a[-1]-b[-1]<260:
            raise ValueError('Missing digamma shaft')
        vert=[[otRound(b[-2]),w]]
    if len(after.rows)!=prev['commands'] or any(w<=0 for _,w in vert):
        raise ValueError(('Invalid digamma hints',len(after.rows),prev,vert))
    return dict(prev,v=vert)

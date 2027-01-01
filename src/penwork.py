"""Intreccio italic master drawings, in unscaled design units.

The axis is shared. Store a foot, a curved entry and a cross stroke as
separate drawing instructions. The same inclination controls both sides
of each stroke, the tangent handles where they leave it and the free end
of the t bar. Authored s curves keep their own stress.
"""
from math import tan, radians
from design import read


def fixed(x):
    return int(x) if x == int(x) else round(x*4096)/4096


def load():
    return read('Writing.json')


def shear(rows, spec):
    """Turn both the contour and its counters about one optical pivot."""
    for r in rows:
        for i in range(0,len(r),2):
            r[i] = fixed(r[i]+(r[i+1]-spec['pivot'])*spec['shift'])
    return [(1,len(rows),'inclination about optical pivot')]


def stem(data):
    slope = tan(radians(load()['axis']['degrees']))
    def at(y, side=0):
        x = data['left'] + side*data['width']
        return [fixed(x+y*slope),y]
    return at


def terminal(p):
    """Seat the four landmarks before drawing either side of the cut.

    Contour-specific handles are relative to the landmark at their end.
    A new cut moves its two approach handles with it. Fit records are
    limited to optical displacements from the shared i model.
    """
    core=load()[p['use']]
    def seat(k):
        x,y=core[k]
        dx,dy=p.get('fit',{}).get(k,(0,0))
        return [x+p['offset']+dx,y+dy]
    first,second=('top','eye') if 'top' in core else ('bottom','pocket')
    a,b,u,v=map(seat,(first,second,'outer','inner'))
    offsets=[a[0],u[0],u[1],v[0],v[1],b[0]]
    controls=[n+z for n,z in zip(p['handles'],offsets,strict=True)]
    turns=list(p['turn'])
    turns[2]+=a[0]
    turns[3]+=b[0]
    return a,b,u,v,controls,turns


def foot(at, p):
    """Terminal shared by i and t. Approach and leave the cut independently."""
    bottom,pocket,edge,tip,handles,turns=terminal(p)
    start, down, outer, inner, up, finish = turns
    # Each cut is a pair of corners. The two horizontals pass through
    # the low points of the heel and the inner turn, respectively.
    a,b,c,d,e,f = handles
    return [at(start), at(down)+[outer,bottom[1]]+bottom,
            [a,bottom[1],b,c]+edge, tip,
            [d,e,f,pocket[1]]+pocket,
            [inner,pocket[1]]+at(up,1)+at(finish,1)]


def hook(at, p):
    """Expose the descender of j between the shaft and the hook."""
    start, down, up, finish = p['turn']
    return [at(start),at(down)+p['inside'], *p['tip'],
            p['outside']+at(up,1)+at(finish,1)]


def entry(at, p):
    """Use the same folded entry for i and j, with two optical shoulders."""
    top,eye,outer,tip,handles,turns=terminal(p)
    start, up, out, inside, down, finish = turns
    a,b,c,d,e,f = handles
    return [at(start,1), at(up,1)+[out,top[1]]+top,
            [a,top[1],b,c]+outer, tip, [d,e,f,eye[1]]+eye,
            [inside,eye[1]]+at(down)+at(finish)]


def head(at, p):
    bottom, top = p['bar']
    side = tan(radians(load()['axis']['degrees']))
    def end(y):
        return [fixed(p['end']+y*side),y]
    peak = at(p['rise'],1)
    return [at(bottom,1), end(bottom), end(top), at(top,1),
            peak, [peak[0]-p['cap'],peak[1]], p['shoulder'],
            [p['start'],bottom], at(bottom)]


def make(key, spans=None):
    # The original marker lives at the contour's native origin in the master.
    bank, role = key.rsplit('.',1)
    root = bank+'.'+('dot' if role in ('idot','jdot') else role)
    d = load()[root]
    def mark(owner,a,b,meaning):
        if spans is not None:
            spans.append(('Writing.json#'+owner,a,b,meaning))
    if role in ('idot','jdot'):
        # Both dots share the entire drawing. Place *before* quantization
        # to keep sub-unit differences on opposite sides of a rounding tie.
        shift = d['j'] if role=='jdot' else 0
        rows = [[fixed(x+shift) if i%2==0 else x
                 for i,x in enumerate(r)] for r in d['oval']]
        mark(root,1,len(rows),'slanted dot')
        return rows
    if role=='s':
        rows=[d['seam']]
        for label in ('crown','descending spine','inner bowl','lower terminal',
                      'base','ascending spine','inner crown','upper terminal'):
            first=len(rows)
            rows.extend(d[label])
            mark(root,first,len(rows),label)
        if rows[-1][-2:] != rows[0]:
            raise ValueError('Open italic s profile')
    else:
        at=stem(d)
        if role=='j':
            rows=hook(at,d['hook'])
            mark(root,1,len(rows),'descender and hook')
        else:
            rows=foot(at,d['foot'])
            mark(d['foot']['use'],1,6,'shared heel and terminal landmarks')
            mark(root,1,3,'outside heel')
            mark(root,3,4,'sloping terminal cut')
            mark(root,4,6,'inside return')
        if role=='t':
            rows+=head(at,d['head'])
            mark(root,7,10,'cross stroke')
            mark(root,10,len(rows),'head and shoulder')
        else:
            rows+=entry(at,d['entry'])
            mark(d['entry']['use'],7,12,'shared entry and cut landmarks')
            mark(root,7,9,'entrance and crown')
            mark(root,9,12,'entry cut and turn')
        mark('axis',5,8,'ascending edge and tangents')
        mark('axis',len(rows)-1,len(rows)+1,'descending edge and tangents')
    dx,dy=d['origin']
    return [[v-(dy if i%2 else dx) for i,v in enumerate(row)] for row in rows]


def register(face,glyphs,paths,hints):
    """Register moved boundaries in hmtx and in the original CFF mask slots."""
    from design import identity
    from family import bounds
    from fontTools.misc.roundTools import otRound
    profiles=read('Design.json')
    changed={}
    for k in {k for _,_,parts in glyphs.values() for k,x,y in parts}:
        if k.startswith('Crossings.json#'):continue
        source=identity(face,k)
        f,tag=source.split('#',1)
        v=read(f)[tag]
        if isinstance(v,list) and len(v)==1 and isinstance(v[0],dict):
            v='%'+v[0]['writing'] if 'writing' in v[0] else None
        if isinstance(v,str) and v.startswith('%'):
            changed[k]=v[1:].rsplit('.',1)[1]
        for key in profiles['bindings'].get(source,()):
            if profiles['profiles'][key]['method'] in ('inclination','smallItalicJ'):
                changed[k]='axis'
    for g,(width,old,parts) in glyphs.items():
        if not any(k in changed for k,x,y in parts):
            continue
        pieces=[([[c+(y if i%2 else x) for i,c in enumerate(row)]
                  for op,row in paths[k]],changed.get(k,'')) for k,x,y in parts]
        h=hints[g]
        left=min(bounds(z)[0] for z,role in pieces)
        glyphs[g]=(width,otRound(left),parts)
        # The CFF vertical hints on the capitals often relate to the outer
        # box. A slanted stem hint, however, describes a local cross section.
        # Constrain a box hint only when it unambiguously spans the letter.
        xs={}
        levels={}
        for z,role in pieces:
            if not role:continue
            l,b,r,t=map(otRound,bounds(z))
            if role=='s':
                # The inner poles govern the two separate bands of the s.
                y=sorted({otRound(c[-1]) for c in z if len(c)==6 and c[3]==c[-1]})
                levels[b]=y[1]
                levels[t]=y[-2]
            for a,w in h['v']:
                if w>.80*(r-l) and abs(l-a)<26 and abs(r-(a+w))<26:
                    xs[a]=l
                    xs[a+w]=r
        vertical=[[xs.get(a,a),xs.get(a+w,a+w)-xs.get(a,a)] for a,w in h['v']]
        horizontal=[]
        for a,w in h['h']:
            if a in levels and 0<w<80:
                w=levels[a]-a
            elif a+w in levels and 0<w<80:
                a,w=levels[a+w],a+w-levels[a+w]
            horizontal.append([a,w])
        if any(w<=0 for x,w in vertical):
            raise ValueError('Inverted hint at '+face+'/'+g)
        hints[g]=dict(h,v=vertical,h=horizontal)

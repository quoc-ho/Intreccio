"""Vietnamese horn on a live O or U. Each cut supplies the original
body and its own terminal. The shoulder blends into the outer oval,
the right stem or the crown of the ordinary head serif.
"""
from design import q


def divide(arc, t):
    a,b,c,d=arc
    def mix(x,y):
        return x+t*(y-x)
    e,f,g=mix(a,b),mix(b,c),mix(c,d)
    h,k=mix(e,f),mix(f,g)
    hit=mix(h,k)
    return (a,e,h,hit),(hit,k,g,d)


def nearest(arc, target):
    """Project a horn shoulder onto the monotone quadrant of its own bowl."""
    a,b,c,d=arc
    def miss(t):
        f=1-t
        return abs(f*f*f*a+3*t*f*f*b+3*t*t*f*c+t*t*t*d-target)
    t=min(range(33), key=lambda i:miss(i/32))
    start,end=max(0,t-1)/32,min(32,t+1)/32
    for _ in range(40):
        s,h=(2*start+end)/3,(start+2*end)/3
        if miss(s)<miss(h):end=h
        else:start=s
    return (start+end)/2


def row(points):
    return [q(v) for p in points for v in (p.real,p.imag)]


def segments(rows):
    result=[]
    start=complex(*rows[0])
    for r in rows[1:]:
        points=tuple(complex(x,y) for x,y in zip(r[::2],r[1::2]))
        result.append((start,*points))
        start=points[-1]
    return result


def round_base(recipe, plain):
    delta=complex(*recipe['offset'])
    arcs=[tuple(p+delta for p in arc) for arc in segments(plain)]
    if len(arcs)!=4 or any(len(z)!=4 for z in arcs) or arcs[0][0]!=arcs[-1][-1]:
        raise ValueError('Expected the four poles of the original oval')
    right=max(range(len(arcs)),key=lambda i:arcs[i][0].real)
    arms=arcs[right:]+arcs[:right]
    tip=[list(z) for z in segments(recipe['tip'])]
    a,b=tip[0][0],tip[-1][-1]
    s=nearest(arms[0],a)
    t=nearest(arms[0],b)
    if not .1<s<t<.95:
        raise ValueError('Horn no longer meets the upper right quadrant')
    left=divide(arms[0],s)[0]
    right=divide(arms[0],t)[1]
    if max(abs(left[-1]-a),abs(right[0]-b))>14:
        raise ValueError('Unexpected displacement of the horn')
    # The heel opens into the lower crotch at its own angle. On a
    # smooth upper return the final control follows the oval tangent.
    tip[0][0]=left[-1]
    tip[0][1]+=left[-1]-a
    tip[-1][-1]=right[0]
    if recipe['return']=='flow':
        tangent=right[1]-right[0]
        reach=abs(b-tip[-1][-2])
        tip[-1][-2]=right[0]-tangent*(reach/abs(tangent))
    else:
        tip[-1][-2]+=right[0]-b
    upper=[left,*tip,right]
    ordered=upper+arms[1:]
    start={'R':0,'T':len(upper),'L':len(upper)+1,'B':len(upper)+2}[recipe['phase']]
    ordered=ordered[start:]+ordered[:start]
    start_of_horn=1+ordered.index(left)+1
    stop_of_horn=start_of_horn+len(tip)
    out=[row([ordered[0][0]])]+[row(z[1:]) for z in ordered]
    if out[0]!=out[-1][-2:] or any(len(r)!=6 for r in out[1:]):
        raise ValueError('Unclosed horned oval')
    return out,start_of_horn,stop_of_horn,(s,t)


def unit(x):
    return x/abs(x)

def shafts(arcs):
    """Find the two clean uprights below the horn on the right of the letter."""
    poles=[a[0] for a in arcs]
    l,r=min(z.real for z in poles),max(z.real for z in poles)
    b,t=min(z.imag for z in poles),max(z.imag for z in poles)
    def find(side):
        choices=[]
        for i,z in enumerate(arcs):
            if len(z)!=2:continue
            a,d=z
            dy=(d-a).imag
            if side*dy<.14*(t-b) or min(a.real,d.real)<l+.53*(r-l):continue
            if max(a.imag,d.imag)<b+.40*(t-b) or abs((d-a).real)>.4*abs(dy):continue
            choices.append((abs(dy),i))
        if not choices:raise ValueError("Missing shaft below horn")
        return max(choices)[1]
    return find(1),find(-1)


def open_base(recipe,plain):
    """Reuse the lower return, left stem and head of the plain U or u.

    Fit only the horned shoulder between the independently measured
    flanks. The original incline on each side continues up to the turn.
    """
    delta=complex(*recipe['offset'])
    arcs=[tuple(p+delta for p in arc) for arc in segments(plain)]
    if arcs[-1][-1]!=arcs[0][0]:arcs.append((arcs[-1][-1],arcs[0][0]))
    i,j=shafts(arcs)
    tip=[list(z) for z in segments(recipe['tip'])]
    def at(edge,y):
        a,b=edge
        return a+(b-a)*((y-a.imag)/(b-a).imag)
    x=at(arcs[i],tip[0][0].imag)
    y=at(arcs[j],tip[-1][-1].imag)
    if len(tip[0])==4:
        if recipe['lower']=='flow':
            tip[0][1]=x+unit(arcs[i][1]-arcs[i][0])*abs(tip[0][1]-tip[0][0])
        else:
            tip[0][1]+=x-tip[0][0]
    tip[0][0]=x
    if recipe.get('crown'):
        # Preserve the ordinary inner bracket and the flat cut that
        # belongs to it. Only the outer bracket gives way to the horn.
        high=(arcs+arcs)[i+1:i+(j-i)%len(arcs)]
        choices=[(a,n) for n,a in enumerate(high) if len(a)==2
                 and a[0].real-a[-1].real>80
                 and abs(a[0].imag-a[-1].imag)<2]
        if len(choices)!=1:raise ValueError('No unique right-hand head')
        ledge,n=choices[0]
        z=tip[-1][-1]
        joint=complex(z.real,ledge[-1].imag)
        if abs(joint-z)>9 or joint.real-ledge[-1].real<80:
            raise ValueError('Horn above the crown of the serif')
        tip[-1][-2]+=joint-z
        tip[-1][-1]=joint
        body=[(joint,ledge[-1]),*high[n+1:],arcs[j]]
    else:
        if len(tip[-1])==4:
            if recipe['return']=='flow':
                reach=abs(tip[-1][-1]-tip[-1][-2])
                tip[-1][-2]=y-unit(arcs[j][1]-arcs[j][0])*reach
            else:
                tip[-1][-2]+=y-tip[-1][-1]
        tip[-1][-1]=y
        body=[(y,arcs[j][-1])]
    if abs(x-complex(*recipe['tip'][0]))>8:
        raise ValueError('Horn too far from stem')
    body.extend((arcs+arcs)[j+1:j+(i-j)%len(arcs)])
    ordered=[*tip,*body]
    # The outer flank of the stem is the implicit closing line.
    out=[row([x])]+[row(z[1:]) for z in ordered]
    return out,1,1+len(tip),()


def assemble(key, spans=None):
    from sources import contour,load,tokens
    from parts import expand
    recipe=load('Horns.json')[key]
    donor=recipe['source']
    inner=[]
    if isinstance(recipe['tip'],str):
        tip,inner=tokens(recipe['tip'],'Endings.json')
    else:
        tip=expand(recipe['tip'],inner)
    stem=recipe.get('method')=='stem'
    make=open_base if stem else round_base
    rows,first,stop,_=make(dict(recipe,tip=tip),contour(donor)[0])
    if spans is not None:
        spans.append(('Horns.json#'+key,first,stop,'horn and shoulder'))
        for tag,a,b,note in inner:
            spans.append((tag,first+a-1,first+b-1,note))
        for a,b in ((1,first),(stop,len(rows))):
            if a<b:
                if stem:
                    spans.append((donor,a,b+1,'stem and return'))
                else:
                    spans.append((donor,a,b,'outer bowl'))
    return rows


def remap(glyphs,paths,hints,cmap,face):
    """Keep the same CFF stem choices as the plain letter wherever possible.

    A horn profile can move the seam and replace part of a serif. Never
    carry positional hint masks through that change. Give the donor's
    disjoint stem pairs priority, then keep independent horn and tone
    pairs supported by both edges in the assembled drawing.
    """
    from unicodedata import normalize
    from components import extent,matching,profile

    def supported(reference,extra,edges):
        keep=matching(sorted(reference),edges)
        for start,w in matching(sorted(extra),edges):
            if all(start+w<x or start>x+width for x,width in keep):
                keep.append([start,w])
        return sorted(keep)

    for cp,letter in cmap.items():
        seq=normalize('NFD',chr(cp))
        if seq[0] not in 'UuOo' or '\u031b' not in seq:
            continue
        for suffix in ('','.sc'):
            g=letter+suffix
            if g not in glyphs:continue
            base=cmap[ord(seq[0])]+suffix
            w,_,parts=glyphs[g]
            left,ys,xs=extent(paths,parts)
            orig=hints[base]
            old=hints[g]
            hints[g]=dict(commands=len(profile(paths,parts)),
                          h=supported(orig['h'],old['h'],ys),
                          v=supported(orig['v'],old['v'],xs))
            glyphs[g]=(w,left,parts)
            if base=='u' and 'Italic' not in face:
                inherit_masks(glyphs,paths,hints,g,base,hints[g])


def inherit_masks(glyphs,paths,hints,g,base,extra):
    """Transfer changing upright stem choices at surviving on-curve landmarks."""
    plain=hints[base]
    masks=plain.get('masks')
    if not masks or len(glyphs[base][2])!=1:return False
    if any(kind!='hint' for _,kind,_ in masks):return False

    def ends(parts):
        return [(row[-2]+x,row[-1]+y) for k,x,y in parts for op,row in paths[k]]
    ref=ends(glyphs[base][2])
    active={}
    for i,kind,bits in masks:active[i]=bits
    choice={}
    for i,pt in enumerate(ref):
        if i in active:mask=active[i]
        choice[pt]=mask

    # Reject an unmatched donor. We must be able to recover the
    # retained flanks, exit and lower return at their original positions.
    parts=glyphs[g][2]
    finished=ends(parts)
    if len(set(finished)&set(ref))<len(ref)*.56:return False
    indices={}
    result={}
    # The tone is a separate contour. A distant tip can attract a
    # nearby horizontal feature if left on while the base is drawn.
    tone=set()
    n=0
    for part in parts:
        zm=ends([part])
        if not (set(zm)&set(ref)):tone.update(range(n,n+len(zm)))
        n+=len(zm)
    acc=set()
    nh=len(plain['h'])
    for axis in ('h','v'):
        tokens=list(plain[axis])
        for a,b in (extra[axis] if axis=='h' else ()):
            # A tiny diagonal tone must not be snapped into a dark
            # horizontal stroke. This threshold is in 1/1000 em units.
            if b<35:continue
            if all(a+b<min(x,x+w) or a>max(x,x+w) for x,w in tokens):
                tokens.append([a,b])
        order=sorted(range(len(tokens)),key=lambda j:tokens[j][0])
        result[axis]=[tokens[j] for j in order]
        for rank,j in enumerate(order):
            target=(len(result['h']) if axis=='v' else 0)+rank
            if j>=len(plain[axis]):
                acc.add(target)
            else:indices[j+(nh if axis=='v' else 0)]=target
    mask=active[0]
    switches=[]
    for i,pt in enumerate(finished):
        if pt in choice:mask=choice[pt]
        current=sorted(acc if i in tone else {indices[j] for j in mask})
        if not switches or current!=switches[-1][-1]:
            switches.append([i,'hint',current])
    hints[g]=dict(result,commands=len(finished),masks=switches)
    return True


def tone_stems(old,parts,hints,above):
    """Keep CFF hints on the same tone edges when the tone moves."""
    from fontTools.misc.roundTools import otRound
    from family import bounds
    src,=[z for z in old if bounds(z)[1]>above]
    dst,=[p.rows for p in parts if p.role=='upper tone']
    if list(map(len,src))!=list(map(len,dst)):
        raise ValueError('Incompatible tone variants')
    result=dict(hints)
    for j,key in enumerate(('h','v')):
        change=otRound(dst[0][-1-j]-src[0][-1-j])
        points={otRound(a[-1-j]) for a in src}
        moved={otRound(a[-1-j]) for a in dst}
        def relocate(x,width):
            if {x,x+width}<=points and {x+change,x+width+change}<=moved:
                return [x+change,width]
            return [x,width]
        result[key]=[relocate(*stem) for stem in hints[key]]
    return result

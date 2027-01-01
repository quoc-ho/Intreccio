"""Attached and freestanding below marks, with separately tuned cut profiles.

The attachment coordinate is the middle of the neck near y=-30. A hook
enters the original letter from below. Clipping removes the covered
continuation. No additional point labels alter the letter curves.
"""
from family import Part,transform,original,linked,inventory,profile_for,box,shift,bounds,q
from outlines import merge,span_by_location,path

def hook(a,terminal,top):
    # Both flanks turn into the shoulder as a single curve. The top
    # portion will be hidden by the base. Keep the downstroke vertical
    # through the turn before applying the optical slant.
    w=a['weight'];neck=a['neck']
    left=-.5*neck-26
    right=left+w
    if terminal=='turned':
        z=[[11-neck/2+.76*(top+15),top],
           [-18-neck/2,-51,left,-84,left,-118],
           [left,-168,left+34,-202,left+84,-202],
           [left+129,-202,left+177,-174,left+199,-138],
           [left+182,-120],
           [left+155,-145,left+129,-154,left+110,-154],
           [right+16,-154,right,-138,right,-112],
           [right,-75,right+20,-34,neck/2+28+.73*top,top]]
    else:
        end=194
        z=[[neck/(-2)+25+.75*top,top],
           [left+19,-42,left,-75,left,-105],
           [left,-168,left+49,-204,left+122,-204],
           [left+170,-204,left+202,-188,end,-161],
           [end-14,-141],
           [end-37,-149,end-56,-155,end-78,-155],
           [right+43,-155,right,-113,right,-59],
           [right,-35,right+10,-17,.5*neck+24+.68*top,top]]
    return z

def cedilla(a,top):
    # The shoulder belongs to the cedilla, not to the comma accent.
    # The opening and exit are independent of the neck angle.
    n=a['neck']*.5;w=a['weight'];x=120-w
    exit_shift=a.get('exit',0)
    return [[-n+.46*(top+30),top],[-n-12,-57],
            [x-30,-70,x,-94,x,-124],
            [x,-154,x-28,-182,-70+exit_shift,-167],
            [-76+exit_shift,-197],[23+exit_shift*.55,-222,120,-181,120,-115],
            [120,-74,85,-50,n-2,-35],[n+.46*(top+30),top]]

def mark(profile,key,standalone=False):
    a=profile
    kind=a['kind']
    top=(24 if standalone else a['overlap'])/a['height']
    z=hook(a,a.get('end'),top) if kind=='ogonek' else cedilla(a,top)
    return Part(transform(z,sx=a['width'],sy=a['height'],slant=a['slant']),kind,(key,))

def attach(rid,spec):
    key=profile_for(spec['profile'])
    # The pen belongs to a weight and cut. Fitting selects its scale,
    # terminal and inclination before the local attachment is clipped.
    profiles=inventory()['profiles']
    fit=spec['mark_fit']
    core=profiles[spec['profile']]
    if not fit.startswith(core['kind']+' fit.'):
        raise ValueError('Incompatible attachment fit '+rid)
    a={**core,**profiles[fit]}
    if a.get('end')=='turned':
        a['neck']=core['turned neck']
    kind=a['kind']
    p=mark(a,key,'base' not in spec)
    if 'base' not in spec:
        x,y=spec['position']
        p=shift(p,x,y)
        p.spans=((key,1,len(p.rows),kind+' core'),)
        return [p]
    x,y=spec['position']
    p=shift(p,x,y)
    base=linked(spec['base'],'base letter',*spec.get('offset',(0,0)))
    if spec.get('detached'):
        p.spans=((key,1,len(p.rows),kind+' core'),)
        return base+[p]
    # A tip beyond a thin stroke makes a wedge in the counter. Check
    # the whole covered cut against the real ink. Search only near the
    # prescribed optical placement and keep the deepest part unchanged.
    ink=path([piece.rows for piece in base])
    def seat():
        trials=[]
        for lift in (0,-5,-10,-14,-18):
            cap=shift(mark({**a,'overlap':a['overlap']+lift},key),x,y)
            left=cap.rows[0][0];right=cap.rows[-1][-2];height=cap.rows[0][1]
            for delta in range(0,47):
                if trials and delta+abs(lift)*.78>min(trials)[0]:break
                for sx in ({0} if not delta else (-delta,delta)):
                    if all(ink.contains((sx+i,height+v)) for v in (-1.5,1)
                           for i in (left-1,(left+right)/2,right+1)):
                        trials.append((delta+abs(lift)*.78,lift,sx,cap))
        if not trials:raise ValueError('No secure neck at '+rid)
        _,_,sx,cap=min(trials)
        return shift(cap,sx,0)
    p=seat()
    parts=merge(base,[p],kind+' attachment')
    if len(parts)!=len(base):raise ValueError(('Check attachment',rid,len(base),len(parts)))
    if any(row[-2:] in (p.rows[0],p.rows[-1][-2:]) for b in parts for row in b.rows):
        raise ValueError('Exposed end at '+rid)
    for b in parts:
        if key not in b.parents or bounds(b.rows)[1]>-27:continue
        b.spans=span_by_location(b.rows,lambda u,v:min(u[1],v[-1])<-27,key,kind+' core')
        if not b.spans:raise ValueError('Missing mark '+rid)
        if 's metrics' in spec:
            # Follow the surviving directed edges around the boolean seam.
            # The two cut arcs end inside their parent intervals.
            from upright_s import visible_arcs
            b.spans+=visible_arcs(base[0],b)
    if 'above' in spec:
        upper=[shift(p,role='upper mark') for p in original(rid) if bounds(p.rows)[1]>spec['above']]
        if not upper:raise ValueError('Missing second accent '+rid)
        parts+=upper
    return parts

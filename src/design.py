"""Landmark constructions on active masters. Coordinates stay in native font units.

A construction keeps the existing anchors unless a function explicitly moves them.
Runs after override resolution and before metrics and CFF compilation. No glyph IDs
or point numbers are used for matching. See workshop/tree.py for the same expansion.
"""
from functools import lru_cache
from pathlib import Path
from math import hypot,sqrt
import json
ROOT=Path(__file__).parent
@lru_cache(None)
def read(f):return json.loads((ROOT/f).read_text())
def q(v):
    return int(v) if v==int(v) else round(v*64)/64
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def add(a,b,t=1):return [a[0]+t*b[0],a[1]+t*b[1]]
def unit(a):
    n=hypot(*a);return (a[0]/n,a[1]/n)
def blend(a,b,t):return add(a,sub(b,a),t)
def end(r):return r[-2:]
def axial(r):return len(r)==2
def identity(name,key):
    size,style=name.split('-')
    math='Math' in size
    cut=size.replace('Intreccio','').replace('Math','') or 'Body'
    if key.startswith('@'):return 'Shared.json#'+key[1:]
    if key.startswith('part-'):return 'Components/Contours.json#'+key
    if key.startswith('opt/'):f='Opticals/masters/'+cut+'/paths.json';key=key[4:]
    else:f='IntreccioMath/master/contours.json' if math else f'Intreccio/masters/{style}/outlines.json'
    v=read(f)[key]
    if isinstance(v,str) and v.startswith('@'):return 'Shared.json#'+v[1:]
    return f+'#'+(v['same'] if isinstance(v,dict) else key)

def diagonal(r,p):
    # Under the right ledge find the horizontal take-off, vertical turn and descending arm.
    hits=[]
    for i in range(1,len(r)-1):
        a=end(r[i-1]);b,c=r[i:i+2]
        if len(b)==len(c)==6 and b[2]==b[4] and b[4]>a[0]+30 and abs(a[1]-b[1])<3 and b[5]<a[1]-p.get('minimum',23) and c[5]<b[5]-40 and c[4]<b[4] and a[1]>max(v[-1] for v in r)-55:hits.append(i)
    if len(hits)!=1:return []
    i=hits[0];a=end(r[i-1]);b,c=r[i:i+2]; tip=end(b);out=end(c)
    w=tip[0]-a[0];d=a[1]-tip[1]
    # The w may have a short horizontal ledge before the curve, or one long
    # curved exit. Set its endpoint direction from the existing lower diagonal.
    slope=(c[2]-out[0])/(c[3]-out[1])
    if i+2<len(r) and axial(r[i+2]) and r[i+2][1]<out[1]:
        slope=(out[0]-r[i+2][0])/(out[1]-r[i+2][1])
    # Start with a generous, nearly level sweep. At the vertical join match
    # the two normal accelerations, with the approach constrained by stem weight.
    h=w*p['reach'];k=d*p['lift']
    tail=tip[1]-out[1]; run=tip[0]-out[0]
    # Keep a single curvature sign and approach the diagonal gradually.
    # The target width determines the common normal acceleration at the pole.
    desired = min(.979*(tail-run/slope),.46*tail)
    v=min(desired, k*sqrt(run*.60/(w-h)))
    exit=(run-(w-h)*(v/k)**2)/slope
    if tail>150:
        exit=.50*tail; v=min(desired,k*sqrt(max(1,run-exit*slope)/(w-h)))
        exit=(run-(w-h)*(v/k)**2)/slope
    start=a[1]
    if p.get('incoming'):
        prev=r[i-1]
        start+=h*(prev[-1]-prev[-3])/(prev[-2]-prev[-4])
        v=tail*p['fall']
        exit=(run-(w-h)*(v/k)**2)/slope
    r[i][:4]=[a[0]+h,start,tip[0],tip[1]+k]
    r[i+1][:4]=[tip[0],tip[1]-v,out[0]+slope*exit,out[1]+exit]
    return [(i,i+2,'inner right bracket')]

def fork(r,p):
    # Continue the fine arm through the y fork. Only the short lower return
    # leading towards the terminal can swell. The heavy branch ends at the fork.
    upper=[(end(a),b) for a,b in zip(r,r[1:]) if len(b)==2 and a[-2]-b[0]>35 and 110<a[-1]-b[1]<220]
    lower=[i for i in range(1,len(r)) if axial(r[i]) and r[i][1]-r[i-1][-1]>300 and r[i][0]>r[i-1][-2]+85]
    if len(upper)!=1 or len(lower)!=1:return []
    top,inside=upper[0];j=lower[0];low,high=end(r[j-1]),end(r[j]);s=(high[0]-low[0])/(high[1]-low[1])
    joins=[i for i in range(1,len(r)-1) if axial(r[i]) and  r[i-1][-1]-r[i][1]>260 and r[i][0]>r[i-1][-2]+80]
    if len(joins)!=1:return []
    i=joins[0];a=r[i];x=inside[0]+(a[1]-inside[1])*s;old=a[0]
    if abs(x-old)>27:return []
    a[0]=x
    t=i+1
    if axial(r[t]):r[t][0]=x+(r[t][1]-a[1])*s;t+=1
    start=end(r[t-1]);b=r[t]
    b[0]=start[0]+(b[1]-start[1])*s*p['taper']
    return [(i,t+1,'descender into terminal')]

def aperture(r,p):
    hits=[i for i in range(2,len(r)-1) if axial(r[i]) and r[i][0]-r[i-1][-2]>200 and abs(r[i][1]-r[i-1][-1])<6 and len(r[i+1])==len(r[i-1])==6]
    if len(hits)!=1:return []
    i=hits[0];left,bar,right=r[i-1:i+2];y=round((left[-1]+bar[1])/2)
    left[3]=left[-1]=bar[1]=right[1]=y
    left[1]=min(y,left[1]);right[3]=max(y,right[3])
    # Tuck back the end of the lower sweep to open the eye. Preserve the cut.
    cuts=[k for k in range(1,i-1) if axial(r[k]) and r[k][0]<r[k-1][-2] and 7<=r[k][1]-r[k-1][-1]<=30]
    ans=[(i-1,i+2,'crossbar and fillets')]
    if len(cuts)==1:
        k=cuts[0];v=p['clearance']
        for a in (r[k-1],r[k]):
            a[-2]-=.50*v;a[-1]-=v
        r[k-1][2]-=.31*v;r[k-1][3]-=.72*v
        r[k+1][0]-=.47*v;r[k+1][1]-=.68*v
        ans.append((k-1,k+2,'open aperture'))
    return ans

def round_form(r,p):
    # Four full quadrants only. Pair the incoming and outgoing tangents at
    # each extremum without moving the poles, even on a tilted italic oval.
    if len(r)!=5 or any(len(z)!=6 for z in r[1:]) or end(r[-1])!=r[0]:return []
    poles=[end(z) for z in r[1:]]
    t=[]; orig=[]
    for n,a in enumerate(poles):
        e=sub(a,r[1+n][2:4]);f=sub(r[(n+1)%4+1][:2],a)
        if not min(hypot(*e),hypot(*f)):return []
        if hypot(*sub(unit(e),unit(f)))>.14:return []
        t.append(unit(add(unit(e),unit(f))));orig.append((hypot(*e),hypot(*f)))
    def cross(a,b):return a[0]*b[1]-a[1]*b[0]
    spans=[]
    for n,a in enumerate(poles):
        j=(n+1)%4; chord=sub(poles[j],a); det=cross(t[n],t[j])
        if abs(det)<.6:return []
        v=cross(chord,t[j])/det;w=cross(t[n],chord)/det
        if min(v,w)<=0 or max(v,w)>4*min(v,w):return []
        spans.append((v,w))
    handles=[]
    for n in range(4):
        # Preserve the differences in quadrant mass, softening only the jumps.
        incoming,outgoing=orig[n];a,b=spans[n-1][1],spans[n][0]
        handles.append([incoming+(p['tension']*a-incoming)*p['mix'],outgoing+(p['tension']*b-outgoing)*p['mix']])
    def controls(n):
        a=poles[n];return add(a,t[n],-handles[n][0]),add(a,t[n],handles[n][1])
    for _ in range(4):
        fresh=[]
        for n,a in enumerate(poles):
            u=abs(cross(sub(controls(n-1)[1],a),t[n]));v=abs(cross(sub(controls((n+1)%4)[0],a),t[n]))
            l,h=handles[n];ratio=((u*h*h)/(v*l*l))**.125
            ratio=max(.936,min(1.068,ratio))
            fresh.append([l*ratio,h/ratio])
        handles=fresh
    for n,z in enumerate(r[1:]):z[:4]=controls(n-1)[1]+controls(n)[0]
    return [(1,5,'stressed oval')]

def entrance(r,p):
    # Hook at the left of italic minims. The steep nib cut stays straight.
    found=[]
    for i in range(2,len(r)-1):
        if not axial(r[i]) or len(r[i-1])!=6 or len(r[i+1])!=6:continue
        u,b,v=r[i-1:i+2]
        if 6<b[0]-u[4]<32 and 7<u[5]-b[1]<34 and v[4]-b[0]>38 and v[5]-b[1]>28 and v[3]==v[5] and u[0]>u[4]:
            width=v[4]-b[0];rise=v[5]-b[1]
            v[:4]=[b[0]+width*p['lead'],b[1]+rise*p['rise'],v[4]-width*p['top'],v[5]]
            found.append((i-1,i+2,'entry hook'))
    return found

def shoulder(r,p):
    hits=[]
    for i in range(1,len(r)-1):
        a=end(r[i-1]);b,c=r[i:i+2]
        if len(b)==len(c)==6 and b[5]==c[1]==b[3] and 80<b[4]-a[0]<185 and 34<b[5]-a[1]<105 and c[4]==c[2] and 29<c[4]-b[4]<110 and c[5]<b[5]-60:
            w=b[4]-a[0];rise=b[5]-a[1];drop=b[5]-c[5];d=c[4]-b[4]
            b[:4]=[a[0]+w*.34,a[1]+rise*p['entry'],b[4]-w*p['arch'],b[5]]
            c[:4]=[b[4]+d*p['width'],b[5],c[4],c[5]+drop*p['depth']]
            hits.append((i,i+2,'inside shoulder'))
    return hits

METHODS=dict(diagonal=diagonal,fork=fork,aperture=aperture,oval=round_form,entry=entrance,shoulder=shoulder)
def inclination(rows,p):
    from penwork import shear
    return shear(rows,p)
METHODS['inclination']=inclination

def construct(src,rows,*,methods=None):
    config=read('Design.json');out=[list(a) for a in rows];records=[]
    applied=None
    for key in config['bindings'].get(src,[]):
        p=config['profiles'][key]
        if methods is not None and p['method'] not in methods:continue
        applied=p['method']
        spans=METHODS[applied](out,p)
        if not spans:raise ValueError(f'Stale construction {src} {key}')
        for a,b,role in spans:records.append(('Design.json#profiles#'+key,a,b,role))
    # Keep the fine fixed-point grid of calligraphic masters. In particular
    # do not requantize a placed endpoint each time it is read.
    if applied in (None,'inclination'):
        return out,records
    return [[q(v) for v in row] for row in out],records
def apply(name,glyphs,paths):
    bindings=read('Design.json')['bindings']
    for key in {k for _,_,ls in glyphs.values() for k,x,y in ls}:
        src=identity(name,key)
        if src not in bindings:continue
        rows,spans=construct(src,[r for op,r in paths[key]])
        # A former straight may now be a curve. Retain all mask indices.
        paths[key]=[('M' if op=='M' else 'C' if len(r)==6 else 'L',r)
                    for (op,_),r in zip(paths[key],rows,strict=True)]

def open_c(r,p):
    # Same family of terminal cuts as e, but c's bowl closes at the cut.
    if end(r[-1])!=r[0] or len(r[1])!=2 or not 6<r[1][1]-r[0][1]<36 or r[1][0]>=r[0][0] or len(r[-1])!=6 or len(r[2])!=6:return []
    v=p['clearance']
    for a in (r[0],r[1],r[-1]):
        a[-2]-=.50*v;a[-1]-=v
    r[-1][2]-=.31*v;r[-1][3]-=.72*v
    r[2][0]-=.47*v;r[2][1]-=.68*v
    return [(len(r)-1,len(r),'outer cut approach'),(0,3,'open terminal')]

def r_notch(r,p):
    # The two returning handles of the reduced italic r can run almost back
    # on themselves. Keep a deliberately acute valley but let daylight enter.
    for i in range(1,len(r)-1):
        a=end(r[i-1]);b,c=r[i:i+2]
        if len(b)==6 and 0<a[0]-b[4] and 75<a[1]-b[5]<225 and 0<c[0]-b[4]<40 and c[1]>b[5] and b[5]>min(z[-1] for z in r)+80:
            if len(c)!=6 and len(c)!=2:continue
            b[2]=b[4]+min(p['open'],.96*(b[0]-b[4])/(b[1]-b[5]))*(b[3]-b[5])
            if 'lean' in p:
                # The raised letter has a curved return. Draw a single turn
                # into the crown, preserving the three original mask slots.
                from crossings import split
                if i+3>=len(r):return []
                d,e=r[i+2:i+4]
                if not (len(c)==len(e)==6 and axial(d) and e[3]==e[5]):return []
                x,y=end(b)
                if not (x<c[4]<d[0] and y<c[5]<d[1]<e[5] and abs(e[4]-x)<8):return []
                h=e[5]-y
                if not 100<h<125 or (b[2]-x)/(b[3]-y)-p['lean']<.18:return []
                tip=[x+h*p['lean'],e[5]]
                first,last=split([[x,y],blend([x,y],tip,p['reach']),tip,end(e)],1/3)
                middle,last=split(last,.5)
                r[i+1:i+4]=[[v for xy in arc[1:] for v in xy] for arc in (first,middle,last)]
                return [(i,i+4,'arm crotch and rising stem')]
            if not axial(c):return []
            return [(i,i+2,'arm crotch')]
    return []

def bowl(r,p):
    # Fair the outside upper lobe from the right pole to the crown. Respect
    # both endpoint tangents, particularly the horizontal run into the stem.
    roof=max(z[-1] for z in r);base=min(z[-1] for z in r)
    for i in range(2,len(r)-1):
        a=end(r[i-1]);b,c=r[i:i+2]
        if not (len(b)==len(c)==6 and b[0]==a[0] and b[1]>a[1] and a[1]>base+.63*(roof-base) and c[-1]>=roof-3 and c[0]<b[4]<a[0]-38 and b[5]<roof-6):continue
        if not (b[5]>b[3] and c[1]>b[5] and c[3]==c[5]):continue
        overshoots = c[1] > c[5]
        point=end(b);delta=unit(sub(c[:2],b[2:4]))
        b[2:4]=add(point,delta,-hypot(*sub(b[2:4],point)))
        c[:2]=add(point,delta,hypot(*sub(c[:2],point)))
        # Balance curvature by changing the handle split, bounded in each cut.
        def normal(z):return abs(delta[0]*(z[1]-point[1])-delta[1]*(z[0]-point[0]))
        left,right=normal(b[:2]),normal(c[2:4])
        if min(left,right)<.1:continue
        l=hypot(*sub(b[2:4],point));h=hypot(*sub(c[:2],point))
        ratio=max(1-p['limit'],min(1+p['limit'],(left*h*h/(right*l*l))**.25))
        b[2:4]=add(point,delta,-l*ratio);c[:2]=add(point,delta,h/ratio)
        if not overshoots:c[1]=min(c[1],c[5])
        return [(i,i+2,'upper bowl to crown')]
    return []

def foot(r,p):
    # A near-rectangular single-cubic bracket between a straight stem and ledge.
    # The stem end must already be axial. Keep the calligraphic slope at the toe.
    hits=[]
    for i in range(1,len(r)):
        b=r[i]
        if len(b)!=6:continue
        a=end(r[i-1]);x,y=end(b);dx=x-a[0];dy=y-a[1]
        if not (22<=abs(dx)<=126 and 21<=abs(dy)<=125 and .45<abs(dx/dy)<2.8):continue
        reverse=b[2]==x and abs(b[1]-a[1])<abs(dy)*.17
        if reverse:
            a0,a1=end(b),a; v,u=b[2:4],b[:2]
        elif b[0]==a[0] and abs(b[3]-y)<abs(dy)*.17:
            a0,a1=a,end(b);v,u=b[:2],b[2:4]
        else:continue
        # Demand a continuing stem at the vertical end. A quadrant of a
        # reduced bowl can otherwise satisfy both the angle and size filters.
        neighbour=(r[i+1] if i+1<len(r) else r[0]) if reverse else end(r[i-2])
        if abs(neighbour[-2]-a0[0])>2 or abs(neighbour[-1]-a0[1])<40:continue
        if abs(a1[1]-min(t[-1] for t in r))>p['zone'] and abs(a1[1]-max(t[-1] for t in r))>p['zone']:continue
        vs=(v[1]-a0[1])/(a1[1]-a0[1]);us=(u[0]-a1[0])/(a0[0]-a1[0])
        if not (.25<vs<.96 and .33<us<1.03):continue
        v[1]+=(a0[1]+p['stem']*(a1[1]-a0[1])-v[1])*p['mix']
        u=blend(a1,u,1+(p['ledge']/us-1)*p['mix'])
        b[:4]=u+v if reverse else v+u
        hits.append((i,i+1,'stem bracket'))
    return hits
METHODS.update(openC=open_c,notch=r_notch,crown=bowl,bracket=foot)

def terminal(r,p):
    """Replace a vertical seam with a short tangent carried into the rounded end.
    Retain command count, mask locations, and both extrema of the outer terminal."""
    hits=[]
    for i in range(2,len(r)-1):
        a,b,c=r[i-1:i+2]
        if len(a)!=6 or len(b)!=2 or len(c)!=6:continue
        if a[-2]!=b[0] or not 0<a[-1]-b[1]<=2.5 or a[3]<=a[5] or b[1]<c[5] and a[2]>a[4]:continue
        n=unit(sub(end(a),a[2:4]))
        # The new short, straight entry lies on the tangent. The following cubic
        # meets the existing outer tangent at the round end of the terminal.
        radius=hypot(*sub(end(c),end(a)))
        if not 8<radius<36 or n[1]>-.35:continue
        foot=end(a);lead=min(p['length']*radius,.39*hypot(*sub(end(a),a[2:4])))
        if lead<2:continue
        a[4:]=add(foot,n,-lead)
        r[i]=foot
        c[:2]=add(foot,n,radius*p['bend'])
        # Keep the two terminal handles on the convex side of the chord.
        # The reversal of curvature is at the straight transition.
        last=unit(sub(end(c),c[2:4]))
        cross=lambda u,v:u[0]*v[1]-u[1]*v[0]
        det=cross(n,last)
        if det>.1:
            width=cross(n,sub(end(c),foot))/det
            if width>0:c[2:4]=add(end(c), last,-min(.49*radius,.81*width))
        if i+3<len(r) and len(r[i+2])==6 and len(r[i+3])==6:
            cap,leg=r[i+2:i+4]
            if cap[-1]>c[-1] and leg[1]>cap[-1] and cap[2]<cap[4]:
                cap[:2]=add(end(c),last,.27*hypot(*sub(end(cap),end(c))))
                cap[2:4]=add(end(cap),unit(sub(end(cap),leg[:2])),hypot(*sub(end(cap),cap[2:4])))
        hits.append((i-1,i+3 if i+3<len(r) and len(r[i+2])==6 and len(r[i+3])==6 else i+2,'rounded terminal'))
    return hits

def script_join(r,p):
    # The leftward bowl ends in a short backwards handle immediately before
    # a rising return. Align the endpoint tangent with the climbing edge.
    hits=[]
    for i in range(2,len(r)-1):
        a,b=r[i:i+2]
        if len(a)!=6 or len(b)!=6:continue
        if not (0<a[4]-a[2]<=5 and a[5]==a[3] and a[0]>a[4] and b[0]<a[4] and b[1]>a[5]+24):continue
        a[2:4]=add(end(a),unit(sub(end(a),b[:2])),p['reach']*(a[5]-a[1]))
        a[0]=max(a[0],a[4]+1.23*(a[5]-a[1])*(a[4]-b[0])/(b[1]-a[5]))
        hits.append((i,i+2,'script bowl return'))
    return hits

def bar_cut(r,p):
    # Short detached inclined bar of the reduced dollar. Follow the slant
    # at the exit and approach from the straight cut without overshooting.
    hits=[]
    for i in range(2,len(r)-1):
        a,b,c=r[i-1:i+2]
        if len(a)!=2 or len(b)!=6 or len(c)!=2:continue
        if 0<b[4]-a[0]<3 and b[1]>a[1]>b[5] and c[1]<b[5]-70:
            a[0]-=p['radius'];a[1]+=p['radius']
            b[:2]=add(a,unit(sub(a,end(r[i-2]))),p['radius']*.74)
            b[2:4]=add(end(b),unit(sub(end(b),c)),p['radius']*.59)
            hits.append((i-1,i+2,'inclined bar cut'))
    return hits
METHODS.update(terminal=terminal,scriptJoin=script_join,barCut=bar_cut)

def crossing(r,p):
    """Tangent fillet at the undercut where a loop crosses the returning tail."""
    hits=[]
    for i in range(2,len(r)-2):
        a,b,c,d=r[i-1:i+3]
        if tuple(map(len,(a,b,c,d)))!=(6,2,6,6):continue
        x,y=end(a)
        if not (0<b[0]-x<2 and y==b[1] and c[0]==b[0] and 0<c[5]-y<5
                and a[3]<y-20 and a[2]<x and d[0]>c[4]+15 and d[1]<c[5]):continue
        # Both the short line and the fillet take the tangent of the incoming loop.
        n=unit(sub(end(a),a[2:4]))
        r[i]=add(end(a),n,p['lead'])
        c[:2]=add(r[i],n,p['rise'])
        c[2:4]=add(end(c),unit(sub(end(c),d[:2])),p['exit'])
        hits.append((i-1,i+3,'loop and tail crossing'))
    return hits
METHODS['crossing']=crossing

def triangle_returns(r,p):
    """Round each end of a long baseline into its own diagonal. Retain the two
    native side extrema so both the spacing and the vertical stem hint survive.
    """
    from math import atan2,tan
    from fontTools.misc.bezierTools import calcCubicBounds
    if end(r[-1])!=r[0]:return []
    floor=min(a[-1] for a in r)
    hits=[i for i in range(1,len(r)) if len(r[i])==2 and r[i-1][-1]==r[i][1]==floor
          and r[i][0]-r[i-1][-2]>500]
    if len(hits)!=1:return []
    n=len(r)-1
    spans=[]
    for direction in (-1,1):
        b=(hits[0]-(direction<0))%n
        a=(b+direction)%n
        after=(a+direction)%n
        i=(a if direction>0 else b) or n
        row=r[i]
        side,arm=end(r[a]),end(r[after])
        if not (len(row)==6 and len(r[(after if direction>0 else a) or n])==2 and
                20<side[1]-floor<35 and arm[1]-floor>530):return []
        slope=unit(sub(arm,side))
        if not .28<-direction*slope[0]<.50:return []
        corner=add(side,slope,(floor-side[1])/slope[1])
        outer=direction+1
        current=calcCubicBounds(end(r[i-1]),row[:2],row[2:4],end(row))[outer]
        # A more compact corner for the larger cuts. Adjust the entire
        # approach through the fixed upper anchor to maintain a straight line.
        corner[0]+=p.get('tuck',0)*(current-corner[0])
        slope=unit(sub(arm,corner))
        # A circular fillet with equal distances to the two tangent points.
        # Scale its cubic by its true extremum, including the approximation error.
        angle=atan2(slope[1],direction*slope[0])
        handle=1-(4/3)*tan(angle/4)/tan(angle/2)
        def fillet(t):
            return [add(corner,v,t*k) for v,ks in (((-direction,0),(1,handle)),
                    (slope,(handle,1))) for k in ks]
        trial=calcCubicBounds(*fillet(1))[outer]
        length=(current-corner[0])/(trial-corner[0])
        if not 14<length<42:return []
        arc=fillet(length)[::direction]
        start=(i-1)%n
        r[start][-2:]=arc[0]
        row[:]=arc[1]+arc[2]+arc[3]
        if not start:r[-1][-2:]=arc[0]
        if i==n:r[0]=arc[-1]
        spans.append((i-1,i+1,'base to diagonal'))
    return spans

def raised_counter(r,p):
    """Let both inner diagonals turn into one short rounded point.
    Preserve the height and horizontal center of the small aperture.
    """
    from fontTools.misc.bezierTools import calcCubicBounds
    hits=[]
    for i in range(2,len(r)-1):
        a=end(r[i-2]);b,c,d=r[i-1:i+2]
        if (len(b)==len(c)==len(d)==6 and a[0]==b[0] and d[2]==d[4] and
            60<a[0]-d[4]<75 and abs(a[1]-d[5])<3 and
            b[5]<a[1]-45 and c[5]<d[5]-50 and 4<b[4]-c[4]<12):hits.append(i)
    if len(hits)!=1:return []
    i=hits[0]
    right=end(r[i-2]);b,c,d=r[i-1:i+2];left=end(d)
    bottom=calcCubicBounds(end(b),c[:2],c[2:4],end(c))[1]
    middle=(left[0]+right[0])/2
    turn=p['turn']
    virtual=[middle,bottom-1.25*turn]
    def flank(pole):
        shoulder=[pole[0],pole[1]-.11*(pole[1]-bottom)]
        def at(y):return blend(virtual,shoulder,(y-virtual[1])/(shoulder[1]-virtual[1]))
        tip=at(bottom+turn)
        return shoulder,blend(tip,shoulder,.66),tip,at(bottom-turn/3)
    u,v,t,w=flank(right)
    h,g,a,f=flank(left)
    b[:]=u+v+t
    c[:]=w+f+a
    d[:]=g+h+left
    return [(i-1,i+2,'counter flanks and tip')]

METHODS.update(raisedCounter=raised_counter,triangleReturns=triangle_returns)

def oblique_head(r,p):
    """Fit a serif to a diagonal, preserving the tip and stem endpoints.

    At each tip measure horizontal reach to the projected intersection
    with the diagonal. Use its actual direction after the descender
    construction, including on the independently drawn script grades.
    """
    top=max(a[-1] for a in r)
    def bracket(tip,stem,other,hand,params):
        x,y=tip
        u,v=stem
        run,lift=params
        slope=(other[0]-u)/(v-other[1])
        d=y-v
        width=u-x-d*slope
        if not (.35<hand*slope<.47 and 38<hand*width<67 and 70<d<132):
            raise ValueError('Unexpected oblique bracket')
        one=[x+run*width,y]
        two=[u-d*slope*lift,v+d*lift]
        return (one+two if hand==1 else two+one),slope

    spans=[]
    if 'left' in p:
        left=min(a[-2] for a in r)
        picks=[i for i in range(1,len(r)-1) if len(r[i])==6 and axial(r[i+1]) and
               r[i-1][-2]==left and 12<top-r[i-1][-1]<55 and
               r[i][-1]>r[i+1][-1]+270 and r[i+1][0]>r[i][-2]+90]
        if len(picks)!=1:return []
        i=picks[0]
        a=end(r[i-1])
        r[i][:4],slope=bracket(a,end(r[i]),r[i+1],1,p['left'])
        spans.append((i,i+1,'outer left bracket'))
        if 'inside' in p:
            # Start at the vertex without curvature. The long edge then
            # turns once into its vertical pole. Balance the normal
            # accelerations there while leaving room for the serif.
            sweep,taper,exit_lift=p['inside']
            picks=[]
            for j in range(1,len(r)-1):
                u=end(r[j-1])
                v,w=r[j:j+2]
                if (len(v)==len(w)==6 and v[2]==v[4]==w[0] and
                    v[5]-u[1]>215 and v[4]<u[0]-85 and
                    w[3]==w[5]==a[1] and 12<a[1]-v[5]<42):
                    picks.append(j)
            if len(picks)!=1:return []
            j=picks[0]
            u=end(r[j-1])
            v,w=r[j:j+2]
            width=u[0]-v[4]
            travel=width/(slope*taper)
            turn=v[5]-u[1]-travel
            if not 8<turn<45:return []
            v[:4]=[u[0]-width*sweep,u[1]+travel*sweep,v[4],v[5]-turn]
            room=(1-sweep)*width
            rise=min((w[5]-v[5])*exit_lift,turn*sqrt(.60*(w[4]-v[4])/room))
            w[:4]=[v[4],v[5]+rise,v[4]+room*(rise/turn)**2,w[5]]
            spans.append((j,j+2,'inner left bracket and diagonal'))
    if 'right' in p:
        right=max(a[-2] for a in r)
        picks=[i for i in range(2,len(r)) if len(r[i])==6 and axial(r[i-1]) and
               0<right-r[i][-2]<7 and 12<top-r[i][-1]<55 and
               r[i-1][-1]>r[i-2][-1]+260 and r[i-1][0]>r[i-2][-2]+90]
        if len(picks)!=1:return []
        i=picks[0]
        r[i][:4],_=bracket(end(r[i]),r[i-1],end(r[i-2]),-1,p['right'])
        spans.append((i,i+1,'outer right bracket'))
    return spans

METHODS['obliqueHead']=oblique_head

def script_shoulder(r,p):
    """The first inner arch in a bold script m turns into a straight shaft.

    Keep both ends of the crown, the stem inclination and the corner at the
    *outer* meeting of the arches. Only the interior of the turn is re-cut.
    """
    hits=[]
    for j in range(len(r)-3):
        a,b,c,d=r[j:j+4]
        if tuple(map(len,(a,b,c,d))) not in ((6,6,2,2),(6,6,6,2)):continue
        c=c[-2:]
        if a[3]!=a[5] or a[5]!=b[1] or not 18<b[4]-a[4]<36:continue
        if not (0<c[0]-b[4]<8 and 36<b[5]-c[1]<54):continue
        if not (c[1]-d[1]>240 and 38<c[0]-d[0]<61):continue
        if not (a[4]-a[2]>50 and a[5]-a[1]>90):continue
        hits.append(j)
    if len(hits)!=1:return []
    j=hits[0];a,b,c,d=r[j:j+4]
    x,y=a[4:];u,v=c[-2:]
    width=u-x;depth=y-v
    lean=(u-d[0])/(v-d[1])
    # A common tangent. Continue both handles of the final cubic on the
    # projection of the straight edge, so the curvature reaches zero there.
    first=p['lead'];last=p['exit']
    slope=lean*(1-first)/first
    # Match normal accelerations on both sides of the two curved joins.
    # Divide out the common factor 2/3 from signed endpoint curvature.
    crown=(y-a[1])/(x-a[2])**2
    def shape(drop):
        tail=depth-drop
        arm=drop*p['arm']
        lift=first*tail
        take=last*tail
        reach=width-slope*drop-(arm/lift)**2*(slope+lean)*(tail-lift-take)
        return (drop-arm)-crown*reach**2,reach,arm,lift,take
    lo,hi=.55*width,1.01*width
    if not shape(lo)[0]<0<shape(hi)[0]:return []
    for _ in range(26):
        drop=(lo+hi)/2
        if shape(drop)[0]<0:lo=drop
        else:hi=drop
    _,reach,arm,lift,take=shape(drop)
    if not (.4*width<reach<.82*width and lift+take<depth-drop):return []
    knee=y-drop
    r[j+1]=[x+reach,y,u-slope*arm,knee+arm,u,knee]
    r[j+2]=[u+slope*lift,knee-lift,u+lean*take,v+take,u,v]
    return [(j+1,j+3,'script inner shoulder and stem')]

METHODS["scriptShoulder"]=script_shoulder

def script_return(r,p):
    """Inner edge of the final downstroke, between the arch and the swash."""
    hits=[]
    for j in range(len(r)-3):
        a,b,c,d=r[j:j+4]
        if tuple(map(len,(a,b,c,d)))!=(6,2,2,6):continue
        if not (40<a[5]-b[1]<85 and 31<b[1]-c[1]<68 and 26<a[4]-c[0]<45):continue
        if not (a[2]>a[4]>b[0]>c[0]>d[0] and a[3]>a[5]>c[1]>d[1]):continue
        lean=(a[4]-c[0])/(a[5]-c[1])
        if 1<c[0]+(b[1]-c[1])*lean-b[0]<3:hits.append((j,lean))
    if len(hits)!=1:return []
    j,lean=hits[0]
    a,b,c,d=r[j:j+4]
    # Keep both ends and the length of each vertical projection. Two line
    # commands preserve the hint mask indices even on the new straight run.
    a[2]=a[4]+(a[3]-a[5])*lean
    b[0]=c[0]+(b[1]-c[1])*lean
    d[0]=c[0]+(d[1]-c[1])*lean
    return [(j,j+4,'script downstroke into return')]

METHODS["scriptReturn"]=script_return


def script_hook(r,p):
    """The regular H returns from a ball through two vertical poles. The
    bold script sizes have a rising arm into the crown of the right hook.
    Keep all three landmarks, the two ball flanks and the terminal cut.
    """
    hits=[]
    for i in range(2,len(r)-1):
        a,b,c=r[i-1:i+2]
        if not len(a)==len(b)==len(c)==6:continue
        x,y=end(a)
        if 'neck' in p:
            if not (a[2]==b[0]==x and x-17<b[2]==b[4]<x-10 and 70<b[5]-y<85
                    and 30<c[4]-b[4]<40 and 50<c[5]-b[5]<65):continue
            if 0<b[1]-y<4 and c[0]==b[4]:
                # A one-unit departure at the side of the ball causes a
                # curvature spike. Carry it into the neck on its own tangent.
                b[1]=y+p['neck']*(b[5]-y)
                hits.append((i-1,i+1,'ball to neck'))
            elif 8<c[0]-b[4]<14 and 20<c[1]-b[5]<30:
                c[:2]=[b[4],b[5]+p['turn']*(c[5]-b[5])]
                hits.append((i,i+2,'neck to hook'))
        else:
            u,v=x-a[2],y-a[3]
            if not (17<u<29 and 50<v<67 and b[0]==x and 0<b[1]-y<3
                    and b[3]==b[5]==c[1] and 50<b[5]-y<65 and 48<b[4]-x<64):continue
            # Keep the crown horizontal. Solve its handle length so the
            # curvature at the foot matches that of the rising stroke.
            k=p['turn']*(b[5]-y)/v
            det=(a[2]-a[0])*v-(a[3]-a[1])*u
            reach=x+(u*(b[5]-y)-k*k*det)/v
            if not (det<0 and x+k*u<reach<b[4] and abs(reach-b[2])<4):return []
            b[:3]=[x+k*u,y+k*v,reach]
            hits.append((i-1,i+1,'rising stroke to crown'))
    return hits if len(hits)==1 else []

METHODS['scriptHook']=script_hook


def script_leg(r,p):
    """Give the short inner handle at the bottom of the diagonal the
    direction of the returning foot. Preserve the initial angle where the
    leg leaves the stem, both poles, and the entire facing flank.
    """
    hits=[]
    for i in range(2,len(r)-1):
        a,b,c=r[i-1:i+2]
        if (len(a),len(b),len(c))!=(2,6,6):continue
        x,y=end(b)
        if not (107<x-a[0]<138 and 190<a[1]-y<220 and 6<x-b[2]<12
                and 1<b[3]-y<4 and 30<c[0]-x<40 and 55<y-c[1]<65
                and c[3]==c[5] and 150<c[4]-x<175):continue
        # If the handles have ratio k, equal signed endpoint curvature
        # puts their common tangent along the vector to the following
        # control, weighted by k squared, plus the incoming vector.
        k=p['ratio']
        v=y-c[1]
        u=v*(x-b[0]+k*k*(c[2]-x))/(b[1]-y+k*k*(y-c[3]))
        if not (.60<u/v<.73 and b[0]<x-k*u<x and y<y+k*v<b[1]):return []
        b[2:4]=[x-k*u,y+k*v]
        c[0]=x+u
        hits.append((i,i+2,'diagonal to returning foot'))
    return hits if len(hits)==1 else []

METHODS['scriptLeg']=script_leg


def diagonal_cup(r,p):
    """Reflect the left foot onto the sloping cut at the far end of the
    same stroke, keeping the existing width, slope and both long edges."""
    foot=[];arm=[]
    for i in range(len(r)-3):
        a,b,c,d=r[i:i+4]
        if tuple(map(len,(a,b,c,d)))!=(2,2,6,2):continue
        if (185<a[0]-b[0]<220 and 195<a[1]-b[1]<230 and 63<c[4]-b[0]<80
            and 3<c[1]-b[1]<8 and 3<c[3]-c[5]<8 and 150<d[1]-c[5]<180):
            foot.append((b,c))
        if (36<a[0]-b[0]<55 and 5<a[1]-b[1]<10 and 32<b[0]-c[4]<40
            and b[1]==c[1] and 2<c[5]-c[3]<5 and 148<c[1]-d[1]<164):
            arm.append(i)
    if len(foot)!=1 or len(arm)!=1:return []
    root,f=foot[0];i=arm[0]
    tip=r[i];heel=end(r[i+2])
    def mirror(x,y):
        t=(x-root[0])/(f[4]-root[0])
        a,b=blend(tip,heel,t)
        return [a,b-p['depth']*(y-blend(root,end(f),t)[1])]
    u=mirror(*f[:2]);v=mirror(*f[2:4])
    # Bisect a single cubic to preserve command indices used by hint masks.
    l=blend(tip,u,.5);m=blend(u,v,.5);n=blend(v,heel,.5)
    a=blend(l,m,.5);b=blend(m,n,.5)
    join=[q(v) for v in blend(a,b,.5)]
    a=[q(v) for v in a]
    b=blend(a,join,2)
    r[i+1]=l+a+join
    r[i+2]=b+n+heel
    return [(i+1,i+3,'rising diagonal end cut')]

METHODS['diagonalCup']=diagonal_cup


def raised_roll(r,p):
    """The small italic entry and exit turn in opposite directions.
    Fit a single bend between a horizontal tangent and the adjacent
    stem. Leave the stem and the opposite side of the stroke intact.
    """
    hits=[]
    for i in range(2,len(r)-1):
        a,b,c=r[i-1:i+2]
        if len(a)!=6 or len(b)!=6 or a[3]!=a[5]:continue
        x,y=end(a);u,v=end(b)
        # The second counter of the bold italic w runs farther up the
        # stem. Turn on the same pole as the first, retaining its own rise.
        if p.get('deep'):
            if (axial(c) and 1<u-x<3 and 35<v-y<41 and 36<a[2]-x<42
                and 110<a[1]-y<130 and 148<c[1]-v<158 and .16<(c[0]-u)/(c[1]-v)<.19):
                hits.append((i,u+(c[0]-u)*(y-v)/(c[1]-v)))
            # The v has the same deep return with a gently bowed flank.
            # Read the tangent of the continuing cubic after its division.
            if (len(c)==6 and 4<u-x<7 and 34<v-y<40 and 41<a[2]-x<47
                and 105<a[1]-y<115 and 135<c[5]-v<150 and .12<(c[0]-u)/(c[1]-v)<.19):
                hits.append((i,u+(c[0]-u)*(y-v)/(c[1]-v)))
            continue
        if b[1]!=a[5] or not (1<abs(u-x)<3.5 and 4<abs(v-y)<6):continue
        if min(abs(a[2]-x),abs(a[1]-y))<8 or (a[1]-y)*(v-y)<=0:continue
        if not 34<abs(c[1]-v)<138 or (c[1]-v)*(v-y)<=0:continue
        slope=(c[0]-u)/(c[1]-v)
        if not .145<slope<.27 or (x-a[2])*(b[0]-x)<=0:continue
        hits.append((i,u+slope*(y-v)))
    if len(hits)!=1:return []
    i,corner=hits[0]
    a,b=r[i-1:i+1]
    y=a[5]
    # Match curvature across the horizontal join. This sets the pole
    # between the preceding control and the intersection of the tangents.
    k=sqrt((b[5]-y)*(1-p['exit'])/(a[1]-y))/p['reach']
    # Hold the midpoint of the approach while adjusting its last handle.
    pole=(corner+k*(a[2]+a[4]/3))/(1+4*k/3)
    limit=10 if p.get('deep') and len(r[i+1])==6 else 5
    if abs(pole-a[4])>limit or (pole-a[2])*(corner-pole)<=0:return []
    a[2]+=(a[4]-pole)/3
    a[4]=pole
    b[:2]=[pole+p['reach']*(corner-pole),y]
    b[2:4]=blend(end(b),[corner,y],p['exit'])
    return [(i-1,i+1,'raised italic return')]

METHODS['raisedRoll']=raised_roll


def raised_arch(r,p):
    """Construct the inner shoulder between its own crown and sloping stem.
    Preserve its three cubic operators and the independent outer stroke.
    """
    hits=[]
    for i in range(1,len(r)-4):
        a,b,c,d,e=r[i:i+5]
        if any(len(z)!=6 for z in (a,b,c,d,e)):continue
        if not (a[3]==a[5]==b[1] and b[2]==b[4]==c[0]):continue
        if not (25<a[4]-a[2]<40 and 55<a[5]-a[1]<80 and 8<b[4]-a[4]<14):continue
        if not (8<b[4]-d[4]<13 and 35<a[5]-d[5]<60 and 110<d[5]-e[5]<155):continue
        if not (b[5]>c[5]>d[5]>e[1] and b[4]>c[4]>d[4]>e[0]):continue
        hits.append(i)
    if len(hits)!=1:return []
    i=hits[0]
    a,b,c,d,e=r[i:i+5]; start=end(a); finish=end(d)
    # Rebalance handles along the horizontal crown and the vertical pole.
    x,y=end(b)
    x-=p['ease']*(x-start[0])
    rise=(start[1]-y)*p['depth']
    run=(a[4]-a[2])*sqrt((start[1]-y-rise)/(a[5]-a[1]))
    if not start[0]<start[0]+run<x:return []
    b[:]=[start[0]+run,start[1],x,y+rise,x,y]
    # Both final controls stand on the stem tangent. Link the two
    # descending cubics with equal first and second derivatives.
    lean=(finish[0]-e[0])/(finish[1]-e[1])
    step=(y-finish[1])*p['step']
    move=(q(step*lean),q(step))
    d[:4]=add(finish,move,2)+add(finish,move)
    left=(x+finish[0]+3*move[0])/2
    if left>=x:return []
    fall=rise*sqrt((x-left)/(x-start[0]-run))
    upper=(y-fall+finish[1]+3*move[1])/2
    if not y-fall>upper>d[1]:return []
    mid=[q(z) for z in blend([left,upper],d[:2],.5)]
    c[:]=[x,y-fall]+blend(d[:2],mid,2)+mid
    return [(i+1,i+4,'raised italic inner shoulder')]

METHODS['raisedArch']=raised_arch


def raised_u_exit(r,p):
    """Set the straight return from the terminal to meet a short fillet.
    Keep the tip, the floor of the notch and the stem in place.
    """
    hits=[]
    for i in range(1,len(r)-3):
        a,b,c,d,e=r[i-1:i+4]
        if tuple(map(len,(a,b,c,d,e)))!=(6,2,6,6,2):continue
        if not (28<a[4]-b[0]<36 and 15<a[5]-b[1]<21 and 16<b[0]-c[4]<22):continue
        if not (7<b[1]-c[5]<11 and c[3]==c[5]==d[1] and 2<c[4]-d[4]<5):continue
        if d[2]==d[4]==e[0] and 2<d[5]-c[5]<5 and 3<e[1]-d[5]<6:hits.append(i)
    if len(hits)!=1:return []
    i=hits[0]
    a,b,c,d=r[i-1:i+3]
    x,y=end(c)
    shelf=p['shelf']*(x-d[4])
    lean=(a[5]-y)/(a[4]-x-shelf)
    meet=y+lean*(b[0]-x-shelf)
    if abs(meet-b[1])>3 or not .5<lean<.67:return []
    b[1]=meet
    a[3]=a[5]+(a[2]-a[4])*lean
    # The projected line reaches the horizontal handle. The bend
    # starts with zero curvature, ending on the foot's curvature.
    c[2]=x+shelf
    c[:2]=blend(b,c[2:4],.5)
    d[3]=y+(c[1]-y)*((x-d[0])/shelf)**2
    return [(i-1,i+3,'raised italic exit')]

METHODS['raisedUExit']=raised_u_exit

def question_spine(r,p):
    """Ease the outside elbow of the alternate question. Keep the return
    into the lower hook, the cut at the head and the existing upper pole.
    """
    hits=[]
    for i in range(2,len(r)-1):
        a,b,c=r[i-1:i+2]
        if any(len(v)!=6 for v in (a,b,c)):continue
        if not (90<b[4]-a[4]<135 and 42<b[5]-a[5]<56 and
                30<c[4]-b[4]<76 and 128<c[5]-b[5]<216 and
                0<=c[2]-c[4]<5 and 50<c[5]-c[3]<85):continue
        if not (20<b[4]-b[2]<52 and 10<b[5]-b[3]<32 and
                12<c[0]-b[4]<47 and 15<c[1]-b[5]<50):continue
        hits.append(i)
    if len(hits)!=1:return []
    i=hits[0]
    a,b,c=r[i-1:i+2]
    start,elbow,top=end(a),end(b),end(c)
    width=hypot(*sub(elbow,start))
    ratio=(hypot(*sub(top,elbow))/width)**p['balance']
    lead=add(start,unit(sub(start,a[2:4])),width*p['lead'])
    mid=add(elbow,(-1,1),width*p['inset'])
    # The unequal spans need unequal handles. Their squared length ratio
    # weights the common direction that gives equal curvature at the join.
    direction=unit(add(sub(c[2:4],mid),sub(mid,lead),ratio**2))
    reach=width*p['reach']
    u=add(mid,direction,-reach)
    v=add(mid,direction,reach*ratio)
    if not all(start[j]<lead[j]<u[j]<mid[j]<v[j]<c[j+2] for j in (0,1)):return []
    b[:]=lead+u+mid
    c[:2]=v
    return [(i,i+2,'alternate question spine')]


def raised_y_foot(r,p):
    """Round the raised italic y's foot back into its own diagonal.
    The upper edge keeps its original midpoint height in each optical cut.
    """
    hits=[]
    for i in range(2,len(r)-2):
        a,b,c,d=r[i-1:i+3]
        if any(len(v)!=6 for v in (b,c,d)):continue
        if not (11<b[4]-a[-2]<20 and 8<b[5]-a[-1]<24 and
                45<b[4]-c[4]<53 and 10<c[5]-b[5]<22 and
                2<c[4]-c[2]<7 and 7<c[5]-c[3]<16 and
                3<d[0]-c[4]<20 and 8<d[1]-c[5]<50):continue
        hits.append(i)
    if len(hits)!=1:return []
    i=hits[0]
    a,b,c,d=r[i-1:i+3]
    start=end(a)
    edge=sub(start,end(r[i-2]) if axial(a) else a[2:4])
    if edge[0]<30 or abs(edge[1])>3:return []
    target=(b[5]+3*c[1]+3*c[3]+c[5])/8
    # Cut a short portion off the start of the diagonal, leaving the
    # rest of the curve intact. This gives the inside bracket room to turn.
    t=(target+p['rise']-c[5])/(3*(d[1]-c[5]))
    if not 0<t<.45:return []
    left=blend(end(c),d[:2],t)
    middle=blend(d[:2],d[2:4],t)
    right=blend(d[2:4],end(d),t)
    back=blend(middle,right,t)
    join=blend(blend(left,middle,t),back,t)
    slope=(back[0]-join[0])/(back[1]-join[1])
    # Place a vertical tangent at the toe. Where the former pole was
    # already turning back, allow for its slight protrusion.
    x=b[4]+max(0,b[2]-b[4])/4
    f=p['roundness']
    front=add(start,edge,f*(x-start[0])/edge[0])
    k=p['return']
    y=(start[1]+target)/2
    # Match curvature across the pole and solve for the former midpoint
    # height. Three substitutions converge well inside the 1/64 unit grid.
    for _ in range(3):
        turn=add(join,(slope,1),-k*(join[1]-y))
        alpha=f*sqrt((x-turn[0])/(x-front[0]))
        y=(8*target-4*join[1]+3*(alpha*start[1]+k*join[1]))/(4+3*(alpha+k))
    turn=add(join,(slope,1),-k*(join[1]-y))
    drop=f*(y-start[1])
    rise=drop*sqrt((x-turn[0])/(x-front[0]))
    # The derivative of the top edge must stay positive through the S.
    if not (start[1]<y<join[1] and
            join[1]-y>rise+join[1]-turn[1]-sqrt(rise*(join[1]-turn[1]))):return []
    b[:]=front+[x,y-drop,x,y]
    c[:]=[x,y+rise]+turn+join
    d[:4]=back+right
    return [(i,i+3,'raised italic y foot')]


METHODS.update(questionSpine=question_spine,raisedYFoot=raised_y_foot)


def sans_g_ear(r,p):
    """Join a broad g ear to the upper bowl without moving the cut or crown."""
    hits=[]
    for i in range(1,len(r)-2):
        a=end(r[i-1]);b,c,d=r[i:i+3]
        if any(len(z)!=6 for z in (b,c,d)):continue
        if not (130<a[0]-b[4]<210 and 5<a[1]-b[5]<24):continue
        if not (45<b[4]-c[4]<86 and 5<c[5]-b[5]<12):continue
        if c[3]==c[5]==d[1] and d[0]<c[4]-70 and d[3]<c[5]-40:hits.append(i)
    if len(hits)!=1:return []
    i=hits[0];b,c,d=r[i:i+3];x,y=end(b);u,v=end(c)
    # Use the original notch depth to set a shallow descent. Preserve the
    # tangent of the far end of the ear, and match curvature at both joins.
    depth=(v-y)*p['depth']
    slope=(v-y)*p['fall']/(x-u)
    run=(x-u)*p['span']
    crown=(u-d[0])*sqrt((depth-run*slope)/(v-d[3]))
    rise=depth-(x-u-crown)*slope
    if rise<=0 or not 0<crown<x-run-u:return []
    ear=run*sqrt(((b[0]-x)*slope+b[1]-v+depth)/rise)
    if not 0<ear<b[0]-x:return []
    b[2:]=[x+ear,v-depth-ear*slope,x,v-depth]
    c[:4]=[x-run,v-depth+run*slope,u+crown,v]
    return [(i,i+2,'ear into upper bowl')]


def sans_g_loop(r,p):
    """Carry the notch below the link into the left pole of the lower loop."""
    hits=[]
    for i in range(2,len(r)-2):
        a=end(r[i-1]);b,c,d=r[i:i+3]
        if any(len(z)!=6 for z in (b,c,d)):continue
        if not (70<a[0]-b[4]<110 and 31<a[1]-b[5]<52):continue
        if not (16<b[4]-c[4]<60 and 64<b[5]-c[5]<90):continue
        if d[5]<c[5]-70 and d[1]<c[5]-60 and d[2]>c[4]+60:hits.append(i)
    if len(hits)!=1:return []
    i=hits[0];ax,ay=end(r[i-1]);b,c,d=r[i:i+3]
    x,y=end(b);u,v=end(c)
    # Measure in the direction of the exiting stem. Start the turn a little
    # earlier, keeping the point of the notch and the counter in place.
    lean=(d[0]-u)/(d[1]-v)
    shift=p['shift']*(ay-y)
    x+=shift;y-=p['drop']*shift
    height=y-v;width=x-u-lean*height
    fall=ay-y;run=ax-x-lean*fall
    if not (16<width<34 and 70<run<100 and -.01<=lean<.27):return []
    # Solve the normal accelerations at the pole and the turn in succession.
    out=p['spread']*width
    slope=p['slope']*fall/run
    pole=(v-d[1])*sqrt((width-out)/(d[2]-u-lean*(d[3]-v)))
    left=run*(1-p['carry']);top=fall*(1-p['descent'])
    if min(left*slope-top,height-pole-width*slope)<=0:return []
    approach=out*sqrt((left*slope-top)/(height-pole-width*slope))
    if approach>=left or approach*slope>=top or out*slope>=height-pole:return []
    tangent=1+lean*slope
    b[:]=[x+left+lean*top,y+top,x+approach*tangent,y+approach*slope,x,y]
    c[:4]=[x-out*tangent,y-out*slope,u+lean*pole,v+pole]
    return [(i,i+2,'link into lower loop')]


METHODS.update(sansGEar=sans_g_ear,sansGLoop=sans_g_loop)


def ligature_hook(r,p):
    # Inner turn of the last free f head. Identify its two horizontal
    # tangencies and the short handle immediately after the high point.
    hits=[]
    for i in range(1,len(r)-1):
        a,b=r[i:i+2]
        if len(a)!=6 or len(b)!=6 or a[5]!=a[3] or a[5]!=b[1] or b[3]!=b[5]:continue
        if not (45<b[4]-a[4]<60 and 40<a[5]-b[5]<60 and 8<b[0]-a[4]<18):continue
        if not (50<a[5]-a[1]<90 and 40<a[4]-a[2]<52):continue
        hits.append(i)
    if len(hits)!=1:return []
    i=hits[0]
    a,b=r[i:i+2]
    # Seat the crown a little nearer the stem. At the horizontal pole,
    # match the curvature on both sides, keeping the terminal in place.
    a[4]-=p['inset']*(b[4]-a[4])
    reach=(b[4]-a[4])*p['reach']
    a[2]=a[4]-reach*sqrt((a[5]-a[1])/(a[5]-b[3]))
    b[0]=a[4]+reach
    return [(i,i+2,'ligature hook')]

METHODS['ligatureHook']=ligature_hook


def paired_arm(r,p):
    # Under a horizontal arm, carry the stem into the bar along its two
    # natural tangents. Preserve the shorter rise in the AE drawing.
    hits=[]
    for i in range(2,len(r)-1):
        a=end(r[i-2])
        b,c,d=r[i-1:i+2]
        if p.get('upper'):
            if (axial(b) and axial(d) and len(c)==6 and b[0]==a[0]==c[0] and
                120<b[1]-a[1]<225 and 10<c[4]-b[0]<20 and 3<c[5]-b[1]<9 and
                c[3]==c[5]==d[1] and 95<d[0]-c[4]<160 and
                (c[1]>d[1] or c[4]-c[2]<2)):hits.append(i)
            continue
        if 'width' in p:
            if (axial(b) and axial(d) and len(c)==6 and b[0]==a[0] and
                95<b[1]-a[1]<220 and 0<c[4]-b[0]<6 and 12<c[5]-b[1]<36 and
                c[5]==d[1] and 76<d[0]-c[4]<132 and
                (c[2]<b[0] or (c[2]==b[0] and c[4]-b[0]<=3))):hits.append(i)
            continue
        if not (axial(b) and axial(d) and 138<b[1]-a[1]<152 and 21<b[0]-a[0]<31):continue
        if not (8<c[-2]-b[0]<13 and 3<c[-1]-b[1]<10 and c[-1]==d[1] and 94<d[0]-c[-2]<124):continue
        hits.append(i)
    if len(hits)!=1:return []
    i=hits[0]
    a=end(r[i-2]);b=r[i-1];c=end(r[i])
    if 'width' in p:
        # The upright joins have long straight stems and a short ledge.
        # Reserve some of each for the turn without moving either edge.
        reach=p['width']*(r[i+1][0]-b[0])
        c[0]=b[0]+reach
        b[1]=c[1]-p['rise']*reach
    if p.get('upper'):
        # Give the full-width upper joint enough height to turn within the bar.
        b[1]=c[1]-p['rise']*(c[0]-b[0])
    corner=blend(a,b,(c[1]-a[1])/(b[1]-a[1]))
    r[i]=blend(b,corner,p['stem'])+blend(c,corner,p['arm'])+c
    if p.get('upper'):return [(i-1,i+1,'upright stem into upper arm')]
    if 'width' in p:return [(i-1,i+2,'upright stem into middle arm')]
    return [(i,i+1,'small capital middle arm')]

METHODS['pairedArm']=paired_arm


def mono_b_counter(r,p):
    """Turn the upper counter into the horizontal shelf of the monospaced B."""
    hits=[]
    for i in range(2,len(r)-2):
        a,b,c,d=r[i-1:i+3]
        if len(a)==len(b)==6 and axial(c) and axial(d):
            if (a[2]>a[4]>b[0]>b[2]>b[4] and 90<a[5]-b[5]<110 and
                7<b[3]-b[5]<13 and 110<b[4]-c[0]<140 and
                b[5]==c[1] and c[0]==d[0] and d[1]==a[1]):hits.append(i)
    if len(hits)!=1:return []
    i=hits[0];a,b,c=r[i-1:i+2]
    # Continue the top quarter with the same signed curvature. Allow the
    # rounding into the level shelf to start earlier than the old angle.
    pole=end(a);u,v=sub(pole,a[2:4]);x,y=sub(a[:2],pole)
    if not (-10<u<-3 and -65<v<-50):return []
    reach=p['reach']
    normal=(u*y-v*x)*reach**2
    ctrl=pole[0]+((c[1]-pole[1])*u-normal)/v
    stop=b[4]-p['return']*(b[3]-b[5])
    if not (pole[0]>ctrl>stop>c[0]+90):return []
    b[:]=add(pole,(u,v),reach)+[ctrl,c[1],stop,c[1]]
    return [(i,i+1,'upper counter into shelf')]


def sans_y_fork(r,p):
    """Carry the left arm to the actual y fork, removing a short extra bevel."""
    hits=[]
    for i in range(1,len(r)-2):
        a=end(r[i-1]);b,c,d=r[i:i+3]
        if len(b)==len(d)==6 and axial(c) and (
            87<b[4]-a[0]<220 and 396<a[1]-b[5]<457 and
            5<c[0]-b[4]<15 and 14<b[5]-c[1]<24 and
            99<c[0]-d[4]<194 and 210<c[1]-d[5]<246):hits.append(i)
    if len(hits)!=1:return []
    i=hits[0];a=end(r[i-1]);b,c,d=r[i:i+3]
    # Ease the original fork towards the intersection of the two tangents.
    # Keep the inside fork, the descender controls and both terminals fixed.
    x,y=end(b);u,v=c
    if not (b[3]>y+80 and d[1]<v-60):return []
    s=(x-b[2])/(b[3]-y);z=(d[0]-u)/(v-d[1])
    if not (.1<s<.45 and -.8<z<-.35):return []
    down=p['ease']*(u-x+(v-y)*s)/(s-z)
    if not (1<down<5):return []
    tip=[u+z*down,v-down]
    t=1+(tip[1]-y)/(3*(y-b[3]))
    h=blend(a,b[:2],t)
    k=blend(h,blend(b[:2],b[2:4],t),t)
    # Avoid a shallow initial reversal when the old arm starts very straight.
    h[0]=max(h[0],a[0]+(k[0]-a[0])*(h[1]-a[1])/(k[1]-a[1]))
    # Divide the single sweep into two cubics for the existing mask indices.
    left,mid,right=blend(a,h,.5),blend(h,k,.5),blend(k,tip,.5)
    front,back=blend(left,mid,.5),blend(mid,right,.5)
    join=[q(z) for z in blend(front,back,.5)]
    front=[q(z) for z in front]
    b[:]=left+front+join
    c[:]=blend(front,join,2)+right+tip
    return [(i,i+2,'left diagonal into y fork')]


METHODS.update(monoBCounter=mono_b_counter,sansYFork=sans_y_fork)


def raised_wave(r,p):
    # Carry the top edge of the lower swash up to the acute corner
    # of the diagonal. Divide a single sweep to retain both hint slots.
    from crossings import split
    hits=[]
    for i in range(2,len(r)-1):
        prev,a,b=r[i-1:i+2]
        if len(prev)!=6 or len(a)!=6 or len(b)!=6:continue
        if not (a[3]==a[5]==b[1] and abs(a[5]-b[5])<3):continue
        if not (48<prev[4]-a[4]<70 and 23<a[4]-b[4]<34 and 14<b[5]-prev[5]<26):continue
        if not (prev[2]>prev[4]>a[0] and prev[3]<prev[5]<a[1]):continue
        hits.append(i)
    if len(hits)!=1:return []
    i=hits[0]
    prev,a,b=r[i-1:i+2]
    start,finish=end(prev),end(b)
    width=start[0]-finish[0]
    left=add(start,sub(start,prev[2:4]),width*p['lead']/(prev[2]-start[0]))
    right=add(finish,(1,p['slope']),width*p['reach'])
    parts=split([start,left,right,finish],(start[0]-a[4])/width)
    r[i:i+2]=[[v for xy in arc[1:] for v in xy] for arc in parts]
    return [(i,i+2,'lower swash to diagonal')]

METHODS['raisedWave']=raised_wave


def partial_eye(r,p):
    """Carry the upright partial's inner crown into the right side of its eye."""
    hits=[]
    for i in range(2,len(r)-2):
        a,b,c,d=r[i-1:i+3]
        if any(len(z)!=6 for z in (a,b,c,d)):continue
        if (a[3]==a[5]==b[1] and c[2]==c[4]==d[0] and
            59<b[4]-a[4]<73 and 34<a[5]-b[5]<44 and
            18<c[4]-b[4]<26 and 114<b[5]-c[5]<130 and
            20<b[3]-b[5]<32 and 24<b[5]-c[1]<36):hits.append(i)
    if len(hits)!=1:return []
    i=hits[0];b,c=r[i:i+2]
    x,y=end(b);drop=b[3]-y
    # Measure the two old directions at the same height. Retreat into the
    # point only as far as their separation requires. Keep both poles.
    spread=x-b[2]-(c[0]-x)*drop/(y-c[1])
    if not (7<spread<14 and b[1]>c[3]+95):return []
    x=q(x-p['retreat']*spread)
    # Equal tangent arms parallel to the chord between the two fixed
    # controls also give equal signed curvature through this join.
    run=q(drop*(c[4]-b[0])/(b[1]-c[3]))
    if not (b[0]<x-run<x<x+run<c[4]):return []
    b[2]=x-run;b[4]=x
    c[:2]=[x+run,y-drop]
    return [(i,i+2,'upper-right partial counter')]


METHODS['partialEye']=partial_eye


def math_inner_turn(r,p):
    """Join the inside edges of two rails across a short cut.

    The extended accents and brackets continue the turn of h4 and v1.
    A crossed turnstile has a vertical edge at one end, like its facing
    fillet. Intersect the existing directions, keeping both endpoints and
    the two long edges. A full sharp vertex has no intervening span.
    """
    hits=[]
    for i in range(2,len(r)):
        left,b=r[i-1:i+1]
        right=r[(i+1)%len(r)]  # Last arm can be the implicit close.
        if not all(map(axial,(left,b,right))):continue
        a=end(left)
        u,v=sub(a,end(r[i-2])),sub(b,right)
        w=sub(b,a)
        if not 18<hypot(*w)<21:continue
        if p['locus']=='angle':
            if w[0]*w[1] or min(hypot(*u),hypot(*v))<580:continue
            role='inside of extended angle'
        else:
            if u[0] or not 36<abs(u[1])<600 or abs(w[0])!=3 or abs(w[1])!=19:continue
            if u[1]*w[1]<=0 or v[1]*w[1]>=0 or not .25<abs(v[0]/v[1])<.46:continue
            role='turnstile stem to slash'
        det=u[0]*v[1]-u[1]*v[0]
        if not det:continue
        s=(w[0]*v[1]-w[1]*v[0])/det
        t=(w[0]*u[1]-w[1]*u[0])/det
        if 6<s*hypot(*u)<14 and 6<t*hypot(*v)<14:
            hits.append((i,add(a,u,s),role))
    if len(hits)!=1:return []
    i,corner,role=hits[0]
    a,b=end(r[i-1]),r[i]
    r[i]=blend(a,corner,p['reach'])+blend(b,corner,p['reach'])+b
    return [(i,i+1,role)]

METHODS['mathInnerTurn']=math_inner_turn


def cut_curves(left,right,inset,outset):
    from crossings import split
    a=inset/(3*hypot(*sub(left[3],left[2])))
    b=outset/(3*hypot(*sub(right[1],right[0])))
    if not (0<=a<1 and 0<=b<1):return
    l=split(left,1-a)[0] if a else left
    r=split(right,b)[1] if b else right
    return l,r


def script_link_arcs(left,right,inset,outset):
    """Join two script sweeps through one additional cubic.

    The cutbacks are distances along the endpoint derivatives. Uncut
    portions follow the original strokes exactly. Keep the central span
    tangent and match its signed curvature at both ends.
    """
    def wedge(a,b):return a[0]*b[1]-a[1]*b[0]
    result=cut_curves(left,right,inset,outset)
    if not result:return
    l,r=result
    u,v=sub(l[3],l[2]),sub(r[1],r[0])
    delta=sub(r[0],l[3])
    det=wedge(u,v)
    if abs(det)<1e-6:return
    s,t=wedge(delta,v)/det,wedge(u,delta)/det
    if min(s,t)<=0:return
    # x and y are the fractions of each tangent up to the intersection.
    # Endpoint curvature imposes x + B*y² = 1 and y + A*x² = 1.
    A=s*s*wedge(sub(l[2],l[1]),u)/(t*det)
    B=t*t*wedge(v,sub(r[2],r[1]))/(s*det)
    x=y=.7
    for _ in range(8):
        m,n=x+B*y*y-1,y+A*x*x-1
        if max(abs(m),abs(n))<1e-9:break
        d=1-4*A*B*x*y
        if abs(d)<1e-6:return
        x,y=x-(m-2*B*y*n)/d,y-(n-2*A*x*m)/d
    else:return
    if not (.15<x<1.25 and .15<y<1.25):return
    return l,[l[3],add(l[3],u,s*x),add(r[0],v,-t*y),r[0]],r


def script_loop_link(r,p):
    """Carry the loop of an alternate script minim into its shoulder.
    On u, both sides of the returning loop need independent cutbacks.
    At a crown preserve the level tangent and the height of the head.
    """
    hits=[]
    for i in range(2,len(r)-1):
        a,b,c=r[i-1:i+2]
        if len(a)!=6 or len(c)!=6:continue
        x,y=end(a)
        dx,dy=sub(end(b),(x,y))
        role=p['role']
        if role=='round head':
            if not (len(b)==6 and -34<dx<-25 and 27<dy<38 and
                    x==b[0] and b[3]==b[5]==c[1] and
                    115<y-a[3]<140 and 17<x-a[2]<28 and c[5]<y-74):continue
        elif not axial(b):continue
        elif role=='flat head':
            if not (-13<dx<-7 and -3<dy<0 and a[3]==y and
                    a[0]>x+18 and 42<b[0]-c[0]<71 and c[5]<y-110):continue
        elif role=='rising loop':
            if not (5<dx<10 and 16<dy<21 and 110<y-a[3]<155
                    and 22<c[0]-b[0]<30 and 43<c[1]-b[1]<74):continue
        elif role=='loop exit':
            if not (5<dx<10 and 16<dy<21 and 14<y-a[3]<22 and
                    35<c[0]-b[0]<48 and 59<c[1]-b[1]<77):continue
        elif role=='loop entry':
            if not (-10<dx<-5 and -21<dy<-16 and 175<a[3]-y<215 and
                    34<b[0]-c[0]<52 and 55<b[1]-c[1]<79):continue
        else:return []
        hits.append((i,dy if role=='round head' else hypot(dx,dy)))
    if len(hits)!=1:return []
    i,span=hits[0]
    a,b,c=r[i-1:i+2]
    head=end(b)
    if role=='round head':
        # A small move toward the stem gives the leading arc room to
        # continue around the shoulder, without lowering the crown.
        head[0]+=p['seat']*(a[4]-head[0])
    arcs=script_link_arcs([end(r[i-2]),a[:2],a[2:4],end(a)],
                          [head,c[:2],c[2:4],end(c)],
                          p['inset']*span,p['outset']*span)
    if not arcs:return []
    r[i-1:i+2]=[[v for pt in arc[1:] for v in pt] for arc in arcs]
    return [(i-1,i+2,'alternate script '+role)]


METHODS['scriptLoopLink']=script_loop_link


def script_facet(r,p):
    """Find the small flat between two uninterrupted script strokes.
    U, W and the round terminals keep the pole on its stem or tip.
    The left side of Z and d starts to turn within the descending stroke.
    """
    hits=[]
    for i in range(2,len(r)-1):
        a,b,c=r[i-1:i+2]
        if (len(a),len(b),len(c))!=(6,2,6):continue
        start=end(a)
        u,v=sub(start,a[2:4]),sub(c[:2],b)
        dx,dy=sub(b,start)
        before,after=hypot(*u),hypot(*v)
        arm=0;tail=0
        if p['locus']=='cup':
            if not (u[0]==0 and u[1]>20 and 1<dx<4 and 14<dy<29
                    and v[1]>65 and 0<v[0]<.20*v[1]):continue
            if dy>20:
                role='stem into deep left bowl'
                tail=p['left']
            else:role='stem into right bowl'
        elif p['locus']=='foot':
            if not (-4<dx<0 and -19<dy<-14 and v[0]==0 and -25<v[1]<-15
                    and u[1]<-150 and .20<u[0]/u[1]<.28):continue
            arm=p['start'];role='fall into right foot'
        elif p['locus']=='terminal':
            pole=end(r[i-2])
            if not (0<dx<2 and -6<dy<-3 and pole[1]==a[1] and
                    10<start[0]-pole[0]<15 and 7<pole[1]-start[1]<12 and
                    3<u[0]<6 and -17<v[1]<-11 and c[3]==c[5] and
                    34<c[4]-b[0]<45):continue
            arm=p['start'];tail=p['end'];role='upper terminal of script N'
        elif p['locus']=='tip':
            if not (10<hypot(dx,dy)<18 and -6<dx<-2):continue
            if (u[0]==0 and 10<u[1]<16 and 8<dy<13 and v[1]>20 and v[0]<-12
                and a[0]<start[0]-8):role='end of the upper bow'
            elif (v[0]==0 and -12<v[1]<-5 and -19<dy<-13 and u[0]<-20
                  and u[1]<-40 and c[3]==c[5]):role='end of the right hook'
            else:continue
        else:
            if not (u[0]<0 and u[1]<0 and v[0]<0 and v[1]<0 and
                    before>100 and after>70 and 18<hypot(dx,dy)<22):continue
            if (-19<dx<-15 and -13<dy<-8 and c[2]==c[4]):
                arm=p['diagonal'];role='diagonal into swash'
            elif (-7<dx<-3 and -22<dy<-17 and c[3]==c[5]):
                arm=p['ascender'];role='ascender into bowl'
            else:continue
        left=[end(r[i-2]),a[:2],a[2:4],start]
        right=[b,c[:2],c[2:4],end(c)]
        arcs=script_link_arcs(left,right,arm,tail)
        if arcs is None:return []
        hits.append((i,arcs,role))
    if len(hits)!=(2 if p['locus']=='cup' else 1):return []
    changes=[]
    for i,arcs,role in hits:
        r[i-1:i+2]=[list(z[1])+list(z[2])+list(z[3]) for z in arcs]
        changes.append((i-1,i+2,role))
    return changes

METHODS['scriptFacet']=script_facet


def diagonal_elbow(r,p):
    """Bend a stem or diagonal into a second straight. The two original
    lines determine the cut. Trim them back before turning the corner."""
    hits=[]
    for i in range(2,len(r)-1):
        a=end(r[i-2]);b,c,d=r[i-1:i+2]
        if not (axial(b) and len(c)==6 and axial(d)):continue
        if p['role']=='left crossing':
            if not (36<b[0]-a[0]<57 and 35<a[1]-b[1]<51 and
                    2<c[4]-b[0]<21 and 9<b[1]-c[5]<22 and 42<c[4]-d[0]<66 and 31<c[5]-d[1]<47):continue
        elif p['role']=='leg into stem':
            if not (0<b[0]-a[0]<4 and 66<b[1]-a[1]<84 and
                    0<c[4]-b[0]<5 and 9<c[5]-b[1]<16 and 110<d[0]-c[4]<130 and 100<c[5]-d[1]<125):continue
        else:return []
        hits.append(i)
    if len(hits)!=1:return []
    i=hits[0]
    a=end(r[i-2]);b,c,d=r[i-1:i+2]
    t,u=unit(sub(b,a)),unit(sub(d,end(c)))
    x,y=sub(end(c),b)
    corner=add(b,t,(x*u[1]-y*u[0])/(t[0]*u[1]-t[1]*u[0]))
    trim=p['trim']
    b[:]=add(corner,t,-trim)
    out=add(corner,u,trim)
    c[:]=blend(b,corner,p['reach'])+blend(out,corner,p['reach'])+out
    return [(i-1,i+2,p['role'])]


def slashed_bowl(r,p):
    """Retain the bar edge and bowl. Fit the little relief between their
    tangent lines, keeping both controls inside the tangent intersection."""
    hits=[]
    for i in range(2,len(r)):
        a,b=r[i-1:i+1];c=r[(i+1)%len(r)]
        if len(a)!=6 or len(b)!=6 or not axial(c):continue
        if not (a[2]>a[4]+28 and a[3]<a[5]-20 and c[0]>b[4]+35 and c[1]>b[5]+45):continue
        if p['role']=='narrow cut':
            if b[4]!=a[4] or not 4<b[5]-a[5]<7:continue
        elif p['role']=='counter return':
            if not (0<b[4]-a[4]<3 and 18<b[5]-a[5]<28 and c[0]>b[4]+300):continue
        else:return []
        hits.append(i)
    if len(hits)!=1:return []
    i=hits[0];a,b=r[i-1:i+1];c=r[(i+1)%len(r)]
    t,u=unit(sub(end(a),a[2:4])),unit(sub(c,end(b)))
    x,y=sub(end(b),end(a))
    corner=add(end(a),t,(x*u[1]-y*u[0])/(t[0]*u[1]-t[1]*u[0]))
    if corner[0]>=a[4] or not a[5]<corner[1]<b[5]:return []
    b[:4]=blend(end(a),corner,p['entry'])+blend(end(b),corner,p['exit'])
    return [(i,i+1,'slash '+p['role'])]


def short_return(r,p):
    """The inside of the leg turns back on itself below the diagonal.
    Keep both vertical poles. Match their curvatures to the short return
    and control its slope through the middle, even in the reduced letters."""
    hits=[]
    for i in range(3,len(r)-1):
        a,b,c,d=r[i-2:i+2]
        if not (axial(a) and len(b)==len(c)==len(d)==6):continue
        if not (b[2]==b[4]==c[0] and c[2]==c[4]==d[0] and 17<b[4]-c[4]<46):continue
        if not (14<b[5]-c[5]<34 and 5<b[4]-a[0]<20 and 6<a[1]-b[5]<28):continue
        if not (6<d[4]-c[4]<20 and 9<c[5]-d[5]<29 and abs(d[3]-d[5])<1):continue
        hits.append(i)
    if len(hits)!=1:return []
    i=hits[0];a,b,c,d=r[i-2:i+2]
    x,y=end(b);u,v=end(c)
    width=x-u; rise=y-v
    drop=rise*p['drop'];lift=rise*p['lift']
    slope=unit(sub(a,end(r[i-3])))
    if slope[0]<=0:return []
    room=a[1]-y+(x-a[0])*slope[1]/slope[0]
    if room<=0:return []
    reach=max((x-a[0])*p['carry'],x-a[0]-width*(.96*room/drop)**2)
    lead=add(a,slope,reach/slope[0])
    turn=drop*sqrt((x-lead[0])/width)
    out=u+(d[4]-u)*p['foot']
    pole=lift*sqrt((out-u)/width)
    nextline=r[i+2] if i+2<len(r) else r[1]
    if not axial(nextline) or nextline[0]-d[4]<40:return []
    bottom=d[5]-(d[4]-out)*(nextline[1]-d[5])/(nextline[0]-d[4])
    if lead[1]<y+turn or v-pole<=bottom:return []
    b[:4]=lead+[x,y+turn]
    c[:4]=[x,y-drop,u,v+lift]
    d[:4]=[u,v-pole,out,bottom]
    return [(i-1,i+2,'return under diagonal')]


def punctuation_tail(r,p):
    """The opening cubic completes the shallow ledge at the seam.
    Retain the bulb, stem hint and the tangent into the lower arc."""
    a=r[0];b,c=r[1:3];d=r[-1]
    if not (len(b)==len(c)==len(d)==6 and b[2]==b[4]==c[0] and
            5<b[4]-a[0]<9 and 0<a[1]-b[5]<2 and 11<a[0]-d[4]<13
            and 0<a[1]-d[5]<2 and 21<d[4]-d[2]<42):return []
    width=b[4]-a[0];slope=(a[1]-d[5])/(a[0]-d[4])
    d[3]=d[5]-(d[4]-d[2])*slope
    corner=[b[4],a[1]+width*slope]
    b[5]=corner[1]-width*p['depth']
    b[:4]=blend(a,corner,p['lead'])+blend(end(b),corner,p['turn'])
    # On the round tip the rising tail used to begin with a distinct
    # kink. Carry that angle onto the end of the preceding curve.
    hits=[]
    for i in range(2,len(r)-1):
        a,b=r[i:i+2]
        if (len(a)==len(b)==6 and a[3]==a[5] and 8<a[4]-a[2]<14
                and 61<b[0]-a[4]<74 and 15<b[1]-a[5]<27):hits.append(i)
    if len(hits)!=1:return []
    i=hits[0];a,b=r[i:i+2]
    a[5]+=(a[4]-a[2])*p['lift']
    a[3]=a[5]-(a[4]-a[2])*(b[1]-a[5])/(b[0]-a[4])
    return [(len(r)-1,len(r),'bulb to ledge'),(1,2,'ledge to tail'),(i,i+1,'round tip')]


def original_blade(p):
    """Return the native optical slot and its placement for both clients."""
    from sources import contour,layers,load
    face,g=p['donor'].split('/')
    _,_,paths,glyphs,_=layers(face)
    originals=[]
    for k,x,y in load(glyphs)[g][2]:
        if not k.startswith('opt/'):continue
        src=paths+'#'+k[4:]
        rows=contour(src,False)[0]
        if sum(axial(a) for a in rows)>=5:originals.append((src,glyphs+'#'+g,x,y))
    if len(originals)!=1:raise ValueError('Expected a single slashed bowl')
    return originals[0]


def slash_caps(r,p):
    """Project the two ends of the native blade onto the active bowl."""
    from sources import contour,placements
    face,g=p['donor'].split('/')
    src,record,x,y=original_blade(p)
    z=contour(src,False)[0]
    active=[(x,y) for k,x,y,_,_ in placements(face,g)[1] if contour(k,False)[0]==r]
    if len(active)!=1:return []
    ox,oy=active[0]
    cuts={}
    for i in range(1,len(z)-1):
        a,b,c=z[i-1:i+2]
        if not (axial(a) and len(b)==6 and axial(c) and 20<abs(a[0]-b[4])<45):continue
        t=unit(sub(a,end(z[i-2])))
        w=abs(t[0]*(b[5]-a[1])-t[1]*(b[4]-a[0]))
        if not 22<w<44:return []
        cuts[a[0]>b[4]]=(add(a,(x-ox,y-oy)),add(end(b),(x-ox,y-oy)),
                        hypot(*sub(b[:2],a))/w,hypot(*sub(b[2:4],end(b)))/w)
    if len(cuts)!=2:return []
    spans=[]
    for i in range(2,len(r)-1):
        a=end(r[i-2]);b,c,d=r[i-1:i+2]
        if not (axial(b) and axial(c) and axial(d) and 30<hypot(*sub(c,b))<42):continue
        u=unit(sub(b,a));v=unit(sub(d,c))
        if u[0]*u[1]<.45 or hypot(*add(u,v))>.01:return []
        head=b[0]>c[0]
        if head not in cuts:return []
        start,finish,h,k=cuts.pop(head)
        def project(pt,origin,t):
            dx,dy=sub(pt,origin)
            return add(origin,t,dx*t[0]+dy*t[1])
        left=project(start,b,u);right=project(finish,c,v)
        if max(hypot(*sub(left,b)),hypot(*sub(right,c)))>27:return []
        w=abs(u[0]*(right[1]-left[1])-u[1]*(right[0]-left[0]))
        b[:]=left
        r[i]=add(left,u,h*w)+add(right,v,-k*w)+right
        spans.append((i-1,i+1,'slash head' if head else 'slash foot'))
    return spans if not cuts else []


METHODS.update(diagonalElbow=diagonal_elbow,slashedBowl=slashed_bowl,shortReturn=short_return,
               punctuationTail=punctuation_tail,slashCaps=slash_caps)


def script_pole(r,p):
    """Ease a straight stub into the adjacent curved return.

    The small release at some tips goes along the pole tangent, leaving
    its extremal coordinate and opposite edge unchanged. A crest crossing
    the start of a closed loop keeps the same CFF start and mask indices.
    """
    if end(r[-1])!=r[0]:return []
    hits=[]
    for i in range(1,len(r)):
        j=i-1 if i>1 else len(r)-1
        k=i+1 if i<len(r)-1 else 1
        a,b,c=r[j],r[i],r[k]
        if tuple(map(len,(a,b,c)))!=(6,2,6):continue
        x,y=sub(b,end(a))
        ux,uy=sub(end(a),a[2:4])
        vx,vy=sub(c[:2],b)
        if ux==0 and uy<0 and -6<x<=0 and -27<y<-3 and vx<-10 and vy<-65:
            role='stem entry'
        elif ux<-15 and uy<-95 and -7<x<-3 and -22<y<-18 and vx==0 and -18<vy<-13:
            role='stroke to foot'
        elif ux==0 and uy>10 and 1<x<4 and 11<y<15 and 0<vx<6 and 20<vy<32:
            role='loop entry'
        elif ux==0 and uy<-55 and 1<x<5 and -30<y<-20 and 0<vx<5 and -30<vy<-18:
            role='outer spine'
        elif ux<-25 and 4<uy<12 and -17<x<-11 and 1<y<6 and vx<-16 and vy==0:
            role='lower swash'
        elif ux<0 and -40<uy<-32 and -5<x<-1 and -40<y<-30 and -3<vx<0 and vy<-48:
            role='inside downstroke'
        elif -4<ux<0 and uy>100 and -4<x<0 and 25<y<33 and -3<vx<0 and 6<vy<12:
            role='right edge below arm'
        elif i==1 and -12<ux<-5 and -3<uy<0 and -21<x<-13 and -4<y<0 and vx<-38 and vy==0:
            role='loop floor'
        elif 3<ux<7 and uy==0 and 1<x<5 and 0<y<3 and vx>35 and vy>15:
            role='upper nib'
        elif ux>15 and uy>70 and 0<x<3 and 2<y<6 and vx==0 and 5<vy<10:
            role='upward tip'
        elif k==1 and ux<-70 and 0<uy<3 and -23<x<-17 and 0<y<4 and vx<0 and vy==0:
            role='reversing entry'
        else:continue
        if role not in p['turns']:continue
        inset,outset,release=p['turns'][role]
        left=[end(r[j-1]),a[:2],a[2:4],end(a)]
        tip=add(b,unit((vx,vy)),release)
        right=[tip,c[:2],c[2:4],end(c)]
        if role=='reversing entry':
            # Here the endpoint directions almost coincide. The tangents
            # intersect outside the stroke. Both ends stay on their poles,
            # and the handles follow the unequal speeds of the two turns.
            w=hypot(x,y)
            arc=[end(a),add(end(a),unit((ux,uy)),inset*w),add(tip,unit((vx,vy)),-outset*w),tip]
            arcs=(left,arc,right)
        else:arcs=script_link_arcs(left,right,inset,outset)
        if arcs is None:return []
        hits.append((j,i,k,arcs,role))
    if len(hits)!=len(p['turns']) or {x[-1] for x in hits}!=set(p['turns']):return []
    changes=[]
    for j,i,k,arcs,role in hits:
        for index,z in zip((j,i,k),arcs):
            r[index]=list(z[1])+list(z[2])+list(z[3])
        if i==1 or k==1:r[0]=end(r[-1])
        if i==1:changes.extend([(j,j+1,role),(0,k+1,role)])
        elif k==1:changes.extend([(j,i+1,role),(0,k+1,role)])
        else:changes.append((j,k+1,role))
    return changes

METHODS['scriptPole']=script_pole


def rising_join(r,p):
    """Equal handles and a tangent parallel to the two distant controls
    give equal curvature either side of a rising join. The calligraphic
    U needs room in the long stem, the nabla a narrower lower shoulder.
    """
    hits=[]
    for i in range(2,len(r)-2):
        a,b,c,d=r[i-1:i+3]
        if not (len(b)==len(c)==6):continue
        x,y=end(b)
        if p['locus']=='stem':
            if not (b[0]==a[-2] and 120<b[1]-a[-1]<134 and b[2]==x and
                    15<y-b[3]<20 and c[2]==c[4] and 29<c[4]-x<38 and
                    17<c[1]-y<24 and 80<c[5]-y<105):continue
            b[1]-=p['lift']*(b[1]-a[-1])
            x+=p['seat']*(c[4]-x)
            role='rising stem of calligraphic U'
        else:
            if not (axial(d) and 225<d[0]-c[4]<255 and 515<d[1]-c[5]<540
                    and 17<x-a[-2]<25 and 20<y-a[-1]<32 and
                    9<c[4]-x<18 and 37<c[5]-y<49 and 7<c[1]-y<11 and 6<x-b[2]<10):continue
            c[2]=c[4]+(d[0]-c[4])*(c[3]-c[5])/(d[1]-c[5])
            x-=p['seat']*(x-a[-2])
            role='nabla lower shoulder'
        x=q(x)
        v=q((c[1]-y)*p['reach'])
        u=q(v*(c[2]-b[0])/(c[3]-b[1]))
        if not (.30<u/v<.42 and b[0]<x-u<x+u<c[2] and b[1]<y-v<y+v<c[3]):return []
        b[2:]=[x-u,y-v,x,y]
        c[:2]=[x+u,y+v]
        hits.append((i,i+2,role))
    return hits if len(hits)==1 else []


def nabla_turn(r,p):
    """Resolve both ends of the right diagonal. Preserve the bent nib,
    shoulder, widest point and both long straight slopes. The inner tip
    takes its tangent and curvature from the returning flank.
    """
    hits=[]
    for i in range(2,len(r)-1):
        a,b,c=r[i-1:i+2]
        if not axial(b):continue
        dx,dy=sub(b,end(a))
        if p['locus']=='foot':
            if not (len(a)==6 and axial(c) and 7<dx<14 and 26<dy<39 and
                    230<c[0]-b[0]<270 and 520<c[1]-b[1]<550 and
                    8<a[5]-a[3]<25 and 2<a[4]-a[2]<9):continue
            # First control at the tangent intersection, last controls
            # collinear with the diagonal. Arrive with zero curvature.
            u=(a[4]-a[2])/(a[5]-a[3])
            v=(c[0]-b[0])/(c[1]-b[1])
            if not (.27<u<.38 and .44<v<.50):return []
            t=(dy*v-dx)/(v-u)
            if not (.9*dy<t<1.1*dy):return []
            elbow=add(end(a),(u,1),t)
            exit=add(b,(v,1),dy*p['reach'])
            r[i]=elbow+blend(elbow,exit,.5)+exit
            hits.append((i,i+1,'nabla foot to diagonal'))
        elif p['locus']=='cap':
            if not (axial(a) and len(c)==6 and 2<dx<5 and 10<dy<16
                    and 220<a[0]-r[i-2][-2]<265 and 475<a[1]-r[i-2][-1]<540
                    and c[0]==b[0] and c[3]==c[5] and 14<b[0]-c[4]<22):continue
            c[2]=b[0]+p['pull']*(c[4]-b[0])
            left=end(r[i-2])
            arcs=script_link_arcs([left,blend(left,a,1/3),blend(left,a,2/3),a],
                                  [b,c[:2],c[2:4],end(c)],0,0)
            if not arcs:return []
            r[i]=arcs[1][1]+arcs[1][2]+b
            hits.append((i,i+2,'nabla diagonal to upper corner'))
        else:
            if not (axial(a) and len(c)==6 and -13<dx<-6 and -21<dy<-14
                    and 175<r[i-2][-2]-a[0]<201 and 415<r[i-2][-1]-a[1]<450
                    and c[1]==b[1] and 15<c[5]-b[1]<20 and i+2<len(r)
                    and axial(r[i+2]) and 400<r[i+2][1]-c[5]<430):continue
            d=r[i+2]
            c[2]=c[4]+(d[0]-c[4])*(c[3]-c[5])/(d[1]-c[5])
            run=(r[i-2][-2]-a[0])/(r[i-2][-1]-a[1])
            r[i]=[a[0]+run*(c[3]-a[1]),c[3],2*b[0]-c[0],b[1]]+b
            hits.append((i,i+2,'nabla inside tip'))
    return hits if len(hits)==1 else []


def hand_turn(r,p):
    """Keep the flex of a finger or wrist, including the small depression
    between phalanges. Paired flats turn through a shared curvature at
    the knuckle. A single facet softens into one inflected cubic.
    """
    hits=[]
    for i in range(2,len(r)-1):
        a,b,c=r[i-1:i+2]
        if len(a)!=6 or not axial(b):continue
        paired=p['locus']=='knuckle'
        j=i+2 if paired else i+1
        if j>=len(r) or len(r[j])!=6:continue
        x,y=sub(b,end(a))
        if paired:
            if not axial(c):continue
            u,v=sub(c,b)
            if not (22<hypot(x,y)<27 and 22<hypot(u,v)<27 and
                    -.38<(x*v-y*u)/(hypot(x,y)*hypot(u,v))<-.32 and
                    12<hypot(*sub(end(a),a[2:4]))<39):continue
        elif p['locus']=='joint':
            if not (2<x<5 and 5<y<10 and 3<a[2]-a[4]<8 and 30<a[5]-a[3]<37
                    and 12<c[1]-b[1]<18 and 40<c[5]-b[1]<48):continue
        else:
            if not (22<y<29 and ((41<x<48 and 21<a[4]-a[2]<27 and 4<c[1]-b[1]<8)
                    or (10<x<15 and 35<a[5]-a[3]<42 and 13<c[1]-b[1]<18))):continue
        c=r[j]
        left=[end(r[i-2]),a[:2],a[2:4],end(a)]
        right=[end(r[j-1]),c[:2],c[2:4],end(c)]
        result=cut_curves(left,right,p['inset'],p['outset'])
        if not result:return []
        l,h=result
        if paired and axial(r[i-2]):
            # On the wrist take the direction from the straight cuff.
            dx,dy=sub(r[i-2],end(r[i-3]))
            if not (-5<dx<-1 and 25<dy<35):return []
            l=[l[0],[l[0][0]+(l[1][1]-l[0][1])*dx/dy,l[1][1]],l[2],l[3]]
        A,B=l[3],h[0]
        U,V=unit(sub(A,l[2])),unit(sub(h[1],B))
        if paired:
            mid=blend(b,blend(left[3],right[0],.5),p['ease'])
            P=add(A,U,hypot(*sub(mid,A))*p['pull'])
            Q=add(B,V,-hypot(*sub(mid,B))*p['pull'])
            W=unit(sub(Q,P))
            t=hypot(*sub(B,A))*.5*p['turn']
            arcs=[l,[A,P,add(mid,W,-t),mid],[mid,add(mid,W,t),Q,B],h]
        else:
            length=hypot(*sub(B,A))
            arcs=[l,[A,add(A,U,length*p['pull']),add(B,V,-length*p['turn']),B],h]
        hits.append((i-1,j+1,arcs))
    if len(hits)!=1:return []
    i,j,arcs=hits[0]
    r[i:j]=[[v for pt in arc[1:] for v in pt] for arc in arcs]
    return [(i,j,'hand '+p['locus'])]


METHODS.update(risingJoin=rising_join,nablaTurn=nabla_turn,handTurn=hand_turn)


def mono_stem_bowl(r,p):
    """Round the lower entrance to a monospaced counter, in either hand."""
    hits=[]
    if end(r[-1])!=r[0]:return []
    for i in range(1,len(r)):
        a,b,c=r[i-1 if i>1 else -1],r[i],r[i+1 if i+1<len(r) else 1]
        if not (len(a)==len(c)==6 and axial(b) and abs(a[-2]-b[0])<=2):continue
        up=b[1]>a[-1]
        if up:low,high,handle,other=end(a),b,a[2:4],c[:2]
        else:low,high,handle,other=b,end(a),c[:2],a[2:4]
        if (55<high[1]-low[1]<101 and 60<low[1]-handle[1]<80 and
            15<(1 if up else -1)*(handle[0]-low[0])<21 and
            32<other[1]-high[1]<65 and abs(other[0]-high[0])<=2):
            hits.append((i,up,low,high,handle,other))
    if len(hits)!=1:return []
    i,up,low,high,handle,other=hits[0]
    # Move a short distance back onto the incoming tangent. The previous
    # corner becomes a control. Retain the far end of the nearly vertical.
    a=blend(low,handle,p['inset'] if up else p['right'])
    b=add(high,sub(high,other),p['fall']*(high[1]-low[1])/(other[1]-high[1]))
    if up:
        j=i-1 if i>1 else len(r)-1
        r[j][-2:]=a
        if i==1:r[0]=a
        r[i]=low+b+high
        return [(j,j+1,'lower counter'),(i,i+1,'stem return')]
    r[i]=b+low+a
    spans=[(i,i+2,'stem return and lower counter')]
    # In q the lower turn continues into a small facet. Follow both
    # tangents even where the two drawing directions differ slightly.
    if i+3>=len(r) or not axial(r[i+2]) or len(r[i+3])!=6:return []
    u,c,v=r[i+1:i+4];x=end(u)
    if not (12<x[0]-c[0]<20 and 5<c[1]-x[1]<10):return []
    # Center the chord between the projected directions. One fixed
    # endpoint keeps the lower counter width and avoids a reverse turn.
    if not (80<u[2]-x[0]<100 and 30<c[0]-v[0]<55):return []
    step=(x[0]-c[0])/3
    slope=(v[1]-c[1])/(c[0]-v[0])
    if abs(slope-(x[1]-u[3])/(u[2]-x[0]))<.01:return spans
    q1=1.5*step/(u[2]-x[0])
    u[-1]=x[1]=(c[1]+q1*u[3]-1.5*step*slope)/(1+q1)
    r[i+2]=add(x,sub(x,u[2:4]),step/(u[2]-x[0]))+add(c,sub(c,v[:2]),step/(c[0]-v[0]))+c
    return spans+[(i+2,i+3,'short return into side')]
METHODS['monoStemBowl']=mono_stem_bowl


def ae_foot(r,p):
    """Give the foot of the vertical the same cut as the left foot on AE."""
    floor=min(a[-1] for a in r)
    # The left side of the existing A landing points down to the baseline.
    tips=[(end(a),b) for a,b in zip(r,r[1:]) if axial(b) and 35<a[-1]-b[1]<55
          and 2<=a[-2]-b[0]<=6 and abs(b[1]-floor)<=2]
    hits=[]
    for i in range(2,len(r)-3):
        a,b,c,d,e=r[i-1:i+4]
        if (axial(a) and len(b)==len(d)==6 and axial(c) and axial(e) and
            90<a[0]-b[4]<150 and 40<a[1]-b[5]<86 and b[4]==c[0] and
            8<b[5]-c[1]<15 and 12<d[4]-c[0]<31 and d[5]==e[1]==floor and
            e[0]-d[4]>400 and r[i-2][-1]-a[1]>90):hits.append(i)
    if len(hits)!=1 or len(tips)!=1:return []
    i=hits[0];a,b,c,d=r[i-1:i+3]
    cut=sub(*tips[0])
    toe=[c[0],d[5]]
    lead=add(toe,cut)
    if a[1]-lead[1]<18:return []
    # Follow the stem at the top of a short bracket, leaving the same
    # proportion of level projection as on the Regular companion.
    shoulder=[lead[0]+p['flat']*(a[0]-lead[0]),lead[1]]
    rise=a[1]-lead[1]
    incoming=unit(sub(a,end(r[i-2])))
    r[i]=add(a,incoming,p['stem']*rise)+blend(shoulder,[a[0],lead[1]],p['arm'])+shoulder
    r[i+1]=lead
    r[i+2]=toe
    return [(i,i+3,'vertical stem and projecting foot')]
METHODS['aeFoot']=ae_foot


def sans_cap_flare(r,p):
    """Use the living sans I flare on the right flank of its sloped mate."""
    from sources import placements,contour
    face,g=p['donor'].split('/')
    sources=placements(face,g)[1]
    if len(sources)!=1:return []
    z=contour(sources[0][0])[0]
    def find(rows,donor):
        hits=[]
        for i in range(2,len(rows)-1):
            a=end(rows[i-2]);b,c,d=rows[i-1:i+2]
            if (axial(b) and axial(c)!=donor and axial(d) and
                220<b[1]-a[1]<340 and .21<(b[0]-a[0])/(b[1]-a[1])<.24
                and 50<c[-2]-b[0]<65 and 190<c[-1]-b[1]<210 and d[1]<=c[-1]+4):
                hits.append(i)
        return hits
    live,reference=find(r,False),find(z,True)
    if len(live)!=1 or len(reference)!=1:return []
    i,j=live[0],reference[0]
    a=end(r[i-2]);b,c=r[i-1:i+1]
    u,v=z[j-1:j+1]
    if v[5]-u[1]!=c[1]-b[1] or abs(v[4]-u[0]-c[0]+b[0])>3:return []
    # Keep the I's take-off height and end vector. Its first control
    # lies on J's continuing stem, which has a slightly different lean.
    h=(v[1]-u[1])/(b[1]-a[1])
    r[i]=add(b,sub(b,a),h)+add(c,sub(v[2:4],end(v)))+c
    return [(i,i+1,'right flare from '+p['donor'])]
METHODS['sansCapFlare']=sans_cap_flare


def raised_fork(r,p):
    """Use both slopes of the upright y to locate the crossing. The fine
    flank leaves that intersection on a tangent toward the terminal."""
    first=[i for i in range(1,len(r)-1) if axial(r[i]) and 130<r[i-1][-1]-r[i][1]<160
           and r[i][0]-r[i-1][-2]>90 and len(r[i+1])==6]
    rise=[i for i in range(3,len(r)) if axial(r[i]) and 145<r[i][1]-r[i-1][-1]<172 and
          85<r[i][0]-r[i-1][-2]<110 and len(r[i-1])==len(r[i-2])==6]
    gaps=[(end(a),b,c) for a,b,c in zip(r,r[1:],r[2:]) if axial(b) and axial(c)
          and b[0]<a[-2]-30 and 50<a[-1]-b[1]<75 and c[1]>b[1]+80]
    if len(first)!=1 or len(rise)!=1 or len(gaps)!=1:return []
    i=first[0];j=rise[0]
    thick=end(r[i-1]);a=r[i]
    upper,inside,_=gaps[0]
    t,join,high=r[j-2:j+1]
    s=(high[0]-join[4])/(high[1]-join[5])
    slope=(a[0]-thick[0])/(a[1]-thick[1])
    if not (-.76<slope<-.6 and .54<s<.64 and abs(upper[0]-inside[0]-s*(upper[1]-inside[1]))<2):return []
    drop=(a[0]-inside[0]+s*(inside[1]-a[1]))/(s-slope)
    if not -12<drop<0:return []
    a[:]=[a[0]+slope*drop,a[1]+drop]
    # Carry the outer flank straight into the existing round.
    t[4]=high[0]+s*(t[5]-high[1])
    t[2]=t[4]+s*(t[3]-t[5])
    r[j-1]=end(join)
    turn=r[i+1]
    if not a[1]-turn[5]>52 or turn[2]<=turn[4] or turn[3]<=turn[5]:return []
    y=a[1]+p['lead']*(turn[5]-a[1])
    turn[:2]=[a[0]+s*(y-a[1]),y]
    turn[2:4]=blend(end(turn),turn[2:4],p['round']*(a[0]-turn[4])/(turn[2]-turn[4]))
    return [(i,i+2,'branch and terminal'),(j-2,j+1,'outer diagonal')]


def raised_double_v(r,p):
    """Preserve the two flanks, and transfer the sole width of the first v."""
    floor=min(q[-1] for q in r)
    flats=[(a,b) for a,b in zip(r,r[1:]) if axial(a) and axial(b) and
           a[1]==b[1]==floor and 39<b[0]-a[0]<54]
    rounds=[i for i in range(3,len(r)-1) if len(r[i])==6 and axial(r[i-1]) and axial(r[i+1])
            and floor+5<r[i][5]==r[i-1][1]<floor+11 and 55<r[i][4]-r[i-1][0]<70]
    if len(flats)!=1 or len(rounds)!=1:return []
    i=rounds[0]
    left,right=flats[0]
    a,b,c,d=r[i-2:i+2]
    if not (a[-1]-b[1]>100 and d[1]-c[5]>165):return []
    def project(P,Q):
        return P[0]+(P[0]-Q[0])*(floor-P[1])/(P[1]-Q[1])
    mid=.5*(project(b,end(a))+project(end(c),d))
    half=.5*(right[0]-left[0])*p['ratio']
    b[:]=[mid-half,floor]
    r[i]=[mid+half,floor]
    after=r[i+2]
    after[0]=d[0]+(d[0]-r[i][0])*(after[1]-d[1])/(d[1]-floor)
    return [(i-1,i+3,'paired vertices')]


def old_four(r,p):
    """The lower stem and the eye follow their actual edge intersections.
    Each small fillet enters and leaves along the two adjacent tangents."""
    if p.get('inside'):
        # The diagonal is the implied closing edge of the triangular eye.
        if not (len(r)==6 and len(r[-1])==6 and axial(r[-2]) and r[-2][1]==r[-1][1]
                and 120<r[0][0]-r[-1][4]<155 and r[0][1]-r[-1][5]>197):return []
        c=end(r[-1]);u=unit(sub(r[0],c))
        corner=add(c,u,(r[-2][1]-c[1])/u[1])
        left=[r[-2][0]-corner[0],0];right=sub(c,corner)
        if not 14<hypot(*left)<30 or not 10<hypot(*right)<24:return []
        size=(hypot(*left)+hypot(*right))*.5
        a=add(corner,[1,0],size);b=add(corner,u,size)
        first=len(r)-1
        r[-2]=a
        r[-1]=blend(a,corner,p['reach'])+blend(b,corner,p['reach'])+b
        return [(first-1,first+1,'return to diagonal')]
    # The last short straight intersects the horizontal closure at the right.
    a,b=r[-2:];c=r[0]
    if not (axial(a) and axial(b) and b[1]==c[1] and a[0]==r[-3][-2] and
            145<a[1]-r[-3][-1]<180 and 5<b[0]-a[0]<10 and 3<b[1]-a[1]<8 and c[0]-b[0]>75):return []
    corner=[a[0],b[1]]
    r[-1]=blend(a,corner,p['reach'])+blend(b,corner,p['reach'])+b
    return [(len(r)-2,len(r),'stem to bar')]


METHODS.update(raisedFork=raised_fork,raisedDoubleV=raised_double_v,oldFour=old_four)


def u_return(r,p):
    """Carry the light stem down to the pole of the U in one sweep."""
    from crossings import split
    bends=[]
    for i in range(2,len(r)-2):
        u=end(r[i-2])
        a,b,c,d=r[i-1:i+3]
        if (axial(a) and len(b)==len(c)==len(d)==6 and
            u[1]-a[1]>95 and abs(u[0]-a[0])<2 and
            60<a[1]-b[5]<145 and 12<a[0]-b[4]<40 and
            60<b[5]-c[5]<145 and 105<b[4]-c[4]<225 and
            c[3]==c[5]==d[1] and c[4]>d[0]>d[2] and d[3]>c[5]+60):
            bends.append(i)
    if len(bends)!=1:return []
    i=bends[0]
    u=end(r[i-2])
    a,b,c,d=r[i-1:i+3]
    # Start the turn a little earlier on a light shaft. Follow the
    # original line, including the slight tilt of the small capital.
    rise=(a[1]-b[5])*p['lift']
    start=blend(a,u,rise/(u[1]-a[1]))
    pole=end(c)
    down=(start[1]-pole[1])*p['depth']
    lead=blend(start,u,-down/(u[1]-start[1]))
    # Match the left quadrant's curvature on the horizontal tangent.
    h=(pole[0]-d[0])*sqrt((lead[1]-pole[1])/(d[3]-pole[1]))
    if lead[0]-pole[0]<h or min(down,h)<=0:return []
    # Two cubics retain the boundaries used by the existing masks.
    left,right=split([start,lead,[pole[0]+h,pole[1]],pole],.375)
    r[i-1]=start
    r[i:i+2]=[[v for point in arc[1:] for v in point] for arc in (left,right)]
    return [(i-1,i+2,'light stem into the U counter')]

METHODS['uReturn']=u_return


def raised_heel(r,p):
    """Flow from the returning nib into its slanting stem. The horizontal
    tangent is common to both curves. The long edge ends with zero curvature.
    Extra mask boundaries divide the same two arcs in n and u.
    """
    from crossings import split
    hits=[]
    for j in range(3,len(r)-1):
        base=end(r[j-1]);top=r[j]
        if not (axial(top) and 116<top[1]-base[1]<175 and 21<top[0]-base[0]<34):continue
        for i in range(max(1,j-4),j-1):
            nib=r[i]
            if not (len(nib)==6 and 32<nib[4]-base[0]<57 and 0<nib[5]-base[1]<43 and
                    nib[2]>nib[4] and nib[3]>nib[5] and nib[4]<r[i-1][-2]):continue
            if not all(end(z)[0]<=nib[4] and z[-1]<nib[5] for z in r[i+1:j]):continue
            hits.append((i,j))
    if len(hits)!=1:return []
    i,j=hits[0]
    base=end(r[j-1]);top=r[j];nib=r[i];start=end(nib)
    y=min(z[-1] for z in r[i+1:j])
    # Only u has two straight edges and a short rising shelf.
    # Sink this floor below the shelf before fitting the common heel.
    has_shelf=axial(r[j-1])
    if has_shelf:
        if not (j-i==3 and axial(r[i+1]) and 11<r[i+1][0]-base[0]<15
                and 0<base[1]-r[i+1][1]<2):return []
        y-=p['shelfDrop']
    corner=blend(base,top,(y-base[1])/(top[1]-base[1]))
    width=start[0]-corner[0];height=start[1]-y
    if not (37<width<58 and 21<height<43):return []
    # The stem's projected intersection and nib width set the bend.
    # Position the two horizontal handles for equal curvature at the pole.
    reach=p['reach']*width
    pole=add(corner,(reach,0))
    stem=blend(corner,top,p['depth']*width/(top[1]-y))
    last=pole[0]+reach*sqrt((1-p['entry'])*height/(stem[1]-y))
    # Match the nib tangent, keeping its handle length and tip position.
    lead=blend(start,[last,y],p['entry'])
    nib[2:4]=add(start,unit(sub(start,lead)),hypot(*sub(start,nib[2:4])))
    cap=r[j+1]
    if len(cap)!=6 or not 4<cap[1]-top[1]<31:return []
    slope=(top[0]-base[0])/(top[1]-base[1])
    cap[0]=top[0]+(cap[1]-top[1])*slope
    if cap[2]==cap[4]:
        cap[3]=max(cap[3],top[1]+(cap[2]-top[0])/slope)
        if cap[3]>=cap[5]:return []
    if not start[0]>lead[0]>last>pole[0]:return []
    first=[start,lead,[last,y],pole]
    second=[pole,corner,stem,top]
    arcs=[first,second]
    if j-i==3:arcs=[first,*split(second,.34)]
    if j-i==4:
        left,right=split(second,.49)
        arcs=[first,*split(left,.43),right]
    r[i+1:j+1]=[[x for pt in arc[1:] for x in pt] for arc in arcs]
    return [(i,j+2,'raised italic heel at shelf' if has_shelf else 'raised italic heel')]

def raised_stem_top(r,p):
    """Seat the round shoulders of the u on one flat cap as in the w."""
    hits=[]
    for i in range(2,len(r)-1):
        a,b,c=r[i-1:i+2]
        if len(a)==len(b)==len(c)==6 and a[5]==b[5] and 26<a[4]-b[4]<32 and (
            a[3]>a[5]>b[1] and c[1]>b[5]>b[3] and c[5]<b[5]-10):
            hits.append(i)
    if len(hits)!=1:return []
    i=hits[0];a,b,c=r[i-1:i+2]
    a[3]=c[1]=a[5]
    r[i]=end(b)
    return [(i-1,i+2,'level stem cap')]

def raised_branch(r,p):
    """A curved departure like h, n and p at full size. Join the inner
    flank to the arch on a shared tangent with equal signed curvature.
    The outside notch and crown stay in place.
    """
    from crossings import split
    hits=[]
    for i in range(2,len(r)-1):
        a,b,c=r[i-1:i+2];start=end(a);bend=end(b)
        if (len(a)!=6 or len(c)!=6 or not (66<bend[1]-start[1]<88 and 10<bend[0]-start[0]<21)
            or a[3]>=a[5] or c[0]<=bend[0] or c[1]<=bend[1]):continue
        if axial(b) and c[3]==c[5] and 95<c[4]-bend[0]<150 and 73<c[5]-bend[1]<101:
            hits.append((i,i+1))
        if len(b)==6 and i+2<len(r) and c[3]!=c[5] and 49<r[i+2][-1]-bend[1]<58 and 77<r[i+2][-2]-bend[0]<90:
            hits.append((i,i+2))
    if len(hits)!=1:return []
    i,j=hits[0]
    a=r[i-1];start=end(a);bend=end(r[i]);crown=end(r[j])
    lean=sub(start,a[2:4])
    if not 0<=lean[0]/lean[1]<.25:return []
    first=add(start,lean,(bend[1]-start[1])*p['rise']/lean[1])
    w,h=sub(crown,bend)
    last=add(crown,(-w*p['crest'],0))
    seat=add(bend,(p['seat']*w,p['seat']*h*1.21))
    k=p['ratio']
    u=unit(add(sub(last,seat),sub(seat,first),k*k))
    delta=p['reach']*h
    back=add(seat,u,-delta)
    forward=add(seat,u,k*delta)
    if not start[1]<first[1]<back[1]<seat[1]<forward[1]<last[1]:return []
    r[i]=first+back+seat
    curve=[seat,forward,last,crown]
    arcs=[curve] if j==i+1 else split(curve,.5)
    r[i+1:j+1]=[[x for pt in arc[1:] for x in pt] for arc in arcs]
    return [(i,j+1,'inner branch into raised shoulder')]

def raised_counter_foot(r,p):
    """Continue the p counter round its base into the same stem tangent.
    Split the turn to retain mask boundaries."""
    from crossings import split
    hits=[]
    for i in range(1,len(r)-2):
        a=end(r[i-1]);b,c,d=r[i:i+3]
        if len(b)==len(c)==6 and axial(d) and b[1]==a[1] and (
              22<a[0]-b[4]<36 and 4<b[5]-a[1]<10 and 0<=c[4]-b[4]<=1 and
              15<c[5]-b[5]<24 and 71<d[1]-c[5]<85):hits.append(i)
    if len(hits)!=1:return []
    i=hits[0]
    a=end(r[i-1]);b,c=r[i:i+2]
    tangent=sub(end(c),c[2:4])
    corner=add(end(c),tangent,(a[1]-c[5])/tangent[1])
    if not 25<a[0]-corner[0]<41:return []
    arc=[a,blend(a,corner,p['base']),blend(end(c),corner,p['rise']),end(c)]
    r[i:i+2]=[[v for pt in z[1:] for v in pt] for z in split(arc,.5)]
    return [(i,i+2,'rounded counter foot')]

METHODS.update(raisedHeel=raised_heel,raisedStemTop=raised_stem_top,raisedBranch=raised_branch,
               raisedCounterFoot=raised_counter_foot)

def raised_v_entry(r,p):
    """Carry the returning entry of the raised italic v onto its stem.
    Use the long flank for the inner tangent and keep the pen angle at
    the top of the calligraphic return. Ease the ball onto the upstroke."""
    inner=[i for i in range(2,len(r)-3) if len(r[i])==len(r[i-1])==6 and axial(r[i+1])
           and 11<r[i-1][5]-r[i][5]<15 and 2<r[i-1][4]-r[i][4]<6
           and 90<r[i][5]-r[i+1][1]<110 and 15<r[i][4]-r[i+1][0]<22]
    neck=[i for i in range(2,len(r)-1) if len(r[i-1])==len(r[i])==len(r[i+1])==6
          and 2<r[i][4]-r[i-1][4]<5 and 6<r[i-1][5]-r[i][5]<9
          and 147<r[i][5]-r[i+1][5]<167 and 125<r[i][4]-r[i+1][4]<150]
    if len(inner)!=1 or len(neck)!=1:return []
    i=inner[0]
    a,b,c,d=r[i-1:i+3]
    if len(d)!=6 or not (34<a[4]-r[i-2][-2]<44 and
             d[0]<c[0] and c[1]-15<d[1]<c[1]):return []
    slope=(b[4]-c[0])/(b[5]-c[1])
    # Reserve a small round at the inside corner, like the full size v.
    # Its horizontal summit goes directly into the descending flank.
    x,y=end(a)
    y-=p['drop']
    a[3]=a[5]=y
    depth=y-b[5]
    pole=b[4]+slope*depth
    a[4]=pole-p['width']
    a[2]=a[4]-p['entry']*depth
    b[:4]=[a[4]+p['width']*p['round'],y,
           pole-slope*depth*(1-p['depth']),b[5]+depth*p['depth']]
    d[0]=c[0]+slope*(d[1]-c[1])
    # Bound the first handle above the baseline by the two tangents.
    if not len(r[i+3])==6:return []
    tangent=(r[i+3][0]-d[4])/(r[i+3][1]-d[5])
    pole=(d[4]-c[0]+slope*c[1]-tangent*d[5])/(slope-tangent)
    if not d[5]+9<pole<d[1]:return []
    d[3]=min(d[3],pole-.4)
    d[2]=d[4]+tangent*(d[3]-d[5])

    j=neck[0]
    a,b,c=r[j-1:j+2]
    # The ball and the bottom turn lie between the same pair of hint
    # masks. Use one flowing cubic under the ball and reserve its second
    # command for the return on the inner flank. Keep the number of commands.
    from crossings import split
    u,v=end(r[j-2]);x,y=end(b)
    after=r[j+2]
    h,k=sub(c[:2],end(b))
    if not (14<x-u<18 and 19<v-y<23 and u==a[0] and
            -8<h<-4 and -50<k<-46 and len(after)==6 and c[3]==c[5]):return []
    a[:]=[u,v-p['fall']*(v-y),x+p['lift']*(v-y)*h/k,y+p['lift']*(v-y),x,y]
    arc=[end(c),after[:2],after[2:4],end(after)]
    first,last=split(arc,p['divide'])
    r[j:j+3]=[c]+[[v for pt in z[1:] for v in pt] for z in [first,last]]
    return [(i-1,i+3,'entry and descending flank'),(j-1,j,'terminal into upstroke')]

METHODS['raisedVEntry']=raised_v_entry

from italic_stems import small_j
METHODS['smallItalicJ']=small_j


def punctuation_hook(r,p):
    """The turned end of the semicolon and the opening quotation mark.

    Read both hooks in the opening-quote direction. The two sides leave
    the bulb on their own curves. Fit the nose between their tangents,
    retaining its width, its optical height and the vertical side pole.
    """
    from fontTools.misc.bezierTools import calcCubicBounds
    hook=[]
    for i in range(2,len(r)-2):
        inside,turn,cap,outside=r[i-1:i+3]
        if len(inside)!=6 or len(cap)!=6 or len(outside)!=6:continue
        # At the pole the approach is vertical. A few raised designs
        # arrive on a short straight bevel instead.
        pole=end(turn)
        if pole[0]!=cap[0] or cap[2]==cap[4]:continue
        sign=1 if pole[0]>inside[4] else -1
        def local(pt):
            return [sign*(a-b) for a,b in zip(pt,pole)]
        x,y=local(end(inside))
        u,v=local(end(cap))
        ox,oy=local(outside[:2])
        if (-11<x<-3 and -15<y<-4 and -19<u<-10 and 6<v<21 and
            45<u-ox<80 and 14<v-oy<32 and 25<x-local(inside[2:4])[0]<65):
            hook.append((i,sign,x,y,u,v,ox,oy))
    if len(hook)!=1:return []
    i,sign,x,y,u,v,ox,oy=hook[0]
    inside,turn,cap,outside=r[i-1:i+3]
    pole=end(turn)
    def local(pt):
        return [sign*(a-b) for a,b in zip(pt,pole)]
    def native(a,b):return add(pole,[a,b],sign)
    def crest(points):return calcCubicBounds((0,0),*points)[3]
    height=crest([local(cap[j:j+2]) for j in range(0,6,2)])
    # Place the first handle on the incoming tangent. At the side pole,
    # equate curvature on the two sides using their normal distances.
    dx,dy=sub(end(inside),inside[2:4])
    a=x*(1-p['lead'])
    b=y+(a-x)*dy/dx
    c=u*(1-p['return'])
    ratio=sqrt(a/c)
    if not b<0 or not ox<u<0:return []
    def fit(h):
        # Intersect the new outgoing tangent with the vertical through
        # the pole. Preserve the outer sweep's first control point.
        corner=h-u*(h-oy)/(u-ox)
        lift=min(corner*p['turn'],-(y-x*dy/dx)*.91/ratio)
        return [[0,lift],[c,h+p['return']*(corner-h)],[u,h]]
    # A smooth turn reaches its optical extremum a little before it
    # joins the outside. Solve for that junction in native units.
    low,high=0,height
    if crest(fit(low))>=height:return []
    for _ in range(16):
        h=(low+high)*.5
        if crest(fit(h))<height:low=h
        else:high=h
    # Round toward the optical envelope at a boundary of the mark
    # positioning grid. One CFF step protects the floor or ceiling.
    from math import ceil
    final=fit((low+high)*.5)
    rounded=lambda z:[[q(x),q(y)] for x,y in z]
    if ceil(crest(rounded(final)))>ceil(height):
        final=fit(low-1/64)
    if ceil(crest(rounded(final)))!=ceil(height):return []
    start,exit_control,last=final
    turn[:]=native(a,b)+native(0,-ratio*start[1])+pole
    cap[:]=native(*start)+native(*exit_control)+native(*last)
    spans=[(i,i+2,'rounded hook')]
    if sign<0:
        # Ease the short ledge below the bulb between its two original
        # anchor levels. Keep the shallow upward slope of a raised bulb.
        shelves=[]
        for j in range(2,i):
            prev,line,nxt=r[j-1:j+2]
            if (axial(line) and len(prev)==len(nxt)==6 and
                16<line[0]-prev[4]<26 and 0<line[1]-prev[5]<4 and
                nxt[1]==line[1] and prev[4]>prev[2]):
                shelves.append(j)
        if len(shelves)!=1:return []
        j=shelves[0]
        prev,line=r[j-1:j+1]
        run=(line[0]-prev[4])/3
        direction=sub(end(prev),prev[2:4])
        line[:]=add(end(prev),direction,run/direction[0])+[line[0]-run,line[1]]+line
        spans.append((j,j+1,'bulb ledge'))
    return spans

METHODS['punctuationHook']=punctuation_hook

def small_p_aperture(r,p):
    """Preserve the open counter in the two heavy small capitals.

    Measure clear span normal to the actual shaft. In italic, discount
    the little flat tongue before the cut. Both stroke edges keep their
    tangent directions and the cut that the small italic thorn borrows.
    """
    from math import hypot
    height=max(z[-1] for z in r)-min(z[-1] for z in r)
    stems=[(a[-2:],b) for a,b in zip(r,r[1:]) if len(b)==2 and
           b[1]-a[-1]>.5*height]
    if len(stems)!=1:return []
    a,b=stems[0]
    slope=(b[0]-a[0])/(b[1]-a[1])
    if not 0<=slope<.26:return []
    scale=hypot(1,slope)
    def normal(point):
        return (point[-2]-a[0]-slope*(point[-1]-a[1]))/scale
    cuts=[]
    for i in range(2,len(r)-1):
        east,inner,cut,outer=r[i-2:i+2]
        if len(cut)!=2 or len(outer)!=6:continue
        depth=inner[-1]-cut[1]
        if not (0<depth<.15*height and 0<normal(cut)<=normal(inner)):continue
        if slope:
            if not (len(inner)==2 and east[-1]==inner[1] and east[-2]>inner[0]
                    and outer[0]>cut[0] and outer[1]<cut[1]):continue
            # Follow the inside sweep down to the lip. At the right of
            # the counter use the bowl's eastern landmark as reference.
            pole=max((z for z in r[:i-2] if z[-1]>inner[1]),key=lambda z:z[-2])
            span=normal(pole)-(east[-2]-inner[0])/scale
        else:
            if not (len(inner)==6 and east[-2]==inner[0] and inner[3]==inner[5]
                    and cut[1]==outer[1] and outer[2]==outer[4]>east[-2]
                    and inner[4]<inner[2]<east[-2]):continue
            span=normal(east)
        space=p['span']*span+p['depth']*depth
        shift=scale*(space-normal(cut))
        if not (0<space<.28*span and abs(shift)<.2*span):return []
        if slope and shift>.48*(east[-2]-inner[0]):return []
        cuts.append((i,shift))
    if len(cuts)!=1:return []
    i,shift=cuts[0]
    shift=round(64*shift)/64
    r[i-1][-2]+=shift
    r[i][0]+=shift
    if slope:r[i+1][0]+=shift
    return [(i-1,i+2,'bowl return and open terminal')]

METHODS['smallPAperture']=small_p_aperture


def comparison_tip(rows,p):
    """Seat the rounded end of an upright raised relation on its hint edge.

    Look for the short vertical interval bracketed by the two diagonal
    runs. Project each run to the common outside vertical and round those
    two corners separately. Opposite signs retain their native optical
    axes and slopes. The inner angle and four terminal curves stay local.
    """
    from family import bounds
    from fontTools.misc.roundTools import otRound
    closed=rows[-1][-2:]==rows[0]
    n=len(rows)-int(closed)
    # Endpoints index both explicit cubics and the implicit closing segment.
    def pt(k):return rows[k%n][-2:]
    def long(k):
        a,b=pt(k-1),pt(k)
        return abs(b[0]-a[0])>235 and abs(b[1]-a[1])>60
    top=max(pt(k)[1] for k in range(n))
    bottom=min(pt(k)[1] for k in range(n))
    centres=[i for i in range(n) if long(i-2) and long(i+2)
             and abs(pt(i)[1]-.5*(top+bottom))<.14*(top-bottom)
             and 11<abs(pt(i)[1]-pt(i-1)[1])<29
             and abs(pt(i)[0]-pt(i-1)[0])<6]
    if len(centres)!=1:return []
    i,=centres
    if not i or not (len(rows[i-1] if i>1 else rows[-1])==6 and len(rows[i+1])==6):
        raise ValueError('Check the turns on the comparison sign')
    u,v=pt(i-1),pt(i)
    x1,_,x2,_=bounds(rows)
    x=otRound(min((x1,x2),key=lambda xx:abs(u[0]-xx)))
    def turn(a,b,y):
        h=b[1]+(b[1]-a[1])*(x-b[0])/(b[0]-a[0])
        if not (9<abs(h-y)<28 and 8<abs(b[0]-x)<28):
            raise ValueError('Check the comparison vertex')
        return blend(b,[x,h],p['along']),[x,y+p['up']*(h-y)]
    a,b=turn(pt(i-3),pt(i-2),u[1])
    c,d=turn(pt(i+2),pt(i+1),v[1])
    if i==1:
        rows[-1]=a+b+[x,u[1]]
        rows[0]=[x,u[1]]
    else:
        rows[i-1]=a+b+[x,u[1]]
    rows[i]=[x,v[1]]
    rows[i+1]=d+c+pt(i+1)
    mark='parallel-sided end between rounded corners'
    spans=[(max(1,i-1),i+2,mark)]
    return spans+([(n,len(rows),mark)] if i==1 else [])

METHODS['comparisonTip']=comparison_tip

from script_exit import construct as script_exit
METHODS['scriptExit']=script_exit

"""Crossed forms are drawn as strokes. Emit just the boundary of their union.

Curves are clipped in coordinates where the currency bars are upright. No
flattening or Boolean library. Coordinates reach the CFF grid only at the end.
"""
from functools import lru_cache
from pathlib import Path
from math import hypot, sqrt
import json
from design import q
from components import extent

@lru_cache(None)
def recipes():
    return json.loads(Path(__file__).with_name('Crossings.json').read_text())

def split(z,t):
    levels=[z]
    while len(levels[-1])>1:
        a=levels[-1]
        levels.append([tuple(x+(y-x)*t for x,y in zip(u,v)) for u,v in zip(a,a[1:])])
    return [r[0] for r in levels],[r[-1] for r in levels[::-1]]

def cut(z,x):
    lo,hi=0.,1.
    assert z[0][0]<x<z[-1][0],(z,x)
    for _ in range(48):
        m=(lo+hi)*.5
        l,r=split(z,m)
        if l[-1][0]<x:lo=m
        else:hi=m
    return l,r

def slice_arcs(arcs,left,right,reverse=False):
    # Only pieces at the cut are split. Terminal arcs can turn back beyond it.
    out=[]
    for bez in arcs:
        a,b=bez[0][0],bez[-1][0]
        if (left is not None and max(a,b)<=left) or (right is not None and min(a,b)>=right):continue
        if left is not None and a<left:bez=cut(bez,left)[1]
        if right is not None and b>right:bez=cut(bez,right)[0]
        out.append(bez)
    assert out,(left,right,arcs)
    return [b[::-1] for b in out[::-1]] if reverse else out

def chain(start,*curves):
    arcs=[]
    for a,b,c in curves:arcs.append([start,a,b,c]);start=c
    return arcs

class Boundary:
    def __init__(self):self.rows=[];self.tags=[]
    def start(self,pt):
        self.rows=[list(pt)]
    def add(self,tag,*points):
        self.tags.append(tag)
        self.rows.append([v for pt in points for v in pt])
    def run(self,arcs,role):
        if not self.rows:self.start(arcs[0][0])
        for z in arcs:
            assert all(abs(x-y)<1e-6 for x,y in zip(self.rows[-1][-2:],z[0]))
            self.add(role,*z[1:])
    def bar(self,pt,role):self.add(role,pt)
    def end(self,pt,y,radius,role):
        # The two eased corners at each exposed end share their take-off.
        a,b=self.rows[-1][-2:]; x=pt[0]; u=1 if x>a else -1; v=1 if y>b else -1
        r=radius;h=.55228475*r
        self.bar((a,y-v*r),role)
        self.add(role+' tip',(a,y+v*(h-r)),(a+u*(r-h),y),(a+u*r,y))
        self.add(role+' tip',(x-u*r,y))
        self.add(role+' tip',(x+u*(h-r),y),(x,y+v*(h-r)),(x,y-v*r))
        self.bar(pt,role)

def s_edges(p,small,slope):
    # Coordinates in the stress frame of a 400 by 600 currency S.
    # Each side of the spine is one continuous cubic from pole to pole.
    L=p['upperPole'];R=p['lowerPole'];w=p['hairline'];m=p['spine']
    t=p['ball']; bend=p['flare']
    left=(18,455);u=(L,487);v=(R,132);right=(400,164)
    cap=(386,505);foot=(0,100)
    T=(386-t,505-t);B=(t,100+t)
    # The inside and outside pole handles are allowed different lengths.
    # A common curvature at each pole fixes the adjacent quadrant handle.
    out=p['outer']; inner=m
    l1=out*sqrt((93-18)/(R-18));r1=(out+11)*sqrt((400-319)/(400-L))
    l2=inner*sqrt((145-L)/(400-L));r2=(inner+5)*sqrt((R-267)/(R-18))
    # The terminal of the full italic turns almost vertically back on itself.
    if p.get('pendant'):
        cap=(386,496);T=(386-t,496-t)
        bend+=16
    topX=200 if small else 192
    baseX=200 if small else 206
    rail={
      'crown':chain(left,((18,455+l1),(93,600),(topX,600)),((287,600),(386,562),cap)),
      'upper return':chain(u,((L,487+l2),(145,600-w),(199 if small else 195,600-w)),
           ((275,600-w),(T[0]-bend,T[1]),T),((T[0]+.56*t,T[1]),(386,cap[1]-.56*t),cap)),
      'upper spine':chain(u,((L,487-inner),(400,164+out+11),right)),
      'lower spine':chain(left,((18,455-out),(R,132+inner+5),v)),
      'lower return':chain(foot,((0,100+.56*t),(.44*t,B[1]),B),
           ((t+bend,100+t),(112,w),(201 if small else 203,w)),((267,w),(R,132-r2),v)),
      'base':chain(foot,((0,40),(109,0),(baseX,0)),((319,0),(400,164-r1),right))}
    if p.get('pendant'):
        rail['upper return']=chain(u,((L,487+l2),(145,600-w),(199 if small else 195,600-w)),
           ((345,600-w),(T[0]-t*1.7,T[1]),T),((T[0]+.56*t,T[1]),(386,cap[1]-.56*t),cap))
    return {key:[[(x-slope*(y-300),y) for x,y in z] for z in a] for key,a in rail.items()}

def dollar(p,frame,cut,count):
    W,H=frame['width'],frame['top']-frame['bottom']
    small=frame['reduced']
    bottom,top=frame['bottom'],frame['top']
    low=bottom+frame['below'];high=top-frame['above']
    sy=(high-low)/600
    angle=frame['slant'];tilt=frame['stress']
    # Compensate for the extra width that the italic pen carries out to the tips.
    sx=(W-max(0,tilt*(high-low)*.675-10))/400
    offset=(angle-tilt)*sy/sx
    h=frame['bar']/sx; gap=frame['gap']/sx
    center=frame.get('axis',200)
    strips=[(center-h/2, center+h/2)] if count==1 else [(center-gap/2-h,center-gap/2),(center+gap/2,center+gap/2+h)]
    rails=s_edges(p,small,offset)
    outer=Boundary();contours=[('outside',outer)]
    l,r=strips[0][0],strips[-1][1]
    def sub(role,a=None,b=None,rev=False):return slice_arcs(rails[role],a,b,rev)
    def run(path,role,a=None,b=None,rev=False):path.run(sub(role,a,b,rev),'S · '+role)
    def pt(role,x):return sub(role,x)[0][0]
    def tag(i):return 'central bar' if count==1 else ('left bar','right bar')[i]
    rad=frame['tip']/sx
    # Start at the lower terminal and follow the silhouette counterclockwise.
    x0=None
    for i,(a,b) in enumerate(strips):
        run(outer,'base',x0,a)
        outer.end(pt('base',b),(bottom-low)/sy,rad,tag(i));x0=b
    run(outer,'base',x0)
    run(outer,'upper spine',r,None,True)
    outer.bar(pt('upper return',r),tag(-1))
    run(outer,'upper return',r)
    x0=None
    for i in reversed(range(count)):
        a,b=strips[i]
        run(outer,'crown',b,x0,True)
        outer.end(pt('crown',a),(top-low)/sy,rad,tag(i));x0=a
    run(outer,'crown',None,x0,True)
    run(outer,'lower spine',None,l)
    outer.bar(pt('lower return',l),tag(0))
    run(outer,'lower return',None,l,True)
    left=Boundary()
    run(left,'upper spine',None,l,True);run(left,'upper return',None,l)
    left.bar(left.rows[0],tag(0))
    contours.append(('upper eye',left))
    right=Boundary()
    run(right,'lower spine',r);run(right,'lower return',r,None,True)
    right.bar(right.rows[0],tag(-1))
    contours.append(('lower eye',right))
    if count==2:
        a,b=strips[0][1],strips[1][0]
        for high_edge,low_edge,title in [('upper return','upper spine','upper centre'),('lower spine','lower return','lower centre')]:
            mid=Boundary();run(mid,high_edge,a,b);mid.bar(pt(low_edge,b),tag(1))
            run(mid,low_edge,a,b,True);mid.bar(mid.rows[0],tag(0))
            contours.append((title,mid))
    def project(x,y):return (sx*x+angle*sy*(y-300),low+y*sy)
    return contours,project,[[round(low),round(p['hairline']*sy)],[round(high-p['hairline']*sy),round(p['hairline']*sy)]],[(sx*a,sx*(b-a)) for a,b in strips] if not angle else []

def points(r):return zip(r[::2],r[1::2])
def frame_for(face,g):
    cfg=recipes()
    form,x,y=cfg['placements'][face][g]
    frame=cfg['forms'][form]
    return dict(frame,left=x,bottom=y,top=y+frame['height'],form=form)

def make(face,g):
    config=recipes()
    info=frame_for(face,g)
    profile=info['profile'];p=config['profiles'][profile];cut=info['cut']
    template='Crossings.json#profiles#'+profile
    plan='Crossings.json#forms#'+info['form']
    if g.startswith('dollar'):
        z,project,h,v=dollar(p,info,cut,info['bars'])
    elif g.startswith('numbersign'):
        z,project,h,v=number(p,info)
    elif 'stems' in info:
        z,project,h,v=raised(p,info)
    else:
        z,project,h,v=four(p,info)
    unplaced={k:[[q(a) for pt in points(row) for a in project(*pt)] for row in path.rows] for k,path in z}
    # Set the bearing from true bezier extrema, including italic overshoot.
    paths={};spans={}
    def commands(rows):return [('M' if i==0 else 'L' if len(a)==2 else 'C',a) for i,a in enumerate(rows)]
    left=extent({k:commands(r) for k,r in unplaced.items()},[(k,0,0) for k in unplaced])[0]
    dx=info['left']-left
    for k,path in z:
        uid='Crossings.json#placements#'+face+'/'+g+'#'+k
        rows=unplaced[k]
        paths[uid]=[[a+(dx if i%2==0 else 0) for i,a in enumerate(r)] for r in rows]
        spans[uid]=[]
        for j,tag in enumerate(path.tags,1):
            owner=template if tag.startswith('S ·') or not g.startswith('dollar') else plan
            if spans[uid] and spans[uid][-1][3]==tag:
                _,a,_,_=spans[uid].pop()
            else:a=j
            spans[uid].append((owner,a,j+1,tag))
    hints=dict(commands=sum(map(len,paths.values())),h=h,v=[[round(a+dx),round(b)] for a,b in v])
    return paths,spans,hints,plan

def apply(face,glyphs,paths,hints):
    for g in recipes()['placements'].get(face,{}):
        frame=frame_for(face,g)
        outlines,spans,hint,plan=make(face,g)
        for k,rows in outlines.items():
            paths[k]=[('M' if not i else 'L' if len(r)==2 else 'C',r) for i,r in enumerate(rows)]
        glyphs[g]=(glyphs[g][0],frame['left'],[(k,0,0) for k in outlines])
        hints[g]=hint

def number(p,frame):
    """Two parallel strokes crossed by two true rules. Use the same four
    intercepts for the rim and the window. The italic has square cut ends."""
    height=frame['top']-frame['bottom'];W=frame['width']
    half=height/2.; base=frame['bottom']
    w=p['stem'];h=p['rule'];d=p['pitch']/2.
    low=(height-p['spacing']-h)/2;high=height-low-h
    shift=p['step'];xl=max(0,-shift);xu=max(0,shift)
    def axis(i,y):
        return (W/2+(d if i>=2 else -d)+(w/2 if i%2 else -w/2)+p['lean']*(y-half),y)
    def arm(x,y):return (x,y)
    a,b,c,d1=low,low+h,high,high+h
    # Annotate the segment leaving each intersection by its actual function.
    outline=[(axis(0,0),'left tip'),(axis(1,0),'left stem'),(axis(1,a),'lower rule'),
      (axis(2,a),'right stem'),(axis(2,0),'right tip'),(axis(3,0),'right stem'),
      (axis(3,a),'lower rule'),(arm(W-xu,a),'lower cut'),(arm(W-xu,b),'lower rule'),
      (axis(3,b),'right stem'),(axis(3,c),'upper rule'),(arm(W-xl,c),'upper cut'),
      (arm(W-xl,d1),'upper rule'),(axis(3,d1),'right stem'),(axis(3,height),'right tip'),
      (axis(2,height),'right stem'),(axis(2,d1),'upper rule'),(axis(1,d1),'left stem'),
      (axis(1,height),'left tip'),(axis(0,height),'left stem'),(axis(0,d1),'upper rule'),
      (arm(xu,d1),'upper cut'),(arm(xu,c),'upper rule'),(axis(0,c),'left stem'),
      (axis(0,b),'lower rule'),(arm(xl,b),'lower cut'),(arm(xl,a),'lower rule'),(axis(0,a),'left stem')]
    window=[(axis(1,b),'left stem'),(axis(1,c),'upper rule'),(axis(2,c),'right stem'),(axis(2,b),'lower rule')]
    def boundary(polygon):
        edge=Boundary()
        def toward(P,Q,r):
            x=Q[0]-P[0];y=Q[1]-P[1];f=r/hypot(x,y)
            assert f<.49,(p,P,Q,r)
            return (P[0]+x*f,P[1]+y*f)
        for i,(B,role) in enumerate(polygon):
            A,prev=polygon[i-1];C,_=polygon[(i+1)%len(polygon)]
            radius=p['tip'] if any(x.endswith(('tip','cut')) for x in (prev,role)) else p['join']
            m=toward(B,A,radius);n=toward(B,C,radius)
            if i==0:edge.start(m)
            else:edge.add(prev,m)
            if radius:edge.add('bracket · '+prev+' to '+role,toward(B,A,.442*radius),toward(B,C,.442*radius),n)
        edge.add(polygon[-1][1],edge.rows[0])
        return edge
    return [('outside',boundary(outline)),('window',boundary(window))],lambda x,y:(x,y+base),[[round(base+a),h],[round(base+c),h]],[]

def four(p,f):
    """One pair of stem lines through crossbar, counter and tail. The
    diagonal of the counter runs parallel to the outer edge of the figure."""
    W=f['width'];H=f['top']-f['bottom'];sl=p['slant']
    y=round(H*p['cross']); b=y+p['bar']
    x=round(W*p['right'])
    R=lambda t:(x+sl*t,t)
    L=lambda t:(x-p['stem']+sl*t,t)
    start=y+p['beak'];corner=R(H)[0]-p['cap']
    diagonal=corner/(H-start)
    # Measure the counter opening at crossbar height, then locate the
    # apex by intersecting its diagonal with the left edge of the stem.
    # Entry is the outer intercept at the bar, plus the normal
    # thickness projected back onto a horizontal cross section.
    if 'diagonal' in p:
        entry=diagonal*(b-start)+p['diagonal']*hypot(1,diagonal)
    else:
        entry=p['entry']*W
    rise=(L(b)[0]-entry)/(diagonal-sl)
    assert .16*H<rise<.59*H,(rise,p,f)
    r=p['radius'];u=p['join'];t=p['apex']
    rim=[((0,y),r,'left bar'),(L(y),u,'left stem'),(L(0),r,'foot'),(R(0),r,'right stem'),
         (R(y),u,'right bar'),((W-sl*p['bar'],y),r,'cut'),((W,b),r,'right bar'),
         (R(b),u,'right stem'),(R(H),t,'cap'),((corner,H),t,'diagonal'),((0,start),u,'beak')]
    eye=[((entry,b),u,'inner diagonal'),(L(b+rise),u,'inner stem'),(L(b),u,'counter floor')]
    def make_poly(nodes):
        z=Boundary()
        def step(P,Q,length):
            dx=Q[0]-P[0];dy=Q[1]-P[1]
            a=length/hypot(dx,dy)
            return (P[0]+a*dx,P[1]+a*dy)
        for j,(P,radius,tag) in enumerate(nodes):
            A,_,inrole=nodes[j-1];B=nodes[(j+1)%len(nodes)][0]
            a=min(radius,.46*hypot(P[0]-A[0],P[1]-A[1]),.46*hypot(P[0]-B[0],P[1]-B[1]))
            x=step(P,A,a)
            if not j:z.start(x)
            else:z.add(inrole,x)
            if a:z.add('fillet · '+inrole+' to '+tag,step(P,A,.4*a),step(P,B,.4*a),step(P,B,a))
        z.add(nodes[-1][2],z.rows[0])
        return z
    return [('outside',make_poly(rim)),('eye',make_poly(eye))],lambda a,b:(a,b+f['bottom']),[[f['bottom']+y,p['bar']]],[] if sl else [(L(0)[0],p['stem'])]

def raised(p,f):
    """Construct I and H from identical rising stems with bracketed feet
    and heads. The bridge determines where the inner stem edges disappear."""
    h=f['top']-f['bottom'];s=p['slant'];w=p['stem']
    extent=f['width']-h*s
    pair=f['stems']==2
    reach=(extent-w)/2 if not pair else p['reach']
    left=reach;right=extent-w-reach
    def serif(z,x,head):
        from terminals import end_pair
        def t(u,y):return (x+(w-u if head else u),h-y if head else y)
        role='head' if head else 'foot'
        cap=end_pair(p,head,reach)
        if not z.rows:z.start(t(*cap[0]))
        else:z.add('stem',t(*cap[0]))
        for j,row in enumerate(cap[1:],1):
            feature=('bracket' if j in (1,len(cap)-1) else
                     'ledge' if j==len(cap)//2 else 'cut')
            z.add(role+' · '+feature,*[t(a,b) for a,b in zip(row[::2],row[1::2])])
    path=Boundary()
    serif(path,left,False)
    hints=[[f['bottom'],p['foot']],[f['top']-p['head'],p['head']]]
    verts=[(left,w)]
    if pair:
        low=round(h*.455);high=low+p['bridge']
        path.add('left stem',(left+w,low));path.add('bridge underside',(right,low))
        serif(path,right,False);serif(path,right,True)
        path.add('right stem',(right,high));path.add('bridge top',(left+w,high))
        hints.insert(1,[f['bottom']+low,p['bridge']]);verts.append((right,w))
    serif(path,left,True);path.add('stem',path.rows[0])
    return [('outside',path)],lambda x,y:(x+s*y,y+f['bottom']),hints,[] if s else verts

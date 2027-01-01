"""Read a source curve, select a subspan and plot curvature against arc length.
Contours are zero-based. A line or cubic ending at command 1 follows the
move at 0. The implicit closing segment, if present, has number len(rows).
A span may cross the closure. No changes are made to the source outline.
"""
from pathlib import Path
from math import sqrt,atan2,degrees,ceil,hypot
import argparse,pickle,sys,html,json
from tree import svg,translate

def v(r):return [complex(x,y) for x,y in zip(r[::2],r[1::2])]
def row(z):return [x for p in z for x in [round(p.real,5),round(p.imag,5)]]
def cross(p,q):return (p.conjugate()*q).imag

def edges(rows):
    start=prev=v(rows[0])[0]
    for k,z in enumerate(rows[1:]+[rows[0]],1):
        pts=[prev,*v(z)]
        if len(pts)>2 or pts[0]!=pts[-1]:yield k,pts
        prev=pts[-1]

def split(p,t):
    if not 0<=t<=1:raise ValueError(t)
    left=[];right=[]
    while len(p)>0:
        left.append(p[0]);right.append(p[-1])
        p=[a+t*(b-a) for a,b in zip(p,p[1:])]
    return left,right[::-1]

def portion(z,a,b):
    if not 0<=a<b<=1:raise ValueError((a,b))
    return split(split(z,b)[0],a/b)[1]

def interval(rows,first,last):
    seq=dict(edges(rows));keys=list(seq)
    a,i=first;b,j=last
    p=keys.index(a);q=keys.index(b)
    if q<p or q==p and j<=i:q+=len(keys)
    commands=[]
    for k in range(p,q+1):
        key=keys[k%len(keys)]
        x=i if k==p else 0;y=j if k==q else 1
        if x<y:commands.append((key,x,y,portion(seq[key],x,y)))
    if not commands:raise ValueError('Empty span')
    return commands

def differential(z,t):
    left=split(z,t)[0][-1]
    if len(z)==2:return left,z[-1]-z[0],0
    a,b,c,d=z
    u=b-a;v=c-b;w=d-c
    tangent=3*(u*(1-t)**2+2*v*(1-t)*t+w*t*t)
    accel=6*((v-u)*(1-t)+(w-v)*t)
    if abs(tangent)<1e-9:
        # Recover a one-sided direction. Leave curvature unmeasured.
        return left,(accel if t<1 else -accel) or (w-2*v+u),None
    return left,tangent,cross(tangent,accel)/abs(tangent)**3

def samples(z,left=0,right=1,depth=0):
    if len(z)==2:yield right;return
    chord=z[-1]-z[0]
    length=sum(abs(i-j)for i,j in zip(z,z[1:]))
    if depth>=16 or (length<3 and length-abs(chord)<.003 and
        max(abs(cross(chord,p-z[0])) for p in z[1:-1])<=.02*abs(chord)):
        yield right;return
    a,b=split(z,.5);t=(left+right)/2
    yield from samples(a,left,t,depth+1)
    yield from samples(b,t,right,depth+1)

def trace(rows):
    distance=0;prior=None
    for cmd,z in edges(rows):
        for t in [0,*samples(z)]:
            p,d,k=differential(z,t)
            if prior is not None:distance+=abs(p-prior)
            yield (cmd,t,distance,p,d,k)
            prior=p

def parse(s,default):
    m,_,n=s.partition(':')
    return int(m),float(n or default)

def prepare(data,rid,ci):
    F,P,T=data[:3];face,g=rid.split('/',1)
    width,parts=F[face][g]
    if ci<0 or ci>=len(parts):raise ValueError('No such contour')
    owner,x,y=parts[ci]
    shapes=[translate(P[h],u,v) for h,u,v in parts]
    return shapes,dict(instance=rid,contour=ci,owner=owner,placement=[x,y],
                      advance=width,localSpans=T.get(owner,[]))

def render(shapes,meta,start,stop,output):
    ci=meta['contour'];rows=shapes[ci]
    selected=interval(rows,start,stop)
    highlight=[row([selected[0][3][0]])]+[row(z[1:]) for _,_,_,z in selected]
    info=dict(meta,intervals=[dict(command=k,fromT=a,toT=b,controlPoints=row(z)) for k,a,b,z in selected])
    coords=[p for shape in shapes for r in shape for p in v(r)]
    X,Y=[t.real for t in coords],[t.imag for t in coords]
    s=min(715/max(1,max(X)-min(X)),425/max(1,max(Y)-min(Y)))
    cx=460-s*(min(X)+max(X))/2;cy=297+s*(min(Y)+max(Y))/2
    points=list(trace(rows));length=points[-1][2]
    title=html.escape(meta['instance'])
    body=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 740" width="920" height="740">',
          '<rect width="920" height="740" fill="#fff"/>',
          '<g font-family="sans-serif" fill="#173634">',
          f'<text x="25" y="32" font-size="20">{title}</text>',
          f'<text x="25" y="55" font-size="12">Contour {ci}  ·  {html.escape(meta["owner"])}</text>',
          f'<g transform="translate({cx},{cy}) scale({s},{-s})">',
          '<path fill="#1d3235" fill-opacity=".12" stroke="#243b3d" stroke-width="'+str(1/s)+'" d="'+''.join(svg(z)for z in shapes)+'"/>',
          f'<path fill="none" stroke="#c04b28" stroke-width="{4/s}" d="{svg(highlight,False)}"/>','</g>',
          '<path stroke="#c6d2cf" d="M45 535H875 M45 612H875 M45 689H875"/>']
    chosen={k:(a,b)for k,a,b,z in selected}
    prev=None
    for command,t,distance,p,direction,k in points:
        x=45+830*distance/length
        y=612-77*max(-1,min(1,20*(k or 0)))
        if prev and k is not None and t>0:
            u,w=prev
            color='#c04b28' if any(a<t<=b for j,a,b,_ in selected if j==command) else '#1a5453'
            body.append(f'<path d="M{u:.2f} {w:.2f}L{x:.2f} {y:.2f}" stroke="{color}" stroke-width="1.5"/>')
        if t==0:body.append(f'<path d="M{x:.2f} 695v5" stroke="#697e7d"/>')
        prev=(x,y) if k is not None else None
    body.extend(['<text x="45" y="723" font-size="12">Signed curvature from −0.05 to +0.05 per unit, clipped at the rules. Ticks mark commands.</text>',
                 f'<text x="875" y="723" font-size="12" text-anchor="end">Arc length 0 to {length:.1f} units</text></g></svg>'])
    output.write_text(''.join(body))
    output.with_suffix('.json').write_text(json.dumps(info,indent=2,ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('instance');p.add_argument('contour',type=int)
    p.add_argument('first',help='command[:t]');p.add_argument('last',help='command[:t]')
    p.add_argument('svg',type=Path)
    p.add_argument('--source',type=Path,default=Path('work/after.pkl'))
    a=p.parse_args()
    if a.svg.suffix!='.svg':p.error('Use an .svg destination')
    shapes,meta=prepare(pickle.load(a.source.open('rb')),a.instance,a.contour)
    render(shapes,meta,parse(a.first,'0'),parse(a.last,'1'),a.svg)

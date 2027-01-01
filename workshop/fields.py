"""Native unhinted silhouettes and clearance measurements in ink and white.

Cairo coverage is independent of the CFF rasterizer. Per-pixel Euclidean
distance fields catch narrow counters, openings and bridges even where
the identities of the two nearest strokes change. This is an additional
screen alongside the explicit vector normal measurements.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import math,sys,csv,time,hashlib,gzip,json
from fontTools.ttLib import TTFont
from fontTools.pens.cairoPen import CairoPen
from fontTools.pens.boundsPen import BoundsPen
import cairocffi as cairo
import numpy as np
from scipy import ndimage as ndi

M=np.ones((3,3),bool)

def analyse(glyph,gs,resolution):
    pen=BoundsPen(gs);glyph.draw(pen)
    if not pen.bounds:return [0]*22
    x,b,r,t=pen.bounds
    scale=min(resolution,3800/max(1,r-x,t-b),math.sqrt(6600000/max(1,(r-x)*(t-b))))
    W=math.ceil((r-x)*scale)+4;H=math.ceil((t-b)*scale)+4
    surface=cairo.ImageSurface(cairo.FORMAT_A8,W,H)
    c=cairo.Context(surface)
    c.translate(2-scale*x,2+scale*t);c.scale(scale,-scale)
    c.set_tolerance(.05)
    glyph.draw(CairoPen(gs,c))
    c.fill()
    surface.flush()
    a=np.frombuffer(surface.get_data(),dtype=np.uint8).reshape(H,-1)[:,:W]
    ink=a>=128
    area=float(a.sum())/(255*scale**2)
    weight=a.sum(axis=0,dtype=float);hweight=a.sum(axis=1,dtype=float)
    cx=(np.arange(W)+.5)@weight/max(1,weight.sum())
    cy=(np.arange(H)+.5)@hweight/max(1,hweight.sum())
    comps=ndi.label(ink,M)[1]
    radius=ndi.distance_transform_edt(ink)
    peak=ndi.maximum_filter(radius,size=3)
    # An 8-neighbour ridge test. Sample only the middle of the stroke.
    ridges=radius[(radius==peak)&(radius>2*scale)]
    thick=[round(2*w/scale,2) for w in np.percentile(ridges,[10,25,50,75,90,100])] if ridges.size else [0]*6
    quant=[int(ndi.label(radius>k*scale,M)[1]) for k in (4,11,22)]
    thin=[round(np.count_nonzero(radius>k*scale)/max(1,ink.sum()),5) for k in (8,20)]
    del radius,peak
    voids,n=ndi.label(~ink)
    inside=voids>1
    if n>1:
        ws=ndi.distance_transform_edt(inside)
        maxima=ndi.maximum(ws,labels=voids,index=range(2,n+1))
        clear=[round(float(z)/scale,2) for z in (maxima.min(),maxima.max())]
        del ws
    else:clear=[0,0]
    # The exterior shares the frame beyond the glyph. Fill the outside
    # of the bounding box when computing the width of an aperture.
    if H>50 and W>50:
        negative=ndi.distance_transform_edt(~ink)
        seal=[]
        for k in (6,16):
            field=negative>k*scale
            labels,nc=ndi.label(field)
            ext=np.unique(np.concatenate([labels[0,:],labels[-1,:],labels[:,0],labels[:,-1],[0]]))
            seal.append(int(nc+1-len(ext)))
    else:seal=[0,0]
    return [round(scale,4),round(area,2),round(x+(cx-2)/scale,2),round(t-(cy-2)/scale,2),
            comps,n-1,round(int(inside.sum())/scale**2,2),*clear,*thick,*quant,*thin,*seal]

def one(args):
    f,folder,scale=args
    name=f.stem;start=time.monotonic()
    tt=TTFont(f);gs=tt.getGlyphSet()
    headers='scale area cx cy components holes counter_area min_clear max_clear width10 width25 width50 width75 width90 widthMax bridges4 bridges11 bridges22 remaining8 remaining20 sealed6 sealed16'.split()
    out=folder/(name+'.csv.gz')
    with gzip.open(out.with_suffix('.tmp'),'wt',compresslevel=4) as stream:
        w=csv.writer(stream)
        w.writerow(['face','gid','glyph',*headers])
        for gid,g in enumerate(tt.getGlyphOrder()):
            vals=analyse(gs[g],gs,scale)
            assert len(vals)==len(headers)
            w.writerow([name,gid,g,*vals])
            if gid%500==499:
                stream.flush()
                print(name,gid+1,round(time.monotonic()-start,1),flush=True)
    out.with_suffix('.tmp').replace(out)
    return dict(face=name,glyphs=len(gs),sha256=hashlib.sha256(f.read_bytes()).hexdigest(),seconds=round(time.monotonic()-start,2))

if __name__=='__main__':
    src,folder=map(Path,sys.argv[1:3])
    folder.mkdir(parents=True,exist_ok=True)
    scale=float(sys.argv[3]);jobs=int(sys.argv[4])
    files=sorted(src.glob('*.otf'),key=lambda f:('Math' not in f.stem,f.stem))
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        stats=list(pool.map(one,[(f,folder,scale) for f in files]))
    (folder/'engine.json').write_text(json.dumps(dict(scale=scale,cairo=cairo.cairo_version_string(),files=stats),indent=2))

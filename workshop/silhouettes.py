"""Screen a missing or displaced stroke even if every path is closed.

Render unhinted at 152 pixels per em. Compare both at the native origin
and on a 16 by 16 grid normalised to ink bounds. The latter is useful to
locate a missing part and can conceal a proportion change. Inspect flagged
outlines unwarped at the same em before choosing any repair.
"""
from pathlib import Path
import csv,sys
import numpy as np
from freetype import Face,FT_LOAD_RENDER,FT_LOAD_NO_HINTING
from fontTools.ttLib import TTFont

CUTS=('Caption','Body','Subhead','Display')
STYLES=('Regular','Italic','Bold','BoldItalic','Math')
EM=152


def filename(cut,style):
    return 'Intreccio'+('Math' if style=='Math' else '')+('' if cut=='Body' else cut)+'-'+('Regular' if style=='Math' else style)


def bitmap(f,g):
    f.load_glyph(g,FT_LOAD_RENDER|FT_LOAD_NO_HINTING)
    s=f.glyph
    tile=s.bitmap
    w,h=tile.width,tile.rows
    x,y=s.bitmap_left,-s.bitmap_top
    if w*h==0:return 0,0,0,0,np.zeros((1,1))
    a=np.ctypeslib.as_array(tile._FT_Bitmap.buffer,shape=(h,tile.pitch))
    return x,y,w,h,a[:,:w].astype(float)/255


def grid(z):
    x,y,w,h,a=z
    if w*h==0:return np.zeros(256)
    # Interpolate the summed area at fractional cell boundaries. This
    # also covers thin rules whose height is smaller than the cell count.
    cum=np.pad(a,((1,0),(1,0))).cumsum(0).cumsum(1)
    def along(z,k):
        t=np.linspace(0,k,17)
        i=t.astype(int)
        frac=(t-i)[:,None]
        return z[i]*(1-frac)+z[np.minimum(i+1,k)]*frac
    r=along(along(cum,h).T,w).T
    return np.diff(np.diff(r,axis=0),axis=1).ravel()


def native(a,b):
    x,y,w,h,A=a
    u,v,m,n,B=b
    l,t,r,j=max(x,u),max(y,v),min(x+w,u+m),min(y+h,v+n)
    if r<=l or j<=t:return 1.
    overlap=np.minimum(A[t-y:j-y,l-x:r-x],B[t-v:j-v,l-u:r-u]).sum()
    return 1-2*overlap/(A.sum()+B.sum())


def inspect(root,style,writer):
    paths=[root/(filename(c,style)+'.otf') for c in CUTS]
    orders=[TTFont(path).getGlyphOrder() for path in paths]
    assert all(o==orders[0] for o in orders)
    faces=[Face(str(p)) for p in paths]
    for f in faces:f.set_pixel_sizes(0,EM)
    for gid,glyph in enumerate(orders[0]):
        cells=[bitmap(f,gid) for f in faces]
        vectors=np.array([grid(z) for z in cells])
        weights=vectors.sum(1)
        vectors/=np.maximum(weights,1e-5)[:,None]
        for a in range(4):
            others=[k for k in range(4) if k!=a]
            consensus=np.median(vectors[others],axis=0)
            spread=np.abs(vectors[others]-consensus).max(0)
            delta=np.maximum(abs(vectors[a]-consensus)-spread,0)
            lost=np.where(vectors[a]<consensus,delta,0)
            at=int(np.argmax(lost))
            dev=abs(vectors[a]-consensus).sum()*.5
            overlap=min(native(cells[a],cells[b]) for b in others) if max(weights)>0 else 0
            relative=weights[a]/max(np.median(weights[others]),1e-5) if max(weights)>0 else 1
            x,y,w,h,_=cells[a]
            writer.writerow([filename(CUTS[a],style)+'/'+glyph,gid,x,-y-h,w,h,
                *[round(v,5) for v in (weights[a],relative,overlap,dev,delta.sum()*.5,lost.sum())],at%16,at//16])
    print(style,len(orders[0]),flush=True)


if __name__=='__main__':
    folder,target=map(Path,sys.argv[1:])
    with target.open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('instance gid x y width height area relative nativeLoss cellDistance distinct lost column row'.split())
        for style in STYLES:inspect(folder,style,writer)

"""Exhaustive two-character shaping and ink separations on an em-relative grid.
Use 'python workshop/pairs.py build/otf work/pairs [workers]'.
Bounds are an outer-edge screen. Negative gaps in nested or swash forms
require inspection of the actual ink. Negative U+0020 rows are omitted.
"""
import sys,ctypes,hashlib,json,unicodedata as ud
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import freetype as ft
import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont

def profiles(file,gids):
    font=ft.Face(str(file))
    font.set_pixel_sizes(0,500)
    left=np.full((len(gids),920),4000,dtype=np.int16)
    right=np.full_like(left,-4000)
    for j,gid in enumerate(gids):
        font.load_glyph(gid,ft.FT_LOAD_RENDER|ft.FT_LOAD_NO_HINTING|ft.FT_LOAD_NO_BITMAP)
        g=font.glyph
        b=g.bitmap
        if not b.rows or not b.width:continue
        im=np.frombuffer(ctypes.string_at(b._FT_Bitmap.buffer,b.rows*b.pitch),dtype=np.uint8).reshape(b.rows,b.pitch)[:,:b.width]>=128
        a=660-g.bitmap_top
        rows=np.nonzero(im.any(axis=1))[0]
        rows=rows[(rows+a>=0)&(rows+a<920)]
        left[j,rows+a]=2*(g.bitmap_left+im.argmax(axis=1)[rows])
        right[j,rows+a]=2*(g.bitmap_left+b.width-im[:,::-1].argmax(axis=1)[rows])
    return left,right

def worker(args):
    file,out=args
    tt=TTFont(file)
    cmap=tt.getBestCmap()
    chars=sorted(c for c,g in cmap.items() if tt['hmtx'][g][0] and
                 (c<=0x24f or 0x370<=c<=0x3ff or 0x1e00<=c<0x2200 or 0x1d400<=c<0x1d800 or 0xfb00<=c<=0xfb06)
                 and ud.category(chr(c))[0] in 'LNPS' and (c<0x1d400 or 'Math' in file.stem))
    gids=[tt.getGlyphID(cmap[c]) for c in chars]
    font=hb.Font(hb.Face(file.read_bytes()))
    l,r=profiles(file,gids)
    n=len(chars)
    gap=np.zeros((n,n,2),dtype=np.int16)
    widths=np.array([tt['hmtx'][cmap[c]][0] for c in chars],dtype=np.int16)
    sub=0
    b=hb.Buffer()
    seqs=[[a] for a in chars]
    for j,c in enumerate(chars):
        dist=(l-r[j]).min(axis=1)
        for mode in (0,1):
            features={'kern':bool(mode)}
            for k,v in enumerate(chars):
                b.reset()
                b.add_codepoints([c,v])
                b.guess_segment_properties()
                hb.shape(font,b,features)
                ids=b.glyph_infos
                if len(ids)!=2 or ids[0].codepoint!=gids[j] or ids[1].codepoint!=gids[k]:
                    sub+=1;gap[j,k,mode]=30000;continue
                u,w=b.glyph_positions
                if u.y_offset!=w.y_offset:
                    sub+=1;gap[j,k,mode]=30001;continue
                gap[j,k,mode]=u.x_advance+w.x_offset-u.x_offset+int(dist[k])
    np.savez_compressed(out/(file.stem+'.npz'),widths=widths,chars=np.asarray(chars),gids=np.asarray(gids),gap=gap)
    return dict(face=file.stem,hash=hashlib.sha256(file.read_bytes()).hexdigest(),characters=n,shapings=n*n*2,
                substitutedOrRaised=sub,adjustments=int((gap[:,:,0]!=gap[:,:,1]).sum()),negative=[int((gap[:,:,i]<0).sum()) for i in (0,1)])
if __name__=='__main__':
    src,out=map(Path,sys.argv[1:3]);out.mkdir(exist_ok=True,parents=True)
    records=[]
    with ProcessPoolExecutor(max_workers=int(sys.argv[3]) if len(sys.argv)>3 else 4) as pool:
        for row in pool.map(worker,[(f,out) for f in sorted(src.glob('*.otf'))]):
            print(row,flush=True);records.append(row)
    (out/'report.json').write_text(json.dumps(dict(harfbuzz=hb.version_string(),freetype=ft.version(),ppem=500,faces=records),indent=2))

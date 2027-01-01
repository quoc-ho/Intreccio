"""Stress builds at sizes high enough to trigger FreeType gray raster overflow."""
import sys,csv
from pathlib import Path
import freetype as ft
import cairocffi as cairo
import ctypes
from fontTools.ttLib import TTFont
from fontTools.pens.cairoPen import CairoPen
from fontTools.pens.boundsPen import BoundsPen

def verify(folder,dst,include_cairo):
    sizes=(8,10,13,16,21,28,37,42,64,120,160,279,320,384,448,512,640,720,900,960,992,1000,1024,1100)
    names = ['u1D72B.eb','u1D6B7.eb','uni2B19','u1D72B','u1D6B7','uni2B18']
    names += ['uni23D'+side+'.'+suffix for side in ('E','F')
              for suffix in ('lft','rt','md','ex','h12','h13','h15','h18','h19','h20')]
    with open(dst,'w') as f:
        out=csv.writer(f)
        out.writerow('face glyph ppem renderer mode width height status'.split())
        for p in sorted(folder.glob('IntreccioMath*.otf')):
            t=TTFont(p);gs=t.getGlyphSet()
            library='FreeType '+'%d.%d.%d'%ft.version()
            face=ft.Face(str(p))
            for g in names:
                pen=BoundsPen(None);gs[g].draw(pen)
                x,y,r,z=pen.bounds
                for size in sizes:
                    face.set_pixel_sizes(0,size)
                    for fl,m in [(0,'hinted'),(ft.FT_LOAD_NO_HINTING,'unhinted')]:
                        try:
                            face.load_glyph(t.getGlyphID(g),ft.FT_LOAD_RENDER|ft.FT_LOAD_NO_BITMAP|fl)
                            bm=face.glyph.bitmap
                            status='pass' if bm.width and bm.rows else 'empty'
                            out.writerow([p.stem,g,size,library,m,bm.width,bm.rows,status])
                        except ft.FT_Exception as e:
                            out.writerow([p.stem,g,size,library,m,'','',str(e)])
                    if include_cairo:
                        ratio=size/t['head'].unitsPerEm
                        w=int((r-x)*ratio)+5;h=int((z-y)*ratio)+5
                        buf=cairo.ImageSurface(cairo.FORMAT_A8,w,h);ctx=cairo.Context(buf)
                        ctx.translate(2-x*ratio,2+z*ratio);ctx.scale(ratio,-ratio)
                        cp=CairoPen(gs,ctx);gs[g].draw(cp);ctx.fill()
                        pixels=bytes(buf.get_data())
                        out.writerow([p.stem,g,size,'Cairo '+cairo.cairo_version_string(),'unhinted',w,h,'pass' if pixels.strip(b'\0') else 'empty'])
            f.flush()
            print(p.stem,library,flush=True)

if __name__=='__main__':verify(Path(sys.argv[1]),Path(sys.argv[2]),'--cairo' in sys.argv)

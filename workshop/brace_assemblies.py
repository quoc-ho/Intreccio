"""Inspect built horizontal braces. Use workshop/requirements.txt for raster tests.

python workshop/brace_assemblies.py build/otf
Run geometry, normal or high separately with --mode.
"""
from argparse import ArgumentParser
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen


def parts(tt):
    variants=tt['MATH'].table.MathVariants
    for g in ('uni23DE','uni23DF'):
        i=variants.HorizGlyphCoverage.glyphs.index(g)
        parts=variants.HorizGlyphConstruction[i].GlyphAssembly.PartRecords
        assert [p.glyph for p in parts]==[g+'.'+s for s in ('lft','ex','md','ex','rt')]
        assert [p.PartFlags for p in parts]==[0,1,0,1,0]
        for p in parts:
            assert p.FullAdvance==tt['hmtx'][p.glyph][0]
        yield g,parts,variants.MinConnectorOverlap


def connectors(tt,glyph):
    pen=RecordingPen()
    tt.getGlyphSet()[glyph].draw(pen)
    lines=[]
    for op,pts in pen.value:
        if op=='moveTo':
            start=prev=pts[0]
            continue
        end=start if op=='closePath' else pts[-1]
        if op in ('closePath','lineTo') and abs(end[0]-prev[0])>=900:
            assert prev[1]==end[1],(glyph,prev,end)
            lines.append((min(prev[0],end[0]),max(prev[0],end[0]),end[1]))
        prev=end
    return lines


def geometry(tt):
    joins=0
    for name,records,minimum in parts(tt):
        l,e,c,f,r=records
        outlines={p.glyph:connectors(tt,p.glyph) for p in records}
        for repeats in (0,1,3):
            seq=[l]+[e]*repeats+[c]+[f]*repeats+[r]
            for overlap in (minimum,80,500):
                origin=0
                for a,b in zip(seq,seq[1:]):
                    assert minimum<=overlap<=min(a.EndConnectorLength,b.StartConnectorLength)
                    right=origin+a.FullAdvance
                    left=right-overlap
                    def levels(p,x):
                        return sorted(y for u,v,y in outlines[p.glyph] if x+u<=left and x+v>=right)
                    lo=levels(a,origin)
                    hi=levels(b,left)
                    assert lo==hi and len(lo)==2 and lo[1]-lo[0]==64,(name,a.glyph,b.glyph,lo,hi)
                    joins+=1
                    origin=left
    return joins


def raster(tt,font,ppems):
    import freetype as ft
    import ctypes
    face=ft.Face(str(font))
    tests=0
    for name,records,_ in parts(tt):
        for ppem in ppems:
            face.set_pixel_sizes(0,ppem)
            for flags in (0,ft.FT_LOAD_NO_HINTING|ft.FT_LOAD_NO_BITMAP):
                for i in range(13,21):
                    g=name+'.h'+str(i)
                    try:
                        face.load_glyph(tt.getGlyphID(g),flags|ft.FT_LOAD_RENDER)
                    except ft.FT_Exception as e:
                        raise AssertionError((font,g,ppem,flags,str(e))) from e
                    tests+=1
                samples=set()
                for p in records[:3]+records[-1:]:
                    try:
                        face.load_glyph(tt.getGlyphID(p.glyph),flags|ft.FT_LOAD_RENDER)
                    except ft.FT_Exception as e:
                        raise AssertionError((font,p.glyph,ppem,flags,str(e))) from e
                    glyph=face.glyph
                    bitmap=glyph.bitmap
                    raw=ctypes.string_at(bitmap._FT_Bitmap.buffer,bitmap.pitch*bitmap.rows)
                    # Compare the vertical pixel profile in the constant portion
                    # of each join, allowing any absolute CFF baseline offset.
                    points=[]
                    if p.StartConnectorLength:points.append(250)
                    if p.EndConnectorLength:points.append(p.FullAdvance-250)
                    for x in points:
                        column=round(x*ppem/1000)-glyph.bitmap_left
                        assert 0<=column<bitmap.width
                        sample=tuple((glyph.bitmap_top-i,v) for i,v in enumerate(raw[column::bitmap.pitch]) if v)
                        assert sample
                        samples.add(sample)
                    tests+=1
                assert len(samples)==1,(name,ppem,flags,samples)
    return tests


def check(font,mode='all'):
    report=[]
    with TTFont(font) as tt:
        if mode in ('geometry','all'):
            report.append(('joins',geometry(tt)))
        if mode in ('normal','all'):
            report.append(('normal',raster(tt,font,(10,13,20,42,67,117))))
        if mode in ('high','all'):
            report.append(('high',raster(tt,font,(320,279,294,600,720,1024))))
    return report


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path,nargs='?',default=Path('build/otf'))
    parser.add_argument('--mode',choices=['all','geometry','normal','high'],default='all')
    args=parser.parse_args()
    for cut in ('','Caption','Subhead','Display'):
        font=args.folder/('IntreccioMath'+cut+'-Regular.otf')
        print(font.name,check(font,args.mode))

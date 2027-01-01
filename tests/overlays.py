"""Read the staged fonts in HarfBuzz with and without GPOS mark positioning."""
from functools import lru_cache
from math import floor, ceil
import sys
from pathlib import Path
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
import unicodedata as ud
SPECIAL = (0x20d2,0x20e5,0x20e6,0x20e9,0x20ea)
def check(path,baseline=None):
    t=TTFont(path)
    font=hb.Font(hb.Face(path.read_bytes()))
    gs=t.getGlyphSet()
    widths=t['hmtx'].metrics
    cmap=t.getBestCmap()
    marks={k for k in cmap if ud.combining(chr(k))==1}|{0x20e9}
    tab=t['MATH'].table.MathGlyphInfo.MathTopAccentAttachment
    axes={g:row.Value for g,row in zip(tab.TopAccentCoverage.glyphs,tab.TopAccentAttachment)}
    if baseline:
        ref=TTFont(baseline/path.name)
        for tag in ['CFF ','hmtx','cmap','GDEF','GSUB','MATH']:
            if tag == 'MATH':
                sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
                from delimiter_metrics import compare
                compare(ref,t)
            else:
                assert t.reader[tag]==ref.reader[tag], (path,tag)
    @lru_cache(None)
    def box(n):
        p=BoundsPen(gs);gs[n].draw(p)
        l,b,r,u=p.bounds
        return floor(l),floor(b),ceil(r),ceil(u)
    def shape(tx,k,script='math',active=True):
        b=hb.Buffer();b.add_str(tx);b.guess_segment_properties();b.script=script
        hb.shape(font,b,{'ssty':k,'mark':active})
        return [(t.getGlyphName(i.codepoint),p.x_advance,p.x_offset,p.y_offset)
                for i,p in zip(b.glyph_infos,b.glyph_positions)]
    for cp in SPECIAL:
        assert widths[cmap[cp]][0]>0
        assert shape(chr(cp),0)==shape(chr(cp),0,active=False)
    seen=0
    for script,k in [('latn',0),('grek',0),('math',0),('math',1),('math',2)]:
        for cp in sorted(marks):
            m=chr(cp)
            for base in 'xXβαδ𝑥𝜁𝒘𝑓𝑖ωℓW4π=+−⋆≤∩':
                seq='⟨'+base+m+'⟩'
                run=shape(seq,k,script)
                old=shape(seq,k,script,False)
                if len(run)!=4:
                    assert cp==0x338 and run==old,(seq,run)
                    continue
                assert run[0]==old[0] and run[3]==old[3]
                (prev,pw,px,_),(g,w,dx,dy),(name,mw,x,y),(nxt,_,nx,_)=run
                assert name==cmap[cp] and mw==0, (path,seq,k,run)
                l,b,r,u=box(g); a,v,c,tall=box(name)
                center=round((l+r)/2)
                if cp==0x20e9:
                    assert y+v==u+53,(path,seq,k,run)
                    center=axes.get(g,center)
                else:
                    assert y+round((v+tall)/2)==round((b+u)/2),(path,seq,k,run)
                assert w+x-dx+round((a+c)/2)==center,(path,seq,k,run)
                assert w+x+a+pw-px-box(prev)[2]>=12
                assert nx+box(nxt)[0]-(x+c)>=12
                seen+=1
            for seq in ('x'+m+'̂','x'+m+m,'x̂'+m,'W⃧+'+m,'+ι⃜+'+m,'𝑓x'+m+'𝑓'):
                assert shape(seq,k,script)==shape(seq,k,script,False), (path,seq,k,shape(seq,k,script))
    print(path.stem,seen,'positioned overlays and bridge checked')
    if baseline:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
        from clearance import remove_verified
        from math_accents import remove_checked
        for tt in (t,ref):
            remove_verified(tt,path.stem)
            remove_checked(tt)
        assert t['GPOS'].compile(t)==ref['GPOS'].compile(ref)
if __name__=='__main__':
    folder=Path(sys.argv[1])
    prior=Path(sys.argv[2]) if len(sys.argv)>2 else None
    for path in sorted(folder.glob('IntreccioMath*.otf')):
        check(path,prior)

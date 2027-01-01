"""Check actual CFF geometry, advances, GSUB and effective italic GPOS."""
import json,sys
from pathlib import Path
from hashlib import sha256
from io import BytesIO
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
import uharfbuzz as hb
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'src'))
from fit import targets
from pairs import mapped,positioned


def signature(gs,g):
    p=RecordingPen()
    gs[g].draw(p)
    path=[[op,[[float(x),float(y)] for x,y in pts]] for op,pts in p.value]
    return sha256(json.dumps(path,separators=(',',':')).encode()).hexdigest()


def exercise(root,web=False):
    frozen=json.loads((HERE/'approved.json').read_text())
    glyphs=controls=pairs=subs=0
    for name,expect in frozen.items():
        path=root/('web' if web else 'otf')/(name+('.woff2' if web else '.otf'))
        font=TTFont(path)
        gs=font.getGlyphSet()
        for g,(width,ref) in expect.items():
            assert font['hmtx'][g][0]==width,(name,g)
            assert signature(gs,g)==ref,(name,g,'changed contour')
            controls+=g=='c'
            glyphs+=g!='c'
        font.flavor=None
        data=BytesIO()
        font.save(data)
        live=hb.Font(hb.Face(data.getvalue()))
        assert [font.getGlyphName(i[0])for i in positioned(live,'Th',{})]==['T_h']
        assert [font.getGlyphName(i[0])for i in positioned(live,'Th',{'liga':False})]==['T','h']
        grid=targets(name)
        if not grid:continue
        # Exercise real shaping and the named glyph path independently.
        ascii={font.getBestCmap()[v]:chr(v) for v in range(48,123) if v in font.getBestCmap()}
        ascii['T_h']='Th'
        no_lig=mapped(font)
        for a,row in grid.items():
            for b,value in row.items():
                ids=[font.getGlyphID(g) for g in (a,b)]
                plain=''.join(chr(0xe000+i) for i in ids)
                actual=positioned(no_lig,plain,{})
                assert [p[0] for p in actual]==ids
                left,right=actual
                distance=left[1]+right[3]-left[3]-font['hmtx'][a][0]
                assert distance==value,(name,a,b,distance,value)
                text=ascii[a]+ascii[b]
                normal=positioned(live,text,{})
                if [p[0] for p in normal]==ids:
                    assert normal==actual,(name,text,normal,actual)
                else:
                    assert len(normal)==1 and 'T_h' not in (a,b),(name,text,normal)
                    subs+=1
                pairs+=1
    assert (glyphs,controls,pairs)==(80,8,1841)
    print('WOFF2' if web else 'OTF',glyphs,'drawings',controls,'controls',pairs,
          'pair targets',subs,'substituted by default')


if __name__=='__main__':
    root=Path(sys.argv[1])
    exercise(root)
    if (root/'web').exists():exercise(root,True)

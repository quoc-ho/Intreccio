"""Check italic eng in all cuts, including the complete incoming n fit."""
from pathlib import Path
import math, sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from pairs import mapped, positioned
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'src'))
from family import build, inventory
from ligatures import contact


def check(path):
    f = path.stem
    t = TTFont(path)
    spec = inventory()['bindings'][f+'/eng']
    assert spec['base']==f+'/n' and spec['method']=='italic eng'
    n, = build(spec['base'])
    part, = build(f+'/eng')
    z=part.rows
    hook = 'Writing.json#'+spec['bank']+'.j'
    assert hook in part.parents and 'Writing.json#axis' in part.parents
    assert all('dot' not in k and 'entry' not in k for k in part.parents)
    glyphs=t.getGlyphSet()
    pen=RecordingPen()
    glyphs['eng'].draw(pen)
    assert [[x for pt in ps for x in pt] for op,ps in pen.value if ps]==z
    i,j=contact(z)
    left,right=contact(n.rows)
    assert z[:i-1]==n.rows[:left-1] and z[j+2:]==n.rows[right+2:]
    for k in [i,j]:
        x,y = z[k-1][-2:]
        u,v = z[k]
        angle=math.degrees(math.atan((u-x)/(v-y)))
        assert abs(angle-10)<.001, (f,angle)
    assert t.getBestCmap()[0x14B]=='eng'
    names=t.getGlyphOrder()
    code=lambda g:chr(0xE000+t.getGlyphID(g))
    run=''.join(code(g)+code(other)+code('space') for g in names
                if t['hmtx'][g][0] and g!='fraction' for other in ['eng','n'])
    result=positioned(mapped(t),run,{'kern':True})
    assert len(result)==len(run)
    for i in range(0,len(result),6):
        a,b,_,c,d,_=result[i:i+6]
        assert a[0]==c[0] and a[1]+b[3]-a[3]>=c[1]+d[3]-c[3],(f,names[a[0]])
    print(f,len(result)//6,'incoming fits checked')


if __name__=='__main__':
    folder=Path(sys.argv[1])
    paths=sorted(folder.glob('Intreccio*Italic.otf'))
    assert len(paths)==8
    for path in paths:check(path)

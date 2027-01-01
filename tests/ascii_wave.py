"""Check the ASCII tilde across optical sizes, independently of math and accents."""
from pathlib import Path
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
import sys


def check(path):
    t=TTFont(path)
    cmap=t.getBestCmap()
    assert cmap[126]=='asciitilde' and len({cmap[cp] for cp in [126,0x2dc,0x303,0x223c]})==4
    p=RecordingPen()
    t.getGlyphSet()['asciitilde'].draw(p)
    levels=[]
    widths=[]
    for op,pts in p.value:
        if op=='closePath':
            continue
        if op=='lineTo':
            x,y=pts[0]
            assert y==prev[1]
            levels.append(y)
            widths.append(x-prev[0])
        prev=pts[-1]
    assert len(levels)==2 and levels[0]<levels[1]
    assert widths[0]==-widths[1] and widths[0]>0
    assert sum(op=='curveTo' for op,_ in p.value)==6
    return widths[0]


if __name__=='__main__':
    directory=Path(sys.argv[1])
    values=[check(directory/('Intreccio'+cut+'-Italic.otf'))
            for cut in ['Caption','','Subhead','Display']]
    assert all(x>y for x,y in zip(values,values[1:]))
    print('ASCII tilde cut widths',*values)

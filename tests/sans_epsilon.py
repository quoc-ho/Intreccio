"""Inspect both mathematical sans lunate symbols across all twenty faces."""
from pathlib import Path
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

def boundary(font, cp):
    name=font.getBestCmap()[cp]
    pen=RecordingPen()
    font.getGlyphSet()[name].draw(pen)
    return [list(q for p in pts for q in p) for _,pts in pen.value if pts]

def relative(rows):
    x,y=rows[0]
    return tuple(tuple(v-(x if i%2==0 else y) for i,v in enumerate(r)) for r in rows)

def tongue(rows):
    result=[(a[-2:],b,c,d) for a,b,c,d in zip(rows,rows[1:],rows[2:],rows[3:])
            if len(b)==len(c)==len(d)==2 and a[-1]==b[1] and
            b[0]-a[-2]>120 and a[-1]<d[1]<c[1] and d[0]<b[0]<c[0]]
    return result

def main(folder):
    cuts={}
    count=0
    for file in sorted(folder.glob('Intreccio*.otf')):
        with TTFont(file) as font:
            cut=file.name.split('-')[0].replace('Math','')
            for letter,lunate,model in [(0x1D774,0x1D78A,0x1D6DC),(0x1D7AE,0x1D7C4,0x1D750)]:
                main=boundary(font,letter)
                symbol=boundary(font,lunate)
                assert relative(main)!=relative(symbol), (file.name,hex(letter))
                (a,b,c,d),=tongue(symbol)
                (i,j,k,l),=tongue(boundary(font,model))
                assert (d[1]-a[1],c[0]-b[0],c[1]-b[1])==(l[1]-i[1],k[0]-j[0],k[1]-j[1])
                lip=[r[-1] for r in symbol if r[-1]>c[1] and r[-2]>b[0]-5]
                assert min(lip)-c[1]>=46, (file.name,hex(lunate))
                assert relative(symbol)==cuts.setdefault((cut,lunate),relative(symbol))
                count+=1
    assert len(cuts)==8 and count==40, (len(cuts),count)
    print(count,'sans lunate symbols preserve the Greek end cut across the four optical sizes')

if __name__=='__main__':
    main(Path(sys.argv[1]))


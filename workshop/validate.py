"""Assert all compiled outlines equal independently assembled authored contours exactly."""
from tree import *
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
def compiled(tt,gs,g):
    p=RecordingPen();gs[g].draw(p);curves=[]
    for op,pts in p.value:
        if op=='moveTo':curves.append([])
        if op=='closePath':continue
        curves[-1].append([v for pt in pts for v in pt])
    return curves
def check(data,folder):
    F,P=data[:2]
    for name,c,s in spec():
        path=folder/'otf'/(name+'.otf');tt=TTFont(path,checkChecksums=2)
        G=F[name];gs=tt.getGlyphSet()
        assert list(G)==tt.getGlyphOrder()
        if s!='Math':
            web=TTFont(folder/'web'/(name+'.woff2'))
            for tag in tt.reader.keys():
                if tag!='head':assert tt.reader[tag]==web.reader[tag],(name,tag)
        for g,(w,pieces) in G.items():
            assert tt['hmtx'][g][0]==w
            outlines=compiled(tt,gs,g)
            assert len(outlines)==len(pieces),(name,g)
            for (src,x,y),r in zip(pieces,outlines):
                target=translate(P[src],x,y)
                assert target==r,(name,g,src,target[:5],r[:5])
        print(name,len(G),digest(path),flush=True)
if __name__=='__main__':check(pickle.load(open(sys.argv[1],'rb')),Path(sys.argv[2]))

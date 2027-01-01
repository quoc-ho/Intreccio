"""Native intersections beyond the usual half-coverage pair screen.

Reuse the 500-ppem measurements solely to recover positions for pruning.
For a pair in the same horizontal row, a positive gap between the bounding
boxes rules out overlap. Re-shape and intersect every remaining pair missed
by ink_pairs.py. The same substitution and vertical-position exclusions
apply. Pass the compiled OTF directory, pairs.py results and a CSV path.
"""
import csv, sys, hashlib, json
from pathlib import Path
from functools import lru_cache
import pathops
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.transformPen import TransformPen
from fontTools.misc.transform import Transform
import uharfbuzz as hb
from pairs import profiles


def inspect(path, folder, writer):
    with np.load(folder / (path.stem+'.npz')) as values:
        gap,chars,gids=(values[k] for k in ('gap','chars','gids'))
    left,right=profiles(path,gids.tolist())
    font=TTFont(path)
    order=font.getGlyphOrder()
    gs=font.getGlyphSet()
    hbfont=hb.Font(hb.Face(path.read_bytes()))
    buf=hb.Buffer()

    @lru_cache(4000)
    def shape(i,x=0):
        pen=pathops.Path()
        gs[order[gids[i]]].draw(TransformPen(pen.getPen(),Transform().translate(x,0)))
        return pen

    boxes=np.array([shape(i).bounds for i in range(len(gids))])
    l,b,r,t=boxes.T
    checked=hits=0
    for i,c in enumerate(chars):
        advance=gap[i,:,1]-(left-right[i]).min(axis=1)
        valid=(gap[i,:,1]<30000) & (gap[i].min(axis=1)>8)
        possible=valid & (r[i]>advance+l) & (t[i]>b) & (b[i]<t)
        for j in np.flatnonzero(possible):
            buf.reset()
            buf.add_codepoints([int(c),int(chars[j])])
            buf.guess_segment_properties()
            hb.shape(hbfont,buf,{'kern':True})
            u,v=buf.glyph_positions
            dx=u.x_advance+v.x_offset-u.x_offset
            assert dx==advance[j] and v.y_offset==u.y_offset
            checked+=1
            area=abs(pathops.op(shape(i),shape(j,dx),pathops.PathOp.INTERSECTION).area)
            if area>0:
                hits+=1
                writer.writerow([path.stem,order[gids[i]],order[gids[j]],int(c),int(chars[j]),dx,gap[i,j,1],area])
    return checked,hits


if __name__=='__main__':
    otf,folder,out=map(Path,sys.argv[1:4])
    with out.open('w') as stream:
        w=csv.writer(stream)
        w.writerow('face first second cp1 cp2 advance screenGap area'.split())
        for row in json.loads((folder/'report.json').read_text())['faces']:
            path=otf/(row['face']+'.otf')
            assert hashlib.sha256(path.read_bytes()).hexdigest()==row['hash']
            print(path.stem,*inspect(path,folder,w),flush=True)
            stream.flush()

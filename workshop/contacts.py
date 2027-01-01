"""Confirm close pair candidates directly on the two placed cubic paths.

Run after pairs.py with the same fonts. Reapply HarfBuzz positions, including
both offsets, and intersect visible ink using nonzero winding in design units.
"""
import csv, hashlib, json, sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.transformPen import TransformPen
from fontTools.misc.transform import Transform
import numpy as np
import pathops
import uharfbuzz as hb

def inspect(path, folder, limit, writer):
    name=path.stem
    with np.load(folder/(name+'.npz')) as data:
        gap=data['gap']
        gids=data['gids']
        chars=data['chars']
    close=np.argwhere(gap[:,:,1]<=limit)
    if not len(close):return 0,0
    tt=TTFont(path)
    gs=tt.getGlyphSet()
    names=tt.getGlyphOrder()
    font=hb.Font(hb.Face(path.read_bytes()))
    def draw(i,x,y):
        p=pathops.Path()
        gs[names[gids[i]]].draw(TransformPen(p.getPen(),Transform().translate(x,y)))
        return p
    hits=0
    for i,j in close:
        b=hb.Buffer()
        b.add_codepoints([int(chars[i]),int(chars[j])])
        b.guess_segment_properties()
        hb.shape(font,b,{'kern':True})
        assert [v.codepoint for v in b.glyph_infos]==[gids[i],gids[j]]
        u,w=b.glyph_positions
        dx=u.x_advance+w.x_offset-u.x_offset
        dy=u.y_advance+w.y_offset-u.y_offset
        area=pathops.op(draw(i,0,0),draw(j,dx,dy),pathops.PathOp.INTERSECTION).area
        hits+=area>0
        writer.writerow((name,names[gids[i]],names[gids[j]],chr(chars[i]),chr(chars[j]),
                          gap[i,j,1],gap[i,j,0],round(area,5),dx,dy))
    return len(close),hits

def main(otf,folder,limit=8):
    checks=hits=0
    with (folder/'close-screen.csv').open('w',newline='') as f:
        wr=csv.writer(f)
        wr.writerow('face first second a b observed kern_off ink_overlap dx dy'.split())
        for record in json.loads((folder/'report.json').read_text())['faces']:
            path=otf/(record['face']+'.otf')
            assert hashlib.sha256(path.read_bytes()).hexdigest()==record['hash']
            c,h=inspect(path,folder,limit,wr)
            checks+=c
            hits+=h
    print(checks,'candidate pairs,',hits,'positive-area intersections with kerning on')
    if hits:raise SystemExit(1)

if __name__=='__main__':main(*map(Path,sys.argv[1:3]))

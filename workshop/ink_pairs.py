"""Test native ink for the close pairs with kerning disabled or enabled.

Requires pairs.py results. A hit with kerning disabled is meaningful as an
overhang but does not by itself warrant changing an advance. Re-run in the
actual text script with substitutions and positioning enabled.
"""
import csv, gzip, hashlib, json, sys
from collections import Counter
from functools import lru_cache
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.transformPen import TransformPen
from fontTools.misc.transform import Transform
import numpy as np
import pathops
import uharfbuzz as hb

def measure(path,folder,writer,limit):
    name=path.stem
    with np.load(folder/(name+'.npz')) as data:
        gap=data['gap']; chars=data['chars']; gids=data['gids']
    order=TTFont(path);gs=order.getGlyphSet();names=order.getGlyphOrder()
    hbfont=hb.Font(hb.Face(path.read_bytes()))
    stats=Counter()
    @lru_cache(10000)
    def part(gid,x,y):
        p=pathops.Path()
        gs[names[gid]].draw(TransformPen(p.getPen(),Transform().translate(x,y)))
        return p
    @lru_cache(150000)
    def contact(a,c,x,y):
        return abs(pathops.op(part(a,0,0),part(c,x,y),pathops.PathOp.INTERSECTION).area)
    buf=hb.Buffer()
    for i,j in np.argwhere(np.min(gap,axis=2)<=limit):
        a,c=int(gids[i]),int(gids[j])
        r=[]
        for mode in (0,1):
            buf.reset();buf.add_codepoints([int(chars[i]),int(chars[j])]);buf.guess_segment_properties()
            hb.shape(hbfont,buf,{'kern':bool(mode)})
            assert [v.codepoint for v in buf.glyph_infos]==[a,c]
            u,w=buf.glyph_positions
            dx=u.x_advance+w.x_offset-u.x_offset
            dy=u.y_advance+w.y_offset-u.y_offset
            area=contact(a,c,dx,dy)
            if area>0:
                stats['on' if mode else 'off']+=1
                if area>=1:stats['on_ge1' if mode else 'off_ge1']+=1
            r.extend((gap[i,j,mode],dx,dy,round(area,6)))
        writer.writerow((name,names[a],names[c],f'U+{chars[i]:04X}',f'U+{chars[j]:04X}',*r))
        stats['screened']+=1
    return dict(stats)

def run(otf,folder,limit=8):
    stats={}
    records=json.loads((folder/'report.json').read_text())['faces']
    with gzip.open(folder/'contacts.csv.gz','wt',compresslevel=5) as output:
        wr=csv.writer(output)
        wr.writerow('face first second cp1 cp2 offGap offX offY offArea onGap onX onY onArea'.split())
        for row in records:
            path=otf/(row['face']+'.otf')
            assert hashlib.sha256(path.read_bytes()).hexdigest()==row['hash']
            stats[path.stem]=measure(path,folder,wr,limit)
            print(path.stem,stats[path.stem],flush=True)
    (folder/'contacts.json').write_text(json.dumps(stats,indent=2))
    if any(r.get('on',0) for r in stats.values()):raise SystemExit('Kerned overlaps require inspection')
if __name__=='__main__':run(*map(Path,sys.argv[1:3]))

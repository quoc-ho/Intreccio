"""Render complete CFFs under FreeType at a lattice of subpixel phases.

Each record covers one drawing / size / hinting mode. Empty glyphs are kept.
Min/max concern the full 2-D phase lattice. A component count is a signal,
not a missing-stroke diagnosis. Uses the normal grayscale FreeType target.
"""
import argparse, hashlib, csv, ctypes, gzip, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from freetype import (Face,Vector,Matrix,FT_LOAD_RENDER,FT_LOAD_NO_HINTING,FT_LOAD_NO_BITMAP,
                      FT_LOAD_NO_AUTOHINT,version)
from fontTools.ttLib import TTFont
import numpy as np
from scipy.ndimage import label

def run(args):
    path,folder,grid,check=args
    face=Face(str(path))
    tt=TTFont(path)
    names=tt.getGlyphOrder()
    cut=next((x for x in ['Caption','Subhead','Display'] if x in path.stem),'Body')
    pt={'Caption':7.5,'Body':10,'Subhead':16,'Display':28}[cut]
    sizes=sorted({7,8,9,10,11,12,13,14,16,18,20,24,28,32,round(pt*96/72),round(pt*144/72),round(pt*300/72)})
    offsets=[Vector(x*64//grid,y*64//grid) for x in range(grid) for y in range(grid)]
    unit=Matrix(65536,0,0,65536); rendered=0
    n=0
    with gzip.open(folder/(path.stem+'.csv.gz'),'wt',compresslevel=2) as out:
        w=csv.writer(out)
        w.writerow('gid glyph ppem hints min_ink mean_ink max_ink min_peak min_islands max_islands lost_phases hash'.split())
        for size in sizes:
            face.set_pixel_sizes(0,size)
            for gid,name in enumerate(names):
                if check and (path.stem+'/'+name) not in check:continue
                for hints in (1,0):
                    flags=FT_LOAD_RENDER|FT_LOAD_NO_BITMAP|FT_LOAD_NO_AUTOHINT
                    if not hints:flags|=FT_LOAD_NO_HINTING
                    codes=hashlib.sha256()
                    masses=[];peaks=[];components=[]
                    for v in offsets:
                        face.set_transform(unit,v)
                        face.load_glyph(gid,flags)
                        glyph=face.glyph;bm=glyph.bitmap
                        nrows=bm.rows;stride=bm.pitch
                        raw=ctypes.string_at(bm._FT_Bitmap.buffer,nrows*stride)
                        codes.update(('%s,%s,%s,%s:'%(glyph.bitmap_left,glyph.bitmap_top,stride,nrows)).encode())
                        codes.update(raw)
                        if raw:
                            a=np.frombuffer(raw,dtype='uint8').reshape((nrows,stride))[:,:bm.width]
                            masses.append(int(a.sum()))
                            peaks.append(int(a.max()))
                            components.append(label(a>=64,structure=np.ones((3,3),dtype=bool))[1])
                        else:
                            masses.append(0);peaks.append(0);components.append(0)
                        rendered+=1
                    w.writerow((gid,name,size,hints,min(masses),round(sum(masses)/len(masses),2),max(masses),
                                min(peaks),min(components),max(components),masses.count(0),codes.hexdigest()[:24]))
                    n+=1
    return dict(face=path.stem,pt=pt,ppem=sizes,rows=n,rendered=rendered,sha256=hashlib.sha256(path.read_bytes()).hexdigest())

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('otf',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--grid',type=int,default=3)
    p.add_argument('--jobs',type=int,default=3)
    p.add_argument('--instances',type=Path,help='optional newline list of PostScript/glyph keys')
    a=p.parse_args()
    check=set(a.instances.read_text().splitlines()) if a.instances else None
    a.out.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=a.jobs) as workers:
        trials=[]
        for row in workers.map(run,[(file,a.out,a.grid,check) for file in sorted(a.otf.glob('*.otf'))]):
            trials.append(row)
            print(row['face'],row['rendered'],flush=True)
    (a.out/'engine.json').write_text(json.dumps(dict(freetype=version(),grid=a.grid,faces=trials),indent=2))

"""Produce a paired plate book and delta.csv for two full Intreccio builds.

Use identical face names. Keep every original GID and account for additions. Each pair keeps its original relative
position and a common scale. A change in drawing commands warrants inspection
even when equivalent geometry survives a contour rotation or segmentation.
The structural comparison is in reconcile.py. Report inspection separately
with ledger.py. Reuse a previous plate map only for identical changed IDs.
"""
from pathlib import Path
from collections import Counter, defaultdict
import argparse
import csv
import json
import pymupdf as pdf
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen

PLUM = (0.45, 0.09, 0.21)


def record(gs, glyph):
    p = RecordingPen()
    gs[glyph].draw(p)
    return p


def draw(page, pen, x, y, scale, gray):
    if not pen.value:
        return
    shape = page.new_shape()
    for op, args in pen.value:
        pts = [(x+px*scale, y-py*scale) for px,py in args]
        if op == 'moveTo':
            start = last = pts[0]
            continue
        if op == 'lineTo':
            shape.draw_line(last, pts[0])
        elif op == 'curveTo':
            shape.draw_bezier(last, *pts)
        elif op == 'closePath':
            if last != start:
                shape.draw_line(last,start)
            continue
        else:
            raise ValueError(op)
        last = pts[-1]
    shape.finish(fill=(gray,)*3, color=None, closePath=True)
    shape.commit()


def book(groups, out):
    if not groups:
        return
    assert sorted(groups) == list(range(1,len(groups)+1))
    with pdf.open() as doc:
        for number, entries in sorted(groups.items()):
            page = doc.new_page(width=1440, height=1112)
            page.insert_text((20,20),'INTRECCIO    /    COMPARISONS',fontname='hebo',fontsize=12,color=PLUM)
            page.insert_text((320,20),'Earlier at left, revised at right. Each pair shares an origin and scale. Sizes are points per em.',fontsize=10)
            page.insert_text((1363,20),f'{number} / {len(groups)}',fontsize=10)
            cols = 3 if len(entries)<=12 else 10
            rows = 4 if cols==3 else 12
            assert len(entries)<=rows*cols
            w,h = 1400/cols,1068/rows
            for i,(face,name,p,q) in enumerate(entries):
                x=20+w*(i%cols)
                y=32+h*(i//cols)
                page.draw_line((x,y),(x+w-4,y),color=(.85,.78,.77),width=.45)
                bounds=BoundsPen(None)
                for pen in (p,q):
                    pen.replay(bounds)
                l,b,r,t=bounds.bounds or (0,0,1,1)
                scale=min((w/2-9)/max(1,r-l),(h-22)/max(1,t-b),.24 if cols==3 else .096)
                for j,pen in enumerate((p,q)):
                    draw(page,pen,x+w*(.25+j/2)-(l+r)*scale/2,y+(h-15+(b+t)*scale)/2,scale,.28 if not j else .0)
                cut=face.split('-')[0].replace('Intreccio','').replace('Math','') or 'Body'
                style='M' if 'Math' in face else ''.join(c for c in face.split('-')[1] if c.isupper())
                text=f'{cut[0]}/{style}    {name}'
                size=min(11 if cols==3 else 8,(w-34)/pdf.get_text_length(text,fontsize=1))
                page.insert_text((x+2,y+h-6),text,fontsize=size,color=PLUM)
                page.insert_text((x+w-26,y+h-6),f'{scale*1000:.1f}',fontsize=7)
        doc.set_metadata(dict(title='Intreccio | Paired drawings'))
        doc.save(out/'Intreccio-Drawings.pdf', deflate=True, garbage=4)


def compare(before, after, out, page_map=None):
    out.mkdir(parents=True,exist_ok=True)
    index=None
    if page_map:
        with page_map.open(newline='') as f:
            index={r['instance']:int(r['proof']) for r in csv.DictReader(f) if r['proof']}
    groups=defaultdict(list)
    summary={}
    roots=[p/'otf' for p in (before,after)]
    names=sorted(p.name for p in roots[0].glob('*.otf'))
    assert names and names==sorted(p.name for p in roots[1].glob('*.otf'))
    seen=0
    with (out/'delta.csv').open('w',newline='') as stream:
        w=csv.writer(stream)
        w.writerow('instance gid outline cff advance lsb beforeLSB afterLSB beforeWidth afterWidth proof'.split())
        for filename in names:
            face=Path(filename).stem
            counts=Counter()
            with TTFont(roots[0]/filename) as a, TTFont(roots[1]/filename) as b:
                from baseline import prior_names
                prior = prior_names(a,b)
                assert a['head'].unitsPerEm==b['head'].unitsPerEm==1000
                ga,gb=a.getGlyphSet(),b.getGlyphSet()
                ca,cb=(f['CFF '].cff.topDictIndex[0].CharStrings for f in (a,b))
                for gid,name in enumerate(b.getGlyphOrder()):
                    old = prior[name]
                    rid=face+'/'+name
                    w0,l0=a['hmtx'][old]
                    w1,l1=b['hmtx'][name]
                    byte=ca[old].bytecode!=cb[name].bytecode
                    p,q=record(ga,old),record(gb,name)
                    changed=p.value!=q.value
                    plate=''
                    if changed or (w0,l0)!=(w1,l1):
                        plate=(seen//120+1) if index is None else index.pop(rid)
                        groups[plate].append((face,name,p,q))
                        seen+=1
                    counts.update(n=1,advance=int(w0!=w1),sidebearing=int(l0!=l1),outline=int(changed),cff=int(byte))
                    w.writerow([rid,gid,int(changed),int(byte),int(w0!=w1),int(l0!=l1),l0,l1,w0,w1,plate])
            print(face,dict(counts),flush=True)
            summary[face]=dict(counts)
    if index:
        raise ValueError('Stale proof entries '+str(list(index)[:5]))
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    book(groups,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for field in ('before','after','out','--page-map'):
        p.add_argument(field,type=Path)
    compare(**vars(p.parse_args()))

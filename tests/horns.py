"""Audit ownership, bowl and stem placement, and all Vietnamese tone forms."""
import sys
from pathlib import Path
from collections import Counter
from unicodedata import normalize
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from family import build,box,bounds
from sources import load


def check(folder):
    counts=Counter()
    used=Counter()
    recipes=load('Horns.json')
    for file in sorted(folder.glob('*.otf')):
        tt=TTFont(file)
        cmap=tt.getBestCmap()
        gs=tt.getGlyphSet()
        for cp,name in cmap.items():
            d=normalize('NFD',chr(cp))
            if d[0] not in 'OoUu' or '\u031b' not in d:continue
            for suf in ('','.sc'):
                g=name+suf
                if g not in gs:continue
                key=file.stem+'/'+g
                parts=build(key)
                base=build(file.stem+'/'+cmap[ord(d[0])]+suf)
                main,=[p for p in parts if any(a.startswith('Horns.json#') for a,*_ in p.spans)]
                k,=[a.split('#')[1] for a,*_ in main.spans if a.startswith('Horns.json#')]
                rec=recipes[k]
                assert rec['source'] in {p.id for p in base},(key,k)
                used[k]+=1
                donor=next(p for p in base if p.id==rec['source'])
                if d[0] in 'Uu':
                    assert rec['method']=='stem'
                    assert any(z=='stem and return' for a,b,c,z in main.spans)
                    assert sum(len(t)==6 for t in main.rows)>5
                else:
                    assert len([1 for a,b,c,z in main.spans if z=='outer bowl'])==2
                    counter,=[p for p in base if p!=donor]
                    assert any(p.rows==counter.rows for p in parts),key
                # Exact active outline equality including the accent. The
                # compiled OTF can express the final closing line implicitly.
                pen=RecordingPen()
                gs[g].draw(pen)
                outlines=[]
                for op,points in pen.value:
                    if op=='moveTo':outlines.append([])
                    if points:outlines[-1].append([v for pair in points for v in pair])
                assert outlines==[p.rows for p in parts],key
                counts[d[0].lower()]+=1
    assert used.keys()==recipes.keys() and len(used)==96
    assert counts==dict(o=336,u=336),counts
    print(len(used),'horn masters',dict(counts),'compiled instances')


if __name__=='__main__':check(Path(sys.argv[1]))

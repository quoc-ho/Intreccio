"""Replay the calibrated positions recorded in the construction index.

With respect to a glyph the matrix starts on the positioned contour.
With respect to a master it starts on the unplaced source. No geometry
is fitted to the output in this check.
"""
from pathlib import Path
from collections import Counter
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from family import build,inventory,transform,translate
from sources import contour
from figures import flipped


def replay():
    counts=Counter()
    for rid,spec in inventory()['bindings'].items():
        for part in build(rid):
            if not part.placement:
                continue
            donor,source,(sx,syx,sxy,sy,x,y),reverse=part.placement
            assert syx==0
            if donor:
                candidates=[p.rows for p in build(donor) if p.id==source]
                assert candidates,(rid,donor,source)
            else:
                candidates=[contour(source)[0]]
            def fits(before):
                after=(translate(before,x,y) if sx==sy==1 and not sxy
                       else transform(before,x,y,sx,sy,sxy))
                if reverse:
                    after=flipped(after)
                    if spec.get('implicit') and after[-1]==after[0]:
                        after.pop()
                return part.rows==after
            assert any(map(fits,candidates)), (rid,part.id,source)
            counts[spec['method']]+=1
            if reverse:counts['reverse']+=1
    for k in ('payload','double','marked','fax','reflection','turned t','letter group','copy','enclosed','reverse'):
        assert counts[k]>0, k
    print(dict(sorted(counts.items())))


if __name__=='__main__':
    replay()

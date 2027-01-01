"""Measure actual positions in the Latin/Greek math proof grid.

Use LuaHBTeX PDFs containing Intreccio CFFs with source GIDs as CIDs.
Distances are estimates, in thousandths of the smaller local em.
Negative values give minus the square root of common area in these units.
Rules and drawing commands in the PDF are outside this glyph test.
"""
from collections import Counter, defaultdict
import csv
from functools import lru_cache
from itertools import combinations
import json
import math
from pathlib import Path
import sys

import pymupdf as pdf
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
import shapely as sh
from shapely.affinity import affine_transform


@lru_cache(None)
def face(font):
    tt = TTFont(min(root.glob(font + '*.otf'), key=lambda p: len(p.stem)))
    return (tt.getGlyphSet(), tt.getGlyphOrder())

@lru_cache(None)
def geom(font, gid):
    gs, names = face(font)
    name = names[gid]
    pen = RecordingPen()
    gs[name].draw(pen)
    a = sh.Polygon()
    for op, points in pen.value:
        if op == 'moveTo':
            z = [points[0]]
        elif op == 'lineTo':
            z.extend(points)
        elif op == 'curveTo':
            x, y = z[-1]
            (a1, b), (c, d), (e, f) = points
            n = max(5, math.ceil(math.sqrt(2 * max(math.hypot(x - 2 * a1 + c, y - 2 * b + d), math.hypot(a1 - 2 * c + e, b - 2 * d + f)))))
            for j in range(1, n + 1):
                t = j / n
                s = 1 - t
                z.append((s ** 3 * x + 3 * t * s * s * a1 + 3 * t * t * s * c + t ** 3 * e, s ** 3 * y + 3 * t * s * s * b + 3 * t * t * s * d + t ** 3 * f))
        elif op == 'closePath':
            a = a.symmetric_difference(sh.Polygon(z).buffer(0))
    return (name, a, a.bounds)

def glyphs(page):
    for s in page.get_texttrace():
        font = s['font']
        size = s['size']
        if not font.startswith('Intreccio') or not size:
            raise ValueError(font)
        for c, gid, (x, y), _ in s['chars']:
            if gid < 0:
                continue
            name, a, box = geom(font, gid)
            if math.isnan(box[0]):
                continue
            x0, y0, x1, y1 = box
            yield (font, gid, x, -y, size, name, x + x0 * size / 1000, -y + y0 * size / 1000, x + x1 * size / 1000, -y + y1 * size / 1000)

@lru_cache(200000)
def gap(f, g, h, k, dx, dy, q):
    a = geom(f, g)[1]
    b = affine_transform(geom(h, k)[1], (q, 0, 0, q, dx, dy))
    d = a.distance(b)
    if not d:
        d = -math.sqrt(a.intersection(b).area)
    return round(d / min(1, q), 2)

def measure(a, b):
    f, g, x, y, u = a[:5]
    h, k, v, w, z = b[:5]
    return gap(f, g, h, k, round((v - x) * 1000 / u, 1), round((w - y) * 1000 / u, 1), round(z / u, 5))


def check(folder, cut, cases):
    counts = Counter()
    seen = set()
    with pdf.open(folder/(cut+'.pdf')) as book, (folder/(cut+'.csv')).open('w') as file:
        wr = csv.writer(file)
        wr.writerow('index type tex pair left right gap dx dy pg x y'.split())
        for page in book:
            # Grid cells are 10 by 6 em with a one em margin. Allow a
            # slight left overhang at the first letter of a formula.
            slots = defaultdict(list)
            for a in glyphs(page):
                # Some versions of amsart force a folio on the first sheet.
                if page.number == 0 and a[5] == "one" and -a[3] > .98*page.rect.height:
                    continue
                col = int((a[2]*82/page.rect.width-.65)/10)
                row = int((-a[3]*122/page.rect.height-.8)/6)
                assert 0 <= col < 8 and 0 <= row < 20, (page.number, col, row, a)
                slots[160*page.number+row*8+col].append(a)
            for i, letters in slots.items():
                seen.add(i)
                group,tex = cases[i]
                for a,b in combinations(letters,2):
                    threshold = min(a[4],b[4])*(.55 if group=='fn' else .35)
                    if max(a[6]-b[8],b[6]-a[8],a[7]-b[9],b[7]-a[9]) > threshold:
                        continue
                    v = measure(a,b)
                    if v < 45:
                        counts[group,'near'] += 1
                    if v <= 0:
                        counts[group,'collision'] += 1
                    pair = ''.join('M' if 'Math' in h[0] else 'T' for h in (a,b))
                    wr.writerow([i,group,tex,pair,a[5],b[5],v,round((b[2]-a[2])*1000/a[4],1),
                                 round((b[3]-a[3])*1000/a[4],1),page.number+1,
                                 round(a[2],1),round(-a[3],1)])
    assert seen == set(range(len(cases)))
    print(cut,len(seen),counts,flush=True)
    return sum(v for (kind,metric),v in counts.items() if metric=='collision')


if __name__ == '__main__':
    root,folder = map(Path,sys.argv[1:])
    cases = json.loads((folder/'cases.json').read_text())
    collisions = sum(check(folder,cut,cases) for cut in ['Body','Caption','Subhead','Display'])
    if collisions:
        raise SystemExit(f'Inspect {collisions} contacts in the CSV files.')

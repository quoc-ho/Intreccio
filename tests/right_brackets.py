"""Find and measure upper right brackets in the built upright faces.

The selector accepts any number of cubic spans and bridges short straight
segments. Match the top of the isolated base, including the raised letters.
Use --report to examine a previous directory even if the old drawing fails.
"""
import argparse
import csv
import math
import cmath
from pathlib import Path
import sys
from fontTools.ttLib import TTFont
from modulation import CUTS, ROOT, draw


def delta(a, b):
    return math.degrees(cmath.phase(b/a))


def parts(row):
    right = max(p[0].real for p in row)
    left = min(p[0].real for p in row)
    top = max(p[0].imag for p in row)
    bottom = min(p[0].imag for p in row)
    for i, q in enumerate(row):
        if len(q) == 2 or q[0].imag < top - .23*(top-bottom):
            continue
        if q[0].real < left + .51*(right-left):
            continue
        if abs(delta(1, q[1]-q[0])) > 9:
            continue
        turn = []
        for seg in row[i:] + row[:i]:
            if len(seg) == 2 and abs(seg[-1]-seg[0]) > 28:
                break
            if turn and abs(delta(turn[-1][-1]-turn[-1][-2], seg[1]-seg[0])) > 40:
                break
            turn.append(seg)
        else:
            continue
        if len(seg) != 2:
            continue
        v = seg[1]-seg[0]
        if v.imag < -45 and .15 < v.real/v.imag < .9:
            yield i, turn, seg


def measure(turn, line):
    length = total = corner = step = 0.
    checkpoints = []
    last = end = None
    for q in turn:
        if len(q) == 4:
            a, b, c, d = q
            x, y, z = b-a, c-b, d-c
            def speed(t):
                return 3*((1-t)**2*x + 2*t*(1-t)*y + t*t*z)
            start = (2000/3)*(x.conjugate()*y).imag/abs(x)**3
            finish = (2000/3)*(y.conjugate()*z).imag/abs(z)**3
        else:
            def speed(t):
                return q[1]-q[0]
            start = finish = 0.
        if last is not None:
            diff = delta(last, speed(0))
            corner = max(corner, abs(diff))
            total += diff
            step = max(step, abs(start-end))
        last, end = speed(0), finish
        checkpoints.append((length, total))
        for j in range(1, 1025):
            v = speed(j/1024)
            length += (abs(v)+abs(last))/2048
            total += delta(last, v)
            last = v
            checkpoints.append((length, total))
    def late(distance):
        where = length-distance
        for (l, a), (r, b) in zip(checkpoints, checkpoints[1:]):
            if l <= where < r:
                return abs(total-a-(b-a)*(where-l)/(r-l))
        return abs(total)
    return [length, total, corner, abs(delta(last, line[1]-line[0])),
            step, abs(end), late(5), late(10), late(20)]


def samples(folder):
    for cut in CUTS:
        for style in ['Regular', 'Bold', 'Math']:
            suffix = '' if cut == 'Body' else cut
            stem = ('IntreccioMath'+suffix+'-Regular' if style == 'Math'
                    else 'Intreccio'+suffix+'-'+style)
            with TTFont(folder/(stem+'.otf')) as tt:
                gs = tt.getGlyphSet()
                for bold in ([False, True] if style == 'Math' else [style == 'Bold']):
                    for size in (['', '.s', '.ss', '.sup'] if style == 'Math' else ['', '.sup']):
                        if bold and style == 'Math' and size == '.sup':
                            continue
                        group = []
                        for g in 'vwy':
                            if (size == '.sup' and (g == 'y' or bold and g == 'w')
                                    or size in ('.s', '.ss') and (g == 'y' or bold and g == 'w')
                                    or not size and cut in ('Body', 'Caption') and
                                    (g == 'y' or bold and g == 'w')):
                                continue
                            key = ('u1D4'+{'v':'2F','w':'30','y':'32'}[g]
                                   if style == 'Math' and bold else g)+size
                            row = draw(gs[key])[0]
                            hits = list(parts(row))
                            if len(hits) != 1:
                                yield [cut, style, key, len(hits), *(['']*11), 'unmatched']
                                continue
                            i, turn, line = hits[0]
                            group.append(tuple(z-turn[0][0] for z in turn[0]))
                            vals = measure(turn, line)
                            _, _, corner, exit_angle, step, end, _, late, _ = vals
                            # Absolute and relative tests. Short raised turns have
                            # larger natural curvature for the same change in angle.
                            ok = (corner < 1 and exit_angle < .55 and step < 1
                                  and end < 3 and late < 3)
                            # The approved heavy Subhead y ends slightly faster.
                            # Keep a visible exception only for its exact opening
                            # and fall. A new shape requires a fresh decision.
                            known = (cut == 'Subhead' and bold and key in ('y', 'u1D432')
                                     and [[p-turn[0][0] for p in q] for q in turn] == [
                                         [0,30,76,76-50j],
                                         [76-50j,76-65j,72-90j,61-119j]]
                                     and exit_angle < .05 and late < 2.1)
                            state = 'pass' if ok else 'retained' if known else 'review'
                            yield [cut,style,key,1,i,len(turn),*[round(v,6) for v in vals],state]
                        if cut in ('Display','Subhead') and size == '' and len(set(group)) != 1:
                            yield [cut,style,'bold' if bold else 'regular',len(group),
                                   *(['']*11),'different openings']


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', nargs='?', type=Path, default=ROOT/'build/otf')
    p.add_argument('--report', action='store_true')
    a = p.parse_args()
    w = csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('cut style glyph matches start count length turn_deg corner_deg line_deg knot_per_em end_per_em last5_deg last10_deg last20_deg result'.split())
    failed = []
    for item in samples(a.folder):
        w.writerow(item)
        if item[-1] not in ('pass', 'retained'):
            failed.append(item[:3])
    if failed and not a.report:
        raise SystemExit(f'{len(failed)} bracket checks need review. First cases {failed[:5]}')

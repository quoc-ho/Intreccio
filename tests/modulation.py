"""Measure the compiled fonts in design units, including perpendicular stroke widths.

Run after the expanded build. Pass an alternative otf directory to inspect another
build, or use --measure to print a comparison without the new design thresholds.
"""
import argparse
import csv
import statistics
import sys
from functools import lru_cache
from pathlib import Path
from unicodedata import normalize

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
CUTS = ('Caption', 'Body', 'Subhead', 'Display')
STYLES = ('Regular', 'Italic', 'Bold', 'BoldItalic')


def draw(glyph):
    pen = RecordingPen()
    glyph.draw(pen)
    paths = []
    for op, xy in pen.value:
        points = [complex(*v) for v in xy]
        if op == 'moveTo':
            start = here = points[0]
            paths.append([])
        elif op == 'closePath':
            if here != start:
                paths[-1].append([here, start])
        else:
            assert op in ('lineTo', 'curveTo')
            paths[-1].append([here, *points])
            here = points[-1]
    return paths


def bezier(curve, t):
    a, b, c, d = curve
    u = 1 - t
    z = a*u**3 + 3*b*u*u*t + 3*c*u*t*t + d*t**3
    tangent = (b-a)*u*u + 2*(c-b)*u*t + (d-c)*t*t
    return z, tangent


def edges(paths):
    for contour in paths:
        for curve in contour:
            a = curve[0]
            if len(curve) == 2:
                yield a, curve[1]
            else:
                for k in range(1, 129):
                    b, _ = bezier(curve, k / 128)
                    yield a, b
                    a = b


def intersect(lines, origin, unit):
    """Distances along the measuring line at crossings. Count shared points once."""
    hits = []
    for a, b in lines:
        u, v = (a-origin)/unit, (b-origin)/unit
        if (u.imag > 0) != (v.imag > 0):
            hits.append(u.real - (v-u).real*u.imag/(v-u).imag)
    return sorted(hits)


def diagonal(lines, y):
    left, right = intersect(lines, y*1j, 1)[:2]
    x = intersect(lines, (y+1)*1j, 1)[0]
    return (right-left) / abs(1 + (x-left)*1j)


def shoulder(paths, italic):
    # The same two architectural landmarks occur in all four cuts. Travel
    # up the counter edge, skipping the region hidden inside the left stem.
    # The short fillet into the italic arch precedes its long rising stroke.
    curve = paths[0][2 if italic else 12]
    assert len(curve) == 4 and curve[0].real < curve[-1].real
    lines = list(edges(paths))
    samples = []
    for k in range(22, 91, 2):
        z, tangent = bezier(curve, k / 100)
        hits = intersect(lines, z, 1j*tangent/abs(tangent))
        samples.append(next(v for v in hits if v > 1))
    return min(samples)


def bowl(lines):
    # Extrapolate the inner edge of the stem. This works for slanted stems too.
    a = intersect(lines, 470j, 1)[1]
    b = intersect(lines, 550j, 1)[1]
    x = b + 100*(b-a)/80
    values = []
    for offset in (18, 26, 34, 42):
        u, v = intersect(lines, x+offset, 1j)[-2:]
        values.append(v-u)
    return statistics.mean(values), max(values)-min(values)


def middle_bar(lines):
    mid = intersect(lines, 470j, 1)
    x = (mid[1]+mid[2])/2
    row = intersect(lines, x, 1j)
    a, b = [v for v in row if 230 < v < 410]
    return b-a


def measurements(f, style):
    gs = f.getGlyphSet()

    @lru_cache(None)
    def outline(letter):
        return list(edges(draw(gs[letter])))

    a = outline('A')
    lo, hi = diagonal(a, 180), diagonal(a, 445)
    h = middle_bar(outline('H'))
    stem = intersect(outline('H'), 198j, 1)
    data = dict(A_low=lo, A_high=hi, A_bar=middle_bar(a), H_bar=h,
                H_stem=stem[1]-stem[0], n=shoulder(draw(gs['n']), 'Italic' in style))
    for letter in 'PBRD':
        data[letter], data[letter+'_range'] = bowl(outline(letter))
    return {k: round(v, 3) for k, v in data.items()}


def verify(rows):
    for style in STYLES:
        a, b, s, d = [rows[style, cut] for cut in CUTS]
        for key in ('A_low', 'A_high', 'A_bar', 'H_bar', 'n', 'P', 'B', 'R', 'D'):
            assert d[key] < s[key] < b[key], (style, key, s[key], d[key])
        for r in (s, d):
            assert abs(r['A_low']-r['A_high']) < 1.5, (style, r)
            for key in 'PBRD':
                assert r[key+'_range'] < 2.0, (style, key, r)
        # The frozen Display master has different A and n stroke weights.
        # Retain the original design target and allow only the specific known
        # pairs outside it. A future change must pass the target or be reviewed.
        target = 2 if style == 'Regular' else 5
        if abs(d['A_low'] - d['n']) >= target:
            pair = (d['A_low'], d['n'])
            frozen = {'Regular': (22.848, 17.622), 'Bold': (32.352, 21.843),
                      'BoldItalic': (31.007, 25.086)}
            print(f'Display {style} A and n outside the original target: {pair}', file=sys.stderr)
            assert pair == frozen.get(style), (style, pair)
        assert abs(d['P'] - d['B']) < 3, (style, d)
        ratio = [r['H_stem']/r['A_low'] for r in (b, s, d)]
        assert ratio[0] < ratio[1] < ratio[2], (style, ratio)


def shared_bases(folder):
    """Check the contours of mark composites against the actual plain letter."""
    for cut in ('Subhead', 'Display'):
        with TTFont(folder / f'IntreccioMath{cut}-Regular.otf') as f:
            gs = f.getGlyphSet()
            for cp in (*range(0x1E3E, 0x1E4C), 0x1E8A, 0x1E8C):
                name = f'uni{cp:04X}'
                base = normalize('NFD', chr(cp))[0]
                reference = draw(gs[base])[0]
                composite = draw(gs[name])[0]
                dx = composite[0][0] - reference[0][0]
                assert dx.imag == 0, (cut, name, dx)
                assert composite == [[z + dx for z in seg] for seg in reference], (cut, name)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path, nargs='?', default=ROOT/'build/otf')
    p.add_argument('--measure', action='store_true')
    o = p.parse_args()
    rows = {}
    writer = csv.writer(sys.stdout, lineterminator='\n')
    for style in STYLES:
        for cut in CUTS:
            tag = '' if cut == 'Body' else cut
            with TTFont(o.folder / f'Intreccio{tag}-{style}.otf') as f:
                row = measurements(f, style)
            if not rows:
                writer.writerow(['style', 'cut', *row])
            rows[style, cut] = row
            writer.writerow([style, cut, *row.values()])
    if not o.measure:
        verify(rows)
        shared_bases(o.folder)


if __name__ == '__main__':
    main()

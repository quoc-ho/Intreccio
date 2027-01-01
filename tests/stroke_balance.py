"""Independent normal-width regression tests for the optical masters.

Run after build.py --opticals. Add --web to test the compiled web faces as well.
The probes use the original cubic segments. A horizontal scan line exaggerates
the apparent weight of diagonals, so the probes run normal to the stroke.
"""
import argparse
import math
import statistics
from pathlib import Path
from fontTools.misc.bezierTools import solveCubic
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]


def paths(font, name):
    pen = RecordingPen()
    font.getGlyphSet()[name].draw(pen)
    result = []
    for op, points in pen.value:
        if op == 'moveTo':
            first = at = complex(*points[0])
            row = []
        elif op == 'closePath':
            if at != first:
                row.append([at, first])
            result.append(row)
        elif op in ('lineTo', 'curveTo'):
            row.append([at, *(complex(*p) for p in points)])
            at = row[-1][-1]
        else:
            raise ValueError(op)
    return result


def relative(rows):
    origin = rows[0][0][0]
    return [[tuple(p-origin for p in seg) for seg in row] for row in rows]


def normal_width(seg, t, target):
    a, b = seg
    origin = a + t*(b-a)
    direction = (b-a) / abs(b-a)
    pts = [(z-origin) / direction for z in target]
    if len(pts) == 2:
        left, right = pts
        where = -left.real / (right-left).real
        assert -1.e-7 <= where <= 1.0000001
        return abs((left+where*(right-left)).imag)
    a, b, c, d = pts
    coef = (d-3*c+3*b-a, 3*(c-2*b+a), 3*(b-a), a)
    values = []
    for x in solveCubic(*(z.real for z in coef)):
        if 0 <= x <= 1:
            values.append(abs(sum(v*x**i for i, v in enumerate(coef[::-1])).imag))
    assert values, (seg, origin, target)
    return min(values)


def y_measure(r):
    # Use the long exposed side. Omit both the black fork and terminal flare.
    stem = max((q for q in r if len(q) == 2), key=lambda q: (q[1]-q[0]).imag)
    direction = (stem[1]-stem[0]) / abs(stem[1]-stem[0])
    is_bold = stem[0].imag < -120
    upper = r[16 if is_bold else 2]
    lower = r[r.index(stem) - (4 if is_bold else 6)]

    def sample(section, target):
        return [normal_width(stem, (y-stem[0].imag)/(stem[1]-stem[0]).imag, target)
                for y in section]

    upper_values = sample(range(162, 225, 2), upper)
    lower_values = sample(range(-106, -82) if is_bold else range(-68, -42), lower)
    tangent = (lower[0]-lower[1])/direction
    angle = abs(math.degrees(math.atan2(tangent.imag, tangent.real)))
    return statistics.mean(upper_values), statistics.mean(lower_values), angle


def test(folder, cut, ext):
    def load(style):
        math_font = style == 'Math'
        name = 'Intreccio' + ('Math' if math_font else '') + (cut if cut != 'Body' else '')
        return TTFont(folder / (name + '-' + ('Regular' if math_font else style) + '.' + ext))

    math_font = load('Math') if ext == 'otf' else None
    for style in ('Regular', 'Bold'):
        with load(style) as f:
            base_y = paths(f, 'y')
            for glyph in ('yacute', 'ydieresis', 'ycircumflex', 'uni1EF3', 'uni1EF5', 'uni1EF7', 'uni1EF9'):
                assert relative(paths(f, glyph)[:1]) == relative(base_y), (cut, style, glyph)
            if math_font:
                ref = 'y' if style == 'Regular' else 'u1D432'
                assert relative(paths(math_font, ref)) == relative(base_y)
            if cut in ('Subhead', 'Display'):
                a, b, angle = y_measure(base_y[0])
                assert abs(a-b) < 1.2 and angle < .18, (style, cut, a, b, angle)
                assert relative(paths(f, 'W')) == relative(paths(f, 'Wcircumflex')[:2])
                print(f'{ext},{cut},{style},{a:.3f},{b:.3f},{angle:.3f}')

    if math_font:
        for base, variants in [('W', ['Wgrave','Wacute','Wdieresis','uni1E86','uni1E88']),
                               ('b', ['uni1E03','uni1E05','uni1E07']),
                               ('R', ['uni1E58','uni1E5A','uni1E5C','uni1E5E'])]:
            ref = paths(math_font, base)
            for glyph in variants:
                assert relative(paths(math_font, glyph)[:len(ref)]) == relative(ref), (cut, glyph)
        math_font.close()

    with load('Italic') as f:
        r, counter = paths(f, 'thorn')
        long_side = max(r, key=lambda q: abs(q[-1]-q[0]))
        assert len(long_side) == 2
        widths = [normal_width(seg, t/10, long_side) for seg in [r[3], r[19], counter[0]]
                  for t in range(2, 9)]
        assert max(widths)-min(widths) < 2.6, (cut, widths)
    for style in ('Italic', 'BoldItalic'):
        with load(style) as f:
            rows = paths(f, 'four.onum')
            assert relative(rows) == relative(paths(f, 'four.taboldstyle'))
            r, t = rows
            # The left end of the bar is a short straight between two arcs.
            j = 8 if style == 'Italic' else 7
            joints = (j, j + 1) if style == 'Italic' else (3, j, j + 1)
            for k in joints:
                u = r[k-1][-1] - r[k-1][-2]
                v = r[k][1] - r[k][0]
                z = u.conjugate() * v
                assert z.imag == 0 and z.real > 0, (cut, style, k)
            upper, outer, lower, other = ((t[0], r[3], r[12], r[16]) if style == 'Italic'
                                           else (t[-1], r[2], r[10], r[14]))
            u = [normal_width(upper, j/10, outer) for j in range(2,9)]
            v = [normal_width(lower, j/10, other) for j in range(2,9)]
            assert abs(statistics.mean(u)-statistics.mean(v)) < 3.3, (cut, style, u, v)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT/'build')
    parser.add_argument('--web', action='store_true')
    args = parser.parse_args()
    print('format,cut,style,y_arm,y_stem,angle_deg')
    for cut in ('Caption', 'Body', 'Subhead', 'Display'):
        test(args.out/'otf', cut, 'otf')
        if args.web:
            test(args.out/'web', cut, 'woff2')

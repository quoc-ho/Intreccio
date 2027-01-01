"""Check the white space of a donor after composition in the actual OTFs.

Compare closed counters under placement, independently of traversal order
and cubic subdivision. Exclude strokes meant to cross or re-fit a counter.
"""
import argparse
import csv
from functools import lru_cache
from pathlib import Path
import sys

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
import pathops

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from family import inventory, transform
from outlines import path


def check(folder, stream):
    @lru_cache(maxsize=24)
    def source(name):
        return TTFont(folder / (name + '.otf')).getGlyphSet()

    def holes(key, offset=(0, 0)):
        face, name = key.split('/')
        gs = source(face)
        pen = RecordingPen()
        gs[name].draw(pen)
        for command, pts in pen.value:
            if command == 'moveTo':
                z = []
            if command == 'closePath':
                p = path([transform(z, *offset)])
                if p.clockwise:
                    yield p
                continue
            z.append([v for xy in pts for v in xy])

    rows = csv.writer(stream)
    rows.writerow(['instance', 'method', 'donor', 'counter', 'area', 'symmetric_difference', 'status'])
    bad = 0
    for key, spec in sorted(inventory()['bindings'].items()):
        method = spec['method']
        if method not in {'attachment', 'marked', 'copy', 'swash'}:
            if spec.get('sign') not in {'dong', 'peso', 'prescription', 'response'}:
                continue
        if 'base' not in spec:
            continue
        base = spec['base']
        source_holes = list(holes(base, spec.get('offset', (0, 0))))
        if not source_holes:
            continue
        target_holes = list(holes(key))
        for index, donor in enumerate(source_holes):
            differences = [(abs(pathops.op(donor, target, pathops.PathOp.XOR).area), i)
                           for i, target in enumerate(target_holes)]
            if differences:
                delta, matched = min(differences)
                target_holes.pop(matched)
            else:
                delta = abs(donor.area)
            status = 'exact' if delta == 0 else 'inspect'
            bad += bool(delta)
            rows.writerow([key, method, base, index, round(abs(donor.area), 5), round(delta, 5), status])
    return bad


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('otf', type=Path)
    p.add_argument('report', type=Path)
    args = p.parse_args()
    with args.report.open('w', newline='') as output:
        print(check(args.otf, output), 'counter differences to inspect')

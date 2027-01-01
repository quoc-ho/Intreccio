"""Perturb the actual location of a small capital and follow every recipient."""
from pathlib import Path
import json
import sys

from design_probes import edges, expand, reach, records
from sources import load, placements
from family import inventory


def run(destination=None):
    data = expand()
    users, baseline = edges(data), records(data)
    del data
    face = 'IntreccioCaption-Bold'
    letter = face + '/x.sc'
    # The placement comes from the optical master. Rebuild from source each time.
    _, [(source, x, y, placement, alias)], _ = placements(face, 'x.sc')
    file, slot = placement.split('#')
    assembly = load(file)[slot][2]
    part, = assembly
    assert part[1:] == [x, y]
    expected = reach(users, letter) & baseline.keys()
    assert expected == {letter, face+'/uni213B', face+'Italic/uni213B'}, expected
    try:
        part[1] = x + 2
        altered = records(expand())
        assert baseline.keys() == altered.keys()
        actual = {rid for rid in altered if altered[rid] != baseline[rid]}
    finally:
        part[1] = x
    assert records(expand()) == baseline
    assert expected == actual, (expected, actual)
    # An independent change to a fax profile must reach its own weight class.
    regular = reach(users, 'Family.json#profiles#fax.Body') & baseline.keys()
    bold = reach(users, 'Family.json#profiles#fax.Body.Bold') & baseline.keys()
    assert regular == {'Intreccio-Regular/uni213B', 'Intreccio-Italic/uni213B',
                       'IntreccioMath-Regular/uni213B'}, regular
    assert bold == {'Intreccio-Bold/uni213B', 'Intreccio-BoldItalic/uni213B'}, bold
    report = dict(placement=placement, source=source, shift=2,
                  expected=sorted(expected), actual=sorted(actual),
                  restored=True, total=len(baseline),
                  bodyRegular=sorted(regular), bodyBold=sorted(bold))
    if destination:
        Path(destination).write_text(json.dumps(report, indent=2)+'\n')
    print('Small capital X and fitted signs', report)


if __name__ == '__main__':
    run(*sys.argv[1:])

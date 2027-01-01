"""Verify U+00B5 in all eight italic faces."""
from pathlib import Path
from math import atan, degrees
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from family import build, original, placements, inventory
from inclination import paired_axis


def check(path):
    name=path.stem
    font=TTFont(path)
    cmap=font.getBestCmap()
    gs=font.getGlyphSet()
    assert cmap[0xb5]=='mu' and cmap[0x3bc]=='uni03BC'
    sign=name+'/mu'
    letter=name+'/uni03BC'
    assert inventory()['bindings'][sign]['letters']==[letter]
    source,=original(sign)
    shape,=build(sign)
    assert letter in shape.parents
    assert [r[1::2] for r in source.rows]==[r[1::2] for r in shape.rows]
    assert gs['mu'].width==placements(name,'mu')[0]
    for g in ('mu','uni03BC'):
        pen=RecordingPen()
        gs[g].draw(pen)
        got=[[v for pt in points for v in pt] for op,points in pen.value if points]
        assert got==build(name+'/'+g)[0].rows,(name,g)
    target=degrees(atan(paired_axis(build(letter))))
    result=degrees(atan(paired_axis(build(sign))))
    assert abs(result-target)<.005 and 9.5<result<10.5
    print(name,round(result,3),round(target,3))


if __name__=='__main__':
    files=sorted(Path(sys.argv[1]).glob('Intreccio*Italic.otf'))
    assert len(files)==8
    for path in files:
        check(path)

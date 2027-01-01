"""Verify the complete right shaft and serif on all 16 small capitals Ŋ."""
from pathlib import Path
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen


def read(glyphs, name):
    pen=RecordingPen()
    glyphs[name].draw(pen)
    return [[v for pt in points for v in pt] for op,points in pen.value if points]


def shoulder(rows):
    """Find both flanks from opposite directions in the right half."""
    top=max(r[-1] for r in rows)
    side=max(r[-2] for r in rows)
    edges=[]
    for a,r in zip(rows,rows[1:]+rows[:1]):
        if len(r)!=2:
            continue
        x,y=a[-2:]
        u,v=r
        if min(x,u)>.60*side and max(y,v)>.65*top and abs(v-y)>.35*top:
            edges.append((x,y,u,v))
    assert len(edges)==2
    outer,=[e for e in edges if e[1]<e[3]]
    inner,=[e for e in edges if e[1]>e[3]]
    # Both straight sides arrive at the same short head and bracket.
    assert outer[2]>inner[0] and outer[1]<inner[3]
    assert any(r[-1]==top and r[-2]>outer[2] for r in rows)
    return inner[0]-outer[2],inner[1],outer[3]


def check(file):
    gs=TTFont(file).getGlyphSet()
    assert shoulder(read(gs,'eng.sc'))==shoulder(read(gs,'n.sc')),file.stem


if __name__=='__main__':
    paths=[p for p in Path(sys.argv[1]).glob('Intreccio*.otf') if 'Math' not in p.name]
    assert len(paths)==16
    for p in sorted(paths):
        check(p)
    print('Verified small Eng in all 16 text faces')

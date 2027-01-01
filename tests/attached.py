"""Verify precomposed and split attachments, and counters in built fonts."""
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'workshop'))
from attachment_fit import run
from counters import check


def verify(otf):
    assert len(list(otf.glob('*.otf')))==20
    with TemporaryDirectory() as tmp:
        counts=run(otf,Path(tmp)/'seats.csv')
        assert counts==dict(joined=3200,composed=704),counts
    output=StringIO()
    bad=check(otf,output)
    assert not bad,[r for r in output.getvalue().splitlines() if 'inspect' in r][:12]
    print(len(output.getvalue().splitlines())-1,'protected counters preserved')


if __name__=='__main__':verify(Path(sys.argv[1]))

"""Audit direct Unicode digits against the selected sups and sinf forms.

Usage: python tests/raised_digits.py build/otf [baseline/otf]
"""
from pathlib import Path
import sys
import uharfbuzz as hb
from fontTools.ttLib import TTFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from verify import shape
from encoded_superiors import sources
from clearance import read_pairs

UPPER, LOWER = '⁰¹²³⁴⁵⁶⁷⁸⁹', '₀₁₂₃₄₅₆₇₈₉'
LATIN = '0123456789'


def test(path, baseline):
    tt = TTFont(path)
    font = hb.Font(hb.Face(path.read_bytes()))
    cff = tt['CFF '].cff.topDictIndex[0].CharStrings
    aliases = sources(path.stem)
    expected = {tt.getBestCmap()[ord(n)] for n in '⁰⁴⁵⁶⁷⁸⁹'} if (
        path.stem.endswith(('-Italic', '-Bold'))) else set()
    assert aliases.keys() == expected
    if baseline:
        old = TTFont(baseline / path.name)
        order=old.getGlyphOrder()
        assert old.reader['GSUB']==tt.reader['GSUB'],path
        if order==tt.getGlyphOrder():
            for tag in ('cmap','GDEF'):
                assert old.reader[tag]==tt.reader[tag],(path,tag)
        else:
            extra = {0x1ddd:'uni1DDD',0x1de6:'uni1DE6'}
            if path.stem.endswith('-Regular'):extra[0x22c5]='uni22C5'
            assert order+list(extra.values())==tt.getGlyphOrder(),path
            assert tt.getBestCmap()==old.getBestCmap()|extra
            classes=old['GDEF'].table.GlyphClassDef.classDefs
            assert tt['GDEF'].table.GlyphClassDef.classDefs==classes|{
                g:(1 if cp==0x22c5 else 3) for cp,g in extra.items()}
        for name in order:
            if name not in expected:
                assert old['hmtx'][name][0] == tt['hmtx'][name][0], (path,name)
    for digits, feature in ((UPPER, 'sups'), (LOWER, 'sinf')):
        for kern in (True, False):
            direct = shape(font, digits, kern=kern)
            alternate = shape(font, LATIN, **{feature:True}, kern=kern)
            assert len(direct) == len(alternate) == 10
            for (a,*first), (b,*second) in zip(direct, alternate):
                x, y = map(tt.getGlyphName, (a,b))
                assert aliases.get(x,x) == y, (path,x,y)
                assert first == second, (path,x,y,first,second)
                assert tt['hmtx'][x] == tt['hmtx'][y], (path,x,y)
                assert cff[x].bytecode == cff[y].bytecode, (path,x,y)
        for d,n in zip(digits,LATIN):
            if tt.getBestCmap()[ord(d)] not in aliases:
                continue
            for mark in ('\u0302','\u0323','\u20d7'):
                a, m = shape(font,d+mark)
                b, k = shape(font,n+mark,**{feature:True})
                assert a[1:] == b[1:] and m == k, (path,d,mark,a,b,m,k)
    if aliases:
        layers = [read_pairs(st) for st in tt['GPOS'].table.LookupList.Lookup[-2:]]
        def adjust(a,b):
            return sum(layer.get((a,b),0) for layer in layers)
        for glyph, donor in aliases.items():
            for name in tt.getGlyphOrder():
                base = aliases.get(name, name)
                assert adjust(glyph,name) == adjust(donor,base), (path,glyph,name)
                assert adjust(name,glyph) == adjust(base,donor), (path,name,glyph)
    return len(aliases)


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    baseline = Path(sys.argv[2]) if len(sys.argv)>2 else None
    paths = sorted(p for p in folder.glob('Intreccio*.otf') if 'Math' not in p.stem)
    assert len(paths) == 16
    assert sum(test(p, baseline) for p in paths) == 56
    print('320 raised and lowered digit routes, including 56 distinct Unicode slots')

"""Verify a single optical drawing per text digit, with independent advances.

Supply a build root on the command line. Each matching onum pair should
resolve to the same placed contour sequence. Check GIDs through shaping and
verify the compiled outlines, vertical alignment and hints independently.
"""
from pathlib import Path
import sys

from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
import uharfbuzz as hb

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from family import build, inventory

DIGITS='zero one two three four five six seven eight nine'.split()


def drawing(gs, glyph):
    p=RecordingPen()
    gs[glyph].draw(p)
    return p.value


def at_origin(commands, dx):
    return [(op,tuple((x-dx,y) for x,y in pts)) for op,pts in commands]


def hint_program(chars, name, dx):
    # The Type 2 program has a single explicit width before the stem list.
    # The first mask can also declare vertical stems. Only the first origin
    # in that list changes under translation. Later stems are relative.
    c=chars[name]
    c.decompile()
    args=[]
    hints=[]
    width=True
    for token in c.program:
        if isinstance(token,bytes):
            hints.append(token)
        elif isinstance(token,(int,float)):
            args.append(token)
        elif token in {'hstem','hstemhm','vstem','vstemhm','hintmask','cntrmask'}:
            if width:
                assert len(args)%2
                args=args[1:]
                width=False
            if token[0]!='h' or token=='hintmask':
                if args:
                    args[0]-=dx
            hints.append((token,tuple(args)))
            args=[]
        else:
            args=[]
            width=False
    return hints


def shape(font, features):
    buf=hb.Buffer()
    buf.add_str('0123456789')
    buf.guess_segment_properties()
    hb.shape(font,buf,features)
    return [font.get_glyph_name(info.codepoint) for info in buf.glyph_infos]


def check(path):
    f=TTFont(path)
    face=path.stem
    gs=f.getGlyphSet()
    chars=f['CFF '].cff.topDictIndex[0].CharStrings
    hbfont=hb.Font(hb.Face(path.read_bytes()))
    assert shape(hbfont,{'onum':True,'pnum':True})==[d+'.onum' for d in DIGITS],face
    assert shape(hbfont,{'onum':True,'tnum':True})==[d+'.taboldstyle' for d in DIGITS],face
    assert len({gs[d+'.taboldstyle'].width for d in DIGITS})==1,face
    indirect=0
    for d in DIGITS:
        a,b=d+'.onum',d+'.taboldstyle'
        native=face+'/'+a
        fitted=face+'/'+b
        A,B=drawing(gs,a),drawing(gs,b)
        dx=B[0][1][0][0]-A[0][1][0][0]
        assert int(dx)==dx and A==at_origin(B,dx),(face,d,'ink')
        spec=inventory()['bindings'].get(fitted,{})
        if spec.get('method')=='copy':
            assert spec['base']==native and spec['offset']==[dx,0]
            assert hint_program(chars,a,0)==hint_program(chars,b,dx),(face,d,'hints')
            donors=build(native)
            users=build(fitted)
            for donor,user in zip(donors,users,strict=True):
                assert native in user.parents and donor.id in user.parents
                assert user.placement==(native,donor.id,(1,0,0,1,dx,0),False)
            indirect+=1
    return indirect


if __name__=='__main__':
    paths=sorted(p for p in (Path(sys.argv[1])/'otf').glob('Intreccio*.otf') if 'Math' not in p.stem)
    assert len(paths)==16
    n=sum(check(p) for p in paths)
    print(f'{len(paths)*len(DIGITS)} oldstyle pairs checked, including {n} translated copies with final donor hints.')

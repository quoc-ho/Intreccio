"""Exercise the requested glyphs through GSUB in the compiled desktop and web faces."""
from pathlib import Path
import sys,csv,argparse
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from io import BytesIO
def probe(path):
    tt=TTFont(path);tt.flavor=None
    names=tt.getGlyphOrder()
    if path.suffix=='.woff2':
        data=BytesIO();tt.save(data);raw=data.getvalue()
    else:raw=path.read_bytes()
    font=hb.Font(hb.Face(raw))
    def seq(text,ft,lang='de',script='Latn'):
        b=hb.Buffer();b.add_str(text);b.guess_segment_properties();b.script=script;b.language=lang
        hb.shape(font,b,ft)
        return [(names[i.codepoint],p.x_advance,p.x_offset,p.y_offset)for i,p in zip(b.glyph_infos,b.glyph_positions)]
    def case(text,ft,expected,lang='de',script='Latn'):
        r=seq(text,ft,lang,script);t=[a[0]for a in r]
        yield [path.name,lang,script,text,str(ft),' '.join(t),' '.join(expected),t==expected]
    if 'Math' in path.name:
        for n in (1,2):
            base='u1D453 u1D6FE u1D434 one two three'.split()
            yield from case('𝑓𝛾𝐴123',{'ssty':n},[g+'.'+'s'*n for g in base],'en','math')
        return
    for lang in ['de','en']:
        yield from case('ß',{},['germandbls'],lang)
        yield from case('ẞ',{'c2sc':1},['uni1E9E.c2sc'],lang)
        yield from case('ẞ',{'ss02':1},['uni1E9E.ss02'],lang)
        yield from case('ẞ',{'ss02':1,'c2sc':1},['germandbls.sc.ss02'],lang)
        yield from case('ßẞ',{'ss02':1,'smcp':1,'c2sc':1},['germandbls.sc.ss02']*2,lang)
        yield from case('aßs',{'smcp':1},['a.sc','germandbls.sc','s.sc'],lang)
    if path.stem.endswith('-Italic'):
        yield from case('ñ',{'sups':1},['ntilde.superior'],'es')
        yield from case('n\u0303',{'sups':1},['ntilde.superior'],'es')
    if path.stem.endswith('-BoldItalic'):
        yield from case('Qv',{'sups':1},['Q.superior','v.sup'])
    if path.stem.endswith('-Regular'):
        yield from case('J',{'sups':1},['J.sup'])
    if path.stem.endswith('-Bold'):
        yield from case('7',{'sups':1},['seven.superior'])
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build',nargs='?',type=Path,default=Path(__file__).resolve().parents[1]/'build')
    parser.add_argument('--report',action='store_true')
    opt=parser.parse_args()
    results=[r for d,ext in [('otf','*.otf'),('web','*.woff2')]for p in sorted((opt.build/d).glob(ext))for r in probe(p)]
    w=csv.writer(sys.stdout);w.writerow('file language script text features actual expected matched'.split());w.writerows(results)
    assert len(set(r[0] for r in results)) in (20,36)
    if not opt.report and not all(r[-1] for r in results):raise SystemExit('unexpected feature substitution')

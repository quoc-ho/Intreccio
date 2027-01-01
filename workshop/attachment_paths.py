"""Run canonical pairs and separately exercise marks using a diagnostic cmap.
This edits only a private in-memory diagnostic copy. No master is changed.
"""
from io import BytesIO
from pathlib import Path
from collections import Counter
import csv,gzip,sys,json,unicodedata as u
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from hashlib import sha256

def shape(font,chars,ft=None,lang='vi'):
    b=hb.Buffer();b.add_str(chars);b.guess_segment_properties();b.language=lang
    hb.shape(font,b,ft or {})
    return [(g.codepoint,p.x_advance,p.x_offset,p.y_offset) for g,p in zip(b.glyph_infos,b.glyph_positions)]
def force(tt):
    # Remove every canonical composite in one copy. This also prevents
    # partial recomposition (e.g. â + grave). Retain raw marks and GSUB.
    for table in tt['cmap'].tables:
        if not table.isUnicode() or table.format==14:continue
        table.cmap={cp:g for cp,g in table.cmap.items() if len(u.normalize('NFD',chr(cp)))<=1}
    data=BytesIO();tt.flavor=None;tt.save(data)
    return hb.Font(hb.Face(data.getvalue()))
def inspect(path,writer):
    name=path.stem;tt=TTFont(path,recalcTimestamp=False)
    names=tt.getGlyphOrder();cm=tt.getBestCmap().copy()
    def fmt(row):
        return ' '.join('%s@%s/%s/%s'%(names[i],x,a,b) for i,x,a,b in row)
    font=hb.Font(hb.Face(path.read_bytes()));split=force(tt);stats=Counter()
    for cp,g in cm.items():
        ch=chr(cp);nfd=u.normalize('NFD',ch)
        if len(nfd)<2 or not any(u.combining(c) for c in nfd):continue
        lang='el' if 'GREEK' in u.name(ch,'') else 'vi'
        raw=shape(font,ch,lang=lang)
        a=shape(font,u.normalize('NFC',ch),lang=lang);b=shape(font,nfd,lang=lang)
        stats['input vs NFC']+=raw!=a
        present=all(ord(c) in cm for c in nfd)
        test=shape(split,nfd,lang=lang) if present else []
        plain=shape(split,nfd,{'mark':False,'mkmk':False},lang=lang) if present else []
        mark=shape(split,nfd,{'mkmk':False},lang=lang) if present else []
        if not present:kind='missing separate input'
        elif not all(i for i,*_ in test):kind='unavailable glyph'
        elif len(test)==1:kind='GSUB composition'
        elif test!=plain:kind='positioned separately'
        else:kind='no mark delta'
        stats[kind]+=1
        stats['stack delta']+=mark!=test
        stats['NFC vs NFD']+=a!=b
        stats['canonical']+=1
        writer.writerow([name,g,'U+%04X'%cp,nfd,fmt(a),fmt(b),int(a==b),kind,fmt(plain),fmt(test),int(mark!=test),fmt(raw)])
    for seq in ['f\u0301','ff\u0301','ffi\u0301','Th\u0301','ffk\u0301','a\u0323\u0302','o\u031b\u0301','A\u0306\u0303','ι\u0308\u0301','Ω\u0301','α\u0301','x\u0302\u0301','t\u0327','A\u0328','r\u0323\u0304']:
        if not all(ord(c) in cm for c in seq):continue
        for features in [{},{'liga':0,'dlig':0},{'smcp':1},{'sups':1}]:
            a=shape(split,seq,features)
            b=shape(split,seq,{**features,'mark':False,'mkmk':False})
            c=shape(split,seq,{**features,'mkmk':False})
            stats['targeted']+=1;stats['targeted positioned']+=a!=b
            writer.writerow([name,repr(features),'',seq,'','','','sequence',fmt(b),fmt(a),int(c!=a),''])
    return stats
def run(src,out):
    out.mkdir(exist_ok=True,parents=True)
    summary={}
    with gzip.open(out/'attachments.csv.gz','wt',compresslevel=5) as f:
        writer=csv.writer(f)
        writer.writerow('face glyph code sequence NFC NFD equal route without_marks diagnostic mkmk_delta original'.split())
        for path in sorted(src.glob('*.otf')):
            summary[path.stem]=dict(inspect(path,writer))
            print(path.stem,summary[path.stem],flush=True)
    assert len(summary)==20
    (out/'shaping.json').write_text(json.dumps(dict(engine=hb.version_string(),faces=summary),indent=2))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

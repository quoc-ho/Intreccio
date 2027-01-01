"""Shape runs with natural context and look for collisions inside a line.

Uses original 1/em coordinates. No opacity threshold is applied to ink.
Pairs in one combining cluster are checked separately by attachment_fit.py.
Pass the folder containing OTFs and the path of a new CSV file.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import csv,sys,io
from hashlib import sha256
import pathops
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.misc.transform import Transform
from fontTools.pens.transformPen import TransformPen

RUNS=[
 ('uprights','en','HHH HIOH OIHO OOHO HOHH nnno noon nono onno hnnh nnnn mmmm iii lill minimum humanism'),
 ('stress','en','bpdq boop poyo moon news odd ivy wavy vyv xvwy WyX xwy way WAX TAX AVA VIV TAT NA'),
 ('alternation','en','HABH HBOH HOCH HDOH HOEH HFOH HOGH HIOH HOJH HKOH HOLH HMOH HONH HPOH HOQH HROH'),
 ('round','en','OHOO OAO OBO OCO ODO OEO OFO OGO OIO OJO OKO OLO OMO ONO OPO OQO ORO OSO OTO OUO OVO OWO OXO OYO OZO'),
 ('figures','en','0123456789 1234567890 111.88 777,000 437.92 04/06/04 20% 8:17 6–7 $42 £14 ¥20 4x4'),
 ('nested','en','[Q] {W} (P) [B] (V) (ff) (fl) (Th) (f) (p) exp(t) sin(x) inf[t] A.V. T. P. W. «Avanti»'),
 ('boundaries','en','“What’s next?” asked Vera. ‘An hour, at six o’clock.’ Well-made forms—always in use—last.'),
 ('features','en','The office of the official staff offers five affixes. fi fl ff ffi ffl ft fk fb fh fj ffb ffh ffj ffk fft Th'),
 ('narrative','it','Attraverso i vetri della tipografia, nel silenzio della sera, si vedevano ancora le ultime bozze sul tavolo.'),
 ('prose','en','At the bend of the river the road turned north. Through the open window came the sound of a single bell.'),
 ('vietnamese','vi','Ở Huế, người thợ in ngồi bên cửa sổ. Buổi chiều trời mưa, những hàng chữ trên giấy vẫn còn ướt.'),
 ('tones','vi','Đường Nguyễn Huệ Ổ Ở Ứ Ừ Ử Ữ Ự Ớ Ờ Ở Ỡ Ợ ớ ờ ở ỡ ợ ứ ừ ử ữ ự ấ ầ ẩ ẫ ậ ắ ằ ẳ ẵ ặ ế ề ể ễ ệ Ý ỳ ỷ ỹ ỵ'),
 ('greek','el','Όταν ο ήλιος έδυσε, η σκιά του πύργου έφτασε ως την άκρη της πλατείας. Αθήνα ά έ ή ί ό ύ ώ ΐ ΰ'),
 ('signs','en','© 2026 Intreccio ® ℗ 1984 ©®℗ ®®® ©©©'),
]
MODES=[('default',{}),('letters',{'liga':False,'dlig':False}),('optional',{'liga':True,'dlig':True}),
       ('caps',{'smcp':True,'c2sc':True}),('reduced',{'sups':True}),
       ('lining',{'lnum':True,'tnum':True}),('oldstyle',{'onum':True,'pnum':True})]


def face(path,out):
    t=TTFont(path,recalcTimestamp=False)
    if t.flavor:
        blob=io.BytesIO();t.flavor=None;t.save(blob)
        font=hb.Font(hb.Face(blob.getvalue()))
    else:font=hb.Font(hb.Face(path.read_bytes()))
    names=t.getGlyphOrder();gs=t.getGlyphSet();cm=t.getBestCmap()
    stats=Counter()
    @lru_cache(None)
    def placed(g,x=0,y=0):
        shape=pathops.Path()
        gs[names[g]].draw(TransformPen(shape.getPen(),Transform().translate(x,y)))
        return shape
    @lru_cache(None)
    def check(g,h,dx,dy):
        a,b=placed(g),placed(h,dx,dy)
        if not a or not b:return 0.
        l,u,r,v=a.bounds;x,w,y,z=b.bounds
        if l>=y or r<=x or u>=z or v<=w:return 0.
        return abs(pathops.op(a,b,pathops.PathOp.INTERSECTION).area)
    for case,lang,line in RUNS:
        missing=sorted({c for c in line if ord(c) not in cm})
        # Keep words separated when this is the separate Math font.
        text=''.join(c if ord(c) in cm else ' ' for c in line)
        for mode,features in MODES:
            for k in (False,True):
                b=hb.Buffer();b.add_str(text);b.guess_segment_properties();b.language=lang
                hb.shape(font,b,dict(features,kern=k))
                pos=[];x=y=0;contacts=[];left=right=None
                for g,p in zip(b.glyph_infos,b.glyph_positions):
                    i=g.codepoint;cx=x+p.x_offset;cy=y+p.y_offset
                    if i==0:stats['.notdef']+=1
                    shape=placed(i)
                    if shape:
                        l,_,r,_=shape.bounds
                        left=min(cx+l,left) if left is not None else cx+l
                        right=max(cx+r,right) if right is not None else cx+r
                        for j,xx,yy,cluster in pos[-5:]:
                            if cluster==g.cluster:continue
                            area=check(j,i,cx-xx,cy-yy)
                            if area>.001:
                                contacts.append('%s/%s@%d=%g'%(names[j],names[i],g.cluster,area))
                        pos.append((i,cx,cy,g.cluster))
                    x+=p.x_advance;y+=p.y_advance
                stats['runs']+=1;stats['glyphs']+=len(b.glyph_infos)
                stats['contacts on' if k else 'contacts off']+=len(contacts)
                records=' '.join(f'{g.codepoint}@{p.x_advance},{p.x_offset},{p.y_offset}' for g,p in zip(b.glyph_infos,b.glyph_positions))
                out.writerow([path.stem,case,mode,int(k),len(b.glyph_infos),x,left,'' if right is None else x-right,
                              len(contacts),' '.join(contacts),''.join(missing),sha256(records.encode()).hexdigest()])
    print(path.stem,dict(stats),flush=True)


if __name__=='__main__':
    root,dest=map(Path,sys.argv[1:])
    with dest.open('w') as f:
        w=csv.writer(f)
        w.writerow('face text mode kern glyphs width left right contacts list unavailable positions'.split())
        paths=sorted(root.glob('*.otf')) or sorted(root.glob('*.woff2'))
        assert paths
        for p in paths:face(p,w)

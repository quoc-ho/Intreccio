"""Check the placement policy of every positive, reversed and bracketed letter
and each copyright, phonogram and registered symbol on the compiled curves.
"""
import sys
from string import ascii_lowercase,ascii_uppercase
from pathlib import Path
from collections import Counter
from math import dist
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from family import Part,box,build,inventory
from outlines import path
from sources import style


def read(gs,g):
    pen=RecordingPen()
    gs[g].draw(pen)
    out=[]
    for op,pts in pen.value:
        if op=='moveTo':
            out.append(Part([], 'compiled'))
        if op!='closePath':
            out[-1].rows.append([c for pt in pts for c in pt])
    return out


def center(a):
    l,b,r,t=box(a)
    return (l+r)/2,(b+t)/2


def check(folder):
    profiles=inventory()['profiles']
    specs=inventory()['bindings']
    counts=Counter()
    for f in sorted(folder.glob('*.otf')):
        face=f.stem
        font=TTFont(f)
        gs=font.getGlyphSet()
        cut=style(face)[0]
        for g in ('registered','copyright','uni2117','copyleft','circledP'):
            if g not in gs:continue
            rid=face+'/'+g
            assert rid in specs,rid
            a=read(gs,g)
            # Contour order can change when a P is drawn by a donor.
            a.sort(key=lambda p:box([p])[2]-box([p])[0],reverse=True)
            frame,ink=a[:2],a[2:]
            assert ink and len(ink)==(2 if g in ('registered','circledP') else 1),rid
            (x,y),(l,b)=map(center,(frame,ink))
            if g=='registered':
                # The italic R is sized to its own smaller ring. Its
                # position follows the roman stem with a local offset.
                p=profiles['circle.R']['offset']
                if 'Italic' in face:
                    rule=profiles[specs[rid]['profile']]
                    p=[v*rule['scale']+z for v,z in zip(p,rule['offset'])]
            elif g in ('copyright','copyleft'):
                p=profiles['circle.C']['offset']
                if g=='copyleft':p=[-p[0],p[1]]
            else:
                p=profiles['circle.closedP']['offset']
                if 'Math' in face and cut!='Body':
                    letter=[v for v in build(specs[rid]['base']) if v.role=='enclosed character']
                    bot,top=box(letter)[1::2]
                    p=[v*profiles['recording.Math']['height']/(top-bot) for v in p]
            assert dist((l-x,b-y),p)<.05,(rid,l-x,b-y,p)
            counts['sign']+=1
        if 'Math' not in face:continue
        for start,alphabet,kind in ((0x24b6,ascii_uppercase,'ring'),(0x24d0,ascii_lowercase,'ring'),
                                    (0x1f150,ascii_uppercase,'reverse'),(0x249c,ascii_lowercase,'parenthesis')):
            for cp,letter in enumerate(alphabet,start):
                g=font.getBestCmap()[cp]
                rid=face+'/'+g
                spec=specs[rid]
                assert spec['method']=='payload' and spec['items'][0][0]==face+'/'+letter,rid
                assert bool(spec.get('reverse'))==(kind=='reverse'),rid
                n=len(spec['frame'])
                a=read(gs,g)
                assert n==(1 if kind=='reverse' else 2) and n<len(a),rid
                counts[kind]+=1
                frame,ink=a[:n],a[n:]
                if kind=='parenthesis':
                    left,right=sorted(frame,key=lambda p:center([p])[0])
                    # Bounds alone can overlap in an open parenthesis.
                    # Boolean contact would close the white space.
                    import pathops
                    part=path([p.rows for p in ink])
                    for p in (left,right):
                        assert abs(pathops.op(path([p.rows]),part,pathops.PathOp.INTERSECTION).area)<.0001,rid
                    continue
                x,y=center(frame)
                l,b=center(ink)
                profile=profiles.get('circle.'+letter,{})
                if profile:assert spec['profile']=='circle.'+letter,rid
                dx,dy=profile.get('offset',(0,0))
                ex,ey=profile.get('optics',{}).get(cut,(0,0))
                assert dist((l-x,b-y),(dx+ex,dy+ey))<.04,(rid,(l-x,b-y),(dx+ex,dy+ey))
                # Use the actual inside contour (the outer edge for
                # knockouts). A perfunctory bounding box misses the tail.
                rim=min(frame,key=lambda p:box([p])[2]-box([p])[0])
                import pathops
                inner=path([rim.rows])
                letters=path([p.rows for p in ink])
                assert abs(pathops.op(letters,inner,pathops.PathOp.DIFFERENCE).area)<.0001,rid
    assert counts==dict(ring=208,reverse=104,parenthesis=104,sign=68),counts
    print('Compiled enclosures',dict(counts))


if __name__=='__main__':check(Path(sys.argv[1]))

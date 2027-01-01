"""Regress the live upright s construction, its inverse map and actual CFF output."""
from collections import defaultdict
import json,sys,math
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
import uharfbuzz as hb

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'workshop')]
from family import build,inventory,original,bounds,transform
from relations import references
from upright_s import advance_delta,beaks
from sources import placements


def affected():
    return {rid:p for rid,p in inventory()['bindings'].items()
            if 's metrics' in p or p.get('s frame') or p.get('s symbol')
            or p['method'] in ('s in symbol','hooked s','s ligature')}


def probe(all_recipes=False):
    specs=inventory()['bindings']
    profiles=inventory()['profiles']
    reverse=defaultdict(set)
    for rid,rec in specs.items():
        for k in references(rec):
            if rec['method']=='upright s' and rec.get('base')==k:
                # The intermediate weights read the tip cuts only.
                continue
            reverse[k].add(rid)
    # Compare all Family recipes in a release audit. The CI pass exercises
    # the entire s neighbourhood and unrelated controls.
    subset=set(specs) if all_recipes else set(affected())|{r for r in specs if r.split('/')[-1] in ('t','AE','T_h','uniFB05','s.sc','germandbls')}
    def freeze():
        build.cache_clear()
        return {k:tuple(tuple(tuple(row) for row in p.rows) for p in build(k)) for k in subset}
    baseline=freeze()
    report=[]
    for root,spec in affected().items():
        if spec['method']!='upright s':continue
        key=spec['profile']
        expected=set()
        queue=[root]
        while queue:
            k=queue.pop()
            if k not in expected:
                expected.add(k)
                queue.extend(reverse[k])
        p=profiles[key]
        old=p['pen']
        try:
            p['pen']=old+2
            changed={k for k,z in freeze().items() if z!=baseline[k]}
            assert changed==expected,(key,expected-changed,changed-expected)
            report.append(dict(profile=key,change='pen +2',compared=len(subset),
                               expected=sorted(expected),observed=sorted(changed)))
        finally:
            p['pen']=old
            build.cache_clear()
    assert baseline==freeze()
    return report


def commands(gs,g):
    pen=RecordingPen()
    gs[g].draw(pen)
    contours=[]
    for op,points in pen.value:
        if op=='moveTo':contours.append([])
        if op!='closePath':
            contours[-1].append([u for pt in points for u in pt])
    return contours


def continuous(z):
    # Test both inflections and closure. The four corners at the wedges
    # are the only designed tangent breaks of the full lowercase letter.
    assert z[0]==z[-1][-2:]
    for j in range(1,len(z)):
        b=z[1 if j==len(z)-1 else j+1]
        a=z[j]
        if len(a)!=6 or len(b)!=6:continue
        dx,dy=a[-2]-a[2],a[-1]-a[3]
        vx,vy=b[0]-a[-2],b[1]-a[-1]
        assert dx*vx+dy*vy>0
        assert abs(math.degrees(math.atan2(dx*vy-dy*vx,dx*vx+dy*vy)))<.1
        def curvature(u,v,x,y):return (2/3)*(u*y-v*x)/math.hypot(u,v)**3
        ca=curvature(dx,dy,a[0]-a[-2],a[1]-a[-1])
        cb=curvature(vx,vy,b[2]-a[-2],b[3]-a[-1])
        assert abs(ca-cb)<.00035,(ca,cb)


def check(folder):
    group=defaultdict(list)
    for rid in affected():
        face,g=rid.split('/')
        group[face].append(g)
    assert len(group)==20
    for face,names in sorted(group.items()):
        f=folder/'otf'/(face+'.otf')
        tt=TTFont(f)
        gs=tt.getGlyphSet()
        hbfont=hb.Font(hb.Face(f.read_bytes()))
        def advance(t,on):
            b=hb.Buffer()
            b.add_str(t)
            b.guess_segment_properties()
            hb.shape(hbfont,b,{'kern':on})
            return sum(p.x_advance for p in b.glyph_positions)
        # A mathematical bold s has no precomposed cedilla. Require a
        # true mark placement with positive overlap through both flanks.
        from outlines import path
        for level in (0,1,2) if 'Math' in face else (0,):
            buf=hb.Buffer()
            buf.add_str('𝐬\u0327')
            buf.guess_segment_properties()
            buf.script='math'
            hb.shape(hbfont,buf,{'ssty':level})
            base,mark=[tt.getGlyphName(v.codepoint) for v in buf.glyph_infos]
            left,right=buf.glyph_positions
            assert base=='u1D42C'+('','.s','.ss')[level], (face,base)
            assert right.x_advance==0 and right.x_offset<0,(face,level)
            neck,=commands(gs,mark)
            shape=path(commands(gs,base))
            for x,y in (neck[0],neck[-1][-2:]):
                assert shape.contains((left.x_advance+right.x_offset+x,y+right.y_offset)),(face,level)
        if 'Italic' not in face and 'Math' not in face:
            for g in ('s','sacute','scaron','scircumflex','uni0219','scedilla'):
                assert tt['hmtx'][g][0]==tt['hmtx']['s'][0], (face,g)
            for pair in ('ss','us','as','As','sy','ks','sÆ'):
                for on in (False,True):
                    # Display has pre-existing individual exceptions before
                    # acute s and after it. Check their exact signed size.
                    delta=-3 if on and face=='IntreccioDisplay-Regular' and pair in ('ks','sÆ') else 0
                    assert advance(pair,on)-advance(pair.replace('s','ś'),on)==delta,(face,pair,on)
        for g in names:
            rid=face+'/'+g
            src=inventory()['bindings'][rid]
            z=commands(gs,g)
            assert z==[p.rows for p in build(rid)],rid
            assert tt['hmtx'][g][0]==placements(face,g)[0]+advance_delta(src),rid
            cs=tt['CFF '].cff.topDictIndex[0].CharStrings[g]
            cs.decompile()
            assert ('hstem' in cs.program or 'hstemhm' in cs.program),rid
            if src['method']=='upright s':
                assert len(build(rid)[0].spans)==12
                continuous(z[0])
                if 'base' not in src:
                    def wedge(t):
                        a,b,c=t
                        return tuple((r[0]-b[0],r[1]-b[1]) for r in (a,c))
                    assert list(map(wedge,beaks(z[0])))==list(map(wedge,beaks(original(rid)[0].rows))),rid
            if src['method']=='accented s':
                assert z[0]==commands(gs,'s')[0],rid
            if src.get('s direct'):
                assert z[0]==transform(build(src['base'])[0].rows,*src['offset'])
            if src['method'] in ('s in symbol','payload') or src.get('s symbol'):
                assert cs.program.count('hintmask')>=2,rid
        if 'MATH' in tt:
            t=tt['MATH'].table.MathGlyphInfo.MathTopAccentAttachment
            axes=dict(zip(t.TopAccentCoverage.glyphs,t.TopAccentAttachment))
            for g in ('s','s.s','s.ss','u1D42C','u1D42C.s','u1D42C.ss','u1D42C.sb','u1D42C.eb'):
                l,_,r,_=bounds(commands(gs,g)[0])
                assert abs(axes[g].Value-(l+r)/2)<=.5,(face,g)
    print('Verified',sum(map(len,group.values())),'upright s consumers across',len(group),'faces')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    if sys.argv[1]!='-':check(Path(sys.argv[1]))
    report=probe(len(sys.argv)>2)
    if len(sys.argv)>2:Path(sys.argv[2]).write_text(json.dumps(report,indent=2))
    print(len(report),'upright s probes reverted with no residual changes')

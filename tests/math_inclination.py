"""Read the registered extra weights, Greek substitutions and reduced shafts."""
from pathlib import Path
import sys
import math
import pathops
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from family import original, Part
from inclination import flanks, slope
from weight_axes import BODY, check, sources


def measured(parts):
    a,b=edges=flanks(parts)
    lean=slope(edges)
    def midpoint(edge):
        (x,y),(u,v)=edge
        return x+(300-y)*(u-x)/(v-y)
    return math.degrees(math.atan(lean)), (midpoint(b)-midpoint(a))/math.hypot(1,lean)


def contour_rows(tt,n):
    pen=RecordingPen()
    tt.getGlyphSet()[n].draw(pen)
    out=[]
    for op,coords in pen.value:
        if op=='moveTo':out.append(Part([],''))
        if coords:out[-1].rows.append([v for p in coords for v in p])
    return out


def verify(path):
    tt=TTFont(path)
    check(tt)
    sub=hb.Font(hb.Face(path.read_bytes()))
    def shape(txt,tag,k=True):
        b=hb.Buffer()
        b.add_str(txt)
        b.guess_segment_properties()
        b.script='math'
        hb.shape(sub,b,{tag:1,'kern':k})
        return [(tt.getGlyphName(i.codepoint),p.x_advance)
                for i,p in zip(b.glyph_infos,b.glyph_positions)]
    models={}
    for level in ('.s','.ss'):
        for name in ('u1D43D','u1D471'):
            models[name+level]=10.1
        for name in ('u1D477','u1D479'):
            models[name+level]=10.32
    gs=tt.getGlyphSet()
    for tag,suffix in (('ss04','.sb'),('ss05','.eb')):
        for k in 'IJP':
            models['u%X'%(0x1D468+ord(k)-65)+suffix]=10.35
        for greek,latin in zip('ΑΒΕΖΗΙΚΜΝΟΡΤΧ','ABEZHIKMNOPTX',strict=True):
            a=shape(chr(0x1D71C+ord(greek)-0x391),tag)
            b=shape(chr(0x1D468+ord(latin)-65),tag)
            assert a==b and a[0][0].endswith(suffix),(tag,greek,a,b)
        for k in 'ΓΠΦΨ':
            n=shape(chr(0x1D71C+ord(k)-0x391),tag)[0][0]
            assert n not in dict(sources()) and n.endswith(suffix)
        def outline(name):
            p=pathops.Path()
            gs[name].draw(p.getPen())
            return p
        for pair in ('𝑸𝒋','𝑸𝒇','𝑸𝒈','𝑸𝒚','𝑸𝜷','𝑸𝝆','𝜵𝒀','𝜽𝑻'):
            for kern in (True,False):
                (a,w),(b,_)=shape(pair,tag,kern)
                intersection=pathops.op(outline(a),outline(b).transform(1,0,0,1,w,0),
                                        pathops.PathOp.INTERSECTION)
                assert not len(intersection),(pair,a,b,tag,kern)
    for n,target in models.items():
        angle,width=measured(contour_rows(tt,n))
        before,normal=measured(original(BODY+'/'+n))
        assert abs(target-angle)<.20,(n,angle,target)
        assert abs(width-normal)<.08,(n,width,normal)
    print(path.name,len(models),'paired stems checked with Greek aliases and descender clearance')


if __name__=='__main__':
    for path in sorted(Path(sys.argv[1]).glob('IntreccioMath*.otf')):
        verify(path)


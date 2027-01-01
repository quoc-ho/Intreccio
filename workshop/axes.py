"""Measure the primary italic strokes separately from the tilt of a curve.

Use after posture.py. Runs are continuous stretches of clean paired edges.
The longest well-supported run through a letter represents its principal
shaft. Use the complete raw table to compare other strokes. Never use the
slant of a diagonal as the angle of an upright stem. No coordinates from
another foundry or from a raster image are involved.
"""
from pathlib import Path
from math import atan2,degrees
from statistics import median
import gzip,csv,sys
from collections import defaultdict
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

GROUPS={
    'lowercase':'abdfhijklmnpqrtu',
    'capitals':'BDEFHIJKLPRT',
    'small capitals':'bdefhijklprt',
    'raised capitals':'BDEFHIJKLPRT',
    'raised lowercase':'bdfhijklmnpqrtu',
    'descending n':['eng'],
    'lining one':['one'],
    'raised one':['one.superior'],
    'plain Greek':['uni03DC','uni03DD','uni0393','uni0397','uni03A1','uni03A4','uni03A0'],
}
def series():
    for group,letters in GROUPS.items():
        for g in letters:
            yield group,g+('.sc' if group=='small capitals' else '.sup' if group.startswith('raised ') and isinstance(letters,str) else '')

def slope(src):
    groups=defaultdict(list)
    with gzip.open(src/'runs.csv.gz','rt') as file:
        for row in csv.DictReader(file):
            if not (row['face'].endswith('Italic') or 'Math' in row['face']):continue
            span=float(row['high'])-float(row['low'])
            if int(row['verified'])<2 or float(row['trimmed'])>.35 or span<85:continue
            groups[row['face'],row['glyph']].append((span,row))
    return groups

def math_series():
    # A mathematical alphabet lives within an upright font. Follow the glyph
    # selected by its own alphabet, weight and size instead of the post angle.
    for variant in ('', '.s', '.ss', '.sb', '.eb'):
        for role, code in (('Italic', 0x1D434), ('Bold Italic', 0x1D468)):
            if variant in ('.sb','.eb') and role == 'Italic':
                continue
            for label, letters in (('capitals','BDEFHIJKLPRT'), ('lowercase','abdfhijklmnpqrtu')):
                for g in letters:
                    delta = ord(g)-65 if g.isupper() else ord(g)-97+26
                    n = 'u%X' % (code+delta)
                    if n == 'u1D455':
                        n = 'uni210E'
                    yield role + (variant or '.full') + ' ' + label, n+variant


def stress(font):
    # Two on-curve optical landmarks of an open s. This intentionally
    # measures the direction seen between the lobes, not a tangent.
    pen=RecordingPen()
    font.getGlyphSet()['s'].draw(pen)
    pts=[args[-1] for op,args in pen.value if args]
    top=max(p[1] for p in pts)
    upper=min((p for p in pts if .48*top<p[1]<.96*top),key=lambda p:p[0])
    bottom=min((p for p in pts if p[1]<.4*top),key=lambda p:p[0])
    return (*bottom,*upper,degrees(atan2(upper[0]-bottom[0],upper[1]-bottom[1])))

def compare(previous,current,older,newer,output):
    a,b=slope(previous),slope(current)
    output.mkdir(exist_ok=True,parents=True)
    def pick(h):
        if not h:return []
        span,r=max(h,key=lambda z:z[0])
        return [r[x] for x in 'angle angle_l angle_r low high width verified trimmed location_l location_r'.split()]
    with (output/'shafts.csv').open('w') as shaft,(output/'axes.csv').open('w') as report,(output/'stress.csv').open('w') as bowl:
        sh=csv.writer(shaft);st=csv.writer(bowl);w=csv.writer(report)
        sh.writerow('face group glyph'.split()+[q+k for q in ('before_','after_') for k in 'degrees left right low high normalWidth confirmed stability ownerLeft ownerRight'.split()])
        st.writerow(['face']+[q+k for q in ('before_','after_') for k in 'x0 y0 x1 y1 degrees'.split()])
        w.writerow('face post caretAngle group matched before_low before_median before_high after_low after_median after_high'.split())
        for y in ('Caption','','Subhead','Display'):
            for face in ('Italic','BoldItalic'):
                f='Intreccio'+y+'-'+face; name=f+'.otf'
                with TTFont(older/name) as old,TTFont(newer/name) as tt:
                    declared=-tt['post'].italicAngle
                    caret=round(degrees(atan2(tt['hhea'].caretSlopeRun,tt['hhea'].caretSlopeRise)),4)
                    assert declared==10 and abs(caret-10)<.1
                    assert tt['OS/2'].fsSelection&1 and tt['head'].macStyle&2
                    sa,sb=stress(old),stress(tt)
                    st.writerow([f,*sa,*sb])
                    paired=defaultdict(list)
                    for group,g in series():
                        oldrun,newrun=pick(a[f,g]),pick(b[f,g])
                        sh.writerow([f,group,g,*(oldrun or ['']*10),*(newrun or ['']*10)])
                        if newrun and oldrun:paired[group].append((float(oldrun[0]),float(newrun[0])))
                        if g in ('i','j','t'):
                            assert newrun and max(abs(float(u)-10) for u in newrun[:3])<.05, (f,g,newrun)
                    def extent(v):return [round(m(v),4) for m in (min,median,max)]
                    for group,ar in paired.items():
                        u,v=zip(*ar)
                        w.writerow([f,declared,caret,group,len(v),*extent(u),*extent(v)])
                    print(f, len(paired['lowercase']), extent([r[1] for r in paired['lowercase']]),'s',round(sa[-1],2),round(sb[-1],2))
            f='IntreccioMath'+y+'-Regular'
            with TTFont(newer/(f+'.otf')) as tt:
                glyphs=tt.getReverseGlyphMap()
                paired=defaultdict(list)
                for group,g in math_series():
                    if g not in glyphs:continue
                    oldrun,newrun=pick(a[f,g]),pick(b[f,g])
                    sh.writerow([f,group,g,*(oldrun or ['']*10),*(newrun or ['']*10)])
                    if newrun and oldrun:paired[group].append((float(oldrun[0]),float(newrun[0])))
                for group,ar in paired.items():
                    u,v=zip(*ar)
                    w.writerow([f,'','',group,len(v),*extent(u),*extent(v)])

if __name__=='__main__':compare(*map(Path,sys.argv[1:]))

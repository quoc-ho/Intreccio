"""Fit clearance classes to the current unhinted boundaries and existing GPOS.
Run from the checkout with a complete set of OTF files. Use --without-layer
if the input predates Clearance.json. The writer never edits a source file.
"""
import sys,collections,json,math
from pathlib import Path
import numpy as np
from fontTools.ttLib import TTFont
from pairs import profiles
from tree import ROOT
sys.path.insert(0,str(ROOT/'tests'))
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location('glyph_pairs',ROOT/'tests/pairs.py')
hb=module_from_spec(spec);spec.loader.exec_module(hb)
from clearance import remove_verified
from sources import style
def measure(path):
    tt=TTFont(path,recalcTimestamp=False)
    name=path.stem;cut,st=style(name)
    names=tt.getGlyphOrder()
    if '--without-layer' not in sys.argv:remove_verified(tt,name)
    if st=='Math':
        # Narrow contacts in non-assembled, encoded text pairs of Math.
        # This excludes nonspacing marks and extensible components.
        import unicodedata as ud
        gids=sorted({tt.getGlyphID(g) for c,g in tt.getBestCmap().items() if
                     (c<=0x24f or 0x370<=c<=0x3ff or 0x1e00<=c<0x2200 or 0x1d400<=c<0x1d800 or 0xfb00<=c<=0xfb06)
                     and ud.category(chr(c))[0] in 'LNPS' and tt['hmtx'][g][0]})
    else:gids=[i for i,g in enumerate(names) if tt['hmtx'][g][0]>0 and g not in ('.notdef','NULL','CR')]
    left,right=profiles(path,gids)
    widths=[tt['hmtx'][names[id]][0] for id in gids]
    font=hb.mapped(tt)
    def code(i):return chr((0xf0000 if len(names)>0x1900 else 0xe000)+gids[i])
    def pair(i,j):
        a,b=hb.positioned(font,code(i)+code(j),{})
        return a[1]+b[3]-a[3]+int((left[j]-right[i]).min())
    records=[]
    if st=='Math':
        # Most pairs already have ample room. Measure the actual shaped gap
        # for all near contacts, including the ones with positive kerning.
        for i,w in enumerate(widths):
            for j in np.flatnonzero((left-right[i]).min(axis=1)+w<=6):
                gap=pair(i,j)
                if gap<=6 and not names[gids[i]]==names[gids[j]]=="uni203E":records.append([[names[gids[i]]],[names[gids[j]]],4*math.ceil((16-gap)/4)])
        return records
    # The accent-shaped spacing circumflex can protrude at mid-height
    # where a turned F has a low, right-to-left arm.
    if 'uni2132' in names and 'asciicircum' in names:
        a,b=(gids.index(tt.getGlyphID(g)) for g in ('asciicircum','uni2132'))
        gap=pair(a,b)
        if gap<=8:records.append([['asciicircum'],['uni2132'],4*math.ceil((20-gap)/4)])
    frac=gids.index(tt.getGlyphID('fraction'))
    goal={'Caption':47,'Body':40,'Subhead':34,'Display':29}[cut]+(4 if 'Bold' in st else 0)
    for first in (True,False):
        groups=collections.defaultdict(list)
        for i,id in enumerate(gids):
            g=names[id]
            if i==frac:continue
            gap=pair(frac,i) if first else pair(i,frac)
            # Do not loosen already fitted numerator / denominator slots.
            if (g.endswith(('.inferior','.denominator','.subs')) if first else
                g.endswith(('.superior','.sup','superior'))) and gap>=0:continue
            if gap<goal-3:groups[4*math.ceil((goal-gap)/4)].append(g)
        for delta,members in sorted(groups.items()):
            row=[['fraction'],members] if first else [members,['fraction']]
            records.append([*row,delta])
    return records
if __name__=='__main__':
    folder=Path(sys.argv[1]);out=Path(sys.argv[2])
    result={}
    for path in sorted(folder.glob('*.otf')):
        records=measure(path)
        print(path.stem,len(records),sum(len(a)*len(b) for a,b,d in records),max((r[-1] for r in records),default=0),flush=True)
        if records:result[path.stem]=records
    assert len(list(folder.glob('*.otf')))==20
    out.write_text('{\n'+',\n'.join('  '+json.dumps(k)+': [\n'+',\n'.join('    '+json.dumps(r,separators=(',',':')) for r in values)+'\n  ]' for k,values in result.items())+'\n}\n')

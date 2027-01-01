"""Check the silhouette and measured stem of upright bold one in all cuts."""
from pathlib import Path
import sys

from fontTools.ttLib import TTFont
from oldstyle import drawing, at_origin, hint_program
from family import build, inventory


def check(folder, cut):
    face='Intreccio'+cut+'-Bold'
    f=TTFont(folder/(face+'.otf'))
    gs=f.getGlyphSet()
    donor='one.pnum' if cut in ('Caption','') else 'one'
    native=face+'/'+donor
    master=drawing(gs,donor)
    template=hint_program(f['CFF '].cff.topDictIndex[0].CharStrings,donor,0)
    assert len(template)==1 and template[0][0]=='vstem'
    faces=['Intreccio'+cut+'-'+style for style in ('Regular','Italic','Bold','BoldItalic')]
    faces.append('IntreccioMath'+cut+'-Regular')
    copies=0
    for ps in faces:
        t=TTFont(folder/(ps+'.otf'))
        G=t.getGlyphSet()
        cs=t['CFF '].cff.topDictIndex[0].CharStrings
        targets=('one','one.pnum','u1D7CF') if ps==face else ('u1D7CF',)
        for n in targets:
            result=drawing(G,n)
            dx=result[0][1][0][0]-master[0][1][0][0]
            assert at_origin(result,dx)==master,(ps,n)
            key=ps+'/'+n
            spec=inventory()['bindings'].get(key,{})
            if spec.get('role')=='lining one':
                assert template==hint_program(cs,n,dx)
                assert spec['base']==native and spec['offset']==[dx,0]
                source,=build(native)
                copy,=build(key)
                assert native in copy.parents and source.id in copy.parents
                assert copy.placement==(native,source.id,(1,0,0,1,dx,0),False)
                copies+=1
    return copies


if __name__=='__main__':
    folder=Path(sys.argv[1])/'otf'
    copies=sum(check(folder,cut) for cut in ('Caption','','Subhead','Display'))
    assert copies==14
    print('The tabular and proportional Bold 1 match U+1D7CF in all 20 faces.')

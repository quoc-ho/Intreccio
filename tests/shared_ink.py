"""Prove that live strokes reach the whole series, retaining the control set."""
import sys, json
from pathlib import Path
from design_probes import edges, expand, reach, records
from sources import load

def run(output=None):
    data=expand()
    initial=records(data)
    users=edges(data)
    del data
    log=[]
    for node, before, after, controls in (
        ('Shared.json#dot.math110','C 85 0 110','C 86 0 110',['uni2488','uni249B','uni2254']),
        ('IntreccioMath/master/contours.json#minute.s.1','C 48 0 58','C 49 0 58',
         ['minute','uni2057','primereversed.s','uni2037.ss'])):
        expected=reach(users,node)&initial.keys()
        file,key=node.split('#')
        source=load(file)
        saved=source[key]
        assert saved.count(before)==1
        try:
            source[key]=saved.replace(before,after)
            moved=records(expand())
            assert initial.keys()==moved.keys()
            actual={g for g in initial if moved[g]!=initial[g]}
            delta=sorted(actual^expected)
            print(node,len(actual),len(expected),delta[:12],flush=True)
            assert not delta
            for cut in ('','Caption','Subhead','Display'):
                face='IntreccioMath'+cut+'-Regular/'
                assert all(face+g in expected for g in controls)
                assert face+'plus' not in actual
            log.append(dict(profile=node,expected=sorted(expected),actual=sorted(actual)))
        finally:
            source[key]=saved
    assert records(expand())==initial
    if output:Path(output).write_text(json.dumps(dict(probes=log,restored=True),indent=2)+'\n')

if __name__=='__main__':
    run(*sys.argv[1:])

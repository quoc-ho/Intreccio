"""Check the live dependencies of the italic parts by perturbing the source.

Every probe re-evaluates all glyphs, even those outside the expected closure.
The donor dictionaries live only in this process. The final assertion repeats
the expansion from the restored values. The optional argument names a report.
"""
from design_probes import edges, reach, expand, records
import sys, json, copy
from pathlib import Path
from penwork import load
from family import inventory

# Read an authored landmark, a local fitted stroke, an axis or a measured cut.
PROBES = (
    ('Writing.json#Body.Italic.entry', ('outer',0), 2),
    ('Writing.json#Display.BoldItalic.foot', ('inner',0), -1),
    ('Writing.json#Caption.Italic.j', ('hook','tip',0,2), 1),
    ('Writing.json#Subhead.BoldItalic.dot', ('oval',1,2), 1),
    ('Writing.json#Body.Italic.s', ('crown',0,2), 1),
    ('Writing.json#axis', ('degrees',), 0.125),
    ('Family.json#profiles#Th.Body.Italic', ('right',), 2),
    ('Family.json#profiles#combiningLatin', ('baseline',), 1),
)
def probe(output=None):
    data=expand()
    initial=records(data)
    users=edges(data)
    del data
    sources={'Writing.json':load(),'Family.json':inventory()}
    frozen=copy.deepcopy(sources)
    results=[]
    for node,path,amount in PROBES:
        expected=reach(users,node) & initial.keys()
        target=sources
        for k in [*node.split('#'),*path[:-1]]:
            target=target[k]
        k=path[-1]
        saved=target[k]
        try:
            target[k]=saved+amount
            actual=records(expand())
            if actual.keys()!=initial.keys():
                raise ValueError('The probe changed the inventory')
            affected={g for g,x in actual.items() if x!=initial[g]}
            results.append(dict(owner=node,landmark=path,step=amount,
                            expected=sorted(expected),actual=sorted(affected)))
            print(node,len(expected),len(affected),sorted(expected^affected)[:8],flush=True)
        finally:
            target[k]=saved
    assert sources==frozen and records(expand())==initial
    if output:
        Path(output).write_text(json.dumps(dict(placements=len(initial),
                    restored=True, probes=results),indent=2)+'\n')
    for row in results:
        assert row['expected'] and row['actual']==row['expected'],row['owner']
    print('All writing and placement probes restored')
if __name__=='__main__':probe(*sys.argv[1:])

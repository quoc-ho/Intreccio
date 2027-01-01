"""Change both limits of the upper bowl constraint and check the whole inventory."""
import csv, json, gzip, sys
from pathlib import Path
from design_probes import expand,records,edges,reach,design

def run(folder):
    key='Design.json#profiles#crown.upright'
    knob=design.read('Design.json')['profiles']['crown.upright']
    initial=knob['limit']
    data=expand()
    baseline=records(data)
    declared=reach(edges(data),key)&set(baseline)
    del data
    by_limit={}
    try:
        for bound in (0,.45):
            knob['limit']=bound
            trial=records(expand())
            assert baseline.keys()==trial.keys()
            changes={k for k,v in trial.items() if baseline[k]!=v}
            assert changes<=declared,changes-declared
            by_limit[str(bound)]=sorted(changes)
    finally:
        knob['limit']=initial
    assert records(expand())==baseline
    combined=set.union(*map(set,by_limit.values()))
    assert combined
    result=dict(profile=key,baseline=initial,inventory=len(baseline),declared=sorted(declared),tests=by_limit,
        combined=sorted(combined),unchanged=sorted(declared-combined),restored=True)
    (folder/'crown-limits.json').write_text(json.dumps(result,indent=2))
    print('Crown',len(declared),'declared',len(combined),'responded',len(baseline),'restored')
if __name__=='__main__':run(Path(sys.argv[1]))

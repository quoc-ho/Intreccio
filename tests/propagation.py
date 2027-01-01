"""Mutate a named parameter in memory, re-expand all live recipes and test
the closure. No probe writes any data to the repository.
"""
import json,sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'workshop')]
from family import inventory,original,build
from crossings import recipes,frame_for
from relations import references
from tree import spec

def digest(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def main():
    inv=inventory();bindings=inv['bindings'];cr=recipes()
    cross={f+'/'+g:frame_for(f,g)['profile'] for f,gs in cr['placements'].items() for g in gs}
    assert not set(cross).intersection(bindings)
    assert {x[k] for x in bindings.values() for k in ('profile','bowl','math_axis','mark_fit') if k in x}==set(inv['profiles'])
    reverse=defaultdict(set)
    for key,record in bindings.items():
        for owner in references(record):reverse[owner].add(key)
        if 'bowl' in record:
            # Some terms only affect a subset of the opticals. Follow the
            # fields actually consumed, including the conditional spread.
            for part in build(key):
                for src in part.parents:
                    if src.startswith('Family.json#profiles#'+record['bowl']+'#'):
                        reverse[src].add(key)
        for item in ('profile','serif','bowl','math_axis','mark_fit'):
            if item in record:reverse[record[item]].add(key)
    for k,p in cross.items():reverse[p].add(k)
    def reach(node):
        seen=set();todo=[node]
        while todo:
            n=todo.pop()
            for target in reverse[n]:
                if target not in seen:todo.append(target);seen.add(target)
        return seen
    for rid in bindings:assert rid not in reach(rid),rid
    def result():
        from weight_axes import frame
        frame.cache_clear()
        build.cache_clear()
        original.cache_clear()
        return {k:digest([p.rows for p in build(k)]) for k in sorted(set(cross)|set(bindings))}
    originals=digest([inv,cr]);base=result()
    probes=[('indexed.Body.Regular','reach',2),
            ('duration.rules','pitch',1),
            ('lunate.Display','inset',2),
            ('math axis.capitals','degrees',.15),
            ('math axis.minim','degrees',.15),
            ('math axis.arched sb','degrees',.15),
            ('math axis.arched eb','degrees',.15),
            ('math axis.small r','degrees',.15),
            ('math axis.reduced hook','degrees',.1),
            ('ideographic stop.Math','stroke',1),
            ('shallow curve.Math','reach',.015625),
            ('brace sweep.Math','level',.005),('projectedHeads.BoldItalic.K','root',.035),
            ('raisedBowl.BoldItalic','tilt',.004),
            ('raisedBowl.BoldItalic','spread',.04),
            ('raisedBowl.BoldItalic','leg',.02),
            ('raisedBowl.BoldItalic','waist',.02),
            ('brace connectors.Math','thickness',2),
            ('circle.C','offset',2),('circle.R','offset',-1),('circle.F','offset',3),('circle.U','offset',2),('circle.W','offset',-1),('circle.closedP','offset',2),
            ('recording.Math','height',2),('registered.Italic','offset',2),('registered.BoldItalic','scale',.01),
            ('parallel arrows.Math','depth',.015),
            ('serif.Body.Regular','horizontal',.025),
            ('three.Body.Regular.full','ink',.003),
            ('ogonek.Body.book','weight',2),('ogonek fit.upright.cap','width',.035),
            ('cedilla.Display.book','weight',2),('cedilla fit.italic.extended','width',.035),
            ('d stroke.Body.book','weight',2),
            ('rings.Body',4,2),('rings.Math',4,2),('yen.Caption.Italic',4,1),
            ('t return.Display.Regular','lift',2),
            ('bridge.Display','depth',1),
            ('t return.script.italic','lean',.003),
            ('bridge.Subhead','depth',1),
            ('fax.Body.Bold',2,2),
            ('guillemets.Caption.Bold','width',.01),
            ('fax.Body',2,2)]
    output=[]
    for profile,key,change in probes:
        record=(cr if profile.startswith('serif.') else inv)['profiles'][profile]
        value=record[key]
        try:
            record[key]=[value[0]+change,value[1]] if key=="offset" else value+change
            altered=result()
            delta={k for k in base if altered[k]!=base[k]}
            exact='Family.json#profiles#'+profile+'#'+str(key)
            expected=reach(exact if exact in reverse else profile)
            assert delta==expected and delta,(profile,sorted(expected-delta),sorted(delta-expected))
        finally:record[key]=value
        print(profile,len(delta),'users',flush=True)
        output.append(dict(parameter=profile,field=key,amount=change,expected=sorted(expected),actual=sorted(delta)))
    assert digest([inv,cr])==originals and result()==base
    if len(sys.argv)>1:
        Path(sys.argv[1]).write_text(json.dumps(dict(probes=output,restored=True,
                                restoredDigest=digest(base),recipes=len(base)),indent=2))
    print(len(probes),'independent probes reversed cleanly')
if __name__=='__main__':main()

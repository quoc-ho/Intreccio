"""Consistency checks applied after the structural audit. Pass catalogue and propagation paths."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import csv,gzip,json,sys

def read(file):return json.loads(file.read_bytes())
def signatures(table):
    # Keys and their consumers are part of the design contract. A changed
    # hash requires examination of the exact ledger, even at constant count.
    return sha256(json.dumps({k:sorted(v) for k,v in table.items()},sort_keys=True,separators=(',',':')).encode()).hexdigest()

def check(cat,proof):
    register=read(Path(__file__).with_name('contour-register.json'))
    broad=read(cat/'dependencies.json');design=read(cat/'design.json');observed=read(cat/'observed-users.json')
    assert len(design)==66604
    assert all(set(v)<=design.keys() and k not in v for k,v in design.items())
    seen=set()
    def visit(node,stack):
        if node in seen:return
        assert node not in stack,node
        for child in design.get(node,[]):visit(child,stack|{node})
        seen.add(node)
    for rid in design:visit(rid,set())
    for name,actual in [('readable',broad),('design',design),('observed',observed)]:
        assert signatures(actual)==register['contracts'][name],name
    with (cat/'adjudication.csv').open() as f:
        inventory={v['instance']:v for v in csv.DictReader(f)}
    assert inventory.keys()==design.keys()
    # Require every confirmed edge to have a distinct, positive claim.
    justified={k:set() for k in design}
    seen_ids=set()
    with gzip.open(cat/'relationships.csv.gz','rt') as f:
        for row in csv.DictReader(f):
            assert row['id'] not in seen_ids and row['basis']
            seen_ids.add(row['id'])
            if row['status']=='confirmed':
                justified[row['instance']].add(row['candidate'])
    assert all(justified[rid]==set(targets) for rid,targets in design.items())
    # Check references to a parent inside the same glyph, including
    # repeated uses of the same part. Every junction decision must have
    # exactly one matching geometric witness.
    joins={}
    with gzip.open(cat/'continuity.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            assert r['junction'] not in joins
            joins[r['junction']]=r['instance'],r['decision']
    counts=Counter()
    active=None
    flags=Counter()
    ids=set()
    parents=set()
    with gzip.open(cat/'boundaries.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            name=r['occurrence'].split('@')[0]
            assert name in inventory and r['parent'].split('@')[0]==name
            if name!=active:
                assert parents<=ids
                ids={name};parents=set();active=name
            assert r['occurrence'] not in ids and r['basis']
            ids.add(r['occurrence']);parents.add(r['parent'])
            if r['category']=='junction':
                assert joins.pop(r['basis'])==(name,r['status'])
            if r['status']=='unresolved':flags[name]+=1
            counts[name]+=1
    assert parents<=ids and not joins
    for name,r in inventory.items():
        assert flags[name]==int(r['junction_questions'])+int(r['boundary_questions'])
        assert counts[name]==int(r['boundaries'])+int(r['junctions'])
    report=read(proof/'summary.json')
    assert report['totals']['groups_verified']==register['groups']
    assert report['totals']['previously_flagged_verified']==len(register['pending'])
    assert report['totals']['observed_edges']==sum(map(len,observed.values()))
    assert not set(report['records'])-{'exact','unused','incomplete'}
    assert read(proof/'crown-limits.json')['restored']
    print(len(inventory),'slots,',sum(counts.values()),'occurrences reconciled. All three source contracts match.')
if __name__=='__main__':check(*map(Path,sys.argv[1:]))

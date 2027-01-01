"""Cold, all-inventory replay of isolated trials in disjoint batches.

An entirely separate process runs the ordinary cached constructors. No read
tracking, dirty sets or pruning are used. Graph and observed users both
participate in partitioning but never control which glyphs are evaluated.
"""
import csv, gzip, sys, json, pickle, time, gc, os
from pathlib import Path
from collections import defaultdict, Counter
from functools import lru_cache
from multiprocessing import Pool
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from experiments import edits,sign,split_masters
import sources, design, family, crossings, serifs, parts

def names(s):return set(s.split('|')) if s else set()
def schedule(root):
    readers={};unverified=[]
    for v in csv.DictReader(gzip.open(root/'interventions.csv.gz','rt')):
        readers[v['owner']]=names(v['readers'])|names(v['declared'])
    ledger=defaultdict(list)
    for n,v in enumerate(csv.DictReader(gzip.open(root/'trials.csv.gz','rt')),2):
        if v['errors']:continue
        ids=sorted(names(v['edited']))
        assert len(ids)==(len(v['digests'].split('|')) if v['digests'] else 0)
        digests=dict(zip(ids,v['digests'].split('|')))
        ledger[v['owner']].append((n,v['trial'],digests))
    checks=[]
    for k,domain in readers.items():
        # Recheck a successful edit at each active shared site. Include
        # additional trials when they reached different sibling consumers.
        if not domain:continue
        if k not in ledger:unverified.append(k);continue
        if len(domain)<2 and not k.startswith(('Design.json#','Family.json#profiles#','Fragments.json#','Turns.json#','Endings.json#','Crossings.json#forms#','Crossings.json#profiles#','Serifs.json#','Horns.json#','Writing.json#')):
            continue
        covered=set();first=True
        for n,label,diffs in sorted(ledger[k],key=lambda t:-len(t[2])):
            if first or set(diffs)-covered:
                checks.append((domain,k,n,label,diffs));covered.update(diffs);first=False
    # All three sets must be disjoint, including unchanged but read users.
    occupied=defaultdict(set);schedule=[]
    for scope,k,n,label,diffs in sorted(checks,key=lambda r:(-len(r[0]),r[1],r[2])):
        blocked=set.union(*(occupied[s] for s in scope))
        i=0
        while i in blocked:i+=1
        if i==len(schedule):schedule.append([])
        schedule[i].append((k,n,label,diffs))
        for s in scope:occupied[s].add(i)
    schedule.append([]) # restoration control
    with gzip.open(root/'blind-plan.json.gz','wt') as f:json.dump(schedule,f,separators=(',',':'))
    print('Batches',len(schedule),'trials',len(checks),'owners',len({r[1] for r in checks}),'no valid edit',len(unverified),flush=True)
    return schedule

hooks=defaultdict(list)

def install():
    design.read=sources.load
    parts.library=lambda:sources.load('Fragments.json')
    serifs.profiles=lambda:sources.load('Serifs.json')
    serifs.turns=lambda:sources.load('Turns.json')
    crossings.recipes=lambda:sources.load('Crossings.json')
    native=sources.contour.__wrapped__
    @lru_cache(None)
    def curve(*a,**kw):
        result=native(*a,**kw)
        for fn in hooks.get(('boundary',a[0]),()):result=fn('boundary',a,result)
        for key,*_ in result[1]:
            if ('method',key) in hooks:
                result=hooks['method',key][0]('boundary',a,result)
                break
        return result
    sources.contour=family.contour=curve
    placing=sources.placements
    @lru_cache(None)
    def seats(*a):
        v=placing(*a)
        for key in set(row[4] for row in v[1] if row[4]):
            for fn in hooks.get(('alias',key),()):v=fn('placement',a,v)
        return v
    family.placements=sources.placements=seats
    original=family.build.__wrapped__
    @lru_cache(None)
    def build(*a):
        value=original(*a)
        for fn in hooks.get(('unit',a[0]),()):value=fn('unit',a,value)
        return value
    family.build=build
    create=crossings.make
    def draw(*a):
        value=create(*a)
        for fn in hooks.get(('crossing','/'.join(a)),()):value=fn('crossing',a,value)
        return value
    crossings.make=draw
    import letters,weight_axes
    old=letters.retip
    def project(z,p,which,projection=None):
        if projection and '_test' in projection:p=dict(p,horizontal=p['horizontal']+projection['_test'])
        return old(z,p,which,projection)
    letters.retip=project

def locate(k):
    f,*sub=k.split('#')
    value=sources.load(f)
    if f in ('Family.json','Crossings.json','Serifs.json') or f.endswith('/settings.json') or f=='Design.json':
        section=sub.pop(0);value=value[section]
        if f=='Crossings.json' and section=='placements':
            a,b=sub[0].split('/');return value[a],b
    return value,sub[0]

def stimuli(batch):
    restore=[]
    for k,n,label,_ in batch:
        mapping,index=locate(k)
        raw=mapping[index]
        action=next((v for v in edits(k,raw) if v[0]==label),None)
        assert action,(k,label)
        _,obj,fn=action
        if not fn:
            restore.append((mapping,index,raw))
            mapping[index]=obj
        elif label.startswith('selector'):hooks['alias',k].append(fn)
        elif label.startswith('algorithmic'):hooks['method',k].append(fn)
        elif k.startswith('Family.json#'):hooks['unit',k.split('#')[2]].append(fn)
        elif k.startswith('Crossings.json#'):hooks['crossing',k.split('#')[2]].append(fn)
        else:hooks['boundary',k.removesuffix('#input')].append(fn)
    return restore

def initialize(data,root):
    global records,output
    output=Path(root);install()
    import encoded_superiors
    for key in json.loads((output/'blind-inputs.json').read_bytes()):split_masters.add(key)
    F,P=pickle.load(open(data,'rb'))[:2]
    records={}
    for face,gs in F.items():
        encoded_superiors.sources(face)
        for g,(width,seq) in gs.items():
            records[face+'/'+g]=sign(width,[(k,family.translate(P[k],x,y)) for k,x,y in seq])
    del F,P
    gc.collect()

def verify(item):
    i,batch=item
    import weight_axes
    start=time.monotonic()
    plan={rid:signature for _,_,_,output_hashes in batch for rid,signature in output_hashes.items()}
    assert len(plan)==sum(len(e[-1]) for e in batch)
    def clear():
        for f in (weight_axes.frame,family.build,family.original,sources.placements,sources.contour):
            f.cache_clear()
    clear();hooks.clear()
    restore=stimuli(batch)
    changed=set();errors=[];fingerprint=sha256()
    try:
        for rid,reference in records.items():
            try:
                width=sources.placements(*rid.split('/'))[0]
                result=sign(width,[(p.id,p.rows) for p in family.build(rid)])
                fingerprint.update(bytes.fromhex(result))
                if result!=reference:changed.add(rid)
                if result!=plan.get(rid,reference):errors.append([rid,plan.get(rid,reference),result])
            except Exception as exc:errors.append([rid,'error',str(exc)[:180]])
    finally:
        for mapping,k,raw in restore:mapping[k]=raw
        hooks.clear();clear()
    result=dict(batch=i,probes=len(batch),inventory=len(records),expected=len(plan),observed=len(changed),
                missing=sorted(set(plan)-changed),extra=sorted(changed-set(plan)),mismatches=errors,
                digest=fingerprint.hexdigest())
    (output/'batches'/('%04d.json'%i)).write_text(json.dumps(result))
    print(i,len(batch),len(plan),len(changed),len(errors),round(time.monotonic()-start,1),str(errors[:1])[:110],flush=True)
    return not errors

def run(snapshot,cat,folder,workers='2'):
    root=Path(folder);(root/'batches').mkdir(exist_ok=True)
    split=[key for key in json.loads((Path(cat)/'dependencies.json').read_bytes()) if key.endswith('#entry and return')]
    (root/'blind-inputs.json').write_text(json.dumps([k.rsplit('#',1)[0]+'#input' for k in split]))
    batches=schedule(root)
    tasks=list(enumerate(batches))
    with Pool(int(workers),initializer=initialize,initargs=(snapshot,folder)) as p:
        passed=list(p.imap_unordered(verify,tasks))
        assert all(passed),'Inspect failed batches'
if __name__=='__main__':run(*sys.argv[1:])

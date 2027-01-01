"""Probe every coordinate of complete turn records which initially had no response.

Run in a new process after isolate.py. The entry set is discovered from the
catalogue snapshot. No fonts are written. Includes both signs and all controls.
"""
import csv,gzip,sys,re,pickle,json
from pathlib import Path
from collections import Counter
import isolate as q
from experiments import numbers,amend,sign

def sweep(raw):
    if isinstance(raw,str):
        words=raw.split()
        for j,w in enumerate(words):
            if not re.fullmatch('-?[0-9]+',w):continue
            for sign_ in (1,-1):
                local=words.copy();local[j]=str(int(w)+sign_)
                yield str(j),sign_,' '.join(local)
    else:
        for address,n in numbers(raw):
            for sign_ in (1,-1):
                yield '.'.join(map(str,address)),sign_,amend(raw,address,n+sign_)

def run(snapshot,folder):
    F,P=pickle.load(open(snapshot,'rb'))[:2]
    with gzip.open(folder/'interventions.csv.gz','rt') as f:
        records=[v for v in csv.DictReader(f) if not v['changed'] and v['declared']]
    for f,gs in F.items():
        q.encoded_superiors.sources(f)
        for g in gs:q.evaluate(f+'/'+g)
    counters=Counter();all_effects={}
    with gzip.open(folder/'coordinate-sweep.csv.gz','wt',newline='') as o:
        w=csv.writer(o);w.writerow('owner coordinate step changed_sources changed_glyphs errors'.split())
        for r in records:
            k=r['owner'];mapping,key=q.where[k]
            raw=mapping[key]
            q.dirty=q.closure(k)
            affected=sorted(e[1] for e in q.dirty if e[0]=='output')
            before=set();users=set();ran=0;bad=0
            for field,amount,val in sweep(raw):
                q.trial=k;q.new={};moving=set();changed=set();errors=[]
                try:
                    mapping[key]=val
                    for rid in affected:
                        try:
                            width,parts=q.evaluate(rid)
                            w0,old=q.base['output',rid]
                            if width!=w0 or not q.rows_equal(old,parts):moving.add(rid)
                        except Exception as e:errors.append(rid+' '+type(e).__name__+' '+str(e)[:105])
                    for node,value in q.new.items():
                        if node[0]=='boundary' and node in q.base and value[0]!=q.base[node][0]:changed.add(node[1])
                finally:
                    mapping[key]=raw;q.new={};q.trial=None
                w.writerow([k,field,amount,'|'.join(sorted(changed)),'|'.join(sorted(moving)),'|'.join(errors)])
                if not errors:
                    users.update(moving);before.update(changed);ran+=1
                else:bad+=1
            assert not users-set(r['declared'].split('|')),(k,users)
            state='effective' if users else 'absorbed after master expansion' if before else 'constrained by constructor' if not ran else 'no measured effect at master'
            counters[state]+=1
            all_effects[k]=dict(status=state,active=sorted(users),changed_masters=sorted(before),valid=ran,guarded=bad)
    (folder/'coordinate-sweep.json').write_text(json.dumps(all_effects,indent=2))
    print(dict(counters))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

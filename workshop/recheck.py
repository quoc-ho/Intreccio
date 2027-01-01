"""Reconcile a blind continuity and topology sweep, preserving even small triggers."""
from collections import Counter
from pathlib import Path
import csv, gzip, sys, json
def inventory(folder,events):
    data={}
    for src in sorted(folder.glob('Intreccio*.csv.gz')):
        if ('.events.' in src.name) != events:continue
        with gzip.open(src,'rt') as stream:
            for row in csv.DictReader(stream):
                k=row['id' if events else 'instance']
                if k in data:raise ValueError('Ambiguous key '+k)
                data[k]=row
    return data

def compare(start,stop,out):
    out.mkdir(parents=True,exist_ok=True)
    a,b=(inventory(p,False) for p in (start,stop))
    assert a and b and a.keys()<=b.keys()
    old,new=(inventory(p,True) for p in (start,stop))
    changes=Counter()
    with (out/'topology.csv').open('w') as stream:
        w=csv.writer(stream);levels='rings holes components'.split()
        w.writerow(['instance','id','state',*['was_'+s for s in levels],*levels])
        for key,r in sorted(b.items()):
            v=a.get(key,{})
            before=[v.get(t) for t in levels]
            after=[r[t] for t in levels]
            if before!=after:
                state='changed' if v else 'additional slot'
                changes[state]+=1
                w.writerow([key,r['gid'],state,*before,*after])
    stats={}
    with gzip.open(out/'comparisons.csv.gz','wt',compresslevel=5) as stream:
        w=csv.writer(stream); w.writerow('id instance issue contour endpoint status before after x0 y0 x1 y1'.split())
        for k in sorted(new.keys()|old.keys()):
            u,v=old.get(k,{}),new.get(k,{})
            q=v or u
            if u and v:
                status='same' if u==v else 'remeasure'
            else:status='new' if v else 'cleared'
            stats.setdefault(q['issue'],Counter())[status]+=1
            w.writerow([k,q['instance'],q['issue'],q['contour'],q['endpoint'],status,u.get('measure'),v.get('measure'),u.get('x'),u.get('y'),v.get('x'),v.get('y')])
    results=dict(old=len(a),new=len(b),beforeSegments=sum(int(v['segments']) for v in a.values()),
        afterSegments=sum(int(v['segments']) for v in b.values()),topology=changes,triggers=stats)
    print(json.dumps(results))
    (out/'totals.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':compare(*map(Path,sys.argv[1:]))

"""Inspect the authored build chain or follow design tags without treating them as dependencies."""
from pathlib import Path
import json,argparse,collections,gzip,csv
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('mode',choices=['glyph','depends','users','similar','part','landmarks','width','parameter','incorporates','junction','role','constituents','contains','compare','observed','affected-by','claims','decision'])
p.add_argument('key')
p.add_argument('--direct',action='store_true')
p.add_argument('--catalogue',type=Path,default=Path(__file__).resolve().parents[1]/'work/catalogue')
a=p.parse_args()
cat=a.catalogue
def read(name):return json.loads((cat/(name+'.json')).read_text())
def show(obj):print(json.dumps(obj,ensure_ascii=False,indent=2))
def rows(key):
    with (cat/'manifest.json').open('rb') as f:
        for line in f:
            if key.encode() not in line:continue
            yield next(iter(json.loads(b'{'+line[1:]+b'}').items()))
if a.mode in ('observed','affected-by'):
    active=read('observed-users')
    if a.mode=='observed':
        if a.key not in active:p.error('No individual experiment for this key')
        result=active[a.key]
    else:
        result=[k for k,vs in active.items() if a.key in vs]
    for item in sorted(result):print(item)
elif a.mode in ('claims','decision'):
    # Candidate identity is preserved even for negative decisions.
    found=False
    for filename,field in [('relationships','id'),('continuity','junction'),('boundaries','occurrence')]:
        with gzip.open(cat/(filename+'.csv.gz'),'rt') as f:
            for r in csv.DictReader(f):
                slot=r.get('instance') or r[field].partition('@')[0]
                if (a.mode=='claims' and slot==a.key) or (a.mode=='decision' and
                       (r[field]==a.key or (r.get('category')=='junction' and r['basis']==a.key))):
                    show(r);found=True
    if not found:p.error('No matching decision in this catalogue')
elif a.mode in ('users','depends','constituents','contains','compare'):
    graph=read('dependencies' if a.mode in ('users','depends') else 'comparisons' if a.mode=='compare' else 'design')
    if a.mode in ('users','contains'):
        reverse=collections.defaultdict(set)
        for k,ls in graph.items():
            for child in ls:reverse[child].add(k)
        graph=reverse
    seen=set();pending=[a.key]
    while pending:
        node=pending.pop()
        for child in graph.get(node,[]):
            if child!=a.key and child not in seen:
                seen.add(child)
                if not a.direct:pending.append(child)
    for k in sorted(seen):print(k)
elif a.mode=='role':
    with (cat/'roles.csv').open() as f:
        for item in csv.DictReader(f):
            if item['instance']==a.key:show(item);break
elif a.mode=='parameter':
    library=read('profiles')
    key=a.key
    fields=[]
    while key not in library and '#' in key:
        key,field=key.rsplit('#',1)
        fields.append(field)
    if key not in library:p.error('Unknown source '+a.key)
    record=library[key]
    for field in reversed(fields):record=record[int(field) if isinstance(record,list) else field]
    show(record)
elif a.mode=='landmarks':
    wanted=collections.defaultdict(list)
    for rid,g in rows(a.key):
        if rid==a.key:
            for occ in g['occurrences']:
                if 'contour' in occ:wanted[occ['source']].append([occ['contour'],occ['at']])
            break
    if not wanted:wanted[a.key]=[]
    with gzip.open(cat/'landmarks.jsonl.gz','rt') as lines:
        fields=json.loads(next(lines))
        for line in lines:
            name,data=json.loads(line)
            if name not in wanted:continue
            show(dict(owner=name,placements=wanted.pop(name),events=fields['events'],
                      edges=[dict(zip(fields['columns'],vals)) for vals in data]))
            if not wanted:break
    if wanted:p.error('Unknown active owner(s) '+', '.join(wanted))
elif a.mode=='junction':
    with (cat/'junctions.csv').open() as f:
        for i,line in enumerate(f):
            if i==0 or line.startswith(a.key+','):print(line.rstrip())
elif a.mode=='width':
    with gzip.open(cat/'normals.csv.gz','rt') as f:
        for i,line in enumerate(f):
            if i==0 or line.startswith(a.key+','):print(line.rstrip())
elif a.mode=='similar':
    for group,ls in read('groups').items():
        if a.key in ls or group==a.key:show([group,ls])
else:
    for key,row in rows(a.key):
        if a.mode=='glyph' and key==a.key:show(row);break
        if a.mode=='incorporates' and a.key in row['designUses']:print(key)
        if a.mode=='part':
            for o in row['occurrences']:
                if a.key in (o['id'],o['source'],o['part'],o['role']):print(o['id'],o['source'],o['role'],o.get('at',o.get('anchor','')))

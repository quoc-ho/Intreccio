"""Make the self-contained, diagnostic reader from the adjudicated catalogue."""
from pathlib import Path
import sys, json, gzip, csv, pickle,base64,collections
from interpret import items
from tree import translate
def zipped(obj):
    raw=json.dumps(obj,separators=(',',':'),ensure_ascii=False).encode()
    return base64.b64encode(gzip.compress(raw,compresslevel=4,mtime=0)).decode()
def run(snapshot,cat,folder,dest):
    F,P=pickle.load(open(snapshot,'rb'))[:2]
    load=lambda name:json.loads((cat/name).read_bytes())
    links=collections.defaultdict(list);back=collections.defaultdict(list)
    for r in csv.DictReader(gzip.open(cat/'relationships.csv.gz','rt')):
        links[r['instance']].append([r['candidate'],r['status'],r['basis'],[int(v) for v in r['contours'].split(',') if v],r['id']])
        if r['status']=='confirmed':back[r['candidate']].append(r['instance'])
    reasons={}
    for r in csv.DictReader(gzip.open(cat/'continuity.csv.gz','rt')):
        reasons[r['junction']]=r['reason']
    # Aggregate the declared transitive users independently of the probes.
    from functools import lru_cache
    rev=collections.defaultdict(list)
    for k,vs in load('dependencies.json').items():
        for v in vs:rev[v].append(k)
    @lru_cache(None)
    def consumers(k):
        return frozenset([k] if '#' not in k else ()).union(*(consumers(q) for q in rev.get(k,())))
    actual=load('observed-users.json')
    index={};locations=collections.defaultdict(list);claims=iter(csv.DictReader(gzip.open(cat/'boundaries.csv.gz','rt')))
    groups=collections.defaultdict(list)
    for row in csv.DictReader(open(folder/'ancestry.csv')):
        for k in row['members'].split('|'):
            groups[k].append([row['group'],row['relationship'],row['owner'],row['stimulus'],row['action'],int(row['formerly_open'])])
    block={};serial=0;chunks=[];srcs=set()
    for rid,m in items(cat/'manifest.json'):
        face,g=rid.split('/');w,raw=F[face][g]
        contours=[translate(P[k],x,y) for k,x,y in raw]
        ink={v['id']:v['contour'] for v in m['occurrences'] if 'contour' in v}
        objects=[];opencount=0;flag=False
        for v in m['occurrences']:
            row=next(claims);assert row['occurrence']==v['id']
            kind=row['category'];owner=v['source'];srcs.add(owner)
            i=v.get('contour',ink.get(v['parent'],-1));basis=row['basis']
            loc=[];extra=''
            if kind=='junction':
                ev=v['evidence']
                loc=v['segments'];basis=reasons[basis]+' · '+basis
                extra='Widths '+(ev['widthA'] or '?')+' / '+(ev['widthB'] or '?')+' · gap '+ev['length']+' · offset '+ev['offset']+' · '+ev['angle']+'°'
            elif kind=='span':loc=[[i,k] for k in range(max(1,v['commands'][0]),v['commands'][1])]
            elif kind=='edge':loc=[[i,v['command']]]
            elif kind=='sweep':loc=[[i,k] for k in v['edges']]
            elif kind=='contour':
                loc=[[i,0]]
                if v.get('donor'):extra=v['donor']+' · '+str(v['matrix'])+(' reversed' if v.get('reversed') else '')
            opencount+=row['status']=='unresolved'
            if kind=='contour':
                for tagged in groups.get(owner,()):
                    locations[tagged[0]].append(v['id'])
                    if tagged[5]:flag=True
            objects.append([row['verified_role'] or v['role'],row['status'],basis,owner,loc,kind,v['id'].split('@')[-1],extra,v['role'] if row['verified_role'] else ''])
        index.setdefault(face,[]).append([g,m['unicode'],opencount,int(flag),serial])
        d=m['design']
        block[rid]=[d['description'],d['kind'],d['continuation'],w,contours,objects,links.get(rid,[]),back.get(rid,[])]
        if len(block)==256:
            chunks.append(zipped(block));block={};serial+=1
    if block:chunks.append(zipped(block))
    assert next(claims,None) is None
    sources={k:[sorted(consumers(k)),actual.get(k),groups.get(k)] for k in sorted(srcs)}
    assert len(locations)==len({r[0] for data in groups.values() for r in data})
    payload=zipped(index),zipped(sources),chunks,zipped(locations)
    template=Path(__file__).with_name('structure.html').read_text()
    dest.write_text(template.replace('__DATA__',json.dumps(payload,separators=(',',':'))))
    print(len(chunks),len(sources),dest.stat().st_size)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

"""Trace the actual placed master of every equal contour, with optional live tests."""
from pathlib import Path
from functools import lru_cache
from collections import Counter,defaultdict
from hashlib import sha256
import csv,json,sys,gzip
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import family,crossings
from sources import contour

def code(members):
    return sha256(('\0'.join(members)).encode()).hexdigest()[:16]

def analyze(cat,filename,tests=None):
    graph=json.loads((cat/'dependencies.json').read_bytes())
    groups=json.loads((cat/'equal-contours.json').read_bytes())
    historic=json.loads((ROOT/'tests/contour-register.json').read_bytes())
    pending=set(historic['pending'])
    byid={code(sorted(set(g))):sorted(set(g)) for g in groups}
    assert len(byid)==len(groups)
    seen=sha256(('\n'.join(sorted(byid))+'\n').encode()).hexdigest()
    active=set(k for g in groups for k in g)
    spec=family.inventory()['bindings'];parts={}
    for rid in spec:
        for p in family.build(rid):parts[p.id]=p
    witnesses=defaultdict(set);meta={};results={}
    if tests:
        with gzip.open(tests/'interventions.csv.gz','rt') as f:
            for v in csv.DictReader(f):results[v['owner']]=v
        with gzip.open(tests/'trials.csv.gz','rt') as f:
            for n,v in enumerate(csv.DictReader(f),2):
                if v['errors']:continue
                used=active.intersection(v['reshaped_paths'].split('|'))
                if used:
                    for k in used:witnesses[k].add(n)
                    meta[n]=v
    @lru_cache(None)
    def parents(k):return frozenset({k}).union(*(parents(v) for v in graph.get(k,())))
    @lru_cache(None)
    def track(k):
        if k not in parts or not parts[k].placement:return k,()
        donor,src,matrix,reverse=parts[k].placement
        final,trail=track(src)
        return final,((donor,src,matrix,reverse),*trail)
    def frame(k):
        f,g=k.split('#')[2].split('/')
        return 'Crossings.json#forms#'+crossings.recipes()['placements'][f][g][0]
    def span(k):
        z,tags=contour(k)
        # Only a single full interval can support a whole-contour claim.
        return {s for s,a,b,tag in tags if a<=1 and b>=len(z)}
    def construction(terminals,common):
        ordered=sorted(terminals);first=ordered[0]
        if len(ordered)==1:
            if first.startswith('Crossings.json#'):return 'crossing form',frame(first),'One projected boundary followed through donor placements.'
            if first in parts:
                return 'placed construction',first,'One generated part followed through the exact placed donor.'
            return 'placed master',first,'Every copy resolves to this master, including any local placement or winding reversal.'
        if all(k.startswith('Crossings.json#') for k in ordered):
            plans={frame(k) for k in ordered}
            roles={k.split('#')[-1] for k in ordered}
            if len(plans)==1 and len(roles)==1:return 'crossing form',plans.pop(),'Same stroke plan and boundary role. Sidebearings remain on the recipient.'
        if all(k in parts for k in ordered):
            recipes=[spec[k.split('#')[2]] for k in ordered]
            methods={r['method'] for r in recipes}
            if methods=={'capital eng'}:
                hooks={s for k in ordered for s,a,b,tag in parts[k].spans if tag=='Eng diagonal landing and hook'}
                paths={k for k in common if k.startswith('Components/Contours.json#')}
                if len(hooks)==1 and hooks<=paths and len(paths)==2:
                    return 'shared N and hook','|'.join(sorted(paths)),'Common diagonal, paired shafts and hook. Each face fits their junction in the Eng constructor.'
            profiles={r.get('profile') for r in recipes}
            if len(methods)==1 and len(profiles)==1 and None not in profiles:
                p='Family.json#profiles#'+next(iter(profiles))
                fits={r.get('mark_fit') for r in recipes}
                if len(fits)==1 and None not in fits:p+='|Family.json#profiles#'+next(iter(fits))
                return 'shared '+next(iter(methods)),p,'Same builder and editable controls. Local measurements and joins remain with the consuming recipes.'
        if not any(k in parts or k.startswith('Crossings.json#') for k in ordered):
            spans=set.intersection(*(span(k) for k in ordered))
            if spans:return 'whole interval','|'.join(sorted(spans)),'The same displacement sequence covers every drawn segment.'
            dots={s for s in common if s.startswith('Writing.json#') and s.endswith('.dot')}
            if dots:return 'written dot','|'.join(sorted(dots)),'Same live pen and dot. Letter-specific attachment positions are independent.'
        return 'unresolved','','Requires direct source investigation.'
    summary=defaultdict(Counter)
    with filename.open('w',newline='') as out, gzip.open(filename.with_name('member-origins.csv.gz'),'wt',newline='') as trail:
        w=csv.writer(out);m=csv.writer(trail)
        w.writerow('group count formerly_open relationship owner basis trial_line stimulus action witness_scope common_paths common_inputs members'.split())
        m.writerow('group member terminal transforms'.split())
        for gid,members in sorted(byid.items()):
            common=set.intersection(*(set(parents(k)) for k in members))
            terminals=set()
            for k in members:
                origin,sequence=track(k);terminals.add(origin)
                m.writerow([gid,k,origin,json.dumps(sequence,separators=(',',':'))])
            rel,owner,detail=construction(terminals,common)
            choices=set.intersection(*(witnesses[k] for k in members))
            def rank(n):
                k=meta[n]['owner']
                return (results[k]['state']!='exact',k not in owner.split('|'),k not in terminals,k not in common,len(meta[n]['edited']),n)
            n=min(choices,key=rank) if choices else ''
            v=meta.get(n,{});witness=v.get('owner','')
            scope=results[witness]['state'] if witness else 'not tested'
            raw=sorted(k for k in common if any(x in k for x in ('/outlines.json#','/paths.json#','/Contours.json#','/contours.json#','Shared.json#')))
            w.writerow([gid,len(members),int(gid in pending),rel,owner,detail,n,witness,v.get('trial',''),scope,'|'.join(raw),'|'.join(sorted(common-set(raw))),'|'.join(members)])
            for k in ['all']+(['prior'] if gid in pending else []):summary[k][rel]+=1
            summary['witnesses'][scope]+=1
    report=dict(groups=len(groups),unchanged=seen==historic['digest'],historical=len(pending.intersection(byid)),categories=summary)
    filename.with_suffix('.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
    if tests:
        assert report['unchanged'] and not summary['all']['unresolved']
        assert not summary['witnesses']['not tested']
if __name__=='__main__':analyze(*map(Path,sys.argv[1:]))

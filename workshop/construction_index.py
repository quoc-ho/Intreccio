"""Machine-readable usage, family index, and shared profile references."""
from tree import *
import csv
from crossings import recipes,frame_for
def report(snapshot,cat):
    F,P,T,R,L,K=pickle.load(snapshot.open('rb'));refs=defaultdict(set);u=users(F)
    for k,spans in T.items():
        for src,a,b,tag in spans:refs[src].add(k)
    for name,gs in recipes()['placements'].items():
        for g in gs:
            z=frame_for(name,g)
            for k,x,y in F[name][g][1]:refs['Crossings.json#forms#'+z['form']].add(k)
    from family import inventory,build,profile_for
    for rid,s in inventory()['bindings'].items():
        for p in build(rid):
            for key in p.parents:
                if key.startswith(('Family.json#profiles#','Crossings.json#profiles#')):refs[key].add(p.id)
    table={k:{'owners':sorted(v),'uses':sum(len(u[t]) for t in v)} for k,v in refs.items()}
    dump(cat/'reuse.json',table)
    dump(cat/'profile-users.json',{k:sorted(set(u[k])) for k in P if k.startswith(('Crossings.','Family.')) or any(v[0].startswith('Design.json') for v in T[k])})
    inv=json.loads((cat/'inventory.json').read_bytes())
    compact=defaultdict(dict)
    with (cat/'manifest.json').open() as f:
        for line in f:
            if line.strip()=='}':break
            rid,m=next(iter(json.loads('{'+line[1:]+'}').items()))
            face,g=rid.split('/',1)
            compact[g][face]=[m['design']['group'],m['changed']]
    # Secondary profiles (e.g. the raised B/R bowl) enter through a part.
    # Always follow the same edges as query.py users. A glyph may reach
    # the same profile through several contours or through another glyph.
    reverse=defaultdict(set)
    for node,parents in json.loads((cat/'dependencies.json').read_bytes()).items():
        for parent in parents:reverse[parent].add(node)
    def consumers(key):
        pending=[key];visited=set()
        while pending:
            node=pending.pop()
            for child in reverse[node]-visited:
                visited.add(child)
                pending.append(child)
        return sorted(r for r in visited if r.split('/',1)[0] in F and '/' in r)
    with (cat/'Construction-index.md').open('w') as file:
        def line(s):print(s,file=file)
        line('# Intreccio · Construction index\n')
        line('Look up a profile in the reader or follow its exact key with the query command. The index counts placements separately from editable forms. The text and Math inventories overlap. Use the manifest for bounding boxes, contour references and named spans.\n')
        line('## Authored constructions\n')
        line('| Profile | Forms | Instances | Example |')
        line('|---|---:|---:|---|')
        for name in sorted(recipes()['profiles']):
            key='Crossings.json#profiles#'+name;parts=table[key]['owners']
            inst=sorted(set(r for k in parts for r in u[k]));forms={frame_for(*r.split('/'))['form'] for r in inst if r.split('/')[1] in recipes()['placements'][r.split('/')[0]]}
            line(f'| `{key}` | {len(forms)} | {len(inst)} | `{inst[0]}` |')
        line('\n## Shared design recipes\n')
        line('| Profile | Primary bindings | Glyphs reached | Example |')
        line('|---|---:|---:|---|')
        primary=Counter(v.get('profile') for v in inventory()['bindings'].values())
        for name in sorted(inventory()['profiles']):
            key=profile_for(name)
            inst=consumers(key)
            if not inst:raise ValueError(f'No emitted glyph reaches {key}')
            line(f'| `{key}` | {primary[name]} | {len(inst)} | `{inst[0]}` |')
        line('\n## Coverage\n')
        line('| Face | Glyphs | Unencoded | Blank | Changed |')
        line('|---|---:|---:|---:|---:|')
        for face,row in inv['faces'].items():line('| '+face+' | '+' | '.join(str(row.get(k,0)) for k in ['rows','unencoded','blank','changed'])+' |')
        line('\n## All logical names\n')
        line('| Name | Faces | Changed | Group |')
        line('|---|---:|---:|---|')
        for g,v in sorted(compact.items()):line('| `'+g+'` | '+str(len(v))+' | '+str(sum(t[1] for t in v.values()))+' | '+', '.join(sorted({t[0].replace('|','/') for t in v.values()}))+' |')
if __name__=='__main__':report(*map(Path,sys.argv[1:]))

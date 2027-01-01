"""Inventory the same sources the compiler reads, retaining ownership across layers."""
from pathlib import Path
from functools import lru_cache
from collections import defaultdict,Counter
from hashlib import sha256
import sys,json,re,pickle
ROOT=Path(__file__).resolve().parents[1]
S=ROOT/'src'
sys.path.insert(0,str(S))
from compiler import expand_path,path_commands
from serifs import resolve
def dump(p,obj):
    Path(p).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')))
def pretty(p,obj):
    Path(p).write_text('{\n'+',\n'.join('  '+json.dumps(k)+': '+json.dumps(v,ensure_ascii=False,separators=(',',':')) for k,v in obj.items())+'\n}\n')
def digest(f):return sha256(Path(f).read_bytes()).hexdigest()
@lru_cache(None)
def load(f):return json.loads((S/f).read_text())
def owner(f,key):return f+'#'+key
def translate(rows,x,y):
    return [[v+(x if i%2==0 else y) for i,v in enumerate(r)] for r in rows]
def normal(rows):
    return tuple(map(tuple,translate(rows,-rows[0][0],-rows[0][1])))
def svg(rows,close=True):
    return ''.join(('M' if not i else 'L' if len(row)==2 else 'C')+' '.join(map(str,row)) for i,row in enumerate(rows))+('Z' if close and rows else '')
def spec():
    for cut in ['Caption','Body','Subhead','Display']:
        for st in ['Regular','Italic','Bold','BoldItalic','Math']:
            yield 'Intreccio'+('Math' if st=='Math' else '')+('' if cut=='Body' else cut)+'-'+('Regular' if st=='Math' else st),cut,st
from sources import placements,contour,layers,tokens
def tree(designed=True):
    pool={};parts={};faces={};allkeys=set();routing={};routes={}
    for name,cut,st in spec():
        gf,pf,of,og,cf=layers(name)
        for f in [pf,'Shared.json','Components/Contours.json']+([of] if cut!='Body' else []):
            allkeys.update(owner(f,k) for k in load(f))
        faces[name]={};routing[name]={}
        for g in load(gf):
            width,raw,route=placements(name,g)
            li=[];via=[]
            for src,x,y,place,alias in raw:
                if src not in pool:pool[src],parts[src]=contour(src,designed)
                li.append((src,x,y))
                via.append([place,alias])
            faces[name][g]=(width,li)
            routing[name][g]=via
            routes[name+'/'+g]=route
    from crossings import recipes,make
    for name,entries in recipes()['placements'].items():
        for g in entries:
            width=faces[name][g][0]
            paths,records,hints,plan=make(name,g)
            pool.update(paths);parts.update(records)
            faces[name][g]=(width,[(src,0,0) for src in paths])
            routing[name][g]=[['Crossings.json#placements#'+name+'/'+g,plan] for k in paths]
            routes[name+'/'+g]=['constructed',plan]
            allkeys.update(paths)
    from family import inventory,build,key_for
    for rid in inventory()['bindings']:
        face,g=rid.split('/',1)
        result=build(rid)
        width=faces[face][g][0]
        config=inventory()['bindings'][rid]
        if 's metrics' in config:
            from upright_s import advance_delta
            width+=advance_delta(config)
        li=[];via=[];binding=key_for(rid)
        for i,part in enumerate(result):
            k=part.id
            if k in pool:assert pool[k]==part.rows
            pool[k]=part.rows
            parts[k]=list(part.spans)
            allkeys.add(k)
            li.append((k,0,0))
            via.append([binding,''])
        faces[face][g]=(width,li)
        routing[face][g]=via
        routes[rid]=['family',binding]
    # Expand horizontal MATH construction from the same final contours.
    # Shared names in the two long series resolve to one contour owner.
    from math_arrows import apply as horizontal
    for name,cut,style in spec():
        if style!='Math':continue
        slots=faces[name]
        glyphs={g:[w,0,items] for g,(w,items) in slots.items()}
        paths={k:[('M' if not j else 'L' if len(r)==2 else 'C',tuple(r))
                  for j,r in enumerate(pool[k])] for w,items in slots.values() for k,x,y in items}
        construction=json.loads((S/'IntreccioMath/master/construction.json').read_bytes())
        made=horizontal(glyphs,paths,{},construction)
        for g,(width,_,items) in glyphs.items():
            if g not in made:continue
            label='math_arrows.py#'+('WIDTHS' if '.w' in g else 'apply')
            li=[]
            for key,x,y in items:
                source='math_arrows.py#'+key.split('/',1)[1]
                z=[list(r) for op,r in paths[key]]
                if source in pool:assert pool[source]==z,(name,g)
                pool[source]=z
                parts[source]=[]
                allkeys.add(source)
                li.append((source,x,y))
            slots[g]=(width,li)
            routing[name][g]=[[label,''] for _ in li]
            routes[name+'/'+g]=['horizontal MATH',label]
    used=users(faces)
    for src in set(pool)-set(used):del pool[src],parts[src]
    return faces,pool,parts,routing,routes,allkeys
def users(faces):
    u=defaultdict(list)
    for face,G in faces.items():
        for g,(_,ls) in G.items():
            for k,x,y in ls:u[k].append(face+'/'+g)
    return u
if __name__=='__main__':
    data=tree();faces,pool,parts,route,pl,keys=data
    print(len(pool),len(keys),len(set(normal(r) for r in pool.values())),sum(map(len,parts.values())),Counter(r[0] for r in pl.values()))
    with open(sys.argv[1],'wb') as f:pickle.dump(data,f)

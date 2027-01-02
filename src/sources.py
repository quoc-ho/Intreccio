"""Resolve authored contour identities for both the compiler and the catalogue."""
from functools import lru_cache
from pathlib import Path
import json
from compiler import path_commands,expand_path
from design import construct
from parts import follow,expand

S=Path(__file__).resolve().parent

@lru_cache(None)
def load(f):
    from spacing import unique
    return json.loads((S/f).read_bytes(), object_pairs_hook=unique)

def owner(f,key):
    return f+'#'+key

def style(face):
    family,st=face.split('-')
    return family.removeprefix('Intreccio').removeprefix('Math') or 'Body', 'Math' if 'Math' in family else st

@lru_cache(None)
def layers(name):
    cut,st=style(name)
    base='IntreccioMath/master/' if st=='Math' else 'Intreccio/masters/'+st+'/'
    op='Opticals/masters/'+cut+'/'
    gf=base+'glyphs.json'
    pf=base+('contours' if st=='Math' else 'outlines')+'.json'
    of=op+'paths.json'
    og=op+st+'/glyphs.json'
    cf='Components/'+name+'.json'
    return gf,pf,of,og,cf

def placements(name,g):
    from encoded_superiors import sources
    if g in sources(name):
        return placements(name,sources(name)[g])
    cut,st=style(name)
    gf,pf,of,og,cf=layers(name)
    optical=cut!='Body' and g in load(og)
    place=og if optical else gf
    width,_,assembly=load(place)[g]
    whole,edits=load(cf).get(g,(0,[]))
    route='replacement' if whole else 'partial' if edits else 'optical' if optical else 'inherited' if cut!='Body' else 'master'
    result=[]
    for i in range(len(edits) if whole else len(assembly)):
        alias=''
        if edits and edits[i]:
            key,x,y=edits[i]
            if key.startswith('@'):
                f,key='Shared.json',key[1:]
            else:
                f='Components/Contours.json'
            source=cf
        else:
            key,x,y=assembly[i]
            f=pf
            source=place
            if key.startswith('opt/'):f,key=of,key[4:]
            raw=load(f)[key]
            if isinstance(raw,str) and raw.startswith('@'):
                alias=owner(f,key)
                f,key='Shared.json',raw[1:]
        if isinstance(load(f)[key],dict):
            alias=owner(f,key)
            key,_=follow(load(f),key)
        result.append((owner(f,key),x,y,owner(source,g),alias))
    return width,result,[route,owner(place,g)]

@lru_cache(None)
def contour(src,designed=True):
    f,key=src.split('#',1)
    raw=load(f)[key]
    if f=='Components/Contours.json':
        tags=[]
        z=expand(raw,tags)
    else:
        br=f.removesuffix('paths.json')+'brackets.json' if f.startswith('Opticals/') else 'Endings.json'
        z,tags=tokens(raw,br)
    if designed and src in load('Design.json')['bindings']:
        z,extra=construct(src,z)
        tags.extend(extra)
    return z,tags

def tokens(raw,br):
    """Resolve anchored tokens, including ledges whose first point finishes a cubic."""
    if raw.startswith('%'):
        from penwork import make
        spans=[]
        return make(raw[1:],spans),spans
    if raw.startswith('+'):
        from horns import assemble
        spans=[]
        return assemble(raw[1:],spans),spans
    before=[];s=raw.split(); spans=[]; n=0; i=0
    while i<len(s):
        w=s[i]
        if w[0] not in '!^~&':
            before.append(w);n+=int(w in ('M','L','C'));i+=1;continue
        typ=w[0]; key=w[1:].split(':')[0];stop=i+(4 if typ=='^' else 3)
        fragment=' '.join(s[i:stop]); vals=expand_path(fragment,load(br)).split()
        src={'!':'Turns.json','&':br,'^':'Serifs.json#ledges','~':'Serifs.json#brackets'}[typ]
        a=n-int(typ=='^' and ':*' in w)
        n+=sum(v in ('M','L','C') for v in vals)
        spans.append((owner(src,key),a,n,fragment))
        before.extend(vals);i=stop
    return [list(coords) for op,coords in path_commands(' '.join(before))],spans

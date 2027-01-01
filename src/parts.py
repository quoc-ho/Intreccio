"""Nested construction records. Ordinary strings/arrays remain valid sources."""
import json
from functools import lru_cache
from pathlib import Path
HERE=Path(__file__).resolve().parent
@lru_cache(None)
def library():
    return json.loads((HERE/'Fragments.json').read_text())
def expand(rows,spans=None):
    # An occurrence stores its own local origin. The library contains displacements.
    if len(rows)==1 and isinstance(rows[0],dict) and 'writing' in rows[0]:
        from penwork import make
        return make(rows[0]['writing'],spans)
    if len(rows)==1 and isinstance(rows[0],dict) and 'horn' in rows[0]:
        from horns import assemble
        return assemble(rows[0]['horn'],spans)
    out=[]
    for item in rows:
        if isinstance(item,dict):
            key=item['use'];dx,dy=item['at']
            start=len(out)
            for row in library()[key]:
                out.append([n+(dy if i%2 else dx) for i,n in enumerate(row)])
            if spans is not None:spans.append(('Fragments.json#'+key,start,len(out),str(item)))
        else:out.append(item)
    return out

def follow(pool,k):
    value=pool[k]
    if isinstance(value,dict):
        target=value['same']
        if isinstance(pool[target],dict):raise ValueError('Indirect or cyclic alias '+k)
        return target,pool[target]
    return k,value

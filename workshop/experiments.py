"""Reversible test stimuli. All changes live in the caller's process."""
from dataclasses import replace
from hashlib import sha256
import copy,re

def numbers(value,path=()):
    if type(value) in (float,int):
        yield path,value
    elif isinstance(value,(dict,list)):
        for k,v in (value.items() if isinstance(value,dict) else enumerate(value)):
            yield from numbers(v,path+(k,))

def amend(obj,path,val):
    if not path:return val
    obj=copy.deepcopy(obj);ptr=obj
    for k in path[:-1]:ptr=ptr[k]
    ptr[path[-1]]=val
    return obj

def warp(z,mode):
    if mode==4:return [[v+1 if i%2==0 else v for i,v in enumerate(r)] for r in z]
    # Exercise internal controls even when a recipient recomputes its origin.
    if mode==2:return [[v*1.0078125 for v in r] for r in z]
    if mode==3:
        z=copy.deepcopy(z)
        ctrl=next((r for r in z if len(r)==6),z[1])
        ctrl[0]+=.125
        return z
    if mode==1:return [[v+1 if i%2==0 else v-1 for i,v in enumerate(r)] for r in z]
    return [[v+round(v/128,5) if i%2==0 else v-round(v/192,5) for i,v in enumerate(r)] for r in z]

split_masters=set()
def nudge(z,a,b):
    z=copy.deepcopy(z)
    i=next((i for i in range(max(1,a),min(len(z),b)) if len(z[i])==6),min(len(z)-1,max(1,a)))
    z[i][0]+=.125
    return z

def edits(k,raw):
    if isinstance(raw,dict) and 'same' in raw or isinstance(raw,str) and raw.startswith('@'):
        # Routing selectors do not own ink. Change the origin of the
        # resolved placement without touching the shared master.
        def alias(name,args,v):
            if name!='placement':return v
            return v[0],[(source,x+int(key==k),y,place,key) for source,x,y,place,key in v[1]],v[2]
        yield 'selector origin +1',raw,alias
        return
    if k.startswith(('Family.json#bindings#','Crossings.json#placements#')) and k.count('#')>2:
        rid=k.split('#')[2]
        for mode in (2,3,1,4):
            def leaf(name,args,v,mode=mode):
                if k.startswith('Family') and name=='unit' and args[0]==rid:
                    return [replace(p,rows=warp(p.rows,mode)) if p.id==k else p for p in v]
                if k.startswith('Crossings') and name=='crossing' and '/'.join(args)==rid:
                    return ({key:warp(z,mode) if key==k else z for key,z in v[0].items()},*v[1:])
                return v
            yield 'generated contour '+str(mode),raw,leaf
        return
    if k.startswith('Design.json#profiles#') and not list(numbers(raw)):
        def special(name,args,v):
            if name=='boundary':
                for src,a,b,_ in v[1]:
                    if src==k:return nudge(v[0],a,b),v[1]
            return v
        yield 'algorithmic output span',raw,special
        return
    if k.startswith('Design.json#profiles#') and raw.get('method') in ('crown','notch'):
        field='limit' if 'limit' in raw else 'open'
        yield field+' tightened to 0.001',{**raw,field:.001},None
    if k in split_masters:
        src=k.removesuffix('#input')
        for mode in (2,1,3):
            def early(name,args,v,mode=mode):
                if name=='boundary' and args[0]==src:return warp(v[0],mode),v[1]
                return v
            yield 'before branch selection '+str(mode),raw,early
        return
    if k.startswith('Family.json#profiles#projectedHeads.') and 'root' not in raw:
        yield 'selected bracket horizontal reach',{**raw,'_test':.02},None
        return
    if k.endswith('#post#italicAngle'):
        yield 'inclination +2 degrees',raw+2,None
        return
    if k.startswith('Family.json#bindings#'):
        rid=k.split('#',2)[2]
        for mode in (2,0,1,3):
            def alter(name,args,v,mode=mode):
                if name=='unit' and args[0]==rid:
                    return [replace(p,rows=warp(p.rows,mode)) if raw.get('method')!='marked' or 'tone' in p.role or 'mark' in p.role else p for p in v]
                return v
            yield 'generated donor '+['dilation','offset','uniform scaling','single handle'][mode],raw,alter
        return
    if any(k.split('#')[0].endswith(a) for a in ['paths.json','outlines.json','contours.json','Contours.json','Shared.json']):
        if not isinstance(raw,dict) and not (isinstance(raw,str) and raw.startswith('@')):
            for mode in (2,0,1,3):
                def alter(name,args,v,mode=mode):
                    if name=='boundary' and args[0]==k and (args[1:]!=(False,) or k+'#input' not in split_masters and not k.startswith('Components/Contours.json#')):return warp(v[0],mode),v[1]
                    return v
                yield 'local master '+['dilation','offset','uniform scaling','single handle'][mode],raw,alter
        return
    if isinstance(raw,str):
        words=raw.split()
        for idx in (1,2,-2,-1,4,5,6,7,9,10,11,12):
            if len(words)>abs(idx) and re.fullmatch('-?[0-9]+',words[idx]):
                n=words.copy();n[idx]=str(int(n[idx])+1)
                yield 'word '+str(idx)+' +1',' '.join(n),None
        return
    fields=list(numbers(raw))
    if k.startswith('Family.json#profiles#rings.'):fields.sort(key=lambda p:p[0][0] not in (3,4))
    if k.startswith('Family.json#profiles#operators.'):fields.sort(key=lambda p:p[0][0]!='rule')
    if k.startswith('Design.json#profiles#') and k.endswith(('raisedUExit.Italic','triangleReturns.Caption.Regular')):
        for field,val in fields:
            for step in (.05,-.05):
                yield '.'.join(map(str,field))+' '+str(step),amend(raw,field,val+step),None
    if k.startswith('Horns.json'):fields.sort(key=lambda p:p[0][0]!='tip')
    if k.startswith('Crossings.json#forms#'):fields.sort(key=lambda p:p[0][0] not in ('height','width','rise'))
    if k.startswith('Components/Intreccio'):fields=[v for v in fields if v[0][0]==1]
    if '#glyph' in k or '/glyphs.json#' in k:fields=[v for v in fields if v[0][0]!=1]
    for field,val in fields[:14]:
        step=1 if type(val)==int else .025 if abs(val)<2 else .25
        yield '.'.join(map(str,field))+' +'+str(step),amend(raw,field,val+step),None

def sign(width,parts):
    return sha256(repr((width,[z for _,z in parts])).encode()).hexdigest()


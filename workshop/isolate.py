"""One reversible source intervention per trial in the real design evaluators.

The expected relation comes from a previously frozen catalogue. No expected
user list selects the inputs to re-evaluate. Entries outside the transitive
read set keep their original, immutable arguments and their exact result.
The process never writes experimental geometry to the font tree.
"""
import sys, json, csv, gzip, pickle
from functools import cache
from collections import defaultdict,Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import sources, family, design, crossings, parts, serifs, encoded_superiors

base={}
back=defaultdict(set)

stack=[]
trial=None
new={}
dirty=set()
inject=None
where={}
def record(key):
    if stack and trial is None:
        back[key].add(stack[-1])

class Watch(dict):
    def __init__(self, mapping, prefix):
        super().__init__(mapping)
        self.prefix=prefix
    def __getitem__(self,k):
        value=super().__getitem__(k)
        if trial is None and stack:
            idx=self.prefix+str(k)
            record(idx)
            where[idx]=self,k
        return value
    def get(self,k,other=None):
        return self[k] if k in self else other

@cache
def load(f):
    obj=json.loads((sources.S/f).read_bytes())
    if f in ('Family.json','Crossings.json','Design.json','Serifs.json'):
        for k in obj:
            if not isinstance(obj[k],dict):continue
            if k=='placements':
                obj[k]={face:Watch(d,f+'#placements#'+face+'/') for face,d in obj[k].items()}
            else:obj[k]=Watch(obj[k],f+'#'+k+'#')
    elif f.endswith('/settings.json'):
        obj['post']=Watch(obj['post'],f+'#post#')
    elif isinstance(obj,dict):obj=Watch(obj,f+'#')
    return obj
sources.load=family.load=design.read=load
serifs.turns=lambda:load('Turns.json')
serifs.profiles=lambda:load('Serifs.json')
parts.library=lambda:load('Fragments.json')
crossings.recipes=lambda:load('Crossings.json')
def memo(name,func):
    fn=getattr(func,'__wrapped__',func)
    def call(*args,**kw):
        key=(name,*args,*sorted(kw.items()))
        record(key)
        if trial is not None:
            if key in new:return new[key]
            if key not in dirty and key in base:return base[key]
        elif key in base:return base[key]
        stack.append(key)
        try:
            if name=='boundary':record(args[0])
            if name=='unit' and args[0] in family.inventory()['bindings']:record(family.key_for(args[0]))
            result=fn(*args,**kw)
            if trial is not None and inject:
                result=inject(name,args,result)
            (new if trial is not None else base)[key]=result
            return result
        finally:stack.pop()
    return call
sources.placements=family.placements=memo('placement',sources.placements)
sources.contour=family.contour=memo('boundary',sources.contour)
family.original=memo('original',family.original)
family.build=memo('unit',family.build)
crossings.make=memo('crossing',crossings.make)
import weight_axes,letters
# A selection-only recipe owns a pattern of brackets. Perturb the fitted
# curvature only where that pattern is applied. Its count is an assertion.
retip=letters.retip
def observed_retip(z,p,which,projection=None):
    if projection and projection.get('_test'):
        p={**p,'horizontal':p['horizontal']+projection['_test']}
    return retip(z,p,which,projection)
letters.retip=observed_retip
weight_axes.frame=memo('axis',weight_axes.frame)

def glyph(rid):
    w=sources.placements(*rid.split('/',1))[0]
    return w,[(p.id,p.rows) for p in family.build(rid)]
evaluate=memo('output',glyph)

def closure(k):
    seen=set()
    queue=[k]
    while queue:
        for u in back.get(queue.pop(),()):
            if u not in seen:
                seen.add(u);queue.append(u)
    return seen

from experiments import edits,sign,split_masters

def rows_equal(a,b):
    return a==b or (len(a)==len(b) and all(x[1]==y[1] for x,y in zip(a,b)))

def different(a,b):
    if len(a)!=len(b):return True
    if not a:return False
    dx=b[0][0]-a[0][0];dy=b[0][1]-a[0][1]
    return any(len(x)!=len(y) or any(abs(t-s-(dy if j%2 else dx))>1e-8 for j,(s,t) in enumerate(zip(x,y))) for x,y in zip(a,b))

def run(snapshot,cat,out):
    global trial,new,dirty,inject
    out.mkdir(exist_ok=True,parents=True)
    F,P,T,route,origins,keys=pickle.load(open(snapshot,'rb'))
    G=json.loads((cat/'dependencies.json').read_bytes())
    reverse=defaultdict(set)
    for k,targets in G.items():
        for t in targets:reverse[t].add(k)
    ids={f+'/'+g for f in F for g in F[f]}
    @cache
    def users(k):
        return frozenset([k] if k in ids else []).union(*(users(p) for p in reverse.get(k,())))
    # Cold baseline. Include each individual advance, contour ID and control.
    for f in F:
        encoded_superiors.sources(f)
        for g,(width,parts_) in F[f].items():
            rid=f+'/'+g
            a,b=evaluate(rid)
            assert a==width and len(b)==len(parts_),(rid,a,width)
            for (k,z),(src,x,y) in zip(b,parts_):
                assert k==src and z==family.translate(P[src],x,y),(rid,k,src)
    print('Cold expansion verified',len(ids),len(base),len(where),flush=True)
    repeat=Counter(src for face in F.values() for w,li in face.values() for src,*_ in li)
    for k,z in T.items():
        for key,*_ in z:repeat[key]+=1
    # Intermediate output boundaries have a stable recipe and role. Test
    # the exact emitted part separately from the whole donor or profile.
    for k in reverse:
        if k.startswith(('Family.json#bindings#','Crossings.json#placements#')) and k.count('#')>2 and len(users(k))>1:
            key=k.rsplit('#',1)[0]
            where[k]=where[key]
            rid=k.split('#')[2]
            back[k]={('unit',rid)} if k.startswith('Family') else {('crossing',*rid.split('/'))}
        if k.endswith('#input') and k[:-6] in where:
            split_masters.add(k)
            where[k]=where[k[:-6]]
            back[k]=back[k[:-6]].copy()
    counts=Counter()
    sep=lambda x:'|'.join(sorted(x))
    pool=set(k for k in reverse if '.json#' in k and '#' not in k.split('.json#',1)[0]) | set(where)
    with gzip.open(out/'trials.csv.gz','wt',newline='') as t, gzip.open(out/'interventions.csv.gz','wt',newline='') as o, open(out/'potential.csv','w',newline='') as h:
        wr=csv.writer(t); result=csv.writer(o);extra=csv.writer(h)
        wr.writerow('owner trial edited changed_paths reshaped_paths errors digests'.split())
        result.writerow('owner state declared readers changed missing extra read_only unread trials'.split())
        extra.writerow(['owner','type','declared','readers'])
        for j,k in enumerate(sorted(pool)):
            expected=users(k)
            if k not in where:
                if len(expected)>1:extra.writerow([k,'indirect or unobserved',sep(expected),''])
                continue
            dirty=closure(k)
            measured={p[1] for p in dirty if p[0]=='output'}
            if not expected and len(measured)<2:continue
            shared_drawing=any(k.split('#')[0].endswith(a) for a in ['paths.json','outlines.json','contours.json','Contours.json','Shared.json'])
            if len(expected|measured)<2 and repeat[k]<2 and not shared_drawing and not k.startswith(('Design.json#profiles','Family.json#profiles','Crossings.json#forms','Crossings.json#profiles','Writing.json#','Horns.json#','Turns.json#','Fragments.json#','Serifs.json#','Endings.json#')):continue
            mapping,sub=where[k];raw=mapping[sub]
            if k.startswith('Design.json#bindings#'):
                extra.writerow([k,'selector',sep(expected),sep(measured)])
                continue
            combined=set();tries=0;good=0;marked=set()
            for desc,obj,hook in edits(k,raw):
                if tries>=16:break
                trial=k;inject=hook;new={};changed=set();pieces=set();shape=set();errors=[];seals=[]
                try:
                    mapping[sub]=obj
                    for rid in sorted(measured):
                        try:
                            a,b=evaluate(rid)
                            w,old=base['output',rid]
                            if w!=a or not rows_equal(old,b):
                                changed.add(rid);seals.append(sign(a,b))
                                for (src,p),(target,q) in zip(old,b):
                                    if p!=q:
                                        pieces.add(src)
                                        if different(p,q):shape.add(src)
                        except Exception as exc:
                            errors.append(rid+' '+type(exc).__name__+' '+str(exc)[:90]);break
                finally:
                    mapping[sub]=raw;trial=None;inject=None;new={}
                tries+=1
                wr.writerow([k,desc,sep(changed),sep(pieces),sep(shape),sep(errors),'|'.join(seals)])
                if errors:continue
                good+=1;combined.update(changed);marked.update(shape)
                if combined==measured and (not k.startswith(('Family.json#profiles#operators.','Family.json#profiles#rings.','Family.json#profiles#three.')) or tries>=6) and (marked or desc=='selector origin +1' or any(u in k for u in ('glyphs.json#','Components/Intreccio','Crossings.json#placements'))):break
            if not tries:
                extra.writerow([k,'no free coordinate',sep(expected),sep(measured)]);continue
            state=('different' if combined-expected else 'incomplete' if expected-combined else 'exact' if combined else 'unused') if good else 'invalid'
            result.writerow([k,state,sep(expected),sep(measured),sep(combined),sep(expected-combined),sep(combined-expected),sep(measured-combined),sep(expected-measured),tries])
            counts[state]+=1
            if sum(counts.values())%5000==0:print(j,counts,flush=True)
    print(counts,flush=True)

if __name__=='__main__':run(*map(Path,sys.argv[1:]))

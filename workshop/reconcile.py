"""Which exact before drawings moved apart or became identical? Compare at native origins."""
from tree import *
from fontTools.ttLib import TTFont
def canonical(z):
    return svg([[int(x) if x==int(x) else x for x in r] for r in z])
import csv
def run(old,new,out):
    indexes=[]; layouts=[];byId=[]
    for path in [old,new]:
        F,P,T,R,L,K=pickle.load(path.open('rb'))
        index=defaultdict(list);layout={}
        for name,entries in F.items():
            for g,(w,pieces) in entries.items():
                rid=name+'/'+g
                d=sha256(''.join(canonical(translate(P[k],x,y)) for k,x,y in pieces).encode()).hexdigest() if pieces else ''
                index[d].append(rid);layout[rid]=d
        indexes.append(index);layouts.append(layout)
        del F,P,T,R,L,K
    summary={}
    for i,tag in enumerate(['divided','combined']):
        listing=[]
        for k,v in indexes[i].items():
            if not k or len(v)<=1:continue
            after=defaultdict(list)
            for rid in v:after[layouts[1-i][rid]].append(rid)
            if len(after)>1:listing.append(list(after.values()))
        summary[tag]=len(listing)
        dump(out/(tag+'.json'),listing)
    summary.update(before_ink=len(indexes[0])-1,after_ink=len(indexes[1])-1)
    ids=sorted(layouts[0])
    with (out/'outlines.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['instance','before','after'])
        for rid in ids:w.writerow([rid,*[z[rid] for z in layouts]])
    print(summary,flush=True);dump(out/'identity-counts.json',summary)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

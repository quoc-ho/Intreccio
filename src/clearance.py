"""Add the fitted slash and tight Math classes before the final spacing
lookup. The original optical corrections remain a separate editable layer.
"""
import json
from functools import lru_cache
from pathlib import Path
from fontTools.otlLib.builder import buildPairPosClassesSubtable,buildLookup,buildValue

def entry_fit(face,target,model,lefts):
    """Match a shared lead-in only where it faces a projecting stroke.
    Read the optical difference so the final spacing lookup stays intact.
    """
    from sources import style,load
    cut,st=style(face)
    spacing=load('Intreccio/masters/'+st+'/spacing.json')
    diffs={}
    for a in lefts:
        row=spacing.get(a,{})
        diffs[a]=row.get(model,0)-row.get(target,0)
    if cut!='Body':
        for group,changes in load('Opticals/masters/'+cut+'/'+st+'/kerning.json'):
            for a in diffs.keys() & set(group):
                for d,rights in changes:
                    diffs[a]+=d*((model in rights)-(target in rights))
    if not diffs or len(diffs)!=len(lefts) or min(diffs.values())<=0:
        raise ValueError('Check raised entry spacing in '+face)
    rows={}
    for a,d in diffs.items():
        rows.setdefault(d,[]).append(a)
    return [[group,[target],d] for d,group in rows.items()]

@lru_cache(None)
def config():
    records=json.loads(Path(__file__).with_name('Clearance.json').read_text())
    from family import inventory
    lefts=records.pop('@raised i')
    for rid,spec in inventory()['bindings'].items():
        if spec['method']=='raised i':
            face,target=rid.split('/')
            parent,model=spec['base'].split('/')
            if parent!=face:raise ValueError('Foreign raised entry source '+rid)
            records[face]=entry_fit(face,target,model,lefts)+records[face]
    return records

def attach(font,name):
    from compiler import add_lookup
    records=config().get(name)
    if not records:return
    indices=font.getReverseGlyphMap()
    pairs={};seen=set()
    for left,right,amount in records:
        if not left or not right or not 0<amount<500:raise ValueError((left,right,amount))
        for a in left:
            for b in right:
                if (a,b) in seen:raise ValueError('Repeated clearance pair '+a+' '+b)
                seen.add((a,b))
        pairs[tuple(left),tuple(right)]=(buildValue({'XAdvance':amount}),None)
    # A class partition cannot contain overlapping subsets. Compile the
    # preceding and following sides of the slash in independent tables.
    tables=[]
    # Sparse pairs come first. A Class2 zero record would otherwise
    # absorb the single pair before the explicit exception is reached.
    from fontTools.otlLib.builder import buildPairPosGlyphs
    if 'Math' in name:
        sparse=pairs
    else:
        sparse={k:v for k,v in pairs.items() if ('fraction',) not in k}
        pairs={k:v for k,v in pairs.items() if k not in sparse}
    if sparse:
        expanded={(a,b):v for (l,r),v in sparse.items() for a in l for b in r}
        tables=buildPairPosGlyphs(expanded,indices)
    if 'Math' not in name:
        for first in (True,False):
            members={k:v for k,v in pairs.items() if (k[0]==('fraction',))==first}
            if members:tables.append(buildPairPosClassesSubtable(members,indices))
    lookup=buildLookup(tables,flags=8)
    lookups=font['GPOS'].table.LookupList.Lookup
    prior=len(lookups)-1
    features=[r.Feature for r in font['GPOS'].table.FeatureList.FeatureRecord if r.FeatureTag=='kern']
    if not features or not all(f.LookupListIndex[-1]==prior for f in features):
        raise ValueError('The final positioning lookup must be optical spacing')
    add_lookup(font,'GPOS','kern',lookup)
    lookups[-2],lookups[-1]=lookups[-1],lookups[-2]

def read_pairs(lookup):
    """Expand only the dedicated compensation lookup, for verification."""
    pairs={}
    for st in lookup.SubTable:
        sub=getattr(st,'ExtSubTable',st)
        if sub.Format==1:
            for a,s in zip(sub.Coverage.glyphs,sub.PairSet,strict=True):
                for r in s.PairValueRecord:
                    pairs[a,r.SecondGlyph]=r.Value1.XAdvance
            continue
        for a in sub.Coverage.glyphs:
            row=sub.Class1Record[sub.ClassDef1.classDefs.get(a,0)]
            for b,idx in sub.ClassDef2.classDefs.items():
                adj=getattr(row.Class2Record[idx].Value1,'XAdvance',0)
                if adj:pairs[a,b]=adj
    return pairs

def expected(name):
    return {(a,b):d for l,r,d in config().get(name,[]) for a in l for b in r}

def check(font,name):
    pairs=expected(name)
    if not pairs:return
    table=font['GPOS'].table
    cur=table.LookupList.Lookup[-2]
    assert cur.LookupFlag==8 and read_pairs(cur)==pairs, name
    for rec in table.FeatureList.FeatureRecord:
        if rec.FeatureTag=='kern':assert rec.Feature.LookupListIndex[-2]==len(table.LookupList.Lookup)-2

def remove_verified(font,name):
    """Remove only this verified layer in a disposable comparison font."""
    if not expected(name):return
    check(font,name)
    t=font['GPOS'].table
    n=len(t.LookupList.Lookup)-2
    for rec in t.FeatureList.FeatureRecord:
        f=rec.Feature
        if rec.FeatureTag=='kern':
            assert f.LookupListIndex[-2:]==[n,n+1]
            f.LookupListIndex.pop()
            f.LookupCount-=1
        else:assert not {n,n+1}.intersection(f.LookupListIndex)
    del t.LookupList.Lookup[n]
    t.LookupList.LookupCount-=1

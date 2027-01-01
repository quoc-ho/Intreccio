"""A duration sits under the bar and to the left of the closing stroke.

Plain Unicode fallback for one character between two open neighbours.
No substitutions or positioning on mathematical assemblies or stacks.
The original U+20E7 stays available to equation layout. Change the inside
span while keeping both rule thicknesses fixed.
"""
from collections import defaultdict
from fontTools.otlLib.builder import buildCoverage, buildLookup, buildSingleSubstSubtable
from fontTools.ttLib.tables import otTables as ot

SIGN='uni20E7'


def dimensions(part):
    if any(len(r)!=2 for r in part.rows) or len(part.rows)!=6:
        raise ValueError('Check annuity rule geometry')
    l,x,r=sorted(set(row[0] for row in part.rows))
    b,y,t=sorted(set(row[1] for row in part.rows))
    return x-l, y-b, r-x, t-y


def construct(rid,spec):
    from family import Part,build,inventory,profile_for
    model,=build(spec['base'])
    span,low,width,thick=dimensions(model)
    profile=spec['profile']
    p=inventory()['profiles'][profile]
    # Measure the inside span in pairs of upright-rule widths. The
    # height step is in multiples of the horizontal rule thickness.
    inside=spec['steps']*p['pitch']*width
    height=low+spec['tall']*p['rise']*thick
    rows=[[width,0],[width,height+thick],[-inside,height+thick],
          [-inside,height],[0,height],[0,0]]
    owner=profile_for(profile)
    spans=((model.id,5,7,'foot of the right rule'),(owner,1,2,'outside of the right rule'),
           (owner,2,5,'duration bar'),(owner,5,6,'inside of the right rule'))
    return [Part(rows,'duration angle',(spec['base'],model.id,owner),spans)]


def hints(part):
    _,height,width,thick=dimensions(part)
    return dict(commands=len(part.rows),h=[[height,thick]],v=[[0,width]])


def forms(font):
    from family import inventory
    name=font['name'].getDebugName(6)+'/'
    return {r[len(name):]:b for r,b in inventory()['bindings'].items()
            if r.startswith(name) and b['method']=='duration angle'}


def inventory_for(font,boxes,letters):
    """Keep a common width through any script-size substitution.

    HarfBuzz can choose a script variant after the contextual substitution.
    Use envelopes of actual alternate drawings instead of a scaling factor.
    """
    from family import build
    sizes=forms(font)
    model=next(iter(sizes.values()))['base']
    _,_,_,thick=dimensions(build(model)[0])
    bases=set(letters)
    for cp,g in font.getBestCmap().items():
        if chr(cp).isdecimal():bases.add(g)
    tree=font['GSUB'].table
    related=defaultdict(set)
    for rec in tree.FeatureList.FeatureRecord:
        if rec.FeatureTag not in ('ssty','dtls','pnum'):continue
        for i in rec.Feature.LookupListIndex:
            for sub in tree.LookupList.Lookup[i].SubTable:
                st=getattr(sub,'ExtSubTable',sub)
                for attr in ('mapping','alternates'):
                    for g,values in getattr(st,attr,{}).items():
                        for z in ([values] if isinstance(values,str) else values):
                            if z in boxes and g in boxes:
                                related[g].add(z)
                                related[z].add(g)
    ordered=sorted((b['tall'],-boxes[m][0],m) for m,b in sizes.items())
    low=min(boxes[m][3] for m in sizes)
    high=max(boxes[m][3] for m in sizes)
    planned={}
    for base in sorted(bases):
        if base in planned or base not in boxes:continue
        reach={base}
        while True:
            found=reach.union(*(related[g] for g in reach))
            if found==reach:break
            reach=found
        strength=max(boxes[g][2]-boxes[g][0] for g in reach)
        height=max(boxes[g][3] for g in reach)
        tall=int(height>(low+high)*.5-53)
        options=[(w,m) for t,w,m in ordered if t==tall and w>=strength+53]
        if not options:continue
        w,m=min(options)
        for g in reach:
            l,b,r,t=boxes[g]
            # A slight overhang at left balances the extra space beside
            # the descender. Keep at least one normal top-mark gap.
            gap=53+min(24,(w-(r-l)-53)//3)
            dx=r+gap
            dy=t+53-(boxes[m][3]-thick)
            planned[g]=(m,dx,dy)
    return planned


def install(font,boxes,letters,combining,left,right):
    """Use the same neighbour limits as the two-sided mark rule."""
    names=font.getReverseGlyphMap()
    table=font['GSUB'].table
    specs=forms(font)
    if not specs:return {}
    classes=font['GDEF'].table.GlyphClassDef.classDefs
    classes.update(dict.fromkeys(specs,3))
    combining.update(specs)
    plan=inventory_for(font,boxes,letters)
    buckets=defaultdict(set)
    for g,(m,x,y) in plan.items():buckets[m].add(g)
    start=len(table.LookupList.Lookup)
    active=[]
    lookups=[]
    def context(bases,tail,step):
        rule=ot.ChainContextSubst()
        rule.Format=3
        rule.BacktrackCoverage=[buildCoverage(gs,names) for gs in (bases,left)]
        rule.BacktrackGlyphCount=2
        rule.InputCoverage=[buildCoverage({SIGN},names)]
        rule.InputGlyphCount=1
        rule.LookAheadCoverage=[buildCoverage(gs,names) for gs in tail]
        rule.LookAheadGlyphCount=len(tail)
        rule.SubstLookupRecord=[]
        if step is not None:
            rec=ot.SubstLookupRecord()
            rec.SequenceIndex=0
            rec.LookupListIndex=step
            rule.SubstLookupRecord.append(rec)
        rule.SubstCount=len(rule.SubstLookupRecord)
        active.append(rule)
    context(plan.keys(),(right,combining),None)
    for m,gs in sorted(buckets.items()):
        context(gs,(right,),start+len(lookups))
        lookups.append(buildLookup([buildSingleSubstSubtable({SIGN:m})],table='GSUB'))
    feature=ot.FeatureRecord()
    feature.FeatureTag='ccmp'
    feature.Feature=ot.Feature()
    feature.Feature.FeatureParams=None
    feature.Feature.LookupListIndex=[start+len(lookups)]
    feature.Feature.LookupCount=1
    lookups.append(buildLookup(active,table='GSUB',extension=True))
    table.LookupList.Lookup.extend(lookups)
    table.LookupList.LookupCount=len(table.LookupList.Lookup)
    if table.FeatureList.FeatureRecord[0].FeatureTag<='ccmp':
        raise ValueError('Check GSUB composition feature order')
    table.FeatureList.FeatureRecord.insert(0,feature)
    table.FeatureList.FeatureCount+=1
    for rec in table.ScriptList.ScriptRecord:
        script=rec.Script
        for lang in [script.DefaultLangSys]+[r.LangSys for r in script.LangSysRecord]:
            if not lang:continue
            if lang.ReqFeatureIndex!=0xffff:lang.ReqFeatureIndex+=1
            lang.FeatureIndex=[k+1 for k in lang.FeatureIndex]
            if rec.ScriptTag in ('DFLT','math','latn','grek'):lang.FeatureIndex.insert(0,0)
            lang.FeatureCount=len(lang.FeatureIndex)
    return plan

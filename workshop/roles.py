"""Recover actual GSUB and MATH roles separately from inferred outline relationships."""
from tree import *
from fontTools.ttLib import TTFont
import csv,unicodedata as ud
def run(build,cat):
    stats=Counter()
    with (cat/'roles.csv').open('w') as file:
        w=csv.writer(file);w.writerow(['instance','unicode_names','incoming_GSUB','outgoing_GSUB','math_role','construction_to_check'])
        for name,cut,style in spec():
            tt=TTFont(build/'otf'/(name+'.otf'));order=tt.getGlyphOrder()
            incoming=defaultdict(set);outgoing=defaultdict(set);math=defaultdict(list);encoded=defaultdict(set)
            for cp,g in tt.getBestCmap().items():encoded[g].add(ud.name(chr(cp),'U+%04X'%cp))
            if 'GSUB' in tt:
                feats=defaultdict(set);table=tt['GSUB'].table
                for rec in table.FeatureList.FeatureRecord:
                    for i in rec.Feature.LookupListIndex:feats[i].add(rec.FeatureTag)
                for i,lk in enumerate(table.LookupList.Lookup):
                    label=','.join(sorted(feats[i])) or 'indirect'
                    def add(a,b):
                        source=[a] if isinstance(a,str) else a
                        target=[b] if isinstance(b,str) else b
                        key=str(i)+' '+label+' '
                        for y in target:incoming[y].add(key+' '.join(source))
                        for x in source:outgoing[x].add(key+' '.join(target))
                    for item in lk.SubTable:
                        st=getattr(item,'ExtSubTable',item)
                        for key,value in getattr(st,'mapping',{}).items():add(key,value)
                        for key,values in getattr(st,'alternates',{}).items():
                            for v in values:add(key,v)
                        for key,values in getattr(st,'ligatures',{}).items():
                            for v in values:add([key]+v.Component,v.LigGlyph)
                        if hasattr(st,'Substitute'):
                            for k,v in zip(st.Coverage.glyphs,st.Substitute,strict=True):add(k,v)
            if 'MATH' in tt:
                data=tt['MATH'].table.MathVariants
                for axis in ('Vert','Horiz'):
                    for base,specimen in zip(getattr(data,axis+'GlyphCoverage').glyphs,getattr(data,axis+'GlyphConstruction'),strict=True):
                        for i,item in enumerate(specimen.MathGlyphVariantRecord):
                            math[item.VariantGlyph].append(f'{axis} {base} size {i} advance {item.AdvanceMeasurement}')
                        if specimen.GlyphAssembly:
                            for i,r in enumerate(specimen.GlyphAssembly.PartRecords):
                                label='extender' if r.PartFlags&1 else 'fixed part'
                                math[r.glyph].append(f'{axis} {base} {label} {i} connectors {r.StartConnectorLength}/{r.EndConnectorLength} full advance {r.FullAdvance}')
            assert (set(incoming)|set(outgoing)|set(math))<=set(order)
            for g in order:
                n=' '.join(sorted(encoded[g]));base=g.partition('.')[0]
                if any('connectors' in s for s in math[g]):note='Match the continuation at each connector against its next assembly part.'
                elif math[g]:note='Compare stroke width and the named growth axis with neighbouring sizes.'
                elif 'ARROW' in n:note='Follow each shaft through the head. Separate hooks, barbs, tail bars and negation strokes.'
                elif 'COMBINING' in n:note='Check the anchor, stacking order, clearance and below or above placement on actual bases.'
                elif 'WITH STROKE' in n or 'WITH BAR' in n:note='Follow the interrupted base and cross-stroke independently. Inspect the residual openings.'
                elif 'FRACTION' in n:note='Compare the heights of numerator and denominator, slope of the bar and side clearances.'
                elif 'CIRCLED' in n or 'PARENTHESIZED' in n:note='Separate the frame from the fitted payload. Read its order from the Unicode name.'
                elif 'BOX DRAWINGS' in n:note='Check that the line endings tile across both advances and that repeated rules stay parallel.'
                elif 'BLOCK' in n or 'SHADE' in n:note='Check the repeat pitch and edge clipping in adjacent cells.'
                elif 'ROMAN NUMERAL' in n:note='Read repeated letters as a fitted group and compare inter-letter intervals.'
                elif any('sups' in i or 'subs' in i or 'ssty' in i for i in incoming[g]):note='Compare with the incoming form, compensate for reduced scale and review in a run.'
                elif any(len(i.split())>3 for i in incoming[g]):note='Check fitted components in substitution order and inspect the marks over each component.'
                elif incoming[g]:note='Compare against the incoming substitution targets in their intended feature setting.'
                else:note='Use the construction, contour roles and identified peers in the manifest.'
                stats['placements']+=1;stats['incoming']+=bool(incoming[g]);stats['math']+=bool(math[g])
                w.writerow([name+'/'+g,n,' | '.join(sorted(incoming[g])),' | '.join(sorted(outgoing[g])),' | '.join(math[g]),note])
    print(stats)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

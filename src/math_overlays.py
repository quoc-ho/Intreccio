"""Single through marks and the wide bridge in literal Unicode math.

Leave the five spacing drawings and the bridge assembly available to MATH.
In a supported sequence the mark feature cancels the spacing only when
it can also place the mark. Leave stacked marks and tight neighbours alone.
"""
import unicodedata as ud
from collections import defaultdict
from fontTools.otlLib.builder import (
    buildAnchor, buildCoverage, buildLookup, buildMarkBasePosSubtable,
    buildSinglePosSubtable, buildValue,
)
from fontTools.ttLib.tables import otTables as ot


def marks(font):
    cmap = font.getBestCmap()
    return {g for cp,g in cmap.items() if ud.combining(chr(cp))==1}, cmap[0x20E9]


def layouts(font, boxes, axes, letters, combining, before, after, left, right, first):
    ids = font.getReverseGlyphMap()
    widths = font['hmtx'].metrics
    overlays, bridge = marks(font)
    eligible = overlays | {bridge}
    bases = letters | {g for cp,g in font.getBestCmap().items()
                       if ud.category(chr(cp)) in ('Nd','Sm')
                       and len(ud.normalize('NFD',chr(cp)))==1}
    # Follow the normal decimal and sign alternates, including ssty.
    tree = font['GSUB'].table
    prior = set()
    while prior != bases:
        prior = bases.copy()
        for rec in tree.FeatureList.FeatureRecord:
            if rec.FeatureTag not in ('ssty','pnum','dtls'):
                continue
            for i in rec.Feature.LookupListIndex:
                for sub in tree.LookupList.Lookup[i].SubTable:
                    st = getattr(sub,'ExtSubTable',sub)
                    for attr in ('mapping','alternates'):
                        for g,forms in getattr(st,attr,{}).items():
                            if g in bases:
                                bases.update([forms] if isinstance(forms,str) else forms)
    bases = {g for g in bases-combining if g in boxes and widths[g][0]}
    if eligible-combining or eligible & bases:
        raise ValueError('Check through marks in the Math master')
    def middle(a,b):
        return round((a+b)/2)
    def anchor(g):
        l,b,r,t = boxes[g]
        return middle(l,r), middle(b,t)
    mark_seats = {g:(0,buildAnchor(*anchor(g))) for g in overlays}
    l,b,r,t = boxes[bridge]
    mark_seats[bridge] = (1,buildAnchor(middle(l,r),b))
    base_seats = {}
    groups = defaultdict(set)
    for g in sorted(bases):
        x,y = anchor(g)
        base_seats[g] = {0:buildAnchor(x,y),
                         1:buildAnchor(axes.get(g,x),boxes[g][3]+53)}
    lookup = [buildLookup([buildMarkBasePosSubtable(mark_seats,base_seats,ids)],
                          table='GPOS',extension=True)]
    undo = {g:buildValue({'XAdvance':-widths[g][0]}) for g in eligible if widths[g][0]}
    lookup.append(buildLookup([buildSinglePosSubtable(undo,ids)],table='GPOS',extension=True))
    for m,(role,seat) in mark_seats.items():
        a,_,c,_ = boxes[m]
        shifts = []
        for g,anchors in base_seats.items():
            dx = anchors[role].XCoordinate-seat.XCoordinate
            start = max(0,left[g]+12-dx-a)
            end = max(0,c+dx+right[g]+12-widths[g][0])
            if start or end:
                shifts.append((g,start,end))
        groups[tuple(shifts)].add(m)

    rules = []
    def context(back,tail,group,steps=()):
        rule = ot.ChainContextPos()
        rule.Format = 3
        rule.BacktrackCoverage = [buildCoverage(s,ids) for s in back]
        rule.InputCoverage = [buildCoverage(s,ids) for s in (bases,group)]
        rule.LookAheadCoverage = [buildCoverage(s,ids) for s in tail]
        rule.BacktrackGlyphCount = len(back)
        rule.InputGlyphCount = 2
        rule.LookAheadGlyphCount = len(tail)
        rule.PosLookupRecord = []
        for seq,idx in steps:
            rec = ot.PosLookupRecord()
            rec.SequenceIndex, rec.LookupListIndex = seq,idx
            rule.PosLookupRecord.append(rec)
        rule.PosCount = len(steps)
        rules.append(rule)
    context([before],[],eligible)
    context([],[after],eligible)
    context([],[bases,combining],eligible)
    for data,group in sorted(groups.items()):
        steps = []
        if data:
            values = {g:buildValue({'XPlacement':start,'XAdvance':start+end})
                      for g,start,end in data}
            steps.append((0,first+len(lookup)))
            lookup.append(buildLookup([buildSinglePosSubtable(values,ids)],
                                      table='GPOS',extension=True))
        # Apply attachment only after the two width adjustments.
        steps.extend(((1,first+1),(1,first)))
        context([],[],group,steps)
    lookup.append(buildLookup(rules,table='GPOS',extension=True))
    return lookup


def check(font,start,branch):
    """Check the full isolated overlay lookup before comparison."""
    gp = font['GPOS'].table.LookupList.Lookup
    overlays,bridge = marks(font)
    marks_here = overlays | {bridge}
    sub, = gp[start].SubTable
    assert sub.ExtensionLookupType==4
    assert set(sub.ExtSubTable.MarkCoverage.glyphs)==marks_here
    undo, = gp[start+1].SubTable
    assert undo.ExtensionLookupType==1 and undo.ExtSubTable.ValueFormat==4
    width = font['hmtx'].metrics
    assert set(undo.ExtSubTable.Coverage.glyphs)=={g for g in marks_here if width[g][0]}
    for g,d in zip(undo.ExtSubTable.Coverage.glyphs,undo.ExtSubTable.Value,strict=True):
        assert d.XAdvance==-width[g][0]
    active = set()
    rules = [s.ExtSubTable for s in gp[branch].SubTable]
    assert [(r.BacktrackGlyphCount,r.LookAheadGlyphCount,r.PosCount) for r in rules[:3]]==[
        (1,0,0),(0,1,0),(0,2,0)]
    i = start+2
    for r in rules[3:]:
        assert r.Format==3 and r.InputGlyphCount==2 and r.PosCount in (2,3)
        if r.PosCount==3:
            assert r.PosLookupRecord[0].LookupListIndex==i
            sub, = gp[i].SubTable
            assert sub.ExtensionLookupType==1 and sub.ExtSubTable.ValueFormat==5
            i+=1
        assert [(a.SequenceIndex,a.LookupListIndex)
                for a in r.PosLookupRecord[-2:]]==[(1,start+1),(1,start)]
        active.update(r.InputCoverage[1].glyphs)
    assert active==marks_here and i==branch

"""Compare OpenType layout and identify the anchors that actually shifted."""
from tree import *
from fontTools.ttLib import TTFont
import csv
def anchors(font):
    a={}
    for i,lookup in enumerate(font['GPOS'].table.LookupList.Lookup):
        for j,sub in enumerate(lookup.SubTable):
            s=getattr(sub,'ExtSubTable',sub)
            kind=type(s).__name__
            if kind not in ('MarkBasePos','MarkLigPos'):continue
            def emit(names,records):
                for g,listing in zip(names,records,strict=True):
                    for h,vals in enumerate(listing):
                        for l,p in enumerate(vals):
                            if p is not None:a[i,j,kind,g,h,l]=(p.XCoordinate,p.YCoordinate)
            if kind=='MarkBasePos':emit(s.BaseCoverage.glyphs,[[item.BaseAnchor] for item in s.BaseArray.BaseRecord])
            else:emit(s.LigatureCoverage.glyphs,[[r.LigatureAnchor for r in item.ComponentRecord] for item in s.LigatureArray.LigatureAttach])
    return a


def align_necks(left,right,entries):
    """Compare the same mark classes when a cedilla table is inserted.
    Preserve the actual new subtable indices for the reader.
    """
    def split(font):
        tables=font['GPOS'].table.LookupList.Lookup
        return {i for i,t in enumerate(tables) if t.SubTable and
                getattr(getattr(t.SubTable[0],'ExtSubTable',t.SubTable[0]),
                        'MarkCoverage',None) is not None and
                getattr(t.SubTable[0],'ExtSubTable',t.SubTable[0]).MarkCoverage.glyphs==['uni0327']
                and hasattr(getattr(t.SubTable[0],'ExtSubTable',t.SubTable[0]),'BaseCoverage')
                and 'u1D42C' in getattr(t.SubTable[0],'ExtSubTable',t.SubTable[0]).BaseCoverage.glyphs}
    before,after=split(left),split(right)
    if before==after:return entries
    shifts={i:(1 if i in after else -1) for i in before^after}
    return {(i,j+shifts.get(i,0),*rest):p for (i,j,*rest),p in entries.items()}


def examine(args):
    before,after,name=args
    with TTFont(before/'otf'/(name+'.otf')) as left, TTFont(after/'otf'/(name+'.otf')) as right:
        if 'GPOS' not in left or 'GPOS' not in right or left.reader['GPOS']==right.reader['GPOS']:
            return name,[]
        a,b=align_necks(left,right,anchors(left)),anchors(right)
        # An anchor added to a formerly empty class is as important as
        # a moved anchor. A blank pair represents absence, never (0,0).
        return name,[[name,*k,*a.get(k,(None,None)),*b.get(k,(None,None))]
                     for k in sorted(a.keys() | b.keys()) if a.get(k)!=b.get(k)]


from multiprocessing import Pool
def run(before,after,cat):
    with (cat/'anchors.csv').open('w') as f:
        w=csv.writer(f);w.writerow('face lookup subtable type glyph component category x0 y0 x1 y1'.split())
        with Pool(4) as pool:
            for name,rows in pool.imap(examine,[(before,after,n) for n,c,s in spec()]):
                w.writerows(rows)
                print(name,len(rows),flush=True)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

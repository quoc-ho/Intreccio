"""Verify the additional lookup in shaping, including the Math supplementary plane."""
from pathlib import Path
import sys
from fontTools.ttLib import TTFont
from pairs import mapped,positioned
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from clearance import remove_verified,expected,read_pairs
from sources import load
config_source=load('Clearance.json')

def inspect(path):
    tt=TTFont(path,recalcTimestamp=False);name=path.stem
    pairs=expected(name)
    if not pairs:return 0
    names=tt.getGlyphOrder();index=tt.getReverseGlyphMap()
    origin=0xf0000 if len(names)>0x1900 else 0xe000
    def code(g):return chr(origin+index[g])
    groups=[(a,b) for a,b in pairs]
    if 'Math' not in name:
        # Compare each new lead-in against the actual final optical lookup.
        raised=set()
        if name.endswith('-BoldItalic'):
            lefts=set(config_source['@raised i'])
            assert len(lefts)==68 and {'dagger','daggerdbl','percent.superior',
                'seven.onum','seven.taboldstyle','eng.sc','G.sup','t.sc',
                'asciitilde','guilsinglleft'}<=lefts
            optical=read_pairs(tt['GPOS'].table.LookupList.Lookup[-1])
            for a in lefts:
                raised.add((a,'i.sup'))
                assert (pairs[a,'i.sup']+optical.get((a,'i.sup'),0)
                        ==optical[a,'n.sup']),(name,a)
        assert all(a=='fraction' or b=='fraction' or (a,b)==('asciicircum','uni2132')
                   or (a,b) in raised for a,b in groups)
        # Before the ordinary fraction slash, aligned superiors are protected.
        for left in ('onesuperior','twosuperior','threesuperior','one.superior','three.superior'):
            if left in names:assert (left,'fraction') not in pairs,(name,left)
    new=mapped(tt)
    old=TTFont(path,recalcTimestamp=False)
    remove_verified(old,name)
    previous=mapped(old)
    def measure(font,seq,kern=True):
        result=positioned(font,seq,{'kern':kern})
        return [(q[0],q[1],q[3]) for q in result]
    for i in range(0,len(groups),320):
        block=groups[i:i+320]
        seq=''.join(code(a)+code(b)+chr(origin+1) for a,b in block)
        x=measure(previous,seq);y=measure(new,seq)
        assert len(x)==len(y)==3*len(block)
        for j,(a,b) in enumerate(block):
            u=3*j
            assert y[u][1]-x[u][1]==pairs[a,b],(name,a,b,x[u],y[u])
            assert y[u][0]==x[u][0] and y[u][2]==x[u][2] and x[u+1:u+3]==y[u+1:u+3]
        assert measure(previous,seq,False)==measure(new,seq,False)
    print(name,len(pairs),flush=True)
    return len(pairs)

if __name__=='__main__':
    files=sorted(Path(sys.argv[1]).glob('*.otf'));assert len(files)==20
    print(sum(map(inspect,files)),'kerning deltas verified with and without kern')

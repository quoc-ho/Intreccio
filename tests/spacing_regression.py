"""Compare the compiled spacing with the expected GPOS adjustments."""
import csv,sys
from pathlib import Path
from collections import defaultdict
from pairs import mapped,positioned
from fontTools.ttLib import TTFont
here=Path(__file__).resolve().parent
def measure(folder,face,keys):
 t=TTFont(folder/(face+'.otf'));names=t.getGlyphOrder()
 widths=t['hmtx'].metrics;exact=mapped(t)
 def code(g):return chr(0xe000+t.getGlyphID(g))
 it=positioned(exact,''.join(code(l)+code(r)+chr(0xe001) for l,r in keys),{})
 assert len(it)==len(keys)*3
 result={}
 for k,a,b in zip(keys,it[::3],it[1::3]):
  assert (names[a[0]],names[b[0]])==k
  result[k]=a[1]+b[3]-a[3]-widths[k[0]][0]
 return result
def run(folder):
 grouped=defaultdict(dict)
 with (here/'spacing_regression.csv').open()as fp:
  for r in csv.DictReader(fp):
   grouped[r['face']][(r['left'],r['right'])]=int(r['adjustment'])
 assert len(grouped)==16
 for f,prior in grouped.items():
  now=measure(folder,f,prior)
  for k,b in prior.items():
   assert now[k]==b,(f,k,now[k],b)
  extra=measure(folder,f,[('n','kgreenlandic'),('napostrophe','kgreenlandic')])
  assert len(set(extra.values()))==1,(f,extra)
 print('Checked',sum(map(len,grouped.values())),'GPOS adjustments in',len(grouped),'text fonts')
if __name__=='__main__':
 if not __debug__:raise RuntimeError('Run without -O')
 run(*map(Path,sys.argv[1:])) if len(sys.argv)>1 else run(here.parent/'build/otf')

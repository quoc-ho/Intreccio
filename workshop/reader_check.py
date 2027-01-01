"""Independently check a packaged, offline reader against the native outline ledger."""
from tree import *
import io,gzip,base64,csv
from fontTools.ttLib import TTFont
def validate(html,folder,cat):
    def read(name):return json.loads((cat/name).read_bytes())
    data=html.read_bytes().split(b'id="data" data-rows="lines" type="application/octet-stream">',1)[1].split(b'</script>',1)[0]
    stream=gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(data,validate=True)))
    header=json.loads(stream.readline().split(b',"rows":[')[0]+b'}')
    hashes=read('hashes.json')
    assert header['profiles']==read('profiles.json')
    for side in ['before','after']:
        assert header[side]==sha256(json.dumps(hashes[side],separators=(',',':')).encode()).hexdigest()
        for face in header['faces']:assert face[side]==hashes[side]['otf/'+face['id']+'.otf']
    for k,v in hashes['after'].items():assert digest(folder/k)==v
    ids={};stats=Counter()
    for face in header['faces']:
        font=TTFont(folder/'otf'/(face['id']+'.otf'))
        ids[face['id']]=font.getReverseGlyphMap()
    paths={r['instance']:r for r in csv.DictReader((cat/'outlines.csv').open())}
    coverage={r['id']:r for r in csv.DictReader((cat/'coverage.csv').open())}
    with (cat/'manifest.json').open() as fp:
        for raw in stream:
            if raw.strip()==b']}':break
            a=json.loads(raw.lstrip(b','));key=a['id']
            b=json.loads('{'+fp.readline()[1:]+'}')[key]
            row=coverage.pop(key);comp=paths.pop(key)
            f,g=key.split('/',1)
            assert b['gid']==ids[f][g]==int(row['gid'])
            assert a['name']==g==a['logical'] and a['face']==f
            assert a['unicode']==b['unicode']==row['encoded'] and a['aw']==b['advance']
            assert a.get('layout')==b.get('anchors')
            assert a['findings']==b['findings'] and a['uses']==b['designUses']
            assert [(x['id'],x['source'],x['part']) for x in a['parts']]==[(x['id'],x['source'],x['part']) for x in b['occurrences']]
            for side,s in [('before',a['b']),('after',a['a'] if a['a'] is not None else a['b'])]:
                s=re.sub(r'(?<=\d)\.0(?=[^0-9]|$)','',s)
                assert (sha256(s.encode()).hexdigest() if s else '')==comp[side],(key,side)
            assert (comp['before']!=comp['after'] or a['bw']!=a['aw'] or bool(a.get('layout')))==bool(int(row['changed']))==b['changed']==(a['change']!='unchanged')
            stats['rows']+=1;stats['occurrences']+=len(a['parts']);stats['changed']+=b['changed'];stats['anchors']+=len(a.get('layout',[]))
    assert not paths and not coverage
    print('Verified final face files and payload',header['revision'],header['after'],stats)
if __name__=='__main__':validate(*map(Path,sys.argv[1:]))

"""Validate annotations against one enlarged proof and prepare a separate
copy for another, preserving the exact original pin coordinates. Require
the same face, GID, character, review position, UPM and advance. The
accompanying log distinguishes changed ink from a changed source address.
"""
import argparse,gzip,csv,re,json,base64
from functools import lru_cache
from pathlib import Path
from hashlib import sha256

class Reader:
    def __init__(self,path):
        self.blocks=re.findall(r'type="application/octet-stream">([^<]+)</script>',path.read_text())
        self.data=self.block(0)
        self.rows={self.data['faces'][r[0]]['id']+'/'+r[1]:(n,r) for n,r in enumerate(self.data['entries'])}
    @lru_cache(12)
    def block(self,i):
        return json.loads(gzip.decompress(base64.b64decode(self.blocks[i])))
    def meta(self,key):
        n,(fi,g,gid,cp)=self.rows[key];d=self.data;f=d['faces'][fi]
        path,adv,route,refs,h=self.block(1+n//d['block'])[n%d['block']]
        assert (sha256(path.encode()).hexdigest() if path else '')==h
        return dict(schema=d['schema'],glyph_name=g,postscript_name=f['id'],family=f['family'],
                    cut=f['cut'],style=f['style'],gid=str(gid),unicode_sequence=cp,review_position=str(n+1),
                    advance_width=str(adv),upm=str(f['upm']),source_route=route[0],source_key=route[1],
                    source_ids=json.dumps(refs,ensure_ascii=False,separators=(',',':')),outline_sha256=h,
                    after_face_sha256=f['after'],after_build_sha256=d['build'],proof_revision=d['revision'],
                    manifest='catalogue/manifest.json#/'+key.replace('~','~0').replace('/','~1'))

def run(old,new,original,target):
    if original.resolve()==target.resolve():raise ValueError('Choose a new CSV')
    old,new=Reader(old),Reader(new)
    with original.open(encoding='utf-8-sig',newline='') as inp:
        data=csv.DictReader(inp);columns=data.fieldnames;rows=list(data)
    log=[];seen=set()
    for row in rows:
        key=row['instance_id'];a=old.meta(key);b=new.meta(key)
        uid=(key,row['comment_id'])
        if uid in seen:raise ValueError('Duplicate comment')
        seen.add(uid)
        for k,v in a.items():
            if row[k]!=v:raise ValueError(f'Original {k} mismatch for {key}')
        for k in ('schema','glyph_name','postscript_name','gid','unicode_sequence','review_position','upm','advance_width'):
            if a[k]!=b[k]:raise ValueError(f'New {k} mismatch for {key}')
        log.append((key,uid[1],a['outline_sha256'],b['outline_sha256'],int(a['outline_sha256']!=b['outline_sha256'])))
        row.update(b)
    with target.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=columns,quoting=csv.QUOTE_ALL);w.writeheader();w.writerows(rows)
    with target.with_suffix('.checks.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['instance','comment_id','before','after','ink_changed']);w.writerows(log)
    print(len(log),'comments,',sum(x[-1] for x in log),'on changed outlines. All pin coordinates remain in the earlier frame.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('prior','current','input','output'):p.add_argument(k,type=Path)
    args=p.parse_args()
    run(args.prior,args.current,args.input,args.output)

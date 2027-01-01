"""Summarise changes of paired ink. Keep unkerned and kerned cases distinct."""
import csv, gzip, json, sys
from collections import Counter
from pathlib import Path


def contacts(folder):
    with gzip.open(folder/'contacts.csv.gz','rt') as f:
        return {(row['face'],row['cp1'],row['cp2']):row for row in csv.DictReader(f)
                if float(row['offArea'])>0 or float(row['onArea'])>0}


def compare(before,after,report):
    old,current=contacts(before),contacts(after)
    counts=Counter()
    for name,folder in (('before',before),('after',after)):
        data=json.loads((folder/'report.json').read_text())['faces']
        counts[name+' shapings']=sum(face['shapings'] for face in data)
    with gzip.open(report/'contacts-delta.csv.gz','wt') as stream:
        w=csv.writer(stream)
        w.writerow('face first second mode status before after firstGlyph secondGlyph'.split())
        for k in sorted(old.keys()|current.keys()):
            for mode in ('off','on'):
                a,b=[float(d.get(k,{}).get(mode+'Area',0)) for d in (old,current)]
                if max(a,b)<=0:continue
                status=('new' if not a else 'cleared' if not b else
                        'increased' if b>a+.01 else 'decreased' if b<a-.01 else 'stable')
                counts[mode+' '+status]+=1
                if a:counts[mode+' before']+=1
                if b:counts[mode+' after']+=1
                row=current.get(k) or old[k]
                if status!='stable':
                    w.writerow([*k,mode,status,a,b,row['first'],row['second']])
    print(dict(counts))
    (report/'contacts-delta.json').write_text(json.dumps(counts,indent=2))


if __name__=='__main__':
    compare(*map(Path,sys.argv[1:]))

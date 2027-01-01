"""Join a frozen GID sheet log to a generated catalogue without assuming sign-off.

Each <PostScript name>/coverage.json contains face, screened (inclusive
ranges), and enlarged (a list of names). Use an empty list until inspected.
The optional delta file comes from management of paired proofs. Supplying the
page map alone does not attest to inspection. --seen names a plain list of
the pages that were actually viewed.
"""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


def keyed(path, key):
    result = {}
    with path.open(encoding='utf8', newline='') as f:
        for row in csv.DictReader(f):
            assert row[key] not in result, (path, row[key])
            result[row[key]] = row
    return result


def combine(catalogue, reports, output, delta=None, seen=None):
    if (catalogue/'coverage.csv').resolve() == output.resolve():
        raise ValueError('Keep generated coverage as the machine record')
    data = keyed(catalogue/'coverage.csv', 'id')
    stats = json.loads((catalogue/'inventory.json').read_text())
    assert len(data) == stats['instances']
    widths = keyed(delta, 'instance') if delta else None
    if widths is not None:
        assert widths.keys() == data.keys()
    pages = set(map(int, seen.read_text().split())) if seen else set()
    if pages:
        assert widths and pages <= {int(m['proof']) for m in widths.values() if m['proof']}
    anchors = Counter()
    with open(catalogue/'anchors.csv', newline='') as f:
        for item in csv.DictReader(f):
            anchors[item['face']+'/'+item['glyph']] += 1
    assert set(anchors) <= data.keys()
    outline = keyed(catalogue/'outlines.csv', 'instance')
    assert outline.keys() == data.keys()
    by_face = defaultdict(dict)
    for rid,row in data.items():
        f,g = rid.split('/',1)
        gid = int(row['gid'])
        assert gid not in by_face[f]
        by_face[f][gid] = g
    assert by_face.keys() == stats['faces'].keys()
    totals = {}
    with output.open('w', encoding='utf8', newline='') as csvout:
        writer = csv.writer(csvout)
        writer.writerow('instance gid unicode route contours semantic geometry frozen_sheet additional_sheet enlarged_selected outline_identity_changed drawing_commands_changed advance_changed lsb_changed anchor_deltas reader_change comparison_page comparison_viewed verification'.split())
        for f,order in by_face.items():
            assert sorted(order) == list(range(stats['faces'][f]['rows']))
            file = reports/f/'coverage.json'
            log = json.loads(file.read_text()) if file.exists() else dict(face=f, screened=[], enlarged=[])
            assert log['face'] == f
            screens = {}
            for page,(start,end) in enumerate(log['screened'],1):
                assert 0 <= start <= end < len(order)
                for gid in range(start,end+1):
                    assert gid not in screens,(file,gid)
                    screens[gid] = page
            extra = {}
            for page,(start,end) in enumerate(log.get('additional',[]),1):
                assert 0 <= start <= end < len(order)
                for gid in range(start,end+1):
                    assert gid not in screens and gid not in extra,(file,gid)
                    extra[gid]=page
            selection = set(log['enlarged'])
            assert selection <= set(order.values()), (file,selection-set(order.values()))
            counts = Counter()
            for gid,g in order.items():
                rid = f+'/'+g
                r = data[rid]
                m = widths[rid] if widths is not None else {}
                if m:assert int(m['gid'])==gid
                shape = int(outline[rid]['before'] != outline[rid]['after'])
                page = m.get('proof','')
                viewed = int(bool(page and int(page) in pages))
                writer.writerow([rid,gid,r['encoded'],r.get('source_route',r.get('initial_route','')),r['contours'],r['semantic'],
                                 r['geometry'],screens.get(gid,''),extra.get(gid,''),int(g in selection),shape,
                                 m.get('outline',''),m.get('advance',''),m.get('lsb',''),
                                 anchors[rid],r['changed'],page,viewed,r['verified']])
                counts.update(dict(instances=1,frozen=int(gid in screens),additional=int(gid in extra),screened=int(gid in screens or gid in extra),enlarged=int(g in selection),
                                   identity_changed=shape,paired=int(bool(page)),paired_viewed=viewed,
                                   anchors=int(anchors[rid]>0),reader_change=int(r['changed'])))
            totals[f]=counts
    return {'faces':totals,'totals':sum(totals.values(), Counter()),'builds':stats['builds']}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for option in ('catalogue','reports','output','--delta','--seen'):
        p.add_argument(option,type=Path)
    print(json.dumps(combine(**vars(p.parse_args())),indent=2))

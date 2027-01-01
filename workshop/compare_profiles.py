"""Compare two reviewed construction graphs and identify added or lost users.

Use catalogues from two source revisions, each generated using that revision.
The comparison reader alone has the old compiled outlines but only the new
source graph. Losses require a written disposition before acceptance with
--strict. A disposition file is a CSV with fields profile, instance, reason.
"""
from pathlib import Path
from collections import defaultdict
import argparse
import csv
import json
import hashlib


def load(cat, name):
    return json.loads((cat / (name + '.json')).read_bytes())


def summarize(cat):
    instances = set(load(cat, 'design'))
    forward = load(cat, 'dependencies')
    reverse = defaultdict(set)
    for target, keys in forward.items():
        for k in keys:
            reverse[k].add(target)
    profiles = load(cat, 'profiles')
    # Whole profiles may have separately addressable subfields.
    sources = set(profiles) | set(load(cat, 'reuse'))
    sources.update(k for k in reverse if '#profiles#' in k or k.startswith('Horns.json#'))
    uses = {}
    for key in sorted(sources):
        seen = set()
        pending = [key]
        while pending:
            for item in reverse.get(pending.pop(), ()):
                if item not in seen:
                    seen.add(item)
                    pending.append(item)
        uses[key] = seen & instances
    groups = {}
    for k, p in profiles.items():
        if '#bindings#' in k:
            groups[k] = 'binding / ' + str(p.get('method', 'form'))
        elif k.startswith('Horns.json#'):
            groups[k] = 'horn / ' + str(p.get('method', 'oval'))
        elif isinstance(p, dict) and 'method' in p:
            groups[k] = k.split('.')[0] + ' / ' + p['method']
        else:
            groups[k] = k.split('#')[0] + ' / ' + k.split('#')[-1].split('.')[0]
    duplicates = load(cat, 'equal-contours')
    return dict(instances=instances, groups=groups, uses=uses, counts=dict(
        placements=len(instances), nodes=len(forward), links=sum(map(len, forward.values())),
        exact_translation_groups=len(duplicates), equivalent_owners=sum(map(len, duplicates)),
        design_links=sum(map(len, load(cat, 'design').values())),
        comparisons=sum(map(len, load(cat, 'comparisons').values()))))


def export(before, after, out, decisions=None, strict=False, additions=None):
    out.mkdir(parents=True, exist_ok=True)
    a,b = map(summarize, (before,after))
    extra = set()
    if additions is not None:
        # Each opt-in row names a new slot, its GID and a reason. An existing
        # slot can never be silently removed or renumbered during this check.
        inventory = []
        for cat in (before, after):
            with (cat/'coverage.csv').open(newline='') as fp:
                inventory.append({r['id']:int(r['gid']) for r in csv.DictReader(fp)})
        old, new = inventory
        if not old.items() <= new.items():
            raise ValueError('Existing glyph lost or GID changed')
        with additions.open(encoding='utf-8-sig', newline='') as fp:
            for row in csv.DictReader(fp):
                rid = row['instance']
                if rid in extra or not row['reason'].strip() or int(row['gid']) != new.get(rid):
                    raise ValueError('Review addition ' + rid)
                extra.add(rid)
    if a['instances'] != b['instances'] - extra or extra & a['instances'] or extra - b['instances']:
        raise ValueError('Reconcile the instance inventory first')
    reasons = {}
    if decisions:
        with decisions.open(encoding='utf-8-sig', newline='') as stream:
            for r in csv.DictReader(stream):
                key = r['profile'], r['instance']
                if key in reasons or not r['reason'].strip():
                    raise ValueError(key)
                reasons[key] = r['reason'].strip()
    totals = defaultdict(lambda: [0]*6)
    pending = set()
    with (out/'changes.csv').open('w', newline='') as stream, (out/'profiles.csv').open('w', newline='') as summary:
        w = csv.writer(stream)
        m = csv.writer(summary)
        w.writerow(['id','family','profile','instance','direction','reason'])
        m.writerow(['family','profile','before','after','added','removed'])
        for key in sorted(a['uses'].keys() | b['uses'].keys()):
            group = b['groups'].get(key, a['groups'].get(key, key.split('#')[0]))
            old = a['uses'].get(key,set())
            new = b['uses'].get(key,set())
            n = [len(s) for s in (old, new, new-old, old-new)]
            if not any(n):
                continue
            m.writerow([group,key,*n])
            rollup = totals[group]
            for i,x in enumerate([bool(old),bool(new),*n]):
                rollup[i] += x
            for rid in sorted(old ^ new):
                change = 'added' if rid in new else 'removed'
                reason = reasons.pop((key,rid),'')
                if change == 'removed' and not reason:
                    pending.add((key,rid))
                code = hashlib.sha256((key+'\0'+rid).encode()).hexdigest()[:16]
                w.writerow([code,group,key,rid,change,reason])
    with (out/'families.csv').open('w', newline='') as stream:
        w = csv.writer(stream)
        w.writerow('family active_before active_after links_before links_after added removed'.split())
        for k,v in sorted(totals.items()):
            w.writerow([k,*v])
    report=dict(additions=len(extra),before=a['counts'],after=b['counts'],undisposed=len(pending),stale_reasons=len(reasons))
    (out/'overview.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    if strict and (pending or reasons):
        raise SystemExit('Resolve lost links and stale dispositions in changes.csv')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','out','--decisions','--additions'):
        p.add_argument(name,type=Path)
    p.add_argument('--strict', action='store_true')
    export(**vars(p.parse_args()))

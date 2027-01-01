"""Reconcile the potential build graph, isolated interventions and independent full replays."""
from collections import defaultdict,Counter,deque
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import csv,gzip,json,pickle,sys
from tree import dump,users

def fields(s):return set(s.split('|')) if s else set()
def read(p):return json.loads(p.read_bytes())
def compressed(f):
    with gzip.open(f,'rt') as stream:yield from csv.DictReader(stream)

def run(snapshot,cat,trial):
    F=pickle.load(open(snapshot,'rb'))[0]
    all_glyphs={f+'/'+g for f in F for g in F[f]}
    uses=users(F)
    static=read(cat/'dependencies.json')
    bindings=read(Path(__file__).resolve().parents[1]/'src/Family.json')['bindings']
    source=read(trial/'coordinate-sweep.json')
    def recipe(rid):
        s=bindings.get(rid,{})
        if s.get('method')=='copy':return recipe(s['base'])
        return s.get('method','local')
    def route(start,end):
        q=deque([(start,)]);seen={start}
        while q:
            seq=q.popleft()
            for v in static.get(seq[-1],()):
                if v==end:return seq+(v,)
                if v in seen:continue
                seen.add(v);q.append(seq+(v,))
        raise AssertionError((start,end))
    status=Counter();audited={};expected={};summary=Counter()
    trials={};gaps=Counter()
    for row in compressed(trial/'interventions.csv.gz'):
        k=row['owner'];status[row['state']]+=1
        assert not row['extra'] and row['state'] not in ('invalid','different')
        expected[k]=fields(row['declared'])
        audited[k]=fields(row['changed'])
        assert audited[k]<=expected[k]<=all_glyphs
        trials[k]=row
    extra=read(trial/'crown-limits.json')
    crown=extra['profile']
    assert extra['restored'] and set(extra['declared'])==expected[crown]
    added=set(extra['combined'])-audited[crown]
    summary['additional_limit_effects']=len(added)
    audited[crown].update(added)
    summary['declared_edges']=sum(map(len,expected.values()))
    summary['observed_edges']=sum(map(len,audited.values()))
    summary['sources_with_visible_effect']=sum(bool(v) for v in audited.values())
    summary['sources_with_possible_users']=sum(bool(v) for v in expected.values())
    assumptions={
      'digamma':'The original digamma supplies the left limit. The capital uses the italic F drawing, so internal turns on the old frame need not transfer.',
      'paired arrows':'The wing bridge is reconstructed between its tangents. Interior controls in the input can be superseded.',
      'letter group':'The small letter fits a slot by remeasuring both bounding boxes. This cancels its donor origin.',
      'combining letter':'The combining letter is recentred about its live donor. Its origin is independent of the donor sidebearing.',
      'low quote':'The lowered mark is placed by its optical bounds. Its source origin is removed.',
      'double':'The two marks follow a fitted donor whose native origin can be reset.',
      'lunate epsilon':'The bowl is normalised to the recipient width before insertion of the tongue. A horizontal origin change cancels.',
      'ideographic stop':'The ring has its own centre. Translating the period does not move the ring.',
      'indexed operator':'Only the vertical extrema of zero set the axis. Interior and horizontal edits can leave the sign unchanged.',
      'AE':'The Latin ligature borrows the main A landing. Its counter, middle and right flank come from the receiving form.',
      'enclosed':'A fitted symbol can read the rim centre without incorporating the donor rim or its counter.',
      'marked':'Only selected base contours or the tone above the cut are retained.',
      'attachment':'Overlapping interior material may be clipped from the finished neck.',
      'payload':'The frame, scale and fitted origin can cancel a donor translation.',
      'through bar':'The bar cuts through the borrowed boundary.',
      'crossed':'The bar or cross replaces part of the borrowed edge.',
      'reduced':'The final projection or bracket replaces the local endpoint.',
      'joined f':'Only the selected entry, retouched stem or terminal enters the ligature.',
      'italic eng':'Only the shoulder and the descending hook enter the fit.',
      'inclined stem':'Only the fitted interval and measured angle are consumed.',
      'math inclination':'The frame reads a projected shaft, axis or isolated dot.',
      'duration angle':'The rule thicknesses survive. A change of origin does not affect them.',
      'fax':'The fitted slot consumes a selected small-cap shape and its remeasured position.',
      'head':'Only the upper arm and adjacent bracket transfer.',
      'fitted ends':'The selected flank is remeasured at a local cut.',
      'seven':'The fitted tip can be limited by the local angle and available length.',
      'eng':'The return and lower landing remain local.',
      'capital eng':'Only the native hook and selected N flanks enter the final boundary.'}
    with gzip.open(trial/'scope-exceptions.csv.gz','wt',newline='') as out:
        w=csv.writer(out);w.writerow(['input','instance','disposition','construction','evidence_or_followup','route'])
        for k in sorted(trials):
            r=trials[k]
            for rid in sorted(expected[k]-audited[k]):
                path=route(rid,k);method=recipe(rid)
                if rid in fields(r['unread']):
                    label='no read';reason='The catalogue includes a whole donor. Evaluation did not request this record for this drawing.'
                elif k in source and source[k]['status']=='absorbed after master expansion':
                    label='absorbed';reason='Coordinate sweep changed the intermediate master but no successful final output.'
                elif '/glyphs.json#' in k or k.startswith('Components/Intreccio'):
                    label='assembly';reason='Advance, placement or raw selection was read. Its tested values did not alter this downstream boundary.'
                elif k=='Design.json#profiles#crown.upright':
                    label='bounded adjustment';reason='Crown limits only clamp the fourth-root ratio. Compare the measured handle ratio and quantised endpoint in design.bowl.'
                elif any(s.startswith('Design.json#profiles#flare.SansBoldItalic.') for s in path):
                    label='partial dependency';reason='The J uses the right flare height and the end vector of I. Translation cancels and the other turns are excluded.'
                elif method in assumptions:
                    label='partial dependency';reason=assumptions[method]
                else:
                    label='unresolved';reason='Review the local fit, rounding, limits and surviving interval. A read alone cannot establish a visible effect.'
                w.writerow([k,rid,label,method,reason,'|'.join(path)])
                gaps[label]+=1
    # Prove each group directly at every active placement, including copies
    # and repeated instances inside a single glyph. Do not use whole-glyph
    # ancestor intersections as a substitute for a contour edit.
    ancestry=list(csv.DictReader((trial/'ancestry.csv').open()))
    needed={int(r['trial_line']) for r in ancestry}
    rows={};valid=invalid=0
    for i,row in enumerate(compressed(trial/'trials.csv.gz'),2):
        if i in needed:rows[i]=row
        if row['errors']:invalid+=1
        else:valid+=1
    summary['accepted_trials']=valid;summary['blocked_trials']=invalid
    with gzip.open(trial/'groups.csv.gz','wt',newline='') as out:
        w=csv.writer(out);w.writerow(['group','formerly_open','changed_boundaries','placements','required_glyphs','other_changed_users','external_checks','disposition'])
        for r in ancestry:
            row=rows[int(r['trial_line'])]
            assert row['owner']==r['stimulus'] and not row['errors']
            members=fields(r['members'])
            consumers=set().union(*(set(uses[x]) for x in members))
            actual=fields(row['edited'])
            assert members<=fields(row['reshaped_paths']) and consumers<=actual<=expected[row['owner']]
            assert all(uses[m] for m in members)
            summaries={recipe(g) for g in expected[row['owner']]-audited[row['owner']]}
            assert summaries<={'indexed operator','AE','marked','enclosed'},(r['group'],summaries)
            w.writerow([r['group'],r['formerly_open'],len(members),sum(len(uses[x]) for x in members),
                        '|'.join(sorted(consumers)),'|'.join(sorted(actual-consumers)),'|'.join(sorted(summaries)),'all members respond'])
            summary['groups_verified']+=1
            summary['previously_flagged_verified']+=int(r['formerly_open'])
            summary['group_members']+=len(members)
            summary['group_placements']+=sum(len(uses[k]) for k in members)
    # The second execution starts a new interpreter with normal compiler
    # caching. Validate all output seals and the per-batch control rows.
    schedule=json.load(gzip.open(trial/'blind-plan.json.gz','rt'))
    witnesses=set()
    for i,batch in enumerate(schedule):
        d=read(trial/'batches'/('%04d.json'%i))
        assert not d['extra'] and not d['missing'] and not d['mismatches'],i
        assert d['batch']==i and d['inventory']==len(all_glyphs) and d['probes']==len(batch)
        assert d['observed']==d['expected']==sum(len(t[-1]) for t in batch)
        witnesses.update(k for k,n,label,sigs in batch)
        summary['independent_glyph_checks']+=d['inventory']
        summary['independent_edits']+=len(batch)
    assert not schedule[-1]
    summary['cold_sources']=len(witnesses)
    assert all(k in witnesses for k in expected if len(expected[k])>1)
    summary['batches_including_control']=len(schedule)
    dump(cat/'observed-users.json',{k:sorted(v) for k,v in audited.items()})
    summary['glyphs']=len(all_glyphs)
    dump(trial/'summary.json',dict(totals=summary,records=status,exceptions=gaps))
    print(dict(summary),dict(status),dict(gaps))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

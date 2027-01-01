"""Adjudicate each design link and each located claim against native drawing data.

Constituent edges have stricter meaning than comparison or borrowing.
No geometrical coincidence creates a compiler dependency.
"""
import json,csv,sys,math,pickle,gzip,unicodedata as ud,re
from collections import defaultdict,Counter
from functools import lru_cache
from pathlib import Path
from tree import translate,normal,svg,dump
from fontTools.ttLib import TTFont
from hashlib import sha256
from outlines import path
from family import transform,translate as place
from figures import flipped
from detail import edges
from flows import bend
from anatomy import recover_roles,contour_rule,component_rule,validate_sweep

YES='confirmed'
NO='rejected'
SEP='intentionally independent'
OPEN='unresolved'

def emit(data):return json.dumps(data,ensure_ascii=False,separators=(',',':'))
def items(file):
    for line in file.open('rb'):
        if len(line)>2:
            yield next(iter(json.loads(b'{'+line[1:]+b'}').items()))

def shape_records(F,P):
    @lru_cache(None)
    def shape(k):return normal(P[k])
    @lru_cache(None)
    def index(rid):
        a,b=rid.split('/',1)
        return [(shape(k),P[k][0][0]+x,P[k][0][1]+y) for k,x,y in F[a][b][1]]
    def match(rid,target):
        # Same translation must carry the whole candidate including counters.
        start=index(target);end=index(rid)
        if not start or len(start)>len(end):return None
        q,b,c=start[0]
        for p,x,y in end:
            if q!=p:continue
            dx,dy=x-b,y-c
            unused=list(range(len(end)))
            for key,u,v in start:
                i=next((i for i in unused if end[i]==(key,u+dx,v+dy)),None)
                if i is None:break
                unused.remove(i)
            else:
                return [i for i in range(len(end)) if i not in unused],dx,dy
    return match

def replay(rec,z,F,P,spec):
    if 'master' not in rec:return None
    k=rec['master'];owner=rec.get('donor')
    a,b,c,d,x,y=rec['matrix']
    assert b==0
    if owner:
        f,g=owner.split('/')
        raw=[translate(P[u],dx,dy) for u,dx,dy in F[f][g][1] if u==k]
    else:
        if k not in P:
            from sources import contour
            raw=[contour(k)[0]]
        else:raw=[P[k]]
    for before in raw:
        after=(place if spec else translate)(before,x,y) if a==d==1 and not c else transform(before,x,y,a,d,c)
        if rec['reversed']:
            after=flipped(after)
            if spec.get('implicit') and after[-1]==after[0]:after.pop()
        if after==z:return True
    return False

def adjudicate(rid,m,spec,orig,contours,shape,info,faces,live,paths):
    f,g=rid.split('/',1)
    d=m['design'];seq=d['sequence'];kind=d['kind'];method=spec.get('method')
    prefix=f+'/'
    names=set(orig)
    def local(name):
        return prefix+name if name in faces else ''
    def at(c):return local(info.get(c,''))
    def report(target,state,basis,idx=(),fit=''):
        if not target or target==rid:return
        assert target in live,target
        verdict[target]=[state,basis,','.join(map(str,idx)),fit]
    verdict={}
    donors=defaultdict(list)
    for i,t in contours.items():
        if t.get('donor'):donors[t['donor']].append(i)
    names.update(donors)
    canonical=[at(c) for c in seq]
    marks=[c for c in seq if ud.category(c).startswith('M')]
    variant=g.partition('.')[2]
    if marks and seq and not ud.category(seq[0]).startswith('M') and len(seq)>1:
        c=seq[0];base=at(c)
        if variant in ('sc','sup','superior','inferior') and base:
            var=local(base.split('/')[1]+'.'+variant)
            if var:
                if base in names:report(base,SEP,'Compare the ordinary letter. The marked base uses the size variant.')
                base=var
        if c in 'ij' and not variant and any(ud.combining(a) in (230,232) for a in marks):
            other=local('dotless'+c) or at('ı' if c=='i' else 'ȷ')
            if other and shape(rid,other) and not shape(rid,base):
                report(base,NO,'The original dot is absent. The dotless body matches all placed contours.')
                base=other
        if '\u031b' in marks and len(marks)>1:
            horn=at(ud.normalize('NFC',c+'\u031b'))
            if horn and variant:horn=local(horn.split('/')[1]+'.'+variant) or horn
            if horn and (horn in donors or shape(rid,horn)):
                report(base,SEP,'Ordinary base is upstream of the horned compound.')
                report(at('\u031b'),SEP,'Horn is already integrated in the intermediate base.')
                base=horn
        if base:names.add(base)
        for c in marks:
            if at(c):names.add(at(c))
    else:base=''
    # A constructor may only need the reference axis or a local end.
    for target in sorted(names):
        if target in verdict:continue
        gl=target.split('/')[1];fit=shape(rid,target)
        mapped=donors[target]
        if target==rid:continue
        if not mapped:
            ruling=component_rule(g,kind,target,canonical,seq,contours,orig,paths,method,spec)
            if ruling and (not fit or ruling[0] in (NO,SEP)):
                report(target,*ruling);continue
        if method=='indexed operator' and target==spec.get('base'):
            report(target,NO,'Zero supplies the optical axis. Its outline is absent.');continue
        if target==spec.get('enclosureFrom'):
            report(target,SEP,'Only the frame is borrowed. The reference payload is absent.',mapped);continue
        if method in ('head','fitted ends','reduced','raised i','inclined stem','math inclination','lunate epsilon','operator','ideographic stop','digamma','duration angle') and target not in canonical:
            report(target,SEP,'Model for a local construction or scale. The complete donor is not a constituent.',mapped);continue
        if target==spec.get('tone'):
            report(target,NO,'Only the tone is borrowed from this marked glyph. The donor body is absent.',mapped);continue
        if method=='copy' and target==spec['base']:
            report(target,SEP,'Another slot of the complete drawing. Identity belongs in the build and comparison maps.',mapped);continue
        if method in ('encoded superior','reflection','turned t','combining letter','low quote') and target==spec.get('base'):
            report(target,SEP,'A complete contextual, scaled, encoded or reflected counterpart.',mapped);continue
        if mapped and any('upper tone' in contours[i]['role'] for i in mapped):
            report(target,NO,'Only the top accent survives the donor selection.',mapped);continue
        if mapped and all('enclosure'==contours[i]['role'] for i in mapped):
            report(target,SEP,'The donor contributes its rim only.',mapped);continue
        if mapped:
            report(target,YES,'Replay of the placed constituent with its recorded matrix and winding.',mapped);continue
        if fit:
            hit,x,y=fit
            if len(hit)==len(contours) and kind not in ('letter group','Roman numeral','fitted letters'):
                report(target,SEP,'Equivalent whole drawing, compared at a common origin.',hit,[x,y]);continue
            report(target,YES,'All contours and counters agree under a single translation.',hit,[x,y]);continue
        if method in ('payload','fax','letter group') and any(t.split('/')[1].split('.')[0].lower()==gl.split('.')[0].lower() for t in donors):
            report(target,SEP,'The optical, small-cap or cross-face member is present instead.',[]);continue
        if method in ('through bar','crossed','AE','eng','capital eng','italic eng','swash','joined f','Th bar','Dutch IJ','attachment','marked') and target==spec.get('base'):
            report(target,YES,'The recipe joins, clips or extends a base at a controlled junction.');continue
        if target==base:
            if any('base' in c['role'] or 'attachment' in c['role'] for c in contours.values()):
                report(target,YES,'Canonical base with a locally altered boundary. No complete translated match.');continue
        if target in canonical:
            c=seq[canonical.index(target)]
            if c in marks:
                name=ud.name(c,'')
                ink=[i for i,r in contours.items() if name and name in r['role']]
                if c=='\u031b':
                    anchored=any('horn' in o['source'].lower() or 'horn' in o['role'].lower() for o in m['occurrences'])
                    report(target,YES if anchored else OPEN,'Integrated horn construction' if anchored else 'Canonical horn. Exact graft limits are uncertain.');continue
                if c in ('\u0327','\u0328') and method=='attachment':
                    report(target,YES,'The named hook carries its cut-specific core into the clip.');continue
                if c=='\u0338':
                    report(target,YES if any('slash' in o['role'] for o in m['occurrences']) else OPEN,'Encoded cancellation. A crossing may be redrawn.');continue
                side='lower' if ud.combining(c) in (202,216,218,220,222,224) else 'upper'
                if len(marks)==1 or (len(marks)==2 and '\u031b' in marks):
                    ink=ink or [i for i,r in contours.items() if r['role'].startswith(side+' ')]
                if ink:
                    opp=[v['box'] for i,v in contours.items() if i not in ink and 'mark' not in v['role'] and 'tone' not in v['role']]
                    if opp:
                        y=(max(p[3] for p in opp)+min(p[1] for p in opp))/2
                        b=[contours[i]['box'] for i in ink]
                        if all(((r[1]+r[3])*.5>y)==(side=='upper') for r in b):
                            report(target,YES,'Canonical mark with a separate contour on the expected side.',ink);continue
                report(target,OPEN,'Encoded mark. A merged or adapted accent needs review of its bounds.');continue
            if kind in ('letter group','italic ligature','Th ligature','fitted letters','fused AE','Dutch capitals','Roman numeral'):
                report(target,YES,'The named letter occurs in the reading sequence. Boundaries may be fused.');continue
            if kind in ('enclosure','enclosed letter','fraction','indexed radical'):
                if c in '.⁄√()' or len(contours)>1:
                    report(target,YES,'The label identifies a fitted member, frame or separator. Independent scale is permitted.');continue
            if kind=='compatibility sequence':
                report(target,OPEN,'Unicode compatibility mapping alone does not establish a drawn member.');continue
        if method in ('crossed','through bar','t return') and gl in seq:
            report(target,YES,'Named letter of the crossed or joined construction.');continue
        report(target,OPEN,'No complete translated shape or decisive constituent rule.')
    return verdict

def anatomy(o,z,parent,tags,ink,cache):
    if 'token' in o:
        a,b=o['commands'];key=o['source']
        if (key,a,b,o['token']) not in tags:return NO,'Unregistered source interval'
        if not 0<=a<b<=len(z)+int(z[0]!=z[-1][-2:]):return NO,'Invalid command range'
        if o['anchor']!=(z[a-1][-2:] if a else z[0]):return NO,'Start landmark moved'
        if b<=1:return SEP,'Origin only. Carries placement into the next interval.'
        return YES,'Authored range, start landmark and source token verified'
    if 'edge' in o:
        j=o['command'];a=z[j-1][-2:];b=z[j%len(z)]
        if len(b)!=2 or svg([a,b],False)!=o['edge']:return NO,'Not the cited straight edge'
        p,q=abs(a[0]-b[0]),abs(a[1]-b[1])
        angle=math.degrees(math.atan2(p,q))
        limit={'horizontal':(87.7,90),'stem':(0,3.44),'inclined':(3.42,16.71),'diagonal':(16.68,87.72)}
        low,high=limit[o['role'].split()[0]]
        return (YES,'Located line and inclination verified') if low<=angle<=high and math.hypot(p,q)>=85 else (NO,'Orientation or run length mismatch')
    if 'edges' in o:
        key=parent['source']
        if key not in cache:cache[key]=dict(edges(z))
        arcs=cache[key];ix=o['edges']
        if not all(x in arcs for x in ix):return NO,'Missing edge'
        if not all(arcs[a][-1]==arcs[b][0] for a,b in zip(ix,ix[1:])):return NO,'Broken interval'
        if not any(len(arcs[q])==4 for q in ix):return NO,'No curve inside sweep'
        if any(abs(bend(arcs[a],arcs[b]))>=18.0001 for a,b in zip(ix,ix[1:])):return NO,'Corner inside interval'
        role=o['role'].split(' (')[0]
        if role.endswith(' curve') or role=='turn':return YES,'Connected curved interval. Positional description only.'
        if role in ('dot boundary','accent curve','frame curve','counter sweep','counter return') and (parent.get('donor') or 'mark' in parent['role'] or 'counter' in parent['role'] or 'enclosure' in parent['role']):
            return YES,'Connected interval with supporting role on the parent.'
        evidence=validate_sweep(o,parent,z,arcs)
        if evidence:return YES,evidence
        return OPEN,'Interval is real. Specific stroke function inferred from position.'
    return OPEN,'No interval test'

def run(snapshot,cat,fonts):
    F,P,T=pickle.load(open(snapshot,'rb'))[:3]
    bindings=json.loads((Path(__file__).resolve().parents[1]/'src/Family.json').read_bytes())['bindings']
    live={f+'/'+g for f in F for g in F[f]}
    def read(k):return json.loads((cat/(k+'.json')).read_bytes())
    for k in ('design','comparisons'):
        p=cat/(k+'-candidates.json')
        if not p.exists():p.write_bytes((cat/(k+'.json')).read_bytes())
    candidates=read('design-candidates');peers=read('comparisons-candidates')
    joins={}
    for row in csv.DictReader(gzip.open(cat/'continuity.csv.gz','rt')):
        key=tuple(row[x] for x in ('instance','contourA','cmdA','contourB','cmdB'))
        joins[key]=row['decision'],row['junction']
    assert len(joins)>0
    verified={};totals=defaultdict(Counter)
    shape=shape_records(F,P)
    info={}
    for face in F:
        with TTFont(fonts/'otf'/(face+'.otf')) as font:
            info[face]={chr(cp):g for cp,g in font.getBestCmap().items()}
    with gzip.open(cat/'relationships.csv.gz','wt',newline='') as a,gzip.open(cat/'boundaries.csv.gz','wt',newline='') as b,(cat/'adjudication.csv').open('w',newline='') as c:
        links=csv.writer(a);units=csv.writer(b);coverage=csv.writer(c)
        links.writerow('id instance candidate status basis contours translation'.split())
        units.writerow('occurrence parent category status basis verified_role'.split())
        coverage.writerow('instance gid placement_verified construction contours links accepted rejected independent unresolved boundaries boundary_questions junctions junction_questions'.split())
        for rid,m in items(cat/'manifest.json'):
            f,g=rid.split('/');raw=F[f][g][1]
            placed=[translate(P[k],x,y) for k,x,y in raw]
            contours={o['contour']:o for o in m['occurrences'] if 'contour' in o}
            assert len(contours)==len(raw)
            spec=bindings.get(rid,{})
            hw={i:replay(t,placed[i],F,P,spec) for i,t in contours.items()}
            assert False not in hw.values(),(rid,hw)
            terms=adjudicate(rid,m,spec,candidates[rid],contours,shape,info[f],F[f],live,placed)
            verified[rid]=sorted(k for k,v in terms.items() if v[0]==YES)
            peers[rid]=sorted(set(peers[rid])|{k for k,v in terms.items() if v[0]==SEP})
            counts=Counter()
            for target,v in terms.items():
                eid='D-'+sha256((rid+'\0'+target).encode()).hexdigest()[:16]
                links.writerow([eid,rid,target,*v])
                totals['links'][v[0]]+=1;counts[v[0]]+=1
            parents={o['id']:o for o in contours.values()}
            corrections=recover_roles(rid,m,placed,contours,terms)
            arc_cache={};glyph=path(placed) if placed else None
            for o in m['occurrences']:
                revision=''
                if 'segments' in o:
                    i,j=o['segments']
                    key=(rid,*map(str,i),*map(str,j))
                    status,basis=joins.pop(key);catg='junction'
                elif 'contour' in o:
                    i=o['contour'];catg='contour';role=o['role']
                    assert raw[i][0]==o['source'] and len(placed[i])==o['commands']
                    rule=contour_rule(rid,m,o,path([placed[i]]),terms,contours)
                    if i in corrections:
                        revision,basis=corrections[i]
                        status=YES
                    elif rule:status,basis=rule
                    elif hw[i] and (o.get('donor') or o.get('parents')):
                        status,basis=YES,'Verified recorded placement and winding'
                    elif role=='counter boundary':
                        single=path([placed[i]])
                        inside=any(j!=i and path([z]).contains(tuple(placed[i][0])) and path([z]).clockwise!=single.clockwise for j,z in enumerate(placed))
                        status,basis=(YES,'Contained in a boundary of opposite winding') if inside else (OPEN,'Box containment lacks a verified counter')
                        if not inside and not any(j!=i and path([z]).contains(tuple(placed[i][0])) for j,z in enumerate(placed)):
                            status,basis=NO,'This contour lies outside the surrounding ink. Box containment produced a false counter.'
                            revision='separate contour'
                    elif role.startswith(('lower mark','upper mark','base ')) or o.get('of'):
                        state=terms.get(f+'/'+o['of'],[None])[0]
                        if o.get('parents') and o['source'].startswith('Family.json#'):state=YES
                        if state==YES:status,basis=YES,'Parent has constituent support'
                        else:status,basis=OPEN,'Verify the localized constituent after size or mark selection'
                    elif role in ('outline','outer contour','separate contour','authored contour','mark'):
                        status,basis=YES,'Complete located contour only'
                    elif o.get('parents') or o['source'].startswith('Crossings.json#'):
                        status,basis=YES,'Constructed role and complete emitted path'
                    else:status,basis=OPEN,'Functional identification requires review'
                elif o.get('parent')==rid:
                    catg='spacing';status,basis=YES,'No ink and an independently checked advance'
                else:
                    parent=parents[o['parent']];i=parent['contour']
                    catg='span' if 'token' in o else 'edge' if 'edge' in o else 'sweep'
                    status,basis=anatomy(o,placed[i],parent,T[parent['source']],glyph,arc_cache)
                totals[catg][status]+=1;counts[catg]+=1
                if status==OPEN:counts['pending'+('J' if catg=='junction' else 'B')]+=1
                units.writerow([o['id'],o['parent'],catg,status,basis,revision])
            coverage.writerow([rid,m['gid'],sum(v is True for v in hw.values()),spec.get('method',m['design']['kind']),len(raw),len(terms),
                counts[YES],counts[NO],counts[SEP],counts[OPEN],len(m['occurrences'])-counts['junction'],counts['pendingB'],counts['junction'],counts['pendingJ']])
    assert not joins and set(verified)==live,(len(joins),len(verified),len(live))
    dump(cat/'design.json',verified)
    dump(cat/'comparisons.json',peers)
    dump(cat/'verdicts.json',totals)
    print(dict(totals),flush=True)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

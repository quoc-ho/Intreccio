"""Build a searchable manifest and reader payload from the audited, expanded sources.
Run validate.py for both endpoints before signing off the presentation.
"""
from tree import *
from meaning import *
import relations,flows
import csv
from fontTools.ttLib import TTFont
from hashlib import blake2s
def short(s):return blake2s(s.encode(),digest_size=6).hexdigest()
def collect(path):
    return {str(f.relative_to(path)):digest(f) for f in sorted(path.glob('*/*')) if f.suffix in ('.otf','.woff2')}
def encoded(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
def count_key(src):
    if src.startswith('Writing.json'):return 'italic.'+src.split('.')[-1].split('#')[-1]
    if src.startswith('Horns.json'):return 'mark.horn'
    if src.startswith('Design.json'):return 'principle.'+src.split('#')[-1].split('.')[0]
    if src.startswith('Serifs.json'):return 'serif.'+src.split('#')[1]+'.'+('.'.join(src.split('#')[-1].split('.')[2:]).rstrip('0123456789') or src.split('#')[-1])
    if src.startswith('Fragments'):return 'shared.'+src.split('#')[-1].split('.',1)[-1]
    return 'turn.'+src.split('#')[-1]
def feature(src,tag):
    if src.startswith('Writing.json'):return tag
    if src.startswith('Horns.json') or tag in ('outer bowl','stem and return'):return tag
    if src.startswith('Crossings.json'):return tag
    if src.startswith('Design.json'):return tag
    if src.startswith('Serifs.json'):return 'serif '+('ledge' if 'ledges' in src else 'bracket')
    if src.startswith('Fragments.json'):return 'shared curve sequence'
    if src.startswith('Turns.json'):return 'translated turn'
    return 'shared ending'
def span_path(z,a,b):
    if b==len(z)+1 and z[-1][-2:]!=z[0]:
        z=[*z,z[0]]
    return svg(([endpt(z[a-1])] if a else [])+z[a:b],False)
def endpt(z):return z[-2:]
def catalogue(before,after,old,new,cat,dst):
    cat.mkdir(exist_ok=True)
    F,P,T,R,L,K=new
    prior,orig=old[:2]
    assert F.keys()==prior.keys()
    filehash=[collect(d) for d in (before,after)]
    dump(cat/'hashes.json',dict(before=filehash[0],after=filehash[1]))
    hashes=[sha256(encoded(d).encode()).hexdigest() for d in filehash]
    header=dict(revision='Intreccio.review.3',before=hashes[0],after=hashes[1],faces=[])
    allnames=set();cpmap={};allcp=defaultdict(set);seen=defaultdict(set);sources=defaultdict(set)
    for name,c,s in spec():
        tf=TTFont(after/'otf'/(name+'.otf'))
        fn='otf/'+name+'.otf'
        header['faces'].append(dict(id=name,family='Math' if s=='Math' else 'Text',cut=c,style={'Math':'Regular','BoldItalic':'Bold Italic'}.get(s,s),before=filehash[0][fn],after=filehash[1][fn],upm=tf['head'].unitsPerEm))
        cpmap[name]=defaultdict(list)
        for cp,g in tf.getBestCmap().items():cpmap[name][g].append(cp);allcp[chr(cp)].add(g)
        allnames.update(F[name])
    canon={c:min(names,key=lambda n:(len(n),n)) for c,names in allcp.items()}
    from math_arrows import ACCENTS
    designs={};variants=defaultdict(set)
    for name,G in F.items():
        for g in G:
            m=decompose(g,cpmap[name][g])
            if L[name+'/'+g][0]=='horizontal MATH':
                accent=g.split('.')[0] in ACCENTS
                m.update(model='authored',group='horizontal MATH',kind='arrow accent' if accent else 'arrow',
                         description='Horizontal MATH construction at '+str(G[g][0])+' units',
                         continuation='Match both edges of each rail through the full connector interval.',
                         exception='Accents keep the dedicated mark profile. Relation shafts follow minus or equals.')
            if g=='.notdef':
                m['continuation']=('Inspect the white question mark and dot within the diamond.' if 'Math' in name
                    else 'Follow the four outside cuts around the rectangular counter of the fallback box.')
            designs[(name,g)]=m
            if m['kind'] in ('math alphabet','variant') and m['base'] in canon:variants[canon[m['base']]].add(g)
    forward=defaultdict(set);stats={}; groupdata=defaultdict(set);translated=defaultdict(list)
    for key,rows in P.items():
        translated[normal(rows)].append(key)
        for parent,_,_,_ in T[key]:forward[key].add(parent)
    known={}
    for f in ('Writing.json','Horns.json','Turns.json','Endings.json','Fragments.json','Serifs.json','Design.json')+tuple('Opticals/masters/'+x+'/brackets.json' for x in ['Caption','Subhead','Display']):
        for k,v in load(f).items():
            if f=='Serifs.json' or k=='profiles':
                for a,d in v.items():known[owner(owner(f,k),a)]=d
            elif k!='bindings':known[owner(f,k)]=v
    from crossings import recipes,frame_for
    recipes_data=recipes()
    for section,vals in recipes_data.items():
        for k,v in vals.items():
            if section=='placements':
                for g,a in v.items():known['Crossings.json#placements#'+k+'/'+g]=dict(form=a[0],left=a[1],bottom=a[2])
            else:known['Crossings.json#'+section+'#'+k]=v
    bindings=relations.register(forward,known,P)
    relations.register_fields(forward,T)
    # The same exposed stroke can appear under a mark, in a ligature
    # or inside a sign. Use its construction role across all those hosts.
    # Local interruptions (a hook, a neck, the st bridge) stay distinct.
    s_roles={tag for _,_,_,tag in relations.build('Intreccio-Regular/s')[0].spans}
    design={};lateral={}
    dump(cat/'profiles.json',known)
    dump(cat/'equal-contours.json',[keys for keys in translated.values() if len(keys)>1])
    measurement={r['source']:r for r in csv.DictReader(open(cat/'measurements/final.csv'))}
    IDs=set()
    junctions=defaultdict(list)
    with (cat/'junctions.csv').open() as input_file:
        for v in csv.DictReader(input_file):
            # Keep every proposal, including negative evidence and ambiguous flanks.
            junctions[v['instance']].append(v)
    anchors=defaultdict(list)
    with (cat/'anchors.csv').open() as input_file:
        for v in csv.DictReader(input_file):
            anchors[v['face']+'/'+v['glyph']].append([int(v[k]) if v[k] else None for k in ('lookup','subtable','component','category','x0','y0','x1','y1')])
    with (cat/'manifest.json').open('w') as manifest, dst.open('w') as app,(cat/'coverage.csv').open('w') as cov,(cat/'findings.csv').open('w') as report:
        w=csv.writer(cov);w.writerow('id gid encoded source_route contours semantic geometry visual changed verified'.split())
        fw=csv.writer(report);fw.writerow('finding instance source kind priority evidence decision'.split())
        manifest.write('{');app.write(encoded(header)[:-1]+',"rows":['); sep=''
        for name,c,s in spec():
            info={**canon,**{chr(cp):g for g,v in cpmap[name].items() for cp in v}}
            stat=Counter();faces=F[name];compare=defaultdict(set)
            for g in faces:
                m=designs[name,g];compare[m['group']].add(g)
            for gid,(g,(width,pieces)) in enumerate(faces.items()):
                rid=name+'/'+g;stat['rows']+=1
                native=L[rid][0]=='horizontal MATH'
                advanceSource=L[rid][1] if native else placements(name,g)[2][1]
                forward[rid].add(advanceSource)
                m=designs[name,g];root=m['base'];group=m['group']
                cps=cpmap[name][g];us=' '.join('U+%04X'%cp for cp in cps)
                stat['encoded' if cps else 'unencoded']+=1
                if not pieces:stat['blank']+=1
                if L[rid][0]=='inherited':stat['body_fallback']+=1
                groupdata[group].add(g)
                bw,oldparts=prior[name][g];before_paths=[translate(orig[k],x,y) for k,x,y in oldparts]
                after_paths=[translate(P[k],x,y) for k,x,y in pieces]
                bs=''.join(svg(z) for z in before_paths);newpath=''.join(svg(z) for z in after_paths)
                changed=after_paths!=before_paths or bw!=width or rid in anchors
                if changed:stat['changed']+=1
                built=g in recipes_data['placements'][name]
                if native:
                    base=g.partition('.')[0]
                    labels={i:(m['kind']+' boundary','') for i in range(len(after_paths))}
                    uses=[]
                    similar=[base] if base!=g and base in faces else []
                    if base in ACCENTS:
                        forward[rid].add('math_arrows.py#accent_end')
                        for part in load('IntreccioMath/master/construction.json')['horizGlyphAssembly'][base][0][::2]:
                            forward[rid].add(name+'/'+part[0])
                    else:
                        forward[rid].add('math_arrows.py#profiles')
                        if g not in ('uniE010','uniE011'):forward[rid].add('math_arrows.py#ends')
                        double=base.startswith('arrowdbl') or base in ('uni27F8','uni27F9','uni27FA','uniE011')
                        forward[rid].add(name+('/equal' if double else '/minus'))
                else:
                    labels,uses,similar=links(g,m,after_paths,info)
                if built:
                    m=dict(m,model='authored',evidence='Crossings.json construction and placement')
                    frame=frame_for(name,g)
                    if g.startswith('dollar'):
                        n=frame['bars']
                        m.update(kind='crossed S',group='currency',base='$',description='Currency S with '+str(n)+' continuous bar'+('s' if n>1 else ''),
                            continuation='Each exposed run lies on the same line through all three crossings. The upper and lower spine edges continue beneath the bars.',
                            exception='The regular lining and Math form have a single bar. The oldstyle, other styles and superior forms have two. The full italic uses pendant terminals.')
                        similar+=['dollar','dollaroldstyle','dollar.superior','S','S.superior']
                    elif g.startswith('numbersign'):
                        m.update(kind='two crossed pairs',description='Number sign with two level rules',continuation='Two parallel stems cross two level rules. The aperture is bounded by the same strokes.',exception='Rounded upright brackets and straight italic cuts.')
                        similar+=['numbersign','numbersign.superior']
                    elif 'stems' in frame:
                        m.update(kind='bracketed capital',description='Reduced capital with a common head and foot',continuation='The head and foot brackets enter each stem tangentially.',exception='Only H carries a bridge. The heads tuck in at the top.')
                        similar+=['H.sup','I.sup','H','I']
                    else:
                        m.update(kind='closed four',base='4',group='barred figure',description='Four with a through stem and diagonal',continuation='The inner edge above the crossbar continues into the tail. The eye is cut parallel to the diagonal.',exception='Oldstyle forms keep their descending stems. Math scripts share their size-specific profiles across cuts.')
                        similar+=['four','four.superior','four.denominator','four.inferior','four.s','four.ss','four.onum','u1D7D2']
                    labels={i:(k.rsplit('#',1)[1],'') for i,(k,x,y) in enumerate(pieces)}
                    uses=[]
                recipe=bindings.get(rid)
                has_s=recipe and ('s metrics' in recipe or recipe.get('s frame') or
                    recipe.get('s symbol') or recipe['method'] in ('hooked s','s ligature','s in symbol'))
                if recipe:
                    m=relations.describe(rid,recipe,m,labels,uses,similar)
                    if 's metrics' in recipe:
                        advanceSource=[advanceSource,'Family.json#profiles#'+recipe['s metrics']+'#growth']
                        if recipe.get('overhang reserve'):
                            advanceSource.append('Family.json#profiles#'+recipe['s metrics']+'#reserve')
                linksout=sorted(set(uses)-{g,''})
                useset={i for i in linksout if i in allnames}
                refs=[dict(logical=k,reason='Alphabet or size variant') for k in sorted(set(similar)|variants.get(g,set())) if k in allnames and k!=g]
                if root and root in GROUPS:
                    for char,(fam,_,_) in GROUPS.items():
                        if fam==group and char in info and info[char]!=g and info[char] not in useset:
                            refs.append(dict(logical=info[char],reason='Compare '+group))
                design[rid],lateral[rid]=relations.design_nodes(rid,useset,refs,faces,recipe)
                row=dict(id=rid,logical=g,name=g,unicode=us,face=name,b=bs,a=newpath if changed else None,bw=bw,aw=width,change=' + '.join(t for t,v in [('outline',after_paths!=before_paths),('advance',bw!=width),('anchors',rid in anchors)] if v) or 'unchanged',parts=[],uses=sorted(useset),similar=refs,findings=[])
                meta=dict(face=name,cut=c,style=s,gid=gid,unicode=us,design=m,designUses=sorted(useset),route=L[rid],advanceSource=advanceSource,advance=width,occurrences=[],changed=changed)
                if recipe and 's metrics' in recipe:
                    # Keep the original single-source field compatible.
                    meta['advanceInputs']=advanceSource
                    meta['advanceSource']=advanceSource[0]
                if rid in anchors:
                    row['layout']=meta['anchors']=anchors[rid]
                ids=Counter();seenrole=Counter()
                def occurrence(key,role,source,path,of,note,own=None,extra=None):
                    family=short(source+'|'+key)
                    ids[family]+=1;oid=rid+'@'+family+'-'+str(ids[family])
                    assert oid not in IDs;IDs.add(oid)
                    item=dict(id=oid,part=key,role=role,source=source,path=path,note=note)
                    if of and of!=g:item['of']=of
                    row['parts'].append(item)
                    record=dict(id=oid,part=key,role=role,source=source,parent=own or rid)
                    if extra:record.update(extra)
                    record.setdefault('evidence',note)
                    meta['occurrences'].append(record)
                    return oid
                # Assign repeated uses in visual order, independent of contour order.
                order=sorted(range(len(pieces)),key=lambda i:box(after_paths[i]))
                contour_ids={}
                for i in order:
                    src,x,y=pieces[i];z=after_paths[i];role,who=labels[i]
                    place,alias=R[name][g][i];sources[src].add(rid)
                    forward[rid].update([src,place])
                    if recipe:
                        fid='F-'+short(rid+place)
                        if fid not in row['findings']:
                            row['findings'].append(fid)
                            fw.writerow([fid,rid,src,m['kind'],'design' if changed else 'structural',place,m['continuation']])
                    elif built:
                        profile='Crossings.json#profiles#'+frame['profile']
                        forward[src].update([alias,place])
                        forward[place].add(alias)
                        forward[alias].add(profile)
                        forward[profile].add('crossings.py#'+('raised' if 'stems' in frame else 'dollar' if g.startswith('dollar') else 'number' if g.startswith('numbersign') else 'four'))
                        if 'stems' in frame:forward[alias].add('terminals.py#half')
                        fid='C-'+short(rid+profile)
                        if fid not in row['findings']:
                            row['findings'].append(fid)
                            fw.writerow([fid,rid,src,m['kind'],'design',profile,m['continuation']])
                    elif alias:forward[alias].add(src);forward[rid].add(alias)
                    assert src in measurement
                    evidence=measurement[src]
                    unit='form.'+(who or (root if root and len(root)==1 and root.isalnum() else g.split('.')[0] or g))
                    if role.startswith('enclosure'):unit='frame.'+role
                    if 'mark ·' in role:unit='mark.'+role.split(' · ')[1]
                    if role=='dot':unit='punctuation.dot'
                    if role=='counter boundary':unit+='.counter'
                    note=m['description']+' · '+m['kind']+' · '+str((x,y))+' · '+m['exception']
                    detail=dict(placement=place,via=alias,landmarks=src,at=[x,y],of=who,box=box(z),contour=i,commands=len(z))
                    if recipe:
                        part=relations.build(rid)[i]
                        detail['parents']=part.parents
                        if part.placement:
                            donor,master,affine,reverse=part.placement
                            detail.update(donor=donor,master=master,matrix=affine,reversed=reverse)
                            note+=' · '+(donor or master)+' · '+str(affine)+(' · reversed' if reverse else '')
                    else:
                        detail.update(master=src,matrix=(1,0,0,1,x,y),reversed=False)
                    cid=occurrence(unit,role,src,svg(z) if len(pieces)>1 else '',who,note,extra=detail)
                    contour_ids[i]=cid
                    if T[src]:row['parts'][-1]['users']=list(dict.fromkeys(t[0] for t in T[src]))
                    for parent,a,b,tag in T[src]:
                        key='bowl.outer' if tag=='outer bowl' else 'stem.return' if tag=='stem and return' else count_key(parent)
                        role2=feature(parent,tag)
                        if has_s and tag in s_roles:
                            key='stroke.upright lowercase s.'+tag
                            role2=tag
                        elif built or (recipe and not parent.startswith(('Horns.json','Design.json','Fragments.json','Turns.json','Endings.json','Opticals/','Serifs.json'))):
                            key='stroke.'+m['kind']+'.'+tag
                            role2=tag
                        occurrence(key,role2,parent,span_path(z,a,b),who,tag+' · '+src,cid,dict(commands=[a,b],anchor=z[a-1][-2:] if a else z[0],token=tag))
                        if parent.startswith('Design.json') and changed:
                            fid='D-'+short(rid+src+parent)
                            if fid not in row['findings']:
                                row['findings'].append(fid)
                                fw.writerow([fid,rid,src,role2,'design',parent,'new construction' if changed else 'reference geometry retained'])
                    if float(evidence['corner'])>172 or float(evidence['e6'])>125 or evidence['topology']!='simple':
                        fid='G-'+short(rid+src)
                        if fid not in row['findings']:
                            row['findings'].append(fid);stat['signals']+=1
                            fw.writerow([fid,rid,src,'acute reversal','inspect',f"corner {evidence['corner']} at {evidence['end2']}, excess {evidence['e6']} near {evidence['x6']},{evidence['y6']}",'open signal, see measurements'])
                    for label,indices,path,angles in flows.candidates(z,m,role,detail['box']):
                        # A visible subpath is evidence about the design, not
                        # an extra component or an independent build edge.
                        if len(indices)==1 and label.endswith(' curve'):continue
                        item='sweep.'+label+'.'+group
                        contour_note='Following the contour in command order. Turns at entry, inside (largest) and exit in degrees '+str(angles)+'.'
                        occurrence(item,label+' (inferred)',src,path,who,contour_note,cid,
                            dict(model='inferred',edges=indices,turns=angles))
                    for axis,command,d in line_edges(z):
                        occurrence('edge.'+axis+'.'+group,axis+' edge',src,d,who,'Visible runs ≥85 units · '+m['continuation'],cid,dict(edge=d,command=command))
                def run_ends(v):
                    return [(int(v['contour'+t]),int(v['cmd'+t])) for t in 'AB']
                def location(v):
                    return tuple(tuple(after_paths[i][j-1][-2:]) for i,j in run_ends(v))
                for v in sorted(junctions[rid],key=location):
                    endpoints=run_ends(v)
                    (i,a),(j,b)=endpoints
                    def segment(z,t):return svg([z[t-1][-2:],z[t%len(z)]],False)
                    path=segment(after_paths[i],a)+segment(after_paths[j],b)
                    desc=('Possible continuation · '+v['condition']+' · widths '+v['widthA']+' / '+v['widthB']+
                          ' · angle '+v['angle']+'° · lateral offset '+v['offset']+
                          ' · gap '+v['length']+' · Confirm the intervening stroke by eye. Second edge in '+pieces[j][0])
                    occurrence('junction.'+group,'paired runs (inferred)',pieces[i][0],path,'',desc,contour_ids[i],
                               dict(pairedWith=contour_ids[j],segments=endpoints,model='inferred',evidence=v))
                if not pieces:
                    occurrence('spacing.'+g,'advance only',L[rid][1],'','','No ink, advance '+str(width));forward[rid].add(L[rid][1])
                byid={o['id']:o for o in meta['occurrences']}
                for o in meta['occurrences']:
                    if o['parent'] in byid:
                        byid[o['parent']].setdefault('children',[]).append(o['id'])
                    else:meta.setdefault('children',[]).append(o['id'])
                meta['findings']=row['findings']
                w.writerow([rid,gid,us,L[rid][0],len(pieces),'authored' if built or recipe else 'inferred','measured','pending',int(changed),'see compiled-check.log'])
                manifest.write(sep+encoded(rid)+':'+encoded(meta)+'\n')
                app.write(sep+encoded(row)+'\n');sep=','
            stats[name]=stat;print(name,stat,flush=True)
        app.write(']}');manifest.write('}')
    dump(cat/'design.json',design)
    dump(cat/'comparisons.json',lateral)
    dump(cat/'dependencies.json',{k:sorted(v) for k,v in forward.items()})
    dump(cat/'source-only.json',sorted(K-set(P)-{s for s in forward if s in K}-{s for targets in forward.values() for s in targets}))
    dump(cat/'groups.json',{k:sorted(v) for k,v in groupdata.items()})
    dump(cat/'inventory.json',dict(faces=stats,distinct_names=len(allnames),instances=sum(x['rows'] for x in stats.values()),active_contours=len(P),translation_classes=len(translated),occurrences=len(IDs),builds=hashes))
    print(len(allnames),len(IDs))
if __name__=='__main__':
    before,after,pkl1,pkl2,dirout,app=map(Path,sys.argv[1:])
    catalogue(before,after,pickle.load(open(pkl1,'rb')),pickle.load(open(pkl2,'rb')),dirout,app)

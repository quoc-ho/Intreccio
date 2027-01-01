"""Reusable drawings in design units. Absolute coordinates, y upward.

The compiler and proof reader call the same construction functions. Every
generated boundary names the source drawings and the parameters it uses.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import math
from components import extent,matching
from design import q
from sources import load,placements,contour,style
import crossings

def inventory():
    return load('Family.json')

def key_for(rid):
    return 'Family.json#bindings#'+rid

def profile_for(key):
    return 'Family.json#profiles#'+key

@dataclass
class Part:
    rows:list
    role:str
    parents:tuple=()
    spans:tuple=()
    id:str=''
    placement:tuple=()


def placement(owner,source,dx=0,dy=0,sx=1,sy=1,reversed_path=False):
    # Relative to the whole, positioned donor or to its unplaced master
    # boundary if owner is empty. The affine order follows TransformPen.
    return owner,source,(sx,0,0,sy,dx,dy),bool(reversed_path)


def positioned(p,x,y,sx,sy,reverse=False):
    # For a fitted glyph, linked() has resolved the donor's own placement.
    owner,source,matrix,rev=p.placement
    assert matrix==(1,0,0,1,0,0) and not rev
    return placement(owner,source,x,y,sx,sy,reverse)


def translate(z,dx,dy):
    # An integral placement costs no precision, including when a second
    # construction takes an accent or a foot from an existing placement.
    if int(dx)==dx and int(dy)==dy:
        return [[v+(dy if i%2 else dx) for i,v in enumerate(r)] for r in z]
    return transform(z,dx,dy)

def transform(z,dx=0,dy=0,sx=1,sy=1,slant=0):
    return [[v for x,y in zip(r[::2],r[1::2]) for v in
             (q(x*sx+y*slant+dx),q(y*sy+dy))] for r in z]

def shift(part,dx=0,dy=0,role=None):
    link=part.placement
    if link:
        owner,source,(a,b,c,d,tx,ty),rev=link
        link=owner,source,(a,b,c,d,tx+dx,ty+dy),rev
    return Part(transform(part.rows,dx,dy),role or part.role,part.parents,part.spans,placement=link)

def bounds(z):
    from fontTools.pens.boundsPen import BoundsPen
    pen=BoundsPen(None)
    pen.moveTo(tuple(z[0]))
    for r in z[1:]:
        if len(r)==2:pen.lineTo(tuple(r))
        else:pen.curveTo(*zip(r[::2],r[1::2]))
    pen.closePath()
    return pen.bounds

def box(parts):
    a,b,c,d=zip(*(bounds(p.rows) for p in parts))
    return min(a),min(b),max(c),max(d)

def centered(frame,letter,sx=1,sy=1):
    """Origin relative to the actual extremal points of both drawings."""
    a,b,c,d=box(frame)
    l,u,r,t=box(letter)
    return (a+c-sx*(l+r))/2,(b+d-sy*(u+t))/2


@lru_cache(None)
def original(rid):
    name,g=rid.split('/',1)
    if g in crossings.recipes()['placements'][name]:
        paths,spans,_,plan=crossings.make(name,g)
        return [Part(rows,k.rsplit('#',1)[-1],(plan,'Crossings.json#placements#'+rid),tuple(spans[k]),k)
                for k,rows in paths.items()]
    result=[]
    for src,x,y,place,alias in placements(name,g)[1]:
        z,tags=contour(src)
        result.append(Part(translate(z,x,y),'authored contour',tuple(i for i in (src,place,alias) if i),tuple(tags),src,placement('',src,x,y)))
    return result

def linked(rid,role=None,dx=0,dy=0):
    return [Part(translate(p.rows,dx,dy),role or p.role,(rid,p.id),p.spans,placement=placement(rid,p.id,dx,dy)) for p in build(rid)]

def implementation(spec):
    if spec['method'] in ('upright s','accented s','s in symbol','hooked s','s ligature'):
        return 'upright_s.py#construct'
    if 'math_axis' in spec:return 'weight_axes.py#construct'
    if spec['method']=='lunate epsilon':return 'lunate.py#construct'
    if spec['method']=='capital eng':return 'cap_links.py#construct'
    if spec['method']=='indexed operator':return 'indexed_ops.py#construct'
    if spec['method']=='duration angle':return 'annuity.py#construct'
    if spec['method']=='italic eng':return 'italic_eng.py#construct'
    if spec['method']=='paired chevrons':return 'chevrons.py#construct'
    if spec['method']=='combining letter':return 'combining_letters.py#construct'
    if spec['method']=='digamma':return 'digamma.py#construct'
    if spec['method'] in ('joined f','Dutch IJ'):return 'ligatures.py#construct'
    if spec['method']=='raised stem':return 'italic_stems.py#raised'
    if spec['method']=='inclined stem':return 'inclination.py#construct'
    if spec['method']=='Th bar':return 'th.py#construct'
    if spec['method']=='shallow curve':return 'shallow.py#construct'
    if spec['method']=='raised i':return 'letters.py#raised_i'
    if spec['method']=='fitted ends':return 'letters.py#borrow_ends'
    if spec["method"]=="brace sweep":return "brace_rules.py#sweep"
    if spec["method"]=="brace connector":return "brace_rules.py#connector"
    if spec["method"]=="paired arrows":return "arrows.py#parallel_arrows"
    method=spec['method']
    f={'raised minim':'letters.py#raised_minim','t return':'t_return.py#construct','turned t':'t_return.py#placed',
       'through bar':'bars.py#rule','reduced':'terminals.py#retip','head':'letters.py#top_arm','AE':'letters.py#ae',
       'eng':'letters.py#eng','attachment':'attachments.py#attach','copy':'family.py#linked',
       'encoded superior':'family.py#linked',
       'marked':'family.py#compose','three':'figures.py#three','five':'figures.py#five',
       'seven':'figures.py#seven','payload':'figures.py#payload'}
    if method in f:return f[method]
    return 'motifs.py#'+(method if method in ('rings','star','operator','swash','crossed','fax') else 'compose_symbol')

def compose(rid,spec):
    if spec['method'] in ('upright s','accented s','s in symbol','hooked s','s ligature'):
        from upright_s import construct
        return construct(rid,spec)
    if 'math_axis' in spec:
        from weight_axes import construct
        return construct(rid,spec)
    if spec['method']=='lunate epsilon':
        from lunate import construct
        return construct(rid,spec)
    if spec['method']=='capital eng':
        from cap_links import construct
        return construct(rid,spec)
    if spec['method']=='indexed operator':
        from indexed_ops import construct
        return construct(rid,spec)
    if spec['method']=='duration angle':
        from annuity import construct
        return construct(rid,spec)
    if spec['method']=='italic eng':
        from italic_eng import construct
        return construct(rid,spec)
    if spec['method']=='paired chevrons':
        from chevrons import construct
        return construct(rid,spec)
    if spec['method']=='combining letter':
        from combining_letters import construct
        return construct(rid,spec)
    if spec['method']=='digamma':
        from digamma import construct
        return construct(rid,spec)
    if spec['method'] in ('joined f','Dutch IJ'):
        from ligatures import construct
        return construct(rid,spec)
    if spec.get('incline') or spec['method']=='raised stem':
        from italic_stems import raised, native
        return raised(native(rid,spec),spec['profile'])
    if spec['method']=='inclined stem':
        from inclination import construct
        return construct(rid,spec)
    if spec['method']=='Th bar':
        from th import construct
        return construct(rid,spec)
    if spec['method']=='shallow curve':
        from shallow import construct
        return construct(rid,spec)
    if spec['method']=='raised i':
        from letters import raised_i
        return raised_i(rid,spec)
    if spec['method']=='fitted ends':
        from letters import borrow_ends
        return borrow_ends(rid,spec)
    if spec["method"]=="brace sweep":
        from brace_rules import sweep
        return sweep(rid,spec)
    if spec["method"]=="brace connector":
        from brace_rules import connector
        return connector(rid,spec)
    if spec["method"]=="paired arrows":
        from arrows import parallel_arrows
        return parallel_arrows(rid,spec)
    method=spec['method']
    if method=='raised minim':
        from letters import raised_minim
        return raised_minim(rid,spec)
    if method in ('t return','turned t'):
        import t_return
        return t_return.construct(rid,spec) if method=='t return' else t_return.placed(spec)
    if method=='through bar':
        from bars import rule
        return rule(rid,spec)
    if method=='encoded superior':
        return linked(spec['base'],'raised figure')
    if method=='copy':
        return linked(spec['base'],spec.get('role'),*spec.get('offset',(0,0)))
    if method=='marked':
        # The base can have multiple counters. Marks are identified above
        # its cap or x-height and placed in their original anchor frame.
        base=linked(spec['base'],'base letter',*spec.get('offset',(0,0)))
        below='below' in spec
        if 'tone' in spec:
            # The horn replaces the outer head only. Set the tone on the
            # same axis, at the same height, as on the ordinary U.
            donor=linked(spec['tone'],'upper tone')
            tone,=[p for p in donor if bounds(p.rows)[1]>spec['above']]
            if spec.get('match_base'):
                # Text and Math position the same stem pair at distinct
                # sidebearings. Recover the translation from the live base.
                donor_base=[p for p in donor if p is not tone]
                dx=box(base)[0]-box(donor_base)[0]
                if [p.rows for p in base]!=[transform(p.rows,dx) for p in donor_base]:
                    raise ValueError('Mismatched tone bases '+rid)
                tone=shift(tone,dx)
            return base+[tone]
        mark=[p for p in original(rid) if
              (bounds(p.rows)[3]<spec['below'] if below else bounds(p.rows)[1]>spec['above'])]
        if not mark:raise ValueError('Missing mark '+rid)
        return base+[shift(p,role='lower mark' if below else 'upper mark') for p in mark]
    if method in ('reduced','head','eng','AE'):
        from letters import compose_letter
        return compose_letter(rid,spec)
    if method=='attachment':
        from attachments import attach
        return attach(rid,spec)
    if method in ('three','five','seven','payload'):
        from figures import compose_figure
        return compose_figure(rid,spec)
    from motifs import compose_symbol
    return compose_symbol(rid,spec)

@lru_cache(None)
def build(rid):
    spec=inventory()['bindings'].get(rid)
    if not spec:return original(rid)
    parts=compose(rid,spec)
    if not parts:raise ValueError('No contours for '+rid)
    seen={}
    base=key_for(rid)
    out=[]
    for p in parts:
        seen[p.role]=n=seen.get(p.role,0)+1
        src=base+'#'+p.role+'.'+str(n)
        # Whole placements must not lose the precision of the living donor.
        if spec['method'] in ('encoded superior','italic eng','combining letter','copy','marked','joined f','Dutch IJ'):
            rows=p.rows
        else:
            rows=[[q(v) for v in r] for r in p.rows]
        parents=tuple(dict.fromkeys((*p.parents,base,implementation(spec))))
        # Include an implicit close in the addressable edge sequence.
        limit=len(rows)+int(rows[-1][-2:]!=rows[0])
        for parent,a,b,role in p.spans:
            if not 0<=a<b<=limit:raise ValueError((rid,role,a,b,len(rows)))
        out.append(Part(rows,p.role,parents,p.spans,src,p.placement))
    return out

def apply(face,glyphs,paths,hints):
    from penwork import register
    register(face,glyphs,paths,hints)
    for rid in inventory()['bindings']:
        if not rid.startswith(face+'/'):continue
        name,g=rid.split('/',1)
        width,lsb,before=glyphs[g]
        old=[[[v+(x if i%2==0 else y) for i,v in enumerate(r)] for op,r in paths[k]]
             for k,x,y in before]
        result=build(rid)
        for p in result:
            paths[p.id]=[('M' if not i else 'L' if len(r)==2 else 'C',r)
                         for i,r in enumerate(p.rows)]
        pieces=[(p.id,0,0) for p in result]
        if inventory()['bindings'][rid]['method'] in ('combining letter','duration angle'):
            if inventory()['bindings'][rid]['method']=='duration angle':
                from annuity import hints as duration_hints
                hints[g]=duration_hints(result[0])
            if before or width:
                raise ValueError('Expected an empty zero-width mark slot')
            glyphs[g]=(0,extent(paths,pieces)[0],pieces)
            continue
        if inventory()['bindings'][rid]['method']=='encoded superior':
            glyphs[g]=(width,lsb,pieces)
            continue
        spec=inventory()['bindings'][rid]
        if spec['method']=='capital eng' or spec.get('inherit_stem_hints'):
            from cap_links import hints as inherited
            hints[g]=inherited(face,g,result,hints)
            glyphs[g]=(width,extent(paths,pieces)[0],pieces)
            continue
        if 's metrics' in spec or spec.get('s frame') or spec.get('s symbol') or spec['method'] in ('s in symbol','hooked s','s ligature'):
            from upright_s import stems,advance_delta
            hints[g]=stems(rid,spec,result,hints[g])
            delta=advance_delta(spec)
            glyphs[g]=(width+delta,extent(paths,pieces)[0],pieces)
            continue
        if old!=[p.rows for p in result]:
            lsb,ys,xs=extent(paths,pieces)
            if not old and g=='.notdef':
                # The original upright bold missing character had no ink.
                # Fit both opposing stems to the placed inner rectangle.
                l,b,r,t=bounds(result[0].rows)
                x,y,u,v=bounds(result[1].rows)
                assert l<x<u<r and b<y<v<t
                hints[g]=dict(commands=sum(len(p.rows) for p in result),
                              h=[[b,y-b],[v,t-v]],v=[[l,x-l],[u,r-u]])
            spec=inventory()['bindings'][rid]
            if 'math_axis' in spec or spec.get('inherit_math_axis'):
                from weight_axes import hints as incline_math
                hints[g]=incline_math(rid,spec,old,result,hints[g])
                glyphs[g]=(width,lsb,pieces)
                continue
            if 'symbol_hints' in spec:
                from sign_hints import fit
                hints[g]=fit(spec['symbol_hints'],result)
                glyphs[g]=(width,lsb,pieces)
                continue
            if spec.get('retain turns'):
                from t_return import raised_hints
                hints[g]=raised_hints(old,result,hints[g])
                glyphs[g]=(width,lsb,pieces)
                continue
            if spec['method']=='italic eng':
                from italic_eng import hints as eng_hints
                hints[g]=eng_hints(result)
                glyphs[g]=(width,lsb,pieces)
                continue
            if spec['method']=='lunate epsilon':
                from lunate import hints as lunate_hints
                hints[g]=lunate_hints(result)
                glyphs[g]=(width,lsb,pieces)
                continue
            if spec['method']=='digamma':
                from digamma import hints as greek_hints
                hints[g]=greek_hints(spec,result,hints[g],hints)
                glyphs[g]=(width,lsb,pieces)
                continue
            from inclination import retain as incline_hints
            moved=incline_hints(rid,spec,old,result,hints[g])
            if moved is not None:
                hints[g]=moved
                glyphs[g]=(width,lsb,pieces)
                continue
            if spec['method'] in ('joined f','Dutch IJ'):
                from ligatures import keep
                hints[g]=keep(old,result,hints[g])
                glyphs[g]=(width,lsb,pieces)
                continue
            if spec['method']=='Th bar':
                from th import remap
                hints[g]=remap(hints[g],old[0])
                glyphs[g]=(width,lsb,pieces)
                continue
            if spec['method']=='shallow curve':
                from shallow import retain
                hints[g]=retain(hints[g],old,result)
                glyphs[g]=(width,lsb,pieces)
                continue
            if spec['method']=='brace sweep':
                from brace_rules import remap
                hints[g]=remap(hints[g],old[0],result[0].rows)
                glyphs[g]=(width,lsb,pieces)
                continue
            if spec['method']=='brace connector':
                from brace_rules import stem
                hints[g]=dict(hints[g],h=[stem(spec)])
            prev=hints[g]
            if 'bowl' in spec:
                from letters import eye_stem
                prev=eye_stem(old,result,prev)
                hints[g]=prev
            if 'tone' in spec:
                from horns import tone_stems
                prev=tone_stems(old,result,prev,spec['above'])
                hints[g]=prev
            # Do not retain masks or flex indices across a topology change.
            if spec.get('incline') or spec['method']=='raised stem':
                from italic_stems import keep_hints
                hints[g]=keep_hints(rid,spec,old,result,prev)
                glyphs[g]=(width,lsb,pieces)
                continue
            h,v=matching(prev['h'],ys),matching(prev['v'],xs)
            if spec['method']=='fitted ends' and g=='thorn.sc':
                from letters import small_thorn_stems
                part,=result
                h=small_thorn_stems(part.rows)
            if ('commands' not in prev or [list(map(len,z)) for z in old]!=[list(map(len,p.rows)) for p in result] or
                h!=prev['h'] or v!=prev['v']):
                hints[g]=dict(commands=sum(len(p.rows) for p in result),h=h,v=v)
        if any(p.role=='fitted upper counter' for p in result):
            from counter_band import stems
            hints[g]=stems(hints[g],result)
        glyphs[g]=(width,lsb,pieces)
    from encoded_superiors import metrics
    metrics(face, glyphs, hints)
    from figures import tabular_hints
    tabular_hints(face, glyphs, hints)
    from combining_letters import hints_for
    hints_for(face, hints)

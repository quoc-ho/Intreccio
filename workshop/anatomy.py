"""Additional independent tests on occupied space and stroke roles."""
from math import hypot,sqrt,degrees,atan2
import re,unicodedata as ud
from collections import Counter

def cancellation(paths):
    # Look on both sides of the rising diagonal. Cluster exposed flanks
    # by inclination and intercept. The opposite flank runs backwards.
    edges=[]
    for i,z in enumerate(paths):
        for j,(a,b) in enumerate(zip(z,z[1:]+z[:1]),1):
            dx=b[-2]-a[-2];dy=b[-1]-a[-1]
            if dy and .13<dx/dy<1.16 and abs(dy)>15:
                if len(b)==6 and max(abs((b[n]-a[-2])-(b[n+1]-a[-1])*dx/dy) for n in (0,2))>2:continue
                edges.append((i,j,a[-2],a[-1],dx/dy,dy))
    for i,j,x,y,s,h in sorted(edges,key=lambda e:-abs(e[5])):
        matches=[]
        for k,l,a,b,t,d in edges:
            if abs(t-s)>.042:continue
            offset=abs(a-x-(b-y)*s)/sqrt(1+s*s)
            if (offset<=7 and d*h>0) or (9<offset<110 and d*h<0):
                matches.append((k,l,d))
        if min(sum(abs(v) for _,_,v in matches if v*side>0) for side in (1,-1))>95:
            return matches
    return []

def validate_sweep(o,parent,z,arcs):
    label=o['role'].removesuffix(' (inferred)')
    idx=o['edges'];pts=[];angles=[]
    for i in idx:
        b=arcs[i];pts.append(b[0])
        for u in (.125,.375,.625,.875):
            t=1-u
            if len(b)==4:
                a,c,d,f=b
                du=(c-a)*t*t+2*(d-c)*u*t+(f-d)*u*u
                pts.append(a*t**3+3*c*u*t*t+3*d*u*u*t+f*u**3)
            else:du=b[1]-b[0]
            if abs(du)>1e-6:angles.append(atan2(du.imag,du.real))
        pts.append(b[-1])
    if not angles:return ''
    turns=[(degrees(v-u)+180)%360-180 for u,v in zip(angles,angles[1:])]
    rotation=abs(sum(turns))
    tangents=[degrees(a)%180 for a in angles]
    horiz=any(min(a,180-a)<18 for a in tangents);vert=any(abs(a-90)<19 for a in tangents)
    x0,y0,x1,y1=parent['box'];w=x1-x0;h=y1-y0
    if not w or not h:return ''
    x=max(p.real for p in pts)-min(p.real for p in pts)
    top=max(p.imag for p in pts);base=min(p.imag for p in pts)
    y=top-base
    role=parent['role']
    if role.startswith(('upper mark','lower mark','mark','enclosure','dot')) and label!='dot boundary':return ''
    if label=='dot boundary' and x>.6*w and y>.6*h and rotation>245 and horiz and vert:
        return 'Closed dot with opposed poles and a complete turn'
    if 'shoulder' in label and top>y0+.71*h and x>.18*w and horiz and vert and rotation>=85 and y>.23*h:
        return 'Turn between the rising stem, top tangent and falling flank'
    if 'shoulder' in label and x>.18*w and y>.13*h and top>y0+.48*h and horiz:
        # h has an ascender. Its inner shoulder can sit far below the
        # top of the box. Check the crest against BOTH actual endpoints.
        if top-max(pts[0].imag,pts[-1].imag)>.055*h and abs(pts[-1].real-pts[0].real)>.15*w and rotation>=63:
            slopes=[p.imag-q.imag for p,q in zip(pts[1:],pts)]
            if max(slopes)>1 and min(slopes)<-1:
                return 'Arch rises and falls between separated landings. The crest is above both ends.'
    if label in ('lower return','descending turn') and base<y0+.17*h and horiz and vert and x>.27*w and rotation>=89:
        return 'Lower reversal with a horizontal landing and upright flank'
    if label=='spine and return' and y>.52*h and min(turns,default=0)<-1 and max(turns,default=0)>1 and horiz and vert:
        return 'Both directions of curvature in the main S stroke'
    if label in ('open bowl sweep','bowl sweep','upper lobe sweep','lower lobe sweep') and rotation>115 and x>.30*w and y>.30*h and horiz and vert:
        if label=='upper lobe sweep' and base<y0+.3*h:return ''
        if label=='lower lobe sweep' and top>y0+.7*h:return ''
        return 'Broad sweep through a pole and adjoining flank'
    return ''

def component_rule(g,kind,target,canonical,seq,contours,original,paths,method,spec):
    t=target.split('/')[1];stem=g.split('.')[0]
    # Individually reviewed exceptions retained as sign-specific rules. All
    # candidate rows also carry the exact instance and index of the part.
    if stem=='copyleft' and t=='C':
        return 'confirmed','A reflected C sits inside the ring. The letter is independently fitted.',[i for i,r in contours.items() if r['role'].startswith('enclosed')]
    if stem=='mu' and t=='uni03BC':
        return 'intentionally independent','The micro prefix has a mu-like shaft and tail. It is a complete sign, not a Greek letter inside it.',[]
    if stem in ('u1D461','u1D495') and t=='t':
        return 'intentionally independent','A complete mathematical alphabet variant. Compare the exit and bar with the italic t.',[]
    if stem in ('uni211E','prescription') and t=='R':
        return 'confirmed','The R bowl and leg remain identifiable above the oblique prescription stroke.',[]
    if stem=='uni20B2' and t=='G':return 'confirmed','Capital G with an upright through stroke.',[]
    if stem=='uni20A7' and t in ('P','t','s'):
        order=sorted(contours,key=lambda j:sum(contours[j]['box'][::2]))
        slots={'P':order[:-2],'t':order[-2:-1],'s':order[-1:]}
        return 'confirmed','Fitted P, t and s of the peseta sign in visual reading order.',slots[t]
    if stem=='uni1E9A' and t in ('a','uni02BE'):
        top=max(contours,key=lambda j:contours[j]['box'][1])
        return 'confirmed','The right half ring sits above the complete a.',[top] if t=='uni02BE' else [i for i in contours if i!=top]
    if (stem,t) in (('exclamdbl','exclam'),('twodotenleader','period'),('uni2047','question')):
        return 'confirmed','Two side-by-side punctuation marks. Both have their own local spacing.',list(contours)
    if stem in ('uni1E08','uni1E09','uni1E1C','uni1E1D') and t in ('uni0301','brevecmb','uni0306'):
        return 'confirmed','A discrete acute or breve above the cedilla-bearing base.',[max(contours,key=lambda i:contours[i]['box'][1])]
    if method=='copy' and target!=spec.get('base') and target not in canonical:
        return 'intentionally independent','Inherited through the complete copy. See the placed donor for internal construction.',[]
    if g.startswith('uni20E7.'):
        return 'intentionally independent','The width variant reuses the combining sign design. It contains no additional letter.',[]
    if t.endswith(('.ss','.denominator','.numerator','.sc','.onum')) and kind in ('fraction','indexed radical','fitted letters','enclosed letter'):
        return 'confirmed','A reduced member belongs to the named index, fraction or optical label.',[]
    if target not in canonical:return None
    char=seq[canonical.index(target)]
    if char=='\u0327' and seq[0] in 'GgKkLlNnRr':
        return 'rejected','Canonical cedilla. The actual accent is a separate comma form, reversed above a lowercase g.',[]
    if char in ('\u0327','\u0328') and kind in ('attached mark','detached mark'):
        return 'confirmed','An inherited below-mark recipe includes the fitted hook.',[]
    if char=='\u0323' and seq[0]=='y':
        ids=[i for i,t in contours.items() if t['box'][3]-t['box'][1]<170 and t['box'][3]<120]
        if len(ids)==1:return 'confirmed','The dot sits beside the descender, below the letter body.',ids
    if stem in ('uni0385','dieresistonos') and len(contours)==3:
        ids=sorted(contours,key=lambda i:sum(contours[i]['box'][::2]))
        if char=='\u0301':return 'confirmed','Central tonos between the two dots.',ids[1:2]
        if char=='\u0308':return 'confirmed','The two outside dots are one diaeresis.',ids[::2]
    if char=='\u0338':
        matches=cancellation(paths)
        if matches:return 'confirmed','Rising cancellation stroke with opposite ink flanks across the sign.',sorted({k for k,_,_ in matches})
    if kind=='compatibility sequence':
        groups={
           'Ldot':'L with middle dot','ldot':'l with middle dot','napostrophe':'Raised apostrophe and n',
           'centigrade':'Degree ring and C','fahrenheit':'Degree ring and F','uni2103':'Degree ring and C','uni2109':'Degree ring and F',
           'uni2100':'Raised a, dividing slash, lowered c','uni2101':'Raised a, dividing slash, lowered s',
           'uni2104':'Interlocked C and L','uni2105':'Raised c, dividing slash, lowered o','uni2106':'Raised c, dividing slash, lowered u',
           'uni2114':'Conjoined l and b with a common bar','uni214A':'Superimposed L and P','uni214D':'Raised A, dividing slash, lowered S',
           'uni2A74':'Two colons and a double rule','uni2A75':'Two pairs of rules','uni2A76':'Three pairs of rules'}
        if stem in groups:
            return 'confirmed',groups[stem]+'. A visual member may have local proportions.',[]
        if stem in ('uni222C','uni222D','uni2A0C') and len(contours)>=2:
            return 'confirmed','Repeated integral, using the local display or alternate terminal.',list(contours)
        if stem in ('uni222F','uni2230'):
            return 'intentionally independent','One common circuit crosses all integrals. Separate contour integral signs would repeat the circuit.',[]
    return None

def contour_rule(rid,m,t,full,terms,contours):
    role=t['role'];face,g=rid.split('/')
    x,y,X,Y=t['box'];w=X-x;h=Y-y;i=t['contour']
    if role in ('vertical stroke','horizontal stroke'):
        # Verify actual occupancy, not just the originally inferred aspect.
        primary,minor=(h,w) if role[0]=='v' else (w,h)
        if primary and minor and primary/minor>3.4:
            area=abs(full.area)
            if area>.60*w*h:return 'confirmed','Elongated filled stroke with area over 60 percent of its box'
            if area<.2*w*h:return 'rejected','Sparse compound contour. Aspect ratio alone gave a misleading stroke.'
    if role=='border dash' and g.startswith('u1F1') and len(contours)>=16 and max(w,h)<135:
        return 'confirmed','Short element in the periodic regional indicator frame'
    if role=='dot' and min(w,h)>0 and max(w,h)/min(w,h)<1.46 and .5<abs(full.area)/(w*h)<.96:
        return 'confirmed','Compact solid dot with a rounded perimeter'
    if role.startswith(('base ','upper mark','lower mark')) or t.get('of'):
        exact=[key for key,v in terms.items() if v[0]=='confirmed' and str(i) in v[2].split(',')]
        if exact:
            return 'confirmed','Placed shape or located member '+exact[0]
        if t.get('of') and terms.get(face+'/'+t['of'],[None])[0]=='rejected':
            return 'rejected','Functional label conflicts with the selected constituent'
    if role.startswith('joined ') and len(contours)==1 and len(m['design']['sequence'])>=2:
        return 'confirmed','Single outline carries the complete sequence. Internal limits remain inferred.'
    if role in ('degree ring','letter C','letter F') and g in ('uni2103','uni2109','centigrade','fahrenheit'):
        return 'confirmed','Located ring and letter in the temperature sign'
    return None

def fitted_role(g,o,z):
    """A tall bracket or a broad tilde is not a single straight rule.

    A Unicode name narrows the construction. Confirm the correct direction
    and require the contour to span the two ends before naming that part.
    """
    old=o['role']
    if old not in ('vertical stroke','horizontal stroke'):return None
    tall=old.startswith('vertical');base=g.split('.')[0]
    x,y,X,Y=o['box'];w=X-x;h=Y-y
    u,v=(h,w) if tall else (w,h)
    if not v or u<3.2*v:return None
    # Work in the principal direction. Sample the actual Beziers at
    # interior points to distinguish a rule, a bent arm and a wave.
    ar=[]
    for a,b in zip(z,z[1:]+z[:1]):
        for j in range(5 if len(b)==6 else 1):
            t=j*.2;r=1-t
            p=[a[k-2] for k in range(2)]
            if len(b)==6:p=[p[k]*r**3+3*b[k]*r*r*t+3*b[k+2]*r*t*t+b[k+4]*t**3 for k in (0,1)]
            ar.append((p[1]-y,p[0]-x) if tall else (p[0]-x,p[1]-y))
    if not ar or min(a for a,b in ar)>.06*u or max(a for a,b in ar)<.94*u:return None
    if re.fullmatch(r'uni[0-9A-F]{4}|u[0-9A-F]{5}',base):
        name=ud.name(chr(int(base.replace('uni','').removeprefix('u'),16)),'')
    else:name=base.upper()
    if tall and any(k in name for k in ('BRACKET','PAREN','BRACE','ANGLELEFT','ANGLERIGHT','CEILING','FLOOR','TORTOISE SHELL','FENCE')):
        if not any(.34*u<a<.66*u for a,b in ar) and not any(abs(p[-1]-q[-1])>.42*u for p,q in zip(z,z[1:]+z[:1])):return None
        return 'vertical delimiter · '+name.lower(),'The complete delimiter or assembly member spans both vertical limits. Its returns belong to this contour.'
    if not tall and any(k in name for k in ('BRACKET','PARENTHESIS','CURLY','SHELL','BRACE')):
        return 'horizontal delimiter · '+name.lower(),'The horizontal delimiter or assembly member includes its turns. Both horizontal limits occur on this boundary.'
    if 'HARPOON' in name or 'ARROW' in name:
        return ('vertical' if tall else 'horizontal')+' part · '+name.lower(),'The long element spans the two extremes of the arrow or harpoon component. The identification covers this contour only.'
    if not tall and base in ('Xi','uni039E','u1D6B5','u1D6EF','u1D729'):
        return 'Xi bar','Long, detached horizontal component of the Greek capital. Finials are included.'
    if not tall and ('TILDE' in name or 'EQUAL' in name or 'SIMILAR' in name or 'ASYMPTOTICALLY' in name or 'APPROX' in name or 'CONGRUENT' in name):
        # Opposite lateral excursions of the centreline establish a wave,
        # independently of the name or the other strokes of this sign.
        bands=[]
        for j in (1,3,5,7,9):
            a=j*u/10
            vals=[s+(t-s)*(a-r)/(q-r) for (r,s),(q,t) in zip(ar,ar[1:]+ar[:1]) if min(r,q)<=a<max(r,q)]
            if len(vals)!=2:break
            bands.append(sum(vals)/2)
        if len(bands)==5 and (bands[1]-bands[0])*(bands[3]-bands[4])<0 and abs(bands[1]-bands[3])>.18*v:
            return 'wave · '+name.lower(),'Two opposed changes in the measured centreline of this horizontal band.'
    return None

def recover_roles(rid,m,paths,contours,terms):
    """Map altered outline labels in the original catalogue to real components.

    Keep each proposed name for audit. A role is attached only to an existing
    contour. Integrated marks are recorded as part of the same outline.
    """
    f,g=rid.split('/');seq=m['design']['sequence'];stem=g.split('.')[0]
    result={}
    def setrole(i,label,why):
        result[i]=label,why
    if not paths:return result
    if stem in ('uni0385','dieresistonos') and len(paths)==3:
        order=sorted(contours,key=lambda i:sum(contours[i]['box'][::2]))
        for i,title in zip(order,('left diaeresis dot','central tonos','right diaeresis dot')):
            setrole(i,title,'Two separated dots flank the oblique tonos.')
        return result
    for i,t in contours.items():
        role=fitted_role(g,t,paths[i])
        if role:setrole(i,*role)
    if g in ('j.sup','semicolon.superior') and len(contours)==2:
        lo,hi=sorted(contours,key=lambda i:contours[i]['box'][1])
        if contours[lo]['box'][3]<contours[hi]['box'][1]:
            setrole(hi,'upper dot','Separate upper mark above its companion with an open interval.')
            if g=='semicolon.superior':
                setrole(lo,'lower comma','The descending part of the reduced semicolon is below the separated dot.')
    if g in ('uni01A1.sc','uni01B0.sc'):
        base=('o' if g=='uni01A1.sc' else 'u')+'.sc'
        if all(terms.get(f+'/'+q,[None])[0]=='confirmed' for q in (base,'uni031B')):
            for i,t in contours.items():
                if t.get('of')==base[0]:
                    box=t['box']
                    outer=not any(k!=i and s['box'][0]<box[0]<box[2]<s['box'][2] and s['box'][1]<box[1]<box[3]<s['box'][3] for k,s in contours.items())
                    setrole(i,'horned '+base+(' outer boundary' if outer else ' counter'),'Small-cap base and horn are integrated. Local placement lies in the horned drawing.')
        return result
    if not seq:return result
    if any(ud.category(c).startswith('M') for c in seq[1:]):
        if seq[0] in 'GgKkLlNnRr' and '\u0327' in seq and len(contours)>1:
            top=seq[0]=='g' and not g.endswith('.sc')
            candidates=[i for i,z in contours.items() if z['box'][3]-z['box'][1]<300 and
                        (z['box'][1]>350 if top else z['box'][3]<30)]
            if len(candidates)==1:
                i,=candidates
                setrole(i,'turned comma above' if top else 'comma below','A detached comma shape replaces the canonical cedilla.')
        for k,v in terms.items():
            if v[0]!='confirmed' or not v[2]:continue
            for j in map(int,v[2].split(',')):
                if j in result:continue
                old=contours[j];target=k.split('/')[1]
                if target in ('dotlessi','dotlessj','uni0237','uni0131'):
                    setrole(j,'base '+target,'The upper accent replaces the dot. The complete dotless form is present.')
                elif target.endswith('.sc') and old.get('of')!=target:
                    setrole(j,'small-cap base '+target,'Use the reduced variant including its counters.')
                elif target in ('uni01A0','uni01A1','uni01AF','uni01B0','Ohorn','Uhorn','ohorn','uhorn') and old.get('of')!=target:
                    setrole(j,'horned base '+target,'The U or O and its horn form one intermediate base.')
                elif target in ('uni0323','dotbelowcmb'):
                    setrole(j,'lower dot','Compact detached ink below the baseline. A descending stem can extend lower.')
                elif target in ('uni0338','uni031B'):
                    setrole(j,'crossed sign' if target=='uni0338' else 'horned body','Integrated mark. The base and mark share a boundary.')
                elif old['role'].startswith(('lower mark','upper mark')) and target!=old.get('of') and not target.startswith('uni03'):
                    setrole(j,'base '+target,'The complete translated base includes this contour.')
        if g=='aringacute.sc' and len(contours)==5:
            # Identify the ring between a complete small A and the acute.
            base=terms.get(f+'/a.sc')
            if base and base[0]=='confirmed' and base[2]:
                ids=set(map(int,base[2].split(',')))
                accents=sorted(set(contours)-ids,key=lambda i:contours[i]['box'][1])
                if len(accents)==3:
                    a,b,c=accents
                    x,y,X,Y=contours[a]['box'];u,v,U,V=contours[b]['box']
                    if x<u<U<X and y<v<V<Y and Y<contours[c]['box'][1]:
                        setrole(a,'ring above · outside','The outer loop lies between the placed small capital and acute.')
                        setrole(b,'ring above · counter','The nested contour lies inside the lower of the two marks.')
                        setrole(c,'acute above ring','Detached uppermost stroke.')
                        return result
        if '\u030a' in seq and len(contours)>2:
            markids=[i for i,r in contours.items() if r['box'][1]>max(v['box'][3] for v in contours.values())*.66]
            if len(markids)==2:
                for j,i in enumerate(sorted(markids,key=lambda j:contours[j]['box'][1])):
                    setrole(i,'ring above'+(' counter' if j else ' outer edge'),'Both upper contours belong to the ring. The inner contour bounds the opening.')
    if g in ('uni2100','uni2101','uni2105','uni2106','uni214D') and len(contours)>=3:
        slash=max(contours,key=lambda i:contours[i]['box'][3]-contours[i]['box'][1])
        x,y,X,Y=contours[slash]['box']
        for i,t in contours.items():
            role='dividing slash' if i==slash else 'raised '+seq[0] if sum(t['box'][1::2])>y+Y else 'lowered '+seq[-1]
            setrole(i,role,'The two letter slots lie on opposite sides of the full slash.')
    return result

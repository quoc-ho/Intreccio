"""Describe functional relationships independently of the build graph."""
import re,unicodedata as ud
from collections import defaultdict,Counter
from math import hypot
from tree import svg,translate
from fontTools.agl import toUnicode
from lexicon import technical,profile,SPECIAL,SYMBOLS,BARS,secondary,CODES,READINGS
from signs import reading
def family(chars,kind,join,exception):
    return {g:(kind,join,exception) for g in chars}
GROUPS={
**family('vwy','forked diagonal','Follow the fine return upward to the right. Inspect the white wedge at the vertex.','In upright y the return continues below the fork. Italic v and w use a curved exit and italic y has its own tail.'),
**family('VWY','diagonal capital','Pair each straight flank with its opposed edge through the vertex.','W has internal returns and Y resolves into a stem. Preserve the width of each wedge.'),
**family('xX×','crossing','Continue both diagonals behind the central crossing. Compare normal widths on unobscured runs.','The italic can carry a curved arm. Times has no serifs.'),
**family('hmrnu','arched minuscule','Follow the inside shoulder into the stem and compare the adjoining counter.','The second arch of m is narrower. Italic shoulders turn further forward.'),
**family('oO0Οο','round','Pair outer sweep with the counter and compare the four poles.','Retain stress, overshoot and the different proportion of zero.'),
**family('cCeG','open bowl','The inner and outer arcs terminate across the aperture.','Keep the eye of e and the spur of G independent.'),
**family('BPDR','bowl and stem','Follow the outside crown into the stem. Pair the inner return with the upper sweep.','B branches into a second lobe. The open return of P and the leg of R require separate joins.'),
**family('EFLTHI','stem and arm','Compare head, foot and the junction of stem and arm.','Adjacent space governs ledge length and projection.'),
**family('bdpq','stem and bowl','Test the bowl joining either side of the stem.','Descenders and ascenders change the join. Do not assume reflection.'),
**family('aæg','complex bowl','Check the eye, junction and exit separately.','A different number of storeys requires a different construction.'),
**family('ijıl','minim','Trace the stem from head to foot.','Treat dots and descending hooks as independent features.'),
**family('ftſ','barred stem','The stem continues through the crossbar.','Ligature joins may replace the hook.'),
**family('szSΖZ','reversal','Compare the two opposing turns or diagonal connections.','A deliberate angle must survive the transition.'),
**family('ANKMΛΔ','diagonal and stem','Protect the apex, diagonal joins and internal openings.','Terminals differ with stroke angle.'),
**family('4','barred figure','The upright continues through the crossbar. Inspect the counter and the cut of the diagonal.','Open and closed constructions need distinct joins.'),
**family('12356789','figure','Follow the stroke through the dominant turn, bar or diagonal.','Reduced figures and enclosed figures have independent spacing.'),
**family('.,:;!?…','punctuation','Compare the scale of the dot and the weight of any tail.','A period can be heavier than a diacritic.'),
**family('−=+±∓≠≈≤≥','operator','Inspect the bar on the math axis and intersecting strokes.','A combining slash and a welded diagonal need separate checks.'),
**family('()[]{}⌈⌉⌊⌋','delimiter','Check paired terminals and the vertical run.','Large variants and extenders meet at assembly boundaries.'),
**family('∫∮∬∭∑∏√','large operator','Inspect the long stroke and its terminal attachments.','Script and display variants have separate spacing and correction.')}
GROUPS.update({
**family('Uυ','open top','The bottom return connects two nearly upright flanks.','Inspect each side separately. A lowercase upsilon can turn out at the right.'),
**family('JKk','hook or branching stem','Follow the main upright and inspect the descending hook or branching arms.','Preserve the different depth of J and the rising and falling arms of K.'),
**family('QΩΘΦθφϕδσρ','round with attachment','Follow the bowl independently of the crossing or attached stroke.','The attachment need not reproduce the stress of the bowl.'),
**family('αβγηζλμξςψωεικνπτχϱϑϰϖϵ','Greek minuscule','Compare the stroke through the main join to the relevant Greek alphabet style.','Preserve the ductus of each form. Treat variant Greek symbols and text letters separately.'),
**family('ΑΒΓΕΗΙΚΜΝΞΠΡΣΤΥΧΨ','Greek capital','Compare verticals, arms and bowl transitions with the capitals at the same weight.','A Latin resemblance alone gives no reason to change a Greek letter.'),
**family('ЖжХх','crossing','Follow each diagonal through the crossing independently.','A vertical stroke can carry both branches.'),
**family('АБВГДЕЗИЙКЛМНОПРСТУФЦЧШЩЪЫЬЭЮЯабвгдезийклмнопрстуфцчшщъыьэюя','Cyrillic letter','Inspect the main verticals, bowls and joins within the same alphabet.','Respect local terminals and independent italic constructions.'),
**family('ßẞ','joined reversal','Follow the first rising stroke through the top return into the right lobe.','Small-cap and capital forms have different internal space.'),
**family('∂∇∞∈∉∋∌∩∪⊂⊃⊆⊇⊕⊗∧∨','mathematical operator','Inspect the stroke pair and center it optically about the math axis.','Retain symbol-specific openings and clearances for overstrikes.'),
**family('“”‘’‹›«»′″‴','quotation and prime','Pair repeated strokes or tails by function and order.','Primes need distinct height, angle and spacing next to superscripts.'),
**family('−–—‐-_/|‖','rule','Inspect thickness along the full span and the endpoints.','A minus is on the math axis. A hyphen follows typographic spacing.'),
**family('ÆŒ','joined bowl','Distinguish the joining stem from the outer bowl or diagonal.','The fitted members can have different proportions from standalone letters.'),
**family('$€£¥₫¢','currency','Inspect the continuation behind the bar and the terminal cuts.','Preserve the number, offset and extent of the crossing bars.')})
LIG={'circledP':'P','fi':'fi','ff':'ff','ffi':'ffi','fl':'fl','ffl':'ffl','Th':'Th','ij':'ij','IJ':'IJ','OE':'OE','oe':'oe','AE':'AE','ae':'ae','uni213B':'FAX','uni2121':'TEL','uni2120':'SM','uni2122':'TM','numero':'No','trademark':'TM','copyright':'C','registered':'R'}
def decompose(g,cps):
    stem=g.split('.')[0]; ch=chr(cps[0]) if cps else toUnicode(stem)
    encoding='Unicode' if cps else 'glyph name'
    if not ch or ud.category(ch[0])=='Co':
        hint=SPECIAL.get(stem,toUnicode(stem))
        if hint and ud.category(hint[0])!='Co':ch=hint;encoding='glyph name'
    if not ch and len(stem)==1:ch=stem
    if stem=='born':ch=''
    if stem=='dotlessj':ch='ȷ'

    if len(ch)>1:ch=''
    name=ud.name(ch,'') if ch else ''
    sequence=ud.normalize('NFKD',ch)
    if stem in LIG:sequence=LIG[stem]
    if stem=='copyleft':sequence='C'
    if stem=='uni2117':sequence='P'
    if stem in CODES:sequence=CODES[stem]
    if name.startswith('REGIONAL INDICATOR SYMBOL LETTER'):sequence=name[-1]
    if re.fullmatch('[a-zA-Z](_[a-zA-Z])+',stem):sequence=stem.replace('_','')
    if not sequence and re.fullmatch('[A-Za-z]{1,3}',stem):sequence=stem
    if stem in ('l','z') and g.endswith('.sup'):sequence=stem
    enclosed=re.search(r'(?:NEGATIVE |DOUBLE )?(?:CIRCLED|PARENTHESIZED|SQUARED) (?:LATIN (?:CAPITAL|SMALL) LETTER |NUMBER |DIGIT )?([A-Z]+)$',name)
    if enclosed and ('LETTER' in name or 'NUMBER' in name or 'DIGIT' in name or ' ZERO' in name):
        literal=enclosed.group(1)
        numbers='ZERO ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE TEN ELEVEN TWELVE THIRTEEN FOURTEEN FIFTEEN SIXTEEN SEVENTEEN EIGHTEEN NINETEEN TWENTY'.split()
        if literal in numbers:sequence=str(numbers.index(literal))
        elif len(literal)==1:sequence=literal.lower() if 'SMALL' in name else literal
    if len(sequence)>1 and sequence[0]==' '  and ud.category(sequence[1]).startswith('M'):sequence=sequence[1:]
    root=sequence[:1]
    if not root:root=ch
    cat=ud.category(ch) if ch else 'unencoded'
    suffix=g.partition('.')[2]
    kind='simple'
    if (enclosed and (len(sequence)>1 or sequence!=ch) or 'REGIONAL INDICATOR' in name or stem in ('copyright','registered','circledP','copyleft','uni2117') or 'CIRCLED NUMBER' in name):kind='enclosure'
    elif 'ROMAN NUMERAL' in name:kind='Roman numeral'
    elif 'FRACTION' in name and len(sequence)>1:kind='fraction'
    elif cat.startswith('M'):kind='mark'
    elif len(sequence)>1 and any(ud.category(c).startswith('M') for c in sequence):kind='marked base'
    elif len(sequence)>1:kind='letter group' if stem in LIG or 'LIGATURE' in name or '_' in stem else 'compatibility sequence'
    elif 'MATHEMATICAL' in name:kind='math alphabet'
    elif suffix:kind='variant'
    elif cat.startswith('S'):kind='symbol'
    elif not ch:kind='unencoded form'
    if suffix=='sc' and len(root.upper())==1:root=root.upper()
    if stem in ('l','z') and g.endswith('.sup'):kind='variant'
    fam=GROUPS.get(root)
    if not fam or stem in SYMBOLS or root in BARS:
        fam=profile(g,ch,name,root,kind,suffix) or fam
    if not fam or stem in READINGS:fam=secondary(g,name,ch) or fam
    if not fam:fam=technical(g,ch,name) or reading(stem)
    if not fam:
        if 'ARROW' in name:label='arrow'
        elif cat.startswith('M'):label='combining mark'
        elif suffix in ('ex','bt','tp','ext'):label='assembly piece'
        elif cat in ('Lu','Ll','Lo','Lt'):label=(name.split(' ')[0] if name else 'letter')+' letter'
        else:label=(name or stem or g).lower().split(' with ')[0]
        fam=(label,'Local stroke continuation unconfirmed.','Preserve source-specific contrast and placement until compared.')
    if kind=='letter group':
        fam=('fitted letters','Trace the shared ligature join or the intervening white space in reading order.','Fitted members may be redrawn. A letter in this group need not be a separate contour.')
    if kind=='enclosure':fam=('enclosure','An enclosing stroke surrounds a separately fitted sign.','The interior can be an independent optical redraw.')
    if kind=='fraction':fam=('fraction','Separate the numerator, oblique rule and denominator.','Preserve optical compensation within each fitted slot.')
    if kind=='Roman numeral':fam=('Roman numeral','Read repeated members from left to right, checking the spaces between them.','Fit spacing to the whole numeral.')
    if name.startswith('REGIONAL INDICATOR'):fam=secondary(g,name,ch)
    if stem in ('uni221B','uni221C'):fam=('indexed radical','Read a reduced numeral in the left slot and a full radical beside it.','Degree placement in a precomposed root is independent of live equation layout.')
    if ch=='▒':
        fam=('middle shade','Read alternating rows as a periodic field. Pair adjacent bands across all four tile edges.','At low resolution isolated cells can merge. Compare area and seam phase with the adjacent shades.')
    elif ch=='µ':
        fam=('micro sign','The paired shafts flow through the bowl. The left stroke descends below the baseline. Compare the local Greek mu.','Preserve the unit sign’s two terminals and its advance.')
    elif stem in ('Eng','eng') or ch in ('Ŋ','ŋ'):
        upper=(stem=='Eng' or suffix=='sc' or ch=='Ŋ')
        fam=('descending N' if upper else 'descending n',
             'Follow the diagonal to the return under the right stem.' if upper else 'Follow the shoulder into the right stem and inspect the turn below the baseline.',
             'Compare the letter and its descender separately. The tail is a functional comparison to J or j.')
    elif ch=='⋅':
        fam=('dot operator','Inspect all four turns around the mathematical axis. Compare the period at index size.','The operator has independent spacing and a distinct centerline.')
    elif ch=='⃧' or g.startswith('uni20E7.'):
        fam=('duration sign','The top rule spans the duration and ends in a downward stroke at the right.','A narrow sign and its wider contextual forms keep the left edge clear and put the right leg outside the figure.')
    if 'unconfirmed' in fam[1]:encoding+=' · unresolved continuation'
    return dict(description=name or g,kind=kind,evidence=encoding,model='inferred',base=root,sequence=sequence,variant=suffix,group=fam[0],continuation=fam[1],exception=fam[2])
def box(z):
    from family import bounds
    return list(bounds(z))
def links(g,m,coords,info):
    """Return per-contour semantic labels. No claim of build identity here."""
    kind=m['kind'];seq=m['sequence'];indexes=range(len(coords));boxes=[box(z) for z in coords]
    names=[info.get(c,'') for c in seq];letters=[n for n in names if n and n!=g]
    labels={};sim=[]
    if kind in ('variant','math alphabet'):
        sim=[g.split('.')[0]]+letters;letters=[]
    elif kind in ('simple','symbol','unencoded form','mark'):letters=[]
    if m['base'] in BARS:sim.append(info.get(BARS[m['base']],''))
    if g.split('.')[0] in SYMBOLS:sim.append(info.get(SYMBOLS[g.split('.')[0]],''))
    if not boxes:return labels,letters,sim
    centers=[(x+X)*.5 for x,y,X,Y in boxes]
    spans=[X-x for x,y,X,Y in boxes]; heights=[Y-y for x,y,X,Y in boxes]
    if 'REGIONAL INDICATOR' in m['description']:
        for i in indexes:
            labels[i]=('border dash','') if max(heights[i],spans[i])<135 else ('enclosed '+seq,names[0])
        return labels,[names[0]],sim
    if kind=='enclosure':
        ix=sorted(indexes,key=lambda i:-spans[i]*heights[i])
        circle='CIRCLED' in m['description'] or 'SQUARED' in m['description'] or g in ('registered','copyright','circledP','uni2117','copyleft')
        if circle:
            for i in ix[:2]:
                if spans[i]>.78*spans[ix[0]] and heights[i]>.78*heights[ix[0]]:labels[i]=('enclosure frame','')
        else:
            for i in (min(indexes,key=centers.__getitem__),max(indexes,key=centers.__getitem__)):labels[i]=('enclosure side','')
        payload=[j for j,c in enumerate(seq) if c not in '()']
        other=sorted([i for i in ix if i not in labels],key=centers.__getitem__)
        if len(payload)==1:
            j=payload[0]
            for i in other:labels[i]=('enclosed '+seq[j],names[j])
        elif len(other)==len(payload):
            for i,j in zip(other,payload):labels[i]=('enclosed '+seq[j],names[j])
    if kind=='marked base' and names:
        diacs=[j for j,c in enumerate(seq) if ud.category(c).startswith('M') and ord(c)!=0x31b]
        rest=set(indexes)
        for j in sorted(diacs,key=lambda j:ud.combining(seq[j])!=220,reverse=False):
            if ud.combining(seq[j])==220 and len(rest)>1:
                i=min(rest,key=lambda i:boxes[i][1]);labels[i]=('lower mark · '+ud.name(seq[j]),names[j]);rest.remove(i)
        top=[j for j in diacs if ud.combining(seq[j])!=220]
        for j in reversed(top):
            for z in range(2 if seq[j] in '\u0308\u030b' else 1):
                if len(rest)<2:break
                i=max(rest,key=lambda i:boxes[i][1])
                if heights[i]>.82*max(heights) and min(heights)<.6*max(heights):break
                labels[i]=('upper mark · '+ud.name(seq[j]),names[j]);rest.remove(i)
        for i in rest:labels[i]=('base '+seq[0],names[0])
    if kind=='enclosure' and len(payload)>1 and other:
            # A digit can have two counters. Split at the largest gaps between
            # contiguous ink intervals, reserving one cluster per payload sign.
            seqx=sorted(other,key=lambda i:boxes[i][0])
            breaks=sorted(sorted(range(1,len(seqx)),key=lambda t:boxes[seqx[t]][0]-max(boxes[h][2] for h in seqx[:t]),reverse=True)[:len(payload)-1])
            if len(breaks)==len(payload)-1:
                for t,i in enumerate(seqx):
                    j=payload[sum(t>=b for b in breaks)]
                    labels[i]=('enclosed '+seq[j],names[j])
    if g in ('uni2103','uni2109','centigrade','fahrenheit') and len(seq)==2:
        for i in indexes:
            j=0 if centers[i]<min(centers)+.26*max(spans) else 1
            labels[i]=('degree ring' if j==0 else 'letter '+seq[1],names[j])
    if g in ('uni213B','uni2121','uni2120','uni2122','trademark') and len(coords)>=len(seq):
        leaders=sorted(sorted(indexes,key=lambda i:-heights[i])[:len(seq)],key=centers.__getitem__)
        for i in indexes:
            j=min(range(len(seq)),key=lambda j:abs(centers[leaders[j]]-centers[i]))
            labels[i]=('fitted letter '+seq[j],names[j])
    if kind in ('Roman numeral','letter group') and len(seq)==len(coords):
        for i,c,n in zip(sorted(indexes,key=centers.__getitem__),seq,names):labels[i]=('member '+c,n)
    if kind=='fraction' and '⁄' in seq:
        for i in indexes:
            if heights[i]>.8*max(heights):labels[i]=('fraction bar',info.get('⁄',''))
            elif boxes[i][1]>max(z[3] for z in boxes)*.31:labels[i]=('numerator',names[0])
            else:labels[i]=('denominator',names[-1])
    for i in indexes:
        if i in labels:continue
        x,y,X,Y=boxes[i];contained=any(j!=i and a<x and b<y and A>X and B>Y for j,(a,b,A,B) in enumerate(boxes))
        if contained:label='counter boundary'
        elif kind=='mark':label='mark'
        elif g.split('.')[0] in ('i','j','exclam','question','colon','semicolon','period','ellipsis') and heights[i]<210 and spans[i]<185 and abs(heights[i]-spans[i])<48:label='dot'
        elif spans[i]>3.5*heights[i]:label='horizontal stroke'
        elif heights[i]>4*spans[i]:label='vertical stroke'
        elif len(coords)==1 and kind=='letter group':label='joined '+seq
        elif len(coords)==1:label='outline'
        else:label='outer contour' if heights[i]==max(heights) else 'separate contour'
        labels[i]=(label,'')
    return labels,letters,sim

def line_edges(z):
    # Keep each visible run addressable. Sort the repeated edges by their
    # position, so the first command in the contour need not be stable.
    spans=[]
    for index,(a,b) in enumerate(zip(z,z[1:]+[z[0]]),1):
        if len(b)!=2:continue
        x,y=a[-2:];dx,dy=b[0]-x,b[1]-y
        if hypot(dx,dy)<85:continue
        kind='horizontal' if abs(dy)<.04*abs(dx) else 'stem' if abs(dx)<.06*abs(dy) else 'inclined' if abs(dx)<.3*abs(dy) else 'diagonal'
        spans.append((x+b[0],y+b[1],kind,index,svg([[x,y],b],False)))
    for x,y,kind,index,path in sorted(spans):yield kind,index,path

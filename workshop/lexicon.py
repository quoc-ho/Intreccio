"""Visual hypotheses by design role. A name is evidence of the intended
content, never evidence that a component was copied. See roles.csv for
the actual shaping paths and dependencies.json for source references.
"""
import re
import unicodedata as ud

SPECIAL={
    'tackup':'⊥','horizontal':'−','dotlessj':'ȷ','idotaccent':'İ','dollaroldstyle':'$',
    'newtieaccentlowercase':'͡','newtieaccentcapital':'͡','tieaccentlowercase':'͡','tieaccentcapital':'͡',
    'asciimacron':'¯','asciidieresis':'¨','asciiacute':'´','asciigrave':'`','copyleft':'🄯',
    'married':'⚭','divorced':'⚮','died':'†','baht':'฿','guarani':'₲','peso':'₱',
    'pilcrow':'¶','tildelow':'˷','hyphendbl':'⹀','hyphendblchar':'⹀',
    'onumone':'1'}
# Content of overstruck or internally modified forms. A slash here means a
# comparison with a slash, without assuming a separate physical contour.
BARS={'Đ':'D','đ':'d','Ð':'D','Ħ':'H','ħ':'h','Ŧ':'T','ŧ':'t','Ø':'O','ø':'o',
      'Ł':'L','ł':'l','ℏ':'h','ƀ':'b','Ƀ':'B','Ɨ':'I','ƚ':'l','Ɵ':'O','Ⱥ':'A',
      'Ȼ':'C','ȼ':'c','Ɍ':'R','ɍ':'r','Ɏ':'Y','ɏ':'y','Ɇ':'E','ɇ':'e'}
SYMBOLS={'colonmonetary':'C','prescription':'R','won':'W','yen':'Y','cent':'c','peso':'P',
         'dong':'đ','uni211F':'R','uni2123':'V','baht':'B','naira':'N','guarani':'G'}
def profile(g,ch,name,root,kind,suffix):
    stem=g.split('.')[0];cat=ud.category(ch) if ch else ''
    label=name or stem.upper()
    if stem=='born':return ('radial arms','Five mirrored arms meet around one center.','Protect the valleys while comparing rounded tips.')
    if stem in ('married','divorced'):return ('intersecting rings','Continue each ring across both intersections.','The crossing slash belongs to the divorce sign alone.')
    if g=='.notdef':return ('missing glyph','Inspect the enclosing edge and the internal space of the fallback mark.','A fallback mark can have independent spacing.')
    if cat in ('Zs','Cf','Cc') or stem in ('space','blank','CR'):return ('spacing or control','Observe the advance and the shaping context.','A control or spacing code can be deliberately blank.')
    if stem=='leaf':return ('leaf ornament','Follow the outline to its tip, checking branch and vein boundaries.','The foliate ornament need not be symmetrical.')
    if 'ARROW' in label or 'HARPOON' in label or 'FISH TAIL' in label:
        return ('directed shaft','Continue each shaft behind its head, barb or intermediate bar. Compare the exposed ends.','Opposing directions, cancellation strokes and hooked tails have their own clearances.')
    if suffix in ('tp','bt','ex','md','lft','rt','ext') or 'EXTENDER' in label or 'HOOK' in label and cat=='Sm':
        return ('assembly piece','Compare the terminal and the exposed run with the next piece along the growth axis.','Some joins overlap on purpose. Check connector lengths in roles.csv.')
    if cat in ('Ps','Pe') or any(k in label for k in ('BRACE','BRACKET','PARENTHESIS','TORTOISE SHELL')):
        return ('delimiter','Follow the spine between terminal turns, comparing opposite sides at the same size.','The end return stays full when the middle extends. Paired signs may be optically asymmetric.')
    if 'INTEGRAL' in label or 'SUMMATION' in label or 'PRODUCT' in label and 'N-ARY' in label:
        return ('large operator','Follow the long stroke from the upper terminal to the lower return. Check the crossings separately.','Repeated operators share visual intervals. Growth can require independent large-size compensation.')
    if root in BARS or 'WITH STROKE' in label or 'WITH BAR' in label and cat.startswith('L'):
        return ('barred letter','Trace the underlying stem or bowl independently across the bar.','The terminal length follows the clearance around each cut. A slashed O requires two counter checks.')
    if stem in SYMBOLS or cat=='Sc' or stem in ('centigrade','fahrenheit'):
        return ('lettered symbol','Read the letter core and its cross stroke or adjacent symbol separately.','Compact advances can require an optically fitted core.')
    if root in 'ȷ' and root:return ('minim','Follow the stem below the baseline to the lower return.','The dot is deliberately absent.')
    if root in ('Þ','þ','Ŋ','ŋ','ð','ƒ','ĸ','Ŀ','ŀ'):
        return ('extended Latin','Trace the main stroke into its bowl, branch or hook and inspect the return at the baseline.','Compare the related Latin design while retaining the distinct ascender and descender.')
    if root in ('Ϝ','ϝ','ϐ','ϲ','ϴ','϶','Ϸ','ϸ','Ϲ','Ϻ','ϻ','ϼ'):
        return ('Greek variant','Compare the main body and the opening with related Greek letters.','Variant letter identity takes precedence over Latin similarities.')
    if cat.startswith('M') or (root and ud.category(root).startswith('M')) or cat in ('Sk','Lm') or stem.endswith('cmb'):
        if 'TILDE' in label or 'BREVE' in label or 'TIE' in label or 'CURVE' in label:
            return ('curved accent','Follow the opposing edges from one tip to the other. Compare the white gap over the base.','Do not equate a stretched math accent with a text diacritic.')
        if any(t in label for t in ('RING','DOT','DIAERESIS','DIALYTIKA')):
            return ('dot or ring accent','Compare the extrema and interval of repeated marks against their optical center.','Preserve the inner aperture of the ring and the slant of the italic pair.')
        if any(t in label for t in ('TONE','GRAVE','ACUTE','CARON','CIRCUMFLEX')):
            return ('diagonal accent','Check the cut, vertex, and diagonal width. Compare clearance over the preceding mark.','The compact form above a stack may need a different slope or depth.')
        return ('combining mark','Compare the mark to the base anchor and the clearance on its attachment side.','A combining character and its spacing companion can have different origins.')
    if cat in ('Pi','Pf') or stem.startswith(('quote','prime','minute','second')):
        return ('quotation and prime','Compare the angle of the stroke or tail and the spacing of repeated members.','A lowered quote has an independent vertical position.')
    if stem in ('percent','perthousand','pertenthousand','permyriad','discount') or root in ('%','‰','‱'):
        return ('per sign','Follow the diagonal between the upper and lower rings.','Each additional zero needs a separate optical slot.')
    if root in ('&','@','§','¶','℘','℮'):
        return ('looped sign','Follow the looping edge through each constriction. Check the eye and the exit independently.','A broken bowl or a pen crossing can be intrinsic to the sign.')
    if root in ('†','‡','#','÷','*','⁎','∗') or 'ASTERISK' in label:
        return ('crossed sign','Trace each arm from its free end to the joint. Keep separated dots distinct from crossings.','Projection, count and spread of the arms distinguish related signs.')
    if cat=='Pd' or root in ('⁄','\\','∕','∣','∥','¦','∖','⋮','⋯','⋱','⋰'):
        return ('rule or divider','Keep the outside flanks parallel. Check cuts and repeated spacing along the rule.','Fraction bars overhang adjoining figures and the math rule follows the math axis.')
    if 'BOX DRAWINGS' in label or 'BLOCK' in label or 'SHADE' in label:
        return ('tiling element','Check the joining runs at the cell edges. Compare repeat pitch and voids.','Intentional bleeds across adjacent cells can be necessary.')
    if any(t in label for t in ('CIRCLE','SQUARE','TRIANGLE','LOZENGE','DIAMOND','RECTANGLE','STAR','HEXAGON','BULLET')) and cat in ('So','Sm','Po'):
        return ('geometric sign','Trace the outer frame independently of its infill. Check repeated vertices, poles and internal marks.','A solid sign, an outline and a sign enclosing an operator have different weight needs.')
    if 'CHESS' in label or 'DRAUGHTS' in label:
        return ('game piece','Compare the base, crown and open internal detail of the piece to its opposite color.','Light and dark pieces use different negative space.')
    if any(t in label for t in ('HAND','FIST','INDEX','THUMB','MANICULE')):
        return ('pointing hand','Follow the silhouette of the fingers and the cut of the cuff.','An open hand and a closed hand require independent internal strokes.')
    if cat in ('Po','Pc'):return ('punctuation','Compare the dot, stroke or opening in its punctuation context.','Orientation and position follow the punctuation function.')
    if cat=='Sm' and any(t in label for t in ('LESS','GREATER','PRECED','SUCCEED','EQUAL','SUBSET','SUPERSET','TACK','PARALLEL','EQUIV','APPROX')):
        return ('relation','Read the principal relation, added rules and any negation stroke separately.','Center the complete relation on the math axis. Multiple bars require their own optical gaps.')
    if cat=='Sm' and any(t in label for t in ('PLUS','MINUS','MULTIPLICATION','TIMES','UNION','INTERSECTION','LOGICAL','DIVISION','WEDGE')):
        return ('math operator','Check the alignment of paired arms, interrupted edges and added rules about the math axis.','A large operator can need different approach angles and stroke compensation.')
    if cat.startswith('L') and 'LATIN' in label and 'WITH' in label:
        return ('modified Latin form','Separate the main letter from its modification. Trace the altered ends into the adjoining stem or bowl.','Distinguish a separate accent from an integral hook or turned stroke.')
    return None

# Explicit readings of private and compound signs. These describe what is
# visible, not a second registry of editable outlines.
READINGS={
'uniE001':('left botanical ornament','A bulb and curling branches lead into a small central counter.','Check the return of each branch separately.'),
'uniE002':('right botanical ornament','The terminal bulb and branches face right.','Keep the central counter in the reflected position.'),
'uniE8BF':('joined monogram','Two lobes on the right of the stem balance one on the left.','No character decomposition is asserted for this private glyph.'),
'uniF6BE':('dotless descending minim','Follow the main stem into its curved descent.','The dot is absent.'),
'divorced':('separated rings','Trace the left and right ovals independently across a centered vertical divider.','The divider stands free of both rings.'),
'uni2114':('lettered symbol','The two stems share the horizontal cross stroke over the bowl.','The lb monogram has no interletter space.'),
'uni2104':('lettered symbol','Continue the C across the tall stem of the L.','The open side of the C must clear the horizontal foot.'),
'uni214D':('diagonal abbreviation','An A and an S occupy separate slots across a diagonal.','Preserve the opposite vertical shifts of A and S.'),
'uni213A':('loop and raised exit','Inspect the flat oval and the way the short right arm leaves it.','The arm has its own shaped terminal.'),
'uni20A3':('barred F','The stem carries the crown of F and two narrower crossing rules.','Retain the short crown and two full-width rules of the franc.'),
'uni20BD':('barred P','Trace the stem behind the full bowl return and the separate lower rule.','The ruble requires a closed bowl. Text P has an open return.'),
'uni20B9':('rupee sign','Two rules cross the top of the small lobe before its sweep into the leg.','The leg is independent of a Latin capital R.'),
'uni20BA':('lira sign','Two parallel slanted bars cross the left stem, followed by an open bottom curve.','This construction differs from the double bar on sterling.'),
'uniFF04':('crossed S','Follow the inclined stroke across the spine and both open lobes.','The single diagonal and compact Math frame differ from the text currency sign.'),
'uni2206':('triangular increment','Run each side into its vertex and check the three corners of the counter.','Compare the Greek Delta without assuming identical sidebearings.')}
for n in range(0xe010,0xe016):
    READINGS['uni%04X'%n]=('private rules','Read one or two rules in the direction of the longer dimension.','Check the intended baseline offset and repeat gap.')
CODES={'uni2117':'P','copyleft':'C','uni2104':'CL','uni2114':'lb','uni214D':'A/S','uni20A7':'Pts',
       'uni2109':'°F','uni2103':'°C','centigrade':'°C','fahrenheit':'°F','uni2105':'c/o','uni2106':'c/u',
       'uni2100':'a/c','uni2101':'a/s','uni210F':'h','uni221B':'3√','uni221C':'4√'}
def secondary(g,name,ch):
    stem=g.split('.')[0]
    if stem in READINGS:return READINGS[stem]
    if 'REGIONAL INDICATOR' in name:
        return ('dashed enclosure','Read a Latin capital inside four broken rules. Compare the corner dashes separately.','The fitted capital stays independent of the dashed border.')
    if any(s in name for s in ('INTEGRATION','COPRODUCT','INTERCALATE','MULTISET','BOWTIE','SEMIDIRECT PRODUCT','WREATH PRODUCT','MULTIMAP','CROSS PRODUCT','PITCHFORK')):
        return ('composite operation','Compare each arm or repeated member about the mathematical center. Follow any interrupted run.','The width follows the operation and its number of elements.')
    if any(s in name for s in ('TILDE','WAVY','SINE WAVE','FROWN','SMILE','INVERTED LAZY S',' SWUNG')):
        return ('wave or arc','Follow the upper and lower curves from one terminal to the other through any inflection.','Control the opening between repeated arcs independently of their amplitude.')
    if any(s in name for s in ('EXISTS','FOR ALL','NEITHER','EMPTY SET','CONTAINS','ELEMENT OF','MEMBERSHIP','NOT SIGN','COMPLEMENT','PROPORTIONAL','IDENTICAL','NORMAL SUBGROUP','TRUE','MODELS','FORCE','ASSERTION','PROVE','TURNSTILE','TACK','CONGRUENT','NAND','NOR SIGN','XOR','PERPENDICULAR','EQUIVALENT')):
        return ('logic and sets','Read the underlying sign and any negation, vertical or additional bar independently.','Preserve orientation, small forms and deliberate asymmetry around the math axis.')
    if any(s in name for s in ('ANGLE','CORNER','CROP','SOLIDUS','VERTICAL LINE','VERTICAL BAR','DASH','LOW LINE','EXTENSION','RADICAL SYMBOL')):
        return ('ordered strokes','Follow the ordered edges through each straight run. Inspect the included angle at a corner.','Some open ends meet an adjacent glyph or assembly part.')
    if any(s in name for s in ('RATIO','COLON','DOT OPERATOR','BECAUSE','THEREFORE','DOTTED','DIE FACE','DOMINO','DICE')):
        return ('dot pattern','Compare the center, diameter and interval of repeated dots relative to the surrounding space.','Preserve the arrangement and number of dots.')
    if any(s in name for s in ('RING OPERATOR','DEGREE SIGN','BULLSEYE','FISHEYE','DIAMETER','CLOCK FACE','SUN WITH','CIRCLED')):
        return ('circular sign','Compare poles of the principal circle and the position of its internal sign or crossing.','A dot or an offset stem need not share the center of the outer arc.')
    if any(s in name for s in ('TURNED','REVERSED','ROTATED','INVERTED','REFLECTED')):
        return ('reoriented design','Compare the silhouette and stress with the named form in its ordinary orientation.','Stress, baseline and spacing may be optically redrawn after rotation.')
    if any(s in name for s in ('GREEK','CYRILLIC','LATIN')) and 'SMALL CAPITAL' in name:
        return ('phonetic capital','Compare the capital terminal pattern with the x-height alphabet and inspect counter compensation.','Phonetic small capitals are individually encoded letters.')
    if any(s in name for s in ('LIGATURE','DIGRAPH','LETTER DZ','LETTER LJ','LETTER NJ','LETTER OI')):
        return ('paired letters','Determine which member supplies each flank at the connection.','A fused member may not match an isolated letter.')
    if any(s in name for s in ('LATIN LETTER DENTAL','LATIN LETTER LATERAL','LATIN LETTER ALVEOLAR','LATIN LETTER RETROFLEX','CLICK','GLOTTAL')):
        return ('phonetic sign','Follow the tall stroke into the articulatory hook or intersecting bar.','Compare only with signs for related articulations.')
    if any(s in name for s in ('ALEF SYMBOL','BET SYMBOL','GIMEL SYMBOL','DALET SYMBOL')):
        return ('Hebrew letter symbol','Read the crown and descending branches in Hebrew writing direction.','The math variant has its own spacing.')
    return None

# Named symbols checked at display scale. Keep the shape in the description
# even when Unicode compatibility decomposition would hide it.
READINGS.update({
    'napostrophe':('apostrophe and n','A raised apostrophe precedes a complete n. Check the space from its tail to the shoulder.','The wider approach belongs to the pair.'),
    'uni2107':('open double bowl','Follow the two lobes of a reversed epsilon into the middle return.','The top right and bottom right terminals turn independently.'),
    'uni2108':('scruple','A left-opening bowl surrounds a horizontal arm pointing inward from the right stem.','The inward terminal and counter have nonalphabetic proportions.'),
    'uni2125':('ounce','Trace a diagonal zigzag into the descending curved return.','Keep the angle at the top and the opening at the bottom.'),
    'uni214A':('property line','The upright of L passes through the top of the squared P.','Only the enclosed upper-right space forms a counter.'),
    'uni214C':('per sign','The cross-loop overlaps a narrower hanging loop. Follow the upper lobes separately.','The top has an open left approach. The lower return closes.'),
    'uni214F':('triple loop','Trace three rising loops across the lower crossing line.','The two outside ends stay open.'),
    'died':('flared cross','The long stroke continues below the off-centre horizontal. Both arms flare to their cuts.','Compare with a dagger but retain the unequal projections of the cross.'),
    'twelveudash':('horizontal rule','Compare top and bottom edges along the rule.','Keep the prescribed horizontal advance.'),
    'threequartersemdash':('horizontal rule','Keep parallel edges between equal cuts.','Its length is intermediate between en and em.'),
    'uni2423':('open box','Each upright turns into the lower bar at a square corner.','This is a visible spacing indicator, not a blank.'),
    'uni211E':('crossed R','Follow the descending leg from the R bowl across the oblique rule.','The diagonal has independent overhang below the leg.'),
    'uniFFFD':('replacement sign','Read the reversed question and its separate dot inside the solid diamond.','Keep the question counter open.'),
    'uni2204':('cancelled existential','Read the reversed E through a rising cancellation slash.','The diagonal extends beyond the horizontal bars.'),
    'uni220E':('proof marker','Check the four cuts of the filled marker.','Keep its shape distinct from a text square.'),
    'uni267E':('permanent paper','Compare both lobes of the infinity sign within the ring.','Preserve clearance between the lobes and their enclosure.'),
    'uni2766':('floral heart','Separate the stem from the curling lobes and inner terminals.','Retain asymmetric foliage.'),
    'uni3012':('postal sign','The top horizontal rule sits above a second rule on a vertical stem.','The space between bars is open.'),
    'uni306E':('hiragana no','Check the crossing of the rising inner stroke and the rightward turn of the outer loop.','Preserve the independent brush direction and open exit.'),
    'car':('wheelchair symbol','A round head sits above the angular seated figure and wheel arc.','Keep the terminal of the lower leg clear of the wheel.'),
    'uni26AD':('crossed annuli','Follow both circles behind the crossings. Inspect the lens.','Math uses its own optical axis and weight.'),
    'uni26AE':('linked rings','A vertical stem bisects the short bridge between the rings.','The text version uses an isolated divider.'),
    'uni26AF':('linked rings','The horizontal connector crosses the gap between the two rings.','The bridge has no dividing stroke.')
})
for stem,letter in (('uni2103','C'),('uni2109','F')):
    READINGS[stem]=('degree and letter','Inspect the raised ring to the left of the '+letter+' and the space at its crown.','Use a small independent degree ring with a fitted interval.')
CODES.update({'napostrophe':'’n','uni211E':'R','uni214A':'PL'})

def technical(g,ch,name):
    stem=g.split('.')[0]
    cp=ord(ch) if ch else 0
    if g=='comma.sup':
        return ('raised comma','Follow the rounded head of the elevated comma into its tapering tail.','The raised position is intrinsic to its breath-mark use.')
    if ch=='∆':return READINGS['uni2206']
    if 0x2630<=cp<=0x2637 or 0x268a<=cp<=0x268f:
        return ('broken and unbroken rules','Read each horizontal independently. A gap at the centre distinguishes a broken rule.','Do not connect the halves. Preserve level spacing between rules.')
    if cp in (0x2753,0x2757):
        return ('ornamental punctuation','Compare the heavy head and its separated dot.','Keep the larger dot and the gap of the ornament.')
    if 0x2669<=cp<=0x266c:
        return ('note sign','Follow each head into its stem. Check flag or beam count independently.','The note heads can be tilted within the pair.')
    if 0x266d<=cp<=0x266f:
        return ('accidental','Follow the upright strokes through the sloping cross strokes or the bowl of the flat.','Sharp and natural differ in projection as well as angle.')
    if 0x2660<=cp<=0x2667:
        return ('card suit','Inspect each lobe, cusp and any foot of the suit. Compare ink with the outlined version.','Black and white signs can need different envelopes.')
    if 0x2672<=cp<=0x267d:
        return ('recycling sign','Trace each folding arrow around the central opening. Check the material index when present.','The inner numeral must remain distinguishable from the folded ends.')
    if 0x239b<=cp<=0x23bf or 0x23c6<=cp<=0x23cc:
        return ('technical rules','Check the joining ends of each straight run and any returning corner.','Preserve edge alignment to the cell and the indicated offset.')
    if 'APL FUNCTIONAL' in name:
        return ('APL operator','Read the operand and any frame, overlay or added stroke independently on the symbol axis.','A frame can enclose or intersect the principal sign.')
    if cp in (0x231a,0x23f0,0x23f1,0x23f2):
        return ('clock face','Check the hands meeting at the hub and the interval between ticks and rim.','Accessories outside the dial distinguish the instruments.')
    if cp in (0x231b,0x23f3,0x29d6,0x29d7):
        return ('hourglass','Inspect both narrowing halves and their connection at the waist.','A solid pinch and open opposing chambers have different clearances.')
    if cp in (0x2610,0x2611,0x2612):
        return ('ballot box','Check the square frame and the reach of any mark within it.','An upward check can project across the top edge.')
    if 0x26a2<=cp<=0x26a5 or cp in (0x2640,0x2642):
        return ('ring with projection','Follow each ring across any overlap. Check the added cross or arrow along its axis.','An overlap should leave the individual loops readable.')
    if 'CROSS' in name and 'CROSSING' not in name:
        return ('cross','Follow the long stroke through each transverse arm and compare projections at the ends.','The height, slope and number of bars carry meaning.')
    if 0x25b0<=cp<=0x25df or 'PENTAGON' in name or 'ELLIPSE' in name:
        return ('geometric mark','Check the envelope and any inset against the same figure in opposing polarity.','Open segments and solid blocks have distinct optical coverage.')
    if cp in (0x27cb,0x27cd,0x292b,0x292c):
        return ('mathematical diagonal','Follow the diagonal end to end. Check the edges behind an intervening diagonal separately.','Preserve the order of crossing strokes.')
    if 0x27d5<=cp<=0x27d7:
        return ('relational join','Follow both diagonals between the side stems and check projecting horizontal bars.','The outer bars distinguish the three joins.')
    if 0x2a68<=cp<=0x2a69 or 0x2250<=cp<=0x225f or 0x2236<=cp<=0x223b or cp in (0x224f,0x226c):
        return ('decorated relation','Resolve the relation first, then the dots, supplementary bars or curved marks around it.','Compare vertical gaps to the whole composite on the math axis.')
    return None

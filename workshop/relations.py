"""Definitions for authored constructions, cross-face links and inherited ownership.

The first edge set is structural. The second one describes the drawing.
Repeated digits and quotes are separate placements even for a single owner.
"""

from family import build,inventory,profile_for,key_for
from sources import contour,placements


NOTES={
'upright s':('upright lowercase s','Turn both bowls into a common diagonal. Each edge crosses its own inflection. Retain the two chisel cuts and the rise under the lower terminal.','Optical, weight, superior and script cuts have separate pen widths, throats and hairlines. Capital S, small capitals, long s, sharp s and italic s have distinct ductus.'),
'accented s':('marked upright s','Place each original mark on the new base axis. Preserve spacing between stacked marks.','The cedilla requires a covered neck. A comma, dot or caron stays detached.'),
'hooked s':('phonetic s','Extend the left face into the retroflex hook or interrupt the lower bowl with the palatal hook. Retain the visible parts of the base and crop the hidden interval.','Follow each existing descender. Preserve the open counter beside its return.'),
's ligature':('joined st','Branch from the crown into the loop, continue into the t and return to the outer crown. Retain the cut-specific t foot.','The original crown is interrupted at the loop. Long s with t has a different entry.'),
's in symbol':('embedded lowercase s','Fit one live s to the available space beside the solidus or after the t. Keep the other parts separate.','The Pts sign and the a/s sign use different slots. The S of A/S and the service mark are capitals.'),
'math inclination':('mathematical italic','Set the two sides of the shaft in the corresponding italic frame and preserve their normal thickness. Use the same frame for accents and the attachment intervals of scripts.','Keep each Greek form with its own construction. Preserve horizontal levels and the original fitted width. The curved Q tail has a shorter reach beside descenders.'),
'ideographic stop':('ideographic stop','Derive the outer circle and reversed counter from the local full stop. Hold the bottom overshoot and leave clearance to the right.','The two width forms keep distinct advances. The fullwidth European period remains solid.'),
'lunate epsilon':('lunate epsilon','Fit the horizontal tongue of Greek lunate epsilon inside the open bowl of the corresponding sans c. Join the crossbar to the inner curve at both intersections.','The aperture remains open at the right. Preserve the weight, slope and advance. Distinguish the two lobes of ordinary epsilon.'),
'capital eng':('descending N','Pass the diagonal of N into the inner landing of the descending hook. Preserve the head and both shafts of N and continue the outer shaft to the hook on its tangent.','Use the native lower return of Ŋ. Above the junction the width of the right stroke follows N, even where J would use a heavier straight stroke.'),
'indexed operator':('indexed operator','Use the optical middle of zero in the same row. Hold the rule weight through plus and both strokes of equals.','Keep the short encoded minus within its own slot. Its text hyphen counterpart retains the hyphen fit.'),
'duration angle':('annuity sign','The horizontal rule covers one duration. The upright descends to its right. Both widths come from the original combining symbol.','Plain-text fallback only in open context. Select the span from actual ink and keep the right rule clear of the entire letter.'),
'italic eng':('italic eng','Extend the right stem of n into the native j hook. Match both flanks and both tangent handles at the shoulder.','The entry and foot come from n. The descender uses its own fitted width and the same return as j.'),
'paired chevrons':('paired chevrons','Fit the single chevron to the outer position. Preserve the inner member’s shorter tips and steeper notch.','Anchor both far edges in the original pair. Give the Caption pair the widest opening.'),
'combining letter':('combining letter','Place the matching raised l or z over the base, following its local axis. Keep the entire superior outline and move every CFF stem with it.','The combining glyph has zero advance. The separate sups alternate retains its advance and pair context.'),
'digamma':('plain digamma','The capital uses both arms and the bracket of italic F. The small letter inclines its own shaft into a hooked tail.','Preserve the narrower Greek advance and fit the terminals locally. Keep the explicit mathematical alphabet independent.'),
'encoded superior':('encoded superior','Take the whole raised figure, its hints and its advance from the local sups drawing.','Check both neighbours and the mark above the figure. Keep the separate Unicode glyph ID.'),
'joined f':('italic ligature','Follow the last stem through the f bridge to the same exit or hook as in the separate letter.','Reseat the stroke under its own bridge. The shoulder of t turns locally into the bar.'),
'Dutch IJ':('Dutch capitals','Set the complete J beside the I using the same profiles as the two letters.','The left edge and the distance between capitals are specific to IJ.'),
'raised stem':('raised italic stem','Fit the two sides of the stem and carry its direction into the return.','The arm, bowl and entry retain their local character and advance.'),
'inclined stem':('reduced shaft','Set the axis from both edges of the reduced four or small-cap I. Reproject the normal weight and seat the bracket of F from E.','Keep the local height, flare, counter, cut and advance.'),
'Th bar':('Th ligature','Follow both edges of the h through the level T bar. The far corner is the high end of the diagonal cut.','Taper follows the exposed stem. The heights are measured from the bar and set separately for each cut and weight.'),
'shallow curve':('shallow curve','Carry a one-unit drop between the original ends with horizontal tangents and equal handle lengths.','Both coordinates stay monotone. Keep the cap and foot positions, the triangular opening and all original stem levels.'),
'raised i':('raised italic i','Take the lead-in and final turn from the raised n. Set the dot at the height of the raised j.','The narrower letter keeps its own sidebearings. Its crown falls between the n and j to preserve a clear gap.'),
'fitted ends':('fitted serifs','Place each bracket on its flank and carry the cut angles from the corresponding letter.','Keep the local width, the baseline, the counter and the enclosing strokes.'),
'raised minim':('reduced arch','Follow each shoulder into a vertical leg. Shorten the facing rounded feet to leave room between them.','The upper flag and the height of each arch belong to the source letter.'),
'brace sweep':('wide horizontal brace','Both edges of each long arm run level into a shallow rising curve.','Keep the precise rise, tip and end curves at each width.'),
'brace connector':('horizontal brace','The end, middle and repeated pieces of each brace meet on the same two horizontal edges.','Move the tangent handles with the two joins. The tip and terminal keep their own curves.'),
'paired arrows':('parallel arrows','Trace the two sides of every shaft toward the head. Two facing wings share a single rounded tip.','Keep the outer barbs and the forward notch. Triple arrows inherit the distances between their shafts.'),
't return':('t return','Follow both flanks to the low turn. The outer edge rises to one diagonal cut and the inner edge rounds back to the shaft.','Keep the head and the shared bar of a ligature. The italic inclines both flanks. Reduced forms retain their own thickness and reach.'),
'turned t':('turned letter','Turn the complete t through 180 degrees and position it in the phonetic slot.','Keep its own height, depth and advance.'),
'linked rings':('joined annuli','A horizontal bridge joins the two annuli. Continue each circle to its meeting with the bridge.','The Math divorce sign has a vertical divider across its bridge. Text has a free divider. The union sign has no divider.'),
'reflection':('mirrored drawing','Reflect the donor across the optical axis and reverse traversal of each contour.','The receiver has an independent advance and keeps its own encoding.'),
'separate rings':('separated rings','Reuse the radii, center height and stroke of the paired rings. Fit the horizontal radius for clearance on both sides of the divider.','Keep the two ovals separate. The divider uses its own cut and weight.'),
'attachment':('attached mark','Carry both sides of the neck under the base. The lower return retains its weight and depth.','A free accent needs a complete top. Attached marks clip a concealed overlap. Some letterforms retain a visible gap.'),
'marked':('marked base','Keep the complete base below the accent. Preserve the position of the mark relative to the original accent frame.','The above mark is locally fitted. The base follows the unaccented glyph.'),
'copy':('placed drawing','Use the whole source at native scale, translated within the current advance.','The advance, GPOS data and Math metrics belong to the receiving glyph.'),
'through bar':('barred letter','Carry the stem through the bar. Fit both flanks to the exposed donor stem and incline the ends with it.','The D and Eth outlines share the bowl. Keep their widths. H has an extra aperture. The lower-case eth has a separate construction.'),
'crossed':('barred letter','The rule continues across the original strokes. Keep the two edges of the letter through the intersection.','The addition owns its terminals and angle. A yen also compensates for its condensed width. The dong underline remains clear.'),
'operator':('text operator','Hold the rule thickness through the crossing. Ends turn symmetrically into the cut.','Math operators use the Math axis. Optical compensation affects the stroke and terminal radii.'),
'head':('shared head','The left bracket and head continue into the existing stem and upper arm.','The E foot and lower arm are absent. Preserve the F silhouette.'),
'eng':('descending N','The diagonal enters a straight stem. The stem continues below the baseline into a hook.','The descent and hook remain local. Preserve the N head and upper joins.'),
'AE':('fused AE','Carry the A foot and bracket to the diagonal and retain the shared right stem.','The E arm and crossbar constrain the height of the local join.'),
'swash':('oval and swash','The O completes its lower arc beneath the tail. Only two local intersections interrupt the oval.','The tail extends beyond the normal advance.'),
'reduced':('bracketed capital','Join the short cap to the existing bracket at the angle of the stem. The paired cuts use one terminal profile.','Allow local reach, stem inclination and head versus foot direction. Keep the neighboring counter and shoulder.'),
'three':('open double bowl','Follow the inner upper arc into the diagonal and across the waist. The terminal wedge joins the lower bowl.','Stress and lower return are independent for the cursive, oldstyle, bold and script drawings.'),
'five':('flag and bowl','Run the flag to a clean terminal with no extra inflection. Keep the approach from the upper stem.','The bowl and its opening retain local proportions.'),
'seven':('descending diagonal','Follow both edges of the diagonal to a single stable cut.','The upper flag and angled entry retain their local proportions.'),
'payload':('enclosure','Read the digits in order, each with its own placement. The outside frame or parentheses continue independently.','White figures reverse winding. Parentheses can use oldstyle forms. Two-digit widths follow their fitted slots.'),
'enclosed':('enclosure','Judge apparent centering from the central ink and open side of the letter within the frame.','Optical center can differ from the extrema midpoint because of serifs, open counters and slant.'),
'letter group':('fitted letters','Advance each letter within its optical slot in reading order.','The width of each slot is local to the abbreviation. Preserve a separate underline where present.'),
'fax':('fitted letters','Advance the scaled small caps using their shaped pair positions.','The glyph retains its compact width. The letters follow the cut-specific small caps.'),
'star':('radial arms','Five rotations of the same mirrored arm meet at intentional valleys.','Tip and valley radii depend on the cut.'),
'rings':('crossed annuli','Continue two equal circles through both intersections. Leave the lens open.','Union the annuli at the crossings and preserve three distinct counters.'),
'double':('paired punctuation','Both components are the same finished single mark at two origins.','The sidebearings and separation are local to the pair.'),
'low quote':('lowered punctuation','Preserve the ball and continuous tail of the single closing mark.','The receiving mark defines the optical box and position.'),
'round terminal':('ball and entry','Curve from the lower pole of the terminal through its right extremum to the crown.','Retain the entry stroke and script tilt.'),
}

def references(spec):
    if 'base' in spec:yield spec['base']
    if 'tone' in spec:yield spec['tone']
    if 'dot' in spec and spec.get('math_axis'):yield spec['dot']
    yield from spec.get('letters',[])
    for item in spec.get('items',[]):yield item[0]

def register_fields(forward,spans):
    # The q return and b/p return share the descent, with separate
    # tangent reaches on opposite sides of the stem. Record which field
    # controls each side so a partial probe has a precise user set.
    root='Design.json#profiles#counter.MonoStem'
    for owner,records in spans.items():
        for k,a,b,label in records:
            if k=='Design.json#profiles#heel.BoldItalic' and label=='raised italic heel at shelf':
                forward[owner].add(k+'#shelfDrop')
            if k!=root:continue
            forward[owner].add(root+'#fall')
            if label=='lower counter':forward[owner].add(root+'#inset')
            if label=='stem return and lower counter':forward[owner].add(root+'#right')


def register(forward,known,pool):
    from design import read,original_blade
    for key,p in read('Design.json')['profiles'].items():
        if p['method']=='sansCapFlare':
            src,dx,dy,place,alias=placements(*p['donor'].split('/'))[1][0]
            forward['Design.json#profiles#'+key].add(src)
        if p['method']=='slashCaps':
            src,place,_,_=original_blade(p)
            forward['Design.json#profiles#'+key].update((src,place))
            # The blade also reads its active page position when aligning
            # the uncut donor with the recipient, including overrides.
            for _,_,_,active,_ in placements(*p['donor'].split('/'))[1]:
                forward['Design.json#profiles#'+key].add(active)
            for owner,*_ in contour(src,False)[1]:forward[src].add(owner)
    from sources import load
    for key in load('Writing.json'):
        forward['Writing.json#'+key].add('penwork.py#make')
    for key,p in load('Horns.json').items():
        forward['Horns.json#'+key].add('horns.py#'+('open_base' if p.get('method')=='stem' else 'round_base'))
    d=inventory()
    for k,p in d['profiles'].items():known[profile_for(k)]=p
    for rid,spec in d['bindings'].items():
        binding=key_for(rid)
        known[binding]=spec
        # Payload position is a dependency of the letter alone. An
        # independent frame can be reused in another symbol without it.
        if 'profile' in spec and spec['method'] not in ('payload','enclosed'):
            forward[binding].add(profile_for(spec['profile']))
        if 's metrics' in spec:
            forward[binding].add(profile_for(spec['s metrics']))
        if 'serif' in spec:forward[binding].add('Crossings.json#profiles#'+spec['serif'])
        if 'mark_fit' in spec:forward[binding].add(profile_for(spec['mark_fit']))
        if 'bowl' in spec:forward[binding].add(profile_for(spec['bowl']))
        if 'math_axis' in spec:forward[binding].add(profile_for(spec['math_axis']))
        if spec['method']=='combining letter':
            from sources import layers
            settings=layers(rid.split('/')[0])[0].replace('glyphs.json','settings.json')
            forward[binding].add(settings+'#post#italicAngle')
        if spec['method']=='raised i':
            # The two shared intervals are read before the optional branch.
            # Both consumers use the same source and the same heel method.
            (src,dx,dy,place,alias),=placements(*spec['base'].split('/'))[1]
            shared=src+'#entry and return'
            forward[src].add(shared)
            forward[shared].update([src+'#input',place])
            forward[shared].update(k for k,*_ in contour(src,False)[1])
            forward[shared].update('Design.json#profiles#'+k
                for k in read('Design.json')['bindings'][src]
                if read('Design.json')['profiles'][k]['method']=='raisedHeel')
        for p in build(rid):
            assert p.id in pool and pool[p.id]==p.rows
            forward[p.id].update(p.parents)
        # Original contours can be consumed behind a new boundary. Follow
        # their tokens even when they have no independent visible instance.
        face,g=rid.split('/',1)
        for k,x,y,placement,alias in placements(face,g)[1]:
            if k not in pool:
                for parent,*_ in contour(k)[1]:forward[k].add(parent)
            if alias:forward[alias].add(k)
    return d['bindings']

def describe(rid,recipe,m,labels,uses,similar):
    method=recipe['method']
    kind,rule,exception=NOTES[method]
    source=recipe
    while source['method']=='copy' and source['base'] in inventory()['bindings']:
        source=inventory()['bindings'][source['base']]
    if source is not recipe:
        kind,rule,ex=NOTES[source['method']]
        exception=ex+' '+exception
    if source['method']=='payload' and source['items'][0][1].startswith('enclosed ') and source['items'][0][1][9:].isalpha() and len(source['items'][0][1])==10:
        kind='enclosed letter'
        g=source['items'][0][1][-1]
        rule='Fit the complete upright '+g+' within the frame, including each counter and terminal. A white letter reverses the winding of every contour.'
        if g=='t':rule+=' Its bar, stem and rising foot come from the same base letter.'
        exception='Retain the local scale and frame. Optical centering accounts for the open side, overhangs and weight of the letter.'
        if 'profile' in source:exception+=' Shared placement correction: '+source['profile']+'.'
    if source['method']=='payload' and source['items'][0][1].startswith('root index'):
        kind='indexed radical'
        rule='The radical keeps its native stem and upper connector. The index is a fitted scriptscript figure.'
        exception='A precomposed root has its own slot, independent of a typesetter placing a degree.'
    if source['method']=='payload' and source['items'][0][1].startswith('numerator'):
        kind='fraction'
        rule='Reading from upper left to lower right, fit the reduced numerator above and the denominator below the oblique rule.'
        exception='Do not alter the length and placement of the diagonal. Fitted slots have their own scale.'
    if source['method']=='marked' and 'tone' in source:
        rule='Follow the ordinary accented U. Keep its complete upper tone at the same height and position over the stem pair.'
        exception='The horned base supplies the shoulder and its own advance.'
    if 'math_axis' in source:
        if source['method']=='t return':
            rule+=' Project the completed return and bar into the shared italic frame.'
        else:
            kind,rule,exception=NOTES['math inclination']
        if 'tail' not in source:
            exception=exception.split(' The curved Q')[0]
        if 'dot' in source:
            rule+=' Place the complete dot from i.'
    if source.get('paired_shafts'):
        kind='micro sign'
        rule='Follow all four straight shaft edges of the local Greek mu. Preserve the weight across the tilted strokes.'
        exception='Keep the rounded heads, pendant terminal, exit, height and spacing of the unit prefix.'
    if source.get('operator')=='asciitilde':
        kind='ASCII tilde'
        rule='Follow the local Bold Italic crest, trough and terminal approach. Fit the lighter cut and sweep to the original ink width.'
        exception='Keep the original left and top limits, the advance and the separate drawings of the accent and mathematical relation.'
    if source.get('arms'):
        rule="Take the two arm endings from the raised E. Let the top arm meet the sloping stem on its tangent."
        exception="The raised F keeps its own stem, width and arm projections."
    if 'counter_model' in source:
        rule='Follow the Body crown weight relative to the local head serif. Seat the upper counter on the native rising stem.'
        exception='Keep the local shell and lower counter. The bar height and the right pole fix the fit.'
    if 'bowl' in source:
        rule='Set the upper counter from the serif depth and stem angle. Join both arcs with equal curvature at the right.'
        exception='B opens farther above its bar, R keeps a deeper return and takes a separate oblique leg.'
    if source['method']=='marked' and 'below' in source:
        rule='Retain the entire base, including any upper dot. The additional mark sits below the baseline.'
        exception='Follow the fitted position of the lower mark.'
    if ('s metrics' in source or source.get('s frame') or
            source['method'] in ('s ligature','s in symbol','hooked s')):
        similar.extend(g for g in ['s','s.sup','u1D42C'] if g!=rid.split('/')[1])
        if source['method']=='attachment':
            rule='Seat the neck inside the foot of the upright s. Keep the spur and both original bowl tangents outside the covered interval.'
    owners=list(references(source))
    noun=source.get('sign',source.get('operator',''))
    if source['method']=='attachment':
        noun=inventory()['profiles'][source['profile']]['kind']
        if 'base' not in source:kind='free mark';rule='Preserve the whole neck above the return.'
        if source.get('detached'):kind='detached mark';rule='Place the free mark beneath the base. Preserve the optical gap.'
    m=dict(m,kind=kind,continuation=rule,exception=exception,
           construction=method,model='authored',evidence='Authored recipe and its visible boundaries',inputs=list(references(recipe)))
    if noun:m['subject']=noun
    if recipe['method']=='copy':similar.append(recipe['base'].split('/',1)[1])
    for parent in owners:
        uses.append(parent.split('/',1)[1])
    for i,p in enumerate(build(rid)):
        if p.role=='authored contour':continue
        names=[k.split('/',1)[1] for k in p.parents if '#' not in k and '/' in k]
        who=names[0] if len(names)==1 else ''
        if method=='copy':who=labels[i][1]
        labels[i]=(p.role,who)
    return m

def design_nodes(rid,uses,refs,local,recipe):
    """Directed constituent edges, separate from lateral comparisons."""
    nodes=set(references(recipe)) if recipe else set()
    if recipe and 'enclosureFrom' in recipe:nodes.add(recipe['enclosureFrom'])
    face,g=rid.split('/',1)
    nodes.update(face+'/'+a for a in uses if a in local and a!=g)
    return sorted(nodes),sorted({face+'/'+e['logical'] for e in refs if e['logical'] in local and e['logical']!=g})

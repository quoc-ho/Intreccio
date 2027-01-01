"""Construction readings after viewing the less common silhouettes.
The numbers are Unicode scalars, including the bases of size variants.
The descriptions are hypotheses about continuation, never assembly recipes.
"""

READINGS = {}

def section(name, constraint, data):
    for line in data.strip().splitlines():
        keys, reading = line.split(' ', 1)
        for key in keys.split(','):
            cp = int(key, 16)
            if cp in READINGS:
                raise ValueError(key)
            READINGS[cp] = (name, reading, constraint)

def reading(stem):
    if stem.startswith('uni'):
        key = stem[3:]
    elif stem.startswith('u'):
        key = stem[1:]
    else:
        return None
    try:
        return READINGS.get(int(key, 16))
    except ValueError:
        return None

section('extended Latin', 'Keep phonetic distinctions in the aperture, tail, head and bar. Compare the ordinary Latin form only where its strokes correspond.', """
0184,0185 A projecting head leads into a tall stem. The bowl joins its right edge low and returns to the foot.
0186,0254 The opening is on the left. Follow the continuous right arc between the two cut or swollen terminals.
0189 Trace the upright of the D through the short middle bar. Check that the counter clears its tip.
018F,0259 Follow the outer round into the horizontal return. The smaller counter sits below the bar.
0190,025B The upper and lower open turns meet at a right-pointing tongue. Preserve the two terminal cuts.
0194,0263 Follow each arm of the V through the crossover into the opposite side of the small lower loop.
0195 The shoulder leads into a lower upturn on the right. Check its taper against the left ascender.
0196,0269 A single vertical ends in a curved right return. Follow the inside edge below the head serif.
2C6D,0251 The round on the left meets a straight right stem at the cap and the baseline.
2C75,2C76 A vertical carries one short arm with a bracketed return. The upper projection determines the variant.
2C77 Two upper returns share a central stem. Inspect the change of direction where it meets the flat foot.
A726,A727 The right upright of the H continues below the baseline and turns to the left. Compare the bridge or shoulder separately.
A728,A729,026E A vertical and projecting bar meet a sharp diagonal that resolves into a deeper lower lobe.
A72A,A72B The two open round strokes meet at a right-facing cusp. Compare the left arcs and right-facing terminal separately.
A72C,A72D The vertical passes through the triangle and continues into a descending hook. Check the counter at the crossing.
A76B Two right-hand lobes meet in a leftward beak. Keep the lower return open.
A7FE The single upright joins a head and foot serif. Check both white brackets at each end.
A7FF Follow the rising and falling diagonals between the two extreme feet and small central head.
0261 A single bowl closes against the right stem, which continues into a descending leftward hook.
0264 The two curling arms cross above a full drop-shaped loop. Follow opposite sides through that crossing.
0275 Pair the two open spaces separated by a horizontal bar across a single oval.
0277 A rounded outer shell turns back on both sides of a central inward tongue. Keep both lower apertures.
0278 A single long stem bisects a small bowl. Compare both counter halves and the stem projections.
0283 A continuous upright has opposing hooks. The top turns right and the bottom left.
0289 The horizontal rule continues through both uprights of a u. Test the lower return independently.
028A Two inward head cuts open into a rounded U. Keep the upper opening narrower than the bowl.
0292 The top horizontal breaks into a diagonal, then a round lobe descends below it.
0295 The upper hook curls to the left and bends into the straight lower stem on the right.
0297 An open C with a heavy top terminal rises clear of a smaller bottom return.
029A A reverse open E has two shorter left returns joining the same horizontal tongue.
02AC Two W forms are stacked. Compare their separate central vertices and the gap between rows.
02AD Compare the two open-bottom square arches and the white gap between them.
1E9F The upper hook crosses into an enclosed oval at the foot. Keep the opening above it clear.
""")
section('historical Greek and Cyrillic', 'Use the evidence of this alphabet and the case pair. Retain the identifying projections and openings.', """
03D8,03D9 A closed ring extends centrally into the lower stem. Inspect the flared or wedge-shaped foot.
03DA The C returns into a lower stem with a flat foot. Keep the opening clear on the right.
03DB An upper open curve reverses into a smaller lower return without a closed counter.
03DE A descending diagonal connects two level bars. Compare the upper and lower projections past the elbows.
03DF Follow the rising centre between the top and bottom recurved strokes. Preserve the sharp elbows.
03E0 Two descending arms branch from the upper diagonal. Check the wedge between them.
03E1 Two inclined bars meet the inside of a long bowed right flank.
0402,0452 A tall barred upright carries a right shoulder that descends and turns back to the left.
0404,0454 The outside C joins a short central bar. The open right side clears the upper and lower turns.
040B A stem runs through the broad top arm into the left foot. The shoulder branches to a separate right foot.
0462,0463 The tall vertical crosses a dropped top bar and forms the left edge of a low bowl.
046A,046B The downward vertex of a triangle meets a central upright and two spreading lower legs.
0472,0473 The outer oval encloses a continuous wavy bar. The two half counters should remain open.
0474,0475 One side of the V returns through a curled right-hand terminal. Check the white wedge below.
0490,0491 The top arm of a right-facing elbow turns upward at its free end. Keep this short projection distinct.
""")
section('technical sign', 'Gaps, repetition and open ends can encode the function. Compare the terminals without joining independent strokes.', """
2302 Two slopes meet at an apex above two uprights and a common baseline.
2305,2306 An upward vertex stops below one or two level rules. Keep the central gap.
2312,2313 The upper half-circle ends at two feet. In the closed version a rule connects those feet.
2314 A shallow arc connects two diagonals converging at a lower vertex.
2315 A single diagonal descends left from the ring. Keep a full round counter.
2316 Each of two axes crosses the ring and continues to the opposite projection.
2318 Two pairs of parallel bars form four outward-returning loops around a central square.
2325,2387 Two separate levels are connected by a diagonal. A short free bar marks the upper right.
2326,232B The two diagonals of a cross meet within a tag. The pointed end reverses with deletion direction.
2328 The keyboard frame contains staggered rows of key rectangles and a wide space bar.
232C Follow the six outside edges separately from the three shorter inset strokes.
232D Two parallel obliques touch the outside of an intervening ring on opposite sides.
232E A southwest arrow crosses the circle and turns onto its horizontal radius.
232F Compare the short upper and lower rules with the long centre stroke.
2330 The two diagonal shafts end in upward arrowheads and meet the common lower bar.
2331 A stem bisects a ring. An arrow travels from the stem through the right arc.
2332 A horizontal bisects the rightward triangle from the left stem to the point.
2333 Check the three corners and inner triangular counter of a right triangle.
2334 Two equal uprights rise from the outside ends of a flat bottom stroke.
2335 Two obliques meet at the bottom. Protect the open wedge at the top.
237B A hooked diagonal rises through a horizontal line. Keep the low internal angle distinct.
237D A low rectangular step has two raised ledges projecting outwards.
237E A dome sits above a level bar. Two short uprights lead to separate feet.
2380,2381,2382,2383 Inspect each lowercase a separately from its vee, underline, trailing dots or radiating strokes.
2384 A rectangular frame and a ring share a vertical diameter. Retain the outer left compartment.
2386 A hollow arrow enters a diamond from the left. Trace the inner tip inside the frame.
2388 Three straight axes run across a circular rim and through one hub.
238C The curved return arrow clears the two lower rings. Inspect its head at the left.
238D One square pulse has a flat crown and two short outside feet.
238E Follow both branches of the central loop between the two horizontal shelves.
238F,2390,2391,2392 A diamond touches an upper or lower level. Check the optional centre bar independently.
2393 A full bar sits above three separated dashes. Each gap is intentional.
2394 Six straight cuts surround a single open counter with a level roof and floor.
2396 A sloped edge closes a solid triangular wedge against two right-angle edges.
2397,2398 Two offset frames overlap behind a left or right arrow. One outside frame has interrupted edges.
2399,239A A bowed rectangular frame carries a folded sheet in the print variant. Keep the end gaps of the fold.
23CE The shaft turns left through a rounded elbow and ends in a hollow arrowhead.
23CF The filled triangle floats above a separate short horizontal.
23D1,23D2,23D3,23D4,23D5,23D6 Compare the concave breve turns and any adjacent long rule. Paired breves may touch only at their central tip.
23D7,23D8,23D9 A long level run carries one, two or three upturned divisions. Compare their heights.
23DA A central stem ends at the longest of three progressively shorter rules.
23DB A horizontal crosses a rectangular frame. Check the two long thin counters.
23E2,23E5 A hollow quadrilateral has parallel top and bottom edges. Check whether the two sides incline together.
23E4 Inspect both cuts on a single uninterrupted horizontal.
23E6 A wave crosses the middle rule once and rejoins at both ends.
23E7 Inspect the short shafts reaching the central node independently of the two descending radii.
23E8 A narrow one and a full zero share a baseline. Inspect their gap separately from the counter of zero.
23FB,23FC,23FD A single vertical forms the core. Inspect the clearance to an open or closed ring when present.
23FE,263D,263E Two arcing boundaries meet at the cusps of a crescent. Reversal changes the opening side.
23FF The outer eye returns to the left point around an iris that meets the upper lid.
""")
section('pictorial sign', 'Preserve the identifying silhouette, polarity and small internal openings. Rotation or reflection needs separate optical assessment.', """
2601,26C5,26C6,26C8 Join each cloud lobe around a flat base. Check rays, drops, cutouts or lightning against the cloud edge.
2602,2614,26F1 Trace the shaft from its tip through the scalloped canopy. Inspect any hooked end, rain or ground separately.
2603,26C4,26C7 Two round masses form head and body. Keep face, hands and clothing legible at their different polarities.
2604 Three trailing strokes radiate away from an open ring. Preserve their separation.
2607,2608 Follow the two diagonals of the bolt into the arrowhead. The thunder variant has an additional right angle.
2609 A centred dot clears a circular rim in all directions.
260A,260B Two rings terminate the same connecting arc. Preserve its orientation above or below the line of centres.
260C,260D Trace the inclined projection from one ring to its cut or its second ring.
260E,260F The receiver arches over a dial in a flared base. Compare the handset gap in both polarities.
2613 Two even diagonals cross at the centre with four separate cuts.
2615 Compare the rim of the cup with its handle and the three curling strokes of steam.
2616,2617 The peaked top joins outward-leaning sides and a level base. Compare the filled and open silhouettes.
2618 Three pairs of heart lobes meet where the stem bends away.
2621 A single diagonal connects two opposing round elbows. Both end bars have a square cut.
2622 Three sectors lie inside a ring, spaced from one another and a small central disk.
2623 Compare three outward-opening hooks. The inner arcs meet around the small central void.
2624,2695,269A Follow the staff through the coils or between the wings. Check each small negative opening separately.
2625 A closed loop meets the two flared arms and long lower stem at a common centre.
2627 Trace the rho stem through the crossing diagonals of chi. Check the projecting ends below the bowl.
262B,262C Pair the outer blades about the central upright. Separate the lower crossing and terminal from the enclosed spaces.
262D A diagonal handle crosses a curved blade. Inspect the hammer head independently.
262E The upright diameter forks into two lower arms inside the circular boundary.
262F Opposing lobes share an S turn inside a circular silhouette. Each lobe holds a contrasting dot.
2638 Follow the spokes through the hub and rim, comparing their projections.
263A,263B Two eyes sit above an upturned arc. Match the clearance to the face rim in either polarity.
2668 Three separate rising waves spring above the open ends of the round basin.
2690,2691,26FF A wavy banner meets the upper flagpole. Preserve its lower edge and the number of internal divisions.
2692,26CF The pick handle crosses or terminates at a long curved head. Check the paired hammer or free point.
2693 Trace the stock across the central shank from the top ring to the two upturned flukes.
2696 The balance beam carries two triangular suspensions. Compare pan widths and central pivot.
2697 Follow the arched neck into the bulb. Three short supports sit below it.
2698 A circular head sits on a central stem between two leaf strokes.
2699,26ED,26EF Check the teeth around a circular opening and any separate hub. Compare intervals at both radii.
269B Three inclined elliptical paths surround a separate central disk. Check each small interstice.
269C Inspect the central leaf and two curled lateral petals where they pass the binding band.
269E,269F Three strokes converge towards a gap. Keep the two oblique terminals apart from the level one.
26A0 The triangular frame encloses a tapering stem and a separate dot. Check all three clearances.
26A1 Three angular changes form a descending bolt. Preserve both acute end cuts.
26B0,26B1 The coffin tapers towards two ends. The urn has a short neck over a full body and flat foot.
26BD A circular boundary holds fitted polygonal panels. Check the narrow connecting rules.
26BE Two inward-curving rows of short stitches clear the outer ball and each other.
26CC One road continues through the intersection. The other has two intentional breaks.
26CD Compare the outlined car, lights and wheels to the adjacent hollow warning triangle.
26D0 Two tyre tracks leave the angled car body in opposing curves. Keep the tracks separate.
26D3 Trace each chain through the openings of the adjacent links. Check both columns independently.
26D4 A white horizontal bar interrupts the centre of a solid circular field.
26D5,26D6,26D7 Opposing arrows share a route or diamond field. Check the central interval and the two heads.
26D8,26D9,26DC,26E0,26E1 Read the side path relative to the upright route and any broken centre line. Preserve closure at blocked entries.
26DA Four quarter-round corners leave a broad cross of white space at the centre.
26DF An enclosed cab abuts a taller load. Check the wheel gaps and open windscreen.
26E4 Follow each diagonal of the five-pointed star behind both crossings. Check the central pentagon.
26E9 The curved lintel rests above two uprights crossed by parallel beams. Keep the centre opening.
26EA,26EB Check roof or battlements before inspecting the apertures in the facade and the door.
26EC Three independent disks are centred at the vertices of a triangle.
26F0 A broken diagonal ridge divides the mountain silhouette into light and dark planes.
26F2 Paired streams arch from the central jet above the bowl and pedestal. Check the gaps between jets.
26F3 A pennant rises above the elliptical hole. Check the white separation around the pole.
26F4,26F5 The cabin or paired sails sit over a horizontal deck. Check the separation from the hull.
26F7,26F8,26F9 Separate each limb, ski or blade edge from the main silhouette. Check clearances around the circular head or ball.
26FA Two sloping ridges meet at the apex. Inspect the doorway and the lighter side plane.
26FB Two rounded outside arcs alternate with inward side scoops. Keep the central opening.
26FC Three verticals end at three horizontal base strokes. Check the two lower stems against the upper foot.
26FD A rectangular opening sits above the pump body. Follow the hose down and back to the nozzle.
2702 Two round handles lead across the pivot into a pair of tapering blades.
2709 Follow both diagonals of the envelope through its central seal to the four corners.
2713 The short downstroke changes direction at a rounded elbow into a long rising arm.
""")
section('planetary and zodiac sign', 'Correlate the projections with the sign identity. Ring, disk, free strokes and attached strokes have different roles.', """
263F A crescent touches the top of a ring. A crossed stem descends from the opposite pole.
2641,26B2,26E2 Inspect the projection from the ring. Distinguish cross, stem and forked head and any separate centre point.
2643 Follow the long curved left stroke to its foot on the bar. The upright passes through the right end.
2644 A barred upright branches right into a shoulder with a descending hooked return.
2645 Two bowed uprights flank a central horizontal. The middle stem continues down to a ring.
2646 Three upward points rise from a continuous U turn. A central stem passes through its foot to a cross.
2647 A rectangular stem and curved bowl share a side. A lower horizontal projects under the bowl.
2648 Paired arms fork upward into two hooked ends from a long common stem.
2649 Two raised horns grow out of the crown of a closed circle.
264A Two parallel uprights connect opposed shallow arcs at head and foot.
264B Two free arcs terminate at closed loops. Compare the two diagonal spaces between them.
264C Follow the rising loop from the ring through the crown into the curling lower exit.
264D,264F Two arches grow from consecutive downstrokes. The last descender curls to a loop or arrowhead.
264E A round arch interrupts one horizontal above a continuous rule. Keep both lower ledges.
2650 The diagonal continues through a short cross stroke into the open arrowhead.
2651 Trace the sharp initial diagonal into the lower loop, then follow the return out of the counter.
2652 Compare the successive turns of two separate waves for pitch and clearance.
2653 Two opposed crescent arcs are joined by a single horizontal bridge.
26B3,26B4,26B5,26B8 An open hook, diamond, star or crescent sits on a stem with a low crossbar. Test each connection separately.
26B6 The two nested angular returns sit under a detached curling stroke. Check the gap at the vertices.
26CE A full U carries a wave across both uprights. Check the middle stroke inside the opening and past both sides.
26B7 The top stem has two right-hand branches and meets a closed lower ring.
26B9,26BA,26BB,26BC Inspect the intersections between the diagonals and level or upright bars. Preserve any square enclosure.
""")
section('technical operator', 'Respect axis, opening direction and polarity. A size variant may need different weight, projection or white space.', """
22B6,22B7 Two round ends of opposite polarity share a horizontal connector. The open end distinguishes the converse relation.
22B9 Four arms approach the centre with separate cuts. Leave the central region open.
22BD Two obliques join below a free horizontal rule. Compare the gap across the full opening.
27C7,27D1 A dot sits inside the open wedge formed by two diagonals. Check the gap to each side.
2981 Inspect the four poles of a filled round spot on the axis.
299A Follow the alternating diagonal strokes of the upright zigzag. Check repeated turns for equal pitch.
29DC,29DD The two lobes pass through a single crossing. Inspect the open right end or the extra connecting arc above.
29E1 A wedge stands above a separate horizontal rule. Keep its small triangular counter.
29E2 Three uprights rise from a common baseline. Compare both internal gaps.
29E7 A vertical runs through two equal cross strokes. Compare projections beyond the bars.
29F4 Two dots stand beside the free end of an arrow shaft. Inspect the sharp head separately.
29FE,29FF The horizontal flares at both ends. Inspect any transverse arm at its narrowest point.
2A0A Trace the two diagonals of a summation sign through an open circle. Compare upper and lower pockets.
2A10 An integral stem continues through a right-opening arc. Compare both hook terminals.
2A1D The diagonals cross between two shorter verticals. Compare the two triangular counters.
2A1F,2A3E Inspect each ring of the raised colon and the short descending tail of the lower member.
2A20 Pair the inner and outer legs of two rightward chevrons. The two elbows remain separate.
2A21 An upright ends in a short diagonal bend. Check the upper cut and inside elbow.
2A33 Follow four crossing diagonals around the central diamond. Compare their end projections.
2A3C A level foot meets the right upright at a single square corner. The lengths change in the alternate.
2A57,2A58 Two unequal arms meet at one pointed angle. The upright switches sides in the dual form.
2A61 A narrow descending vee stops above a horizontal stroke. Preserve the intervening gap.
2A64,2A65 Two diagonal sides enclose a central horizontal ending at a vertical. Check the two triangular counters.
2AAA,2AAB A horizontal continues inward from the vertex between the two diagonals.
2ADC,2ADD The vertical bisects a lower half circle. Follow the additional rising diagonal in the slashed member.
1EEF0,1EEF1 Follow the long low sweep up to its right-hand terminal. Keep the distinct upper hook and initial return.
""")

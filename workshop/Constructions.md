# Editing a family of drawings

Run the [reader build](../review/README.md) first. Work from the repository root. All coordinates here are font units, with positive y up. The identity is a PostScript face name followed by a slash and the exact glyph name. Preserve glyph order, including names without a Unicode mapping.

For decisions on individual claims and tests of live consumers, follow the [structural audit](Structural-audit.md). A regular reader build records candidate relationships. The full audit retains those proposals and publishes its decisions separately.

## Upright lowercase s

Begin with **bus**, **bass**, **assess** and **as usual**. In the older Body Regular the top of s was already above the x-height. The short upper turn and the light patch at the base made it look small. The new drawing gives the crown more breadth and lets the lower bowl project a little farther below the baseline. A steeper middle than the widest trial keeps the diagonal alive between two consecutive letters.

In the [Monotype Bembo Book preview](https://www.myfonts.com/collections/bembo-book-font-monotype-imaging/), the visible s was roughly 53% of the width of u in Regular and 57% in Bold. It was about two thirds as wide as a. These are screen estimates from the words at a common size. The useful comparison is how the high crown and the broader lower turn give a compact letter presence next to a straight stem. Intreccio Body now measures 55% and 59% against u, up from 51% and 54%. The contours come entirely from Intreccio.

Edit the profiles in [Family.json](../src/Family.json) and the common construction in [upright_s.py](../src/upright_s.py). The eight full text drawings have different boxes, pen widths, side thicknesses, hairlines and throat positions. Superior forms have their own eight profiles. Six additional profiles govern the two script levels and alternate weights in Math. Keep the following boundaries recognizable when changing them.

| Parts | Construction and checks |
| --- | --- |
| Outer crown and inner crown | Follow the turn above the aperture. The crest sits slightly right of the centre of the letter. |
| Upper and lower edges of the spine | Each passes through its own inflection with a common writing slope. Check width normal to both edges around the waist. |
| Outer and inner lower bowl | Let the outside turn pass below the baseline. Check the gap to the inner return, especially in Display. |
| Upper and lower brackets | Bring the return into the local cut. Keep both apertures open. |
| Upper and lower cuts and faces | Recover both wedges from the native drawing of the cut. Their deliberate corners are part of the letter. |
| Foot serif rise and base return | Preserve the short rise under the left tip. Follow the longer curve back through the contour seam. |

Ordinary accents use the live base. The cedilla interrupts two intervals at the bottom. The retroflex and palatal hooks retain their local descenders. In the joined st the loop interrupts the crown and the t keeps its own foot. Check the fit within the circle and parentheses, beside the solidus in ℁ and after the t in ₧. U+1D42C is mathematical upright bold even when accessed in a text italic file. Capital S, small capitals, italic s, long s, sharp s, the service mark, the capital in ⅍ and the dollar forms have independent constructions.

The advance follows the profile. Bold reserves extra room for the projecting foot of Æ and takes that room back before ordinary neighbours through pair positioning. The mark seats move with the ink. The MATH accent axis uses the new extrema. Rebuild the CFF stems from the finished drawing and switch masks between an embedded letter and its frame.

To inspect the direct source, downstream drawings and local exceptions, use the current catalogue.

    python workshop/query.py parameter 'Family.json#profiles#s.Body.Regular'
    python workshop/query.py users 'Family.json#profiles#s.Body.Regular'
    python workshop/query.py depends IntreccioMath-Regular/uniFB06
    python workshop/query.py glyph Intreccio-Regular/scedilla

Run `python tests/s_family.py build` for the compiled checks. To record every profile experiment against the complete Family recipe inventory, use `python tests/s_family.py build s-propagation.json`. This changes one pen width at a time in memory, compares the changed set with the reverse dependencies, restores the profile and checks the original drawings again.

## Horizontal arrows and accents

Edit [math_arrows.py](../src/math_arrows.py) for the final horizontal layer. Each relation in SPECS has a left end and a right end. The short and long series use the same contours at equal widths and retain their distinct Unicode identities. Turning a chain reverses its traversal so the winding of the enclosed channel survives reflection. The rail levels come from the straight edges of minus or equals in the current cut. Changing width moves the complete right end. For a combining arrow, change the existing MATH assembly end in the master. The width series removes its connector edge and joins the remaining ends on their native levels.

The original Math inventory occupies GIDs 0 through 8243. The appended unencoded slots occupy 8244 through 10007. A comparison to an older build shows the corresponding earlier parent for a new width or terminal. Use the horizontal MATH rows of roles.csv for actual part order and widths. Run the geometry and TeX checks with the command below.

    python tests/arrows.py build/otf

## Two different questions

| Question | Example command |
| --- | --- |
| What is actually read to draw this three? | `python workshop/query.py depends Intreccio-Regular/three` |
| Where would an edit take effect? | `python workshop/query.py users 'Family.json#profiles#three.Body.Regular.full'` |
| What is depicted by FAX? | `python workshop/query.py constituents Intreccio-Regular/uni213B` |
| Which drawings contain this letter? | `python workshop/query.py contains Intreccio-Regular/r.sc` |
| Which constructions deserve a comparison? | `python workshop/query.py compare Intreccio-Regular/v --direct` |
| What layout roles can reach this glyph? | `python workshop/query.py role Intreccio-Regular/dollar.superior` |

`dependencies.json` records active drawing inputs, including lower-level curves, placements and construction parameters. Inspect the direct list with `--direct`, then remove that switch to follow intermediate users. The graph describes outlines. An anchor, pair or MATH correction requires a separate layout review.

`design.json` and `comparisons.json` record meaning and related drawings. A comparison can be useful across weights, cuts or alphabets with no path of build dependency. An inferred name or geometric match is a lead. For a fused letter, check whether the apparent second letter owns an independent outline or shares its stem. Retain both occurrences in a double quote even if their paths come from one source. See [the relation rules](relations.py), [construction vocabulary](lexicon.py) and [individual symbols](signs.py).

## Trace the ink

In the comparison reader find the instance, inspect the source keys and highlight the relevant occurrence. The catalogue distinguishes the active contour and the finer spans where recorded. To see only part of a curve, run

```sh
python workshop/detail.py Intreccio-Regular/three 0 2:0.3 9:0.6 work/three.svg
```

The SVG shows the chosen edge in the whole drawing and graphs signed curvature by distance. The adjacent JSON contains the owner, placement, exact interval operands and subcurve control points. Contours start at zero. Command zero is the move. A fraction follows the command number. The example starts 30% along command 2 and stops 60% along command 9 in Bézier parameter space. Splitting is confined to the illustration. Use the saved source key and landmarks to relocate a detail after a rebuild, since command numbers can move.

## Edit the right source

`src/sources.py` resolves the original placements. `src/Family.json` binds named users to the recipes in `src/family.py`. A recipe can keep a local flank from the previous layer, request a finished donor, or use a named set of optical parameters. The resolver supports both the compiler and the workshop. The files in `work` are disposable. Do not edit an exported SVG or the catalogue to change a font.

| Construction | Preserve | Fit locally |
| --- | --- | --- |
| Lower turn of t | Keep both flanks straight until the bend. Follow one low point on each edge, then a single rise and a short diagonal cut. Compare the terminal with c and e of the same cut and weight. | Set the two bend depths, lean, pocket, reach and cut in a `t return` profile. Italic has its own narrower pocket. A ligature retains its shared crossbar. See `src/t_return.py`. |
| Raised capitals | The bracket and ledge meet the stem without a step. H and I share their terminal logic with other reduced letters. | Head, foot, reach, tilt and the available opening. See `Crossings.json`, `letters.py` and `terminals.py`. |
| Serif returns of v, w, y | Compare the inner white turn before comparing the outside cut. Follow the fine stroke through upright y into its descent. | A short w arm changes the space at the bracket. Italic v and w return upward. Italic y has a different exit. Compare the slope and tangency in each drawing. |
| 3, 5 and 7 | The turn into the three’s waist, the end of the five’s flag and the seven’s descending cut must stay legible in reduced forms. | Lining, oldstyle, cursive and script proportions can differ. Keep the bowl and the flag when a local terminal changes. See `figures.py`. |
| Below marks | Keep the hook or return recognizable and connect the neck to the base where intended. | A terminal serif, the foot of a round letter and a free combining mark have different top edges. Check both the union and the separately positioned mark. See `attachments.py`. |
| A barred letter | Continue the unbroken base under the added rule. Keep each exposed flank aligned. | Fit the rule thickness, end slope and protrusion in `bars.py`. The slant changes the two exits unequally. The yen needs room for two rules. |
| Swash Q | Complete O before joining the tail. Restore the enclosed counter independently of the outside union. | Keep the cut’s tail, overhang and change of direction. Check both branches below the baseline. |
| FAX, circles, digits, double quotes | Use real donors and preserve their order and multiplicity. | The C needs optical compensation inside its circle. Narrow slots constrain two-digit forms. FAX uses the local small caps and their spacing. Paired marks have their own origins. See `motifs.py`. |
| Math | Check which ordinary alphabet has an intended text match. Preserve a shared drawing through its declared transform. | Script and nested-script forms allow optical reinforcement. Match the assembly axis, connectors, accent placement and corner kerns separately. |

For the waist of the three, compare Intreccio’s own figures first. The Bembo Book upright and italic samples in [The Monotype Library, OpenType Edition, printed page 54](https://www.kentype.pl/admin/files/MTcat_Final.pdf#page=28) helped judge how a small upper opening and substantial lower return can keep the centre firm. That is a visual observation about printed figures. The curves here use Intreccio’s own bowls, stress and proportions. The reference gives no evidence about the original construction method.

### Following the lower turn of t

Use `python workshop/query.py users 'Family.json#profiles#t return.Display.Regular'` to follow a change through the plain letter, marked forms, ligatures and related symbols. Start with the flanks below the crossbar. The foot in a fused ligature can be on the same contour as an f. The resolver checks the direction of the terminal cut and follows the outline across its seam to find exactly one return.

The outer and inner curves each meet their shaft tangentially. Two cubic arcs on each side share a horizontal tangent and matched curvature at their low point before rounding to font units. The cut itself stays sharp. The positions of the crossbar and both upper edges remain local. Profiles marked `fitted` on their bindings take the low point, thickness, reach and cut from the existing reduced or alternate drawing. To change the bend on those forms, edit the shared profile. To move a mark, edit its placement.

Subhead and Display use separate profiles. Display holds the shaft straight deeper into the turn, then rises to a short cut modelled on its own c and e. The upright cut measures 11 by 10 units in Regular and 18 by 17 in Bold. In upright Body and Caption text the bend keeps its earlier shape. In both italic weights the main t uses the [writing construction](Italics.md), with heel landmarks shared with i. Fit the joined, reduced and mathematical turns at their own scale. Check the turned, circled and parenthesized forms with the plain letter.

On the two Display italic superiors, `fit_shaft` limits the inclination of both stem edges using the original left flank. A straight extension at the full slope put the foot of ᵗ into the bowls of Q, Ø and Ǿ when kerning was disabled. Keep the common raised profile and check those pairs with kerning off and on.

Caption Math also retains the native, more open turn in its eight script and nested-script t forms, four alternate weights and the t in the peseta sign. These use the original shared master contours directly. Body, Subhead and Display Math apply the revised profiles to those same sources. The optical tests compare Caption to the master and the other two cuts to Body for these 13 forms. Propagation probes exercise both upright and italic Display, Subhead italic and the shared script italic.

## Check a revision

1. Save an extracted comparison build with its `otf` and `web` directories. Record the profile, the intended visual change and the user list before touching a shared input. For consolidation alone, require an unchanged rendering and compare outlines, advances, layout and hashes separately.
2. Change one source, rebuild and compare. Run `python tests/components_check.py build ../previous` for an edit that should preserve advances and the original layout outside the specifically permitted adjustments. Inspect the immediate neighbourhood of every moved edge and each receiving word or equation.
3. Run `python tests/propagation.py work/probes.json` to exercise live profiles and their reverse users in memory. Add a probe for a new kind of relationship. A change in the number of equal contours can result from a new join. Record the optical reason for each separation in the change notes.
4. Check the new `catalogue/divided.json`, `combined.json` and `profile-users.json` together. Rebuild the readers against the saved baseline. Keep pending decisions separate from validated drawing identities. The [CSV transfer procedure](../review/README.md#carry-pins-across-a-design-change) keeps original coordinates available for the next review.

The independent checks below use the workshop requirements and the system Cairo and FreeType libraries. The fields, raster and pair passes are expensive. Keep the output for each revision in a separate directory.

```sh
python workshop/sweep.py build/otf work/sweep 3
python workshop/fields.py build/otf work/fields 1.5 3
python workshop/raster.py build/otf work/raster --jobs 3 --grid 5
python workshop/pairs.py build/otf work/pairs 3
python workshop/contacts.py build/otf work/pairs
python workshop/counters.py build/otf work/counters.csv
python workshop/attachment_paths.py build/otf work/marks
python workshop/connectors.py build/otf work/joins
python workshop/fit_spacing.py build/otf work/refit.json
```

The independent contour sweep includes closing edges. The standard reader build adds normal probes and several windows of accumulated turning. `relative.csv.gz` records the distance from a sample to the width probe. A negative distance marks the fallback scale of 40 units. Opposing turns, close pair projections and thin bridges call for inspection at their locations. A deliberately pointed cusp or two disjoint strokes sharing an x range can trigger them.

`src/Clearance.json` holds additional fitted pairs in a separate lookup. The refit tool removes that lookup from a temporary copy and measures again. Compare the expanded pairs, including their amounts, since class member order may differ. Inspect `kern` disabled and enabled, and test the original ligatures and reduced forms. The lookup has no effect on single advances. Changes to `tests/fonts.sha256` are a separate release decision.

## Additional shared drawings

| Construction | Shared input | Optical decision |
| --- | --- | --- |
| Circled A–Z, a–z and reversed capitals | In `Family.json`, each letter has a live optical donor. `figures.py` takes the extrema of the real curves and measures the centre of the receiving frame. The same adjustment serves the solid and reversed forms. | Consider the apparent mass of the upright, bowl and aperture. Check the upper and lower white wedges against the rim. Compare the dot below and roof of a Vietnamese counterpart when available. Let an overhanging hook, ear or tail project a little. Give the tightly fitted R and K room at the foot. |
| Copyright, copyleft, registered and sound recording | The C and its compensation reflect together. The R uses the circled R target. The open P in U+2117 follows the optical cap. The alternate closed P takes its bowl from the small cap. See `motifs.py`. | A narrow italic surround still needs space at the end of the diagonal. Keep the two P counters distinct and respect the original diameters. |
| Script m | `scriptShoulder.Bold` and `scriptReturn.Bold` in `Design.json` govern six local drawings. | Share the entry direction and the exit into the long downstroke. Keep the interior arch, baseline, receiving stroke, optical stress and script-size weight local. |
| Vietnamese Ơ and Ư | `Horns.json` supplies the terminal and the plain donor. `horns.py` locates the return on the oval or the top of the shaft and grafts the horn. One change reaches all five tones and the unmarked base. | The return may run into the serif, its bracket or the rising side of the oval. Keep the bowl and counter of this size. Preserve the angle where the horn branches. |
| Raised italic stems and capitals | `letters.py` takes the entry and heel of raised n for i with the dot of j. Raised B and R share an upper bowl. Project the diagonal arms of K from the same fitted edges. | Keep B’s waist and R’s descending leg independent. F uses a shorter arm. Only the expanded Caption bowl needs the extra spread. The offset of the dot follows the lean. |
| Monospaced b, p and q | The descent comes from `counter.MonoStem`. Two separate reaches join the opposite sides of a stem. | The straight wall must stay parallel. Preserve the weight of the stem and the direction of the next curve. |
| Horizontal braces and arrows | `brace_rules.py` builds level connector surfaces and long returns. `arrows.py` uses shared shaft and head geometry. | Preserve the assembly axis and overlap, fit the point to the head and keep each head distinct. Verify both the short variant and the longest composition. |

### Optical references

- [IxDF, Type Anatomy](https://ixdf.org/literature/article/what-is-type-anatomy) supplies the vocabulary for distinguishing a terminal, a serif, its bracket and a counter. Use the shape of the negative space as evidence when a smooth edge and a deliberate corner meet.
- [Adobe, Designing Multiple Master Typefaces, printed p. 19, figure 2–13](https://adobe-type-tools.github.io/font-tech-notes/pdfs/5091.Design_MM_Fonts.pdf#page=25) compares Minion settings at a common small size. The difference in openings is a useful check on whether a small-size counter survives. Compare letters at the same em and at their intended sizes before changing a local throat or thinning a serif.
- [Adobe’s Minion specimens](https://fonts.adobe.com/fonts/minion) and [examples in use](https://minion.typekit.com/usage/) provide reading-size context for contrast, spacing and the individuality of italic. The evidence is visual. The source geometry and every donor in the construction table above come from Intreccio.

### Single accents and mathematical layout

The `mark` feature installed by `src/math_accents.py` handles single above or below marks in ordinary Unicode runs using a Math font. The base’s MATH axis is used for top accents when present. The placement protects neighbouring ink after pair adjustments. An extra allowance is possible only when both neighbours occur in the run and each has at least 49 units of space on the receiving side. Projection is limited to 37 units. The remaining 12 units protect the neighbour. At a run boundary the normal limit applies. A mark stack, an already decomposable base or the annuity symbol U+20E7 keeps its previous route. For extensible accents and formulae use a MATH-aware layout engine.

The italic raised i and n share an entry. `src/clearance.py` derives the optical i pair from the corresponding n pair at build time. Check advances and the shifted ink independently. To inspect changes in class expansion, run `python tests/clearances.py build/otf`. Inspect `anchors.csv` together with real shaped output. The table describes available positions. The surrounding run determines whether they apply.

### Very shallow slopes

The heavy alternate upright and italic Π have a one-unit fall across their top edges. The two feet of the upright and the inner divider of U+2B19 also fall by one unit. A long straight connection could overflow the FreeType 2.13.2 grayscale renderer at large sizes. Additional collinear points had a measurable cost at small sizes. One cubic per affected edge now preserves the endpoints, extent and signed area of the old run. Both coordinates remain monotone. The maximum vertical departure is below 0.194 units. The horizontal tangent at either end meets the same adjacent cut. The regular and script-size Π designs have level tops and retain their own construction.

Inspect `Family.json#profiles#shallow curve.Math`, the validation of the original ramps in `src/shallow.py` and the final glyphs in all four Math cuts. The reach of 43/64 was the first 1/64 increment to pass the 1,000 ppem upright Π control in that renderer. A field test checks the twelve users. Check the existing hints and rasterize again before changing the reach or its donor edges.

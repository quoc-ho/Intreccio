# Drawing the optical sizes

Each cut contains all four text styles and one math face. See [the package guide](../../readme.md#optical-sizes) for point ranges.

## What changes on the page

Compare *The office of Quảng Bình* in the [web proof](../../samples/Intreccio.html) at a common size. First look at the **h** against the **T**, then at the top of **f**, the small opening in **e** and the link and lower loop of **g**. Set the line in italic and compare how far the strokes reach beyond the body of the letters. Finally reduce the sample to 11 pixels. The extra white within and around Caption has a job to do there.

These are measurements of Intreccio Regular. Heights come from OS/2, advances from the fonts. The last column includes standard ligatures and kerning in HarfBuzz. All values are in thousandths of an em.

| Cut | x-height | Cap height | n | e | Space | The office of Quảng Bình |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Caption | 453 | 672 | 575 | 503 | 274 | 11415 |
| Body | 430 | 672 | 535 | 466 | 253 | 10637 |
| Subhead | 422 | 673 | 520 | 452 | 244 | 10345 |
| Display | 412 | 675 | 499 | 432 | 232 | 9936 |

**Caption.** The lowercase fills more of the cap height. Stems stand farther apart. The eye of **e** needs room even with a sturdier bar. The arch in **n** changes direction sooner near the join, and the serifs stay blunt at small sizes. The bowls of **a** and **g**, the crotch of **k** and the opening above the bar of **A** were considered separately. The italic keeps its long downstrokes. Vietnamese double marks have more vertical clearance. In bold the counters need a little more protection than the stems.

**Subhead.** The longer ascenders and more compact fit bring out the rhythm of short lines. The smaller eye, the curve approaching the tongue of **e**, the shoulder of **r**, and the weight through the **s** spine retain enough substance for a heading in a book. This cut has its own positions for hooks, dots and tones.

**Display.** The extra distance from x-height to ascender gives the arches and tall strokes distinct roles. The outside of the bowl and the counter have separate stress adjustments. Look at the upper and lower bowls of **g**, the slope of the entry into **h** and the return of the italic **f**. The bold keeps substantial verticals as the fine strokes taper. The stroke ends of **C**, **G** and the tail of **Q** retain their Intreccio construction.

**Related letters.** The arches in **Th**, **fh** and **ffh** were considered with the single **h**. The same contour pool serves accented bases, ligatures where parts coincide, Greek and mathematical letters, including italic variables. A matching **ℏ** starts with the new italic **h** and uses the vocabulary of the barred **ł**. Both bar options retain the advance and accent attachment of that **h**. The reduced math alphabets have their own optical corrections. Where the letters share construction details with the text cuts, the same changes in curvature and terminal shape extend to those smaller forms. The extensible constructions and MATH parameters retain their previous settings.

## Looking at Minion

The visual reference was [Adobe Fonts, Minion](https://fonts.adobe.com/fonts/minion). The [Minion usage guide](https://minion.typekit.com/usage/) sets out the roles of the four cuts. Figure 2-12 in Adobe’s [Designing Multiple Master Typefaces](https://partners.adobe.com/public/developer/en/font/5091.Design_MM_Fonts.pdf) provides a second, historical comparison of small and large drawings at a common cap height. The historical illustration and the current family are separate references.

At equal sampler sizes the capital heights gave a useful point of comparison. The small-size Minion sample had a more generous lowercase relative to the capitals, less empty height above the arches, broader proportions, more open spacing and firmer feet. In the larger cuts the stems grew taller relative to the bowls, the crossbars became more delicate and the spacing closed up. The upper join and head of **f**, the link between the two bowls of **g**, the wedge at the ascenders and the italic exits changed character. The dark strokes of the bold retained considerable weight. With accents in the line, the distance from the shoulders to the marks mattered as much as the size of the marks themselves.

A second comparison used **PBRA nHm AVW abegon** at 72 pixels and **PBRAnHmVOe** at 120 pixels in the Adobe Fonts sampler. Keeping the test size fixed made it easier to separate a change in the drawing from simple enlargement. In Minion Pro the light part of the bowl reads as a continuous stroke into the stem. As the size increases, the broad curve around the inner corner shortens, the fine diagonal approaches the weight of the crossbars, and less ink gathers where strokes meet. The dark side of the bowl still carries the weight. The same progression is visible in italic, with a different balance between the arch and the rising diagonal.

A further pass at 120 pixels concentrated on **AVWM BPDR HI**, **HIEF LTKX ZY** and **ilnhgk rjft va**. Look at the very short end of the V against its inner angle. It takes little more than a straight cut to make the vertex look sharp. In the large cuts the left serif of P seems to continue through the stem into the roof of the bowl. The ends of H and I look lighter than the crossbar of H. The ear of g and the curved exits in italic still carry a strong change of direction. The relationship between the cross strokes of f and t gives the eye a horizontal reference against those curves. These are visual readings of the Adobe sampler at a common size.

Those observations informed the questions to ask of Intreccio. The proportions, control points, spacing, anchoring and hints here were developed from Intreccio’s own masters and proofs. No Minion font data, traced contours or sampled coordinates are used in the sources or build.

## The upper joins and the weight of the diagonal

Follow the top of **P** from left to right. The outer serif and the first part inside the counter now belong to one weight class. A level stretch precedes the bracket of the serif. In Subhead the stem still turns through a short curve on the inside. In Display the two strokes meet directly. **B**, **R** and **D** use the same construction with different lengths of level stroke before each bowl turns down.

In Display Regular the left serif of **P** measures 18.3 and the roof of the bowl 18.9 units. For **B** both measure 19.0. In the four Display styles the greatest difference for any of the four letters is 1.1 units, down from 8.3. The left samples span 7% through 46% of the projection of the serif, clear of the bracket. Compare them with the inside sections described below.

The external apex of **A** and both lower points of **W** use the same construction as the foot of **V**. Extend the existing diagonal edges until each meets a short horizontal cut. **Λ**, **Δ** and the small capitals use that construction with their own widths. The **A** in each size now has a triangular counter. Upright **v** and **w** share the straight finish. The italic lowercase keeps its pen turns. Repeated feet on the upright stems use matching handle lengths, and the recurring ascender and shoulder wedges have separate slopes. The shapes of the ear of **g**, the curved shoulders, the italic exits and the end of **M** provide a check on how far to carry the change.

Measure **A** perpendicular to its left edge on either side of the crossbar. The two readings should agree within the rounding of the design grid. The opening above the crossbar and its junctions with the diagonal have separate drawings. The reference for the last step is the thin part of the **n** shoulder. The spacing around the thin diagonal is particularly visible in **VA**, **WA**, **FA**, **PA** and quotations before **A**. Accented and small-cap forms use the same spacing correction when the clearance permits it.

| Regular | A below bar | A above bar | n shoulder | P join | B join | H bar | H stem |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Caption | 55.8 | 55.5 | 31.4 | 31.9 | 32.0 | 50 | 104 |
| Body | 53.1 | 52.7 | 22.1 | 23.9 | 25.0 | 44 | 99 |
| Subhead | 36.8 | 37.3 | 19.8 | 22.9 | 23.0 | 37 | 98 |
| Display | 22.8 | 23.3 | 17.6 | 18.9 | 19.0 | 25 | 95 |

Run `python tests/modulation.py --measure` to reproduce the table. The Display A diagonal and n shoulder differ by more than the original target in three styles. See [the regression policy](../../tests/readme.md).

Values are measured on the compiled outlines in thousandths of an em. **P** and **B** are the average of four vertical sections, 18, 26, 34 and 42 units inside the counter from the extrapolated right side of the upright. The **n** measurement follows the normal to the inner curve of the shoulder. The text advances are retained except for Đ, Ð and their small capitals in Subhead and Display. Their widths now follow D plus the extra space needed to the left of the cross stroke. Start with the pair adjustments for D and H when editing those letters or Ħ. Check the clearance of each projecting stroke separately. Related characters use the shared paths, including Greek capitals and the full-size mathematical alphabets. In the two larger math fonts the accented M, m, N, n and X in Latin Extended Additional now use their plain letters with the appropriate marks. The regression test checks those outlines after compilation.

## Checking the sweep

In a large **B** follow the outside of the upper bowl from the crown to the right extremum. The two cubic segments share a tangent to within the precision of the design grid. Also check the change in curvature at their common point. Two accurately aligned handles can still produce an unexpected flat spot if their lengths differ too much for the local turn. The regression test evaluates both one-sided curvatures directly on the compiled cubics. For an independent check, measure the thickness along successive normals to the outside edge.

The top of the upright **W** begins with a horizontal return. There should be no step under the left serif. In the small capitals inspect the white intervals between all three serifs. At the baseline both feet meet one level. Keep their bottom alignment in the same horizontal hint when editing the drawings.

Follow the inside of each upper serif from the shelf to the diagonal. A shared tangent can hide a flat spot. In Display Regular the old left turn reached a local peak in curvature, flattened at the knot, then tightened again. The right turn changed curvature abruptly while keeping the same tangent. The revised curves turn progressively through one main bend. Each size keeps its own bracket depth and serif thickness.

The head of **l** turns from the stem through a short cubic into a longer, shallow curve. The two curves meet on a horizontal tangent at the original height. In Regular the turn spans 12 × 15 units for Caption, 10 × 13 for Body, 9 × 11 for Subhead and 8 × 9 for Display. These are horizontal and vertical spans measured from the upright edge, not radii of circular arcs. The ascending strokes of **b d h k l** use the same turn within each style. Upright **i j m n p r** share that turn with a steeper approach from the left. Both heads on **u** have a lower rise and a broader turn.

In italic, align the first handle with the inclined stem. The two steeper raised forms of bold italic **b** and **h** share their own entry. The flowing italic forms of **n** and **r** retain their different construction. The script and scriptscript alphabets in Math continue to share their sources between cuts.

## Mathematical primes

In a LuaLaTeX proof of `$f'$` the choice of prime changed with the size of the formula. With the tested settings the 7.5 pt sample used the scriptscript form, 10 pt used the script form and both 16 and 28 pt used the default form inside the superscript. That last combination had reduced an already small drawing a second time.

The minute, double, triple and quadruple prime now repeat a single 226 × 448 drawing at intervals of 244 units. The reversed signs use its reflection. The three size records share the contour. The scriptscript base sits five units lower. The change is confined to the math faces. This also changes how the bare math glyph sits on a line when shown outside a superscript. Use the text faces for running punctuation.

The LuaLaTeX package identifies an isolated prime in a superscript on a variable, including a simultaneous lower index. It aims for an ink top of 684 units or 64 units above the variable, whichever is higher. Limits on displacement, clearance and nesting temper the adjustment. A composite superscript such as a sum stays in its usual position. A separate correction moves the upper attachment on mathematical italic iota 13 units left and adds 44 units to its upper-right math kern. This keeps accented iota and its scripts apart even in the test without the package. The superscript shift constants are unchanged.

## Source format

The three folders in `masters/` contain editable cubic drawings. The compiler resolves each against the corresponding Body master in a temporary directory. There is no optical scaling pass at build time. The ordinary family compiler then writes the CFF and layout tables. Building never rewrites a master.

* Each `paths.json` is a pool of closed paths shared across the five faces of one cut. Coordinates are absolute within a local frame. The commands are M, L, C and Z. The path key describes its first use. Search all five glyph files for the key before changing a shared contour.
* Each `glyphs.json` entry contains the advance, left bearing and a list of `[path key, x, y]` placements. The prefix `opt/` selects the cut’s pool. A missing glyph entry inherits Body. To change just one occurrence of a part, give it a new key and point that occurrence to it.
* `hints.json` gives stem edges, widths and masks in the family compiler’s format. Update mask offsets and command counts when inserting or deleting segments. `settings.json` supplies the CFF private dictionary, naming and OS/2 overrides. The point ranges use a lower inclusive and upper exclusive limit. Body metadata is unchanged.
* `kerning.json` describes changes to the existing pair lookup. Each row is `[left glyphs, groups]`. A group is `[signed adjustment, right glyphs]`. The adjustment is added to the Body value, or to zero for a new pair. A resulting zero removes the pair. Keep groups disjoint within a row.
* `anchors.json` addresses text anchors by role, glyph and class. Roles are mark, base, mkmk and stack. The two text files for math bases and marks cover mathematical characters in text. The Math overrides include accent attachments, italic corrections, corner kerns and constants.
* Character mapping, substitution lookups, licensing and credits are inherited. After introducing a new glyph or feature in Body, check whether it needs a new entry in each of the three cuts. A changed Body drawing does not automatically replace a cut’s independent drawing.

## Screen alignment

In upright **ffi**, the two arches meet at a smooth, shallow turn. The rising edge of the second arch keeps its alignment as it crosses the join. The full-size mathematical ligature uses the Regular drawing. Check the terminal at fractional sizes as well. Forced automatic hinting can still separate the two arches at some origins.

Check the lower serif of **d** in Display against the corresponding mathematical letter. An earlier mask switched the reference between the bottom of the bowl and the foot. In Display Math at 42.375 pixels per em, the foot nearly disappeared. The revised drawings retain the alignment of the bottom of the bowl throughout the turn. Apply the same treatment to the barred and accented forms.

A mask change halfway along a thin curve can snap its two ends to different pixel rows. In Subhead and Display the alternate double small-cap S in italic now uses the same upper alignment as its single letter. For the oldstyle five the proportional and tabular figures use one consistent hint for the returning stroke. The superior u and the math asterisk keep a common vertical extent as the active vertical hints change. The same principle applies to the small modifier letters and the reduced italic z. These adjustments affect CFF grid fitting only. A renderer that forces its own automatic hints may give a different result.

In **Q.superior** the tail reaches much lower than the base of the bowl. Align those two strokes separately. The lower bowl hint starts at the foot of the round stroke and ends at the bottom of the counter, with the same hints active throughout the letter. Test at 13 and 17 pixels, including fractional origins. For **Ƙ** in the two larger math cuts, a change in the lower right serif affected how the automatic hinter treated the ascending stroke. The earlier controls on that part of the serif gave the more reliable result.

### Following a stroke through a junction

Read the right arm and the descender of upright **y** as one stroke. In Subhead and Display the arm sets the weight. Carry that weight past the fork and open into the terminal only at the foot. The stroke is wider in Body and Caption. Measure perpendicular to the long diagonal, clear of the junction and the flare. The italic letter has a different construction.

The same test applies to the two parts of the italic oldstyle **4** on either side of its crossbar. Keep the tabular and proportional versions on the same contour. On italic **þ** check both open lengths of the stem against the portion inside the bowl. When simplifying these paths, keep the CFF mask changes on the corresponding strokes.

Run `python tests/stroke_balance.py --web` after an expanded build. It measures the compiled paths, including the slope of the lower edge of **y**, and checks reuse in accented text and math. The probes identify particular edges in these drawings. Review their indices if the point order changes.

### Natural sign as a lower index

In Caption the upper left stroke of a natural sign can come close to the outer tip of an upright gamma, especially in bold. The LuaLaTeX package checks the two facing outlines when the lower index of a variable begins with a natural, alone or directly followed by another glyph. It can add a small amount of horizontal space. The upper index and the vertical position of the sign stay in place. This check is part of the existing subscript spacing option. Explicit spacing immediately before or after the sign inhibits it. The correction is capped at 0.04 em to avoid pushing the sign across a stroke that wraps around it.

### Right arms and the first italic f

Use `masters/<cut>/brackets.json` for named path fragments within the optical path pool. Coordinates are relative to the attachment point and expansion uses the same rules as the Body endings. In Subhead and Display, upright v, w and y share the part under the right serif up to the vertical tangent within each weight. Preserve the slope of the arm below and vary the final cubic to meet it. When changing the opening also check the other edge, its normal width, the stem hints at the extremum, accented w and the reused mathematical alphabets.

Each italic weight has one first shoulder for ff, ffi, ffl, f_f_b, f_f_h, f_f_j, f_f_k and f_f_t. Body uses the central endings file. The smaller text, raised and script arms have their own fits. Keep their short returns open at reading sizes.

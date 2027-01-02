# Designing and maintaining Intreccio

Start with a word or formula at its intended size. Trace the selected glyph in [the review catalogue](../workshop/Guide.md) before editing a master. For package options see [Using the fonts](../readme.md). The [optical size notes](Opticals/readme.md) describe differences between cuts.

## Source map

| Source | What it owns |
|---|---|
| [Text masters](Intreccio/masters) and [math master](IntreccioMath/master) | Body placements, outlines, mappings, hint records, spacing, layout and font settings |
| [Optical masters](Opticals/masters) and [resolver](optical.py) | Caption, Subhead and Display paths and per-face changes to the Body master |
| [Shared](Shared.json), [Endings](Endings.json), [Turns](Turns.json) and [Serifs](Serifs.json) | Reusable contours, local paths, translated curve sequences and parameterized brackets |
| [Component placements](Components), [fragments](Fragments.json) and [resolver](components.py) | Per-face contour replacements and reused fragments, including mask and bearing adjustments |
| [Design](Design.json) and [construction methods](design.py) | Landmark-based runs with explicit bindings, scoped by design role |
| [Crossings](Crossings.json) and [stroke construction](crossings.py) | Profiles, forms and placements for intersecting strokes and raised capitals |
| [Family bindings](Family.json) and [resolver](family.py) | Live donors, attached marks, figures, reduced serifs, rules, rings, enclosed forms and paired punctuation |
| [Additional clearance classes](Clearance.json) and [writer](clearance.py) | Additional pair positioning for the fraction slash and selected close neighbours |
| [MathText](MathText.json) and [verifier](verify.py) | Shared text and math coverage and consistency checks |
| [Compiler](compiler.py) | Table construction, positioning, substitutions and CFF generation |

### Editing a shared shape

Every glyph starts as an advance, a left sidebearing and a list of translated paths. The order in the glyph dictionary supplies the glyph IDs. Keep these orders stable, including the order of attachments in a mark stack. The optical resolver materializes a temporary master for each additional cut. It inherits unspecified records from Body.

The compiler resolves aliases and expands local runs, applies component placements, evaluates named design bindings and constructs crossing glyphs in that order. The [family recipes](../workshop/Constructions.md) can then use the resolved drawings as donors and replace individual regions or the complete contour set. Some glyphs have a lower-level drawing superseded by a complete construction. Editing the superseded path may change another user while leaving the selected glyph untouched. Check the active route and the reverse list of users first.

A replacement can change the number of operators even when the ink looks identical. Recalculate the mask positions, inspect the implied closing edge and compare both horizontal bearings. Review changes in composed glyphs, math alphabets, script levels, marked ligatures and encoded alternates. Compare the resulting text at its intended size, including under the renderer and hint settings where a defect was first observed.

### What to preserve

1. **The line comes first.** A beautiful curve that produces a dark knot in a 10-point word needs another pass. In an unfamiliar formula the distinctions between letters also matter. Test `l I 1 ℓ 𝓁`, `ο o 0`, `v ν`, `φ ϕ` and `ρ ϱ` in plausible contexts. Some related forms intentionally share a drawing.
2. **A steady hand with local variation.** Keep the rhythm of the main strokes, the shape of the counters and the direction of the stress. A shoulder can lean away from the stem. A foot can be shorter where two serifs face one another. The variation should have a visible reason.
3. **Economy with breathing room.** Close gaps that split a word into pieces. Leave the throat of an arch, the mouth of a letter and the space around a mark open. One pair may need tightening while the next needs loosening.
4. **Reuse by function.** Identify the native part that performs the same job. Reuse a complete drawing if it fits. Share a shorter run when only the entry or exit agrees. Give optical sizes and structurally different letters their own solutions.
5. **Keep changes attributable.** Preserve a control build. Change one cause at a time. Keep unrelated advances, glyph IDs, character mappings, style choices and layout behavior stable. A broad change needs a correspondingly broad proof.

## Studying a reference

Start with a question narrow enough to answer from a specimen. “Where does the thin stroke of η begin to thicken?” is useful. “Make the Greek look like font XXX” gives no stopping point. Write down the defect in Intreccio first, including a word that shows it and a related word that already works. In general, apply what you learn from other fonts to improve the current font rather. Never simply copy the outlines of other fonts.

### Make the comparison fair

1. **Identify what you can see.** Record family, edition, weight, optical size, roman or italic, language, feature settings, source, page or URL and date. Check that the requested font actually rendered. A substituted Greek run or a synthetic italic can invalidate a comparison. Label unknowns. A public preview does not identify the underlying Bézier construction, hints or kerning values.
2. **Prepare two comparisons.** First set both faces at the same point size and line length to see their effect on the page. Then match the apparent body height to study construction. For Latin, multiply the reference size by Intreccio’s measured x-height divided by the reference x-height at the same initial size. Check capitals separately at matched cap height. For Greek compare the body of ο and nearby lowercase letters. For operators align the math axis and compare the intended styles. Keep the aspect ratio fixed.
3. **Read at three scales.** At paragraph scale, mark changes of color, rivers, conspicuous words and breaks. At word scale, follow the white shapes under arches, between letters and around dots. At enlargement, locate extrema, inflections, the onset of a flare and the angle of a cut. Return to the original size before judging the result. An enlarged low-resolution screenshot can suggest where to look but cannot prove a kink.
4. **Separate the variables.** Compare feature-on and feature-off runs in the same engine. Compare the same letters between neutral neighbors, then between difficult neighbors. When measuring slope, use two sections of a long stem above and below the shoulder zone, away from the serifs. For a diagonal, measure thickness perpendicular to the local stroke. For a bowl, follow both edges around the turn.
5. **Describe the relationship in words.** Record where a thick stroke accelerates into a thin one, which edge stays nearly straight, what controls the counter, and how the ending responds to its neighbor. Mark which parts are direct observations and which are hypotheses. With image-only evidence use relative descriptions or ratios. Do not invent font-unit precision.

At 96 dpi a 10 pt em spans about 13 pixels. Check that view at one image pixel per screen pixel. Use the larger rendering to locate the cause of an awkward gap. Compare fixed line breaks for local changes and natural reflow for reading rhythm. For a spacing change, overlay the two versions aligned on the first letter, then realign each letter at its own origin to separate movement from redrawing.

### What to look for

| Question | Useful controls | What the answer changes |
|---|---|---|
| Where does the pen appear to bear down? | `o e c` beside `n h`, then `ο θ ϕ` | Compare the axes of inner and outer curves. Shift the transition if the bowl is lifeless. Avoid uniformly thickening the entire loop. |
| What makes an ending feel related? | `a e c t`, `C G S`, italic `f` beside ∫ | Compare the last few stroke widths, the cut angle, the amount of flare and the white wedge just before the cut. Reuse the cut where the approach differs. |
| What makes a join feel effortless? | `n m h`, `Th`, `η π τ` | Follow the inside and outside tangents separately. Check the depth and width of the crotch, when the stroke gains weight and whether the stems remain distinct. |
| Is the apparent tilt consistent? | `minimum rhythm`, `η ι κ λ`, italic math variables | Distinguish the long-stroke inclination from the axis of a bowl, the angle of an entry and the sweep of a tail. Correct the part that drifts. |
| Is a gap really a spacing defect? | `noon nonono`, `osso cosmos`, `o’clock L’A` | Compare the minimum gap, the area above and below it and the sequence of gaps across the word. A narrow spot can coexist with a conspicuous hole. |
| What survives reduction? | `& i j ℓ`, `ể ễ Ễ`, `𝔢 𝔭 𝔪`, `𝔸` | Watch dots, counters, channels and hairlines at several pixel origins. Decide whether the remedy belongs to the drawing, an optical cut, the hint program or positioning. |

### Translate an observation into Intreccio

Use public specimens or material available for inspection. The reference provides a design question. Draw with Intreccio’s geometry. Do not trace silhouettes, extract proprietary outlines, fit control points to an image, import another face’s metrics or ship its previews. Keep a separate record of any actual source contributions and their provenance. The [origins](../readme.md#credits) and [notices](../OFL.txt) describe the inherited material.

| Reference used during development | Question worth revisiting | Intreccio’s answer and a failure to watch for |
|---|---|---|
| Adobe Caslon, particularly the `Th` joint | Can a joined capital retain the right-hand gesture of the free T? | Keep a small rise over the joint and a curved bracket underneath. Borrow the stem and flag from this style’s T and the shoulder from its h. A full second serif makes a lump. Erasing the rise leaves a one-sided bar. |
| Bembo Book and the family’s own ET Bembo ancestry | How much movement can related heads and exits share? | Compare `l b h d k` and `a e c t`. Share the vocabulary of cuts. Vary their placement with the counter. The lower exit of a and higher opening of e are both necessary. |
| Minion and Minion 3, Greek specimens | Where does the stroke turn, swell and release across a word? | Look at groups such as `ο θ ϕ`, `η π τ` and `ζ ξ ς`. Start from the native o and the rhythm of the h shoulder. Give the Greek letters their own joins and terminals. A common slant alone leaves the line mechanical. |
| Minion 3, accented text and punctuation | How is the space inside a stack or around a high quote distributed? | Nest the tone into the available space. Center the stack on the visible body of Intreccio’s letter. Fit both sides of the apostrophe and test the three-letter context. |
| Euler, STIX Two Math and Garamond-Math | What makes a mathematical alphabet or large sign recognizable when reduced? | Keep script movement, double-struck channels and operator structure distinct. Use Intreccio’s weight hierarchy, local cut angles, axis and surrounding spaces to relate them to the text. |

**A working experiment.** Suppose the top of *h* in *Th* looks heavy. Compare the ligature to the separate letters with `liga` disabled. Mark the left flag height, the right crest, the h stem and where the inner curve leaves the crossbar. Make one trial that changes only the inner bracket and one that changes only the facing feet. Hold the advance fixed. Read *Thin, Then, Theorem, Thương* and *Thị* beside *thin, human, office* at 9, 10 and 12 pt in all four styles. Reject a formally symmetric top that makes the ligature look darker than the neighboring word. If only one hinted rendering has the dark join, inspect the masks before redrawing.

## Drawing the family

### Weight and direction

Regular sets the color of the page. The stems of *n* and *m* are about 79 units, those of *h* about 80. The family gained small amounts of downstroke weight and stronger rising strokes at the arches because the joins were fragile at low resolution. Protect the white under the shoulder. If a junction vanishes at reading size, put weight where the thin stroke enters the stem. A uniform offset changes both counters and makes crossing strokes disproportionately dark.

Italic is narrower, with its own entries, feet, turns and contrast. Check the long stems against the 10° axis, then cover the stems and look at how the curves move. The slant of the bowl, speed of the shoulder and diagonal of a terminal need room to differ. In the 1.4 Th ligatures, the T and h stems measure about 10.3° and 10.0° in Italic, 10.9° and 10.0° in Bold Italic. Straightening the capital to a common number would erase some forward movement.

Bold earns its weight in the main strokes. Keep the rising leg of A lighter than the descending one and leave air in *rn, rm, ri*. Watch both arches in *minimum*. In Bold Italic check that heavier entries do not close the eye of *e* or turn a row of arches into a single dark band. As a broad check on color, the 1.4 median ratio of bold to regular ink area over 52 Latin and 48 Greek letters was 1.38 upright and 1.35 italic. Compare similar letters individually before interpreting a median.

### Families of details

| Group | Relationship to keep | Optical check |
|---|---|---|
| `l b h d k` | Use the same ascender head and crest within a style and optical size. Match the underside to the local stem. Include barred forms, superior letters and the corresponding math cuts. | Compare *blind, behold, hidden*. A head can be aligned at the top and still look too heavy at the shoulder. |
| `i j m n p r u v w` | Keep related entries and dots. Look for `.start` in italic and `.entry` in upright forms where present. Upright d and u share the lower-right `.toe` with related forms. | Read *minimum, murmur, river*. Compare dot size and separation before and after a change to the stem. |
| `a e c t æ œ ft fft` | Share the final cut. Keep a’s exit low and the mouths of e and c open. In italic a and q the upper counter turns smoothly into the closing stem. | Check *react, creature, effect, cœur*. Inspect the small white notch before the exit. |
| `C G S` | Retain the softened upper-right points, C’s open lower cut and G’s bar. The G bowl has its own width. Use `CHead`, `SHead`, `SFoot` and their small-cap counterparts where applicable. Check cedilla forms. | Compare the point and the hollow beside it. The hollow needs a horizontal tangent and a plausible change in curvature on both sides. A sharp intentional tip and a kink in the following curve are different defects. |
| `n m h` and joined f forms | Keep each arch alive through the join. Match the shoulder and right exit after translation. Check *fh, ffh, Th*, the f head, the long ſ and the italic ĳ. | Look for a dark patch at the branch or a disappearing upstroke. Keep the two spaces under m balanced. |
| `x χ λ k N` | Keep the weight continuous where a curve leaves a diagonal. In italic x inspect the lower-right turn in both weights, all three math sizes and the corresponding text forms. | Inspect the silhouette in reverse contrast. Compare the inside and outside turns separately. A smooth outline on one side can hide a pinched stroke. |
| `T h Th` | `T_h.1` joins the style’s native T stem and flag to its h shoulder. Match the crest heights at both ends of T. The right crest retains a trace of the terminal. The bracket begins horizontally and turns tangent to the h stem. Facing feet in the uprights are shorter. | Overlay T and h separately at their own origins. Check the space immediately under the crossbar and at the feet. Follow the h into the next letter. |
| `Q`, small capitals and figures | Keep the two Q forms together in the right-hand classes for incoming kerning. Their tails justify different outgoing fits. True small caps need their own stroke widths, terminal cuts and accents. Maintain the rhythm of oldstyle figures within lowercase. | Try a preceding small capital and a following descender or dotted Vietnamese capital. Check tables for equal column advances and raised digits against punctuation. |

### Shared serif profiles

[Serifs.json](Serifs.json) separates the depth and side slope of a ledge from the curve joining it to a stem. The [resolver](serifs.py) expands integer points before the compiler expands ordinary fragments. Scope the profile by optical size, weight, posture and letter class. A diagonal on X can share its tip depth with W without borrowing the angle of its arm. The left and right shoulders of upright small-cap I and J share mirrored cubics, with separate lengths of straight shelf.

- A ledge token such as `^Body.Bold.small.head43:abcd x y width` places b at the first outer corner. The head runs left to c and a foot runs right. The two other points a and d are the inner corners. The values in the profile give signed height, first and last horizontal offset, and optionally a second signed height. A second height is reserved for directional forms such as sloped descender feet.
- Use only the letters needed for a one-sided ledge. An uppercase letter starts the path. An initial a written as `*` completes the preceding cubic. A suffix such as `/0,-1` adjusts the two horizontal offsets for rounding a sloped edge. It cannot change the depth.
- A bracket such as `~Body.Bold.small.head:TL x y` is placed at the projected intersection of the stem and shelf. TL, TR, BL and BR choose the corner. Each record gives width, height, length of the first horizontal handle from the shelf, and vertical displacement of the second control from the shelf. Preserve the tangent of the adjoining line when changing the profile.
- Inspect the complete turn in the built font. Compare the opposite end, a related letter, the accented and ligature forms, and the corresponding math alphabet. If the reach or depth changes, check the masks, clearance and small-size raster. Changing segmentation requires remapping command indices even when the visible shape barely moves.

### Repairing a curve

1. Locate the defect at reading size, then inspect the filled shape, the counter and the control polygon at high magnification. Find the corresponding point in the other weight and any smaller math drawings. Check the closing segment across `Z` as carefully as an explicit segment.
2. At a smooth join P, let A be the last control before P and B the first after it. The incoming vector `P − A` and outgoing vector `B − P` should point in the same direction. Test a small normalized cross product **and a positive dot product**. Parallel vectors pointing opposite ways indicate a reversal. Use the actual segment direction on a line. Preserve intentional corners.
3. Compare curvature immediately before and after the join. Collinear handles can still produce a flat spot followed by a bump. Move a handle along the tangent before moving the node. Look for abrupt changes in thickness measured across the stroke, little inflections and near-zero handle lengths.
4. To merge two cubics, preserve endpoints, outer tangent directions and intended extrema. Compare the curves by distance in both directions, sampling more densely near bends. Check the other edge of the stroke, bounding box, winding and hints after integer rounding. Reject the merge if it erases a purposeful turn or crosses a mask change that cannot be preserved.
5. Keep exterior contours counterclockwise and holes clockwise. Verify counter containment, self-intersections, crossings and the rounded leftmost ink coordinate. A control handle or the first on-curve point may lie outside the true extremum.

## Text spacing

**Diagnose the scale of the problem before editing a pair.** Read a paragraph at natural width and justified, then the target word in several surroundings. Repeat with kerning off. If most combinations on one side look wrong, inspect the sidebearing and shape on that side. If a whole word floats between neighbors, inspect the space. If the problem depends on the third character, isolate punctuation, a combining mark or a substitution. If the problem appears only at a few pixel sizes, inspect the raster first.

### The italic stems

Compare *il li ill lilies listless* and *still* in both weights. Measure each stem at the same heights. Fit a line to the midpoints of the ink between 120 and 300 units above the baseline. Extending the sample into the entry stroke of *i* or the foot of *l* biases the result. The straight parts of *i*, *l* and *u* agree within 0.03° of each other, near 10°. Their median horizontal widths are about 72 units in Italic and 106 in Bold Italic.

Look at the spaces between successive stems before changing the advance. The changes to *il* and *li* cancel in *ili*. Check the dotted, dotless and accented forms at small sizes. The CFF top ghost hint at 444 on the body of *i* keeps its alignment consistent when a dot or an accent is present. Check the last stem of *fi*, *fl*, *ffi* and *ffl* below the crossbar and inspect the joins above it at display size.

### Fitting words across cuts

Follow the post-substitution glyph names. In *fifty* the last contact is between `f_t` and `y` with default ligatures, and between `t` and `y` with ligatures off. Measure both. Compare *city yesterday* and *cities*, and *True*, *Trần*, *Třinec* and *To*. The closest point between two tips can conceal a much larger opening below them.

[Fit.json](Fit.json) stores the facing profiles in `textDeltas`. A key pairs an outgoing profile with an incoming one. A row contains signed additions for Caption, Body, Subhead and Display, in that order. A zero leaves the inherited fit alone. Projecting accents have their own limits, so the group after a capital T is narrower than the group after lowercase t. Keep the italic and upright solutions independent.

[fit.py](fit.py) combines these increments with the cut’s existing adjustments after fitting upright s. It rejects overlapping groups. A matrix zero consumes a match within its lookup, and later lookups can still contribute. For example, Body Regular `Tr` adds −40, −11 and −61 to give −112. The italic `Re` and `Ru` entries in `targets` specify final adjustments. The difference from the inherited result also applies to their relatives, retaining existing differences for accents and horns.

In mixed settings, distinguish `T r.sc` from `T r`, `T R` and `t.sc r.sc`. A full initial can reach over the following stem. The arm of a small T sits at a different height. For upright Regular `n.sc t.sc`, compare the top tips in *central* and *interest* before adding tracking. The two one-sided accent groups leave existing double-accent compensation alone. In bold, compare the upper serifs before `f.sc` in *snowfall*, *joyful* and *influence*. Horned U has a different exit.

A hook below the line still needs its clearance when an upper accent intervenes. Keep the small-cap ogonek allowances for descenders in `spacing.json` and related optical additions in `textDeltas`. The italic g loop has separate entries for f and for its ligatures. Their common contribution now lives in the mark-ignoring final lookup. The master retains explicit zero cells that protect precedence. Test *meaningful*, *kingfisher*, `ḡf` and `į́j`. For the narrow small capitals i and l after T, the two `narrowMarks` rows protect the usual accents and the wider overline.

[compact.py](compact.py) can put a thinly populated text row in a shared explicit pair set. One trailing zero matrix for those left glyphs restores every other second-glyph match, including class zero. The other matrices have disjoint left coverage. [verify.py](verify.py) expands the final lookup and checks the fallback coverage and prescribed values. Keep the storage choice separate from decisions about the drawing or the fit.

The specimen adds tracking independently. A positive `LetterSpace` can skip an entire discretionary run under Luaotfload 3.26. The short-label macro in [tracked-labels.tex](../samples/tracked-labels.tex) suppresses automatic hyphenation locally and preserves attached zero-width glyphs. Keep title text unmodified. Compare the actual PDF with the matching untracked OTF using [headers.py](../tests/headers.py).

For a separate accent over the following glyph, `mark_relief` selects upright pairs tightened in that cut. The sloping T has its own allowances in `italicRelief`, even where the original unmarked pair fits well. An optional second row gives the amount when the master’s three-glyph rule is interrupted. [compiler.py](compiler.py) installs `protect_entries` after the master’s mark kerning. It changes the leading advance under `kern` and leaves the anchor tables intact. A separate accent on T or a below mark on r can interrupt the older three-glyph rule. The `interruptedR` rows supply the allowance needed in those contexts. Compare plain `Tr`, `Tr̄`, `Ṫr̄`, `Tṝ` and `Tŗ̅` with and without kerning. Run `python tests/reading.py build` from the repository root after rebuilding.

The `stackedEntries` rows describe the overhanging side, route, following glyphs, top mark or group and four allowances. A mark on the first letter (`onFirst`) may leave a different opening from a below mark on the next one (`belowOnly`). Both can occur together. The `onFirst` route includes that combination. The `interrupted` route combines the two, and `all` adds the adjacent route. An `afterAcute` row protects the arm when an acute and a second mark follow r with cedilla. These longer routes precede shorter prefixes. The compiler rejects ambiguous coverage and shadowed rules. Inspect `Ty̦̅`, `Tỵ̅`, `Ṫı̅`, `Tį̅`, `ḟv̆` and `fḟv̆`. Keep any correction between letters distinct from a correction to the attachment of two marks on the same base.

### Contexts and features

- Fit a representative pair, then group by **the profile facing its neighbor**. The outside right edge of *o* works for many accented forms. The horn of *ơ*, slash of *ø* and acute of *ǿ* introduce exceptions. Include *ổì* and *ổĭ* before extending the same adjustment to tall following letters.
- For `o'clock`, `o’clock` and `L’A`, inspect the gap on each side of the mark, then the clearance between the outer letters. `punctuation.json` supplies `[left group, separators, right group, extra advance]`. The middle glyph receives the extra advance. Single high quotes also move horizontally by half the adjustment, rounded down. Check the straight and curved forms separately, then stops, low quotes, dashes, ellipses, guillemets, slashes and brackets.
- A three-glyph rule in `mark-kerning.json` adjusts the first glyph’s advance for a particular second and third glyph. Keep all rules for one first glyph together when splitting subtables. Compare precomposed Unicode (NFC), decomposed Unicode (NFD) and a genuinely separate mark that cannot compose. Normalization can make two spellings agree without ever exercising the attachment lookup.
- Test `liga` on and off with *Th, ff, fi, fl, ffi, ffl, ft, fk, fb, fh, fj, fft, ffk, ffb, ffh, ffj*. Check the pair on each **outside** edge after substitution. Include `swsh` on Q and the contextual fallback, `smcp` and `c2sc`, and the text alternates `ss02` for ß/ẞ and `ss09` for the question mark.
- Test all ten digits under `onum/lnum` and `pnum/tnum`, then `sups`, `sinf` and `dnom` with and without oldstyle and proportional settings. Verify the actual substituted glyph, the advance and alignment. The earlier failures of superscript 3 and inferior 1 were visible only in particular combinations.

## Languages and marks

### Vietnamese

Position an accent on the **visible support** of the base. For E, use the span from the main stem to the tip of the top arm, giving the projecting left serif less influence. Center the lower dot independently on the foot. Align the apex through *Ê Ế Ề Ể Ễ Ệ*. Repeat for A and O using those letters’ own shapes, then for lowercase, small caps and italics. A shared circumflex can need distinct placement. In italic *é ẻ ê* follow the top of the sloping bowl. The earlier e corrections of 28 and 31 units were specific to those designs.

In *ế ề ể ễ* and *ắ ằ ẳ ẵ* the last two parts are the vowel mark and the tone. Look for `viet.` parts and the `lc`, `uc` and `sc` variants. The acute, grave and hook nest to the right of a circumflex. The grave relates to the right slope. The shallower circumflex belongs under a tilde. Fit the low end of a tone into the hollow of a breve. Preserve the gap when moving a stack as a unit. Check that the dot below *ị ỵ ệ* survives and that the horn of *ơ ư* still clears the next letter. The crossbar of đ must also work beside a tall neighbor.

Check part placements for precomposed forms and anchors for combining marks. Keep base hints stable, check the lower ghost hint of the compound circumflex across tones, and inspect the hook in *ẻ* separately from the bowl. Recheck the matching upright forms in Math. Read *kể chuyện, tiếng Việt, trở về, nét vẽ, chữ viết, cửa sổ*. Stress *Tề, Vẫ, fề, ếh* and lines of *Ẳ Ễ Ở* below descenders at 10 on 14 pt. A comfortable accent stack must also fit the line above it.

### Greek

Read a Greek word between Latin words, then a Greek paragraph, then the same letters in a formula. Compare *ομοιότητα, μαθηματικά, λόγος, ρυθμός* beside *modulation, mathematics, method*. Watch the distribution of dark entries and light exits. Preserve the distinction between an isolated mathematical variant and the ordinary letter in a word.

- Start with the round group. Regular omicron takes its cue from the Latin bowl with its own fit. Italic ο relates directly to italic o. Compare θ and ϕ for counter shape and keep both openings of ϕ clear, especially in the heavier cuts.
- Follow the shoulder of η against h. Compare π with τ at the head, then ζ, ξ and final ς on entry and return. Let λ and χ turn into their diagonals smoothly. Check the upper counter of β and the joins of ω. Judge the long italic stems against 10° and the terminals against their neighbors.
- Trace `greek.` in [Shared.json](Shared.json) and `Greek.` in [Endings.json](Endings.json). Keep each serif full-size drawing consistent across the text style, its explicitly styled Unicode counterpart and Math. Fit sidebearings, top attachments and smaller math outlines separately. Corresponding shapes may have separate IDs for positioning.
- Check *ΓΑ, Υ Ύ Ϋ, ι ί ϊ ΐ, υ ύ ϋ ΰ*, both σ and ς, and *θ ϑ, φ ϕ, ε ϵ, π ϖ, ρ ϱ*. Preserve the Greek base in Ϋ and the space between the acute and the two dots. Run the [Greek checks](../tests/greek.py) for the four text styles, web versions and shared math drawings. The 1.4 repertoire covers monotonic Modern Greek. Full polytonic support remains outside that repertoire.

## Mathematics

**Reproduce the exact input.** Keep the document class, math style, chosen ranges, explicit spaces, macros, font paths and setup file in the first reproduction. Reduce it one variable at a time. Record the character, selected font file, glyph ID, optical size and position. Compare the same expression in direct Unicode, as a command and inside the user’s macro. A redefinition of `\mathsf` that uses `\text` will select a text family. Use `\symsfup{l}` to exercise a mathematical sans-serif l specifically.

### The lesson of ℓ

A warning naming `Intreccio-Regular.otf` identifies the face asked to draw ℓ. It does not by itself identify the macro that selected it. Plain `$\ell$` can use Math while an operator or a text-backed alphabet asks a text face for U+2113. Compare these in the document class in use and check the log with `\tracinglostchars=3`.

```tex
% Preamble, after amsmath and unicode-math
\DeclareMathOperator{\len}{\ell}
% Document
$\ell \quad \mathrm{\ell} \quad \len(w) \quad \overline{\mathbb Q}_{\ell}$
$\hat{\ell}_i^2 \quad A_{B_{\ell}}$ and text ℓ
```

Regular `uni2113` shares the two math contours, fitted at 419 units in text and 410 in Math. Check the top anchor over the loop and the bottom anchor under the descending stroke. The other text styles have their own fits. Distinguish script ell U+2113 from mathematical script small l U+1D4C1. Substituting one code point for the other loses meaning.

**When adding coverage**, inspect [MathText.json](MathText.json) and the actual installed `unicode-math-table.tex`. In table 0.8r, Math covers 2,437 distinct code points. All four text faces cover the 1,043 mathematical alphabet targets within the project’s 1,257-character text list. If the table changes, review the new character classes and where they are typeset. Add intentional mappings, append IDs, draw or reuse appropriate forms, fit them, hint them and verify desktop and web. A nonzero glyph ID alone does not prove the intended character appeared.

For the added text bases, `math-bases.json` stores three anchor pairs for above, below and overlay. In `math-marks.json`, `[class, x, y]` uses those anchors for classes 0–2. Classes 3 and 4 use the right ink edge for upper-right marks and the annuity sign. Preserve zero mark advances. Check actual mark attachment with a noncomposing sequence. Test ordinary, roman, italic, bold, bold italic and operator contexts with two nested index levels.

### Maintaining the alphabets

- **Serif alphabets.** Reuse the corresponding full-size text contours. Keep independent IDs where lookup by code point matters. Thirteen Greek capitals per serif style share Latin contours and hints while retaining Greek identities for spacing. Compare styled Unicode directly with the result of `\symup`, `\symit`, `\symbfup` and `\symbfit`. The optional setup routes `\mathbf` to math symbols.
- **Script and double-struck.** Keep the motion and open turns of the Euler-derived script distinct from the text italic. In 𝔸 the heavier inner right stroke must continue above and below the crossbar. Compare 𝕍, 𝕄 and ℝ. Preserve the light channel through each join at small sizes. Recheck the counters when increasing the dark stroke.
- **Fraktur.** Preserve the crowns of 𝔦 and 𝔧, white bands in ℑ and 𝔍 and fine returns in 𝔐, 𝔊 and 𝔭. Include the older Unicode positions ℭ ℌ ℑ ℜ ℨ. The 52 regular Fraktur letters have separate `.s` and `.ss` forms, wider by 22 and 42 units respectively before scaling. Strengthen a fine return locally. Uniform expansion can close the eye of 𝔢.
- **Sans, monospaced and dotless.** Test upright sans I, i and l with a follower. Keep the stems of reduced italic dotless i and j identical to their dotted partners. Check `dtls` under accents and `ssty` at both script levels. Preserve the 544-unit monospaced cell. Glyph book pages 234–236 pair the 114 added optical forms with their full-size models.

Inspect [math layout](IntreccioMath/master/layout.ttx) for feature coverage. Stylistic set numbers have different meanings in text. In Math, compare `ss01` double-struck alternates, `ss02` partials, `ss03` script capitals, `ss04` and `ss05` heavier forms, `ss06` barred ℏ, `ss07` round-ended integrals, `ss08` alternate script, `ss09` tilde forms, `ss10` h and ℏ variants and `ss11` larger signs. Check what actually substitutes in the chosen style. The `.altwt` opening delimiters for the heavier forms have distinct IDs for spacing while keeping the original outlines, widths and extensible parts.

### Which adjustment owns the gap?

| Symptom | Inspect first | Control to preserve |
|---|---|---|
| The d is too far from f in `df_x` | [Math pair spacing](IntreccioMath/master/spacing.json), final GPOS and the selected d and f | Keep the x fixed relative to f. |
| The x sits too far under f | `corners.json`, base `BottomRight` and index `TopLeft`, actual height and scale | Keep `df` unchanged. For an upper index inspect `TopRight`, `BottomLeft` and italic correction. |
| A hat misses the head of f | `accents.json`, base origin and the accent’s own attachment | Compare upright, italic, bold and bold italic. Check the unaccented base with scripts. |
| An isolated index fits but the next letter hits | Script advance, left corner, script origin, following glyph and `SpaceAfterScript` | Include the following letter in every proof. Avoid changing global space for one narrow glyph. |
| Both indices together are cramped | Superscript and subscript shifts, minimum gap, depth, actual box extents | Compare each alone and the same pair on unrelated bases before changing a constant. |
| A wide accent or limit hits only in a complex box | Inspect the final LuaLaTeX boxes and compare with the optional setup enabled | Preserve ordinary combinations, explicit glue and the behavior of the OTF alone. |

**Adjacent letters.** For a HarfBuzz probe set the buffer script to `"math"` after guessing properties and choose `ssty` values 1 and 2 for the reduced designs. See `verify_differential` in [the verifier](verify.py). In the earlier 1.4 reference the italic mathematical pair 𝑑𝑓 takes −173 units, then −161 and −154 in the two reduced designs. Literal upright `df` and 𝑑𝑡 both take zero. Plain `df` in TeX math can select 𝑑𝑓 before shaping. The head and tail of f meet different parts of g, hence 𝑓𝑔 takes −231 and 𝑔𝑓 takes −84. Store the full adjustment for a math pair in one effective lookup. Overlapping lookups can add in HarfBuzz while LuaLaTeX uses just the first. Keep the capital classes working for `VA`.

For `u1D451.s` retain both `u1D453.s` and `u1D453` as right-hand entries with the same value. One engine can see the substituted right glyph while another looks up the original character. Repeat for `.ss`. Only one entry should apply per pair. Check `df_x`, `a_{df}` and `a_{b_{df}}` in actual math.

**Attachments.** A corner is `[heights, values]` with one more value than heights. Empty heights give one constant correction. Check ink at the height where the index approaches, especially near a long tail. Full-size italic f has advance 622, top attachment 519 and lower-right correction −155. Its top attachment differs from upright f at 298, bold f at 300 and bold italic f at 530. Fit the hat to the head. For ℏ use the italic h structure and a bar related to italic ł. Keep the corresponding corners and accent positions aligned across the h family.

**A follower changes the answer.** Compare `V_{\symsfup{l}}` with `V_{\symsfup{l}}\Gamma`, then nest both. The sans l advances are 204, 256 and 270. At 70% scale the added 52 units buy 36.4 units in the parent. Moving the index origin by 12 more gives the following Γ 48.4 extra units in that setting. Inspect the distance from V to Γ as well as V to l. At larger point sizes LuaLaTeX can use a full-size drawing in the index. Adjusting only `.s` can leave the defect there.

## Operators and assemblies

### Keep the same hand at a larger scale

Set each sign in a formula, then beside its text relatives. Compare the dark strokes across the axis, the bracket under the serif, the counter and the approach to a terminal. Enlarge a display sign selectively so it carries a taller line without turning into a blot.

| Group | What to keep in the proof |
|---|---|
| ∏ ∐ beside H Π | The product’s uprights measure 92 across the axis with 30-unit serifs inline, 108 and 36 in display. Rotate the product through half a turn for the coproduct. Inspect the two joins and the gap between facing feet. |
| ∑ beside Σ Z | Give the lower arm more weight, check both right terminals and follow the change in thickness along the diagonal. Keep the inline combined sum and integral below the 1,300-unit display threshold. Confirm selection of both sizes. |
| ∫ ∬ ∭ ⨌ beside italic f | Relate the upper turn to f. The middle stroke is about 71 across inline and 95 in display. Reuse a single integral contour within each design. The repeated steps are 324 and 428, or 340 and 408 with `ss07`. Adjust translations, advance and hints together. Fit rings over the entire group. |
| ∩ ∪ ⋂ ⋃ ∧ ∨ ⋀ ⋁ | Compare paired heights, cuts, junction weight and optical centering. Check the smaller relatives on the axis and the large forms beside their limits. |
| + − ± ⊖ ⊝ ⊠ ≝ ≞ | Keep the intended connections and separations. Inspect tiny white cuts and the tilde gap in stacked relations. Match the small letters above equality to `d.ss e.ss f.ss m.ss`. |

### Integral spacing has three separate causes

1. **Sign and limits.** In `glyphs.json` check the ink bounds and advance. In `italic.json` check the correction. The ordinary inline values are 626 and 242, display 898 and 432. The alternate display contour integral has correction 392. A larger correction can move a lower limit under a ring or arrow. Inspect both edges of that limit and the following delimiter. Compare `\oint_i\{x\}` and `\varointclockwise_i(x)`, wide and narrow lower limits, upper limits alone, both, `\limits` and `\nolimits`.
2. **Operator to integrand.** Inspect the completed box and TeX’s automatic thin space. A lone lower limit can set the box width. The optional [LuaLaTeX package](../samples/intreccio.sty) considers the fixed automatic 3 mu glue in the outer list. It compares opposing ink in horizontal strips after limits are set. It can tighten a loose gap or open a crowded one. Keep the numerator, rule and denominator in the test. A short lower limit can hide a dangerous upper hook. Test `\int_{\prime}\frac1x` at 14.4 pt and `\int_{\prime}\frac{\mathbf{T}}x` at 20.74 pt with `ss07`. Compare roots and parenthesized terms before generalizing a fix to every box.
3. **Integrand to differential.** In `\int_a^b f(t)\,dt` the author supplied `\,`. A closer fit uses `\mkern1.5mu` here. Neither the letter pair 𝑑𝑓 nor the integral’s bearing owns this gap. Preserve explicit positive and negative spacing. Test an unrelated operator as a control.

Compare the stock OTF with the version using the setup. From `samples/`, the following lines go after loading `unicode-math`. Remove the `RawFeature` option for the ordinary design. Keep the font and helper from the same build. The helper assumes Intreccio Math is family 0.

```tex
\usepackage[manual]{intreccio}
\setmathfont[Path=../build/otf/,RawFeature={+ss07}]{IntreccioMath-Regular.otf}
```

To isolate a behavior, define the relevant switch **before** loading the package. `\def\IntreccioSkipIntegralSpacing{}` suppresses the integrand adjustment alone. `\def\IntreccioSkipAccentSpacing{}` disables the entire clearance callback, including the integral adjustment. Compare a wide accent with an upper script and a contour integral with a lower limit. The base letter’s corners cannot describe every accent above it.

### Delimiters, radicals and long bars

In [construction.json](IntreccioMath/master/construction.json) keep variant advances increasing, layouts reachable and connector lengths sufficient for the 26-unit minimum overlap. Test just below and above each transition, then with several extenders. Inspect seams, the weight of the rule, the axis and symmetry in paired delimiters. Compare a fraction, matrix, cases and tall nested radicals. Keep the 50-unit fraction and radical rules visually related.

For `\sqrt[3]{x}` and `\sqrt[n+1]{\frac{a}{b}}`, inspect the degree against the rising stroke independently of the top bar. The 1.4 kerns before and after the degree are 142 and −220, with a 59% bottom raise. If only very tall signs clip, compare PDF viewers and the actual box. At six em or more the setup can emit radicals and bars as vector paths with the original measurements. Use `\def\IntreccioSkipTallSigns{}` to compare ordinary font output. A viewer defect should not drive a change to normal-size radical proportions.

## Hints and rendering

**Start from the failed pixel size.** Save the renderer, font file, pixels per em, horizontal and vertical origin and mode. Compare native CFF hints with unhinted, light and automatic modes. Repeat at neighboring sizes and shifted origins. A thin join that disappears in every mode deserves an outline check. A stem jumping only under native hinting suggests a zone, stem or mask problem. A defect confined to an index may be in the selected optical drawing.

### Editing a hint record

1. Expand all parts and fragments in drawing order. Count every `M`, `L` and `C`, excluding `Z`. Store this count in `commands`. Review every glyph that owns the changed path. Moving an edge can invalidate a stem even if the count is unchanged.
2. Check `h` and `v` stem pairs against the positioned outline in glyph coordinates. Preserve intended ghost hints and the face’s own alignment zones and standard widths. The geometry pass expects 1–96 stems on an inked glyph. Empty arrays while drawing are temporary. Blank glyphs need no ink hints.
3. A mask is `[command position, kind, active stem indices]`. Count from zero, horizontal stems first, then vertical. Distinguish `hint` from `counter`. A changing hint program needs an initial mask at position zero. After inserting a stem, remap the indices. After merging segments, remap command positions and verify every `flex` still starts on the intended pair of cubics. Check for simultaneously active conflicting stems.
4. Rebuild and inspect the rendered word. Compare plain and accented forms with the mark hidden in a separate proof. The body should lock to the same rows. Keep the fork of y aligned while the descender follows its shape. On Regular small-cap G a single upper horizontal stem aligns point and shoulder. Check its accented variants separately.

## Translated turns and closing junctions

The development sources include a dictionary of open line and cubic sequences in `src/Turns.json`. The token `!key x y` translates one sequence by the given origin. Each pair in the sequence is relative to this fixed origin. The preceding contour command supplies its starting point. The expansion precedes CFF construction and contributes the same commands as the equivalent local path. The older ledge, bracket and ending tokens remain supported.

Use a common key when the local geometry and the role of the stroke agree within the same optical cut and construction. A match on the left edge alone does not establish that the right bracket should be shared. Keep a difference local when the projection, stem rake, stroke weight or available counter changes the intended turn. Keep the CFF masks aligned with the expanded command sequence when changing its length. The source checks require at least two uses of each shared turn.

Review both sides of the path origin. In particular, the implicit line from the final endpoint to the first point can be a short, unintended edge. An outline can also reverse twice inside one cubic even when the measured tangent jumps at both ends are zero. The denominator 5 and the hook of Eng have independent tests for those cases.

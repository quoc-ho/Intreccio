# Optical masters

Caption, Subhead and Display inherit unspecified records from Body. Each has four text faces and one Math face. See [optical sizes](../../readme.md#optical-sizes) for TeX ranges.

## Compare at a common size

Set *The office of Quảng Bình* in the [web specimen](../../samples/Intreccio.html). Compare the heights of **h** and **T**, the eye of **e**, the link of **g** and clearance above the accents. Repeat in italic and at 11 pixels.

Regular measurements are in thousandths of an em. The last column includes default HarfBuzz ligatures and kerning.

| Cut | x-height | Cap height | n | e | Space | The office of Quảng Bình |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Caption | 453 | 672 | 575 | 503 | 274 | 11415 |
| Body | 430 | 672 | 535 | 466 | 253 | 10637 |
| Subhead | 422 | 673 | 520 | 452 | 244 | 10345 |
| Display | 412 | 675 | 499 | 432 | 232 | 9936 |

- **Caption** has the tallest lowercase and most space around stems. Protect the **e** aperture, bold counters and stacked accents.
- **Body** sets the reference rhythm for paragraphs and the inherited drawings.
- **Subhead** fits more closely. Check the **r** shoulder and **s** spine against the longer ascenders.
- **Display** has finer crossbars and sharper joins. Check the two **g** bowls and the italic **f** return separately. Keep substantial bold downstrokes.

## Source format

[The resolver](../optical.py) combines [each optical master](masters) with its Body counterpart in a temporary directory. The compiler uses the resolved cubic paths directly.

| File | Editable data |
|---|---|
| `paths.json` | Closed M/L/C/Z paths in local coordinates, shared by the cut’s five faces. Search every placement before editing a path. |
| `brackets.json` | Named runs relative to their attachment point, expanded like Body endings. |
| `glyphs.json` | Advance, left bearing and `[path key, x, y]` placements. The `opt/` prefix selects the cut’s path pool. |
| `hints.json`, `settings.json` | Stem edges, widths and masks, CFF private data, names and OS/2 overrides. Recheck mask offsets when segment counts change. |
| `kerning.json` | Deltas against Body. Each left group has disjoint right groups and signed adjustments. A final value of zero removes the pair. |
| `anchors.json`, `math-bases.json`, `math-marks.json` | Text attachment by glyph, role and class, including math characters in text. |
| Math overrides | Accent positions, italic corrections, corner kerns and constants. |

Check [later construction steps](../../workshop/Guide.md#production-order) before editing a path. A cut can inherit a character mapping or substitution while overriding the drawing. Check all three optical masters after a Body edit.

## Stroke measurements

Run `python tests/modulation.py --measure` after building. Measure **A** normal to its left diagonal on each side of the crossbar and **n** normal to its inner shoulder. For **P** and **B**, average vertical sections 18, 26, 34 and 42 units inside the counter from the extrapolated right stem edge.

| Regular | A below bar | A above bar | n shoulder | P join | B join | H bar | H stem |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Caption | 55.8 | 55.4 | 31.4 | 31.9 | 32.0 | 50 | 104 |
| Body | 53.1 | 52.7 | 22.1 | 23.9 | 25.0 | 44 | 99 |
| Subhead | 36.8 | 37.3 | 19.8 | 22.9 | 23.0 | 37 | 98 |
| Display | 22.8 | 23.3 | 17.6 | 18.9 | 19.0 | 25 | 95 |

See [Display exceptions](../../tests/readme.md#display-exceptions) for the three approved differences between the **A** diagonal and **n** shoulder.

## Drawing checks

| Construction | What to check |
|---|---|
| **P B R D** | Compare the left serif at 7–46% of its projection with the roof inside the bowl. The inner join curves in Subhead and meets directly in Display. Check both tangent and curvature at the upper right of **B**. |
| **A V W Λ Δ** | Preserve the short horizontal cuts. Keep both **W** feet level and follow each inner return through its whole bend. Compare **VA WA FA PA** and accented capitals. |
| **b d h k l** | In Regular the turn into the head spans 12 × 15, 10 × 13, 9 × 11 and 8 × 9 units from Caption to Display. The heads of **i j m n p r** have steeper approaches. |
| **v w y** | Upright Subhead and Display share the right bracket within a weight to the vertical tangent. Fit the last cubic to the arm. Measure the fine arm through the **y** fork into the descender before the terminal swell. Check italic independently. |
| **Th fh ff ffi ffl** | Compare the shoulder with **h** or **f**. Each italic weight shares the first shoulder across joined **ff** forms. Preserve open returns in raised and script drawings. |
| **Đ Ð Ħ** | Allow for the cross stroke when adapting **D** and **H** pairs. Check Subhead and Display advances, also in small caps. |
| Italic old-style **4** and **þ** | Measure both exposed lengths on either side of the crossing. Compare tabular and proportional forms. |

Use `python tests/stroke_balance.py --web` for compiled junctions and related text and math forms. Revisit the probe indices if point order changes.

## Screen checks

- Inspect the **ffi** join at fractional origins. Forced autohinting can separate arches.
- For Display Math **d** at 42.375 ppem, check that the bowl and lower serif retain their alignment across mask changes. Repeat on barred and accented forms.
- Keep the returning stroke of old-style **5** consistent across figure widths. Compare the upper alignment of italic small-cap **S** and its double alternate.
- Align the bowl and tail of `Q.superior` separately. Test at 13 and 17 ppem with fractional offsets. Compare native CFF hints and forced autohinting.

## Mathematics

Primes share a 226 × 448 unit drawing repeated every 244 units. Reversed signs reflect it. The nested-script base sits five units lower. Check the actual script variant at 7.5, 10, 16 and 28 pt. For an isolated prime the package targets the higher of 684 units and 64 units above the variable, subject to nesting and clearance limits. Test simultaneous indices separately.

For Caption *gamma* with a natural sign as its lower index, compare upright and bold. The package can move the sign right by up to 0.04 em. Explicit spacing can suppress the correction. The upper index stays fixed.

## Visual references

The [Adobe Minion specimen](https://fonts.adobe.com/fonts/minion), [usage guide](https://minion.typekit.com/usage/) and figure 2-12 in [Designing Multiple Master Typefaces](https://partners.adobe.com/public/developer/en/font/5091.Design_MM_Fonts.pdf) informed comparisons at equal cap height. At 72 and 120 pixels, inspect **PBRA nHm AVW abegon** for changes in serif projection, bowl joins and spacing. Smaller sizes show a larger lowercase, firmer feet and more open counters. Larger sizes show finer crossbars and shorter joins. These are visual observations. All coordinates, spacing, anchors and hints come from Intreccio’s own masters and proofs.

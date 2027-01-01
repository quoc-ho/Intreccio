# Drawing the italic

Start with *minimum*, *titi*, *asks* and *Theories*. For a mixed setting, try
*Thistle*, *Nguyễn*, *tĩnh* and *tỉ số*. Compare the space under a shoulder
and beside a terminal before comparing the angle of a particular stroke.
Look at the capitals with repeated I, H, J, P and R. Check Q next to j and y.

## Where to edit

| Construction | Editable input | What travels with it |
|---|---|---|
| Writing angle | [Writing.json](../src/Writing.json), `axis` | Paired straight runs of i, j and t, their tangent handles, and the free end of the t bar. Only the parts that consume that value inherit it. |
| Entry and return | The cut and weight’s `entry` and `foot` in the same file | i and j share the folded entry. i and t share heel landmarks. Each receiver owns its reach and handle corrections. j keeps a descending hook. |
| Dot | The cut’s `dot` | i and j use the same oval. Position it in the receiving coordinate system before rounding. A dotless base never inherits the dot. |
| Spine | The eight named intervals of `s` | Both terminals, the crown, the inner bowl and the spine are visible in the catalogue. Keep the pressure change through the waist. |
| Joined f | [ligatures.py](../src/ligatures.py) and the joined f bindings in [Family.json](../src/Family.json) | Match the two edges under the bridge. The last letter takes a living exit or hook. Preserve the width, bridge and local shoulder. |
| Th | `Th.<cut>.<style>` in Family and [th.py](../src/th.py) | The level extension of the T bar, the two intersections and the ascending cut. The original feet, advance and h shoulder remain local to that ligature. |
| Capital and reduced axes | [inclination.py](../src/inclination.py), [italic_stems.py](../src/italic_stems.py) and the profiles in [Design.json](../src/Design.json) | Work from both exposed sides. Keep the width normal to the writing direction and preserve the vertical levels. Inspect all marked versions, ligatures and matching Math letters. |
| Alternate mathematical alphabets | Family profiles beginning with `math axis.` and [weight_axes.py](../src/weight_axes.py) | Project from the measured shaft family around a chosen writing level. Register the accent point and the script attachment on the same drawing. Use the corresponding Latin glyph for a real substitution. Greek forms such as gamma and pi have independent strokes. |
| Spacing | [Fit.json](../src/Fit.json) and [fit.py](../src/fit.py) | The authored numbers are effective pair adjustments. Resolve existing class and exception lookups first. Preserve exceptions for accent overhangs. |

The target for a straight italic minim is 10° to the right of vertical. J sits at
10.10°. In Bold Italic F and Y sit at 10.35°, P and R at 10.32°, T at 10.30°
and the lining 1 at 10.20°. Keep the shorter optical axes and the stroke
modulation under review independently of the `post` table.

Body Italic s illustrates the danger of assigning the stem angle to a curve.
The line joining its left terminal to the leftmost point of its upper turn
leans about 13°. Moving the upper turn farther left in pursuit of 10°
overfilled the upper bowl. Study 03 fixes that relationship. Preserve the
original c, including the shoulder and join of the lower turn. Its spacing
against a changed neighbour may still change.

## Finding the right owner

After generating a review, compare the list of design peers to the list of
actual descendants. Run from the repository root.

```sh
python workshop/query.py similar Intreccio-Italic/j
python workshop/query.py depends Intreccio-Italic/f_j
python workshop/query.py users 'Writing.json#Body.Italic.j'
python workshop/query.py users 'Family.json#profiles#Th.Body.Italic'
python workshop/query.py role IntreccioMath-Regular/u1D473.sb
```

In the comparison reader, search for the exact glyph name with a leading
equals sign. Choose a face and open **Parts**. A placement is a real transform.
A normal probe or the inferred continuation across an intersection is evidence
about the stroke. Changing that measurement cannot change the source. A shaft
can supply both sides of more than one interval.

A shared profile should change precisely its descendants. Make a temporary
perturbation well inside the permitted range. Test the nominal construction,
its derived glyphs, and controls with the same letter name but a different
owner. Retain notes explaining each deliberate exception.

## Visual references

All coordinates and measurements here come from Intreccio. External specimens
give visual evidence of contrast, spacing and proportion. They do not reveal
the original control points or how a foundry constructed a letter.

* [Minion](https://fonts.adobe.com/fonts/minion) and the
  [Minion usage specimens](https://minion.typekit.com/usage) provided the
  comparison for the restrained Th join and the balance of dark and light
  strokes. Follow the underside of the bar past the stem. An extra swell here
  makes a dark spot before the h arch begins.
* The four Minion Pro lines in
  [Keith Tam, figure 64](https://keithtam.net/wp-content/uploads/2019/08/tam-digital-typography-2018-08.pdf)
  and [Ilene Strizver’s optical comparison](https://creativepro.com/typetalk-optical-and-size-specific-fonts/)
  show the interplay of spacing, thin strokes and counters. Match the reading
  size first. Compare the intervals of *Minion* at equal height next. Let the
  smaller cut open the gap at the shoulder and thicken the return. At display
  sizes, let the thin side recede without thinning the entire downstroke.
* The H, m, f and g in [Adobe Technical Note 5091, p. 18](https://adobe-type-tools.github.io/font-tech-notes/pdfs/5091.Design_MM_Fonts.pdf#page=18)
  and the italic spacing examples on p. 53 show how side space and contour
  weight change together. These earlier multiple-master specimens are a
  separate comparison. They helped distinguish the change in round spacing
  from a change in the weight of a straight. Use independent decisions at
  each of the four cuts.
* [Adobe Caslon](https://fonts.adobe.com/fonts/adobe-caslon) and the
  [italic specimen](https://luc.devroye.org/Adobe-CaslonPro-Italic.gif)
  show a difference between a sustained shaft and a returning stroke. Keep
  the swelled ends in long s and f under separate visual control. A short
  run above a terminal need not set the angle of the full letter.
* [Bembo Book](https://www.myfonts.com/collections/bembo-book-font-monotype-imaging/)
  and this [printed specimen](https://www.behance.net/gallery/38367973/Bembo-Book-MT-Pro-Typeface-Poster)
  informed the counter space around c and s. Intreccio’s own c remains the
  control. The s revision opens the waist while leaving the ends decisive.
* The [IxDF anatomy guide](https://ixdf.org/literature/article/what-is-type-anatomy)
  gives the vocabulary for shoulders, bowls, brackets and counters.
  [Goulet’s actuarial examples](https://ctan.math.illinois.edu/macros/latex/contrib/actuarialangle/actuarialangle.pdf#page=2)
  clarify the clearance to the right of a duration. The Unicode charts for
  [CJK punctuation](https://www.unicode.org/charts/PDF/U3000.pdf#page=2) and
  [width variants](https://www.unicode.org/charts/PDF/UFF00.pdf#page=2)
  clarify the open and solid stops.

### Optical contrast

Compare H and n, then O and o, before looking at a line of mixed case. In
Intreccio the following ratios measure the thick and thin sides of lowercase
o. They use the 95th and 5th percentiles of accepted normal widths that reach
the other contour. The oblique stress gives the italic a different result.
The Minion comparison is visual. The available reproductions do not support
claims about numerical equality of stem ratios.

| Cut | Regular | Italic | Bold | Bold Italic |
|---|---:|---:|---:|---:|
| Caption | 2.49 | 2.16 | 2.81 | 2.64 |
| Body | 3.02 | 2.27 | 3.19 | 2.75 |
| Subhead | 3.56 | 2.46 | 3.66 | 2.92 |
| Display | 4.55 | 2.66 | 4.42 | 3.31 |

Caption needs the smallest aperture to survive low resolution. Body needs
enough ink at the floor of O to hold its colour in a line. In Subhead and
Display compare that floor to the head serif, the foot of I and the inner
returns of N and Ŋ. Those relationships constrain how far the thin strokes
can retreat. Keep the stress of the italic bowls and the opening on the
right of the capital P.

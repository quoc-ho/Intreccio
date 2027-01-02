# Release checks

Run `bash tools/ci.sh` after installing `tools/requirements.txt` and LuaLaTeX. Python assertions must be enabled. For development, `python build.py` followed by any individual command below uses the standard build directory.

| Command | Coverage |
|---|---|
| `(cd build && sha256sum -c fonts.sha256)` | Exact bytes of the versioned files in this build |
| `python tests/text_integrity.py build` | Text feature labels, language tags, tabular pairs, WWS, ligature carets, Vietnamese small caps and decoded CFF advances in all 36 files |
| `python tests/versions.py` | UTC fallback, exact tag and hash strings, safe TeX literals and the numeric WOFF2 header |
| `python src/verify.py build/otf` | Body sources, generated outlines, OpenType tables, math layout, anchors and shared shapes |
| `python tests/optical_sizes.py --web` | Optical mappings, math corner records and assemblies, shared forms, Greek and Vietnamese shaping and WOFF2 equivalence |
| `python tests/components_check.py build` | Compiled components and parameterized shapes across all cuts |
| `python tests/small_caps.py build` | Untracked small caps, mixed initials, Greek stops, ordinary pairs and uncomposed accents in all 32 text binaries |
| `python tests/headers.py build` | After extracting the release ZIP, compare small-cap glyphs and origins in both specimen heads and short labels against the shipped OTF. Allow 1.6 units for PDF rounding. |
| `python tests/reading.py build` | Effective text kerning in all 32 OTF and WOFF2 text files, including Th and ft, normalized spellings, accent contexts, opening quotes and italic R |
| `python tests/s_family.py build` | Upright s geometry, terminal cuts, fitted derivatives, advances, mark seats, hints, Math placement and propagation from 22 profiles |
| `python tests/enclosures.py build/otf` | Live donors, polarity, complete frames, placement and clearance |
| `python tests/horns.py build/otf` | Uppercase, lowercase and small-cap horn joins and their tone variants |
| `python tests/attached.py build/otf` | Joined below marks and independently shaped combinations |
| `python tests/placements.py` | Source placement and transformation checks |
| `python tests/raw_accents.py build/otf` | Unicode Math accent axes, missing and tight neighbours, protected stacks and annuity signs |
| `python tests/propagation.py` | Temporary profile edits, the exact set of affected users and restoration of every expanded recipe |
| `python tests/clearances.py build/otf` | Fitted pair deltas with and without the dedicated lookup, including Math |
| `python tests/feature_routes.py build` | Substitution paths through text and math features |
| `python tests/ligature_marks.py --web` | Ligature mark coverage, anchor positions and shaped sequences |
| `python tests/spacing_regression.py` | Expected GPOS adjustments after substitution in all text styles |
| `python tests/modulation.py` | Optical progression of stems and bowls, including accented math bases |
| `python tests/right_brackets.py` | Geometry at the right side of selected serifs |
| `python tests/stroke_balance.py --web` | Weight through y and oldstyle four junctions |
| `python tests/arrows.py build/otf` | Thirty-two MATH constructions per cut, all one-piece widths and connector edges, 16 standard and 19 adapted arrow cases at six label widths, ten wide accents in two styles, diagrams, scripts, fixed controls and PDF extraction |
| `python tests/selection.py build/otf` | Actual text selection around every optical boundary, document math choice, overrides, Body-only installation and ink intersections on operator probes |

The arrow proof uses `\xLongrightarrow` and `\xLongleftarrow` from mathtools 1.30 or later. On Ubuntu 24.04, mathtools 1.29 lacks both commands. In that case the proof asks LuaTeX for U+27F9 and U+27F8 directly with `\Uoverdelimiter`, sizing the arrow to the wider label. It checks the extracted symbols and widths in both loading modes. The CI log identifies which route ran. A missing command on 1.30 or later, or a partially available pair, fails the test. This compatibility code lives only in the test document.

The release job typesets the examples using the paths the ZIP will contain. It checks the guide and specimen for missing characters, overfull boxes and unresolved references. It verifies the linked contents and extracts the cover as a vector A3 poster. It reopens the ZIP and checks its contents against the files it packaged.

The release checks the Vietnamese memoir on page 5 for its title and closing line. On page 11 of Trama, the heat kernel uses both an enlarged opening parenthesis and a standard one after `\exp`. The release checks project each pair onto the baseline and require 60–220 units of clearance per 1,000 units per em. The near-black text check applies to every example. Each example’s running head and page number must link back to the contents.

The release also checks the six labelled double arrows on page 15 and both labelled single arrows on page 18. Each must be a visible, searchable variant glyph. The four edges of the double shaft are at 140, 188, 312 and 360 units above the formula baseline. The single shaft lies between 223 and 277. The arrow regression suite also compiles examples without the package. Three legacy mathtools fills require separate treatment, as described in the project readme.

## Extended mathematical spacing proof

Install both `tools/requirements.txt` and `workshop/requirements.txt`. Run a fresh build so that the package beside the OTFs agrees with the source. To reproduce the longer assessment independently of the short release probes, use

```sh
python workshop/math_grid.py build/otf work/math
python workshop/math_ink.py build/otf work/math
```

The first command sets 34,418 expressions in each Math cut with LuaLaTeX and `amsart` at 7.5, 10, 16 and 28 pt. The grid covers ordinary and sized fences, named operators, Latin and Greek pairs, mixed alphabets, stacked limits, nested scripts, primes, accents and large operators. Check the TeX logs and the PDFs together. Each cell has a zero-based index in `cases.json`.

The second command reads the PDF glyph positions, looks up the corresponding original CFF paths and approximates their outlines with short chords. Each cut has a CSV with the expression, glyph names, page, coordinates and measured gap in thousandths of the smaller local em. A negative number gives the negative square root of the intersection area. Inspect the smallest positive gaps as well. Side-by-side bearings, accent clearances and the internal spaces in an operator need different judgements. The program checks for complete grid coverage and exits on contacts. The test assumes LuaHBTeX CIDs match the source glyph IDs and excludes PDF drawing commands such as fraction rules. Recheck assembled symbols and rules on the printed page.

For another 15,472 settings per cut, test the Latin mathematical alphabets in pairs and next to delimiters. A single closing delimiter isolates an exit such as the tail on bold Q. Keep these grids in a separate directory.

```sh
python workshop/math_grid.py build/otf work/alphabets --alphabets
python workshop/math_ink.py build/otf work/alphabets
```

## Reference policy

`tests/fonts.sha256` is the approved binary reference. A build with `python build.py --version=unreleased` reproduces these hashes directly. For every other version, the release check validates the version in each font, restores the reference name IDs 3 and 5, CFF version, head revision and WOFF2 header in memory and compares with the same frozen hashes. The separate `build/fonts.sha256` records the actual files that ship. See [Build versions](../readme.md#build-versions).

The archived 2.0 tag has its own reference. The 2.0.2 release uses the same fixed internal label as the approved kerning build. Run `bash tools/ci.sh --version=2.0.2` to verify the release stamp against that reference. See the [packing checks](../workshop/Structural-audit.md) for the comparison with 2.0. Keep version fields out of individual master settings.

The approved list belongs to the drawing review. Packaging changes should leave it untouched. For a deliberate design release, compare the candidate against an extracted approved build with `python tools/review.py --before ../approved`. Review the full lists of changed glyphs and component users and the effects on text, math and spacing. Update the reference only after accepting the font change. The build never updates it automatically.

Three Display styles already exceed the earlier target for agreement between the left diagonal of A and the n shoulder. The modulation test reports those exceptions and accepts the exact existing pairs in design units, or measurements that meet the original target. It rejects any other out-of-range values.

| Display style | A below the bar | n shoulder | Original maximum difference |
|---|---:|---:|---:|
| Regular | 22.848 | 17.622 | <2 |
| Bold | 32.352 | 21.843 | <5 |
| Bold Italic | 31.007 | 25.086 | <5 |

Use `python tests/modulation.py --measure` for a table without assertions. The [review workflow](../workshop/Guide.md) supplies a separate, per-glyph construction catalogue and geometric measurements for visual review.

## Extended review

Run these extra checks when changing a shared contour, a terminal or an optical binding. Use the [workshop dependencies](../workshop/requirements.txt) and the generated reader under `work`.

```sh
python tests/design_probes.py work/design-probes.json
python workshop/bends.py work/after.pkl work/sweep
python workshop/flanks.py work/after.pkl work/flanks.csv.gz
python workshop/attachment_fit.py build/otf work/seating.csv
python workshop/ink_pairs.py build/otf work/pairs
python workshop/prose.py build/otf work/prose.csv
python workshop/prose.py build/web work/web.csv
python workshop/brace_assemblies.py build/otf
python workshop/stress.py build/otf work/stress.csv --cairo
```

Create `work/sweep` with the independent sweep and `work/pairs` with the pair scan in [Constructions](../workshop/Constructions.md#check-a-revision) first. The stress test includes very large bitmaps. Compare renderer versions and inspect the actual vector shape before adjusting a near-horizontal edge to work around a rasterizer limit.

`workshop/ledger.py` combines an inspection log with the machine inventory. Give each face a `coverage.json` under its PostScript name. The `screened` value lists inclusive GID intervals actually seen, one interval per proof sheet. The `enlarged` list contains only individually checked glyph names. A blank entry leaves the question open. See the script help for recording a separate before/after pass.

## Drawing checks

Use a complete build with both `otf/` and `web/`. The CI job runs the
following checks in addition to the ones above.

| Command | Construction and comparison |
|---|---|
| `python tests/approved.py build` | Eight original c controls, 80 approved outlines, their advances, the default Th substitution and 1,841 effective pairs, including the R entry pairs in all italics |
| `python tests/oldstyle.py build` | Tabular and proportional oldstyle figures, common drawings, placements, hints and substitutions |
| `python tests/lining.py build` | Optical foot and hints of bold 1 including U+1D7CF |
| `python tests/combining_letters.py build` | Combining l and z, ordinary and explicitly decomposed attachment |
| `python tests/raised_digits.py build/otf` | Supralinear digits and their encoded forms |
| `python tests/eng_shapes.py build/otf` and `python tests/small_eng.py build/otf` | Stem, diagonal and hook, including the small caps |
| `python tests/micro_sign.py build/otf` and `python tests/ascii_wave.py build/otf` | Sloped micro sign and ASCII tilde |
| `python tests/duration.py build/otf` and `python tests/primes.py build/otf` | Angle signs, repeated and reversed primes |
| `python tests/math_inclination.py build/otf` | Script and alternate axes, alphabets, clearances and the paired Greek forms |
| `python tests/sans_epsilon.py build/otf` | Sans lunate epsilon and its companions |
| `python tests/indexed_ops.py build/otf` and `python tests/overlays.py build/otf` | Composite operators and overlays |
| `python tests/sign_spacing.py build` | Applied kerning, ink of raised and lowered operators next to accents, capitals and the fraction slash in both formats |

For the longer independent runs and in-memory propagation checks see
[Verification](../workshop/Verification.md).

## Maintaining the illustrated guide

When changing a package option, switch, math feature or spacing rule, update its explanation and live example in the same change. Edit `doc/intreccio.tex` and `doc/features.tex`. Keep one-off investigation sheets out of `samples/`. A permanent example belongs in the guide and its regression belongs in `tests/`.

`bash tools/ci.sh` rebuilds the guide inside `Intreccio-Fonts.zip` on each release build. The comparison plates use the staged fonts with four preambles. The standard setting loads mathtools and unicode-math. The other three use the package defaults, disable integral fitting or disable subscript fitting respectively.

`tools/guide_data.py` generates the version, counts, optical boundaries, one-piece arrow limit and measured subscript shift. It checks the math stylistic sets, public options and switches, page headings and bookmarks, native arrow examples and bold comparison. Review the PDF after any behavior change. The checks cannot judge whether a caption still explains the effect or a new example is legible.

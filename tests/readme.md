# Release checks

Use Python 3.12 with assertions enabled. Install the [release dependencies](../tools/requirements.txt) and the TeX Live packages in [CI](../.github/workflows/build.yml). From the repository root, run

```sh
python -m pip install -r tools/requirements.txt
bash tools/ci.sh --version=2.0.3
```

The [release script](../tools/release.py) builds in a temporary directory, checks the fonts and PDFs, and verifies the ZIP against its staging tree. Outputs go to `dist/`. For individual checks, first run `python build.py --version=2.0.3` to populate `build/`.

## Compare layout builds

Build both revisions with the same explicit version and pinned dependencies. From the new checkout, supply the two extracted family directories.

```sh
python tests/packing.py new/otf
python tests/layout_equivalence.py old new
python tests/position_runs.py old new
```

The first check also runs in CI. The second compares every PairPos first-match domain, including missed pairs and zero cells. It expands mark rules back to triples and checks their called lookup numbers, compares the remaining GPOS structure, and checks the other tables and WOFF2 payloads. Only the checksum adjustment and WOFF2 reconstruction flag are normalized. The third compares HarfBuzz glyphs, clusters, advances and offsets in real text and in private-mapping tests of every mark triple and its near misses. Use [the source trace](../src/DESIGN.md#trace-a-pair) to investigate differences before replacing reference hashes.

## Focused checks

Run the commands from the repository root. The release script lists the complete suite and arguments.

| Area | Command |
|---|---|
| File integrity | `(cd build && sha256sum -c fonts.sha256)` |
| Version and tag handling | `python tests/versions.py` |
| CFF advances, features, language tags, carets and tabular figures | `python tests/text_integrity.py build` |
| Source geometry, layout, anchors and shared drawings | `python src/verify.py build/otf` |
| Optical mappings and OTF/WOFF2 agreement | `python tests/optical_sizes.py --web` |
| Shared construction and propagation | `python tests/components_check.py build` and `python tests/propagation.py` |
| Effective kerning and untracked small caps | `python tests/reading.py build` and `python tests/small_caps.py build` |
| Substitutions and attachment | `python tests/feature_routes.py build` and `python tests/ligature_marks.py --web` |
| Stroke weights and joins | `python tests/modulation.py` and `python tests/stroke_balance.py --web` |
| Operator spacing and raw accents | `python tests/selection.py build/otf` and `python tests/raw_accents.py build/otf` |
| Arrow variants, assemblies and both package modes | `python tests/arrows.py build/otf` |

The arrow proof uses the two long double-arrow commands in mathtools 1.30 and later. For 1.29 it requests U+27F9 and U+27F8 with `\Uoverdelimiter`. A partially available pair or a missing command on newer versions fails the check.

## Published documents

The release checks fail on missing characters, overfull boxes and unresolved references. The specimen must have 18 pages, nine working contents entries, return links, legible running text and a vector cover for the A3 poster.

| Specimen pages | Regression |
|---|---|
| 2–18 | Running heads and labels track by 90 units per em of 1,000, within 1.6 units for PDF rounding |
| 5 | Vietnamese memoir title and closing line |
| 11 | Both opening parentheses after `\exp` clear the preceding letter by 60–220 units |
| 15 and 18 | Six double and two single labelled arrows remain visible and searchable |

To test tracking separately, extract the release ZIP and pass its root to `python tests/headers.py path/to/release`. The ordinary font build omits the PDFs.

## Extended mathematical spacing proof

Install both `tools/requirements.txt` and `workshop/requirements.txt`. Run a fresh build so that the package beside the OTFs agrees with the source. To reproduce the longer assessment independently of the short release probes, use

```sh
python workshop/math_grid.py build/otf work/math
python workshop/math_ink.py build/otf work/math
```

The first command sets 34,418 expressions per Math cut in LuaLaTeX and `amsart` at 7.5, 10, 16 and 28 pt. Use the zero-based index in `cases.json` to locate a cell.

The second compares PDF glyph positions with flattened CFF outlines. In the CSV a positive gap is in thousandths of the smaller local em. A negative value is minus the square root of the intersection area. Inspect contacts and narrow gaps. The check assumes PDF CIDs match source glyph IDs. Inspect assemblies and drawn rules separately.

For another 15,472 settings per cut, test the Latin mathematical alphabets in pairs and next to delimiters. A single closing delimiter isolates an exit such as the tail on bold Q. Keep these grids in a separate directory.

```sh
python workshop/math_grid.py build/otf work/alphabets --alphabets
python workshop/math_ink.py build/otf work/alphabets
```

## Reference policy

Keep the two manifests separate.

- `build/fonts.sha256` records the bytes distributed with this build.
- [tests/fonts.sha256](fonts.sha256) is the independent approval list. Reproduce it with `python build.py --version=unreleased`. For other labels CI validates the version, restores only the version fields in memory and compares all 36 files with the same reference.

[Build versions](../readme.md#build-versions) apply to the package, documents and fonts. The exact label appears in `VERSION.txt` and OpenType name ID 3. Name ID 5 includes the numeric revision. The tag `2.0.3` maps to `2.003`. Commit and UTC labels use `0.000`. See [build_version.py](../src/build_version.py) for CFF escaping and the WOFF2 header. `SOURCE_DATE_EPOCH` sets archive timestamps independently.

Packaging changes must preserve the approval list. For a design change, [compare the builds](../workshop/Verification.md) and review every affected drawing, layout and shared user before updating the reference manually.

### Display exceptions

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

For longer independent runs and in-memory propagation checks see [Verification](../workshop/Verification.md).

## Maintaining the illustrated guide

Update [the guide](../doc/intreccio.tex) and [its examples](../doc/features.tex) alongside any feature or package change. Keep investigation sheets out of `samples/`.

CI compiles comparison plates with plain Unicode Math, package defaults, integral fitting disabled and subscript fitting disabled. [guide_data.py](../tools/guide_data.py) derives counts, boundaries, arrow widths and script shifts from staged files. It checks bookmarks, options, switches, stylistic sets and live examples. Inspect `doc/intreccio.pdf` in the ZIP for readability and accurate captions.

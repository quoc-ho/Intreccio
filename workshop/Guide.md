# Following an Intreccio drawing

[Generate the readers](../review/README.md#generate-a-proof) first. Run queries from the repository root. Each instance pairs a PostScript face name with a glyph name. Edit `src/` and regenerate `work/catalogue/` after changes.

| Question | Query or check |
|---|---|
| What generates this glyph? | `depends` and [production order](#production-order) |
| Which other forms are related? | `similar`, `compare` and [shaping evidence](#proving-a-semantic-relationship) |
| What will an edit affect? | `users` for transitive dependencies or `users --direct` for one step |
| Where is a reported defect? | [Locate a pin](#locate-the-edge-under-a-pin) |
| Did reuse change? | [Compare the two catalogues](#review-added-and-lost-users) |

## Worked example — the Body raised dollar

Open `=dollar.superior` and select a span of the crown. The upper and lower curves were drawn before either bar was inserted. The top, spine and bottom of the S share their intersections with both flanks of each bar. Bar fragments must keep those intersections as the weight changes. A direct edit to one exposed edge would break this invariant.

Supply `--catalogue` to query another directory.

```sh
python workshop/query.py depends Intreccio-Regular/dollar.superior
python workshop/query.py parameter 'Crossings.json#profiles#S.Body.book.raised'
python workshop/query.py users 'Crossings.json#profiles#S.Body.book.raised'
python workshop/query.py width Intreccio-Regular/dollar.superior
python workshop/query.py junction Intreccio-Regular/dollar.superior
```

The profile has two placement users, Body Regular and Italic. Their bars, overall weights, slants and positions have separate controls. The reduced S gains hairline weight and a more open middle to suit its scale. The full-sized S follows the same construction and uses a different profile. Changing a parent by name alone has no effect on a sibling profile.

To try a slightly heavier crown, work in a disposable copy of the source. Save the initial expansion, then change one value and compile.

```sh
python workshop/tree.py ../before-trial.pkl
python - <<'PY'
from pathlib import Path
import json
p=Path('src/Crossings.json')
d=json.loads(p.read_text())
d['profiles']['S.Body.book.raised']['hairline'] += 1
p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
PY
python workshop/tree.py ../after-trial.pkl
python build.py --jobs 4 --out ../trial
python workshop/validate.py ../after-trial.pkl ../trial
mkdir ../trial-check
python workshop/reconcile.py ../before-trial.pkl ../after-trial.pkl ../trial-check
python - <<'PY'
import csv
with open('../trial-check/outlines.csv') as f:
    changed={r['instance'] for r in csv.DictReader(f) if r['before']!=r['after']}
assert changed=={'Intreccio-Regular/dollar.superior','Intreccio-Italic/dollar.superior'},changed
print(sorted(changed))
PY
```

Inspect both drawings against the original at native origin and at reading size. If the issue is confined to the italic bars, restore the test hairline and adjust `bar` or `gap` in its own form. The shared curve still drives the two glyphs. For an isolated change in position, use the second and third entries of the placement.

If the upright crown needs more ink but the same trial closes an italic counter, start with the original profile. Duplicate that profile under a meaningful key, edit its hairline and point only the upright form at it. If the form has other placement users, first duplicate the form and retarget only that placement. Record the reason with the user's decision, rerun the example with the single expected instance. Compare the builds with the reader and confirm the affected glyph names.

## Production order

1. Master placements and optical overrides resolve shared and inherited contours. The Components layer adds aliases, translated fragments and whole replacements. The design layer supplies parameterized local curves and serif runs.
2. `Crossings.json` supplies 108 profiles, 164 forms and 272 placements. The placement carries the local origin and the name of the form. A form carries the dimensions, profile and any local bar geometry. A profile carries shared proportions. Keep the public glyph name and the caller's advance.
3. `crossings.py` constructs the complete shape. Its dollar method works in coordinates parallel to the bars, splits cubic curves at the intersections, rejoins the visible pieces and maps back to the target frame. Only the last projection is quantized. The cutouts use opposite winding. The number sign builds the window from the same straight axes as its outer strokes. The four builds an eye, upright and crossbar from a common construction. The raised capitals share the bracket and stem method. The compiler uses the new stem hints on these placements.
4. [Family recipes](Constructions.md) bind named placements to finished donors and to local parameters. A composite can depend on a profile, several paths and the placements of other letters. Follow the dependencies through all of those levels.
5. `workshop/tree.py` models the same active paths. `validate.py` independently reads every compiled CFF outline and checks its coordinates and advance. Keep a lower-level drawing when a recipe reads its flanks, hints or positions. The resolver omits drawings superseded in full. Follow the active record to edit a replacement.

## Reading the data

- `manifest.json` gives design, route, width, named spans and commands for each instance. Moves are command zero. Spans are half-open. Boxes include interior extrema of the placed cubics. The paths store their controls. The six entries in a matrix map the master into this occurrence. The winding flag records an additional path reversal. A source is a file and one or more keys separated by #. The occurrence identifier uses a stable instance, a digest of source and role, and a spatial ordinal. Rebinding a source or swapping repeated parts can require reconciling IDs by eye.
- `dependencies.json` lists active drawing edges. `users` traverses them backwards, and `--direct` stops at the first edge. Group, similarity and incorporation links are semantic hypotheses. Some fitted letters, marks and enclosures use independent shapes. Do not propagate a drawing change through these hypotheses or transfer comments by ordinal alone.

- `reuse.json` and `profile-users.json` show which paths or placements refer to named constructions. `source-only.json` lists pool entries left outside the active graph. Some support fallback drawings. Check the expansion order before removing an entry.
- `equal-contours.json` groups exact translations. `outlines.csv` compares whole drawings at native origins. `divided.json` and `combined.json` identify previously identical drawings that separate, or independent ones that now agree.
- `measurements/final.csv` describes active paths. `measurements/joins.csv` and `spans.csv` record both sides of joins. `normals.csv.gz` probes opposite edges at three points per segment. `junctions.csv` identifies potential continuations through an intervening stroke.
- `roles.csv` gives shaping and assembly evidence. `coverage.csv` and `findings.csv` record examination scope and candidate problems. Automated measurements leave the visual decision pending.
- `compiled-check.log` records the OTF checks. `reader_check.log` confirms paths, advances, glyph IDs, occurrence links and build hashes in the generated proof. The intermediate pickle files are local scratch data. Regenerate them from trusted sources.

## Proving a semantic relationship

Run `python workshop/query.py role Intreccio-Regular/dollar.superior`. The unencoded glyph is a target of lookup 9 under `sups`, with `dollar` as input. The same query for a mathematical extender identifies its assembly, the part order and connector lengths. The role index covers every placement. It records direct substitutions and assembly roles. An indirect lookup can be context-dependent. A recorded target does not guarantee a particular string will reach it. Check actual strings with HarfBuzz. The review app uses the corresponding outline and group records. Detailed layout provenance is in `work/catalogue/roles.csv` after reader generation.

For a named bracket, inspect `spans.csv` as well. This file gives the displacement, tangent angles and both joins of each non-empty named interval. Arc length there uses 16 subdivisions per cubic. Use the adaptive contour scan for short reversals, especially where a contour seam splits a part. A move-only anchor has no tangent of its own.

## Locate the edge under a pin

For a pin at (533.81, 355.46) on the Caption bold script m, start with the actual face in the CSV. Bold script is an alphabet within Regular. The glyph is also present in the other text styles and in Math.

```sh
python workshop/query.py glyph IntreccioCaption-Regular/u1D4F6
python workshop/query.py landmarks IntreccioCaption-Regular/u1D4F6
python workshop/query.py users 'Design.json#profiles#scriptShoulder.Bold'
python workshop/query.py compare IntreccioCaption-Regular/u1D4F6 --direct
```

The pin is above the affected junction at (534, 330). Follow the short rising stroke up into the second shoulder, then check the far exit at (781, 225). The shoulder and return have separate controls. Compare the counter, bottom of the stroke and neighbour on each side. A script letter in an alternate alphabet can have different joins.

`landmarks.jsonl.gz` stores on-curve coordinates, tangents, signed curvature, lengths, extrema and interior events by active contour. Add the occurrence’s `at` vector to place a resolved contour. The donor matrix is provenance for a contour built from another one. Applying it again would move the result twice. The inferred runs in `flows.py` can cross the closing seam and span part of a compound letter. They are selectable in the reader. Keep the authoring curve intact. For a closer interval use [the detail tool](Constructions.md#trace-the-ink).

### Test a partial dependency

```sh
python workshop/query.py parameter 'Design.json#profiles#counter.MonoStem#fall'
python workshop/query.py users 'Design.json#profiles#counter.MonoStem#right'
python workshop/query.py users 'Design.json#profiles#heel.BoldItalic#shelfDrop'
python workshop/query.py users 'Horns.json#Caption.Regular.O'
python tests/design_probes.py work/design-probes.json
python tests/propagation.py work/family-probes.json
```

The test changes one field in memory, expands the sources again and compares the actual changes with the predicted set. It restores the reference state. The monospaced b, p and q share one descent. The right-side field affects only q. The raised i needs the entry and return of n. A change to the arch of n must leave i intact. Probe a new branch in isolation before depending on it. A whole-profile search can include users of a different field.

## A review pass

1. Start with a logical name. Compare Body and all three optical cuts at a common em, then at their normal sizes. Inspect related letters, marks, encoded and unencoded variants, script forms, text styles and math alphabets.
2. Identify the strokes that should continue under a crossing. Check the tangent and width on both sides of each join. Compare the opposite edges and the negative spaces inside the junction. A contour boundary alone does not identify a stroke.
3. Follow complete turns across the starting point, adjacent cubics and intervening lines. Inspect tangent jumps, curvature peaks, reversals, concentrated turning and changes in speed. Identify deliberate corners before smoothing. Inspect stem shoulders, entry and exit strokes, and both brackets of each serif.
4. Trace the active profile and its users. Share a drawing only when the functions agree. Record intentional exceptions with the optical or spacing reason. Inspect each dependent user after a local intervention.
5. Keep the earlier build outside the source tree. Rebuild, run the comparison, inspect changed and retained forms and export decisions before replacing a review file. Regenerate from the same sources to reproduce a proof. Keep review exports and exploratory trials outside version control.

## Review added and lost users

Generate one catalogue from the previous source checkout and one from the candidate. Preserve the actual source of both. The two binary inputs of a single HTML comparison cannot reconstruct the previous dependency graph.

```sh
python workshop/compare_profiles.py ../previous/work/catalogue work/catalogue work/migration
python workshop/compare_profiles.py ../previous/work/catalogue work/catalogue work/migration --decisions work/reasons.csv --strict
```

The first command reports active keys, transitive profile-to-instance links and changes by family. A glyph may use several profiles. Count each link only within its own profile. For every removed link supply a row with columns `profile,instance,reason` in the dispositions CSV. The second command rejects unexplained losses, obsolete justifications and inventory mismatches. Also inspect `divided.json` for unplanned divergence and `equal-contours.json` for coincidence between distinct owners. Equality after translation can include two results generated from the same construction, two unrelated marks or matching cuts at one weight.

## Keep the comparison reproducible

Install the dependencies in `workshop/requirements.txt` and use two complete build folders. The script reads the actual commands for every glyph. It pairs drawings at a common origin, records ink, metrics and CFF differences separately and leaves a CSV key for every GID.

```sh
python workshop/drawings.py previous build work/plates
python workshop/mark_matrix.py previous/otf build/otf --out work/marks
```

A compound outline can receive a new command sequence without changing its shape. Check the comparison catalogue and the independent contour measurements before classifying a difference. A passing raw mark test does not verify native mathematical typesetting. Test the LuaLaTeX grids as well.

After viewing a plate, record its page number in a plain text file, using whitespace between numbers. To keep the plate addresses of an existing review, pass `--page-map previous-delta.csv` when generating the paired book. A different set of changed GIDs invalidates the map. After any drawing revision, inspect each affected page again. Enter the GID intervals for the frozen screens and the names viewed at higher magnification in a separate folder per face as described in [the test guide](../tests/readme.md#extended-review).

```sh
python workshop/ledger.py work/catalogue work/observations work/inspection.csv \
  --delta work/plates/delta.csv --seen work/viewed.txt
```

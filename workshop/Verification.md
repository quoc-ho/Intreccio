# Comparing two builds

Keep an extracted release in `../prior/` with `otf/` and `web/` intact. Run commands from the repository root using Python 3.12, a C++17 compiler, FreeType, Cairo, HarfBuzz and LuaLaTeX. Pass the same explicit version to both builds for byte comparisons.

[Baseline](#freeze-the-starting-point) · [Candidate](#check-the-new-family) · [Dependencies](#follow-the-construction) · [Typesetting](#test-the-setting) · [Visual coverage](#record-visual-coverage)

## Freeze the starting point

Run the first measurement before looking at the regression list. Keep the
per-face event tables with the inventory and the hashes. Each event row
records a lead for visual investigation. The slope of an oblique diagonal,
the tangent on a bowl and the inclination of a stem have different meanings.

```sh
python -m pip install -r workshop/requirements.txt
mkdir -p work
python workshop/sweep.py ../prior/otf work/initial 2
python workshop/pairs.py ../prior/otf work/pairs-before 2
python workshop/ink_pairs.py ../prior/otf work/pairs-before
python workshop/raster.py ../prior/otf work/raster-before --grid 2 --jobs 2
```

For the old source tree, run the following commands from its root, using
the current posture measurement code if necessary. Retain the resulting
`slope-before` folder beside the new measurements. The expanded tree belongs
to one particular source state. Rebuild it whenever the sources change.
Only read local, trusted Python pickles made by the workshop.

```sh
mkdir -p work
g++ -O3 -std=c++17 -shared -fPIC workshop/posture.cpp -o workshop/posture.so
python workshop/tree.py work/before-source.pkl
python workshop/posture.py work/before-source.pkl work/slope-before
```

## Check the new family

```sh
python build.py --out build --jobs 3 --version="$(cat ../prior/VERSION.txt)"
python workshop/sweep.py build/otf work/after 2
python workshop/recheck.py work/initial work/after work/changes
python tools/review.py --before ../prior --after build --out work
python workshop/drawings.py ../prior build work/plates
python workshop/lineage.py work/catalogue work/equal.csv
```

The generator compares the actual compiled outlines with the expanded
sources. It records control points, spans, normal probes, scaled turns,
attachments, placements and two independent lookup directions. See
[Guide](Guide.md) for the queries. Use `outline` in the drawing delta to
find a change of pen commands and the outline comparison in the catalogue
to investigate equivalence. A CFF change can also come from a hint.
For the appending of new GIDs, preserve the full initial order and record
each extra row with its new GID and the reason.

```sh
for tool in posture contrast
do
  g++ -O3 -std=c++17 -shared -fPIC workshop/$tool.cpp -o workshop/$tool.so
done
python workshop/posture.py work/after.pkl work/slope
python workshop/axes.py work/slope-before work/slope ../prior/otf build/otf work/axes
python workshop/contrast.py work/after.pkl work/width
python workshop/bends.py work/after.pkl work/interiors
python workshop/flanks.py work/after.pkl work/flanks.csv.gz
```

Inspect the unscaled pair before opening a detail crop. In a long arc,
read the signed turn over the whole interval, including the closing seam.
Follow the shorter exposed flank through any occlusion. Keep a deliberate
cut if the shape and surrounding space support it. A numerical threshold
cannot decide whether a sharp corner or an inflection belongs there.

## Follow the construction

First perturb a shared source in memory, verify the complete affected set
and check exact restoration. A result about dependencies describes only
the fields, layers and recipes tested. For an actual edit, rebuild the
entire family and compare its shaping and raster output too.

```sh
python tests/propagation.py work/family-probes.json
python tests/design_probes.py work/design-probes.json
python tests/writing_probes.py work/writing-probes.json
python tests/sign_probes.py work/sign-probes.json
python tests/shared_ink.py work/ink-probes.json
```

For a second regenerated catalogue from the old checkout, compare reuse
with `workshop/compare_profiles.py`. Supply the additions CSV with columns
`instance,gid,reason` and record the justification for each lost link in
`profile,instance,reason` order. Run with `--strict` after entering the decisions.
A drawing shared by placement may legitimately supersede a shorter fragment.

## Test the setting

```sh
python workshop/pairs.py build/otf work/pairs 2
python workshop/ink_pairs.py build/otf work/pairs
python workshop/edge_pairs.py build/otf work/pairs work/edges.csv
python workshop/contact_delta.py work/pairs-before work/pairs work/pairs
python workshop/prose.py build/otf work/text.csv
python workshop/prose.py build/web work/web.csv
python workshop/mark_matrix.py ../prior/otf build/otf --out work/marks
python workshop/attachment_paths.py build/otf work/attachments
python workshop/raster.py build/otf work/raster --grid 2 --jobs 2
python workshop/silhouettes.py build/otf work/silhouettes.csv
python workshop/stress.py build/otf work/stress.csv --cairo
```

A positive gap at 500 pixels per em can miss a tiny touch. The second pass
uses bounds to reject separated pairs, shapes the remaining candidates again
and intersects their positioned outlines. Check the raised minus beside F
and đ as controls, with the same substitutions as the original run.

With kerning disabled, inspect reported overhangs in the context of a
word. Repeat with kerning enabled, paying attention to substitutions that
remove a nominal pair. For combining marks, compare the raw attachment
measurements when normalization chooses the same output glyph twice.

```sh
python workshop/math_grid.py build/otf work/math
python workshop/math_grid.py build/otf work/alphabet --alphabets
python workshop/math_grid.py build/otf work/cramped --cramped
python workshop/math_grid.py build/otf work/ss04 --weight 4
python workshop/math_grid.py build/otf work/ss05 --weight 5
for run in math alphabet cramped ss04 ss05
do
  python workshop/math_ink.py build/otf work/$run
done
mkdir -p work/ams
cp build/otf/* workshop/reading.tex work/ams/
(cd work/ams && lualatex -halt-on-error reading.tex && lualatex -halt-on-error reading.tex)
```

Compare the displayed equations, inspect the size selections in the log
and check the marker positions in the actual PDF. Finally use `bash tools/ci.sh`
in a clean checkout. Update the reference hashes only for a reviewed release.

## Record visual coverage

Save a JSON file named `coverage.json` under `work/observations/<PostScript name>/`
for each face. Enter inclusive GID ranges in `screened` for inspected original
sheets and in `additional` for inspected new slots. List individually enlarged
glyph names in `enlarged`. Enter only pages actually read in `work/seen.txt`,
one number on each line. Leave gaps open. Never carry a page number over from
a different build unless its content matches.

```sh
python workshop/ledger.py work/catalogue work/observations work/inspection.csv \
  --delta work/plates/delta.csv --seen work/seen.txt
```

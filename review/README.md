# Offline proof readers

| Open in `work/` | Use it for | CSV |
|---|---|---|
| `enlarged-review.html` | One drawing at a time, with multiple comments and pins | [One row per comment](#single-glyph-comments) |
| `Review.html` | Compare families, inspect shared parts and record decisions | [One row per instance](#csv-contract) |

Both files work offline in browsers with `DecompressionStream`. **Export before moving a file or changing browsers.** Local storage can disappear. The two CSV formats are independent.

## Generate a proof

Run these commands from the repository root with Python 3.12 and g++ on Linux.

```sh
python -m pip install -r workshop/requirements.txt
python build.py --jobs 4
python tools/review.py
```

Open the generated files in `work/`. The files in `review/` are templates. A manual GitHub Actions run also supplies both files in `Intreccio-Review`. By default both sides show the current build. For a comparison, give the directory containing the earlier `otf/` and `web/` folders.

```sh
python tools/review.py --before ../previous --after build --out work/compare
```

## Enlarged reader

Click a point and type to add a pinned comment. Click elsewhere for a second pin. For a general comment, type in an empty editor or use **+** beside the text box. Select a numbered pin to edit it. Use the target button to move it. Clearing the text deletes the note.

| Task | Control |
|---|---|
| Browse | **←** / **→**, position counter, **Home** / **End**. Each face starts with Latin letters and digits, then continues in glyph ID order. |
| Find | **/** then `=dollar.superior`, `Đ`, `U+1EA5` or `display bold gid:483` |
| Zoom or pan | Wheel or **+** / **−**, drag to pan, **Z** to fit, **0** for 100%. Text and Math remember separate scales across faces. |
| Inspect | **F** for full view, **Esc** to return, **G** for metrics and the Math axis |
| Write | **C** focuses the editor. **Ctrl/⌘ Enter** moves forward and **Shift** reverses direction. **Esc** leaves the field. |
| Reset | Restore the first glyph, both zoom levels and guides. Only the optional deletion checkbox clears this build’s comments and pins. |

Empty glyphs show their advance and accept general comments. Fit large math parts with **Z**. Zoom and pan leave pin coordinates unchanged.

To rebuild only this reader from a matching catalogue, run `python review/enlarged.py work`. Use `--otf path/to/otf` for another build. The generator checks the font hashes and catalogue outline digests.

### Carry pins across a design change

Keep both compiled enlarged readers and the original export. From the repository root, run the following command with a fresh output filename.

```sh
python review/transfer.py ../previous/enlarged-review.html work/enlarged-review.html ../notes.csv work/current-notes.csv
```

Import `current-notes.csv` in the new reader. Inspect moved outlines listed in `current-notes.checks.csv`. Pins keep their original coordinates and may fall outside the new ink. Transfer requires the same face, glyph, ID, character mapping, reader position, em and advance.

### Single-glyph comments

**Export CSV** (**Ctrl/⌘ S**) writes one row per nonempty comment. **Import** validates identities, merges notes and asks about conflicts. Blank or omitted rows leave local notes alone. Older `intreccio-enlarged-1` notes from the same build become general comments.

Read `intreccio-enlarged-2` with `csv.DictReader` and `open(path, encoding="utf-8-sig", newline="")` to preserve line breaks and literal text.

| Fields | Interpretation for a future edit |
| --- | --- |
| `instance_id`, `comment`, `glyph_name`, `postscript_name` | The PostScript name and glyph name identify the drawing. The comment applies to this instance alone. |
| `comment_id`, `comment_number` | Match notes by the pair (`instance_id`, `comment_id`). The number is the one-based position in the glyph’s note menu at export time. It can change after a deletion. |
| `pin_x`, `pin_y`, `pin_space` | The point is measured in font units from the glyph origin on the baseline. Positive x points right and positive y points up. The values retain two decimal places. All three fields are blank for general comments. |
| `family`, `cut`, `style`, `gid`, `unicode_sequence`, `review_position` | The face, zero-based glyph ID, mapped code points if any and one-based reader position. Positions can change across builds. |
| `advance_width`, `upm`, `outline_sha256` | Native width, units per em and the catalogue outline digest. Empty ink has an empty digest. |
| `source_route`, `source_key`, `source_ids`, `manifest` | Construction route and key, JSON array of placement and source references, and a JSON Pointer to the exact catalogue entry. Check shared users before adjusting any component. |
| `schema`, `proof_revision`, `after_face_sha256`, `after_build_sha256` | Export format, proof revision and identities of the OTF and build. Recheck the drawing when these change. |

## Comparison reader

### Find and inspect

Search by name, character, code point, face, role, source or finding. Prefix an exact name with `=`. Try `=dollar.superior`, then **View dollar**. **Back** restores the previous state. Brackets move between matching pages.

- **Ink changes**, **Mark anchors** and **All changes** filter instances while keeping their neighbours visible. **C** toggles the change filter. An empty coordinate pair means a missing attachment slot. Test contextual positioning separately with shaping.
- Hold **F** to flip between Before and After. **Highlight** amplifies removed ink in orange and added ink in blue. Use **Exact overlay** for unamplified differences.
- **Zoom changes** suggests up to six regions from a 768-pixel comparison. Check the full glyph too. Use the native origin for placement. Optional alignment translates Before to match the minimum ink coordinates of After.
- Drag to pan. **+**, **−** and **0** control zoom. Select a mapped part to highlight its span, then **Attach selected part to comment**. Click to place a pin or enter font units.

**Build users** follow recorded source dependencies. **Design comparisons** identify related forms. Consult the [catalogue](../workshop/Guide.md) before editing a shared source.

### Record choices

Every real cell starts **unchecked and pending**. Check to request refinement. Explicitly uncheck or confirm an unchecked cell to retain it. Viewing, commenting and pinning leave the decision unchanged.

**Confirm page** includes Math and cells outside the filter. **Confirm matching** affects only filter matches. Resolve conflicting decisions per occurrence. Decisions never propagate automatically.

For text, type **1–4** for Caption through Display, then **R**, **I**, **B** or **O** for Regular, Italic, Bold or Bold Italic. Prefix **M** for Math. **Esc** cancels.

### CSV contract

Export writes every real instance once, regardless of filters. Fields are always quoted. Quotes double inside fields. The encoding is UTF-8 with a byte-order mark and CRLF record boundaries. Lists use JSON. Read as plain text to preserve identifiers and literal notes. Avoid spreadsheet formula evaluation on imported comments.

| Fields | Meaning |
| --- | --- |
| schema, proof_revision | Reader schema intreccio-2 and proof revision |
| before_build_sha256, after_build_sha256, before_face_sha256, after_face_sha256 | Build and face identities from the proof producer |
| logical_id, instance_id, glyph_name, unicode_sequence | Stable page and row identities, glyph name and optional Unicode string |
| family, cut, style, change_status | Family, optical cut, style and change classification |
| review_status, refine_further, decision | pending / false / pending initially. reviewed / true / refine or reviewed / false / retain after confirmation |
| comment, comment_occurrence | Literal note and selected occurrence, if any |
| part_ids, occurrence_ids, source_ids, finding_ids | Design groups, occurrences, source keys and findings |
| pin_x, pin_y, pin_space | Optional coordinates and units relative to the final glyph origin, x right and y up |
| manifest | Relative URI with JSON Pointer to the instance key in catalogue/manifest.json |
| drawing_sha256 | Digest of name, Unicode, em, advance, after path and sorted occurrence identities, source keys and paths |
| conflicting_sources | Source keys with opposing explicit choices |

Import validates the snapshot and asks before replacing local progress. Pending rows from older readers start unchecked. Across builds or proof revisions, only comments and pins with matching identities and drawing digests can transfer, subject to confirmation and no local conflict. Review unmatched notes under **Guide**. Keep the export because even lossless changes to segmentation can alter the digest.

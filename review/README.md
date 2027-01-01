# Offline proof readers

- Open `work/enlarged-review.html` to mark individual points and write several comments on one drawing. [Its CSV](#single-glyph-comments) contains only your notes and the identities of the drawings you marked.
- Open `work/Review.html` for family comparisons, construction details and explicit review decisions.

Use either generated file from disk in a recent desktop browser supporting DecompressionStream. Both files include their own native-unit paths and application code. Neither requires a font installation, server or network. Local storage depends on the browser and may disappear when a file moves. Export a CSV before switching files or browsers.

## Generate a proof

Run these commands from the repository root with Python 3.12 and g++ on Linux.

```sh
python -m pip install -r workshop/requirements.txt
python build.py --jobs 4
python tools/review.py
```

The HTML files under `review/` are templates. Open the generated files under `work/`. By default the comparison reader displays the current build on both sides. To obtain a before/after view, extract a previous full build into a different directory and use its parent of `otf/` and `web/` as the baseline.

```sh
python tools/review.py --before ../previous --after build --out work/compare
```

The comparison expects matching face and glyph names. It tracks native outlines, advances and new, removed or moved base and ligature attachment slots. An empty coordinate pair means a missing slot. A contextual lookup can restrict which marks actually use a slot. Layout changes outside those slots require separate shaping checks. Use the [workflow guide](../workshop/Guide.md) to follow findings back to source. A manual GitHub Actions run packages both readers in the `Intreccio-Review` artifact.

## Enlarged reader

The enlarged reader shows the current drawing alone, even when you supply a baseline. The sequence contains one entry per face and glyph, including unencoded alternates, math parts and empty glyphs. Each face begins with the Latin alphabet and digits, followed by the remaining glyphs in glyph ID order. A glyph without ink displays its advance. Each family (Text or Math) remembers one zoom level across cuts, styles and glyphs. In a given window, the same number of font units occupies the same distance as you browse. The 100% reference includes the full height of the text drawings, including stacked accents. Very large math variants can extend beyond the window.

- Move with **←** and **→**, swipe horizontally at 100% when the drawing fits, or type a position in the counter. **Home** and **End** jump to the two ends. A face change goes to the same glyph name when available and otherwise to that face’s first entry.
- Press **/** to find a name, character, code point, face or glyph ID. Try `=dollar.superior`, `Đ`, `U+1EA5` or `display bold gid:483`. Search jumps to one position and leaves the sequence intact.
- **Reset** returns to the first glyph with both families at 100% and guides visible. Optionally select the deletion box to remove all comments and pins for this build in this browser. Export a CSV first to keep a backup.
- Press **F** for full view and **Esc** to return. Use the wheel, **+** or **−** to zoom, or double-click to enlarge or reset. Drag to pan. Use **Fit** or **Z** for the complete drawing at the largest fitting scale. This becomes the family’s zoom until you change it. The percentage button and **0** restore 100%.
- Press **G** or use the guide button to toggle horizontal rules. Labels give the current face’s typographic ascender, cap height, x-height, baseline and descender in font units. Math also shows the axis. These display settings leave all CSV fields and pin coordinates unchanged.
- Click or tap a point on the drawing, then type. Each new point starts a separate comment. A small ring marks the exact location. The number beside it selects that note. Pin locations follow the drawing when you zoom, pan or resize the window. Clicking in full view returns to the editor.
- Select a numbered marker or choose a note from the menu beside the text box to edit it. Use the target button and click a new position to move the selected pin or attach a general comment to a point. **Esc** cancels positioning. Use the bin to delete just the selected note. The comment count opens a searchable list of all notes.
- Type directly in an empty editor for a general comment. Use the **+** button beside the text box for another. Empty glyphs accept general comments. Only comments containing text are saved, so clearing the field removes the note.
- Press **C** to focus the editor. **Ctrl/⌘ Enter** steps forward while writing. Add **Shift** to step backward. **Esc** leaves the field.

With the inventory and catalogue in `work/` and matching fonts in `build/otf/`, regenerate this reader with `python review/enlarged.py work`. Use `--otf path/to/otf` for a custom build. The reader checks the OTF hashes before reading the OS/2 metrics and the MATH axis. The generator checks each drawing against the final path digest in `catalogue/outlines.csv` and links it to its construction record. The compiled HTML decompresses drawings in blocks on demand.

### Carry pins across a design change

Keep both compiled enlarged readers and the original export. From the repository root, run the following command with a fresh output filename.

```sh
python review/transfer.py ../previous/enlarged-review.html work/enlarged-review.html ../notes.csv work/current-notes.csv
```

The tool checks the original identity against the old drawing. It requires matching face, glyph, ID, mapped character string, reader position, em and advance in the new build. It writes a new CSV with the current source and proof hashes plus a separate `current-notes.checks.csv` listing each outline comparison. Import the first file in the new enlarged reader. The text, comment identity and original coordinates are preserved. A point may now lie in whitespace if the edge has moved. Check those changed entries visually. The comparison reader keeps a separate record of decisions.

### Single-glyph comments

**Export CSV** or **Ctrl/⌘ S** writes one row per nonempty comment in reader order. A glyph can appear on several rows. Keep a copy before moving the file or changing browsers. **Import** merges a saved CSV from this reader after validating all identities and asks before overwriting a conflicting comment. Blank or omitted rows leave local notes alone. The first enlarged reader’s local notes and `intreccio-enlarged-1` CSVs from the same build load as general comments. If you downloaded a fresh copy, export the notes from your old file and import them here. The comparison reader uses a separate decision format.

Each `intreccio-enlarged-2` record uses quoted UTF-8 fields with a byte-order mark at the start of the file. Read with `csv.DictReader` and `open(path, encoding="utf-8-sig", newline="")` to preserve line breaks and literal text.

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

The reader opens at the first change, or A when the builds match. Search for `=dollar.superior` to examine the raised currency sign. Choose **View dollar** beside the name to inspect the full-size dollar and **Back** to return. Search by name, character, U+ code, face, occurrence, part, role, finding or source. Prefix a case-sensitive name with an equals sign, for example `=A`. Filters match instances. The page keeps the whole family visible for context. Square brackets move between matching pages. Back restores the state before following a linked drawing.

- Use **Ink changes** for drawings, **Mark anchors** for positioning and **All changes** for their union with other recorded changes. **C** toggles the change filter. The toolbar counts changed and reviewed instances on the open page. A placement can appear in more than one filter.
- Hold **F** or the **Hold to flip** button to place Before in the middle panel. Release to switch back to After in place.
- **Highlight** makes small edits stand out. Orange shows removed ink, blue shows added ink and pale grey shows common ink. This mode boosts alpha differences eightfold and extends colour by approximately one screen pixel. Use **Exact overlay** for unamplified signed differences at the selected zoom. The two source panels render the original paths directly. Outlines and single-layer views are also available.
- **Zoom changes** opens an enlarged comparison centred on the strongest change. Click any number on the map or its matching button below. A target uses the native origin and Highlight mode. **Full glyph** restores the overall view. Inspect opens at the full view.
- The reader compares alpha coverage on a 768-pixel grid at native origin. It ranks local differences in 3 × 3 neighbourhoods of 24-pixel squares, then displays up to six separated peaks. These are suggested viewing positions. Nearby edits may share a target and rasterization can miss fine distinctions. The map can also target a changed advance and up to three distinct changed anchor locations. Expand **Mark anchors** to see all recorded lookup, subtable, component, class and position changes. Old and new anchors appear as orange and blue rings on the overlay.

All cells on one page use a common em scale. Solid rules show baseline and origin. Dashed rules mark advance. The optional alignment translates Before to coincide with the two minimum ink coordinates of After. It reports the shift in font units and leaves the metric guides fixed. Use native mode to judge placement.

Drag or use arrow keys on a focused drawing to pan. Use +, −, 0 to zoom and reset, or Control or Alt with the wheel. Choose a mapped occurrence to trace its span in magenta on After and Overlay. Whole-drawing records highlight the entire form. Select **Attach selected part to comment** to link your note. Place a pin with a click or enter coordinates in the final drawing's font units relative to its origin.

Build users share the exact source key. Indirect users appear when explicit dependency edges exist. Design comparisons do not establish shared build ownership. Related drawings use constituent links where supplied. The reader cannot infer a missing span. Consult the source manifest for lineage.

### Record choices

All available cells start **unchecked and pending**. Opening a page leaves every decision untouched. Toggle a checkbox to confirm that cell. An explicit check requests refinement. An explicit uncheck means retain. Type a size digit (1 Caption through 4 Display), then R for Regular, I for Italic, B for Bold or O for Bold Italic. Prefix M for Math. Escape cancels. Shortcuts pause in text fields. Missing combinations have no decisions.

Confirming an untouched box explicitly retains the drawing. **Confirm page** confirms all real instances on the page, including Math and nonmatching cells. **Confirm matching** affects only the exact filter matches and asks for confirmation. Comments and pins leave decisions alone. The conflict panel identifies sources with opposing choices. Check the individual occurrences before editing. No choice propagates to other users of a shared part.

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

Import validates the complete snapshot and asks before replacing progress. A pending row from an older reader with the same build identity is normalized to the unchecked default. Explicit decisions retain their original meaning. When the proof or build identity differs it never transfers decisions. With confirmation it carries over comments and pins only when the stable identity and drawing digest match and no local note or pin would be displaced. Remaining notes appear under Guide for manual reconciliation. Keep the old CSV. Even lossless resegmentation can invalidate the conservative digest.

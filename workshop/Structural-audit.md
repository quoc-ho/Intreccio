# Verifying a structural change

An approved family has 20 OpenType files and 16 web files. The independent acceptance list is [tests/fonts.sha256](../tests/fonts.sha256). Keep it outside any routine that generates new baselines. Use the same explicit [build version](../readme.md#build-versions) for both builds. With the reference version, a difference anywhere in these files, including layout, order or metadata, fails the check.

For the fixed internal comparison label, run `python build.py --version=unreleased` and then `(cd build && sha256sum -c ../tests/fonts.sha256)`. The [release checks](../tests/readme.md) cover the current sources.

## Checking the packed fonts

Edit the usual masters and construction sources. The compiler packs their results in two places.

- [compact.py](../src/compact.py) groups left glyphs by their adjustment rows. In each block, right glyphs can share a column only when every value agrees, including zero. The class tables have disjoint left coverage. Explicit exceptions keep precedence. Distinct initial glyphs can move to different blocks for contextual accents, while the rules for each initial glyph keep their order.
- [compact_cff.py](../src/compact_cff.py) shares byte-identical runs of whole Type 2 drawing operations within a face. The caller retains the first operation, hints and masks. Local subroutines return with an empty operand stack and never call another subroutine. The text OTF and its WOFF2 use the same CFF programs.

Run these checks from the repository root after building. Use a fresh temporary directory and only load a tree you generated yourself.

```sh
python tests/text_integrity.py build
work=$(mktemp -d)
python workshop/tree.py "$work/tree.pkl"
python workshop/validate.py "$work/tree.pkl" build
```

The first check decodes every CFF width and verifies metrics, features and ligature carets. The other two independently reconstruct the editable contours, check every compiled path and advance, and compare the non-head tables of the web and desktop forms.

For a new packing change, freeze a comparison build before changing the compiler. Compare the expanded CFF bytecode including hints. Compare explicit pairs in order and expand the class rows over the full right glyph set, preserving the distinction between zero adjustment and no match. Compare contextual rules by first glyph, including order and lookup references. Check all remaining layout data, shaping and rasterization before changing the reference list. A changed hash alone cannot establish equivalence.

## Scope of the stored evidence

The adjudication and propagation register is a frozen reference for the earlier 66,604-slot family. Its signatures predate the new horizontal constructions. The current 73,660-slot build uses the release checks, the expanded drawing inventory and the arrow tests described in [Constructions.md](Constructions.md). The historical structural audit requires its matching sources and binaries. A new full structural sign-off would need a fresh propagation register.

## Reproduce the historical audit

Use the historical checkout and its matching hash list for the commands below. Run on Linux with Python 3.12, a C++17 compiler available as `g++`, FreeType and Cairo. Run from the root with Python assertions enabled. The expanded inventory and ledgers require several gigabytes of working space. Each run uses a fresh output directory.

```sh
export SOURCE_DATE_EPOCH=1798502400
python -m pip install -r workshop/requirements.txt
python build.py --out build --jobs 3 --version=1.5.2
(cd build && sha256sum -c ../tests/fonts.sha256)
python tools/verify_structure.py --after build --out structural-work --jobs 3
```

The last command checks the release files, expands the sources, checks the compiled contours, regenerates both review pages, tests structural reuse and writes a third offline reader. It checks the release files again after the experiments. Every trial is confined to process memory. Run `python tests/structure.py structural-work/catalogue structural-work/propagation` for the faster evidence checks on existing output.

If using the packaged evidence directly, put the two extracted directories named `catalogue` and `propagation` in `structural-work`. The query commands and the evidence checks below read those directories. Rebuilding the diagnostic reports from first principles requires the full command above.

## Reading a decision

Open the construction atlas in a current browser with gzip DecompressionStream support. Select a face and find a glyph by name, character or Unicode code. Paste a complete occurrence such as `Face/glyph@id` to highlight its exact boundary. A 16-digit group key jumps to the first member, with links to the other placements. Use the two queues to browse open questions or the previously flagged groups within a face. Click a row to read the reason and source. Refer to the constituent tab for the proposed contents of a drawing. Integrated parts can be identifiable even when no separate closed contour survives.

A contour index starts at zero. Edge 1 ends at the first command after the move. The implicit closing edge, when present, comes last. A highlight on two separated runs identifies the measured boundaries. The intervening stroke is an inference.

| File in catalogue | What to trust it for |
| --- | --- |
| manifest.json | Source names, path positions, parents, repeated occurrences, transforms and the original proposals |
| relationships.csv.gz | Per-candidate decisions, fitted contour indices where available, and reasons |
| boundaries.csv.gz | Final status of each occurrence. When populated, verified_role supersedes the original label |
| continuity.csv.gz | The two addressed runs, inferred continuity, occupied sections and evidence for or against it |
| adjudication.csv | Counts per face and glyph, including the unresolved entries |
| coverage.csv | Initial drawing inventory. A measured or inferred entry carries no claim of visual approval |

A confirmed edge can mean a verified line direction. A confirmed contour can mean a located outline. Neither implies that all smaller parts have been interpreted. Read the basis column. A rejected candidate conflicts with the evidence. An intentionally independent drawing carries a useful comparison without a constituent edge. A question remains open whenever the test cannot distinguish alternatives.

## Queries

```sh
C=structural-work/catalogue
python workshop/query.py --catalogue "$C" constituents Intreccio-Regular/uni213B
python workshop/query.py --catalogue "$C" contains Intreccio-Regular/o.sc
python workshop/query.py --catalogue "$C" compare Intreccio-Regular/v --direct
python workshop/query.py --catalogue "$C" depends Intreccio-Regular/three
python workshop/query.py --catalogue "$C" users 'Family.json#profiles#three.Body.Regular.full'
python workshop/query.py --catalogue "$C" observed 'Turns.json#Body.BoldItalic.h.shoulder'
python workshop/query.py --catalogue "$C" affected-by Intreccio-BoldItalic/T_h
python workshop/query.py --catalogue "$C" claims Intreccio-Regular/A.sup
python workshop/query.py --catalogue "$C" decision J-c6f4ffa3a238963a
```

The ordinary reader build produces a preliminary design map. After the full audit, `design-candidates.json` preserves the original suggestions, `design.json` contains the accepted composition edges, and `comparisons.json` records lateral comparisons. The directed build graph in `dependencies.json` expresses potential reach. Both directed graphs support forward and reverse traversal, with `--direct` for one step. `observed-users.json` records the final glyphs reached by the particular successful probes, including the additional crown-limit test. Its reverse lookup is `affected-by`. It is already expanded to glyphs.

## Reuse and propagation

The three and five constructions have shared controls. Each glyph retains the surrounding bowl, width and fit. Cedilla and ogonek use a core by cut and weight together with a fitting for the local ending, inclination and scale. A copied contour, a shared generating procedure and a common partial interval are different editing contracts. Consult `ancestry.csv` in the propagation directory and follow the ordered placement records in `member-origins.csv.gz` before editing a member. The contour register freezes the member sets by identity. A family-wide count alone cannot detect a member changing groups.

1. Record the intended owners and recipients before moving anything. Test old sources separately and take the union of their observed destinations. Keep independent controls for other weights, ends or functions when their adjustments need to vary separately.
2. Run the isolated experiments. A grouping gets credit only if a common intervention changes the relative shape of every member. Use `groups.csv.gz` for the required placements and any other users of that source. Its witness line is in `ancestry.csv` and refers to the CSV line in `trials.csv.gz`, counting the heading as line 1. Check the action column to distinguish a parameter edit from an intervention at a generated boundary.
3. In a separate process, replay disjoint interventions against every glyph, with normal compiler caches and no pruning. The final blank batch checks restoration. Compare coordinates and advances with the isolated trials. These temporary drawings are never installed or written as fonts. A response can be a change in a control point below raster resolution.
4. Inspect `scope-exceptions.csv.gz` for potential edges with no observed effect. A component can contribute only a limit, a translated fragment or an interval hidden by a later operation. Test a different coordinate or parameter before declaring such an input dead. A plausible explanation is a lead for review. The archived propagation summary includes the supplementary limit tests.
5. Check the three graph signatures and the unchanged file hashes. For a deliberate source migration compare the predicted replacement graph with the regenerated graph first. Update only the affected structural contracts after reviewing each individual change. Never refresh the approved binary hashes for a structural refactor.

## Resume an open question

Start with the individual occurrence, its parent and the competing interpretations in the evidence. Inspect the native filled form, positions in the fitted variant and both sides of each stroke. Follow the source through repeated and transformed placements. Record a decision in the relevant rule in `anatomy.py`, `interpret.py` or `continuity.py`, with a geometric condition and an unchanged control. Retain the original proposal. Run the audit again in a new directory and compare the exact changed IDs. Keep visual recommendations in the design backlog until a separate design change is approved.

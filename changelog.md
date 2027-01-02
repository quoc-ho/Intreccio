# Intreccio and Intreccio Math

## 2.0.3 · 2 January 2027

- **Smaller fonts** — Repacked kerning pairs and contextual mark positioning. The 36 font files are 5.1% smaller in total. Outlines, hints, spacing, shaping and math layout retain the 2.0.2 design.
- **Maintenance** — Grouped equivalent spacing rows and removed redundant superior-digit adjustments. Added [lookup tracing](src/DESIGN.md#trace-a-pair) and [layout comparisons](tests/readme.md#compare-layout-builds).
- **Documentation** — Streamlined the installation guide and repository notes. Added direct links to the release ZIP, specimen, glyph sheet and poster.

## 2.0.2 · 2 January 2027

**Upgrade note.** Recheck line breaks, especially around nonbreaking spaces, small capitals and italic descenders. Check tables containing Body Bold 8 or Display Bold *40* and *44*.

- **Text** — Refined mixed capitals, small-cap *NT*, bold *F*, italic descenders and Greek punctuation. Matched Regular nonbreaking spaces to word spaces and corrected the tabular figures above.
- **Specimen** — Restored even tracking in small-cap labels and running heads. Added PDF position checks alongside untracked shaping tests.
- **Compatibility** — Separated the Bold Italic sharp S and question mark alternates. Named the text sets, corrected Macedonian and Serbian language tags, declared four-style families and added ligature carets.
- **Packaging** — Shared repeated Type 2 instructions and compacted kerning tables. Preserved outlines, hints, character coverage and math constructions. Development builds keep their exact labels and use a neutral numeric revision.

## 2.0 · 1 January 2027

**Upgrading from 1.x.** Replace the fonts and `intreccio.sty` together. Install all 20 OTFs for automatic selection or use `\usepackage[body]{intreccio}` with the five Body fonts.

- **Optical sizes** — Added Caption, Subhead and Display to Body for text and math. Text switches at 8.5, 13 and 20 pt. Math follows the base size. The web package includes 16 WOFF2 files.
- **Text** — Redrew upright *s*, refined the larger *t* forms, italic stems and *Th*, and adjusted figures, accents, Greek, enclosed letters and spacing. Added combining *l* and *z*, angle signs and a measurement dot.
- **Mathematics** — Added native horizontal arrows through 16 em and assemblies for longer spans. Refined operator spacing, primes, scripts, fractions, accents and braces.
- **Documentation** — Added an 18-page specimen with English and Vietnamese memoirs, an A3 poster, a glyph sheet and illustrated LuaLaTeX examples.
- **Development** — Separated design relationships from build dependencies. Added propagation tests, two offline proof readers and a common build label for fonts, package and documents.

## Earlier releases

| Version | Date | Main changes |
|---|---|---|
| 1.5.2 | 24 December 2026 | Aligned italic *i l u* stems at 10°, refined *ffl* and the crown of *s*, and carried those changes into math. Corrected links in the ZIP. |
| 1.5.1 | 24 December 2026 | Reduced the apparent slant of italic *s* in both weights. Updated spacing, anchors, hints and script forms. |
| 1.5 | 22 December 2026 | Introduced `intreccio.sty`, the illustrated guide and bundled examples. Added outline-based subscript fitting without changing the fonts. |
| 1.4 | 21 December 2026 | Refined italic pairs, joins and hints. Strengthened Fraktur and added smaller math designs. Improved spacing around indices, fractions and integrals. |
| 1.3.6 | 21 December 2026 | Redrew Greek text and its math counterparts. Added precomposed Modern Greek vowels, marks and punctuation mappings. |
| 1.3.5 | 21 December 2026 | Reduced italic word spaces. Refined pair spacing and clearance for combining marks in Latin and Greek. |
| 1.3.4 | 21 December 2026 | Rebalanced integral sidebearings and introduced optional LuaLaTeX spacing before the integrand. |
| 1.3.3 | 21 December 2026 | Revised products, coproducts, integrals, arithmetic signs and associated kerning and hints. |
| 1.3.2 | 21 December 2026 | Redrew the *Th* join in every style and tightened italic pairs around *o*, including accented and ligated forms. |
| 1.3.1 | 20 December 2026 | Added ℓ, mathematical alphabets and combining signs to text. Refined mathematical monospace *m*. |
| 1.3 | 20 December 2026 | Renamed the families Intreccio and Intreccio Math. Preserved the 1.2 drawings and layout. |
| 1.2 | 20 December 2026 | Refined **C G S** terminals, related letters, braces and enlarged signs. Updated spacing and hints. |
| 1.1.9 | 19 December 2026 | Recentered accents on capital and small-cap **E**, including Vietnamese circumflex stacks. |
| 1.1.8 | 19 December 2026 | Rebalanced apostrophes, quotes and punctuation against neighbouring letters. |
| 1.1.7 | 19 December 2026 | Repositioned Vietnamese tones and italic accents. Updated kerning and hint masks. |
| 1.1.6 | 19 December 2026 | Rebalanced the right leg and crossbar of double-struck 𝔸. |
| 1.1.5 | 19 December 2026 | Refined spacing around mathematical italic *f* and descenders. Separated Greek capital glyph IDs for kerning. |
| 1.1.4 | 19 December 2026 | Smoothed italic *x*, Greek diagonals and related turns. Updated *f* and long *ſ* spacing. |
| 1.1.3 | 19 December 2026 | Shared ascender heads, terminals and serif details. Refined kerning, hinting and math script attachment. |
| 1.1.2 | 19 December 2026 | Tightened mathematical *d* before italic *f* in differentials. |
| 1.1.1 | 19 December 2026 | Strengthened downstrokes and updated related curves, spacing, vertical hints and mathematical letters. |
| 1.1 | 19 December 2026 | Strengthened shoulder joins. Refined text and math spacing, restored raised and lowered digits and added contextual mark spacing. |

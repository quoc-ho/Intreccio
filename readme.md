# Intreccio & Intreccio Math

Intreccio is a humanist serif family for books and scholarly papers. It covers Latin, Vietnamese and Modern Greek. Each of its four optical sizes includes Regular, Italic, Bold, Bold Italic and a companion OpenType math font. All sixteen text faces also ship as WOFF2.

[Specimen](https://github.com/quoc-ho/Intreccio/releases/latest/download/Intreccio-Specimen.pdf) · [A3 poster](https://github.com/quoc-ho/Intreccio/releases/latest/download/Intreccio-Poster.pdf) · [Glyph index](https://github.com/quoc-ho/Intreccio/releases/latest/download/Intreccio-Glyphs.pdf)

The 18-page Trama specimen opens with a linked contents page after the cover. The memoir begins in English with *The blue thread* on pages 3–4 and continues in Vietnamese with *Tên một màu xanh* on page 5. Pages 6–10 feature an editorial, a popular science article and a recipe. Pages 11–18 pair analysis, number theory, higher category theory and geometric representation theory with Intreccio Math. Select the running head or page number to return to the contents. The glyph index uses Body to show the shared glyph order.

**Upgrading from 1.x.** Replace the older fonts and `intreccio.sty` together. Automatic optical selection needs all 20 OTFs. To keep the five-font setup, install the four Body text faces and Intreccio Math and use `\usepackage[body]{intreccio}`. Check line and page breaks when reprinting an existing document.

## Optical sizes

| Text size in TeX points | Text family | Math family |
|---|---|---|
| Below 8.5 | Intreccio Caption | Intreccio Math Caption |
| 8.5 to below 13 | Intreccio | Intreccio Math |
| 13 to below 20 | Intreccio Subhead | Intreccio Math Subhead |
| 20 and above | Intreccio Display | Intreccio Math Display |

## LuaLaTeX

The font ZIP contains an illustrated guide at `doc/intreccio.pdf`. Try the [example paper](samples/Intreccio-Paper.tex) from the extracted `samples/tex/` folder with `lualatex Intreccio-Paper.tex`. Run LuaLaTeX twice on the [complete specimen](samples/Intreccio-Specimen.tex) to populate the contents and references. Keep `tracked-labels.tex` and the adjacent `trama/` folder with the main TeX file. The folder contains the vector cover and the editable reading, science and mathematics sections.

Install the [package](samples/intreccio.sty) and fonts for your account by running these commands from the extracted `otf/` folder on a TeX Live system.

```sh
tree="$(kpsewhich -var-value=TEXMFHOME)"
mkdir -p "$tree/tex/latex/intreccio" "$tree/fonts/opentype/intreccio"
cp intreccio.sty "$tree/tex/latex/intreccio/"
cp Intreccio*.otf "$tree/fonts/opentype/intreccio/"
luaotfload-tool --update
```

Compile with LuaLaTeX. Use one of these declarations in your preamble.

```tex
\usepackage{intreccio}              % automatic optical sizes
\usepackage[body]{intreccio}        % Body throughout, including mathematics
\usepackage[displaymath]{intreccio} % automatic text, Display equations
```

Text follows the current size in all four styles. The math face follows the base size when the package loads. It remains fixed throughout the document so that the math engine can choose its own script and nested-script designs. Select a specific equation face with `captionmath`, `bodymath`, `subheadmath` or `displaymath`. The `body` option takes priority and needs only the five Body files. The alias `bodyonly` does the same. The default is `opticals`.

Use `\usepackage[manual]{intreccio}` to select them yourself with `\setmainfont` and `\setmathfont` while keeping the math adjustments.

For finer control, place any of these definitions **before** `\usepackage{intreccio}`.

| Definition | Effect |
|---|---|
| `\def\IntreccioFontPath{./fonts/}` | Load the OTF files from this folder in automatic mode. Keep the trailing slash. |
| `\def\IntreccioSkipOperatorSpacing{}` | Keep the engine’s default operator kerning, upright letter spacing and fence spacing. |
| `\def\IntreccioSkipIntegralSpacing{}` | Keep TeX’s default spacing between integrals and integrands. |
| `\def\IntreccioSkipSubscriptSpacing{}` | Keep the font’s original subscript spacing, including loose pairs such as `\mathbf{y}_j`. |
| `\def\IntreccioSkipAccentSpacing{}` | Disable spacing adjustments for operators, accents, scripts and integrals. |
| `\def\IntreccioSkipArrows{}` | Keep the AMS leader macros. The font still supplies native wide accents. |
| `\def\IntreccioSkipTallSigns{}` | Keep very tall radicals and bars as font glyphs instead of drawing them as PDF paths. |

### Functions and delimiters

Write `\exp(x)`, `\exp\bigl(-t(1-\lambda)\bigr)` or `\exp\left(\frac{x}{t}\right)` without manual negative space. The package uses the upright font’s pair kerning inside operator names and allows for the projecting top of *f* in `\inf[t]`. A closing bracket also makes room for the tail in `[\mathbf{Q}]`. Explicit `\!` and `\mkern` override the automatic fit at that boundary. These adjustments require the bundled package under LuaLaTeX.

### Arrows with unicode-math

For a minimal LuaLaTeX or XeLaTeX setup with the new Math font installed, use

```tex
\usepackage{mathtools}
\usepackage{unicode-math}
\setmathfont{IntreccioMath-Regular.otf}
```

See **Labelled arrows and vectors** in `doc/intreccio.pdf` for examples with both standard and package settings. **Operators, fences and primes** shows the effect of the spacing controls. Use `\xrightarrow[below]{above}` as usual. Load `mathtools` for `\xRightarrow` and the other extended commands.

AMS and mathtools typeset several overlapping signs for most labelled arrows. The shaft edges now agree. Some PDF viewers can still show darker pixels where those signs overlap. PDF text extraction can also include the repeated signs. The legacy `\xmapsto` and `\xhook...` fills can request old symbol slots. The bar can become a 7, and the hooks can come from another font. Use `\mapsto`, `\hookrightarrow` and `\hookleftarrow` for fixed arrows. For short labels use `\overset{f}{\longmapsto}` or `\overset{\iota}{\hookrightarrow}`.

With LuaLaTeX, this syntax selects a native stretchy arrow directly. The first argument is the default math family. Change the hexadecimal character to `21AA` for a rightward hook or `21D2` for a double arrow.

```tex
\[ x \mathrel{\Uoverdelimiter 0 "21A6 {\;\varphi\;}} \varphi(x) \]
```

For existing manuscripts that use labelled arrows, load `mathtools` and the supplied `intreccio` package in LuaLaTeX. It retains AMS measurement and the positions of both labels. A short adapter asks the engine for the matching MATH variant, including for `\xmapsto` and both hooks. Glyphs through 16 em are available in one piece. Wider constructions use overlapping parts, so their text extraction and edge pixels depend on the reader. AMS commutative diagrams use their own leader mechanism.

## Web

Open the [interactive specimen](samples/Intreccio.html) to compare all four cuts with your own words. The automatic view uses the point ranges above. For a website, keep the WOFF2 files alongside `web/Intreccio.css`, link that stylesheet, and assign the static families by role.

```css
body       { font: 1rem/1.48 Intreccio, serif; }
figcaption { font: .8rem/1.4 "Intreccio Caption", serif; }
h2         { font: 1.4rem/1.2 "Intreccio Subhead", serif; }
h1         { font: 3.2rem/1.08 "Intreccio Display", serif; }
```

## OpenType features

| Text feature | Effect |
|---|---|
| `liga` | Standard ligatures, including *Th*, *fi*, *ffi* and *ffl* |
| `smcp`, `c2sc` | Small caps from lowercase or uppercase letters |
| `onum`, `lnum` | Old-style or lining figures |
| `pnum`, `tnum` | Proportional or tabular figures |
| `sups`, `sinf`, `dnom` | Superscript, scientific subscript or denominator digits |
| `swsh` | Long-tailed *Q* with a shorter variant for tight spacing |
| `ss02` | Alternate sharp S (ß and ẞ) |
| `ss09` | Alternate question mark (?) |

Text ligatures provide caret stops between the original letters. Applications can use them when placing the cursor or selecting part of a ligature. The two text stylistic sets work independently. For example, `font-feature-settings: "ss02" 1` leaves the question mark in *Straße?* unchanged. Math has its own stylistic sets.

### Intreccio Math

| Math feature | Effect |
|---|---|
| `ss01` | Alternate double-struck letters, digits and symbols |
| `ss02` | Alternate partial derivative signs (∂), including italic and bold forms |
| `ss03` | Alternate regular and bold script capitals |
| `ss04` | Semibold variants of bold Latin and Greek letters and digits |
| `ss05` | Extra-bold variants of the same letters and digits |
| `ss06` | Horizontal bar on ℏ |
| `ss07` | Round-ended integrals, including multiple and contour integrals, in inline and display math |
| `ss08` | Alternate regular script capitals and lowercase letters |
| `ss09` | Spacing forms of the combining tilde above and below |
| `ss10` | Alternate italic h, bold italic h and ℏ |
| `ss11` | Larger operators and relations, including +, ×, =, ≤ and ∈ |
| `pnum` | Proportional ordinary and bold digits |
| `dtls` | Dotless forms of i and j for accents |
| `ssty` | Optical variants for scripts and nested scripts |
| `kern` | Pair spacing for supported glyphs in a shaped run |

To use round-ended integrals with installed fonts, select the math font in manual mode.

```tex
\usepackage[manual]{intreccio}
\setmainfont{Intreccio}
\setmathfont[RawFeature={+ss07}]{Intreccio Math}
```

Combine sets with `RawFeature={+ss01;+ss07}`. Choose one of `ss04` and `ss05`. Leave `dtls` and `ssty` to the math engine. Page 2 of the PDF guide compares all eleven sets.

## Credits

Quoc Ho based Intreccio on Michael Sharpe’s ETbb and Dmitry Krasny’s ET Bembo for Edward Tufte. The text faces also draw on ETBook, XETBook and Cardo.

Intreccio Math draws on EB Garamond Math, [Garamond-Math](https://ctan.org/pkg/garamond-math) by Yuansheng Zhao and Xiangdong Zeng, Euler and STIX Two Math.

© 2026 Quoc Ho · [SIL Open Font License 1.1 and full credits](OFL.txt)

### Small capitals in running heads

The specimen uses Body Regular at 10.3 pt with true small capitals and 0.09 em of tracking. Its short labels use `\TrackedLabel{9}{intreccio}` from `tracked-labels.tex`. It keeps the label free of discretionary hyphenation points and keeps zero-width marks attached. Paragraphs retain their normal hyphenation. For ordinary untracked small capitals use `\textsc{…}`.

## Building from source

**Version 2.0.2** · [Release notes](changelog.md)

Use the exact tag `2.0.2` for this release. To reproduce the fonts locally, run `python build.py --version=2.0.2` with the dependencies below. For the current font storage and comparison procedure, see [Verifying a structural change](workshop/Structural-audit.md).

For outline work see [Editing a family of drawings](workshop/Constructions.md). The guide covers the two relationship maps, shared profiles, partial-curve illustrations and the independent drawing tests.

[Download the published fonts](https://github.com/quoc-ho/Intreccio/releases/latest/download/Intreccio-Fonts.zip)

Use Python 3.12 in a virtual environment. Run from the repository root.

```sh
python -m pip install -r requirements.txt
python build.py --jobs 4
```

This creates `build/otf`, `build/web` and `build/samples`. Use `--out` for a different destination or `--no-web` for a desktop build. The samples in this repository use `../build/otf/` and `../build/web/`. Those paths are adjusted for the release ZIP during the build.

For a release install LuaLaTeX with the packages in [the workflow](.github/workflows/build.yml) and run the same commands as CI.

```sh
python -m pip install -r tools/requirements.txt
bash tools/ci.sh --version=2.0.2
```

The release job compiles from scratch, checks the fonts, runs layout and optical selection tests, then typesets the bundled examples, guide, specimen and glyph index. It writes `dist/Intreccio-Fonts.zip` and the three public PDFs. Pushing a release tag publishes the verified assets on GitHub under that tag. Branch builds and manual runs leave releases untouched. A manual workflow run also packages both offline readers in the separate `Intreccio-Review` artifact.

### Build versions

Both `python build.py` and `bash tools/ci.sh` accept `--version`. Each invocation uses one version for every text and Math font, the web fonts, the LaTeX package and the documentation. The full release also puts that version on the specimen cover, poster, glyph index and guide. The example paper records it in its PDF subject.

| Build | Version |
|---|---|
| GitHub Actions on a tag | Exact tag name from `GITHUB_REF_NAME`, including any leading `v` |
| Other GitHub Actions runs | Full commit SHA from `GITHUB_SHA`. On a pull request this identifies the merge commit tested by the workflow. |
| Either command with `--version` | The supplied text, for example `proof-january` |
| Either command without `--version` | Current UTC date and time, for example `2027-01-01T03:04:05Z` |

The workflow passes the value explicitly. Local builds use the UTC default even inside a Git checkout. No Git executable or repository is needed to build a downloaded source archive. `SOURCE_DATE_EPOCH` controls reproducible file timestamps independently of the version.

```sh
# Build the fonts and samples for the checked-out commit.
python build.py --version="$(git rev-parse HEAD)" --jobs 4

# Reuse the exact version of a previous local build.
bash tools/ci.sh --version="$(cat build/VERSION.txt)"
```

Find the exact label in `VERSION.txt`, OpenType name ID 3 and the documentation. Name ID 5 starts with a numeric version and includes the build label. The CFF version preserves ASCII labels and percent-encodes non-ASCII labels. Git hashes and UTC times have no release number. These builds use `0.000` as the numeric placeholder in name ID 5, the fixed-point `head.fontRevision` and the WOFF2 header. Numeric tags that fit the family’s convention supply the actual revision. For the tag `2.0.2`, the numeric revision is `2.002` and name ID 5 reads `Version 2.002; 2.0.2`. Use the development fonts by file path to avoid a conflict with an installed release.

Verify the actual files with `sha256sum -c fonts.sha256` in the extracted ZIP or build directory. CI validates the requested version on all 36 fonts and restores only version fields on temporary copies before comparing them with the [independent reference hashes](tests/fonts.sha256). The internal comparison label is `unreleased`. To compare two builds byte for byte, use the same explicit version and the pinned tools.

When changing a feature, update its [guide examples](doc/intreccio.tex) in the same change. The [guide checks](tests/readme.md#maintaining-the-illustrated-guide) compare the typeset pages with the fonts and package in the release.

## Drawing and review

See [The italic](workshop/Italics.md) for drawing controls, reference specimens and examples of optical corrections. [Verification](workshop/Verification.md) gives a repeatable comparison with an earlier build.

- [Source structure and design principles](src/DESIGN.md) and [optical masters](src/Opticals/readme.md)
- [Structural audit, live propagation and the construction atlas](workshop/Structural-audit.md)
- [Construction, shared parts and audit workflow](workshop/Guide.md)
- [Offline readers and CSV formats](review/README.md)
- [Checks and reference policy](tests/readme.md)

After a full build, install the review dependencies and run the generator on Linux with a C++17 compiler.

```sh
python -m pip install -r workshop/requirements.txt
python tools/review.py
```

Open `work/Review.html` locally. Supply `--before /path/to/previous-build` to compare with a build containing `otf/` and `web/`. Without a baseline the reader displays the current family with all decisions pending.

Open `work/enlarged-review.html` to examine the current drawings at a consistent scale. Text and Math remember their zoom separately. Press **G** for metric guides, **Z** to fit the current glyph and **0** for 100%. Use the arrow keys to browse and **F** for full view. Click a point on the drawing and type a comment. Repeat for as many points as you need. **Export CSV** writes one row per comment with the source references and any pin coordinates in font units. Both readers work offline.

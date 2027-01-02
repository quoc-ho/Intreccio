# Intreccio & Intreccio Math

**[Download the latest release (ZIP)](https://github.com/quoc-ho/Intreccio/releases/latest/download/Intreccio-Fonts.zip)** · [Specimen (PDF)](https://github.com/quoc-ho/Intreccio/releases/latest/download/Intreccio-Specimen.pdf) · [Glyph sheet (PDF)](https://github.com/quoc-ho/Intreccio/releases/latest/download/Intreccio-Glyphs.pdf) · [A3 poster (PDF)](https://github.com/quoc-ho/Intreccio/releases/latest/download/Intreccio-Poster.pdf)

Intreccio is a humanist serif for literary and scientific works. It supports Latin, including Vietnamese, and Modern Greek. Each optical size includes Regular, Italic, Bold, Bold Italic and a matching OpenType math font.

## Start here

Extract the ZIP and keep its folders together.

- **Desktop** — Install the fonts in `otf/`. The family includes 16 text fonts and four math fonts.
- **LuaLaTeX** — From `samples/tex/`, run `lualatex Intreccio-Paper.tex` to try the [example paper](samples/Intreccio-Paper.tex) without installing the fonts.
- **Web** — Open `samples/web/Intreccio.html` to try your own text. For a website, copy `web/` with its 16 WOFF2 files, link `web/Intreccio.css` and use the family names below.

The illustrated guide in `doc/intreccio.pdf` covers OpenType features, installation, optical sizes and math spacing. The glyph sheet shows the shared glyph order using the Body faces.

## Optical sizes

| Cut | TeX size | Desktop and CSS family | Math family |
|---|---|---|---|
| Caption | Below 8.5 pt | Intreccio Caption | Intreccio Math Caption |
| Body | 8.5 to below 13 pt | Intreccio | Intreccio Math |
| Subhead | 13 to below 20 pt | Intreccio Subhead | Intreccio Math Subhead |
| Display | 20 pt and higher | Intreccio Display | Intreccio Math Display |

The LuaLaTeX package follows the current text size. It selects one math font at load time, using the same ranges. Each math font supplies its own script and nested-script forms. On the web, select a family explicitly for each role.

## LuaLaTeX

For a self-contained project, put `intreccio.sty` and the 20 OTF files from `otf/` beside your document. Compile with LuaLaTeX.

```tex
\documentclass{article}
\usepackage{intreccio}
\begin{document}
The mean of $f$ on $[0,1]$ is $\mu=\int_0^1 f(x)\,dx$.
\end{document}
```

- **Body only** — Use `\usepackage[body]{intreccio}` with the four Body text fonts and `IntreccioMath-Regular.otf`.
- **Fixed math size** — Choose `captionmath`, `bodymath`, `subheadmath` or `displaymath` to override math while text follows the size table.
- **Labelled arrows** — Load `mathtools` before `intreccio` for commands such as `\xRightarrow` and `\xmapsto`.

When upgrading from 1.x, replace the fonts and package together. Check line and page breaks in existing work.

© 2026 Quoc Ho · [SIL Open Font License 1.1 and credits](OFL.txt)

## Building from source

**[Version 2.0.3](changelog.md)** · [Workflow](.github/workflows/build.yml) · [Release checks](tests/readme.md)

From the repository root, use Python 3.12 in a virtual environment.

```sh
python -m pip install -r requirements.txt
python build.py --version=2.0.3 --jobs 4
```

The fonts and examples go to `build/`. Use `--out` to change the destination or `--no-web` to omit web files. The [web specimen](samples/Intreccio.html) and [print specimen](samples/Intreccio-Specimen.tex) in this checkout expect the default build path.

For the full release, install the TeX Live packages listed in the workflow and run

```sh
python -m pip install -r tools/requirements.txt
bash tools/ci.sh --version=2.0.3
```

The release build checks all 36 fonts, compiles the guide and samples, and writes the ZIP and three public PDFs to `dist/`. Only a tag push publishes a GitHub release. A manual run also generates the [offline readers](review/README.md).

### Build versions

| Build | Label used in fonts and documentation |
|---|---|
| GitHub Actions on a tag | Exact tag name, including any leading `v` |
| Other Actions runs | Full `GITHUB_SHA` of the tested commit |
| Local build with `--version` | Supplied value |
| Local build without `--version` | Current UTC date and time, even inside Git |

Both commands accept the same version argument. Use the exact tag and pinned dependencies to reproduce a release. Check `VERSION.txt` and run `sha256sum -c fonts.sha256` in the build or extracted release directory. See the [reference policy](tests/readme.md#reference-policy) for numeric revisions and comparison hashes.

### Maintaining the family

- [Design and source map](src/DESIGN.md) · [Optical masters](src/Opticals/readme.md) · [Italics](workshop/Italics.md)
- [Trace a glyph](workshop/Guide.md) · [Edit shared parts](workshop/Constructions.md) · [Check structural changes](workshop/Structural-audit.md)
- [Compare builds](workshop/Verification.md) · [Update the illustrated guide](tests/readme.md#maintaining-the-illustrated-guide)

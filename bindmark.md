> built 2026-12-23 03:22 UTC from b5e67d4 (main) · bindmark 0.0.12. Details: build_info.json

# index.html.md

# bindmark

Bind Markdown chapters and SVG figures into a book: themed, self-contained HTML for people, plain Markdown with `llms.txt` for agents, from one source.

```bash
pip install bindmark
bindmark build chapters/                 # -> build/full/human/ and build/full/agent/
bindmark build chapters/ --cut public    # -> build/public/...: private spans stripped, fails closed
bindmark lint chapters/                  # figure density and figure records, as warnings
```

```python
import bindmark
bindmark.build("chapters/", title="My book", cut="public")
```

## What it does

- **Self-contained HTML.** One page per chapter and one assembled book page. SVG figures are inlined, so they follow the reader’s light or dark theme; raster images are embedded. Captions are numbered. Wide tables scroll in their own box. No script, no remote resource: the page survives a share link and reads on a phone.
- **Two editions from one source.** Blocks carry a role from a closed vocabulary (`detail`, `agent-only`, `human-only`); one file, `editions.yaml`, says what each edition does with each role. Untagged text is in every edition, so an existing manuscript builds unchanged.
- **A public cut that fails closed.** Private passages sit between `<!-- private:begin -->` and `<!-- private:end -->`; a public rewording between `<!-- public:begin -->` and `<!-- public:end -->`. An unbalanced, nested or unknown marker stops the build; a file marked `visibility: private` is never built publicly; a file with no `visibility` is refused by the public cut; markers in front matter or `figures.yaml` are refused; inlined SVGs are cut too and lose their comments, metadata and scripts; web images are refused; every file written is scanned for marker remnants.
- **An agent edition.** One Markdown file per chapter, starting with its summary, figures described in words with a link to the image, plus `llms.txt` and `llms-full.txt`.
- **A figure lint.** Figures per 1000 human-visible words, the longest stretch without a visual, sections without a figure, and whether each figure is a complete record. Thresholds are data and every one is an estimate; warnings never block a build.
- **Chart helpers.** `bar_chart` and `timeline` return SVG that carries the theme’s style block, so a figure looks right alone and inlined. `bar_chart(..., reference=(value, label))` draws a limit (a budget, a target) as a dashed rule, never as a bar. Series are numbered 1..6 (six colours, kept apart for colour-blind readers); `bar_chart(..., legend={1: "chord tone", 2: "tension"})` names them in a row of swatches under the bars. A bar or timeline label too long for its room is drawn smaller, then cut, keeping the whole text in a `<title>`.

## Writing chapters

A chapter is Markdown with optional YAML front matter:

```markdown
---
title: The method
visibility: public            # public | public-after-scrub | private
summary: One paragraph for the agent index.
group: 2                      # optional accent colour (1..3)
---

# The method

![**Three steps, each with one thing to watch.** Mix, rest, bake.](../figures/f02-steps.svg "Three boxes in a row: mix, rest, bake."){sees="the order at a glance"}

::: {.detail title="How the timing was measured"}
Supporting prose: collapsed in the human HTML, inline for agents, end notes in print.
:::

## Checklist {.agent-only}
A role on a heading applies to its whole section.

::: callout
Layout classes (`callout`, `pullquote`, `margin`) place and style; they never filter.
:::
```

A folder of chapters is read in order: chapters with a numeric `order` in their front matter first, by that number, then the rest in natural name order (`ch2` before `ch10`). Files passed one by one keep the order given (`bindmark.chapter_paths` does the expansion).

A link to a part the edition leaves out (an `agent-only` section, in the human edition) is dropped and its text kept, so the page carries no dead link; `lint` reports it as `dangling_anchor`. A collapsed `detail` section keeps its heading’s id, so a link to it lands there and opens it (Chrome 97, Firefox 139, Safari 26.2 or later).

A figure is a record: its id is the file stem (or `{#id}`), the caption’s first bold sentence is its claim and alt text, the image title is the description agents read, and `sees="..."` says what it lets the reader see without working it out. An optional `figures.yaml` beside the images adds or overrides these fields by id. A source file with the same stem (`f01.py`, `f01.dot`, …) counts as the figure’s source.

## Output layout

```default
build/<cut>/human/<stem>.html           one page per chapter      (outputs: "chapters")
build/<cut>/human/book.html             the whole book, one page  ("book")
build/<cut>/human/print/book.print.html the print page            ("print")
build/<cut>/agent/<stem>.md, llms.txt, llms-full.txt, figures/   ("agent")
```

`build(..., outputs=["agent"])` (or `--outputs agent`) builds a subset. Chapters marked `visibility: private` are skipped in the public cut and listed under `"skipped"` in the result.

**Building again into the same folder.** Each build lists the files it wrote in `.bindmark.json`, at the root of the output folder. A public build then removes every listed file it did not make itself, so a figure or a chapter that has become private does not stay in a folder you publish. The folder therefore holds one build: give each book its own, and ask for all the outputs in one call (`outputs=["agent", "print"]`, not two calls). A file bindmark did not write, or that was changed since, is never removed, and a build that would write over one of the book’s own chapters or figures is refused. The result says what was removed (`"removed"`) and what was found and left in place (`"leftovers"`), and a warning names both. A folder built by bindmark 0.0.12 or earlier has no list, so the first public build only names what it finds there: check those files, or build into an empty folder. A full build removes nothing.

## Editions

The default `editions.yaml` (pass your own with `editions=` or `--editions`):

```yaml
roles: [detail, agent-only, human-only]
layout: [callout, pullquote, margin]
classes: []            # extra styling classes your project allows
editions:
  agent: {detail: inline,   agent-only: include, human-only: exclude, figures: describe}
  human: {detail: collapse, agent-only: exclude, human-only: include, figures: show}
outputs:
  human-pdf: {edition: human, detail: endnotes}
```

Actions are `include`, `exclude`, `inline`, `collapse` (HTML `<details>`) and `endnotes`. A class in none of the lists is an error, not ignored.

## The public cut

`visibility` says what a file may become: `public` is public as written, `public-after-scrub` is public once its private spans are stripped, `private` is never built publicly.

Only bindmark’s build makes a public cut. Any other tool reading the same source shows the private text, because the markers are ordinary comments, so keep the source repository private while any file holds a private span. The fail-closed rules catch broken markers, not unmarked private text: have someone other than the writer read the public cut before publishing.

```bash
bindmark cut chapters/ch1.md                 # print the public cut of one file
bindmark cut chapters/ch1.md -c full -o x.md # or the full cut, to a file
```

## Seams

| Argument    | Default                                                                                                                                                                                                                                              | Replacement                                                                                                                                                                                                       |
|-------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `theme=`    | the built-in theme: light and dark tokens, font stacks, a token-only stylesheet. The page’s `:root` and each figure’s style block come from the same tokens; figure rules read `var(--token, #hex)`, so a book’s theme restyles every inlined figure | a `Theme`, a tokens file (`.yaml`/`.json` with `light`, `dark`, `fonts`, optional `css`), or a `.css` file                                                                                                        |
| `renderer=` | `print_html`: writes `human/print/book.print.html` with a print stylesheet (details as end notes); print it to PDF from a browser                                                                                                                    | any `(html, out_stem) -> Path` callable (`out_stem` is in a temporary folder, whose files the build copies; give any other file it reads by its full path): WeasyPrint, annals’ `html_to_pdf`, a headless browser |

A tokens file:

```yaml
light: {c1: "#0b6e4f"}
dark:  {c1: "#4fd1a1"}
fonts: {body: "Georgia, serif"}
css: my-book.css        # optional, written against var(--token); added after the default
replace_css: false      # true: my-book.css replaces the default stylesheet
```

A theme’s CSS extends the default stylesheet, so it holds only what differs; a `.css` file passed as the theme does the same. Set `replace_css: true` to start from nothing.

A WeasyPrint renderer (BSD-3-Clause; needs the Pango system library). The page is self-contained, so nothing needs fetching:

```python
from pathlib import Path

def weasyprint_pdf(html: str, out_stem: Path) -> Path:
    from weasyprint import HTML
    out = Path(f"{out_stem}.pdf")
    HTML(string=html).write_pdf(out)
    return out

bindmark.build("chapters/", renderer=weasyprint_pdf, outputs=["print"])
```

Not built in this version, and documented as later replacements: Pandoc with a Lua filter and Typst (typeset PDF, EPUB, DOCX; Pandoc is GPL and would only be run as a separate program), and Quarto. The source stays plain Markdown with pandoc fenced divs, so both can read a project without changes to its content.

## Python API

```python
bindmark.build(paths, *, out_dir=None, title=None, subtitle="", summary="", cut="full",
               outputs=("chapters", "book", "agent", "print"), theme=None, editions=None,
               renderer=None) -> dict
bindmark.lint(paths, *, thresholds=None, editions=None, theme=None, profile=None) -> dict
bindmark.apply_cut(text, cut="public", *, visibility=None, source="<text>") -> str
bindmark.select_edition(text, edition="human", *, editions=None, fmt="html", source="<text>") -> str
bindmark.chapter_html(chapter, *, edition="human", cut="full", theme=None, editions=None, stems=()) -> str
bindmark.chapter_paths(paths) -> list[Path]   # files and folders, in reading order
bindmark.bar_chart(rows, *, title, unit="", theme=None, reference=None, ...) -> str
bindmark.timeline(events, *, title, theme=None, ...) -> str
bindmark.default_editions_text() -> str
bindmark.Theme, bindmark.Finding, bindmark.CutError, bindmark.PrivateFileError
```

`lint` returns `{"ok", "counts", "chapters", "findings"}`; each finding is `{"code", "severity", "path", "line", "message", "section"}` (`Finding.to_dict()`). Thresholds and severities live in `bindmark/data/figlint.yaml`; override any of them with `thresholds={...}` or `--thresholds file.yaml`. The figure-record checks (claim, description, reference) start as warnings on purpose, so an existing manuscript lints without a wall of errors; raise them per project. A severity of `off` mutes a check. **`--profile report`** (`profile="report"`, thresholds in `bindmark/data/figlint-report.yaml`) measures an ordinary report or page instead of a book chapter: `<details>` blocks are folded away and counted (`folds`; the book profile does not fold them), tables and mermaid/graphviz fences count as figures, the book checks `visibility` and `dangling_anchor` are off, and it also reports `lead_words` (the opening paragraph), `first_visual_at` and `links_per_100_words` in `stats` (and the `words_on_show` check), with thresholds, on pages of at least 250 visible words. A figure colour that is not a theme token is an error; colours are read from colour and `style` attributes and `<style>` CSS only, never from text in the figure.

Lower-level pieces (`build_chapter`, `build_book`, `build_agent_edition`, `parse_blocks`, `cut_chapters`, …) are importable from their modules. `build_chapter` and `build_book` write one page and remove nothing.

## Not in this version

EPUB, DOCX and typeset PDF; Mermaid (render diagrams to SVG before the build); interactive figures; cross-references beyond links between chapter files.


# api.html.md

# API reference

| [`bindmark`](_autosummary/bindmark.html.md#module-bindmark)   | bindmark: bind Markdown chapters and SVG figures into a book.   |
|-----------------------------------------------------------------------------|-----------------------------------------------------------------|


# _autosummary/bindmark.html.md

# bindmark

bindmark: bind Markdown chapters and SVG figures into a book.

One source, several outputs: self-contained themed HTML per chapter and for the whole
book, a human and an agent edition chosen by block role, a public cut that strips
private spans and fails closed, `llms.txt` for agents, a print page, and a figure
lint that measures how visual the human edition is.

The names below are the consumer API; everything else is importable from its module
(`bindmark.render`, `bindmark.agent`, `bindmark.checks`, …).

```pycon
>>> from bindmark import apply_cut
>>> apply_cut("a <!-- private:begin -->b<!-- private:end --> c", "public", visibility="public")
'a  c'
```

### Functions

| [`build`](_autosummary/bindmark.html.md#bindmark.build)(paths, \*[, out_dir, title, subtitle, ...])   | Build the requested `outputs` of a book into `out_dir` (see the module docstring).     |
|------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------|
| [`lint`](_autosummary/bindmark.html.md#bindmark.lint)(paths, \*[, thresholds, editions, ...])        | Lint chapters (files or folders); return the report described in the module docstring. |
| [`apply_cut`](_autosummary/bindmark.html.md#bindmark.apply_cut)(text[, cut, visibility, source])          | Return `text` as the given cut sees it (see the module docstring for the rules).       |
| [`select_edition`](_autosummary/bindmark.html.md#bindmark.select_edition)(text[, edition, editions, ...])      | Return the Markdown of `text` as `edition` (an edition or a named output) sees it.     |
| [`chapter_html`](_autosummary/bindmark.html.md#bindmark.chapter_html)(chapter, \*[, edition, cut, ...])      | One chapter as a full HTML page.                                                       |
| [`chapter_paths`](_autosummary/bindmark.html.md#bindmark.chapter_paths)(paths)                                | Expand files and folders into an ordered list of chapter files.                        |
| [`bar_chart`](_autosummary/bindmark.html.md#bindmark.bar_chart)(rows, \*, title[, unit, theme, ...])      | Horizontal bars on one linear scale from 0: `rows` are `(label, value, series)`.       |
| [`timeline`](_autosummary/bindmark.html.md#bindmark.timeline)(events, \*, title[, theme, width, ...])    | A vertical dated list on a rail: `events` are `(date, label, series)`, sorted by date. |
| [`default_editions_text`](_autosummary/bindmark.html.md#bindmark.default_editions_text)()                             | The package's default `editions.yaml`, as text: a starting point for a project's own.  |

### Classes

| [`Finding`](_autosummary/bindmark.html.md#bindmark.Finding)(code, severity, path, line, message)   | One lint result: the schema of every entry of a report's `findings`.   |
|-------------------------------------------------------------------------------------------------|------------------------------------------------------------------------|
| [`Theme`](_autosummary/bindmark.html.md#bindmark.Theme)([light, dark, fonts, css, head, ...])    | Colour tokens, font stacks and a token-only stylesheet.                |

### Exceptions

| [`CutError`](_autosummary/bindmark.html.md#bindmark.CutError)         | A marker problem or a visibility refusal: the cut stops rather than leak.   |
|-------------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`PrivateFileError`](_autosummary/bindmark.html.md#bindmark.PrivateFileError) | The file is marked `visibility: private` and is not part of any public cut. |

### *exception* bindmark.CutError

Bases: [`ValueError`](https://docs.python.org/3/builtins/exceptions.html#ValueError)

A marker problem or a visibility refusal: the cut stops rather than leak.

### *class* bindmark.Finding(code, severity, path, line, message, section=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One lint result: the schema of every entry of a report’s `findings`.

#### to_dict()

A JSON-ready dict with every key present.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### *exception* bindmark.PrivateFileError

Bases: [`CutError`](_autosummary/bindmark.cut.html.md#bindmark.cut.CutError)

The file is marked `visibility: private` and is not part of any public cut.

### *class* bindmark.Theme(light=<factory>, dark=<factory>, fonts=<factory>, css='', head='', measure='68ch', replace_css=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Colour tokens, font stacks and a token-only stylesheet.

`css` is added after the default stylesheet, so it states only what differs;
with `replace_css=True` it replaces the default instead. `head` is extra HTML
for the page’s `<head>` (for example a font link). It is empty by default so a
built page makes no network request.

#### colours()

Every colour value of the theme, lower-cased (for the figure colour check).

* **Return type:**
  [`set`](https://docs.python.org/3/builtins/stdtypes.html#set)

#### root_css()

The `:root` custom properties, light by default, dark on preference or `data-theme`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### stylesheet()

The full page stylesheet: generated tokens, the default CSS, then the theme’s CSS.

With `replace_css` the theme’s CSS stands in for the default.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### svg_style(scope='bm')

The `<style>` block a figure carries, every rule under `.{scope}`.

Built by `svgtype.style_block` from `SVG_RULES` and this theme’s
tokens: each rule reads `var(--token, #hex)`, so a page’s tokens win over the
fallback; dark mode follows `prefers-color-scheme` and a forced
`data-theme="dark"` / `"light"` on the figure’s root.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### with_css(css, `*`, replace_default=False)

A copy of this theme whose stylesheet adds `css` (or replaces the default with it).

* **Return type:**
  [`Theme`](_autosummary/bindmark.theme.html.md#bindmark.theme.Theme)

### bindmark.apply_cut(text, cut='public', `*`, visibility=None, source='<text>')

Return `text` as the given cut sees it (see the module docstring for the rules).

`visibility` is the file’s front-matter value; it is only checked for the public cut.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.bar_chart(rows, `*`, title, unit='', theme=None, width=640, bar_h=18, gap=8, label_w=150, reference=None, legend=None)

Horizontal bars on one linear scale from 0: `rows` are `(label, value, series)`.

`series` is a whole number 1..6 (one colour each) or `None` (muted). `legend` names
series, `{1: "chord tone", 2: "tension"}`, in a row of swatches under the bars, so a
class is never carried by colour alone.

`reference` draws a limit (a budget, a target) as a labelled vertical rule across the
plot, never as a bar: one `(value, label)` or a list of them. The scale grows to include it.

```pycon
>>> svg = bar_chart([("a", 3, 1)], title="t", reference=(5, "budget"))
>>> "budget" in svg and "<line" in svg
True
>>> svg = bar_chart([("a", 3, 4), ("b", 2, 6)], title="t", legend={4: "tension", 6: "outside"})
>>> 'class="c4"' in svg and "tension" in svg and "outside" in svg
True
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.build(paths, `*`, out_dir=None, title=None, subtitle='', summary='', cut='full', outputs=('chapters', 'book', 'agent', 'print'), theme=None, editions=None, renderer=None)

Build the requested `outputs` of a book into `out_dir` (see the module docstring).

`paths` are chapter files or folders of them. In the public cut, chapters marked
`visibility: private` are skipped and listed under `'skipped'`; every other cut
problem raises before anything is written to `out_dir`.

A public build removes from `out_dir` every file an earlier build wrote there and
this one does not make, so build one book per folder, with all its outputs in one
call. A file bindmark did not write, or a source of the book, is never removed.

Returns a dict of the written paths: `out_dir`, `skipped`, and one entry per
output built (`chapters`, `book`, `agent`, `llms_txt`, `llms_full`, `print`).
A public build adds `removed` (the files of an earlier build it removed) and
`leftovers` (files it did not make and left in place) when there are any.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.chapter_html(chapter, `*`, edition='human', cut='full', theme=None, editions=None, stems=())

One chapter as a full HTML page. `stems` names sibling chapters whose `.md` links become `.html`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.chapter_paths(paths)

Expand files and folders into an ordered list of chapter files.

A folder contributes its `*.md` files (not `README.md`, not names starting with
`_`) in reading order (`order_chapters()`: front-matter `order`, then natural
name order); files are kept in the order given.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]

### bindmark.default_editions_text()

The package’s default `editions.yaml`, as text: a starting point for a project’s own.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.lint(paths, `*`, thresholds=None, editions=None, theme=None, profile=None)

Lint chapters (files or folders); return the report described in the module docstring.

`ok` is false when any finding has severity `error`. `profile="report"` measures
an ordinary report or page rather than a book chapter.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.select_edition(text, edition='human', `*`, editions=None, fmt='html', source='<text>')

Return the Markdown of `text` as `edition` (an edition or a named output) sees it.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.timeline(events, `*`, title, theme=None, width=640, row_h=30, legend=None)

A vertical dated list on a rail: `events` are `(date, label, series)`, sorted by date.

`legend` names series, as in [`bar_chart()`](_autosummary/bindmark.html.md#bindmark.bar_chart), in a row of swatches under the list.

```pycon
>>> svg = timeline([("2026-01", "start", 1), ("2026-03", "ship", 2)], title="t", legend={1: "plan", 2: "release"})
>>> "plan" in svg and "release" in svg
True
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### Modules

| [`agent`](_autosummary/bindmark.agent.html.md#module-bindmark.agent)       | The agent edition: one plain Markdown file per chapter, an `llms.txt` index and an `llms-full.txt`.   |
|------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------|
| [`book`](_autosummary/bindmark.book.html.md#module-bindmark.book)         | Build what a book needs in one call: chapter pages, the assembled book, the agent edition, print.     |
| [`charts`](_autosummary/bindmark.charts.html.md#module-bindmark.charts)     | Small SVG chart makers that follow the theme.                                                         |
| [`checks`](_autosummary/bindmark.checks.html.md#module-bindmark.checks)     | The figure lint: is the human edition visual enough, and is every figure a complete record?           |
| [`cut`](_autosummary/bindmark.cut.html.md#module-bindmark.cut)           | The cut: what may leave the project.                                                                  |
| [`editions`](_autosummary/bindmark.editions.html.md#module-bindmark.editions) | Editions: one source, several readers, chosen by block role.                                          |
| [`figures`](_autosummary/bindmark.figures.html.md#module-bindmark.figures)   | Figures as records, not only images.                                                                  |
| [`output`](_autosummary/bindmark.output.html.md#module-bindmark.output)     | What a build leaves in its output folder: the files it made, and none of an earlier build's.          |
| [`render`](_autosummary/bindmark.render.html.md#module-bindmark.render)     | Render chapters to self-contained, themed HTML: one page per chapter, or one assembled book.          |
| [`source`](_autosummary/bindmark.source.html.md#module-bindmark.source)     | Read chapters: Markdown files with optional YAML front matter.                                        |
| [`theme`](_autosummary/bindmark.theme.html.md#module-bindmark.theme)       | Themes: one set of colour tokens that styles both the page and every SVG figure.                      |
| [`tools`](_autosummary/bindmark.tools.html.md#module-bindmark.tools)       | The command surface: plain functions, JSON-ready arguments in, JSON-ready results out.                |


# _autosummary/bindmark.agent.html.md

# bindmark.agent

The agent edition: one plain Markdown file per chapter, an `llms.txt` index and an `llms-full.txt`.

Disclosure for an agent is by file: `llms.txt` (a title, a one-paragraph summary, a
list of links, after the llmstxt.org proposal), then one Markdown file per chapter
that starts with its summary, with figures described inline (caption, description and
a link to the image) instead of shown. Images are copied beside the edition, SVGs
cleaned by the same cut rules as the page, and every file is written through the
checked writer ([`bindmark.cut.write_checked()`](_autosummary/bindmark.cut.html.md#bindmark.cut.write_checked)).

### Functions

| [`agent_edition`](_autosummary/bindmark.agent.html.md#bindmark.agent.agent_edition)(chapters, \*, out_dir, title[, ...])   | Write the agent edition of already-cut chapters into `out_dir`, removing nothing.           |
|-------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------|
| [`build_agent_edition`](_autosummary/bindmark.agent.html.md#bindmark.agent.build_agent_edition)(paths, \*, out_dir, title)       | Write the agent edition to `out_dir`: `<stem>.md` per chapter, `llms.txt`, `llms-full.txt`. |
| [`chapter_markdown`](_autosummary/bindmark.agent.html.md#bindmark.agent.chapter_markdown)(chapter, \*[, cut, ...])            | One chapter as the agent edition sees it, as plain Markdown.                                |
| [`llms_txt`](_autosummary/bindmark.agent.html.md#bindmark.agent.llms_txt)(title, summary, entries)                    | An `llms.txt` index: `entries` are `(title, link, summary)` tuples.                         |

### bindmark.agent.agent_edition(chapters, `*`, out_dir, title, summary='', cut='full', editions=None)

Write the agent edition of already-cut chapters into `out_dir`, removing nothing.

[`build_agent_edition()`](_autosummary/bindmark.agent.html.md#bindmark.agent.build_agent_edition) also clears what an earlier build left there.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.agent.build_agent_edition(paths, `*`, out_dir, title, summary='', cut='full', editions=None)

Write the agent edition to `out_dir`: `<stem>.md` per chapter, `llms.txt`, `llms-full.txt`.

A public build removes the files an earlier build left there ([`bindmark.output`](_autosummary/bindmark.output.html.md#module-bindmark.output)).

Returns `{'chapters': [paths], 'llms_txt': path, 'llms_full': path, 'skipped': [paths]}`,
and `'removed'` and `'leftovers'` as [`bindmark.output.fill_folder()`](_autosummary/bindmark.output.html.md#bindmark.output.fill_folder) gives them.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.agent.chapter_markdown(chapter, `*`, cut='full', editions=None, edition='agent', out_dir=None)

One chapter as the agent edition sees it, as plain Markdown.

`out_dir` is where the file will be written: figure images are copied to its
`figures/` folder and linked from there, so the edition is self-contained.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.agent.llms_txt(title, summary, entries)

An `llms.txt` index: `entries` are `(title, link, summary)` tuples.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/bindmark.book.html.md

# bindmark.book

Build what a book needs in one call: chapter pages, the assembled book, the agent edition, print.

Output layout under `out_dir` (default `build/<cut>`), one folder per edition:

```default
human/<stem>.html           'chapters': one page per chapter
human/book.html             'book': all chapters in one page
human/print/book.print.html 'print': the 'human-pdf' output (details as end notes), via renderer=
agent/<stem>.md             'agent': one Markdown file per chapter,
agent/llms.txt                       the index, llms-full.txt, and figures/
```

`outputs=` picks which of the four to build (all by default). A public build removes
the files an earlier build left there ([`bindmark.output`](_autosummary/bindmark.output.html.md#module-bindmark.output)): the folder holds one
build, so ask for all its outputs in one call. Which chapters the cut
holds, the private-file skip, the remnant scan of every written file and this layout
all live here and in [`bindmark.cut`](_autosummary/bindmark.cut.html.md#module-bindmark.cut), so a caller needs nothing but this call.

The `renderer=` seam turns the print page into the print artifact. It writes to the
`out_stem` it is given, which is in a temporary folder; every file found there is then
copied to `out_dir`, and the path it returns is given back as the final one. Its default,
[`print_html()`](_autosummary/bindmark.book.html.md#bindmark.book.print_html), writes the HTML with its print stylesheet: open it in a browser and
print to PDF. A replacement is any `(html, out_stem) -> Path` callable, for example
WeasyPrint (annals’ `annals.render.html_to_pdf` wraps it, bytes only) or a headless
browser; Pandoc with Typst, or Quarto, would take the Markdown instead and are later
replacements, not built here.

### Functions

| [`build`](_autosummary/bindmark.book.html.md#bindmark.book.build)(paths, \*[, out_dir, title, subtitle, ...])   | Build the requested `outputs` of a book into `out_dir` (see the module docstring).         |
|------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------|
| [`print_html`](_autosummary/bindmark.book.html.md#bindmark.book.print_html)(html, out_stem)                          | The default renderer: write `<out_stem>.print.html`, ready for the browser's print to PDF. |

### bindmark.book.build(paths, `*`, out_dir=None, title=None, subtitle='', summary='', cut='full', outputs=('chapters', 'book', 'agent', 'print'), theme=None, editions=None, renderer=None)

Build the requested `outputs` of a book into `out_dir` (see the module docstring).

`paths` are chapter files or folders of them. In the public cut, chapters marked
`visibility: private` are skipped and listed under `'skipped'`; every other cut
problem raises before anything is written to `out_dir`.

A public build removes from `out_dir` every file an earlier build wrote there and
this one does not make, so build one book per folder, with all its outputs in one
call. A file bindmark did not write, or a source of the book, is never removed.

Returns a dict of the written paths: `out_dir`, `skipped`, and one entry per
output built (`chapters`, `book`, `agent`, `llms_txt`, `llms_full`, `print`).
A public build adds `removed` (the files of an earlier build it removed) and
`leftovers` (files it did not make and left in place) when there are any.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.book.print_html(html, out_stem)

The default renderer: write `<out_stem>.print.html`, ready for the browser’s print to PDF.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)


# _autosummary/bindmark.charts.html.md

# bindmark.charts

Small SVG chart makers that follow the theme.

Every function returns an SVG string with a viewBox, `role="img"` and an
`aria-label`, direct labels (identity never by colour alone), one axis, and the
theme’s style block, scoped under the root class `bm` and written as
`var(--token, #hex)`: the file themes itself in light and dark when opened alone, and
takes the page’s tokens when inlined, so a book’s `theme=` restyles it. Series are numbered (1..6) and map to the
theme’s categorical colours; `None` is the muted colour.

```pycon
>>> svg = bar_chart([("north", 25, 1), ("south", 4, 2)], title="Open items", unit="items")
>>> svg.startswith("<svg") and 'aria-label="Open items"' in svg
True
```

### Module Attributes

| [`ARROW_DEFS`](_autosummary/bindmark.charts.html.md#bindmark.charts.ARROW_DEFS)   | An arrowhead marker for diagram lines (`marker-end="url(#arrow)"`).   |
|---------------------------------------------------------------|-----------------------------------------------------------------------|

### Functions

| [`bar_chart`](_autosummary/bindmark.charts.html.md#bindmark.charts.bar_chart)(rows, \*, title[, unit, theme, ...])   | Horizontal bars on one linear scale from 0: `rows` are `(label, value, series)`.       |
|---------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------|
| [`series_class`](_autosummary/bindmark.charts.html.md#bindmark.charts.series_class)(series, \*[, kind])                 | The class for a series number: `c1`.                                                   |
| [`svg_open`](_autosummary/bindmark.charts.html.md#bindmark.charts.svg_open)(width, height, \*, title[, theme])      | The opening of a themed SVG: root element (class `bm`), style block, title heading.    |
| [`timeline`](_autosummary/bindmark.charts.html.md#bindmark.charts.timeline)(events, \*, title[, theme, width, ...]) | A vertical dated list on a rail: `events` are `(date, label, series)`, sorted by date. |

### bindmark.charts.ARROW_DEFS *= '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="fg"/></marker></defs>'*

An arrowhead marker for diagram lines (`marker-end="url(#arrow)"`).

### bindmark.charts.bar_chart(rows, `*`, title, unit='', theme=None, width=640, bar_h=18, gap=8, label_w=150, reference=None, legend=None)

Horizontal bars on one linear scale from 0: `rows` are `(label, value, series)`.

`series` is a whole number 1..6 (one colour each) or `None` (muted). `legend` names
series, `{1: "chord tone", 2: "tension"}`, in a row of swatches under the bars, so a
class is never carried by colour alone.

`reference` draws a limit (a budget, a target) as a labelled vertical rule across the
plot, never as a bar: one `(value, label)` or a list of them. The scale grows to include it.

```pycon
>>> svg = bar_chart([("a", 3, 1)], title="t", reference=(5, "budget"))
>>> "budget" in svg and "<line" in svg
True
>>> svg = bar_chart([("a", 3, 4), ("b", 2, 6)], title="t", legend={4: "tension", 6: "outside"})
>>> 'class="c4"' in svg and "tension" in svg and "outside" in svg
True
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.charts.series_class(series, `*`, kind='fill')

The class for a series number: `c1`.. for fills, `s1`.. for strokes, `muted` for `None`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.charts.svg_open(width, height, `*`, title, theme=None)

The opening of a themed SVG: root element (class `bm`), style block, title heading.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.charts.timeline(events, `*`, title, theme=None, width=640, row_h=30, legend=None)

A vertical dated list on a rail: `events` are `(date, label, series)`, sorted by date.

`legend` names series, as in [`bar_chart()`](_autosummary/bindmark.charts.html.md#bindmark.charts.bar_chart), in a row of swatches under the list.

```pycon
>>> svg = timeline([("2026-01", "start", 1), ("2026-03", "ship", 2)], title="t", legend={1: "plan", 2: "release"})
>>> "plan" in svg and "release" in svg
True
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/bindmark.checks.html.md

# bindmark.checks

The figure lint: is the human edition visual enough, and is every figure a complete record?

Counts are taken on the **human-visible words** of a chapter: the human edition’s text
without collapsed `detail` blocks, code, table cells, captions, comments and the
reference list. The checks and their severities (`error`, `warning`, `note`) come
from a thresholds mapping (`data/figlint.yaml` by default); every number in it is an
estimate to calibrate on real chapters. Warnings never block a build. A severity of
`off` mutes a check. A **profile** is a set of thresholds laid over the defaults:
`book` (the defaults) for chapters, `report` (`data/figlint-report.yaml`) for an
ordinary report or page, which has no front matter or edition roles, counts tables and
diagram fences as visuals, folds `<details>` away, and also measures the opening
paragraph (`lead_words`), the words on show, the links and the first visual.

The lint also reports, without raising, what would stop a build: broken cut markers,
an unknown block class, a missing figure file; and an in-page link the human edition
cannot reach (`dangling_anchor`: a link to an `agent-only` section, say, which the
build drops while keeping its text). An SVG’s colours are read only where colours are
stated (colour and `style` attributes, `<style>` CSS), never from its text.

The report is plain data, one schema for every consumer:

```default
{"ok": bool,                      # no finding has severity "error"
 "counts": {"error": n, "warning": n, "note": n},
 "chapters": [{"path": str, "stats": {...}, "findings": [Finding, ...]}],
 "findings": [Finding, ...]}      # every chapter's findings, in order
```

where each finding is [`Finding.to_dict()`](_autosummary/bindmark.checks.html.md#bindmark.checks.Finding.to_dict): `{"code", "severity", "path", "line",
"message", "section"}` (`line` and `section` may be `None`). `code` names the
check (`density`, `figure_claim`, …); its severity comes from the `severity`
table of the thresholds.

The figure-record checks for a claim caption, a description and a body reference
start as warnings on purpose, not errors: a manuscript that predates these
conventions must lint without a wall of errors, and a project raises them to
`error` chapter by chapter (`thresholds={"severity": {"figure_claim": "error"}}`).

### Functions

| [`colour_values`](_autosummary/bindmark.checks.html.md#bindmark.checks.colour_values)(svg)                           | The places an SVG states a colour: colour attributes, `style` attributes, `<style>` CSS.                                        |
|-----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------|
| [`count_words`](_autosummary/bindmark.checks.html.md#bindmark.checks.count_words)(text)                            | Words of prose in a Markdown line, ignoring link targets and HTML tags.                                                         |
| [`foreign_colours`](_autosummary/bindmark.checks.html.md#bindmark.checks.foreign_colours)(svg, allowed)                | Colours written in an SVG that are not theme token values (hex and `rgb()`).                                                    |
| [`format_report`](_autosummary/bindmark.checks.html.md#bindmark.checks.format_report)(report)                        | A short text rendering of a [`lint()`](_autosummary/bindmark.checks.html.md#bindmark.checks.lint) report, one line per finding, then a table. |
| [`lint`](_autosummary/bindmark.checks.html.md#bindmark.checks.lint)(paths, \*[, thresholds, editions, ...]) | Lint chapters (files or folders); return the report described in the module docstring.                                          |
| [`lint_chapter`](_autosummary/bindmark.checks.html.md#bindmark.checks.lint_chapter)(path, \*[, thresholds, ...])    | Lint one chapter; return `{'path', 'stats', 'findings'}` as plain data.                                                         |
| [`load_thresholds`](_autosummary/bindmark.checks.html.md#bindmark.checks.load_thresholds)([thresholds, profile])       | The lint thresholds: package defaults, a profile, then a mapping or a YAML file (`severity` merges).                            |

### Classes

| [`Finding`](_autosummary/bindmark.checks.html.md#bindmark.checks.Finding)(code, severity, path, line, message)   | One lint result: the schema of every entry of a report's `findings`.   |
|-------------------------------------------------------------------------------------------------|------------------------------------------------------------------------|

### *class* bindmark.checks.Finding(code, severity, path, line, message, section=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One lint result: the schema of every entry of a report’s `findings`.

#### to_dict()

A JSON-ready dict with every key present.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.checks.colour_values(svg)

The places an SVG states a colour: colour attributes, `style` attributes, `<style>` CSS.

Text content is not among them, so `<text>issue #171</text>` is never read as a
colour.

```pycon
>>> colour_values('<rect fill="#abc" x="1"/><text>#171</text><style>.a{fill:red}</style>')
['#abc', '.a{fill:red}']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### bindmark.checks.count_words(text)

Words of prose in a Markdown line, ignoring link targets and HTML tags.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### bindmark.checks.foreign_colours(svg, allowed)

Colours written in an SVG that are not theme token values (hex and `rgb()`).

Only colour values are read ([`colour_values()`](_autosummary/bindmark.checks.html.md#bindmark.checks.colour_values)), never text content or ids.

```pycon
>>> foreign_colours('<rect fill="#ABC"/><use href="#abc"/>', {"#aabbcc"})
[]
>>> foreign_colours('<rect style="fill:#ff0000"/>', {"#aabbcc"})
['#ff0000']
>>> foreign_colours('<text class="fg">PR #171, issue #abc</text>', {"#aabbcc"})
[]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### bindmark.checks.format_report(report)

A short text rendering of a [`lint()`](_autosummary/bindmark.checks.html.md#bindmark.checks.lint) report, one line per finding, then a table.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.checks.lint(paths, `*`, thresholds=None, editions=None, theme=None, profile=None)

Lint chapters (files or folders); return the report described in the module docstring.

`ok` is false when any finding has severity `error`. `profile="report"` measures
an ordinary report or page rather than a book chapter.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.checks.lint_chapter(path, `*`, thresholds=None, editions=None, theme=None, profile=None)

Lint one chapter; return `{'path', 'stats', 'findings'}` as plain data.

`theme` gives the token colours a figure may use (the figure colour check);
`profile` is `"book"` (default) or `"report"`: see the module docstring.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.checks.load_thresholds(thresholds=None, `*`, profile=None)

The lint thresholds: package defaults, a profile, then a mapping or a YAML file (`severity` merges).

`profile` is `None` or `"book"` (the defaults) or `"report"`.

```pycon
>>> load_thresholds(profile="report")["severity"]["visibility"]
'off'
>>> load_thresholds()["severity"]["visibility"]
'warning'
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/bindmark.cut.html.md

# bindmark.cut

The cut: what may leave the project. Strip private spans, keep public rewordings, fail closed.

A cut is `full` (everything, for the project itself) or `public` (what may be
published). It is orthogonal to the edition and runs before anything else.

Markers are HTML comments, so they can wrap any run of lines, even a few rows of a
table or part of a list:

```default
<!-- private:begin why it is private -->
...text that must not leave the project...
<!-- private:end -->
<!-- public:begin -->
...the wording the public cut uses instead...
<!-- public:end -->
```

The public cut drops private spans and keeps public ones; the full cut keeps private
spans and drops public ones. Markers themselves never reach the output.

The filter fails closed: an unbalanced, nested or unknown marker (any comment of the
form `<!-- word:begin -->` or `<!-- word:end -->` whose word is not `private` or
`public`) raises [`CutError`](_autosummary/bindmark.cut.html.md#bindmark.cut.CutError); a file whose front matter says
`visibility: private` is refused by the public cut; a file with no `visibility` is
refused by the public cut too; and the result is scanned for marker remnants.

Everything that reaches an output goes through the same rules, not only the body:
front-matter values and `figures.yaml` records that hold a marker are refused
([`refuse_markers()`](_autosummary/bindmark.cut.html.md#bindmark.cut.refuse_markers)), inlined SVGs are cut like text and, in the public cut, lose
their comments and metadata ([`clean_svg()`](_autosummary/bindmark.cut.html.md#bindmark.cut.clean_svg)), and every file the build writes is
scanned for remnants on the way out ([`write_checked()`](_autosummary/bindmark.cut.html.md#bindmark.cut.write_checked)). Which chapters a cut
contains is decided in one place, [`cut_chapters()`](_autosummary/bindmark.cut.html.md#bindmark.cut.cut_chapters).

```pycon
>>> src = "a\n<!-- private:begin -->\nsecret\n<!-- private:end -->\nb\n"
>>> apply_cut(src, "public", visibility="public")
'a\nb\n'
>>> apply_cut(src, "full")
'a\nsecret\nb\n'
```

### Functions

| [`apply_cut`](_autosummary/bindmark.cut.html.md#bindmark.cut.apply_cut)(text[, cut, visibility, source])      | Return `text` as the given cut sees it (see the module docstring for the rules).               |
|--------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------|
| [`assert_no_remnants`](_autosummary/bindmark.cut.html.md#bindmark.cut.assert_no_remnants)(text, \*[, source])          | Scan a built output for marker remnants; return it unchanged if clean.                         |
| [`check_visibility`](_autosummary/bindmark.cut.html.md#bindmark.cut.check_visibility)(visibility, cut, \*[, source]) | Raise if a file with this `visibility` may not be part of `cut`.                               |
| [`clean_svg`](_autosummary/bindmark.cut.html.md#bindmark.cut.clean_svg)(svg[, cut, source])                   | An SVG's markup as `cut` sees it: spans resolved, scripts removed.                             |
| [`cut_chapters`](_autosummary/bindmark.cut.html.md#bindmark.cut.cut_chapters)(paths[, cut])                      | The chapters a cut contains, already cut, and the paths it leaves out.                         |
| [`cut_spans`](_autosummary/bindmark.cut.html.md#bindmark.cut.cut_spans)(text[, cut, source])                  | Resolve the marker spans of `text` for `cut`, with no visibility check.                        |
| [`find_spans`](_autosummary/bindmark.cut.html.md#bindmark.cut.find_spans)(text, \*[, source])                  | Return `(kind, begin_start, begin_end, end_start, end_end)` for each marker pair.              |
| [`load_chapter`](_autosummary/bindmark.cut.html.md#bindmark.cut.load_chapter)(chapter, \*[, cut])                | Read a chapter (if given a path), refuse markers in its front matter, cut its body.            |
| [`refuse_markers`](_autosummary/bindmark.cut.html.md#bindmark.cut.refuse_markers)(value, \*[, source])             | Return `value` unchanged, or raise if any string in it holds a cut marker.                     |
| [`write_checked`](_autosummary/bindmark.cut.html.md#bindmark.cut.write_checked)(path, text, \*[, source])         | Write `text` to `path` after scanning it for marker remnants: the build's only writer of text. |

### Exceptions

| [`CutError`](_autosummary/bindmark.cut.html.md#bindmark.cut.CutError)         | A marker problem or a visibility refusal: the cut stops rather than leak.   |
|-------------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`PrivateFileError`](_autosummary/bindmark.cut.html.md#bindmark.cut.PrivateFileError) | The file is marked `visibility: private` and is not part of any public cut. |

### *exception* bindmark.cut.CutError

Bases: [`ValueError`](https://docs.python.org/3/builtins/exceptions.html#ValueError)

A marker problem or a visibility refusal: the cut stops rather than leak.

### *exception* bindmark.cut.PrivateFileError

Bases: [`CutError`](_autosummary/bindmark.cut.html.md#bindmark.cut.CutError)

The file is marked `visibility: private` and is not part of any public cut.

### bindmark.cut.apply_cut(text, cut='public', `*`, visibility=None, source='<text>')

Return `text` as the given cut sees it (see the module docstring for the rules).

`visibility` is the file’s front-matter value; it is only checked for the public cut.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.cut.assert_no_remnants(text, `*`, source='<output>')

Scan a built output for marker remnants; return it unchanged if clean.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.cut.check_visibility(visibility, cut, `*`, source='<text>')

Raise if a file with this `visibility` may not be part of `cut`.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### bindmark.cut.clean_svg(svg, cut='public', `*`, source='<svg>')

An SVG’s markup as `cut` sees it: spans resolved, scripts removed.

In the public cut its comments and `<metadata>` are removed too, since they are
invisible on the page and easy to forget.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.cut.cut_chapters(paths, cut='full')

The chapters a cut contains, already cut, and the paths it leaves out.

The one place where a `visibility: private` file is skipped; any other cut problem
raises, before anything is written.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list), [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)]

### bindmark.cut.cut_spans(text, cut='public', `*`, source='<text>')

Resolve the marker spans of `text` for `cut`, with no visibility check.

Used for any text that is not a whole chapter: an SVG’s markup, a caption source.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.cut.find_spans(text, `*`, source='<text>')

Return `(kind, begin_start, begin_end, end_start, end_end)` for each marker pair.

Raises [`CutError`](_autosummary/bindmark.cut.html.md#bindmark.cut.CutError) on an unknown, nested, unbalanced or mismatched marker.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`int`](https://docs.python.org/3/builtins/functions.html#int), [`int`](https://docs.python.org/3/builtins/functions.html#int), [`int`](https://docs.python.org/3/builtins/functions.html#int), [`int`](https://docs.python.org/3/builtins/functions.html#int)]]

### bindmark.cut.load_chapter(chapter, `*`, cut='full')

Read a chapter (if given a path), refuse markers in its front matter, cut its body.

* **Return type:**
  [`Chapter`](_autosummary/bindmark.source.html.md#bindmark.source.Chapter)

### bindmark.cut.refuse_markers(value, `*`, source='<value>')

Return `value` unchanged, or raise if any string in it holds a cut marker.

For text that cannot be cut span by span (front-matter fields, figure records): a
marker there is refused rather than guessed at.

```pycon
>>> refuse_markers({"title": "Plain"})
{'title': 'Plain'}
```

### bindmark.cut.write_checked(path, text, `*`, source=None)

Write `text` to `path` after scanning it for marker remnants: the build’s only writer of text.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)


# _autosummary/bindmark.editions.html.md

# bindmark.editions

Editions: one source, several readers, chosen by block role.

A block is marked with a pandoc fenced div or a heading attribute, using a closed
vocabulary of roles (`detail`, `agent-only`, `human-only`) and layout classes
(`callout`, `pullquote`, `margin`) that never filter:

```default
::: {.detail title="How the check was made"}
The records were split by year...
:::

## Checklist for reuse {.agent-only}
```

A role on a heading applies to its whole section (up to the next heading of the same
or a higher level). Untagged text is in every edition. What each edition does with
each role lives in one mapping (`editions.yaml`), outside the content. A class that
is not in the vocabulary stops the build: an unknown name is an error, never ignored.

```pycon
>>> src = '''Body.
...
... ::: {.detail title="Method"}
... How it was done.
... :::
...
... ## For agents {.agent-only}
... A checklist.
... '''
>>> print(select_edition(src, "agent", fmt="markdown"))
Body.

**Method**

How it was done.

## For agents
A checklist.

>>> 'A checklist' in select_edition(src, "human")
False
```

### Functions

| [`default_editions_text`](_autosummary/bindmark.editions.html.md#bindmark.editions.default_editions_text)()                        | The package's default `editions.yaml`, as text: a starting point for a project's own.     |
|-------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------|
| [`heading_id`](_autosummary/bindmark.editions.html.md#bindmark.editions.heading_id)(text)                               | The id the HTML build gives a heading with this text (Python-Markdown's `toc`).           |
| [`heading_of`](_autosummary/bindmark.editions.html.md#bindmark.editions.heading_of)(line)                               | `(level, text, classes, id, attrs)` if the line is an ATX heading outside code.           |
| [`load_editions`](_autosummary/bindmark.editions.html.md#bindmark.editions.load_editions)([editions])                      | Load and validate an editions mapping.                                                    |
| [`parse_attrs`](_autosummary/bindmark.editions.html.md#bindmark.editions.parse_attrs)(s)                                 | Parse `{.cls #id key="v"}` contents into `(classes, id, attrs)`.                          |
| [`parse_blocks`](_autosummary/bindmark.editions.html.md#bindmark.editions.parse_blocks)(text, \*[, editions, source])     | Parse Markdown into lines and role blocks, validating every class against the vocabulary. |
| [`render_blocks`](_autosummary/bindmark.editions.html.md#bindmark.editions.render_blocks)(nodes, actions, \*[, fmt])       | Render parsed blocks to Markdown for an edition's `actions`.                              |
| [`resolve_actions`](_autosummary/bindmark.editions.html.md#bindmark.editions.resolve_actions)(edition[, editions])           | The role-to-action mapping (plus `figures`) for an edition or a named output.             |
| [`select_edition`](_autosummary/bindmark.editions.html.md#bindmark.editions.select_edition)(text[, edition, editions, ...]) | Return the Markdown of `text` as `edition` (an edition or a named output) sees it.        |

### Classes

| [`Block`](_autosummary/bindmark.editions.html.md#bindmark.editions.Block)([classes, attrs, children, kind, ...])   | A fenced div (`kind='div'`) or a heading's section (`kind='section'`).   |
|-------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------|

### Exceptions

| [`EditionError`](_autosummary/bindmark.editions.html.md#bindmark.editions.EditionError)   | An unknown role or class, a malformed block, or an unknown edition.   |
|-----------------------------------------------------------------|-----------------------------------------------------------------------|

### *class* bindmark.editions.Block(classes=(), attrs=dict(), children=list(), kind='div', lineno=0, role=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A fenced div (`kind='div'`) or a heading’s section (`kind='section'`).

#### *property* anchor *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

The id links use to reach this block.

An explicit `{#id}`; for a section without one, the id the HTML build gives
its heading ([`heading_id()`](_autosummary/bindmark.editions.html.md#bindmark.editions.heading_id)), so a link to the section still lands when the
heading itself is collapsed or moved to the notes.

#### *property* title *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

The block’s `title` attribute (a section’s title is its heading text).

### *exception* bindmark.editions.EditionError

Bases: [`ValueError`](https://docs.python.org/3/builtins/exceptions.html#ValueError)

An unknown role or class, a malformed block, or an unknown edition.

### bindmark.editions.default_editions_text()

The package’s default `editions.yaml`, as text: a starting point for a project’s own.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.editions.heading_id(text)

The id the HTML build gives a heading with this text (Python-Markdown’s `toc`).

```pycon
>>> heading_id("How the *test* was run: `step 2`")
'how-the-test-was-run-step-2'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.editions.heading_of(line)

`(level, text, classes, id, attrs)` if the line is an ATX heading outside code.

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`int`](https://docs.python.org/3/builtins/functions.html#int), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`list`](https://docs.python.org/3/builtins/stdtypes.html#list), [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]]

### bindmark.editions.load_editions(editions=None)

Load and validate an editions mapping.

`None` is the package default; a mapping is validated and used; a path is read
as YAML.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.editions.parse_attrs(s)

Parse `{.cls #id key="v"}` contents into `(classes, id, attrs)`.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list), [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]

### bindmark.editions.parse_blocks(text, `*`, editions=None, source='<text>')

Parse Markdown into lines and role blocks, validating every class against the vocabulary.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### bindmark.editions.render_blocks(nodes, actions, `*`, fmt='html')

Render parsed blocks to Markdown for an edition’s `actions`.

`fmt='html'` writes Markdown meant for the HTML build (`<details>` and wrapper
divs with `markdown="1"`); `fmt='markdown'` writes plain Markdown (no wrappers,
collapse means inline).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.editions.resolve_actions(edition, editions=None)

The role-to-action mapping (plus `figures`) for an edition or a named output.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.editions.select_edition(text, edition='human', `*`, editions=None, fmt='html', source='<text>')

Return the Markdown of `text` as `edition` (an edition or a named output) sees it.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/bindmark.figures.html.md

# bindmark.figures

Figures as records, not only images.

A figure is a standalone image line in a chapter:

```default
![**The estimate holds within 5%.** Each bar is one year.](figures/f03-estimate.svg "Four bars of similar height, one per year."){sees="that no year is an outlier"}
```

- its id is the file stem (`f03-estimate`) or an explicit `{#id}`, stable when the figure moves;
- its caption’s first bold sentence is the claim, and the image’s alternative text;
- the image title (the quoted string) is the description agents read instead of the image;
- `sees` answers “what does this let the reader see without working it out?”;
- an optional `figures.yaml` beside the image files adds or overrides any of these
  (`description`, `sees`, `source`, `kind`, `claims`), keyed by id.

```pycon
>>> fig = parse_figure_line('![**It holds.** One bar per year.](f.svg "Four bars."){sees="no outlier"}')
>>> fig.id, fig.claim, fig.description, fig.sees
('f', 'It holds.', 'Four bars.', 'no outlier')
>>> parse_figure_line('![**A claim.** Measured [3].](x.svg)').caption
'**A claim.** Measured [3].'
>>> parse_figure_line('Just text.') is None
True
```

### Functions

| [`check_figure_cut`](_autosummary/bindmark.figures.html.md#bindmark.figures.check_figure_cut)(fig, cut, \*[, source])   | Refuse a web image in the public cut: the page would fetch it, and it is not checked.                    |
|---------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------|
| [`complete_figure`](_autosummary/bindmark.figures.html.md#bindmark.figures.complete_figure)(fig, base_dir)             | Fill a figure's missing fields from its registry and its source file on disk.                            |
| [`iter_figures`](_autosummary/bindmark.figures.html.md#bindmark.figures.iter_figures)(text)                         | The figures of a Markdown text, in order (image lines outside fenced code).                              |
| [`map_figure_lines`](_autosummary/bindmark.figures.html.md#bindmark.figures.map_figure_lines)(text, func)               | Replace each standalone image line outside fenced code with `func(figure, index)`.                       |
| [`parse_figure_line`](_autosummary/bindmark.figures.html.md#bindmark.figures.parse_figure_line)(line, \*[, lineno])      | Parse a standalone image line into a [`Figure`](_autosummary/bindmark.figures.html.md#bindmark.figures.Figure), or `None`. |
| [`registry_for`](_autosummary/bindmark.figures.html.md#bindmark.figures.registry_for)(folder)                       | The `figures.yaml` records of a folder (empty when there is none).                                       |

### Classes

| [`Figure`](_autosummary/bindmark.figures.html.md#bindmark.figures.Figure)(src, caption, id[, description, ...])   | One figure record, as written in the chapter plus its registry entry.   |
|-------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------|

### *class* bindmark.figures.Figure(src, caption, id, description=None, sees=None, source=None, kind=None, lineno=0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One figure record, as written in the chapter plus its registry entry.

#### *property* claim *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

The caption’s first bold sentence, the claim the figure supports.

#### *property* is_remote *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

True for an `http(s):` or `data:` source.

#### *property* is_web *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

True for an `http(s):` source, which the page would have to fetch.

#### path(base_dir)

The figure file, resolved against the chapter’s folder.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### bindmark.figures.check_figure_cut(fig, cut, `*`, source='<figure>')

Refuse a web image in the public cut: the page would fetch it, and it is not checked.

* **Return type:**
  [`Figure`](_autosummary/bindmark.figures.html.md#bindmark.figures.Figure)

### bindmark.figures.complete_figure(fig, base_dir)

Fill a figure’s missing fields from its registry and its source file on disk.

A registry record holding a cut marker is refused ([`bindmark.cut.refuse_markers()`](_autosummary/bindmark.cut.html.md#bindmark.cut.refuse_markers)).

* **Return type:**
  [`Figure`](_autosummary/bindmark.figures.html.md#bindmark.figures.Figure)

### bindmark.figures.iter_figures(text)

The figures of a Markdown text, in order (image lines outside fenced code).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### bindmark.figures.map_figure_lines(text, func)

Replace each standalone image line outside fenced code with `func(figure, index)`.

`index` counts figures from 1. `func` returns the replacement text (it may span
several lines), or `None` to drop the line.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.figures.parse_figure_line(line, `*`, lineno=0)

Parse a standalone image line into a [`Figure`](_autosummary/bindmark.figures.html.md#bindmark.figures.Figure), or `None`.

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Figure`](_autosummary/bindmark.figures.html.md#bindmark.figures.Figure)]

### bindmark.figures.registry_for(folder)

The `figures.yaml` records of a folder (empty when there is none).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/bindmark.output.html.md

# bindmark.output

What a build leaves in its output folder: the files it made, and none of an earlier build’s.

A public cut is published by the folder, so a file an earlier build left there (a figure
that is now inside a private span, a chapter that is now private) would be published with
it. Every build therefore goes through [`fill_folder()`](_autosummary/bindmark.output.html.md#bindmark.output.fill_folder): it is made in a temporary
folder, then copied in, and its files are listed with their digests in a small manifest
(`MANIFEST_NAME`) at the root of the output folder. A **public** build then removes
every listed file it did not make. A full build removes nothing, but its files are listed
too, so that a later public build into the same folder can remove them.

Only a listed file whose content is still what bindmark wrote is ever removed, and never
one of the book’s own sources. Any other file found beside the build’s own is left alone
and named (one that stands where the build writes a file is written over, as by any
build). What was removed and what was left are in the result of the build, and in a
[`LeftoverWarning`](_autosummary/bindmark.output.html.md#bindmark.output.LeftoverWarning).

### Functions

| [`fill_folder`](_autosummary/bindmark.output.html.md#bindmark.output.fill_folder)(out_dir, make, \*, sources, cut, ...)   | Run `make(folder)` on a temporary folder, copy its files to `out_dir`, return its result.   |
|------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------|
| [`source_files`](_autosummary/bindmark.output.html.md#bindmark.output.source_files)(chapter_files)                         | The chapter files and the local figures they show, before any cut.                          |

### Exceptions

| [`LeftoverWarning`](_autosummary/bindmark.output.html.md#bindmark.output.LeftoverWarning)   | The folder of a public build held files that the build did not make.   |
|--------------------------------------------------------------------|------------------------------------------------------------------------|

### *exception* bindmark.output.LeftoverWarning

Bases: [`UserWarning`](https://docs.python.org/3/builtins/exceptions.html#UserWarning)

The folder of a public build held files that the build did not make.

### bindmark.output.fill_folder(out_dir, make, `*`, sources, cut, patterns)

Run `make(folder)` on a temporary folder, copy its files to `out_dir`, return its result.

`make` returns a dict whose paths under the temporary folder are given back as paths
under `out_dir`. In the public cut the listed files of earlier builds that `make`
did not write are removed, but for the book’s own `sources` ([`source_files()`](_autosummary/bindmark.output.html.md#bindmark.output.source_files));
the dict then has `'removed'`, the paths removed, and `'leftovers'`, the listed
files that could not be and the others matching `patterns` (globs), each only if
there are any. A build that would write over one of the `sources` is refused.

If `make` raises, `out_dir` is untouched. If the copy fails half way, the manifest
already lists both the old files and the new, so the next build can still clear them.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.output.source_files(chapter_files)

The chapter files and the local figures they show, before any cut.

What the cut leaves out counts: a private original must not be written over by its
public variant, nor removed.

* **Return type:**
  [`set`](https://docs.python.org/3/builtins/stdtypes.html#set)


# _autosummary/bindmark.render.html.md

# bindmark.render

Render chapters to self-contained, themed HTML: one page per chapter, or one assembled book.

The pipeline for a chapter is: read, cut (fail closed), select the edition, turn each
figure into a numbered `<figure>` (SVG inlined so it follows the reader’s light or
dark theme, raster images embedded as data URIs), render the Markdown, wrap wide
tables in a scroller, rewrite links between chapters, and wrap it all in one page with
one stylesheet. The page loads no script and no remote resource.

An in-page link whose target the edition leaves out (a link to an `agent-only`
section, in the human edition) would land nowhere: it is dropped and its text kept
([`drop_dangling_links()`](_autosummary/bindmark.render.html.md#bindmark.render.drop_dangling_links)), so the page never carries a dead link, and the lint
reports it ([`dangling_anchors()`](_autosummary/bindmark.render.html.md#bindmark.render.dangling_anchors)). The text is kept rather than pointed at the
agent edition because a page is shared on its own, where a relative link to another
edition’s file would be dead too.

The cut rules come from [`bindmark.cut`](_autosummary/bindmark.cut.html.md#module-bindmark.cut) only: which chapters a cut holds
([`cut_chapters()`](_autosummary/bindmark.cut.html.md#bindmark.cut.cut_chapters)), how an inlined SVG is cleaned
([`clean_svg()`](_autosummary/bindmark.cut.html.md#bindmark.cut.clean_svg)), and the writer that scans every output
([`write_checked()`](_autosummary/bindmark.cut.html.md#bindmark.cut.write_checked)). In the public cut a web image is refused.

### Functions

| [`assemble_book`](_autosummary/bindmark.render.html.md#bindmark.render.assemble_book)(paths, \*, title[, subtitle, ...])   | All chapters (files or folders) as one page.                                          |
|-----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| [`book_page`](_autosummary/bindmark.render.html.md#bindmark.render.book_page)(chapters, \*, title[, subtitle, ...])    | Already-cut chapters as one page: a cover with contents, then one `<section>` each.   |
| [`build_book`](_autosummary/bindmark.render.html.md#bindmark.render.build_book)(paths, \*, out, title[, subtitle, ...]) | Write the assembled book page to `out` and return its path.                           |
| [`build_chapter`](_autosummary/bindmark.render.html.md#bindmark.render.build_chapter)(path, \*[, out_dir, edition, ...])   | Write one chapter's page to `out_dir/<stem>.html` (default: `build/<cut>/<edition>`). |
| [`chapter_fragment`](_autosummary/bindmark.render.html.md#bindmark.render.chapter_fragment)(chapter, \*[, edition, ...])      | Render an already-cut chapter body to an HTML fragment; return it with its figures.   |
| [`chapter_html`](_autosummary/bindmark.render.html.md#bindmark.render.chapter_html)(chapter, \*[, edition, cut, ...])     | One chapter as a full HTML page.                                                      |
| [`dangling_anchors`](_autosummary/bindmark.render.html.md#bindmark.render.dangling_anchors)(body, \*[, edition, ...])         | In-page links of an already-cut chapter body that land nowhere in `edition`.          |
| [`drop_dangling_links`](_autosummary/bindmark.render.html.md#bindmark.render.drop_dangling_links)(html[, ids])                   | Replace each `<a href="#x">text</a>` whose `x` is no id of `html` by its text.        |
| [`figure_html`](_autosummary/bindmark.render.html.md#bindmark.render.figure_html)(fig, base_dir, \*, number[, cut])      | The `<figure>` for one figure record: the image, then 'Figure N.' and the caption.    |
| [`page_html`](_autosummary/bindmark.render.html.md#bindmark.render.page_html)(title, body, \*[, theme, body_class])    | Wrap an HTML fragment into one self-contained page with the theme's stylesheet.       |

### Exceptions

| [`FigureError`](_autosummary/bindmark.render.html.md#bindmark.render.FigureError)   | A figure's file is missing or unreadable: the build stops and says which.   |
|----------------------------------------------------------------|-----------------------------------------------------------------------------|

### *exception* bindmark.render.FigureError

Bases: [`FileNotFoundError`](https://docs.python.org/3/builtins/exceptions.html#FileNotFoundError)

A figure’s file is missing or unreadable: the build stops and says which.

### bindmark.render.assemble_book(paths, `*`, title, subtitle='', edition='human', cut='full', theme=None, editions=None)

All chapters (files or folders) as one page.

In the public cut, chapters marked `visibility: private` are left out; any other
cut problem stops the build.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.render.book_page(chapters, `*`, title, subtitle='', edition='human', cut='full', theme=None, editions=None)

Already-cut chapters as one page: a cover with contents, then one `<section>` each.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.render.build_book(paths, `*`, out, title, subtitle='', edition='human', cut='full', theme=None, editions=None)

Write the assembled book page to `out` and return its path.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### bindmark.render.build_chapter(path, `*`, out_dir=None, edition='human', cut='full', theme=None, editions=None, stems=())

Write one chapter’s page to `out_dir/<stem>.html` (default: `build/<cut>/<edition>`).

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### bindmark.render.chapter_fragment(chapter, `*`, edition='human', editions=None, number_prefix='', cut='full')

Render an already-cut chapter body to an HTML fragment; return it with its figures.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)]

### bindmark.render.chapter_html(chapter, `*`, edition='human', cut='full', theme=None, editions=None, stems=())

One chapter as a full HTML page. `stems` names sibling chapters whose `.md` links become `.html`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.render.dangling_anchors(body, `*`, edition='human', editions=None, source='<text>')

In-page links of an already-cut chapter body that land nowhere in `edition`.

Returns `[{"anchor", "removed"}]`, one per anchor, in order: `removed` is true
when the target exists in the source but `edition` leaves it out (the build drops
such a link and keeps its text), false when nothing in the chapter has that id.

```pycon
>>> body = "See [the list](#checklist).\n\n## Checklist {.agent-only}\nStep.\n"
>>> dangling_anchors(body)
[{'anchor': 'checklist', 'removed': True}]
>>> dangling_anchors(body, edition="agent")
[]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### bindmark.render.drop_dangling_links(html, ids=None)

Replace each `<a href="#x">text</a>` whose `x` is no id of `html` by its text.

Returns the new HTML and the anchors dropped, in order. `ids` defaults to every
`id` in `html`.

```pycon
>>> drop_dangling_links('<h2 id="a">A</h2><a href="#a">to a</a> <a href="#b">to b</a>')
('<h2 id="a">A</h2><a href="#a">to a</a> to b', ['b'])
```

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)]

### bindmark.render.figure_html(fig, base_dir, `*`, number, cut='full')

The `<figure>` for one figure record: the image, then ‘Figure N.’ and the caption.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.render.page_html(title, body, `*`, theme=None, body_class='')

Wrap an HTML fragment into one self-contained page with the theme’s stylesheet.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/bindmark.source.html.md

# bindmark.source

Read chapters: Markdown files with optional YAML front matter.

```pycon
>>> meta, body = split_front_matter('---\ntitle: "A: b"\nvisibility: public\n---\n# Hi\n')
>>> meta['title'], body
('A: b', '# Hi\n')
>>> split_front_matter('# No front matter\n')
({}, '# No front matter\n')
>>> [line.code for line in iter_lines("a\n```\n# not a heading\n```\nb")]
[False, True, True, True, False]
>>> sorted(["ch10.md", "ch2.md", "ch1.md"], key=natural_key)
['ch1.md', 'ch2.md', 'ch10.md']
```

### Functions

| [`chapter_paths`](_autosummary/bindmark.source.html.md#bindmark.source.chapter_paths)(paths)     | Expand files and folders into an ordered list of chapter files.                         |
|---------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| [`iter_lines`](_autosummary/bindmark.source.html.md#bindmark.source.iter_lines)(text)         | Yield the lines of `text`, marking those that belong to fenced code.                    |
| [`natural_key`](_autosummary/bindmark.source.html.md#bindmark.source.natural_key)(name)        | A sort key that reads numbers as numbers: `ch2` before `ch10`.                          |
| [`order_chapters`](_autosummary/bindmark.source.html.md#bindmark.source.order_chapters)(paths)    | Chapter files in reading order.                                                         |
| [`read_chapter`](_autosummary/bindmark.source.html.md#bindmark.source.read_chapter)(path)       | Read one Markdown file into a [`Chapter`](_autosummary/bindmark.source.html.md#bindmark.source.Chapter). |
| [`split_front_matter`](_autosummary/bindmark.source.html.md#bindmark.source.split_front_matter)(text) | Split `text` into its YAML front matter (a dict) and the Markdown body.                 |

### Classes

| [`Chapter`](_autosummary/bindmark.source.html.md#bindmark.source.Chapter)(path[, meta, body])   | One chapter: where it lives, its front matter, its Markdown body.               |
|--------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`Line`](_autosummary/bindmark.source.html.md#bindmark.source.Line)(text[, code, lineno])    | One Markdown line; `code` is true inside a fenced code block (fences included). |

### *class* bindmark.source.Chapter(path, meta=dict(), body='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One chapter: where it lives, its front matter, its Markdown body.

#### *property* base_dir *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)*

The folder relative image and link targets are resolved against.

#### *property* stem *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The file name without extension, used for output names and anchors.

#### *property* summary *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The front-matter `summary`, else empty.

#### *property* title *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The front-matter title, else the first H1, else the file stem.

#### *property* visibility *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)*

The front-matter `visibility` (`public`, `public-after-scrub`, `private`), if any.

#### with_body(body)

A copy with another body.

* **Return type:**
  [`Chapter`](_autosummary/bindmark.source.html.md#bindmark.source.Chapter)

### *class* bindmark.source.Line(text, code=False, lineno=0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One Markdown line; `code` is true inside a fenced code block (fences included).

### bindmark.source.chapter_paths(paths)

Expand files and folders into an ordered list of chapter files.

A folder contributes its `*.md` files (not `README.md`, not names starting with
`_`) in reading order ([`order_chapters()`](_autosummary/bindmark.source.html.md#bindmark.source.order_chapters): front-matter `order`, then natural
name order); files are kept in the order given.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]

### bindmark.source.iter_lines(text)

Yield the lines of `text`, marking those that belong to fenced code.

The one place fenced code is recognised, so every filter agrees on what is code.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/typing.html#typing.Iterator)[[`Line`](_autosummary/bindmark.source.html.md#bindmark.source.Line)]

### bindmark.source.natural_key(name)

A sort key that reads numbers as numbers: `ch2` before `ch10`.

Each piece is `(0, number)` or `(1, text)`, so names that start with a number
and names that start with a letter still compare.

```pycon
>>> natural_key("Ch10-b.md")
[(1, 'ch'), (0, 10), (1, '-b.md')]
>>> sorted(["intro.md", "10-end.md", "2-mid.md"], key=natural_key)
['2-mid.md', '10-end.md', 'intro.md']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### bindmark.source.order_chapters(paths)

Chapter files in reading order.

A chapter whose front matter has a numeric `order` comes first, by that number;
the rest follow in natural name order (numbers as numbers, so `ch2` before
`ch10`). Ties keep natural name order.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]

### bindmark.source.read_chapter(path)

Read one Markdown file into a [`Chapter`](_autosummary/bindmark.source.html.md#bindmark.source.Chapter).

* **Return type:**
  [`Chapter`](_autosummary/bindmark.source.html.md#bindmark.source.Chapter)

### bindmark.source.split_front_matter(text)

Split `text` into its YAML front matter (a dict) and the Markdown body.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]


# _autosummary/bindmark.theme.html.md

# bindmark.theme

Themes: one set of colour tokens that styles both the page and every SVG figure.

A theme is a set of light and dark colour tokens, font stacks, and a stylesheet
written only against `var(--token)`. The page’s `:root` block and the `<style>`
block each SVG figure carries are generated from the same tokens. The SVG rules read
`var(--token, #hex)`: inlined in a page, the page’s tokens win, so `theme=`
restyles every figure, even one drawn with another theme; opened alone, the hex
fallback applies. Rules are scoped under the SVG’s root class (as opsward’s svgkit
does), so two figures inlined in one page cannot restyle each other, and both the
reader’s `prefers-color-scheme` and an explicit `data-theme` are respected.

A theme can come from a tokens file (YAML or JSON) whose keys are all optional:

```default
light: {c1: "#7a3cff"}      # merged over the default tokens
dark:  {c1: "#a98bff"}
fonts: {body: "Georgia, serif"}
css: my-book.css            # a path beside this file, or inline CSS: added after the default
replace_css: false          # true: the css above replaces the default stylesheet
```

A theme’s `css` extends the default stylesheet (it comes after it, so its rules win)
unless `replace_css` is true; a project states only what differs.

```pycon
>>> theme = default_theme()
>>> ':root' in theme.stylesheet() and '.bm .c1{fill:var(--c1, #0d5bd5)}' in theme.svg_style()
True
>>> resolve_theme(None) == theme
True
```

### Module Attributes

| [`SERIES`](_autosummary/bindmark.theme.html.md#bindmark.theme.SERIES)     | Token names of the categorical colours; figures use classes `c1`.                          |
|-------------------------------------------------------------|--------------------------------------------------------------------------------------------|
| [`SVG_SCOPE`](_autosummary/bindmark.theme.html.md#bindmark.theme.SVG_SCOPE)  | The class on a figure's root `<svg>` that scopes its style block.                          |
| [`SVG_TOKENS`](_autosummary/bindmark.theme.html.md#bindmark.theme.SVG_TOKENS) | Tokens every figure rule may read (the series colours come on top, as the theme has them). |
| [`LABEL_SIZE`](_autosummary/bindmark.theme.html.md#bindmark.theme.LABEL_SIZE) | A figure's text size, in px.                                                               |
| [`SMALL_SIZE`](_autosummary/bindmark.theme.html.md#bindmark.theme.SMALL_SIZE) | The `.t-small` size, in px.                                                                |
| [`SVG_RULES`](_autosummary/bindmark.theme.html.md#bindmark.theme.SVG_RULES)  | A figure's fixed rules, in `svgtype`'s form (`"$name"` reads a token).                     |

### Functions

| [`default_theme`](_autosummary/bindmark.theme.html.md#bindmark.theme.default_theme)()        | The built-in theme: cool neutrals, six categorical colours (checked for colour blindness), a phone-first column.   |
|-------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------|
| [`load_theme`](_autosummary/bindmark.theme.html.md#bindmark.theme.load_theme)(path)       | A theme from a tokens file (`.yaml`, `.yml`, `.json`) or a stylesheet (`.css`).                                    |
| [`resolve_theme`](_autosummary/bindmark.theme.html.md#bindmark.theme.resolve_theme)([theme]) | Turn a `theme=` argument into a [`Theme`](_autosummary/bindmark.theme.html.md#bindmark.theme.Theme).                            |

### Classes

| [`Theme`](_autosummary/bindmark.theme.html.md#bindmark.theme.Theme)([light, dark, fonts, css, head, ...])   | Colour tokens, font stacks and a token-only stylesheet.   |
|------------------------------------------------------------------------------------------------|-----------------------------------------------------------|

### bindmark.theme.LABEL_SIZE *= 12.0*

A figure’s text size, in px.

### bindmark.theme.SERIES *= ('c1', 'c2', 'c3', 'c4', 'c5', 'c6')*

Token names of the categorical colours; figures use classes `c1`.. (fill) and `s1`.. (stroke).

### bindmark.theme.SMALL_SIZE *= 10.5*

The `.t-small` size, in px.

### bindmark.theme.SVG_RULES *= {'.bg': {'fill': '$bg'}, '.box': {'fill': '$surface', 'stroke': '$fg', 'stroke-width': '1.2'}, '.fg': {'fill': '$fg'}, '.muted': {'fill': '$muted'}, '.rule': {'stroke': '$rule'}, '.stroke': {'stroke': '$fg'}, '.stroke-muted': {'stroke': '$muted'}, '.t-head': {'font-size': '13.5px', 'font-weight': '600'}, '.t-small': {'font-size': '10.5px'}}*

A figure’s fixed rules, in `svgtype`’s form (`"$name"` reads a token).

### bindmark.theme.SVG_SCOPE *= 'bm'*

The class on a figure’s root `<svg>` that scopes its style block.

### bindmark.theme.SVG_TOKENS *= ('bg', 'surface', 'fg', 'muted', 'rule')*

Tokens every figure rule may read (the series colours come on top, as the theme has them).

### *class* bindmark.theme.Theme(light=<factory>, dark=<factory>, fonts=<factory>, css='', head='', measure='68ch', replace_css=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Colour tokens, font stacks and a token-only stylesheet.

`css` is added after the default stylesheet, so it states only what differs;
with `replace_css=True` it replaces the default instead. `head` is extra HTML
for the page’s `<head>` (for example a font link). It is empty by default so a
built page makes no network request.

#### colours()

Every colour value of the theme, lower-cased (for the figure colour check).

* **Return type:**
  [`set`](https://docs.python.org/3/builtins/stdtypes.html#set)

#### root_css()

The `:root` custom properties, light by default, dark on preference or `data-theme`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### stylesheet()

The full page stylesheet: generated tokens, the default CSS, then the theme’s CSS.

With `replace_css` the theme’s CSS stands in for the default.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### svg_style(scope='bm')

The `<style>` block a figure carries, every rule under `.{scope}`.

Built by `svgtype.style_block` from [`SVG_RULES`](_autosummary/bindmark.theme.html.md#bindmark.theme.SVG_RULES) and this theme’s
tokens: each rule reads `var(--token, #hex)`, so a page’s tokens win over the
fallback; dark mode follows `prefers-color-scheme` and a forced
`data-theme="dark"` / `"light"` on the figure’s root.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### with_css(css, `*`, replace_default=False)

A copy of this theme whose stylesheet adds `css` (or replaces the default with it).

* **Return type:**
  [`Theme`](_autosummary/bindmark.theme.html.md#bindmark.theme.Theme)

### bindmark.theme.default_theme()

The built-in theme: cool neutrals, six categorical colours (checked for colour blindness), a phone-first column.

* **Return type:**
  [`Theme`](_autosummary/bindmark.theme.html.md#bindmark.theme.Theme)

### bindmark.theme.load_theme(path)

A theme from a tokens file (`.yaml`, `.yml`, `.json`) or a stylesheet (`.css`).

A `.css` file is added after the default stylesheet; to replace the default, use
a tokens file with `css:` and `replace_css: true`.

* **Return type:**
  [`Theme`](_autosummary/bindmark.theme.html.md#bindmark.theme.Theme)

### bindmark.theme.resolve_theme(theme=None)

Turn a `theme=` argument into a [`Theme`](_autosummary/bindmark.theme.html.md#bindmark.theme.Theme).

`None` is the built-in theme; a [`Theme`](_autosummary/bindmark.theme.html.md#bindmark.theme.Theme) is used as is; a path is a tokens
file or a stylesheet ([`load_theme()`](_autosummary/bindmark.theme.html.md#bindmark.theme.load_theme)).

* **Return type:**
  [`Theme`](_autosummary/bindmark.theme.html.md#bindmark.theme.Theme)


# _autosummary/bindmark.tools.html.md

# bindmark.tools

The command surface: plain functions, JSON-ready arguments in, JSON-ready results out.

This module is the single list of operations the CLI dispatches (`_dispatch_funcs`);
an MCP or HTTP surface would reference the same functions by name. It knows nothing
about any of those surfaces.

### Functions

| [`build`](_autosummary/bindmark.tools.html.md#bindmark.tools.build)(\*paths[, out_dir, title, subtitle, ...])   | Build chapter pages, the book page, the agent edition (llms.txt) and the print page.               |
|----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------|
| [`cut`](_autosummary/bindmark.tools.html.md#bindmark.tools.cut)(path, \*[, cut, out])                         | Print (or write to --out) one chapter as the given cut sees it: front matter kept, spans resolved. |
| [`lint`](_autosummary/bindmark.tools.html.md#bindmark.tools.lint)(\*paths[, thresholds, editions, theme, ...]) | Lint chapters: figure density on the human-visible words, figure records, markers, roles.          |

### bindmark.tools.build(\*paths, out_dir=None, title=None, subtitle='', summary='', cut='full', outputs='chapters,book,agent,print', theme=None, editions=None)

Build chapter pages, the book page, the agent edition (llms.txt) and the print page.

PATHS are chapter files or folders. –cut public strips private spans and fails closed.
–outputs is a comma-separated subset. –theme is a tokens file (.yaml/.json) or a
CSS file; –editions an editions.yaml. Output goes to build/<cut>/<edition> by default.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.tools.cut(path, `*`, cut='public', out=None)

Print (or write to –out) one chapter as the given cut sees it: front matter kept, spans resolved.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.tools.lint(\*paths, thresholds=None, editions=None, theme=None, profile=None, as_json=False)

Lint chapters: figure density on the human-visible words, figure records, markers, roles.

Warnings never block a build. –thresholds is a YAML file overriding the defaults;
–theme the tokens figures may use. –profile report measures an ordinary report or page
(folds, tables and diagrams as visuals, opening paragraph, links, no book checks); the
default is book. –as-json prints the report (ok, counts, chapters, findings).


# about-this-build.html.md

# About this build

This documentation was built on **2026-12-23 03:22 UTC** from commit b5e67d4 on branch main, for **bindmark 0.0.12** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.12) is behind the latest release on PyPI (0.0.13): `pip install bindmark` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | b5e67d4be54ab5f4c657baa02a4825ee0617e16b |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/bindmark   |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/bindmark                                                           |
| Run          | 51236730499                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | b5e67d4be54ab5f4c657baa02a4825ee0617e16b (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                             |
|---------------|-----------------------------|
| theme         | auto (Sphinx theme shibuya) |
| accent        | #005a9c                     |
| api_generator | autosummary                 |
| ignore        | tests/, scrap/, examples/   |
| agent_outputs | true                        |
| aggregates    | md                          |
| ai_artifacts  | true                        |

## Package on PyPI

Latest release: 0.0.13, newer than the documented version (0.0.12).

## Reproduce

```bash
git clone https://github.com/thorwhalen/bindmark && cd bindmark
git checkout b5e67d4be54ab5f4c657baa02a4825ee0617e16b
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).



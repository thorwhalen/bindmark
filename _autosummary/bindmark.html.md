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

| [`build`](#bindmark.build)(paths, \*[, out_dir, title, subtitle, ...])   | Build the requested `outputs` of a book into `out_dir` (see the module docstring).     |
|------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------|
| [`lint`](#bindmark.lint)(paths, \*[, thresholds, editions, ...])        | Lint chapters (files or folders); return the report described in the module docstring. |
| [`apply_cut`](#bindmark.apply_cut)(text[, cut, visibility, source])          | Return `text` as the given cut sees it (see the module docstring for the rules).       |
| [`select_edition`](#bindmark.select_edition)(text[, edition, editions, ...])      | Return the Markdown of `text` as `edition` (an edition or a named output) sees it.     |
| [`chapter_html`](#bindmark.chapter_html)(chapter, \*[, edition, cut, ...])      | One chapter as a full HTML page.                                                       |
| [`chapter_paths`](#bindmark.chapter_paths)(paths)                                | Expand files and folders into an ordered list of chapter files.                        |
| [`bar_chart`](#bindmark.bar_chart)(rows, \*, title[, unit, theme, ...])      | Horizontal bars on one linear scale from 0: `rows` are `(label, value, series)`.       |
| [`timeline`](#bindmark.timeline)(events, \*, title[, theme, width, ...])    | A vertical dated list on a rail: `events` are `(date, label, series)`, sorted by date. |
| [`default_editions_text`](#bindmark.default_editions_text)()                             | The package's default `editions.yaml`, as text: a starting point for a project's own.  |

### Classes

| [`Finding`](#bindmark.Finding)(code, severity, path, line, message)   | One lint result: the schema of every entry of a report's `findings`.   |
|-------------------------------------------------------------------------------------------------|------------------------------------------------------------------------|
| [`Theme`](#bindmark.Theme)([light, dark, fonts, css, head, ...])    | Colour tokens, font stacks and a token-only stylesheet.                |

### Exceptions

| [`CutError`](#bindmark.CutError)         | A marker problem or a visibility refusal: the cut stops rather than leak.   |
|-------------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`PrivateFileError`](#bindmark.PrivateFileError) | The file is marked `visibility: private` and is not part of any public cut. |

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

Bases: [`CutError`](bindmark.cut.html.md#bindmark.cut.CutError)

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
  [`Theme`](bindmark.theme.html.md#bindmark.theme.Theme)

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

`legend` names series, as in [`bar_chart()`](#bindmark.bar_chart), in a row of swatches under the list.

```pycon
>>> svg = timeline([("2026-01", "start", 1), ("2026-03", "ship", 2)], title="t", legend={1: "plan", 2: "release"})
>>> "plan" in svg and "release" in svg
True
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### Modules

| [`agent`](bindmark.agent.html.md#module-bindmark.agent)       | The agent edition: one plain Markdown file per chapter, an `llms.txt` index and an `llms-full.txt`.   |
|------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------|
| [`book`](bindmark.book.html.md#module-bindmark.book)         | Build what a book needs in one call: chapter pages, the assembled book, the agent edition, print.     |
| [`charts`](bindmark.charts.html.md#module-bindmark.charts)     | Small SVG chart makers that follow the theme.                                                         |
| [`checks`](bindmark.checks.html.md#module-bindmark.checks)     | The figure lint: is the human edition visual enough, and is every figure a complete record?           |
| [`cut`](bindmark.cut.html.md#module-bindmark.cut)           | The cut: what may leave the project.                                                                  |
| [`editions`](bindmark.editions.html.md#module-bindmark.editions) | Editions: one source, several readers, chosen by block role.                                          |
| [`figures`](bindmark.figures.html.md#module-bindmark.figures)   | Figures as records, not only images.                                                                  |
| [`output`](bindmark.output.html.md#module-bindmark.output)     | What a build leaves in its output folder: the files it made, and none of an earlier build's.          |
| [`render`](bindmark.render.html.md#module-bindmark.render)     | Render chapters to self-contained, themed HTML: one page per chapter, or one assembled book.          |
| [`source`](bindmark.source.html.md#module-bindmark.source)     | Read chapters: Markdown files with optional YAML front matter.                                        |
| [`theme`](bindmark.theme.html.md#module-bindmark.theme)       | Themes: one set of colour tokens that styles both the page and every SVG figure.                      |
| [`tools`](bindmark.tools.html.md#module-bindmark.tools)       | The command surface: plain functions, JSON-ready arguments in, JSON-ready results out.                |

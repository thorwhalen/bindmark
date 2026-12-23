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

# bindmark

Bind Markdown chapters and SVG figures into a book: themed, self-contained HTML for people, plain Markdown with `llms.txt` for agents, from one source.

```bash
pip install bindmark
bindmark build chapters/                 # -> build/full/: html/, book.html, agent/, print/
bindmark build chapters/ --cut public    # -> build/public/: private spans stripped, fails closed
bindmark lint chapters/                  # figure density and figure records, as warnings
```

```python
import bindmark
bindmark.build("chapters/", title="My book", cut="public")
```

## What it does

- **Self-contained HTML.** One page per chapter and one assembled book page. SVG figures are inlined, so they follow the reader's light or dark theme; raster images are embedded. Captions are numbered. Wide tables scroll in their own box. No script, no remote resource: the page survives a share link and reads on a phone.
- **Two editions from one source.** Blocks carry a role from a closed vocabulary (`detail`, `agent-only`, `human-only`); one file, `editions.yaml`, says what each edition does with each role. Untagged text is in every edition, so an existing manuscript builds unchanged.
- **A public cut that fails closed.** Private passages sit between `<!-- private:begin -->` and `<!-- private:end -->`; a public rewording between `<!-- public:begin -->` and `<!-- public:end -->`. An unbalanced, nested or unknown marker stops the build; a file marked `visibility: private` is never built publicly; a file with no `visibility` is refused by the public cut; the output is scanned for marker remnants.
- **An agent edition.** One Markdown file per chapter, starting with its summary, figures described in words with a link to the image, plus `llms.txt` and `llms-full.txt`.
- **A figure lint.** Figures per 1000 human-visible words, the longest stretch without a visual, sections without a figure, and whether each figure is a complete record. Thresholds are data and every one is an estimate; warnings never block a build.
- **Chart helpers.** `bar_chart` and `timeline` return SVG that carries the theme's style block, so a figure looks right alone and inlined.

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

A figure is a record: its id is the file stem (or `{#id}`), the caption's first bold sentence is its claim and alt text, the image title is the description agents read, and `sees="..."` says what it lets the reader see without working it out. An optional `figures.yaml` beside the images adds or overrides these fields by id. A source file with the same stem (`f01.py`, `f01.dot`, ...) counts as the figure's source.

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

Only bindmark's build makes a public cut. Any other tool reading the same source shows the private text, because the markers are ordinary comments, so keep the source repository private while any file holds a private span. The fail-closed rules catch broken markers, not unmarked private text: have someone other than the writer read the public cut before publishing.

```bash
bindmark cut chapters/ch1.md                 # print the public cut of one file
bindmark cut chapters/ch1.md -c full -o x.md # or the full cut, to a file
```

## Seams

| Argument | Default | Replacement |
|---|---|---|
| `theme=` | the built-in theme: light and dark tokens, one token-only stylesheet; the page's `:root` and each SVG's style block are generated from the same tokens | a `Theme` with other tokens or fonts, or a path to your own CSS file |
| `renderer=` | `print_html`: writes `print/book.print.html` with a print stylesheet (details as end notes); print it to PDF from a browser | any `(html, out_stem) -> Path` callable: WeasyPrint, a headless browser |

A WeasyPrint renderer, for example (BSD-3-Clause, needs the Pango system library):

```python
def weasyprint_pdf(html, out_stem):
    from weasyprint import HTML
    out = out_stem.with_suffix(".pdf")
    HTML(string=html).write_pdf(out)
    return out

bindmark.build("chapters/", renderer=weasyprint_pdf)
```

Not built in this version, and documented as later replacements: Pandoc with a Lua filter and Typst (typeset PDF, EPUB, DOCX; Pandoc is GPL and would only be run as a separate program), and Quarto. The source stays plain Markdown with pandoc fenced divs, so both can read a project without changes to its content.

## Python API

```python
bindmark.build(paths, *, out_dir=None, title=None, subtitle="", summary="", cut="full",
               theme=None, editions=None, renderer=None) -> dict
bindmark.build_chapter(path, *, out_dir=None, edition="human", cut="full", theme=None, editions=None, stems=()) -> Path
bindmark.build_book(paths, *, out, title, subtitle="", edition="human", cut="full", theme=None, editions=None) -> Path
bindmark.build_agent_edition(paths, *, out_dir, title, summary="", cut="full", editions=None) -> dict
bindmark.lint(paths, *, thresholds=None, editions=None) -> dict
bindmark.apply_cut(text, cut="public", *, visibility=None, source="<text>") -> str
bindmark.select_edition(text, edition="human", *, editions=None, fmt="html", source="<text>") -> str
bindmark.bar_chart(rows, *, title, unit="", theme=None, ...) -> str
bindmark.timeline(events, *, title, theme=None, ...) -> str
```

Lint thresholds live in `bindmark/data/figlint.yaml`; override any of them with `thresholds={...}` or `--thresholds file.yaml`.

## Not in this version

EPUB, DOCX and typeset PDF; Mermaid (render diagrams to SVG before the build); interactive figures; checking that figure colours are theme tokens; cross-references beyond links between chapter files.

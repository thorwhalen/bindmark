# bindmark design notes

Why bindmark is shaped the way it is. Each section gives the decision and what would reopen it.

## Scope

bindmark turns Markdown chapters and SVG figures into a readable book: self-contained HTML per chapter and per book, a human and an agent edition from one source, a public cut, a figure lint and a print page. It knows nothing about the project around the book (repositories, issues, agents); a project tool calls it.

Dependencies: Python-Markdown (BSD-3-Clause), PyYAML (MIT) and `cw` (MIT, the command line). Nothing heavy, nothing that needs a system library.

### Why Python-Markdown and not markdown-it

The in-house document feed, annals, renders with `markdown-it-py`. bindmark uses Python-Markdown because its `md_in_html` and `attr_list` extensions are what the edition filter writes into: `<details markdown="1">` and `<div class="callout" markdown="1">` wrappers whose contents are still Markdown, and `{#id .class}` on headings, both available without plugins. markdown-it would need plugins for attributes and nested Markdown in HTML blocks. The renderer is one call in `bindmark/render.py`, so the choice can be revisited if a shared renderer emerges.

### Output layout

One folder per edition under `build/<cut>/`: `human/` (chapter pages, `book.html`, `print/`) and `agent/` (Markdown, `llms.txt`, `llms-full.txt`, `figures/`). `build(outputs=...)` picks a subset, so a calling tool never re-implements the layout, the private-file skip or the remnant scan.

## Editions: block roles mapped in one file

Options considered: two source files per chapter (they drift), attributes in the content naming the edition (content names its outputs; an unknown name is silently ignored in some toolchains), a convention by heading name (fragile), and a small closed vocabulary of roles mapped to editions in a file outside the content. bindmark takes the last, as DITA separates content from its filter.

- Roles: `detail` (supporting prose), `agent-only` (material for machine use), `human-only` (material that only helps a person). Layout classes (`callout`, `pullquote`, `margin`) never filter.
- Filter rules: a block with no role is included; a role maps to `include`, `exclude`, `inline`, `collapse` or `endnotes`; a class outside the vocabulary stops the build.
- A role on a heading applies to its section, up to the next heading of the same or a higher level.

- A collapsed or end-noted section keeps the id its heading would have had (on a marker inside the `<details>` content, or where the section stood), so links to it still land. Inside the content, a browser opens the closed section on arrival with no script (Chrome 97, Firefox 139, Safari 26.2); an older browser leaves it closed and may not scroll to it.
- A link to a part an edition leaves out is dropped and its text kept, and the lint reports it (`dangling_anchor`). Pointing it at the other edition was considered and rejected: a page is shared on its own, where a relative link to another edition's file is dead too.

Reopen if authors keep needing a role the vocabulary lacks (add it to the vocabulary and the mapping; the content model does not change).

## The cut: comment spans that fail closed

The cut (`full` or `public`) is orthogonal to the edition and runs first. Comment pairs can enclose any run of lines, including table rows, which a fenced div cannot. A passage that reads differently in public is written twice, the public wording in a `public` span, so the public version is never a second hand-edited file.

Fail-closed rules: unknown, unbalanced or nested markers stop the cut; `visibility: private` files are not built publicly; files without `visibility` are refused by the public cut; outputs are scanned for marker remnants.

One source of truth for all of it, in `bindmark/cut.py`: `cut_chapters` is the only place that decides which chapters a cut holds and skips private files; `write_checked` is the only writer of text outputs and scans each file (chapter pages, the book, the print page before the renderer sees it, agent Markdown, `llms.txt`, `llms-full.txt`, copied SVGs). Everything else that can carry text into an output goes through the same rules: front-matter values, the book title and summary and `figures.yaml` records are refused when they hold a marker (they cannot be cut span by span); inlined and copied SVGs are cut like text, lose their scripts always, and lose their comments and `<metadata>` in the public cut; a web image is refused in the public cut, since the page would fetch something nobody checked.

A public folder is published whole, so what an earlier build left in it counts as output too (`bindmark/output.py`). Each build is made in a temporary folder and copied in, and lists its files with their digests in `.bindmark.json`; a public build removes the listed files it did not make. Three choices in it:

- Only a listed file with the content bindmark wrote is removed. An unlisted or edited file is named in a warning, because removing someone's file cannot be undone and a warning can be acted on.
- `outputs=` may be built one call at a time, so the files of an output that is not rebuilt stay when they came from the same sources, and go otherwise: a page rebuilt for nothing costs less than a leak. The manifest is published with the folder, so the digest that says "same sources" is taken after the cut.
- A full build removes nothing, but lists its files, so a public build into the same folder can clear them.

Reopen if private text ever reaches a public build: move private material to separate files the public cut never opens.

## Progressive disclosure

For a person: a heading that states the point, the figure, a caption whose first bold sentence is the claim, a short paragraph, the body, closed details. For an agent: `llms.txt`, then one Markdown file per chapter that starts with its summary, figures described inline.

## Figures as records, and the lint

A figure has a stable id, a claim caption (also its alt text), a description, a "what it lets the reader see" line, a source that regenerates it, and a reference from the body. The lint measures density on the human-visible words (no collapsed details, code, tables, captions, comments or references).

| Check | Default | Level |
|---|---|---|
| Figures per 1000 visible words, per chapter | at least 1.5 | warning |
| Longest run with no figure, table, callout or pull quote | at most 900 | warning |
| Section longer than this with no figure | 600 | warning |
| First visual of a section within | 200 words | note |
| Figure missing its claim, description or body reference | | warning |
| Figure file missing | | error |
| A colour in an SVG figure that is not a theme token value (read from colour and `style` attributes and `<style>` CSS, never from text) | | error |
| An in-page link to a part the human edition leaves out, or to nothing | | warning |

No study gives a figure density for a book: every number is an estimate, kept as data (`data/figlint.yaml`) to calibrate on real chapters.

The claim, description and reference checks start as warnings on purpose: a manuscript that predates these conventions must lint without a wall of errors, and a project raises them to errors chapter by chapter (`severity:` in its thresholds).

The report has one schema: `{ok, counts, chapters, findings}`, each finding `{code, severity, path, line, message, section}` (`bindmark.Finding`).

## Rendering toolchain

Default: Python-Markdown to HTML with one stylesheet, and the print page is the same HTML with a print stylesheet, so print keeps one visual system. Behind `renderer=`: WeasyPrint for PDF, either directly or through annals' `annals.render.html_to_pdf(doc, embedder) -> bytes` (WeasyPrint with a fetcher that loads nothing outside its embedder; it returns bytes only, so the adapter writes them to `<out_stem>.pdf`), or a headless browser. Documented replacements, not built: Pandoc with Typst for typeset PDF, EPUB and DOCX (Pandoc only ever as a separate program), and Quarto for many formats at once. Their download weight and second template are not worth it before a project needs them.

Reopen if two projects in a row install a PDF or EPUB backend, or the print page is judged not good enough for a printed book.

## Seams

| Seam | Default | Replacement that exists |
|---|---|---|
| `theme=` | built-in tokens and stylesheet | a `Theme`, a tokens file (light, dark, fonts, optional css), or a CSS file |
| `renderer=` | print HTML | WeasyPrint, `annals.render.html_to_pdf`, a headless browser |

A theme's CSS is added after the default stylesheet, so a project states only what differs; `replace_css: true` replaces the default instead. Replacing by default made every project copy the whole default to change one rule.

Theme and figures share one set of tokens. Figure style blocks are scoped under the SVG's root class (`bm`), the way opsward's `svgkit.style_block` scopes its drawings, so two inlined figures cannot restyle each other; their rules read `var(--token, #hex)`, so the page's tokens win when the figure is inlined and the hex applies when it is opened alone; and they respect `data-theme` as well as `prefers-color-scheme`.

Not seams: marker syntax, role vocabulary, lint thresholds, output layout (`outputs=` selects within it), chapter order (front-matter `order`, then natural name order; a caller that wants another order passes the files in it). They are data or written directly.

Surfaces: the Python API and the command line (`bindmark build | lint | cut`, from `bindmark/tools.py`). The functions there take JSON-ready arguments and return JSON-ready data, so an MCP or HTTP surface would wrap them unchanged.

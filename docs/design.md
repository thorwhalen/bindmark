# bindmark design notes

Why bindmark is shaped the way it is. Each section gives the decision and what would reopen it.

## Scope

bindmark turns Markdown chapters and SVG figures into a readable book: self-contained HTML per chapter and per book, a human and an agent edition from one source, a public cut, a figure lint and a print page. It knows nothing about the project around the book (repositories, issues, agents); a project tool calls it.

Dependencies: Python-Markdown (BSD-3-Clause), PyYAML (MIT) and `cw` (MIT, the command line). Nothing heavy, nothing that needs a system library.

## Editions: block roles mapped in one file

Options considered: two source files per chapter (they drift), attributes in the content naming the edition (content names its outputs; an unknown name is silently ignored in some toolchains), a convention by heading name (fragile), and a small closed vocabulary of roles mapped to editions in a file outside the content. bindmark takes the last, as DITA separates content from its filter.

- Roles: `detail` (supporting prose), `agent-only` (material for machine use), `human-only` (material that only helps a person). Layout classes (`callout`, `pullquote`, `margin`) never filter.
- Filter rules: a block with no role is included; a role maps to `include`, `exclude`, `inline`, `collapse` or `endnotes`; a class outside the vocabulary stops the build.
- A role on a heading applies to its section, up to the next heading of the same or a higher level.

Reopen if authors keep needing a role the vocabulary lacks (add it to the vocabulary and the mapping; the content model does not change).

## The cut: comment spans that fail closed

The cut (`full` or `public`) is orthogonal to the edition and runs first. Comment pairs can enclose any run of lines, including table rows, which a fenced div cannot. A passage that reads differently in public is written twice, the public wording in a `public` span, so the public version is never a second hand-edited file.

Fail-closed rules: unknown, unbalanced or nested markers stop the cut; `visibility: private` files are not built publicly; files without `visibility` are refused by the public cut; outputs are scanned for marker remnants.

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

No study gives a figure density for a book: every number is an estimate, kept as data (`data/figlint.yaml`) to calibrate on real chapters.

## Rendering toolchain

Default: Python-Markdown to HTML with one stylesheet, and the print page is the same HTML with a print stylesheet, so print keeps one visual system. Behind `renderer=`: WeasyPrint or a headless browser for PDF. Documented replacements, not built: Pandoc with Typst for typeset PDF, EPUB and DOCX (Pandoc only ever as a separate program), and Quarto for many formats at once. Their download weight and second template are not worth it before a project needs them.

Reopen if two projects in a row install a PDF or EPUB backend, or the print page is judged not good enough for a printed book.

## Seams

| Seam | Default | Replacement that exists |
|---|---|---|
| `theme=` | built-in tokens and stylesheet | a `Theme` or a CSS file |
| `renderer=` | print HTML | WeasyPrint, a headless browser |

Not seams: marker syntax, role vocabulary, lint thresholds, output layout. They are data or written directly.

Surfaces: the Python API and the command line (`bindmark build | lint | cut`, from `bindmark/tools.py`). The functions there take JSON-ready arguments and return JSON-ready data, so an MCP or HTTP surface would wrap them unchanged.

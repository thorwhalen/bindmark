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
the files an earlier build left there ([`bindmark.output`](bindmark.output.html.md#module-bindmark.output)): the folder holds one
build, so ask for all its outputs in one call. Which chapters the cut
holds, the private-file skip, the remnant scan of every written file and this layout
all live here and in [`bindmark.cut`](bindmark.cut.html.md#module-bindmark.cut), so a caller needs nothing but this call.

The `renderer=` seam turns the print page into the print artifact. It writes to the
`out_stem` it is given, which is in a temporary folder; every file found there is then
copied to `out_dir`, and the path it returns is given back as the final one. Its default,
[`print_html()`](#bindmark.book.print_html), writes the HTML with its print stylesheet: open it in a browser and
print to PDF. A replacement is any `(html, out_stem) -> Path` callable, for example
WeasyPrint (annals’ `annals.render.html_to_pdf` wraps it, bytes only) or a headless
browser; Pandoc with Typst, or Quarto, would take the Markdown instead and are later
replacements, not built here.

### Functions

| [`build`](#bindmark.book.build)(paths, \*[, out_dir, title, subtitle, ...])   | Build the requested `outputs` of a book into `out_dir` (see the module docstring).         |
|------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------|
| [`print_html`](#bindmark.book.print_html)(html, out_stem)                          | The default renderer: write `<out_stem>.print.html`, ready for the browser's print to PDF. |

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

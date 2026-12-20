# bindmark.render

Render chapters to self-contained, themed HTML: one page per chapter, or one assembled book.

The pipeline for a chapter is: read, cut (fail closed), select the edition, turn each
figure into a numbered `<figure>` (SVG inlined so it follows the reader’s light or
dark theme, raster images embedded as data URIs), render the Markdown, wrap wide
tables in a scroller, rewrite links between chapters, and wrap it all in one page with
one stylesheet. The page loads no script and no remote resource.

An in-page link whose target the edition leaves out (a link to an `agent-only`
section, in the human edition) would land nowhere: it is dropped and its text kept
([`drop_dangling_links()`](#bindmark.render.drop_dangling_links)), so the page never carries a dead link, and the lint
reports it ([`dangling_anchors()`](#bindmark.render.dangling_anchors)). The text is kept rather than pointed at the
agent edition because a page is shared on its own, where a relative link to another
edition’s file would be dead too.

The cut rules come from [`bindmark.cut`](bindmark.cut.html.md#module-bindmark.cut) only: which chapters a cut holds
([`cut_chapters()`](bindmark.cut.html.md#bindmark.cut.cut_chapters)), how an inlined SVG is cleaned
([`clean_svg()`](bindmark.cut.html.md#bindmark.cut.clean_svg)), and the writer that scans every output
([`write_checked()`](bindmark.cut.html.md#bindmark.cut.write_checked)). In the public cut a web image is refused.

### Functions

| [`assemble_book`](#bindmark.render.assemble_book)(paths, \*, title[, subtitle, ...])   | All chapters (files or folders) as one page.                                          |
|-----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| [`book_page`](#bindmark.render.book_page)(chapters, \*, title[, subtitle, ...])    | Already-cut chapters as one page: a cover with contents, then one `<section>` each.   |
| [`build_book`](#bindmark.render.build_book)(paths, \*, out, title[, subtitle, ...]) | Write the assembled book page to `out` and return its path.                           |
| [`build_chapter`](#bindmark.render.build_chapter)(path, \*[, out_dir, edition, ...])   | Write one chapter's page to `out_dir/<stem>.html` (default: `build/<cut>/<edition>`). |
| [`chapter_fragment`](#bindmark.render.chapter_fragment)(chapter, \*[, edition, ...])      | Render an already-cut chapter body to an HTML fragment; return it with its figures.   |
| [`chapter_html`](#bindmark.render.chapter_html)(chapter, \*[, edition, cut, ...])     | One chapter as a full HTML page.                                                      |
| [`dangling_anchors`](#bindmark.render.dangling_anchors)(body, \*[, edition, ...])         | In-page links of an already-cut chapter body that land nowhere in `edition`.          |
| [`drop_dangling_links`](#bindmark.render.drop_dangling_links)(html[, ids])                   | Replace each `<a href="#x">text</a>` whose `x` is no id of `html` by its text.        |
| [`figure_html`](#bindmark.render.figure_html)(fig, base_dir, \*, number[, cut])      | The `<figure>` for one figure record: the image, then 'Figure N.' and the caption.    |
| [`page_html`](#bindmark.render.page_html)(title, body, \*[, theme, body_class])    | Wrap an HTML fragment into one self-contained page with the theme's stylesheet.       |

### Exceptions

| [`FigureError`](#bindmark.render.FigureError)   | A figure's file is missing or unreadable: the build stops and says which.   |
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

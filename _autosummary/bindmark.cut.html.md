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
`public`) raises [`CutError`](#bindmark.cut.CutError); a file whose front matter says
`visibility: private` is refused by the public cut; a file with no `visibility` is
refused by the public cut too; and the result is scanned for marker remnants.

Everything that reaches an output goes through the same rules, not only the body:
front-matter values and `figures.yaml` records that hold a marker are refused
([`refuse_markers()`](#bindmark.cut.refuse_markers)), inlined SVGs are cut like text and, in the public cut, lose
their comments and metadata ([`clean_svg()`](#bindmark.cut.clean_svg)), and every file the build writes is
scanned for remnants on the way out ([`write_checked()`](#bindmark.cut.write_checked)). Which chapters a cut
contains is decided in one place, [`cut_chapters()`](#bindmark.cut.cut_chapters).

```pycon
>>> src = "a\n<!-- private:begin -->\nsecret\n<!-- private:end -->\nb\n"
>>> apply_cut(src, "public", visibility="public")
'a\nb\n'
>>> apply_cut(src, "full")
'a\nsecret\nb\n'
```

### Functions

| [`apply_cut`](#bindmark.cut.apply_cut)(text[, cut, visibility, source])      | Return `text` as the given cut sees it (see the module docstring for the rules).               |
|--------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------|
| [`assert_no_remnants`](#bindmark.cut.assert_no_remnants)(text, \*[, source])          | Scan a built output for marker remnants; return it unchanged if clean.                         |
| [`check_visibility`](#bindmark.cut.check_visibility)(visibility, cut, \*[, source]) | Raise if a file with this `visibility` may not be part of `cut`.                               |
| [`clean_svg`](#bindmark.cut.clean_svg)(svg[, cut, source])                   | An SVG's markup as `cut` sees it: spans resolved, scripts removed.                             |
| [`cut_chapters`](#bindmark.cut.cut_chapters)(paths[, cut])                      | The chapters a cut contains, already cut, and the paths it leaves out.                         |
| [`cut_spans`](#bindmark.cut.cut_spans)(text[, cut, source])                  | Resolve the marker spans of `text` for `cut`, with no visibility check.                        |
| [`find_spans`](#bindmark.cut.find_spans)(text, \*[, source])                  | Return `(kind, begin_start, begin_end, end_start, end_end)` for each marker pair.              |
| [`load_chapter`](#bindmark.cut.load_chapter)(chapter, \*[, cut])                | Read a chapter (if given a path), refuse markers in its front matter, cut its body.            |
| [`refuse_markers`](#bindmark.cut.refuse_markers)(value, \*[, source])             | Return `value` unchanged, or raise if any string in it holds a cut marker.                     |
| [`write_checked`](#bindmark.cut.write_checked)(path, text, \*[, source])         | Write `text` to `path` after scanning it for marker remnants: the build's only writer of text. |

### Exceptions

| [`CutError`](#bindmark.cut.CutError)         | A marker problem or a visibility refusal: the cut stops rather than leak.   |
|-------------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`PrivateFileError`](#bindmark.cut.PrivateFileError) | The file is marked `visibility: private` and is not part of any public cut. |

### *exception* bindmark.cut.CutError

Bases: [`ValueError`](https://docs.python.org/3/builtins/exceptions.html#ValueError)

A marker problem or a visibility refusal: the cut stops rather than leak.

### *exception* bindmark.cut.PrivateFileError

Bases: [`CutError`](#bindmark.cut.CutError)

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

Raises [`CutError`](#bindmark.cut.CutError) on an unknown, nested, unbalanced or mismatched marker.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`int`](https://docs.python.org/3/builtins/functions.html#int), [`int`](https://docs.python.org/3/builtins/functions.html#int), [`int`](https://docs.python.org/3/builtins/functions.html#int), [`int`](https://docs.python.org/3/builtins/functions.html#int)]]

### bindmark.cut.load_chapter(chapter, `*`, cut='full')

Read a chapter (if given a path), refuse markers in its front matter, cut its body.

* **Return type:**
  [`Chapter`](bindmark.source.html.md#bindmark.source.Chapter)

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

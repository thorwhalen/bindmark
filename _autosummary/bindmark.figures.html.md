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

| [`check_figure_cut`](#bindmark.figures.check_figure_cut)(fig, cut, \*[, source])   | Refuse a web image in the public cut: the page would fetch it, and it is not checked.                    |
|---------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------|
| [`complete_figure`](#bindmark.figures.complete_figure)(fig, base_dir)             | Fill a figure's missing fields from its registry and its source file on disk.                            |
| [`iter_figures`](#bindmark.figures.iter_figures)(text)                         | The figures of a Markdown text, in order (image lines outside fenced code).                              |
| [`map_figure_lines`](#bindmark.figures.map_figure_lines)(text, func)               | Replace each standalone image line outside fenced code with `func(figure, index)`.                       |
| [`parse_figure_line`](#bindmark.figures.parse_figure_line)(line, \*[, lineno])      | Parse a standalone image line into a [`Figure`](#bindmark.figures.Figure), or `None`. |
| [`registry_for`](#bindmark.figures.registry_for)(folder)                       | The `figures.yaml` records of a folder (empty when there is none).                                       |

### Classes

| [`Figure`](#bindmark.figures.Figure)(src, caption, id[, description, ...])   | One figure record, as written in the chapter plus its registry entry.   |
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
  [`Figure`](#bindmark.figures.Figure)

### bindmark.figures.complete_figure(fig, base_dir)

Fill a figure’s missing fields from its registry and its source file on disk.

A registry record holding a cut marker is refused ([`bindmark.cut.refuse_markers()`](bindmark.cut.html.md#bindmark.cut.refuse_markers)).

* **Return type:**
  [`Figure`](#bindmark.figures.Figure)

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

Parse a standalone image line into a [`Figure`](#bindmark.figures.Figure), or `None`.

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Figure`](#bindmark.figures.Figure)]

### bindmark.figures.registry_for(folder)

The `figures.yaml` records of a folder (empty when there is none).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

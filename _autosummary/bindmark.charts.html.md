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

| [`ARROW_DEFS`](#bindmark.charts.ARROW_DEFS)   | An arrowhead marker for diagram lines (`marker-end="url(#arrow)"`).   |
|---------------------------------------------------------------|-----------------------------------------------------------------------|

### Functions

| [`bar_chart`](#bindmark.charts.bar_chart)(rows, \*, title[, unit, theme, ...])   | Horizontal bars on one linear scale from 0: `rows` are `(label, value, series)`.       |
|---------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------|
| [`series_class`](#bindmark.charts.series_class)(series, \*[, kind])                 | The class for a series number: `c1`.                                                   |
| [`svg_open`](#bindmark.charts.svg_open)(width, height, \*, title[, theme])      | The opening of a themed SVG: root element (class `bm`), style block, title heading.    |
| [`timeline`](#bindmark.charts.timeline)(events, \*, title[, theme, width, ...]) | A vertical dated list on a rail: `events` are `(date, label, series)`, sorted by date. |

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

`legend` names series, as in [`bar_chart()`](#bindmark.charts.bar_chart), in a row of swatches under the list.

```pycon
>>> svg = timeline([("2026-01", "start", 1), ("2026-03", "ship", 2)], title="t", legend={1: "plan", 2: "release"})
>>> "plan" in svg and "release" in svg
True
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

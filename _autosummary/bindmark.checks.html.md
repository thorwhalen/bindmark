# bindmark.checks

The figure lint: is the human edition visual enough, and is every figure a complete record?

Counts are taken on the **human-visible words** of a chapter: the human edition’s text
without collapsed `detail` blocks, code, table cells, captions, comments and the
reference list. The checks and their severities (`error`, `warning`, `note`) come
from a thresholds mapping (`data/figlint.yaml` by default); every number in it is an
estimate to calibrate on real chapters. Warnings never block a build. A severity of
`off` mutes a check. A **profile** is a set of thresholds laid over the defaults:
`book` (the defaults) for chapters, `report` (`data/figlint-report.yaml`) for an
ordinary report or page, which has no front matter or edition roles, counts tables and
diagram fences as visuals, folds `<details>` away, and also measures the opening
paragraph (`lead_words`), the words on show, the links and the first visual.

The lint also reports, without raising, what would stop a build: broken cut markers,
an unknown block class, a missing figure file; and an in-page link the human edition
cannot reach (`dangling_anchor`: a link to an `agent-only` section, say, which the
build drops while keeping its text). An SVG’s colours are read only where colours are
stated (colour and `style` attributes, `<style>` CSS), never from its text.

The report is plain data, one schema for every consumer:

```default
{"ok": bool,                      # no finding has severity "error"
 "counts": {"error": n, "warning": n, "note": n},
 "chapters": [{"path": str, "stats": {...}, "findings": [Finding, ...]}],
 "findings": [Finding, ...]}      # every chapter's findings, in order
```

where each finding is [`Finding.to_dict()`](#bindmark.checks.Finding.to_dict): `{"code", "severity", "path", "line",
"message", "section"}` (`line` and `section` may be `None`). `code` names the
check (`density`, `figure_claim`, …); its severity comes from the `severity`
table of the thresholds.

The figure-record checks for a claim caption, a description and a body reference
start as warnings on purpose, not errors: a manuscript that predates these
conventions must lint without a wall of errors, and a project raises them to
`error` chapter by chapter (`thresholds={"severity": {"figure_claim": "error"}}`).

### Functions

| [`colour_values`](#bindmark.checks.colour_values)(svg)                           | The places an SVG states a colour: colour attributes, `style` attributes, `<style>` CSS.                                        |
|-----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------|
| [`count_words`](#bindmark.checks.count_words)(text)                            | Words of prose in a Markdown line, ignoring link targets and HTML tags.                                                         |
| [`foreign_colours`](#bindmark.checks.foreign_colours)(svg, allowed)                | Colours written in an SVG that are not theme token values (hex and `rgb()`).                                                    |
| [`format_report`](#bindmark.checks.format_report)(report)                        | A short text rendering of a [`lint()`](#bindmark.checks.lint) report, one line per finding, then a table. |
| [`lint`](#bindmark.checks.lint)(paths, \*[, thresholds, editions, ...]) | Lint chapters (files or folders); return the report described in the module docstring.                                          |
| [`lint_chapter`](#bindmark.checks.lint_chapter)(path, \*[, thresholds, ...])    | Lint one chapter; return `{'path', 'stats', 'findings'}` as plain data.                                                         |
| [`load_thresholds`](#bindmark.checks.load_thresholds)([thresholds, profile])       | The lint thresholds: package defaults, a profile, then a mapping or a YAML file (`severity` merges).                            |

### Classes

| [`Finding`](#bindmark.checks.Finding)(code, severity, path, line, message)   | One lint result: the schema of every entry of a report's `findings`.   |
|-------------------------------------------------------------------------------------------------|------------------------------------------------------------------------|

### *class* bindmark.checks.Finding(code, severity, path, line, message, section=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One lint result: the schema of every entry of a report’s `findings`.

#### to_dict()

A JSON-ready dict with every key present.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.checks.colour_values(svg)

The places an SVG states a colour: colour attributes, `style` attributes, `<style>` CSS.

Text content is not among them, so `<text>issue #171</text>` is never read as a
colour.

```pycon
>>> colour_values('<rect fill="#abc" x="1"/><text>#171</text><style>.a{fill:red}</style>')
['#abc', '.a{fill:red}']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### bindmark.checks.count_words(text)

Words of prose in a Markdown line, ignoring link targets and HTML tags.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### bindmark.checks.foreign_colours(svg, allowed)

Colours written in an SVG that are not theme token values (hex and `rgb()`).

Only colour values are read ([`colour_values()`](#bindmark.checks.colour_values)), never text content or ids.

```pycon
>>> foreign_colours('<rect fill="#ABC"/><use href="#abc"/>', {"#aabbcc"})
[]
>>> foreign_colours('<rect style="fill:#ff0000"/>', {"#aabbcc"})
['#ff0000']
>>> foreign_colours('<text class="fg">PR #171, issue #abc</text>', {"#aabbcc"})
[]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### bindmark.checks.format_report(report)

A short text rendering of a [`lint()`](#bindmark.checks.lint) report, one line per finding, then a table.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.checks.lint(paths, `*`, thresholds=None, editions=None, theme=None, profile=None)

Lint chapters (files or folders); return the report described in the module docstring.

`ok` is false when any finding has severity `error`. `profile="report"` measures
an ordinary report or page rather than a book chapter.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.checks.lint_chapter(path, `*`, thresholds=None, editions=None, theme=None, profile=None)

Lint one chapter; return `{'path', 'stats', 'findings'}` as plain data.

`theme` gives the token colours a figure may use (the figure colour check);
`profile` is `"book"` (default) or `"report"`: see the module docstring.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.checks.load_thresholds(thresholds=None, `*`, profile=None)

The lint thresholds: package defaults, a profile, then a mapping or a YAML file (`severity` merges).

`profile` is `None` or `"book"` (the defaults) or `"report"`.

```pycon
>>> load_thresholds(profile="report")["severity"]["visibility"]
'off'
>>> load_thresholds()["severity"]["visibility"]
'warning'
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

# bindmark.editions

Editions: one source, several readers, chosen by block role.

A block is marked with a pandoc fenced div or a heading attribute, using a closed
vocabulary of roles (`detail`, `agent-only`, `human-only`) and layout classes
(`callout`, `pullquote`, `margin`) that never filter:

```default
::: {.detail title="How the check was made"}
The records were split by year...
:::

## Checklist for reuse {.agent-only}
```

A role on a heading applies to its whole section (up to the next heading of the same
or a higher level). Untagged text is in every edition. What each edition does with
each role lives in one mapping (`editions.yaml`), outside the content. A class that
is not in the vocabulary stops the build: an unknown name is an error, never ignored.

```pycon
>>> src = '''Body.
...
... ::: {.detail title="Method"}
... How it was done.
... :::
...
... ## For agents {.agent-only}
... A checklist.
... '''
>>> print(select_edition(src, "agent", fmt="markdown"))
Body.

**Method**

How it was done.

## For agents
A checklist.

>>> 'A checklist' in select_edition(src, "human")
False
```

### Functions

| [`default_editions_text`](#bindmark.editions.default_editions_text)()                        | The package's default `editions.yaml`, as text: a starting point for a project's own.     |
|-------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------|
| [`heading_id`](#bindmark.editions.heading_id)(text)                               | The id the HTML build gives a heading with this text (Python-Markdown's `toc`).           |
| [`heading_of`](#bindmark.editions.heading_of)(line)                               | `(level, text, classes, id, attrs)` if the line is an ATX heading outside code.           |
| [`load_editions`](#bindmark.editions.load_editions)([editions])                      | Load and validate an editions mapping.                                                    |
| [`parse_attrs`](#bindmark.editions.parse_attrs)(s)                                 | Parse `{.cls #id key="v"}` contents into `(classes, id, attrs)`.                          |
| [`parse_blocks`](#bindmark.editions.parse_blocks)(text, \*[, editions, source])     | Parse Markdown into lines and role blocks, validating every class against the vocabulary. |
| [`render_blocks`](#bindmark.editions.render_blocks)(nodes, actions, \*[, fmt])       | Render parsed blocks to Markdown for an edition's `actions`.                              |
| [`resolve_actions`](#bindmark.editions.resolve_actions)(edition[, editions])           | The role-to-action mapping (plus `figures`) for an edition or a named output.             |
| [`select_edition`](#bindmark.editions.select_edition)(text[, edition, editions, ...]) | Return the Markdown of `text` as `edition` (an edition or a named output) sees it.        |

### Classes

| [`Block`](#bindmark.editions.Block)([classes, attrs, children, kind, ...])   | A fenced div (`kind='div'`) or a heading's section (`kind='section'`).   |
|-------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------|

### Exceptions

| [`EditionError`](#bindmark.editions.EditionError)   | An unknown role or class, a malformed block, or an unknown edition.   |
|-----------------------------------------------------------------|-----------------------------------------------------------------------|

### *class* bindmark.editions.Block(classes=(), attrs=dict(), children=list(), kind='div', lineno=0, role=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A fenced div (`kind='div'`) or a heading’s section (`kind='section'`).

#### *property* anchor *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

The id links use to reach this block.

An explicit `{#id}`; for a section without one, the id the HTML build gives
its heading ([`heading_id()`](#bindmark.editions.heading_id)), so a link to the section still lands when the
heading itself is collapsed or moved to the notes.

#### *property* title *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

The block’s `title` attribute (a section’s title is its heading text).

### *exception* bindmark.editions.EditionError

Bases: [`ValueError`](https://docs.python.org/3/builtins/exceptions.html#ValueError)

An unknown role or class, a malformed block, or an unknown edition.

### bindmark.editions.default_editions_text()

The package’s default `editions.yaml`, as text: a starting point for a project’s own.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.editions.heading_id(text)

The id the HTML build gives a heading with this text (Python-Markdown’s `toc`).

```pycon
>>> heading_id("How the *test* was run: `step 2`")
'how-the-test-was-run-step-2'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.editions.heading_of(line)

`(level, text, classes, id, attrs)` if the line is an ATX heading outside code.

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`int`](https://docs.python.org/3/builtins/functions.html#int), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`list`](https://docs.python.org/3/builtins/stdtypes.html#list), [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]]

### bindmark.editions.load_editions(editions=None)

Load and validate an editions mapping.

`None` is the package default; a mapping is validated and used; a path is read
as YAML.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.editions.parse_attrs(s)

Parse `{.cls #id key="v"}` contents into `(classes, id, attrs)`.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list), [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]

### bindmark.editions.parse_blocks(text, `*`, editions=None, source='<text>')

Parse Markdown into lines and role blocks, validating every class against the vocabulary.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### bindmark.editions.render_blocks(nodes, actions, `*`, fmt='html')

Render parsed blocks to Markdown for an edition’s `actions`.

`fmt='html'` writes Markdown meant for the HTML build (`<details>` and wrapper
divs with `markdown="1"`); `fmt='markdown'` writes plain Markdown (no wrappers,
collapse means inline).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.editions.resolve_actions(edition, editions=None)

The role-to-action mapping (plus `figures`) for an edition or a named output.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.editions.select_edition(text, edition='human', `*`, editions=None, fmt='html', source='<text>')

Return the Markdown of `text` as `edition` (an edition or a named output) sees it.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

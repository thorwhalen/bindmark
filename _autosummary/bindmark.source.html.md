# bindmark.source

Read chapters: Markdown files with optional YAML front matter.

```pycon
>>> meta, body = split_front_matter('---\ntitle: "A: b"\nvisibility: public\n---\n# Hi\n')
>>> meta['title'], body
('A: b', '# Hi\n')
>>> split_front_matter('# No front matter\n')
({}, '# No front matter\n')
>>> [line.code for line in iter_lines("a\n```\n# not a heading\n```\nb")]
[False, True, True, True, False]
>>> sorted(["ch10.md", "ch2.md", "ch1.md"], key=natural_key)
['ch1.md', 'ch2.md', 'ch10.md']
```

### Functions

| [`chapter_paths`](#bindmark.source.chapter_paths)(paths)     | Expand files and folders into an ordered list of chapter files.                         |
|---------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| [`iter_lines`](#bindmark.source.iter_lines)(text)         | Yield the lines of `text`, marking those that belong to fenced code.                    |
| [`natural_key`](#bindmark.source.natural_key)(name)        | A sort key that reads numbers as numbers: `ch2` before `ch10`.                          |
| [`order_chapters`](#bindmark.source.order_chapters)(paths)    | Chapter files in reading order.                                                         |
| [`read_chapter`](#bindmark.source.read_chapter)(path)       | Read one Markdown file into a [`Chapter`](#bindmark.source.Chapter). |
| [`split_front_matter`](#bindmark.source.split_front_matter)(text) | Split `text` into its YAML front matter (a dict) and the Markdown body.                 |

### Classes

| [`Chapter`](#bindmark.source.Chapter)(path[, meta, body])   | One chapter: where it lives, its front matter, its Markdown body.               |
|--------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`Line`](#bindmark.source.Line)(text[, code, lineno])    | One Markdown line; `code` is true inside a fenced code block (fences included). |

### *class* bindmark.source.Chapter(path, meta=dict(), body='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One chapter: where it lives, its front matter, its Markdown body.

#### *property* base_dir *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)*

The folder relative image and link targets are resolved against.

#### *property* stem *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The file name without extension, used for output names and anchors.

#### *property* summary *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The front-matter `summary`, else empty.

#### *property* title *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The front-matter title, else the first H1, else the file stem.

#### *property* visibility *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)*

The front-matter `visibility` (`public`, `public-after-scrub`, `private`), if any.

#### with_body(body)

A copy with another body.

* **Return type:**
  [`Chapter`](#bindmark.source.Chapter)

### *class* bindmark.source.Line(text, code=False, lineno=0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One Markdown line; `code` is true inside a fenced code block (fences included).

### bindmark.source.chapter_paths(paths)

Expand files and folders into an ordered list of chapter files.

A folder contributes its `*.md` files (not `README.md`, not names starting with
`_`) in reading order ([`order_chapters()`](#bindmark.source.order_chapters): front-matter `order`, then natural
name order); files are kept in the order given.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]

### bindmark.source.iter_lines(text)

Yield the lines of `text`, marking those that belong to fenced code.

The one place fenced code is recognised, so every filter agrees on what is code.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/typing.html#typing.Iterator)[[`Line`](#bindmark.source.Line)]

### bindmark.source.natural_key(name)

A sort key that reads numbers as numbers: `ch2` before `ch10`.

Each piece is `(0, number)` or `(1, text)`, so names that start with a number
and names that start with a letter still compare.

```pycon
>>> natural_key("Ch10-b.md")
[(1, 'ch'), (0, 10), (1, '-b.md')]
>>> sorted(["intro.md", "10-end.md", "2-mid.md"], key=natural_key)
['2-mid.md', '10-end.md', 'intro.md']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### bindmark.source.order_chapters(paths)

Chapter files in reading order.

A chapter whose front matter has a numeric `order` comes first, by that number;
the rest follow in natural name order (numbers as numbers, so `ch2` before
`ch10`). Ties keep natural name order.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]

### bindmark.source.read_chapter(path)

Read one Markdown file into a [`Chapter`](#bindmark.source.Chapter).

* **Return type:**
  [`Chapter`](#bindmark.source.Chapter)

### bindmark.source.split_front_matter(text)

Split `text` into its YAML front matter (a dict) and the Markdown body.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

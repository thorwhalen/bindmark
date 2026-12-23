# bindmark.agent

The agent edition: one plain Markdown file per chapter, an `llms.txt` index and an `llms-full.txt`.

Disclosure for an agent is by file: `llms.txt` (a title, a one-paragraph summary, a
list of links, after the llmstxt.org proposal), then one Markdown file per chapter
that starts with its summary, with figures described inline (caption, description and
a link to the image) instead of shown. Images are copied beside the edition, SVGs
cleaned by the same cut rules as the page, and every file is written through the
checked writer ([`bindmark.cut.write_checked()`](bindmark.cut.html.md#bindmark.cut.write_checked)).

### Functions

| [`agent_edition`](#bindmark.agent.agent_edition)(chapters, \*, out_dir, title[, ...])   | Write the agent edition of already-cut chapters into `out_dir`, removing nothing.           |
|-------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------|
| [`build_agent_edition`](#bindmark.agent.build_agent_edition)(paths, \*, out_dir, title)       | Write the agent edition to `out_dir`: `<stem>.md` per chapter, `llms.txt`, `llms-full.txt`. |
| [`chapter_markdown`](#bindmark.agent.chapter_markdown)(chapter, \*[, cut, ...])            | One chapter as the agent edition sees it, as plain Markdown.                                |
| [`llms_txt`](#bindmark.agent.llms_txt)(title, summary, entries)                    | An `llms.txt` index: `entries` are `(title, link, summary)` tuples.                         |

### bindmark.agent.agent_edition(chapters, `*`, out_dir, title, summary='', cut='full', editions=None)

Write the agent edition of already-cut chapters into `out_dir`, removing nothing.

[`build_agent_edition()`](#bindmark.agent.build_agent_edition) also clears what an earlier build left there.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.agent.build_agent_edition(paths, `*`, out_dir, title, summary='', cut='full', editions=None)

Write the agent edition to `out_dir`: `<stem>.md` per chapter, `llms.txt`, `llms-full.txt`.

A public build removes the files an earlier build left there ([`bindmark.output`](bindmark.output.html.md#module-bindmark.output)).

Returns `{'chapters': [paths], 'llms_txt': path, 'llms_full': path, 'skipped': [paths]}`,
and `'removed'` and `'leftovers'` as [`bindmark.output.fill_folder()`](bindmark.output.html.md#bindmark.output.fill_folder) gives them.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.agent.chapter_markdown(chapter, `*`, cut='full', editions=None, edition='agent', out_dir=None)

One chapter as the agent edition sees it, as plain Markdown.

`out_dir` is where the file will be written: figure images are copied to its
`figures/` folder and linked from there, so the edition is self-contained.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.agent.llms_txt(title, summary, entries)

An `llms.txt` index: `entries` are `(title, link, summary)` tuples.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

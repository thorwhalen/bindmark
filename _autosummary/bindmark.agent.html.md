# bindmark.agent

The agent edition: one plain Markdown file per chapter, an `llms.txt` index and an `llms-full.txt`.

Disclosure for an agent is by file: `llms.txt` (a title, a one-paragraph summary, a
list of links, after the llmstxt.org proposal), then one Markdown file per chapter
that starts with its summary, with figures described inline (caption, description and
a link to the image) instead of shown. Images are copied beside the edition, SVGs
cleaned by the same cut rules as the page, and every file is written through the
checked writer ([`bindmark.cut.write_checked()`](bindmark.cut.html.md#bindmark.cut.write_checked)).

### Functions

| [`agent_edition`](#bindmark.agent.agent_edition)(chapters, \*, out_dir, title[, ...])   | Write the agent edition of already-cut chapters; see [`build_agent_edition()`](#bindmark.agent.build_agent_edition).   |
|-------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------|
| [`build_agent_edition`](#bindmark.agent.build_agent_edition)(paths, \*, out_dir, title)       | Write the agent edition to `out_dir`: `<stem>.md` per chapter, `llms.txt`, `llms-full.txt`.                                    |
| [`chapter_markdown`](#bindmark.agent.chapter_markdown)(chapter, \*[, cut, ...])            | One chapter as the agent edition sees it, as plain Markdown.                                                                   |
| [`llms_txt`](#bindmark.agent.llms_txt)(title, summary, entries)                    | An `llms.txt` index: `entries` are `(title, link, summary)` tuples.                                                            |

### bindmark.agent.agent_edition(chapters, `*`, out_dir, title, summary='', cut='full', editions=None)

Write the agent edition of already-cut chapters; see [`build_agent_edition()`](#bindmark.agent.build_agent_edition).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.agent.build_agent_edition(paths, `*`, out_dir, title, summary='', cut='full', editions=None)

Write the agent edition to `out_dir`: `<stem>.md` per chapter, `llms.txt`, `llms-full.txt`.

Returns `{'chapters': [paths], 'llms_txt': path, 'llms_full': path, 'skipped': [paths]}`.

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

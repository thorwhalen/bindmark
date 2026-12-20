# bindmark.tools

The command surface: plain functions, JSON-ready arguments in, JSON-ready results out.

This module is the single list of operations the CLI dispatches (`_dispatch_funcs`);
an MCP or HTTP surface would reference the same functions by name. It knows nothing
about any of those surfaces.

### Functions

| [`build`](#bindmark.tools.build)(\*paths[, out_dir, title, subtitle, ...])   | Build chapter pages, the book page, the agent edition (llms.txt) and the print page.               |
|----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------|
| [`cut`](#bindmark.tools.cut)(path, \*[, cut, out])                         | Print (or write to --out) one chapter as the given cut sees it: front matter kept, spans resolved. |
| [`lint`](#bindmark.tools.lint)(\*paths[, thresholds, editions, theme, ...]) | Lint chapters: figure density on the human-visible words, figure records, markers, roles.          |

### bindmark.tools.build(\*paths, out_dir=None, title=None, subtitle='', summary='', cut='full', outputs='chapters,book,agent,print', theme=None, editions=None)

Build chapter pages, the book page, the agent edition (llms.txt) and the print page.

PATHS are chapter files or folders. –cut public strips private spans and fails closed.
–outputs is a comma-separated subset. –theme is a tokens file (.yaml/.json) or a
CSS file; –editions an editions.yaml. Output goes to build/<cut>/<edition> by default.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.tools.cut(path, `*`, cut='public', out=None)

Print (or write to –out) one chapter as the given cut sees it: front matter kept, spans resolved.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### bindmark.tools.lint(\*paths, thresholds=None, editions=None, theme=None, profile=None, as_json=False)

Lint chapters: figure density on the human-visible words, figure records, markers, roles.

Warnings never block a build. –thresholds is a YAML file overriding the defaults;
–theme the tokens figures may use. –profile report measures an ordinary report or page
(folds, tables and diagrams as visuals, opening paragraph, links, no book checks); the
default is book. –as-json prints the report (ok, counts, chapters, findings).

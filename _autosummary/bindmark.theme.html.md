# bindmark.theme

Themes: one set of colour tokens that styles both the page and every SVG figure.

A theme is a set of light and dark colour tokens, font stacks, and a stylesheet
written only against `var(--token)`. The page’s `:root` block and the `<style>`
block each SVG figure carries are generated from the same tokens. The SVG rules read
`var(--token, #hex)`: inlined in a page, the page’s tokens win, so `theme=`
restyles every figure, even one drawn with another theme; opened alone, the hex
fallback applies. Rules are scoped under the SVG’s root class (as opsward’s svgkit
does), so two figures inlined in one page cannot restyle each other, and both the
reader’s `prefers-color-scheme` and an explicit `data-theme` are respected.

A theme can come from a tokens file (YAML or JSON) whose keys are all optional:

```default
light: {c1: "#7a3cff"}      # merged over the default tokens
dark:  {c1: "#a98bff"}
fonts: {body: "Georgia, serif"}
css: my-book.css            # a path beside this file, or inline CSS: added after the default
replace_css: false          # true: the css above replaces the default stylesheet
```

A theme’s `css` extends the default stylesheet (it comes after it, so its rules win)
unless `replace_css` is true; a project states only what differs.

```pycon
>>> theme = default_theme()
>>> ':root' in theme.stylesheet() and '.bm .c1{fill:var(--c1, #0d5bd5)}' in theme.svg_style()
True
>>> resolve_theme(None) == theme
True
```

### Module Attributes

| [`SERIES`](#bindmark.theme.SERIES)     | Token names of the categorical colours; figures use classes `c1`.                          |
|-------------------------------------------------------------|--------------------------------------------------------------------------------------------|
| [`SVG_SCOPE`](#bindmark.theme.SVG_SCOPE)  | The class on a figure's root `<svg>` that scopes its style block.                          |
| [`SVG_TOKENS`](#bindmark.theme.SVG_TOKENS) | Tokens every figure rule may read (the series colours come on top, as the theme has them). |
| [`LABEL_SIZE`](#bindmark.theme.LABEL_SIZE) | A figure's text size, in px.                                                               |
| [`SMALL_SIZE`](#bindmark.theme.SMALL_SIZE) | The `.t-small` size, in px.                                                                |
| [`SVG_RULES`](#bindmark.theme.SVG_RULES)  | A figure's fixed rules, in `svgtype`'s form (`"$name"` reads a token).                     |

### Functions

| [`default_theme`](#bindmark.theme.default_theme)()        | The built-in theme: cool neutrals, six categorical colours (checked for colour blindness), a phone-first column.   |
|-------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------|
| [`load_theme`](#bindmark.theme.load_theme)(path)       | A theme from a tokens file (`.yaml`, `.yml`, `.json`) or a stylesheet (`.css`).                                    |
| [`resolve_theme`](#bindmark.theme.resolve_theme)([theme]) | Turn a `theme=` argument into a [`Theme`](#bindmark.theme.Theme).                            |

### Classes

| [`Theme`](#bindmark.theme.Theme)([light, dark, fonts, css, head, ...])   | Colour tokens, font stacks and a token-only stylesheet.   |
|------------------------------------------------------------------------------------------------|-----------------------------------------------------------|

### bindmark.theme.LABEL_SIZE *= 12.0*

A figure’s text size, in px.

### bindmark.theme.SERIES *= ('c1', 'c2', 'c3', 'c4', 'c5', 'c6')*

Token names of the categorical colours; figures use classes `c1`.. (fill) and `s1`.. (stroke).

### bindmark.theme.SMALL_SIZE *= 10.5*

The `.t-small` size, in px.

### bindmark.theme.SVG_RULES *= {'.bg': {'fill': '$bg'}, '.box': {'fill': '$surface', 'stroke': '$fg', 'stroke-width': '1.2'}, '.fg': {'fill': '$fg'}, '.muted': {'fill': '$muted'}, '.rule': {'stroke': '$rule'}, '.stroke': {'stroke': '$fg'}, '.stroke-muted': {'stroke': '$muted'}, '.t-head': {'font-size': '13.5px', 'font-weight': '600'}, '.t-small': {'font-size': '10.5px'}}*

A figure’s fixed rules, in `svgtype`’s form (`"$name"` reads a token).

### bindmark.theme.SVG_SCOPE *= 'bm'*

The class on a figure’s root `<svg>` that scopes its style block.

### bindmark.theme.SVG_TOKENS *= ('bg', 'surface', 'fg', 'muted', 'rule')*

Tokens every figure rule may read (the series colours come on top, as the theme has them).

### *class* bindmark.theme.Theme(light=<factory>, dark=<factory>, fonts=<factory>, css='', head='', measure='68ch', replace_css=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Colour tokens, font stacks and a token-only stylesheet.

`css` is added after the default stylesheet, so it states only what differs;
with `replace_css=True` it replaces the default instead. `head` is extra HTML
for the page’s `<head>` (for example a font link). It is empty by default so a
built page makes no network request.

#### colours()

Every colour value of the theme, lower-cased (for the figure colour check).

* **Return type:**
  [`set`](https://docs.python.org/3/builtins/stdtypes.html#set)

#### root_css()

The `:root` custom properties, light by default, dark on preference or `data-theme`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### stylesheet()

The full page stylesheet: generated tokens, the default CSS, then the theme’s CSS.

With `replace_css` the theme’s CSS stands in for the default.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### svg_style(scope='bm')

The `<style>` block a figure carries, every rule under `.{scope}`.

Built by `svgtype.style_block` from [`SVG_RULES`](#bindmark.theme.SVG_RULES) and this theme’s
tokens: each rule reads `var(--token, #hex)`, so a page’s tokens win over the
fallback; dark mode follows `prefers-color-scheme` and a forced
`data-theme="dark"` / `"light"` on the figure’s root.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### with_css(css, `*`, replace_default=False)

A copy of this theme whose stylesheet adds `css` (or replaces the default with it).

* **Return type:**
  [`Theme`](#bindmark.theme.Theme)

### bindmark.theme.default_theme()

The built-in theme: cool neutrals, six categorical colours (checked for colour blindness), a phone-first column.

* **Return type:**
  [`Theme`](#bindmark.theme.Theme)

### bindmark.theme.load_theme(path)

A theme from a tokens file (`.yaml`, `.yml`, `.json`) or a stylesheet (`.css`).

A `.css` file is added after the default stylesheet; to replace the default, use
a tokens file with `css:` and `replace_css: true`.

* **Return type:**
  [`Theme`](#bindmark.theme.Theme)

### bindmark.theme.resolve_theme(theme=None)

Turn a `theme=` argument into a [`Theme`](#bindmark.theme.Theme).

`None` is the built-in theme; a [`Theme`](#bindmark.theme.Theme) is used as is; a path is a tokens
file or a stylesheet ([`load_theme()`](#bindmark.theme.load_theme)).

* **Return type:**
  [`Theme`](#bindmark.theme.Theme)

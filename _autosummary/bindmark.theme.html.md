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
css: my-book.css            # a token-only stylesheet: a path beside this file, or inline CSS
```

```pycon
>>> theme = default_theme()
>>> ':root' in theme.stylesheet() and '.bm .c1{fill:var(--c1, #2a78d6)}' in theme.svg_style()
True
>>> resolve_theme(None) == theme
True
```

### Module Attributes

| [`SERIES`](#bindmark.theme.SERIES)    | Token names of the categorical colours; figures use classes `c1`.   |
|------------------------------------------------------------|---------------------------------------------------------------------|
| [`SVG_SCOPE`](#bindmark.theme.SVG_SCOPE) | The class on a figure's root `<svg>` that scopes its style block.   |

### Functions

| [`default_theme`](#bindmark.theme.default_theme)()        | The built-in theme: cool neutrals, three validated categorical colours, a phone-first column.   |
|-------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------|
| [`load_theme`](#bindmark.theme.load_theme)(path)       | A theme from a tokens file (`.yaml`, `.yml`, `.json`) or a stylesheet (`.css`).                 |
| [`resolve_theme`](#bindmark.theme.resolve_theme)([theme]) | Turn a `theme=` argument into a [`Theme`](#bindmark.theme.Theme).         |

### Classes

| [`Theme`](#bindmark.theme.Theme)([light, dark, fonts, css, head, measure])   | Colour tokens, font stacks and a token-only stylesheet.   |
|----------------------------------------------------------------------------------------------------|-----------------------------------------------------------|

### bindmark.theme.SERIES *= ('c1', 'c2', 'c3')*

Token names of the categorical colours; figures use classes `c1`.. (fill) and `s1`.. (stroke).

### bindmark.theme.SVG_SCOPE *= 'bm'*

The class on a figure’s root `<svg>` that scopes its style block.

### *class* bindmark.theme.Theme(light=<factory>, dark=<factory>, fonts=<factory>, css='', head='', measure='68ch')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Colour tokens, font stacks and a token-only stylesheet.

`head` is extra HTML for the page’s `<head>` (for example a font link). It is
empty by default so a built page makes no network request.

#### colours()

Every colour value of the theme, lower-cased (for the figure colour check).

* **Return type:**
  [`set`](https://docs.python.org/3/builtins/stdtypes.html#set)

#### root_css()

The `:root` custom properties, light by default, dark on preference or `data-theme`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### stylesheet()

The full page stylesheet: generated tokens, then the theme’s CSS.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### svg_style(scope='bm')

The `<style>` block a figure carries, every rule under `.{scope}`.

Each rule reads `var(--token, #hex)`, so a page’s tokens win over the fallback.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### with_css(css)

A copy of this theme with another token-only stylesheet.

* **Return type:**
  [`Theme`](#bindmark.theme.Theme)

### bindmark.theme.default_theme()

The built-in theme: cool neutrals, three validated categorical colours, a phone-first column.

* **Return type:**
  [`Theme`](#bindmark.theme.Theme)

### bindmark.theme.load_theme(path)

A theme from a tokens file (`.yaml`, `.yml`, `.json`) or a stylesheet (`.css`).

* **Return type:**
  [`Theme`](#bindmark.theme.Theme)

### bindmark.theme.resolve_theme(theme=None)

Turn a `theme=` argument into a [`Theme`](#bindmark.theme.Theme).

`None` is the built-in theme; a [`Theme`](#bindmark.theme.Theme) is used as is; a path is a tokens
file or a stylesheet ([`load_theme()`](#bindmark.theme.load_theme)).

* **Return type:**
  [`Theme`](#bindmark.theme.Theme)

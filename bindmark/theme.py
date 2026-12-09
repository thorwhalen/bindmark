"""Themes: one set of colour tokens that styles both the page and every SVG figure.

A theme is a set of light and dark colour tokens, three font stacks, and a stylesheet
written only against ``var(--token)``. The page's ``:root`` block and the ``<style>``
block each SVG figure carries are both generated from the same tokens, so a figure
themes itself in light and dark whether it is inlined in a chapter or opened alone,
and the two can never drift apart.

>>> theme = default_theme()
>>> ':root' in theme.stylesheet() and '.c1' in theme.svg_style()
True
>>> resolve_theme(None) == theme
True
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import lru_cache
from importlib.resources import files
from pathlib import Path
from types import MappingProxyType
from typing import Mapping, Union

LIGHT_TOKENS = MappingProxyType(
    {
        "bg": "#f5f7f8",
        "surface": "#ffffff",
        "fg": "#16202a",
        "muted": "#5a6672",
        "rule": "#d5dce2",
        "code-bg": "#eef2f5",
        "c1": "#2a78d6",
        "c2": "#eb6834",
        "c3": "#1baf7a",
        "good": "#1f7a3a",
        "warn": "#9a6400",
        "bad": "#b42318",
    }
)

DARK_TOKENS = MappingProxyType(
    {
        "bg": "#0f151b",
        "surface": "#161e26",
        "fg": "#e8edf1",
        "muted": "#9aa7b3",
        "rule": "#2a3642",
        "code-bg": "#1c2631",
        "c1": "#3987e5",
        "c2": "#d95926",
        "c3": "#199e70",
        "good": "#4cc26f",
        "warn": "#e0a84a",
        "bad": "#f07067",
    }
)

FONTS = MappingProxyType(
    {
        "display": '"IBM Plex Sans Condensed", "Arial Narrow", system-ui, sans-serif',
        "body": '"Literata", Georgia, "Times New Roman", serif',
        "mono": '"IBM Plex Mono", ui-monospace, Menlo, monospace',
    }
)

SERIES = ("c1", "c2", "c3")
"""Token names of the categorical colours; charts and figures use classes ``c1``.. (fill) and ``s1``.. (stroke)."""


@lru_cache(maxsize=1)
def _default_css() -> str:
    return files("bindmark").joinpath("data", "book.css").read_text(encoding="utf-8")


@dataclass(frozen=True)
class Theme:
    """Colour tokens, font stacks and a token-only stylesheet.

    ``head`` is extra HTML for the page's ``<head>`` (for example a font link). It is
    empty by default so a built page makes no network request.
    """

    light: Mapping[str, str] = field(default_factory=lambda: dict(LIGHT_TOKENS))
    dark: Mapping[str, str] = field(default_factory=lambda: dict(DARK_TOKENS))
    fonts: Mapping[str, str] = field(default_factory=lambda: dict(FONTS))
    css: str = ""
    head: str = ""
    measure: str = "68ch"

    def _vars(self, tokens: Mapping[str, str]) -> str:
        return " ".join(f"--{k}: {v};" for k, v in tokens.items())

    def root_css(self) -> str:
        """The ``:root`` custom properties, light by default, dark on preference or ``data-theme``."""
        fonts = " ".join(f"--font-{k}: {v};" for k, v in self.fonts.items())
        dark = self._vars(self.dark) + " color-scheme: dark;"
        return (
            f":root {{ {self._vars(self.light)} {fonts} --measure: {self.measure}; }}\n"
            f'@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ {dark} }} }}\n'
            f':root[data-theme="dark"] {{ {dark} }}\n'
        )

    def stylesheet(self) -> str:
        """The full page stylesheet: generated tokens, then the theme's CSS."""
        return self.root_css() + (self.css or _default_css())

    def svg_style(self) -> str:
        """The ``<style>`` block a standalone SVG figure carries, generated from the same tokens."""

        def rules(t: Mapping[str, str]) -> str:
            out = [
                f".fg{{fill:{t['fg']}}}.muted{{fill:{t['muted']}}}",
                f".stroke{{stroke:{t['fg']}}}.stroke-muted{{stroke:{t['muted']}}}.rule{{stroke:{t['rule']}}}",
                f".box{{fill:{t['surface']};stroke:{t['fg']};stroke-width:1.2}}.bg{{fill:{t['bg']}}}",
            ]
            for s in SERIES:
                if s in t:
                    n = s[1:]
                    out.append(f".c{n}{{fill:{t[s]}}}.s{n}{{stroke:{t[s]}}}")
            return "".join(out)

        return (
            "<style>\n"
            + rules(self.light)
            + "\n"
            + f"text{{font-family:{self.fonts['display']};font-size:12px}}"
            + ".t-small{font-size:10.5px}.t-head{font-size:13.5px;font-weight:600}\n"
            + "@media (prefers-color-scheme:dark){"
            + rules(self.dark)
            + "}\n</style>"
        )

    def with_css(self, css: str) -> "Theme":
        """A copy of this theme with another token-only stylesheet."""
        return replace(self, css=css)


@lru_cache(maxsize=1)
def default_theme() -> Theme:
    """The built-in theme: cool neutrals, three validated categorical colours, a phone-first column."""
    return Theme()


ThemeSpec = Union[Theme, str, Path, None]


def resolve_theme(theme: ThemeSpec = None) -> Theme:
    """Turn a ``theme=`` argument into a :class:`Theme`.

    ``None`` is the built-in theme; a :class:`Theme` is used as is; a path to a ``.css``
    file replaces the stylesheet and keeps the default tokens (the file may redefine
    any ``--token`` in its own ``:root`` block, which comes later and wins).
    """
    if theme is None:
        return default_theme()
    if isinstance(theme, Theme):
        return theme
    path = Path(theme)
    if not path.is_file():
        raise FileNotFoundError(f"theme stylesheet not found: {path}")
    return default_theme().with_css(path.read_text(encoding="utf-8"))

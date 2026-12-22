# SPDX-License-Identifier: MIT
"""Themes: one set of colour tokens that styles both the page and every SVG figure.

A theme is a set of light and dark colour tokens, font stacks, and a stylesheet
written only against ``var(--token)``. The page's ``:root`` block and the ``<style>``
block each SVG figure carries are generated from the same tokens. The SVG rules read
``var(--token, #hex)``: inlined in a page, the page's tokens win, so ``theme=``
restyles every figure, even one drawn with another theme; opened alone, the hex
fallback applies. Rules are scoped under the SVG's root class (as opsward's svgkit
does), so two figures inlined in one page cannot restyle each other, and both the
reader's ``prefers-color-scheme`` and an explicit ``data-theme`` are respected.

A theme can come from a tokens file (YAML or JSON) whose keys are all optional::

    light: {c1: "#7a3cff"}      # merged over the default tokens
    dark:  {c1: "#a98bff"}
    fonts: {body: "Georgia, serif"}
    css: my-book.css            # a path beside this file, or inline CSS: added after the default
    replace_css: false          # true: the css above replaces the default stylesheet

A theme's ``css`` extends the default stylesheet (it comes after it, so its rules win)
unless ``replace_css`` is true; a project states only what differs.

>>> theme = default_theme()
>>> ':root' in theme.stylesheet() and '.bm .c1{fill:var(--c1, #2a78d6)}' in theme.svg_style()
True
>>> resolve_theme(None) == theme
True
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from functools import lru_cache
from importlib.resources import files
from pathlib import Path
from types import MappingProxyType
from typing import Mapping, Union

from svgtype import style_block

import yaml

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
        "c4": "#812ee2",
        "c5": "#cc9400",
        "c6": "#c541a2",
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
        "c4": "#c0a8ff",
        "c5": "#f0dc7a",
        "c6": "#ff7ab0",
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

SERIES = ("c1", "c2", "c3", "c4", "c5", "c6")
"""Token names of the categorical colours; figures use classes ``c1``.. (fill) and ``s1``.. (stroke)."""

SVG_SCOPE = "bm"
"""The class on a figure's root ``<svg>`` that scopes its style block."""
#: Tokens every figure rule may read (the series colours come on top, as the theme has them).
SVG_TOKENS = ("bg", "surface", "fg", "muted", "rule")
LABEL_SIZE = 12.0
"""A figure's text size, in px."""
SMALL_SIZE = 10.5
"""The ``.t-small`` size, in px."""
#: A figure's fixed rules, in ``svgtype``'s form (``"$name"`` reads a token).
SVG_RULES = {
    ".t-small": {"font-size": f"{SMALL_SIZE:g}px"},
    ".t-head": {"font-size": "13.5px", "font-weight": "600"},
    ".fg": {"fill": "$fg"},
    ".muted": {"fill": "$muted"},
    ".stroke": {"stroke": "$fg"},
    ".stroke-muted": {"stroke": "$muted"},
    ".rule": {"stroke": "$rule"},
    ".box": {"fill": "$surface", "stroke": "$fg", "stroke-width": "1.2"},
    ".bg": {"fill": "$bg"},
}


@lru_cache(maxsize=1)
def _default_css() -> str:
    return files("bindmark").joinpath("data", "book.css").read_text(encoding="utf-8")


@dataclass(frozen=True)
class Theme:
    """Colour tokens, font stacks and a token-only stylesheet.

    ``css`` is added after the default stylesheet, so it states only what differs;
    with ``replace_css=True`` it replaces the default instead. ``head`` is extra HTML
    for the page's ``<head>`` (for example a font link). It is empty by default so a
    built page makes no network request.
    """

    light: Mapping[str, str] = field(default_factory=lambda: dict(LIGHT_TOKENS))
    dark: Mapping[str, str] = field(default_factory=lambda: dict(DARK_TOKENS))
    fonts: Mapping[str, str] = field(default_factory=lambda: dict(FONTS))
    css: str = ""
    head: str = ""
    measure: str = "68ch"
    replace_css: bool = False

    def __post_init__(self):
        """A theme written for three series still has six: the missing series tokens come from the defaults."""
        for name, defaults in (("light", LIGHT_TOKENS), ("dark", DARK_TOKENS)):
            tokens = dict(getattr(self, name))
            object.__setattr__(
                self, name, {**{k: defaults[k] for k in SERIES}, **tokens}
            )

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
        """The full page stylesheet: generated tokens, the default CSS, then the theme's CSS.

        With ``replace_css`` the theme's CSS stands in for the default.
        """
        if self.replace_css and self.css:
            return self.root_css() + self.css
        return self.root_css() + _default_css() + (f"\n{self.css}" if self.css else "")

    def colours(self) -> set:
        """Every colour value of the theme, lower-cased (for the figure colour check)."""
        return {v.lower() for v in (*self.light.values(), *self.dark.values())}

    def svg_style(self, scope: str = SVG_SCOPE) -> str:
        """The ``<style>`` block a figure carries, every rule under ``.{scope}``.

        Built by ``svgtype.style_block`` from :data:`SVG_RULES` and this theme's
        tokens: each rule reads ``var(--token, #hex)``, so a page's tokens win over the
        fallback; dark mode follows ``prefers-color-scheme`` and a forced
        ``data-theme="dark"`` / ``"light"`` on the figure's root.
        """
        series = [n for n in SERIES if n in self.light and n in self.dark]
        names = (*SVG_TOKENS, *series)
        rules = {
            "text": {
                "font-family": f"var(--font-display, {self.fonts['display']})",
                "font-size": f"{LABEL_SIZE:g}px",
            },
            **SVG_RULES,
            **{f".c{n[1:]}": {"fill": f"${n}"} for n in series},
            **{f".s{n[1:]}": {"stroke": f"${n}"} for n in series},
        }
        return style_block(
            scope,
            tokens={
                "light": {k: self.light[k] for k in names},
                "dark": {k: self.dark[k] for k in names},
            },
            rules=rules,
            var_prefix="",
        )

    def with_css(self, css: str, *, replace_default: bool = False) -> "Theme":
        """A copy of this theme whose stylesheet adds ``css`` (or replaces the default with it)."""
        return replace(self, css=css, replace_css=replace_default)


@lru_cache(maxsize=1)
def default_theme() -> Theme:
    """The built-in theme: cool neutrals, six categorical colours (checked for colour blindness), a phone-first column."""
    return Theme()


def load_theme(path: Union[str, Path]) -> Theme:
    """A theme from a tokens file (``.yaml``, ``.yml``, ``.json``) or a stylesheet (``.css``).

    A ``.css`` file is added after the default stylesheet; to replace the default, use
    a tokens file with ``css:`` and ``replace_css: true``.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"theme file not found: {path}")
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".css":
        return default_theme().with_css(text)
    data = (json.loads(text) if path.suffix == ".json" else yaml.safe_load(text)) or {}
    keys = {"light", "dark", "fonts", "css", "replace_css", "head", "measure"}
    unknown = set(data) - keys
    if unknown:
        raise ValueError(f"{path}: unknown theme keys {sorted(unknown)}")
    css = data.get("css") or ""
    if css and "{" not in css:  # a path, relative to the tokens file
        css = (path.parent / css).read_text(encoding="utf-8")
    d = default_theme()
    return Theme(
        light={**d.light, **(data.get("light") or {})},
        dark={**d.dark, **(data.get("dark") or {})},
        fonts={**d.fonts, **(data.get("fonts") or {})},
        css=css,
        head=data.get("head", ""),
        measure=data.get("measure", d.measure),
        replace_css=bool(data.get("replace_css", False)),
    )


ThemeSpec = Union[Theme, str, Path, None]


def resolve_theme(theme: ThemeSpec = None) -> Theme:
    """Turn a ``theme=`` argument into a :class:`Theme`.

    ``None`` is the built-in theme; a :class:`Theme` is used as is; a path is a tokens
    file or a stylesheet (:func:`load_theme`).
    """
    if theme is None:
        return default_theme()
    if isinstance(theme, Theme):
        return theme
    return load_theme(theme)

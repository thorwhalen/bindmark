# SPDX-License-Identifier: MIT
"""Small SVG chart makers that follow the theme.

Every function returns an SVG string with a viewBox, ``role="img"`` and an
``aria-label``, direct labels (identity never by colour alone), one axis, and the
theme's style block, scoped under the root class ``bm`` and written as
``var(--token, #hex)``: the file themes itself in light and dark when opened alone, and
takes the page's tokens when inlined, so a book's ``theme=`` restyles it. Series are numbered (1, 2, 3) and map to the
theme's categorical colours; ``None`` is the muted colour.

>>> svg = bar_chart([("north", 25, 1), ("south", 4, 2)], title="Open items", unit="items")
>>> svg.startswith("<svg") and 'aria-label="Open items"' in svg
True
"""

from __future__ import annotations

import math
import numbers
from html import escape
from typing import Optional, Sequence

from bindmark.theme import SERIES, SVG_SCOPE, ThemeSpec, resolve_theme

ARROW_DEFS = (
    '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
    'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="fg"/></marker></defs>'
)
"""An arrowhead marker for diagram lines (``marker-end="url(#arrow)"``)."""


def series_class(series: Optional[int], *, kind: str = "fill") -> str:
    """The class for a series number: ``c1``.. for fills, ``s1``.. for strokes, ``muted`` for ``None``."""
    if series is None:
        return "muted" if kind == "fill" else "stroke-muted"
    if (
        isinstance(series, bool)
        or not isinstance(series, numbers.Integral)
        or not 1 <= series <= len(SERIES)
    ):
        raise ValueError(
            f"series must be a whole number 1..{len(SERIES)} or None, not {series!r}"
        )
    return f"{'c' if kind == 'fill' else 's'}{int(series)}"


def svg_open(width: int, height: int, *, title: str, theme: ThemeSpec = None) -> str:
    """The opening of a themed SVG: root element (class ``bm``), style block, title heading."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" class="{SVG_SCOPE}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{escape(title)}">\n{resolve_theme(theme).svg_style()}\n'
        f'<text x="0" y="16" class="fg t-head">{escape(title)}</text>'
    )


def _references(reference) -> list[tuple]:
    """``reference`` as a list of ``(value, label)``: one pair or a list of pairs, checked."""
    if reference is None:
        return []
    try:
        pairs = [reference] if _is_pair(reference) else list(reference)
    except TypeError:
        pairs = [None]
    if not all(_is_pair(p) for p in pairs):
        raise ValueError(
            f"reference must be (value, label) or a list of them, with a finite value "
            f"of 0 or more, not {reference!r}"
        )
    return [(p[0], p[1]) for p in pairs]


def _is_pair(x) -> bool:
    return (
        isinstance(x, (tuple, list))
        and len(x) == 2
        and isinstance(x[0], numbers.Real)
        and not isinstance(x[0], bool)
        and math.isfinite(x[0])
        and x[0] >= 0
    )


def bar_chart(
    rows: Sequence[tuple],
    *,
    title: str,
    unit: str = "",
    theme: ThemeSpec = None,
    width: int = 640,
    bar_h: int = 18,
    gap: int = 8,
    label_w: int = 150,
    reference: Optional[Sequence] = None,
) -> str:
    """Horizontal bars on one linear scale from 0: ``rows`` are ``(label, value, series)``.

    ``reference`` draws a limit (a budget, a target) as a labelled vertical rule across the
    plot, never as a bar: one ``(value, label)`` or a list of them. The scale grows to include it.

    >>> svg = bar_chart([("a", 3, 1)], title="t", reference=(5, "budget"))
    >>> "budget" in svg and "<line" in svg
    True
    """
    references = _references(reference)
    vmax = max([v for _, v, _ in rows] + [v for v, _ in references], default=0) or 1
    plot_w = width - label_w - 60
    top = 46 if references else 34
    h = top + len(rows) * (bar_h + gap) + 10
    out = [svg_open(width, h, title=title, theme=theme)]
    for value, text in references:
        x = label_w + round(value / vmax * plot_w)
        anchor = (
            "end" if value / vmax > 0.8 else "middle"
        )  # a long label stays on the canvas
        out.append(
            f'<line x1="{x}" y1="{top - 6}" x2="{x}" y2="{h - 6}" class="stroke-muted" '
            f'stroke-width="1.5" stroke-dasharray="4 3"/>'
        )
        out.append(
            f'<text x="{x}" y="{top - 10}" text-anchor="{anchor}" class="muted t-small">'
            f"{escape(str(text))} {value:g}</text>"
        )
    for i, (label, v, series) in enumerate(rows):
        y = top + i * (bar_h + gap)
        w = max(2, round(v / vmax * plot_w))
        ty = f"{y + bar_h * 0.72:.1f}"
        out.append(
            f'<text x="{label_w - 8}" y="{ty}" text-anchor="end" class="fg">{escape(str(label))}</text>'
        )
        out.append(
            f'<rect x="{label_w}" y="{y}" width="{w}" height="{bar_h}" rx="3" class="{series_class(series)}"/>'
        )
        suffix = f" {escape(unit)}" if unit and i == 0 else ""
        out.append(
            f'<text x="{label_w + w + 6}" y="{ty}" class="muted">{v}{suffix}</text>'
        )
    out.append("</svg>")
    return "\n".join(out)


def timeline(
    events: Sequence[tuple],
    *,
    title: str,
    theme: ThemeSpec = None,
    width: int = 640,
    row_h: int = 30,
) -> str:
    """A vertical dated list on a rail: ``events`` are ``(date, label, series)``, sorted by date."""
    events = sorted(events, key=lambda e: str(e[0]))
    top = 34
    h = top + len(events) * row_h + 6
    rail_x = 92
    out = [
        svg_open(width, h, title=title, theme=theme),
        f'<line x1="{rail_x}" y1="{top - 4}" x2="{rail_x}" y2="{h - 8}" class="stroke-muted" stroke-width="1.5"/>',
    ]
    for i, (date, label, series) in enumerate(events):
        y = top + i * row_h + 10
        out.append(
            f'<text x="{rail_x - 12}" y="{y + 4}" text-anchor="end" class="muted t-small">{escape(str(date))}</text>'
        )
        out.append(
            f'<circle cx="{rail_x}" cy="{y}" r="5" class="{series_class(series)}"/>'
        )
        out.append(
            f'<text x="{rail_x + 14}" y="{y + 4}" class="fg">{escape(str(label))}</text>'
        )
    out.append("</svg>")
    return "\n".join(out)

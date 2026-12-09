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
    if not 1 <= int(series) <= len(SERIES):
        raise ValueError(f"series must be 1..{len(SERIES)} or None, not {series!r}")
    return f"{'c' if kind == 'fill' else 's'}{int(series)}"


def svg_open(width: int, height: int, *, title: str, theme: ThemeSpec = None) -> str:
    """The opening of a themed SVG: root element (class ``bm``), style block, title heading."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" class="{SVG_SCOPE}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{escape(title)}">\n{resolve_theme(theme).svg_style()}\n'
        f'<text x="0" y="16" class="fg t-head">{escape(title)}</text>'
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
) -> str:
    """Horizontal bars on one linear scale from 0: ``rows`` are ``(label, value, series)``."""
    vmax = max((v for _, v, _ in rows), default=0) or 1
    plot_w = width - label_w - 60
    top = 34
    h = top + len(rows) * (bar_h + gap) + 10
    out = [svg_open(width, h, title=title, theme=theme)]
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

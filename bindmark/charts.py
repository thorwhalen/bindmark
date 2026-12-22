# SPDX-License-Identifier: MIT
"""Small SVG chart makers that follow the theme.

Every function returns an SVG string with a viewBox, ``role="img"`` and an
``aria-label``, direct labels (identity never by colour alone), one axis, and the
theme's style block, scoped under the root class ``bm`` and written as
``var(--token, #hex)``: the file themes itself in light and dark when opened alone, and
takes the page's tokens when inlined, so a book's ``theme=`` restyles it. Series are numbered (1..6) and map to the
theme's categorical colours; ``None`` is the muted colour.

>>> svg = bar_chart([("north", 25, 1), ("south", 4, 2)], title="Open items", unit="items")
>>> svg.startswith("<svg") and 'aria-label="Open items"' in svg
True
"""

from __future__ import annotations

import math
import numbers
import unicodedata
from html import escape
from typing import Mapping, Optional, Sequence

from svgtype import text_width

from bindmark.theme import (
    LABEL_SIZE,
    SERIES,
    SMALL_SIZE,
    SVG_SCOPE,
    ThemeSpec,
    resolve_theme,
)

ARROW_DEFS = (
    '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
    'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="fg"/></marker></defs>'
)
"""An arrowhead marker for diagram lines (``marker-end="url(#arrow)"``)."""


LEGEND_X0 = 8
LEGEND_SWATCH = 10
LEGEND_ROW_H = 18
LEGEND_GAP = 16
LABEL_FLOOR = 0.75  # how far a long label may shrink before it is cut


def _adds_no_width(ch: str) -> bool:
    """Whether ``ch`` is drawn on the letter before it (an accent, a vowel mark, a joiner)."""
    return unicodedata.category(ch) in ("Mn", "Me", "Cf")


def _label_width(text: str, size: float = SMALL_SIZE) -> float:
    """``text``'s width in px at ``size``: svgtype's measure, with wide (CJK) characters at 1 em."""
    drawn = [ch for ch in text if not _adds_no_width(ch)]
    wide = sum(unicodedata.east_asian_width(ch) in ("W", "F") for ch in drawn)
    rest = "".join(
        ch for ch in drawn if unicodedata.east_asian_width(ch) not in ("W", "F")
    )
    # backticks are drawn as they are here, not as svgtype's mono spans
    return text_width(rest.replace("`", "'"), size) + wide * size


def _cut_to(text: str, room: float, size: float = SMALL_SIZE) -> str:
    """``text`` cut (left to right, once) to end in "…" within ``room`` px; just "…" if nothing fits."""
    kept, used = [], _label_width("…", size)
    for ch in text:
        used += _label_width(ch, size)
        if (
            used > room
        ):  # never true of a mark that adds no width: it stays with its letter
            break
        kept.append(ch)
    return "".join(kept) + "…"


def _fitted_text(text: str, *, room: float, size: float, attrs: str) -> str:
    """A ``<text>`` element whose label fits ``room`` px: shrunk first, then cut.

    A cut label keeps the whole text in a ``<title>``. The smaller size is set in
    ``style``, which a ``font-size`` attribute could not do against the style block.
    """
    style, title = "", ""
    width = _label_width(text, size)
    if width > max(room, 0):
        # width is linear in size: the largest tenth of a px that fits, down to the floor
        fitted = (
            max(
                math.floor(size * room / width * 10), math.ceil(size * LABEL_FLOOR * 10)
            )
            / 10
        )
        style = f' style="font-size:{fitted:g}px"'
        if _label_width(text, fitted) > room:
            title = f"<title>{escape(text)}</title>"
            text = _cut_to(text, room, fitted)
    return f"<text {attrs}{style}>{title}{escape(text)}</text>"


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


def _legend(legend, *, y: int, width: int) -> tuple:
    """``(svg parts, height)`` of a row of swatches and labels, wrapped to ``width``."""
    if not legend:
        return [], 0
    if not isinstance(legend, Mapping):
        raise TypeError(
            f"legend must be a mapping of series number to label, not {type(legend).__name__}"
        )
    parts, x, row = [], LEGEND_X0, 0
    for series, label in legend.items():
        cls = series_class(series)
        text = str(label)
        room = width - LEGEND_X0 - LEGEND_SWATCH - 6
        if (
            _label_width(text) > room
        ):  # wider than the figure: cut, not drawn off the canvas
            text = _cut_to(text, room)
        item_w = LEGEND_SWATCH + 6 + round(_label_width(text)) + LEGEND_GAP
        if x > LEGEND_X0 and x + item_w > width:
            x, row = LEGEND_X0, row + 1
        top = y + row * LEGEND_ROW_H
        parts.append(
            f'<rect x="{x}" y="{top}" width="{LEGEND_SWATCH}" height="{LEGEND_SWATCH}" rx="2" class="{cls}"/>'
        )
        parts.append(
            f'<text x="{x + LEGEND_SWATCH + 6}" y="{top + LEGEND_SWATCH - 1}" class="muted t-small">{escape(text)}</text>'
        )
        x += item_w
    return parts, (row + 1) * LEGEND_ROW_H + 4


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
    legend: Optional[Mapping[int, str]] = None,
) -> str:
    """Horizontal bars on one linear scale from 0: ``rows`` are ``(label, value, series)``.

    ``series`` is a whole number 1..6 (one colour each) or ``None`` (muted). ``legend`` names
    series, ``{1: "chord tone", 2: "tension"}``, in a row of swatches under the bars, so a
    class is never carried by colour alone.

    ``reference`` draws a limit (a budget, a target) as a labelled vertical rule across the
    plot, never as a bar: one ``(value, label)`` or a list of them. The scale grows to include it.

    >>> svg = bar_chart([("a", 3, 1)], title="t", reference=(5, "budget"))
    >>> "budget" in svg and "<line" in svg
    True
    >>> svg = bar_chart([("a", 3, 4), ("b", 2, 6)], title="t", legend={4: "tension", 6: "outside"})
    >>> 'class="c4"' in svg and "tension" in svg and "outside" in svg
    True
    """
    references = _references(reference)
    vmax = max([v for _, v, _ in rows] + [v for v, _ in references], default=0) or 1
    plot_w = width - label_w - 60
    top = 46 if references else 34
    bars_h = top + len(rows) * (bar_h + gap)
    key_parts, key_h = _legend(legend, y=bars_h + 6, width=width)
    h = bars_h + 10 + key_h
    out = [svg_open(width, h, title=title, theme=theme)]
    for value, text in references:
        x = label_w + round(value / vmax * plot_w)
        anchor = (
            "end" if value / vmax > 0.8 else "middle"
        )  # a long label stays on the canvas
        out.append(
            f'<line x1="{x}" y1="{top - 6}" x2="{x}" y2="{max(top - 6, bars_h - max(gap, 0) + 2)}" class="stroke-muted" '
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
            _fitted_text(
                str(label),
                room=label_w - 8,
                size=LABEL_SIZE,
                attrs=f'x="{label_w - 8}" y="{ty}" text-anchor="end" class="fg"',
            )
        )
        out.append(
            f'<rect x="{label_w}" y="{y}" width="{w}" height="{bar_h}" rx="3" class="{series_class(series)}"/>'
        )
        suffix = f" {escape(unit)}" if unit and i == 0 else ""
        out.append(
            f'<text x="{label_w + w + 6}" y="{ty}" class="muted">{v}{suffix}</text>'
        )
    out += key_parts
    out.append("</svg>")
    return "\n".join(out)


def timeline(
    events: Sequence[tuple],
    *,
    title: str,
    theme: ThemeSpec = None,
    width: int = 640,
    row_h: int = 30,
    legend: Optional[Mapping[int, str]] = None,
) -> str:
    """A vertical dated list on a rail: ``events`` are ``(date, label, series)``, sorted by date.

    ``legend`` names series, as in :func:`bar_chart`, in a row of swatches under the list.

    >>> svg = timeline([("2026-01", "start", 1), ("2026-03", "ship", 2)], title="t", legend={1: "plan", 2: "release"})
    >>> "plan" in svg and "release" in svg
    True
    """
    events = sorted(events, key=lambda e: str(e[0]))
    top = 34
    key_parts, key_h = _legend(legend, y=top + len(events) * row_h + 4, width=width)
    h = top + len(events) * row_h + 6 + key_h
    rail_x = 92
    rail_end = top + len(events) * row_h - 2  # the rail stops above the legend
    out = [
        svg_open(width, h, title=title, theme=theme),
        f'<line x1="{rail_x}" y1="{top - 4}" x2="{rail_x}" y2="{rail_end}" class="stroke-muted" stroke-width="1.5"/>',
    ]
    for i, (date, label, series) in enumerate(events):
        y = top + i * row_h + 10
        out.append(
            _fitted_text(
                str(date),
                room=rail_x - 12,
                size=SMALL_SIZE,
                attrs=f'x="{rail_x - 12}" y="{y + 4}" text-anchor="end" class="muted t-small"',
            )
        )
        out.append(
            f'<circle cx="{rail_x}" cy="{y}" r="5" class="{series_class(series)}"/>'
        )
        out.append(
            _fitted_text(
                str(label),
                room=width - rail_x - 14,
                size=LABEL_SIZE,
                attrs=f'x="{rail_x + 14}" y="{y + 4}" class="fg"',
            )
        )
    out += key_parts
    out.append("</svg>")
    return "\n".join(out)

"""Figures as records, not only images.

A figure is a standalone image line in a chapter::

    ![**The estimate holds within 5%.** Each bar is one year.](figures/f03-estimate.svg "Four bars of similar height, one per year."){sees="that no year is an outlier"}

- its id is the file stem (``f03-estimate``) or an explicit ``{#id}``, stable when the figure moves;
- its caption's first bold sentence is the claim, and the image's alternative text;
- the image title (the quoted string) is the description agents read instead of the image;
- ``sees`` answers "what does this let the reader see without working it out?";
- an optional ``figures.yaml`` beside the image files adds or overrides any of these
  (``description``, ``sees``, ``source``, ``kind``, ``claims``), keyed by id.

>>> fig = parse_figure_line('![**It holds.** One bar per year.](f.svg "Four bars."){sees="no outlier"}')
>>> fig.id, fig.claim, fig.description, fig.sees
('f', 'It holds.', 'Four bars.', 'no outlier')
>>> parse_figure_line('Just text.') is None
True
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional

import yaml

from bindmark.editions import parse_attrs

IMAGE_LINE = re.compile(
    r"""^\s*!\[(?P<alt>(?:[^\]\\]|\\.)*)\]\(\s*(?P<src>[^)\s]+)(?:\s+["'](?P<title>[^"']*)["'])?\s*\)"""
    r"""\s*(?:\{(?P<attrs>[^}]*)\})?\s*$"""
)
_CLAIM = re.compile(r"^\s*\*\*(.+?)\*\*")
SOURCE_SUFFIXES = (".py", ".dot", ".gv", ".mmd", ".tex", ".R", ".r", ".vl.json")
REGISTRY_NAME = "figures.yaml"


@dataclass
class Figure:
    """One figure record, as written in the chapter plus its registry entry."""

    src: str
    caption: str
    id: str
    description: Optional[str] = None
    sees: Optional[str] = None
    source: Optional[str] = None
    kind: Optional[str] = None
    lineno: int = 0

    @property
    def claim(self) -> Optional[str]:
        """The caption's first bold sentence, the claim the figure supports."""
        m = _CLAIM.match(self.caption)
        return m.group(1).strip() if m else None

    @property
    def is_remote(self) -> bool:
        """True for an ``http(s):`` or ``data:`` source."""
        return bool(re.match(r"^(https?:|data:)", self.src))

    def path(self, base_dir: Path) -> Path:
        """The figure file, resolved against the chapter's folder."""
        return (Path(base_dir) / self.src).resolve()


def parse_figure_line(line: str, *, lineno: int = 0) -> Optional[Figure]:
    """Parse a standalone image line into a :class:`Figure`, or ``None``."""
    m = IMAGE_LINE.match(line)
    if not m:
        return None
    classes, ident, kv = parse_attrs(m.group("attrs") or "")
    src = m.group("src")
    fid = ident or Path(src.split("?")[0]).stem
    return Figure(
        src=src,
        caption=m.group("alt").strip(),
        id=fid,
        description=m.group("title") or kv.get("description"),
        sees=kv.get("sees"),
        source=kv.get("source"),
        kind=kv.get("kind"),
        lineno=lineno,
    )


@lru_cache(maxsize=64)
def _registry(folder: str, mtime: float) -> dict:
    data = yaml.safe_load(Path(folder, REGISTRY_NAME).read_text(encoding="utf-8")) or {}
    if isinstance(data, list):
        data = {d["id"]: d for d in data if isinstance(d, dict) and "id" in d}
    if not isinstance(data, dict):
        raise ValueError(
            f"{folder}/{REGISTRY_NAME}: expected a mapping or a list of records"
        )
    return data


def registry_for(folder: Path) -> dict:
    """The ``figures.yaml`` records of a folder (empty when there is none)."""
    p = Path(folder) / REGISTRY_NAME
    return _registry(str(Path(folder)), p.stat().st_mtime) if p.is_file() else {}


def complete_figure(fig: Figure, base_dir: Path) -> Figure:
    """Fill a figure's missing fields from its registry and its source file on disk."""
    if fig.is_remote:
        return fig
    path = fig.path(base_dir)
    rec = registry_for(path.parent).get(fig.id, {})
    for key in ("description", "sees", "source", "kind"):
        if getattr(fig, key) is None and rec.get(key) is not None:
            setattr(fig, key, str(rec[key]))
    if fig.source is None:
        for suffix in SOURCE_SUFFIXES:
            cand = path.with_name(path.stem + suffix)
            if cand.is_file():
                fig.source = cand.name
                break
    return fig


_CODE_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


def map_figure_lines(text: str, func) -> str:
    """Replace each standalone image line outside fenced code with ``func(figure, index)``.

    ``index`` counts figures from 1. ``func`` returns the replacement text (it may span
    several lines), or ``None`` to drop the line.
    """
    out, fence, k = [], None, 0
    for no, line in enumerate(text.split("\n"), 1):
        if fence:
            out.append(line)
            if re.match(rf"^ {{0,3}}{re.escape(fence[0])}{{{fence[1]},}}\s*$", line):
                fence = None
            continue
        cm = _CODE_FENCE.match(line)
        if cm:
            fence = (cm.group(1)[0], len(cm.group(1)))
            out.append(line)
            continue
        fig = parse_figure_line(line, lineno=no)
        if fig is None:
            out.append(line)
            continue
        k += 1
        rep = func(fig, k)
        if rep is not None:
            out.append(rep)
    return "\n".join(out)


def iter_figures(text: str) -> list:
    """The figures of a Markdown text, in order (image lines outside fenced code)."""
    found: list = []

    def collect(fig, k):
        found.append(fig)
        return ""

    map_figure_lines(text, collect)
    return found

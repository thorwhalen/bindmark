# SPDX-License-Identifier: MIT
"""Read chapters: Markdown files with optional YAML front matter.

>>> meta, body = split_front_matter('---\\ntitle: "A: b"\\nvisibility: public\\n---\\n# Hi\\n')
>>> meta['title'], body
('A: b', '# Hi\\n')
>>> split_front_matter('# No front matter\\n')
({}, '# No front matter\\n')
>>> [line.code for line in iter_lines("a\\n```\\n# not a heading\\n```\\nb")]
[False, True, True, True, False]
>>> sorted(["ch10.md", "ch2.md", "ch1.md"], key=natural_key)
['ch1.md', 'ch2.md', 'ch10.md']
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator, Union

import yaml

PathLike = Union[str, Path]

FRONT_MATTER = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.S)


_CODE_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


@dataclass
class Line:
    """One Markdown line; ``code`` is true inside a fenced code block (fences included)."""

    text: str
    code: bool = False
    lineno: int = 0


def iter_lines(text: str) -> Iterator[Line]:
    """Yield the lines of ``text``, marking those that belong to fenced code.

    The one place fenced code is recognised, so every filter agrees on what is code.
    """
    fence = None
    for no, raw in enumerate(text.split("\n"), 1):
        if fence:
            yield Line(raw, True, no)
            if re.match(rf"^ {{0,3}}{re.escape(fence[0])}{{{fence[1]},}}\s*$", raw):
                fence = None
            continue
        m = _CODE_FENCE.match(raw)
        if m:
            fence = (m.group(1)[0], len(m.group(1)))
            yield Line(raw, True, no)
            continue
        yield Line(raw, False, no)


def split_front_matter(text: str) -> tuple[dict, str]:
    """Split ``text`` into its YAML front matter (a dict) and the Markdown body."""
    m = FRONT_MATTER.match(text)
    if not m:
        return {}, text
    meta = yaml.safe_load(m.group(1)) or {}
    if not isinstance(meta, dict):
        raise ValueError("front matter must be a YAML mapping")
    return meta, text[m.end() :].lstrip("\n")


@dataclass
class Chapter:
    """One chapter: where it lives, its front matter, its Markdown body."""

    path: Path
    meta: dict = field(default_factory=dict)
    body: str = ""

    @property
    def stem(self) -> str:
        """The file name without extension, used for output names and anchors."""
        return self.path.stem

    @property
    def title(self) -> str:
        """The front-matter title, else the first H1, else the file stem."""
        if self.meta.get("title"):
            return str(self.meta["title"])
        m = re.search(r"^#\s+(.+?)\s*(?:\{[^}]*\})?\s*$", self.body, re.M)
        return m.group(1) if m else self.stem

    @property
    def summary(self) -> str:
        """The front-matter ``summary``, else empty."""
        return str(self.meta.get("summary", "") or "")

    @property
    def visibility(self) -> str | None:
        """The front-matter ``visibility`` (``public``, ``public-after-scrub``, ``private``), if any."""
        v = self.meta.get("visibility")
        return None if v is None else str(v)

    @property
    def base_dir(self) -> Path:
        """The folder relative image and link targets are resolved against."""
        return self.path.parent

    def with_body(self, body: str) -> "Chapter":
        """A copy with another body."""
        return Chapter(self.path, dict(self.meta), body)


def read_chapter(path: PathLike) -> Chapter:
    """Read one Markdown file into a :class:`Chapter`."""
    path = Path(path)
    meta, body = split_front_matter(path.read_text(encoding="utf-8"))
    return Chapter(path, meta, body)


def _is_chapter_file(p: Path) -> bool:
    return (
        p.suffix == ".md"
        and not p.name.startswith(("_", "."))
        and p.name.lower() != "readme.md"
    )


def natural_key(name: str) -> list:
    """A sort key that reads numbers as numbers: ``ch2`` before ``ch10``.

    Each piece is ``(0, number)`` or ``(1, text)``, so names that start with a number
    and names that start with a letter still compare.

    >>> natural_key("Ch10-b.md")
    [(1, 'ch'), (0, 10), (1, '-b.md')]
    >>> sorted(["intro.md", "10-end.md", "2-mid.md"], key=natural_key)
    ['2-mid.md', '10-end.md', 'intro.md']
    """
    return [
        (0, int(t)) if t.isdigit() else (1, t.lower())
        for t in re.split(r"(\d+)", name)
        if t
    ]


def _front_matter_order(path: Path) -> Union[float, None]:
    try:
        meta, _ = split_front_matter(path.read_text(encoding="utf-8"))
        value = meta.get("order")
        return None if value is None or isinstance(value, bool) else float(value)
    except (ValueError, TypeError, OSError, yaml.YAMLError):
        # A chapter that cannot be read is reported by the build or the lint.
        return None


def order_chapters(paths: Iterable[PathLike]) -> list[Path]:
    """Chapter files in reading order.

    A chapter whose front matter has a numeric ``order`` comes first, by that number;
    the rest follow in natural name order (numbers as numbers, so ``ch2`` before
    ``ch10``). Ties keep natural name order.
    """

    def key(p: Path) -> tuple:
        order = _front_matter_order(p)
        return (order is None, order or 0.0, natural_key(p.name))

    return sorted(map(Path, paths), key=key)


def chapter_paths(paths: Union[PathLike, Iterable[PathLike]]) -> list[Path]:
    """Expand files and folders into an ordered list of chapter files.

    A folder contributes its ``*.md`` files (not ``README.md``, not names starting with
    ``_``) in reading order (:func:`order_chapters`: front-matter ``order``, then natural
    name order); files are kept in the order given.
    """
    if isinstance(paths, (str, Path)):
        paths = [paths]
    out: list[Path] = []
    for p in map(Path, paths):
        if p.is_dir():
            out.extend(order_chapters(q for q in p.glob("*.md") if _is_chapter_file(q)))
        elif p.is_file():
            out.append(p)
        else:
            raise FileNotFoundError(f"no such chapter file or folder: {p}")
    if not out:
        raise FileNotFoundError("no chapter files found")
    return out

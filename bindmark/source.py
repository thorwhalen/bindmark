"""Read chapters: Markdown files with optional YAML front matter.

>>> meta, body = split_front_matter('---\\ntitle: "A: b"\\nvisibility: public\\n---\\n# Hi\\n')
>>> meta['title'], body
('A: b', '# Hi\\n')
>>> split_front_matter('# No front matter\\n')
({}, '# No front matter\\n')
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Union

import yaml

PathLike = Union[str, Path]

FRONT_MATTER = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.S)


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


def chapter_paths(paths: Union[PathLike, Iterable[PathLike]]) -> list[Path]:
    """Expand files and folders into an ordered list of chapter files.

    A folder contributes its ``*.md`` files (not ``README.md``, not names starting with
    ``_``), sorted by name; files are kept in the order given.
    """
    if isinstance(paths, (str, Path)):
        paths = [paths]
    out: list[Path] = []
    for p in map(Path, paths):
        if p.is_dir():
            out.extend(sorted(q for q in p.glob("*.md") if _is_chapter_file(q)))
        elif p.is_file():
            out.append(p)
        else:
            raise FileNotFoundError(f"no such chapter file or folder: {p}")
    if not out:
        raise FileNotFoundError("no chapter files found")
    return out

# SPDX-License-Identifier: MIT
"""The cut: what may leave the project. Strip private spans, keep public rewordings, fail closed.

A cut is ``full`` (everything, for the project itself) or ``public`` (what may be
published). It is orthogonal to the edition and runs before anything else.

Markers are HTML comments, so they can wrap any run of lines, even a few rows of a
table or part of a list::

    <!-- private:begin why it is private -->
    ...text that must not leave the project...
    <!-- private:end -->
    <!-- public:begin -->
    ...the wording the public cut uses instead...
    <!-- public:end -->

The public cut drops private spans and keeps public ones; the full cut keeps private
spans and drops public ones. Markers themselves never reach the output.

The filter fails closed: an unbalanced, nested or unknown marker (any comment of the
form ``<!-- word:begin -->`` or ``<!-- word:end -->`` whose word is not ``private`` or
``public``) raises :class:`CutError`; a file whose front matter says
``visibility: private`` is refused by the public cut; a file with no ``visibility`` is
refused by the public cut too; and the result is scanned for marker remnants.

Everything that reaches an output goes through the same rules, not only the body:
front-matter values and ``figures.yaml`` records that hold a marker are refused
(:func:`refuse_markers`), inlined SVGs are cut like text and, in the public cut, lose
their comments and metadata (:func:`clean_svg`), and every file the build writes is
scanned for remnants on the way out (:func:`write_checked`). Which chapters a cut
contains is decided in one place, :func:`cut_chapters`.

>>> src = "a\\n<!-- private:begin -->\\nsecret\\n<!-- private:end -->\\nb\\n"
>>> apply_cut(src, "public", visibility="public")
'a\\nb\\n'
>>> apply_cut(src, "full")
'a\\nsecret\\nb\\n'
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, Optional, Union

from bindmark.source import Chapter, PathLike, chapter_paths, read_chapter

CUTS = ("full", "public")
MARKER_KINDS = ("private", "public")
VISIBILITIES = ("public", "public-after-scrub", "private")

MARKER = re.compile(r"<!--\s*([A-Za-z][\w-]*):(begin|end)\b(.*?)-->", re.S)
_REMNANT = re.compile(r"<!--\s*(?:private|public)\s*:", re.I)


class CutError(ValueError):
    """A marker problem or a visibility refusal: the cut stops rather than leak."""


class PrivateFileError(CutError):
    """The file is marked ``visibility: private`` and is not part of any public cut."""


def _line_no(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _whole_line_extent(text: str, start: int, end: int) -> tuple[int, int]:
    """Widen [start, end) to the full line (with its newline) if nothing else is on it."""
    ls = text.rfind("\n", 0, start) + 1
    le = text.find("\n", end)
    le = len(text) if le == -1 else le
    if text[ls:start].strip() == "" and text[end:le].strip() == "":
        return ls, min(le + 1, len(text))
    return start, end


def find_spans(
    text: str, *, source: str = "<text>"
) -> list[tuple[str, int, int, int, int]]:
    """Return ``(kind, begin_start, begin_end, end_start, end_end)`` for each marker pair.

    Raises :class:`CutError` on an unknown, nested, unbalanced or mismatched marker.
    """
    spans = []
    open_: Optional[tuple[str, int, int]] = None
    for m in MARKER.finditer(text):
        kind, edge = m.group(1).lower(), m.group(2)
        where = f"{source}:{_line_no(text, m.start())}"
        if kind not in MARKER_KINDS:
            raise CutError(
                f"{where}: unknown marker '{kind}:{edge}' (known: {', '.join(MARKER_KINDS)}); "
                "the cut refuses to guess"
            )
        if edge == "begin":
            if open_ is not None:
                raise CutError(
                    f"{where}: '{kind}:begin' inside an open '{open_[0]}' span "
                    f"(opened at line {_line_no(text, open_[1])}); spans do not nest"
                )
            open_ = (kind, m.start(), m.end())
        else:
            if open_ is None:
                raise CutError(f"{where}: '{kind}:end' with no open span")
            if open_[0] != kind:
                raise CutError(f"{where}: '{kind}:end' closes a '{open_[0]}' span")
            spans.append((kind, open_[1], open_[2], m.start(), m.end()))
            open_ = None
    if open_ is not None:
        raise CutError(
            f"{source}:{_line_no(text, open_[1])}: '{open_[0]}:begin' is never closed"
        )
    return spans


def check_visibility(
    visibility: Optional[str], cut: str, *, source: str = "<text>"
) -> None:
    """Raise if a file with this ``visibility`` may not be part of ``cut``."""
    if visibility is not None and visibility not in VISIBILITIES:
        raise CutError(
            f"{source}: unknown visibility {visibility!r} (known: {', '.join(VISIBILITIES)})"
        )
    if cut != "public":
        return
    if visibility is None:
        raise CutError(
            f"{source}: no 'visibility' in the front matter; the public cut builds only files "
            "marked 'public' or 'public-after-scrub'"
        )
    if visibility == "private":
        raise PrivateFileError(
            f"{source}: visibility is 'private'; not part of the public cut"
        )


def cut_spans(text: str, cut: str = "public", *, source: str = "<text>") -> str:
    """Resolve the marker spans of ``text`` for ``cut``, with no visibility check.

    Used for any text that is not a whole chapter: an SVG's markup, a caption source.
    """
    if cut not in CUTS:
        raise CutError(f"unknown cut {cut!r} (known: {', '.join(CUTS)})")
    spans = find_spans(text, source=source)
    drop_kind = "private" if cut == "public" else "public"
    deletions: list[tuple[int, int]] = []
    for kind, bs, be, es, ee in spans:
        if kind == drop_kind:
            a, _ = _whole_line_extent(text, bs, be)
            _, b = _whole_line_extent(text, es, ee)
            deletions.append((a, b))
        else:
            deletions.append(_whole_line_extent(text, bs, be))
            deletions.append(_whole_line_extent(text, es, ee))
    out, pos = [], 0
    for a, b in sorted(deletions):
        out.append(text[pos:a])
        pos = max(pos, b)
    out.append(text[pos:])
    result = "".join(out)
    if _REMNANT.search(result) or MARKER.search(result):
        raise CutError(f"{source}: marker remnant left after the {cut} cut")
    return result


def apply_cut(
    text: str,
    cut: str = "public",
    *,
    visibility: Optional[str] = None,
    source: str = "<text>",
) -> str:
    """Return ``text`` as the given cut sees it (see the module docstring for the rules).

    ``visibility`` is the file's front-matter value; it is only checked for the public cut.
    """
    if cut not in CUTS:
        raise CutError(f"unknown cut {cut!r} (known: {', '.join(CUTS)})")
    check_visibility(visibility, cut, source=source)
    return cut_spans(text, cut, source=source)


def refuse_markers(value, *, source: str = "<value>"):
    """Return ``value`` unchanged, or raise if any string in it holds a cut marker.

    For text that cannot be cut span by span (front-matter fields, figure records): a
    marker there is refused rather than guessed at.

    >>> refuse_markers({"title": "Plain"})
    {'title': 'Plain'}
    """
    if isinstance(value, str):
        if MARKER.search(value) or _REMNANT.search(value):
            raise CutError(
                f"{source}: a cut marker here is refused; move the passage into the body"
            )
    elif isinstance(value, dict):
        for k, v in value.items():
            refuse_markers(v, source=f"{source}:{k}")
    elif isinstance(value, (list, tuple)):
        for v in value:
            refuse_markers(v, source=source)
    return value


_SVG_SCRIPT = re.compile(r"<script\b.*?</script\s*>|<script\b[^>]*/>", re.S | re.I)
_SVG_COMMENT = re.compile(r"<!--.*?-->", re.S)
_SVG_METADATA = re.compile(
    r"<metadata\b.*?</metadata\s*>|<metadata\b[^>]*/>", re.S | re.I
)


def clean_svg(svg: str, cut: str = "public", *, source: str = "<svg>") -> str:
    """An SVG's markup as ``cut`` sees it: spans resolved, scripts removed.

    In the public cut its comments and ``<metadata>`` are removed too, since they are
    invisible on the page and easy to forget.
    """
    svg = cut_spans(svg, cut, source=source)
    svg = _SVG_SCRIPT.sub("", svg)
    if cut == "public":
        svg = _SVG_COMMENT.sub("", svg)
        svg = _SVG_METADATA.sub("", svg)
    return svg


def load_chapter(chapter: Union[Chapter, PathLike], *, cut: str = "full") -> Chapter:
    """Read a chapter (if given a path), refuse markers in its front matter, cut its body."""
    ch = chapter if isinstance(chapter, Chapter) else read_chapter(chapter)
    src = str(ch.path)
    refuse_markers(ch.meta, source=f"{src} front matter")
    body = apply_cut(ch.body, cut, visibility=ch.visibility, source=src)
    return ch.with_body(body)


def cut_chapters(
    paths: Union[PathLike, Iterable[PathLike]], cut: str = "full"
) -> tuple[list, list]:
    """The chapters a cut contains, already cut, and the paths it leaves out.

    The one place where a ``visibility: private`` file is skipped; any other cut problem
    raises, before anything is written.
    """
    chapters, skipped = [], []
    for p in chapter_paths(paths):
        try:
            chapters.append(load_chapter(p, cut=cut))
        except PrivateFileError:
            skipped.append(Path(p))
    if not chapters:
        raise PrivateFileError(f"no chapter left in the {cut} cut")
    return chapters, skipped


def assert_no_remnants(text: str, *, source: str = "<output>") -> str:
    """Scan a built output for marker remnants; return it unchanged if clean."""
    m = _REMNANT.search(text)
    if m:
        raise CutError(
            f"{source}: a cut marker reached the output at line {_line_no(text, m.start())}"
        )
    return text


def write_checked(path: PathLike, text: str, *, source: Optional[str] = None) -> Path:
    """Write ``text`` to ``path`` after scanning it for marker remnants: the build's only writer of text."""
    path = Path(path)
    assert_no_remnants(text, source=source or str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path

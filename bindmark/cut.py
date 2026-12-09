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

>>> src = "a\\n<!-- private:begin -->\\nsecret\\n<!-- private:end -->\\nb\\n"
>>> apply_cut(src, "public", visibility="public")
'a\\nb\\n'
>>> apply_cut(src, "full")
'a\\nsecret\\nb\\n'
"""

from __future__ import annotations

import re
from typing import Optional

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


def assert_no_remnants(text: str, *, source: str = "<output>") -> str:
    """Scan a built output for marker remnants; return it unchanged if clean."""
    m = _REMNANT.search(text)
    if m:
        raise CutError(
            f"{source}: a cut marker reached the output at line {_line_no(text, m.start())}"
        )
    return text

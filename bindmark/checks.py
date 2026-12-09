# SPDX-License-Identifier: MIT
"""The figure lint: is the human edition visual enough, and is every figure a complete record?

Counts are taken on the **human-visible words** of a chapter: the human edition's text
without collapsed ``detail`` blocks, code, table cells, captions, comments and the
reference list. The checks and their severities (``error``, ``warning``, ``note``) come
from a thresholds mapping (``data/figlint.yaml`` by default); every number in it is an
estimate to calibrate on real chapters. Warnings never block a build.

The lint also reports, without raising, what would stop a build: broken cut markers,
an unknown block class, a missing figure file; and an in-page link the human edition
cannot reach (``dangling_anchor``: a link to an ``agent-only`` section, say, which the
build drops while keeping its text). An SVG's colours are read only where colours are
stated (colour and ``style`` attributes, ``<style>`` CSS), never from its text.

The report is plain data, one schema for every consumer::

    {"ok": bool,                      # no finding has severity "error"
     "counts": {"error": n, "warning": n, "note": n},
     "chapters": [{"path": str, "stats": {...}, "findings": [Finding, ...]}],
     "findings": [Finding, ...]}      # every chapter's findings, in order

where each finding is :meth:`Finding.to_dict`: ``{"code", "severity", "path", "line",
"message", "section"}`` (``line`` and ``section`` may be ``None``). ``code`` names the
check (``density``, ``figure_claim``, ...); its severity comes from the ``severity``
table of the thresholds.

The figure-record checks for a claim caption, a description and a body reference
start as warnings on purpose, not errors: a manuscript that predates these
conventions must lint without a wall of errors, and a project raises them to
``error`` chapter by chapter (``thresholds={"severity": {"figure_claim": "error"}}``).
"""

from __future__ import annotations

import copy
import re
from dataclasses import asdict, dataclass
from functools import lru_cache
from importlib.resources import files
from pathlib import Path
from typing import Mapping, Optional, Union

import yaml

from bindmark.cut import CutError, apply_cut, check_visibility, find_spans
from bindmark.editions import (
    Block,
    EditionError,
    EditionsSpec,
    heading_of,
    load_editions,
    parse_blocks,
    resolve_actions,
)
from bindmark.figures import (
    complete_figure,
    iter_figures,
    map_figure_lines,
    parse_figure_line,
)
from bindmark.render import dangling_anchors
from bindmark.source import PathLike, chapter_paths, iter_lines, read_chapter
from bindmark.theme import ThemeSpec, resolve_theme

SEVERITIES = ("error", "warning", "note")
VISUAL_LAYOUT = ("callout", "pullquote", "margin")
ThresholdsSpec = Union[Mapping, str, Path, None]

_WORD = re.compile(r"[^\W_][\w'’-]*")


@lru_cache(maxsize=1)
def _default_thresholds_text() -> str:
    return (
        files("bindmark").joinpath("data", "figlint.yaml").read_text(encoding="utf-8")
    )


def load_thresholds(thresholds: ThresholdsSpec = None) -> dict:
    """The lint thresholds: package defaults, updated by a mapping or a YAML file (``severity`` merges)."""
    cfg = yaml.safe_load(_default_thresholds_text())
    if thresholds is None:
        return cfg
    extra = (
        copy.deepcopy(dict(thresholds))
        if isinstance(thresholds, Mapping)
        else yaml.safe_load(Path(thresholds).read_text(encoding="utf-8")) or {}
    )
    severity = {**cfg["severity"], **(extra.pop("severity", None) or {})}
    bad = {k: v for k, v in severity.items() if v not in SEVERITIES}
    if bad:
        raise ValueError(f"unknown lint severities {bad} (known: {SEVERITIES})")
    cfg.update(extra)
    cfg["severity"] = severity
    return cfg


@dataclass
class Finding:
    """One lint result: the schema of every entry of a report's ``findings``."""

    code: str
    severity: str
    path: str
    line: Optional[int]
    message: str
    section: Optional[str] = None

    def to_dict(self) -> dict:
        """A JSON-ready dict with every key present."""
        return asdict(self)

    def __str__(self) -> str:
        where = f"{self.path}:{self.line}" if self.line else self.path
        sec = f" [{self.section}]" if self.section else ""
        return f"{self.severity:7} {where}{sec}: {self.message} ({self.code})"


_HEX = re.compile(r"""(?<!href=")(?<![\w(])#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![\w-])""")
_RGB = re.compile(r"rgba?\([^)]*\)", re.I)


def _norm_hex(h: str) -> str:
    h = h.lower().lstrip("#")
    return "#" + ("".join(c * 2 for c in h) if len(h) == 3 else h)


_COLOUR_ATTRS = (
    "fill",
    "stroke",
    "color",
    "stop-color",
    "flood-color",
    "lighting-color",
    "style",
)
_COLOUR_ATTR = re.compile(
    rf"""(?<![\w-])(?:{"|".join(_COLOUR_ATTRS)})\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I
)
_STYLE_ELEMENT = re.compile(r"<style\b[^>]*>(.*?)</style>", re.S | re.I)


def colour_values(svg: str) -> list:
    """The places an SVG states a colour: colour attributes, ``style`` attributes, ``<style>`` CSS.

    Text content is not among them, so ``<text>issue #171</text>`` is never read as a
    colour.

    >>> colour_values('<rect fill="#abc" x="1"/><text>#171</text><style>.a{fill:red}</style>')
    ['#abc', '.a{fill:red}']
    """
    tags = _STYLE_ELEMENT.sub("", svg)
    found = [
        m.group(1) if m.group(1) is not None else m.group(2)
        for m in _COLOUR_ATTR.finditer(tags)
    ]
    return found + _STYLE_ELEMENT.findall(svg)


def foreign_colours(svg: str, allowed: set) -> list:
    """Colours written in an SVG that are not theme token values (hex and ``rgb()``).

    Only colour values are read (:func:`colour_values`), never text content or ids.

    >>> foreign_colours('<rect fill="#ABC"/><use href="#abc"/>', {"#aabbcc"})
    []
    >>> foreign_colours('<rect style="fill:#ff0000"/>', {"#aabbcc"})
    ['#ff0000']
    >>> foreign_colours('<text class="fg">PR #171, issue #abc</text>', {"#aabbcc"})
    []
    """
    ok = {_norm_hex(c) for c in allowed if c.startswith("#")}
    found: list = []
    for value in colour_values(svg):
        found += [_norm_hex(m.group(0)) for m in _HEX.finditer(value)]
        found += [m.group(0) for m in _RGB.finditer(value)]
    return sorted({c for c in found if c not in ok})


def _line_of(body: str, needle: str) -> Optional[int]:
    """The line (numbered as figure lines are) of the first prose line using ``needle`` as a link target."""
    pattern = re.compile(re.escape(needle) + r"""(?=[)"'\s])""")
    for line in iter_lines(body):
        if not line.code and pattern.search(line.text):
            return line.lineno
    return None


def count_words(text: str) -> int:
    """Words of prose in a Markdown line, ignoring link targets and HTML tags."""
    text = re.sub(r"\]\([^)]*\)", "]", text)
    text = re.sub(r"<[^>]+>", " ", text)
    return len(_WORD.findall(text))


class _Walk:
    """Walk the human edition of one chapter and collect visible-word statistics."""

    def __init__(self, actions: dict, cfg: dict):
        self.actions, self.cfg = actions, cfg
        self.refs = {h.lower() for h in cfg["references_headings"]}
        self.words = self.figures = self.run = 0
        self.longest = (0, "(intro)")
        self.section = "(intro)"
        self.sections = {"(intro)": {"words": 0, "figures": 0, "first_visual": None}}
        self.in_table = False
        self.stopped = False

    def _visual(self) -> None:
        self.run = 0
        sec = self.sections[self.section]
        if sec["first_visual"] is None:
            sec["first_visual"] = sec["words"]

    def walk(self, nodes: list) -> None:
        for n in nodes:
            if self.stopped:
                return
            if isinstance(n, Block):
                action = self.actions.get(n.role, "include") if n.role else "include"
                if action in ("exclude", "collapse", "endnotes"):
                    continue
                layout = any(c in VISUAL_LAYOUT for c in n.classes)
                if layout:
                    self._visual()
                self.walk(n.children)
                if layout:
                    self._visual()
                continue
            self.line(n)

    def line(self, n) -> None:
        if n.code:
            return
        text = n.text.strip()
        h = heading_of(n)
        if h:
            self.in_table = False
            if h[1].strip().lower() in self.refs:
                self.stopped = True
            elif h[0] <= self.cfg["section_level"]:
                self.section = h[1].strip()
                self.sections.setdefault(
                    self.section, {"words": 0, "figures": 0, "first_visual": None}
                )
            return
        fig = parse_figure_line(n.text)
        if fig:
            if not self.cfg["count_only_purposeful"] or fig.sees:
                self.figures += 1
                self.sections[self.section]["figures"] += 1
            self._visual()
            return
        if text.startswith("|"):
            if not self.in_table:
                self._visual()
            self.in_table = True
            return
        self.in_table = False
        if text.startswith("<!--"):
            return
        w = count_words(text)
        self.words += w
        self.run += w
        self.sections[self.section]["words"] += w
        if self.run > self.longest[0]:
            self.longest = (self.run, self.section)


def lint_chapter(
    path: PathLike,
    *,
    thresholds: ThresholdsSpec = None,
    editions: EditionsSpec = None,
    theme: ThemeSpec = None,
) -> dict:
    """Lint one chapter; return ``{'path', 'stats', 'findings'}`` as plain data.

    ``theme`` gives the token colours a figure may use (the figure colour check).
    """
    cfg = load_thresholds(thresholds)
    severity = cfg["severity"]
    colours = resolve_theme(theme).colours()
    ch = read_chapter(path)
    src = Path(ch.path).as_posix()
    findings: list = []

    def add(
        code: str, message: str, *, kind: str = "", line=None, section=None
    ) -> None:
        findings.append(
            Finding(code, severity[kind or code], src, line, message, section)
        )

    # What would stop a build: the cut and the edition vocabulary.
    try:
        check_visibility(ch.visibility, "full", source=src)
        if ch.visibility is None:
            add(
                "visibility",
                "no 'visibility' in the front matter; the public cut will refuse this file",
            )
    except CutError as e:
        add("visibility", str(e), kind="markers")
    body = ch.body
    try:
        find_spans(body, source=src)
        body = apply_cut(body, "full", source=src)
    except CutError as e:
        add("markers", str(e))
    try:
        cfg_ed = load_editions(editions)
        nodes = parse_blocks(body, editions=cfg_ed, source=src)
    except EditionError as e:
        add("edition", str(e))
        return {"path": src, "stats": {}, "findings": [f.to_dict() for f in findings]}

    # In-page links that land nowhere in the human edition.
    for d in dangling_anchors(body, edition="human", editions=cfg_ed, source=src):
        a = d["anchor"]
        why = (
            "points at a part the human edition leaves out; the link is dropped "
            "there and its text kept"
            if d["removed"]
            else "points at no heading, figure or block of this chapter"
        )
        add(
            "dangling_anchor",
            f"link to '#{a}' {why}",
            line=_line_of(body, f"#{a}"),
        )

    # Figure records.
    stripped = map_figure_lines(body, lambda f, k: "")
    for fig in iter_figures(body):
        fig = complete_figure(fig, ch.base_dir)
        line = fig.lineno
        if not fig.is_remote and not fig.path(ch.base_dir).is_file():
            add(
                "figure_missing",
                f"figure '{fig.id}': file not found: {fig.src}",
                line=line,
            )
            continue
        if not fig.claim:
            add(
                "figure_claim",
                f"figure '{fig.id}': the caption does not open with a bold claim",
                line=line,
            )
        if not fig.description:
            add(
                "figure_description",
                f"figure '{fig.id}': no description (image title or figures.yaml)",
                line=line,
            )
        if fig.id not in stripped:
            add(
                "figure_reference",
                f"figure '{fig.id}': not referenced from the body text",
                line=line,
            )
        if not fig.sees:
            add(
                "figure_sees",
                f"figure '{fig.id}': no 'sees' line (what it lets the reader see)",
                line=line,
            )
        if not fig.source and not fig.is_remote:
            add(
                "figure_source",
                f"figure '{fig.id}': no source to regenerate it",
                line=line,
            )
        fpath = None if fig.is_remote else fig.path(ch.base_dir)
        if fpath is not None and fpath.suffix.lower() == ".svg":
            foreign = foreign_colours(fpath.read_text(encoding="utf-8"), colours)
            if foreign:
                add(
                    "figure_colour",
                    f"figure '{fig.id}': colours that are not theme tokens: {', '.join(foreign[:6])}",
                    line=line,
                )

    # Density on the human-visible words.
    w = _Walk(resolve_actions("human", cfg_ed), cfg)
    w.walk(nodes)
    per_k = 1000 * w.figures / w.words if w.words else None
    if per_k is not None and per_k < cfg["figures_per_1000_words"]:
        add(
            "density",
            f"{per_k:.2f} figures per 1000 visible words (target at least {cfg['figures_per_1000_words']}); "
            f"{w.figures} figures in {w.words} words",
        )
    if w.longest[0] > cfg["longest_run_words"]:
        add(
            "longest_run",
            f"{w.longest[0]} visible words with no figure, table, callout or pull quote "
            f"(at most {cfg['longest_run_words']})",
            section=w.longest[1],
        )
    for name, s in w.sections.items():
        if s["figures"] == 0 and s["words"] > cfg["section_words_without_figure"]:
            add(
                "section_without_figure",
                f"{s['words']} visible words and no figure",
                section=name,
            )
        lim = cfg["first_visual_within_words"]
        fv = s["first_visual"]
        if s["words"] > lim and (fv is None or fv > lim):
            where = "no visual" if fv is None else f"first visual after {fv} words"
            add(
                "first_visual",
                f"{where} (within {lim} suggested)",
                kind="first_visual",
                section=name,
            )
    stats = {
        "visible_words": w.words,
        "figures": w.figures,
        "figures_per_1000_words": None if per_k is None else round(per_k, 2),
        "longest_run_words": w.longest[0],
        "longest_run_section": w.longest[1],
        "sections": len(w.sections),
    }
    return {"path": src, "stats": stats, "findings": [f.to_dict() for f in findings]}


def lint(
    paths,
    *,
    thresholds: ThresholdsSpec = None,
    editions: EditionsSpec = None,
    theme: ThemeSpec = None,
) -> dict:
    """Lint chapters (files or folders); return the report described in the module docstring.

    ``ok`` is false when any finding has severity ``error``.
    """
    chapters = [
        lint_chapter(p, thresholds=thresholds, editions=editions, theme=theme)
        for p in chapter_paths(paths)
    ]
    findings = [f for c in chapters for f in c["findings"]]
    counts = {sv: sum(1 for f in findings if f["severity"] == sv) for sv in SEVERITIES}
    return {
        "ok": counts["error"] == 0,
        "counts": counts,
        "chapters": chapters,
        "findings": findings,
    }


def format_report(report: dict) -> str:
    """A short text rendering of a :func:`lint` report, one line per finding, then a table."""
    lines = [str(Finding(**f)) for f in report["findings"]]
    lines.append("")
    lines.append("chapter | visible words | figures | per 1000 | longest run")
    for c in report["chapters"]:
        s = c["stats"]
        if not s:
            lines.append(f"{Path(c['path']).name} | (not measured)")
            continue
        lines.append(
            f"{Path(c['path']).name} | {s['visible_words']} | {s['figures']} | "
            f"{s['figures_per_1000_words']} | {s['longest_run_words']} ({s['longest_run_section']})"
        )
    n = report["counts"]
    lines.append(f"\n{n['error']} errors, {n['warning']} warnings, {n['note']} notes")
    return "\n".join(lines)

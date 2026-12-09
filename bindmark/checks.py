"""The figure lint: is the human edition visual enough, and is every figure a complete record?

Counts are taken on the **human-visible words** of a chapter: the human edition's text
without collapsed ``detail`` blocks, code, table cells, captions, comments and the
reference list. The checks and their levels (``error``, ``warning``, ``note``) come
from a thresholds mapping (``data/figlint.yaml`` by default); every number in it is an
estimate to calibrate on real chapters. Warnings never block a build.

The lint also reports, without raising, what would stop a build: broken cut markers,
an unknown block class, a missing figure file.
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
from bindmark.source import PathLike, chapter_paths, read_chapter

LEVELS = ("error", "warning", "note")
VISUAL_LAYOUT = ("callout", "pullquote", "margin")
ThresholdsSpec = Union[Mapping, str, Path, None]

_WORD = re.compile(r"[^\W_][\w'’-]*")


@lru_cache(maxsize=1)
def _default_thresholds_text() -> str:
    return (
        files("bindmark").joinpath("data", "figlint.yaml").read_text(encoding="utf-8")
    )


def load_thresholds(thresholds: ThresholdsSpec = None) -> dict:
    """The lint thresholds: package defaults, updated by a mapping or a YAML file (``levels`` merge)."""
    cfg = yaml.safe_load(_default_thresholds_text())
    if thresholds is None:
        return cfg
    extra = (
        copy.deepcopy(dict(thresholds))
        if isinstance(thresholds, Mapping)
        else yaml.safe_load(Path(thresholds).read_text(encoding="utf-8")) or {}
    )
    levels = {**cfg["levels"], **(extra.pop("levels", None) or {})}
    bad = {k: v for k, v in levels.items() if v not in LEVELS}
    if bad:
        raise ValueError(f"unknown lint levels {bad} (known: {LEVELS})")
    cfg.update(extra)
    cfg["levels"] = levels
    return cfg


@dataclass
class Finding:
    """One lint result."""

    level: str
    code: str
    path: str
    message: str
    line: Optional[int] = None
    section: Optional[str] = None

    def to_dict(self) -> dict:
        """A JSON-ready dict."""
        return {k: v for k, v in asdict(self).items() if v is not None}

    def __str__(self) -> str:
        where = f"{self.path}:{self.line}" if self.line else self.path
        sec = f" [{self.section}]" if self.section else ""
        return f"{self.level:7} {where}{sec}: {self.message} ({self.code})"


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
) -> dict:
    """Lint one chapter; return ``{'path', 'stats', 'findings'}`` as plain data."""
    cfg = load_thresholds(thresholds)
    levels = cfg["levels"]
    ch = read_chapter(path)
    src = str(ch.path)
    findings: list = []

    def add(
        code: str, message: str, *, kind: str = "", line=None, section=None
    ) -> None:
        findings.append(
            Finding(levels[kind or code], code, src, message, line, section)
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
) -> dict:
    """Lint chapters (files or folders); return ``{'ok', 'counts', 'chapters', 'findings'}``.

    ``ok`` is false when any finding is an error.
    """
    chapters = [
        lint_chapter(p, thresholds=thresholds, editions=editions)
        for p in chapter_paths(paths)
    ]
    findings = [f for c in chapters for f in c["findings"]]
    counts = {lv: sum(1 for f in findings if f["level"] == lv) for lv in LEVELS}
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

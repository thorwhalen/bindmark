# SPDX-License-Identifier: MIT
"""The command surface: plain functions, JSON-ready arguments in, JSON-ready results out.

This module is the single list of operations the CLI dispatches (``_dispatch_funcs``);
an MCP or HTTP surface would reference the same functions by name. It knows nothing
about any of those surfaces.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from bindmark.book import build as _build
from bindmark.checks import format_report, lint as _lint
from bindmark.cut import apply_cut
from bindmark.source import FRONT_MATTER, read_chapter


def _jsonable(obj):
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    return obj


def build(
    *paths: str,
    out_dir: Optional[str] = None,
    title: Optional[str] = None,
    subtitle: str = "",
    summary: str = "",
    cut: str = "full",
    outputs: str = "chapters,book,agent,print",
    theme: Optional[str] = None,
    editions: Optional[str] = None,
) -> dict:
    """Build chapter pages, the book page, the agent edition (llms.txt) and the print page.

    PATHS are chapter files or folders. --cut public strips private spans and fails closed.
    --outputs is a comma-separated subset. --theme is a tokens file (.yaml/.json) or a
    CSS file; --editions an editions.yaml. Output goes to build/<cut>/<edition> by default.
    """
    return _jsonable(
        _build(
            list(paths) or ["."],
            out_dir=out_dir,
            title=title,
            subtitle=subtitle,
            summary=summary,
            cut=cut,
            outputs=[o.strip() for o in outputs.split(",") if o.strip()],
            theme=theme,
            editions=editions,
        )
    )


def lint(
    *paths: str,
    thresholds: Optional[str] = None,
    editions: Optional[str] = None,
    theme: Optional[str] = None,
    profile: Optional[str] = None,
    as_json: bool = False,
):
    """Lint chapters: figure density on the human-visible words, figure records, markers, roles.

    Warnings never block a build. --thresholds is a YAML file overriding the defaults;
    --theme the tokens figures may use. --profile report measures an ordinary report or page
    (folds, tables and diagrams as visuals, opening paragraph, links, no book checks); the
    default is book. --as-json prints the report (ok, counts, chapters, findings).
    """
    report = _lint(
        list(paths) or ["."],
        thresholds=thresholds,
        editions=editions,
        theme=theme,
        profile=profile,
    )
    return report if as_json else format_report(report)


def cut(path: str, *, cut: str = "public", out: Optional[str] = None) -> str:
    """Print (or write to --out) one chapter as the given cut sees it: front matter kept, spans resolved."""
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    ch = read_chapter(p)
    body = apply_cut(ch.body, cut, visibility=ch.visibility, source=str(p))
    m = FRONT_MATTER.match(text)
    head = text[: m.end()] + "\n" if m else ""
    result = head + body
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(result, encoding="utf-8")
        return str(out)
    return result


_dispatch_funcs = [build, lint, cut]

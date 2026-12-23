# SPDX-License-Identifier: MIT
"""The agent edition: one plain Markdown file per chapter, an ``llms.txt`` index and an ``llms-full.txt``.

Disclosure for an agent is by file: ``llms.txt`` (a title, a one-paragraph summary, a
list of links, after the llmstxt.org proposal), then one Markdown file per chapter
that starts with its summary, with figures described inline (caption, description and
a link to the image) instead of shown. Images are copied beside the edition, SVGs
cleaned by the same cut rules as the page, and every file is written through the
checked writer (:func:`bindmark.cut.write_checked`).
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Optional

from bindmark.cut import (
    clean_svg,
    cut_chapters,
    load_chapter,
    refuse_markers,
    write_checked,
)
from bindmark.editions import EditionsSpec, resolve_actions, select_edition
from bindmark.figures import (
    Figure,
    check_figure_cut,
    complete_figure,
    iter_figures,
    map_figure_lines,
)
from bindmark.output import fill_folder, final_path, sources_digest
from bindmark.render import ChapterLike
from bindmark.source import PathLike

FIGURES_DIR = "figures"
AGENT_FOLDERS = (".", FIGURES_DIR)  # where the edition's files go, under its out_dir


def _copy_figure(source: Path, target: Path, cut: str) -> None:
    if source.suffix.lower() == ".svg":
        svg = clean_svg(source.read_text(encoding="utf-8"), cut, source=str(source))
        write_checked(target, svg, source=str(source))
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def _describe(
    fig: Figure, k: int, base_dir: Path, out_dir: Optional[Path], cut: str
) -> str:
    check_figure_cut(fig, cut)
    fig = complete_figure(fig, base_dir)
    link = fig.src
    if not fig.is_remote and out_dir is not None:
        source = fig.path(base_dir)
        if source.is_file():  # copy the image so the agent edition is self-contained
            _copy_figure(source, out_dir / FIGURES_DIR / source.name, cut)
            link = f"{FIGURES_DIR}/{source.name}"
    lines = [f"> **Figure {k}.** {fig.caption}"]
    if fig.description:
        lines += [">", f"> {fig.description}"]
    lines += [">", f"> Image: [{Path(fig.src).name}]({link})"]
    return "\n".join(lines)


def chapter_markdown(
    chapter: ChapterLike,
    *,
    cut: str = "full",
    editions: EditionsSpec = None,
    edition: str = "agent",
    out_dir: Optional[PathLike] = None,
) -> str:
    """One chapter as the agent edition sees it, as plain Markdown.

    ``out_dir`` is where the file will be written: figure images are copied to its
    ``figures/`` folder and linked from there, so the edition is self-contained.
    """
    ch = load_chapter(chapter, cut=cut)
    actions = resolve_actions(edition, editions)
    md = select_edition(
        ch.body, edition, editions=editions, fmt="markdown", source=str(ch.path)
    )
    mode = actions.get("figures", "describe")
    out = Path(out_dir).resolve() if out_dir else None
    if mode == "describe":
        md = map_figure_lines(md, lambda f, k: _describe(f, k, ch.base_dir, out, cut))
    elif mode == "exclude":
        md = map_figure_lines(md, lambda f, k: None)
    else:  # 'show': the image lines stay, but a web image is still refused in public
        for fig in iter_figures(md):
            check_figure_cut(fig, cut, source=str(ch.path))
    md = md.strip("\n") + "\n"
    h1 = re.match(r"^#\s+.*\n", md)
    lead = f"> {ch.summary}\n\n" if ch.summary else ""
    if h1:
        return md[: h1.end()] + "\n" + lead + md[h1.end() :].lstrip("\n")
    return f"# {ch.title}\n\n{lead}{md}"


def llms_txt(title: str, summary: str, entries: list) -> str:
    """An ``llms.txt`` index: ``entries`` are ``(title, link, summary)`` tuples."""
    lines = [f"# {title}", ""]
    if summary:
        lines += [f"> {summary}", ""]
    lines += ["## Chapters", ""]
    for t, link, s in entries:
        lines.append(f"- [{t}]({link})" + (f": {s}" if s else ""))
    return "\n".join(lines) + "\n"


def agent_edition(
    chapters: list,
    *,
    out_dir: PathLike,
    title: str,
    summary: str = "",
    cut: str = "full",
    editions: EditionsSpec = None,
) -> dict:
    """Write the agent edition of already-cut chapters into ``out_dir``, removing nothing.

    :func:`build_agent_edition` also clears what an earlier public build left there.
    """
    refuse_markers([title, summary], source="book title or summary")
    out_dir = Path(out_dir)
    written, entries, full = [], [], []
    for ch in chapters:
        md = chapter_markdown(ch, cut=cut, editions=editions, out_dir=out_dir)
        written.append(write_checked(out_dir / f"{ch.stem}.md", md))
        entries.append((ch.title, f"{ch.stem}.md", ch.summary))
        full.append(md)
    index = write_checked(out_dir / "llms.txt", llms_txt(title, summary, entries))
    head = f"# {title}\n\n" + (f"> {summary}\n\n" if summary else "")
    full_path = write_checked(out_dir / "llms-full.txt", head + "\n---\n\n".join(full))
    return {"chapters": written, "llms_txt": index, "llms_full": full_path}


def build_agent_edition(
    paths,
    *,
    out_dir: PathLike,
    title: str,
    summary: str = "",
    cut: str = "full",
    editions: EditionsSpec = None,
) -> dict:
    """Write the agent edition to ``out_dir``: ``<stem>.md`` per chapter, ``llms.txt``, ``llms-full.txt``.

    A public build removes the files an earlier build left there (:mod:`bindmark.output`).

    Returns ``{'chapters': [paths], 'llms_txt': path, 'llms_full': path, 'skipped': [paths]}``.
    """
    chapters, skipped = cut_chapters(paths, cut)
    out_dir = Path(out_dir)
    with fill_folder(
        out_dir,
        outputs=["agent"],
        folders=AGENT_FOLDERS,
        cut=cut,
        sources=sources_digest(chapters, cut),
    ) as stages:
        out = agent_edition(
            chapters,
            out_dir=stages["agent"],
            title=title,
            summary=summary,
            cut=cut,
            editions=editions,
        )
    out = {k: final_path(v, stages, out_dir) for k, v in out.items()}
    return {**out, "skipped": skipped}

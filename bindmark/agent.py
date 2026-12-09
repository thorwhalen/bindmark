"""The agent edition: one plain Markdown file per chapter, an ``llms.txt`` index and an ``llms-full.txt``.

Disclosure for an agent is by file: ``llms.txt`` (a title, a one-paragraph summary, a
list of links, after the llmstxt.org proposal), then one Markdown file per chapter
that starts with its summary, with figures described inline (caption, description and
a link to the image) instead of shown.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Optional

from bindmark.cut import PrivateFileError
from bindmark.editions import EditionsSpec, resolve_actions, select_edition
from bindmark.figures import Figure, complete_figure, map_figure_lines
from bindmark.render import ChapterLike, load_chapter
from bindmark.source import PathLike, chapter_paths

FIGURES_DIR = "figures"


def _describe(fig: Figure, k: int, base_dir: Path, out_dir: Optional[Path]) -> str:
    fig = complete_figure(fig, base_dir)
    link = fig.src
    if not fig.is_remote and out_dir is not None:
        source = fig.path(base_dir)
        if source.is_file():  # copy the image so the agent edition is self-contained
            (out_dir / FIGURES_DIR).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, out_dir / FIGURES_DIR / source.name)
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
        md = map_figure_lines(md, lambda f, k: _describe(f, k, ch.base_dir, out))
    elif mode == "exclude":
        md = map_figure_lines(md, lambda f, k: None)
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

    Returns ``{'chapters': [paths], 'llms_txt': path, 'llms_full': path, 'skipped': [paths]}``.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written, entries, full, skipped = [], [], [], []
    for p in chapter_paths(paths):
        try:
            ch = load_chapter(p, cut=cut)
        except PrivateFileError:
            skipped.append(Path(p))
            continue
        md = chapter_markdown(ch, editions=editions, out_dir=out_dir)
        target = out_dir / f"{ch.stem}.md"
        target.write_text(md, encoding="utf-8")
        written.append(target)
        entries.append((ch.title, target.name, ch.summary))
        full.append(md)
    index = out_dir / "llms.txt"
    index.write_text(llms_txt(title, summary, entries), encoding="utf-8")
    head = f"# {title}\n\n" + (f"> {summary}\n\n" if summary else "")
    full_path = out_dir / "llms-full.txt"
    full_path.write_text(head + "\n---\n\n".join(full), encoding="utf-8")
    return {
        "chapters": written,
        "llms_txt": index,
        "llms_full": full_path,
        "skipped": skipped,
    }

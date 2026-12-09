"""Build everything a book needs from one call: chapter pages, the assembled book, the agent edition, print.

Output layout under ``out_dir`` (default ``build/<cut>``)::

    html/<stem>.html      one page per chapter, human edition
    book.html             all chapters in one page, human edition
    agent/<stem>.md       agent edition, one Markdown file per chapter
    agent/llms.txt        the index; agent/llms-full.txt, everything in one file
    print/book.print.html the 'human-pdf' output (details moved to end notes), via ``renderer=``

The ``renderer=`` seam turns the print page into the print artifact. Its default,
:func:`print_html`, writes the HTML with its print stylesheet: open it in a browser and
print to PDF. A replacement is any ``(html, out_stem) -> Path`` callable, for example
WeasyPrint or a headless browser (see the README); Pandoc with Typst, or Quarto, would
take the Markdown instead and are later replacements, not built here.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

from bindmark.agent import build_agent_edition
from bindmark.cut import PrivateFileError, apply_cut
from bindmark.editions import EditionsSpec, load_editions
from bindmark.render import assemble_book, build_chapter
from bindmark.source import PathLike, chapter_paths, read_chapter
from bindmark.theme import ThemeSpec

Renderer = Callable[[str, Path], Path]
PRINT_OUTPUT = "human-pdf"


def print_html(html: str, out_stem: Path) -> Path:
    """The default renderer: write ``<out_stem>.print.html``, ready for the browser's print to PDF."""
    out = Path(f"{out_stem}.print.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out


def _default_title(paths: list) -> str:
    parent = paths[0].resolve().parent
    name = (
        parent.parent.name
        if parent.name in ("chapters", "src", "docs")
        else parent.name
    )
    return name.replace("-", " ").replace("_", " ").strip().capitalize() or "Book"


def build(
    paths,
    *,
    out_dir: Optional[PathLike] = None,
    title: Optional[str] = None,
    subtitle: str = "",
    summary: str = "",
    cut: str = "full",
    theme: ThemeSpec = None,
    editions: EditionsSpec = None,
    renderer: Optional[Renderer] = None,
) -> dict:
    """Build chapter pages, the book page, the agent edition and the print artifact.

    ``paths`` are chapter files or folders of them. In the public cut, chapters marked
    ``visibility: private`` are skipped and listed under ``'skipped'``; every other cut
    problem raises before anything is written.

    Returns a dict of the written paths.
    """
    chapters = chapter_paths(paths)
    cfg = load_editions(editions)
    out_dir = Path(out_dir) if out_dir else Path("build") / cut
    title = title or _default_title(chapters)
    renderer = renderer or print_html

    included, skipped = [], []
    for p in chapters:  # check every chapter before writing anything (fail closed)
        ch = read_chapter(p)
        try:
            apply_cut(ch.body, cut, visibility=ch.visibility, source=str(p))
        except PrivateFileError:
            skipped.append(p)
            continue
        included.append(p)
    if not included:
        raise PrivateFileError(
            "every chapter is private; nothing to build in the public cut"
        )

    stems = [p.stem for p in included]
    pages = [
        build_chapter(
            p, out_dir=out_dir / "html", cut=cut, theme=theme, editions=cfg, stems=stems
        )
        for p in included
    ]
    book = out_dir / "book.html"
    book.write_text(
        assemble_book(
            included, title=title, subtitle=subtitle, cut=cut, theme=theme, editions=cfg
        ),
        encoding="utf-8",
    )
    agent = build_agent_edition(
        included,
        out_dir=out_dir / "agent",
        title=title,
        summary=summary,
        cut=cut,
        editions=cfg,
    )
    print_edition = PRINT_OUTPUT if PRINT_OUTPUT in cfg["outputs"] else "human"
    print_page = assemble_book(
        included,
        title=title,
        subtitle=subtitle,
        edition=print_edition,
        cut=cut,
        theme=theme,
        editions=cfg,
    )
    (out_dir / "print").mkdir(parents=True, exist_ok=True)
    printed = renderer(print_page, out_dir / "print" / "book")
    return {
        "out_dir": out_dir,
        "chapters": pages,
        "book": book,
        "agent": agent["chapters"],
        "llms_txt": agent["llms_txt"],
        "llms_full": agent["llms_full"],
        "print": printed,
        "skipped": skipped,
    }

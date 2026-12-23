# SPDX-License-Identifier: MIT
"""Build what a book needs in one call: chapter pages, the assembled book, the agent edition, print.

Output layout under ``out_dir`` (default ``build/<cut>``), one folder per edition::

    human/<stem>.html           'chapters': one page per chapter
    human/book.html             'book': all chapters in one page
    human/print/book.print.html 'print': the 'human-pdf' output (details as end notes), via renderer=
    agent/<stem>.md             'agent': one Markdown file per chapter,
    agent/llms.txt                       the index, llms-full.txt, and figures/

A public build removes the files an earlier build left there (:mod:`bindmark.output`).
``outputs=`` picks which of the four to build (all by default). Which chapters the cut
holds, the private-file skip, the remnant scan of every written file and this layout
all live here and in :mod:`bindmark.cut`, so a caller needs nothing but this call.

The ``renderer=`` seam turns the print page into the print artifact. It writes to the
``out_stem`` it is given, which is in a temporary folder; the build then copies every
file it finds there into ``out_dir`` and returns the final path. Its default,
:func:`print_html`, writes the HTML with its print stylesheet: open it in a browser and
print to PDF. A replacement is any ``(html, out_stem) -> Path`` callable, for example
WeasyPrint (annals' ``annals.render.html_to_pdf`` wraps it, bytes only) or a headless
browser; Pandoc with Typst, or Quarto, would take the Markdown instead and are later
replacements, not built here.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Iterable, Optional

from bindmark.agent import AGENT_FOLDERS, agent_edition
from bindmark.cut import assert_no_remnants, cut_chapters, refuse_markers, write_checked
from bindmark.editions import EditionsSpec, load_editions
from bindmark.output import fill_folder, final_path, sources_digest
from bindmark.render import book_page, build_chapter
from bindmark.source import PathLike
from bindmark.theme import ThemeSpec

Renderer = Callable[[str, Path], Path]
OUTPUTS = ("chapters", "book", "agent", "print")
HUMAN, AGENT, PRINT_OUTPUT = "human", "agent", "human-pdf"
PRINT_DIR = "print"
FOLDERS = (HUMAN, f"{HUMAN}/{PRINT_DIR}", *(f"{AGENT}/{f}" for f in AGENT_FOLDERS))


def print_html(html: str, out_stem: Path) -> Path:
    """The default renderer: write ``<out_stem>.print.html``, ready for the browser's print to PDF."""
    return write_checked(Path(f"{out_stem}.print.html"), html)


def _default_title(chapters: list) -> str:
    parent = chapters[0].path.resolve().parent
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
    outputs: Iterable[str] = OUTPUTS,
    theme: ThemeSpec = None,
    editions: EditionsSpec = None,
    renderer: Optional[Renderer] = None,
) -> dict:
    """Build the requested ``outputs`` of a book into ``out_dir`` (see the module docstring).

    ``paths`` are chapter files or folders of them. In the public cut, chapters marked
    ``visibility: private`` are skipped and listed under ``'skipped'``; every other cut
    problem raises. A build that raises leaves ``out_dir`` as it was.

    A public build removes what an earlier build wrote there and this one does not make,
    outputs it was not asked for included, unless those came from the same chapters and
    figures. Files bindmark did not write are left and named in a
    :class:`bindmark.output.LeftoverWarning`.

    Returns a dict of the written paths: ``out_dir``, ``skipped``, and one entry per
    output built (``chapters``, ``book``, ``agent``, ``llms_txt``, ``llms_full``, ``print``).
    """
    outputs = tuple(outputs)
    unknown = set(outputs) - set(OUTPUTS)
    if unknown:
        raise ValueError(
            f"unknown outputs {sorted(unknown)} (known: {', '.join(OUTPUTS)})"
        )
    chapters, skipped = cut_chapters(
        paths, cut
    )  # every chapter checked before any write
    cfg = load_editions(editions)
    out_dir = Path(out_dir) if out_dir else Path("build") / cut
    title = title or _default_title(chapters)
    refuse_markers([title, subtitle, summary], source="book title, subtitle or summary")
    renderer = renderer or print_html

    result: dict = {}
    with fill_folder(
        out_dir,
        outputs=[o for o in OUTPUTS if o in outputs],
        folders=FOLDERS,
        cut=cut,
        sources=sources_digest(chapters, cut),
    ) as stages:
        if "chapters" in outputs:
            stems = [c.stem for c in chapters]
            result["chapters"] = [
                build_chapter(
                    ch,
                    out_dir=stages["chapters"] / HUMAN,
                    cut=cut,
                    theme=theme,
                    editions=cfg,
                    stems=stems,
                )
                for ch in chapters
            ]
        common = dict(
            title=title, subtitle=subtitle, cut=cut, theme=theme, editions=cfg
        )
        if "book" in outputs:
            result["book"] = write_checked(
                stages["book"] / HUMAN / "book.html", book_page(chapters, **common)
            )
        if "agent" in outputs:
            agent = agent_edition(
                chapters,
                out_dir=stages["agent"] / AGENT,
                title=title,
                summary=summary,
                cut=cut,
                editions=cfg,
            )
            result.update(
                agent=agent["chapters"],
                llms_txt=agent["llms_txt"],
                llms_full=agent["llms_full"],
            )
        if "print" in outputs:
            edition = PRINT_OUTPUT if PRINT_OUTPUT in cfg["outputs"] else HUMAN
            page = assert_no_remnants(
                book_page(chapters, edition=edition, **common), source="print page"
            )
            print_dir = stages["print"] / HUMAN / PRINT_DIR
            print_dir.mkdir(parents=True)
            result["print"] = renderer(page, print_dir / "book")
    result = {k: final_path(v, stages, out_dir) for k, v in result.items()}
    return {"out_dir": out_dir, "skipped": skipped, **result}

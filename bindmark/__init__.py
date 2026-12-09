"""bindmark: bind Markdown chapters and SVG figures into a book.

One source, several outputs: self-contained themed HTML per chapter and for the whole
book, a human edition and an agent edition chosen by block role, a public cut that
strips private spans and fails closed, ``llms.txt`` for agents, a print page, and a
figure lint that measures how visual the human edition is.

>>> from bindmark import select_edition, apply_cut
>>> apply_cut("a <!-- private:begin -->b<!-- private:end --> c", "public", visibility="public")
'a  c'
"""

from bindmark.agent import build_agent_edition, chapter_markdown, llms_txt
from bindmark.book import build, print_html
from bindmark.charts import ARROW_DEFS, bar_chart, series_class, svg_open, timeline
from bindmark.cut import CutError, PrivateFileError, apply_cut, find_spans
from bindmark.editions import (
    EditionError,
    load_editions,
    parse_blocks,
    render_blocks,
    resolve_actions,
    select_edition,
)
from bindmark.figures import Figure, iter_figures, parse_figure_line
from bindmark.checks import format_report, lint, lint_chapter, load_thresholds
from bindmark.render import (
    FigureError,
    assemble_book,
    build_book,
    build_chapter,
    chapter_html,
    page_html,
)
from bindmark.source import Chapter, chapter_paths, read_chapter, split_front_matter
from bindmark.theme import Theme, default_theme, resolve_theme

__all__ = [
    "build",
    "build_chapter",
    "build_book",
    "build_agent_edition",
    "lint",
    "apply_cut",
    "select_edition",
    "chapter_html",
    "assemble_book",
    "chapter_markdown",
    "llms_txt",
    "page_html",
    "print_html",
    "lint_chapter",
    "format_report",
    "load_thresholds",
    "load_editions",
    "resolve_actions",
    "parse_blocks",
    "render_blocks",
    "find_spans",
    "read_chapter",
    "chapter_paths",
    "split_front_matter",
    "parse_figure_line",
    "iter_figures",
    "bar_chart",
    "timeline",
    "svg_open",
    "series_class",
    "ARROW_DEFS",
    "Theme",
    "default_theme",
    "resolve_theme",
    "Chapter",
    "Figure",
    "CutError",
    "PrivateFileError",
    "EditionError",
    "FigureError",
]

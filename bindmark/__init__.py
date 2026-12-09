# SPDX-License-Identifier: MIT
"""bindmark: bind Markdown chapters and SVG figures into a book.

One source, several outputs: self-contained themed HTML per chapter and for the whole
book, a human and an agent edition chosen by block role, a public cut that strips
private spans and fails closed, ``llms.txt`` for agents, a print page, and a figure
lint that measures how visual the human edition is.

The names below are the consumer API; everything else is importable from its module
(``bindmark.render``, ``bindmark.agent``, ``bindmark.checks``, ...).

>>> from bindmark import apply_cut
>>> apply_cut("a <!-- private:begin -->b<!-- private:end --> c", "public", visibility="public")
'a  c'
"""

from bindmark.book import build
from bindmark.charts import bar_chart, timeline
from bindmark.checks import Finding, lint
from bindmark.cut import CutError, PrivateFileError, apply_cut
from bindmark.editions import default_editions_text, select_edition
from bindmark.render import chapter_html
from bindmark.source import chapter_paths
from bindmark.theme import Theme

__all__ = [
    "build",
    "lint",
    "Finding",
    "apply_cut",
    "select_edition",
    "chapter_html",
    "chapter_paths",
    "Theme",
    "bar_chart",
    "timeline",
    "CutError",
    "PrivateFileError",
    "default_editions_text",
]

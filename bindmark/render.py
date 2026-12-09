# SPDX-License-Identifier: MIT
"""Render chapters to self-contained, themed HTML: one page per chapter, or one assembled book.

The pipeline for a chapter is: read, cut (fail closed), select the edition, turn each
figure into a numbered ``<figure>`` (SVG inlined so it follows the reader's light or
dark theme, raster images embedded as data URIs), render the Markdown, wrap wide
tables in a scroller, rewrite links between chapters, and wrap it all in one page with
one stylesheet. The page loads no script and no remote resource.

The cut rules come from :mod:`bindmark.cut` only: which chapters a cut holds
(:func:`~bindmark.cut.cut_chapters`), how an inlined SVG is cleaned
(:func:`~bindmark.cut.clean_svg`), and the writer that scans every output
(:func:`~bindmark.cut.write_checked`). In the public cut a web image is refused.
"""

from __future__ import annotations

import base64
import mimetypes
import re
from html import escape
from pathlib import Path
from typing import Iterable, Optional, Union

import markdown

from bindmark.cut import (
    assert_no_remnants,
    clean_svg,
    cut_chapters,
    load_chapter,
    write_checked,
)
from bindmark.editions import EditionsSpec, select_edition
from bindmark.figures import Figure, check_figure_cut, complete_figure, map_figure_lines
from bindmark.source import Chapter, PathLike
from bindmark.theme import ThemeSpec, resolve_theme

EXTENSIONS = ["tables", "fenced_code", "toc", "attr_list", "md_in_html"]

ChapterLike = Union[Chapter, PathLike]


class FigureError(FileNotFoundError):
    """A figure's file is missing or unreadable: the build stops and says which."""


def _plain(md_text: str) -> str:
    return re.sub(r"[*_`]", "", md_text).strip()


def _inline_md(md_text: str) -> str:
    html = markdown.markdown(md_text)
    return re.sub(r"^<p>(.*)</p>$", r"\1", html.strip(), flags=re.S)


def _svg_markup(path: Path, label: str, cut: str) -> str:
    svg = clean_svg(path.read_text(encoding="utf-8"), cut, source=str(path))
    svg = re.sub(r"<\?xml.*?\?>", "", svg, flags=re.S)
    svg = re.sub(r"<!DOCTYPE[^>]*>", "", svg, flags=re.S).strip()

    def add_label(m: re.Match) -> str:
        tag = m.group(0)
        if "aria-label" in tag or not label:
            return tag
        return (
            tag[:-1].rstrip("/")
            + f' role="img" aria-label="{escape(label)}"'
            + ("/>" if tag.endswith("/>") else ">")
        )

    return re.sub(r"<svg\b[^>]*>", add_label, svg, count=1)


def figure_html(fig: Figure, base_dir: Path, *, number: str, cut: str = "full") -> str:
    """The ``<figure>`` for one figure record: the image, then 'Figure N.' and the caption."""
    check_figure_cut(fig, cut)
    alt = _plain(fig.claim or fig.caption)
    if fig.is_remote:
        media = f'<img src="{escape(fig.src)}" alt="{escape(alt)}">'
    else:
        path = fig.path(base_dir)
        if not path.is_file():
            raise FigureError(
                f"figure '{fig.id}' (line {fig.lineno}): file not found: {path}"
            )
        if path.suffix.lower() == ".svg":
            media = _svg_markup(path, alt, cut)
        else:
            mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            data = base64.b64encode(path.read_bytes()).decode("ascii")
            media = f'<img src="data:{mime};base64,{data}" alt="{escape(alt)}">'
    caption = f'<span class="fig-num">Figure {number}.</span> {_inline_md(fig.caption)}'
    return f'<figure id="fig-{escape(fig.id)}"><div class="scroll">{media}</div><figcaption>{caption}</figcaption></figure>'


def _rewrite_links(html: str, link: callable, stems: set) -> str:
    def sub(m: re.Match) -> str:
        target, frag = m.group(1), m.group(2) or ""
        stem = Path(target).stem
        return f'href="{link(stem, frag)}"' if stem in stems else m.group(0)

    return re.sub(r'href="(?!https?:)([^"#]+?)\.md(#[^"]*)?"', sub, html)


def chapter_fragment(
    chapter: Chapter,
    *,
    edition: str = "human",
    editions: EditionsSpec = None,
    number_prefix: str = "",
    cut: str = "full",
) -> tuple[str, list]:
    """Render an already-cut chapter body to an HTML fragment; return it with its figures."""
    md_text = select_edition(
        chapter.body, edition, editions=editions, fmt="html", source=str(chapter.path)
    )
    figs: list = []

    def placeholder(fig: Figure, k: int) -> str:
        figs.append(complete_figure(fig, chapter.base_dir))
        return f"\nBINDMARKFIGURE{k}X\n"

    md_text = map_figure_lines(md_text, placeholder)
    html = markdown.markdown(md_text, extensions=EXTENSIONS)
    for k, fig in enumerate(figs, 1):
        block = figure_html(
            fig, chapter.base_dir, number=f"{number_prefix}{k}", cut=cut
        )
        html = html.replace(f"<p>BINDMARKFIGURE{k}X</p>", block).replace(
            f"BINDMARKFIGURE{k}X", block
        )
    html = re.sub(
        r"(<table>.*?</table>)", r'<div class="table-wrap">\1</div>', html, flags=re.S
    )
    return html, figs


def page_html(
    title: str, body: str, *, theme: ThemeSpec = None, body_class: str = ""
) -> str:
    """Wrap an HTML fragment into one self-contained page with the theme's stylesheet."""
    th = resolve_theme(theme)
    cls = f' class="{escape(body_class)}"' if body_class else ""
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
        f"<title>{escape(title)}</title>{th.head}<style>{th.stylesheet()}</style></head>"
        f"<body{cls}><main>{body}</main></body></html>"
    )


def _group_class(chapter: Chapter) -> str:
    g = chapter.meta.get("group")
    return f"group-{g}" if g not in (None, "") else ""


def chapter_html(
    chapter: ChapterLike,
    *,
    edition: str = "human",
    cut: str = "full",
    theme: ThemeSpec = None,
    editions: EditionsSpec = None,
    stems: Iterable[str] = (),
) -> str:
    """One chapter as a full HTML page. ``stems`` names sibling chapters whose ``.md`` links become ``.html``."""
    ch = load_chapter(chapter, cut=cut)
    html, _ = chapter_fragment(ch, edition=edition, editions=editions, cut=cut)
    html = _rewrite_links(html, lambda s, f: f"{s}.html{f}", set(stems) | {ch.stem})
    page = page_html(ch.title, html, theme=theme, body_class=_group_class(ch))
    return assert_no_remnants(page, source=str(ch.path))


def build_chapter(
    path: ChapterLike,
    *,
    out_dir: Optional[PathLike] = None,
    edition: str = "human",
    cut: str = "full",
    theme: ThemeSpec = None,
    editions: EditionsSpec = None,
    stems: Iterable[str] = (),
) -> Path:
    """Write one chapter's page to ``out_dir/<stem>.html`` (default: ``build/<cut>/<edition>``)."""
    stem = path.stem if isinstance(path, Chapter) else Path(path).stem
    out_dir = Path(out_dir) if out_dir else Path("build") / cut / edition
    page = chapter_html(
        path, edition=edition, cut=cut, theme=theme, editions=editions, stems=stems
    )
    return write_checked(out_dir / f"{stem}.html", page)


def _prefix_ids(html: str, prefix: str) -> str:
    """Prefix heading and figure ids, and the in-chapter ``#links`` that point at them."""
    ids = set(re.findall(r'<(?:h[1-6]|figure)\b[^>]*\bid="([^"]+)"', html))
    html = re.sub(
        r'(<(?:h[1-6]|figure)\b[^>]*\bid=")([^"]+)"',
        lambda m: f'{m.group(1)}{prefix}-{m.group(2)}"',
        html,
    )
    return re.sub(
        r'href="#([^"]+)"',
        lambda m: f'href="#{prefix}-{m.group(1)}"' if m.group(1) in ids else m.group(0),
        html,
    )


def book_page(
    chapters: list,
    *,
    title: str,
    subtitle: str = "",
    edition: str = "human",
    cut: str = "full",
    theme: ThemeSpec = None,
    editions: EditionsSpec = None,
) -> str:
    """Already-cut chapters as one page: a cover with contents, then one ``<section>`` each."""
    stems = {c.stem for c in chapters}
    sections, toc = [], []
    for i, ch in enumerate(chapters, 1):
        cid = f"ch-{ch.stem}"
        html, _ = chapter_fragment(
            ch, edition=edition, editions=editions, number_prefix=f"{i}.", cut=cut
        )
        html = _prefix_ids(html, cid)
        html = _rewrite_links(
            html, lambda s, f: f"#ch-{s}-{f[1:]}" if f else f"#ch-{s}", stems
        )
        toc.append((cid, ch.title, ch.meta.get("group", "")))
        cls = " ".join(filter(None, ["chapter", _group_class(ch)]))
        sections.append(f'<section class="{cls}" id="{cid}">{html}</section>')
    items = "".join(
        f'<li><a href="#{a}"><span class="chapter-mark{f" group-{escape(str(g))}" if g not in (None, "") else ""}">'
        f"</span>{escape(t)}</a></li>"
        for a, t, g in toc
    )
    sub = f"<p>{escape(subtitle)}</p>" if subtitle else ""
    cover = (
        f'<header class="cover"><h1>{escape(title)}</h1>{sub}'
        f'<nav class="book-toc"><h2>Contents</h2><ol>{items}</ol></nav></header>'
    )
    body = cover + '\n<hr class="chapter-break">\n'.join(sections)
    return assert_no_remnants(page_html(title, body, theme=theme), source=title)


def assemble_book(
    paths,
    *,
    title: str,
    subtitle: str = "",
    edition: str = "human",
    cut: str = "full",
    theme: ThemeSpec = None,
    editions: EditionsSpec = None,
) -> str:
    """All chapters (files or folders) as one page.

    In the public cut, chapters marked ``visibility: private`` are left out; any other
    cut problem stops the build.
    """
    chapters, _ = cut_chapters(paths, cut)
    return book_page(
        chapters,
        title=title,
        subtitle=subtitle,
        edition=edition,
        cut=cut,
        theme=theme,
        editions=editions,
    )


def build_book(
    paths,
    *,
    out: PathLike,
    title: str,
    subtitle: str = "",
    edition: str = "human",
    cut: str = "full",
    theme: ThemeSpec = None,
    editions: EditionsSpec = None,
) -> Path:
    """Write the assembled book page to ``out`` and return its path."""
    return write_checked(
        out,
        assemble_book(
            paths,
            title=title,
            subtitle=subtitle,
            edition=edition,
            cut=cut,
            theme=theme,
            editions=editions,
        ),
    )

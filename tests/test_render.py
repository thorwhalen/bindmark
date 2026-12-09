# SPDX-License-Identifier: MIT
import re

import pytest

from bindmark import CutError, chapter_html
from bindmark.render import FigureError, assemble_book, build_chapter


def test_chapter_page_is_self_contained(chapters_dir, tmp_path):
    out = build_chapter(
        chapters_dir / "01-starter.md", out_dir=tmp_path, stems=["02-method"]
    )
    html = out.read_text()
    assert html.startswith("<!doctype html>")
    assert (
        "<script" not in html and "<link" not in html
    )  # no script, no remote resource
    assert "<svg" in html and 'class="fig-num">Figure 1.</span>' in html
    assert 'aria-label="Hours to double in volume"' in html
    assert "<details" in html and "Checklist for feeding" not in html
    assert 'href="02-method.html#the-three-steps"' in html
    assert "--c1:" in html and "prefers-color-scheme: dark" in html


def test_public_cut_page_has_no_private_text(chapters_dir):
    html = chapter_html(chapters_dir / "01-starter.md", cut="public")
    assert "mill whose name" not in html and "ordinary unbleached" in html
    assert "private:" not in html


def test_public_cut_refuses_private_file(chapters_dir):
    with pytest.raises(CutError):
        chapter_html(chapters_dir / "03-notes.md", cut="public")


def test_book_assembly(chapters_dir):
    html = assemble_book(chapters_dir, title="A small bread book", cut="public")
    assert html.count('<section class="chapter') == 2  # the private chapter is left out
    assert "Private working notes" not in html
    assert 'href="#ch-02-method-the-three-steps"' in html
    assert "Figure 2.1." in html
    ids = re.findall(r'id="([^"]+)"', re.sub(r"<svg.*?</svg>", "", html, flags=re.S))
    assert len(ids) == len(set(ids))


def test_tables_scroll(chapters_dir):
    html = chapter_html(chapters_dir / "02-method.md")
    assert '<div class="table-wrap"><table>' in html


def test_missing_figure_stops(tmp_path):
    p = tmp_path / "c.md"
    p.write_text("# C\n\n![**Gone.** Missing.](nope.svg)\n")
    with pytest.raises(FigureError, match="nope.svg"):
        chapter_html(p)


def test_raster_figure_is_embedded(tmp_path):
    (tmp_path / "dot.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
    p = tmp_path / "c.md"
    p.write_text("# C\n\n![**A dot.** Small.](dot.png)\n")
    html = chapter_html(p)
    assert 'src="data:image/png;base64,' in html and 'alt="A dot."' in html


def test_theme_seam(chapters_dir, tmp_path):
    css = tmp_path / "t.css"
    css.write_text("body { background: hotpink; }")
    html = chapter_html(chapters_dir / "02-method.md", theme=css)
    assert "hotpink" in html and "--c1:" in html

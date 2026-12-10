# SPDX-License-Identifier: MIT
"""Gaps found on a first project: chapter order, anchors of left-out parts, theme CSS, colour lint."""

import re

import pytest

from bindmark import Theme, chapter_html, chapter_paths, lint
from bindmark.checks import foreign_colours, lint_chapter
from bindmark.figures import parse_figure_line
from bindmark.render import assemble_book
from bindmark.theme import _default_css, load_theme


def _write(folder, name, text):
    p = folder / name
    p.write_text(text, encoding="utf-8")
    return p


# --- chapter order -----------------------------------------------------------------


def test_folder_order_is_natural(tmp_path):
    for n in (1, 2, 10, 11):
        _write(tmp_path, f"ch{n}.md", f"# Chapter {n}\n")
    assert [p.name for p in chapter_paths(tmp_path)] == [
        "ch1.md",
        "ch2.md",
        "ch10.md",
        "ch11.md",
    ]


def test_front_matter_order_comes_first(tmp_path):
    _write(tmp_path, "a.md", "# A\n")
    _write(tmp_path, "b.md", "---\norder: 2\n---\n# B\n")
    _write(tmp_path, "c.md", "---\norder: 1\n---\n# C\n")
    assert [p.name for p in chapter_paths(tmp_path)] == ["c.md", "b.md", "a.md"]


def test_explicit_files_keep_their_order(tmp_path):
    a, b = _write(tmp_path, "ch10.md", "# A\n"), _write(tmp_path, "ch2.md", "# B\n")
    assert chapter_paths([a, b]) == [a, b]


# --- anchors of collapsed and left-out parts ----------------------------------------

LINKS = """---
visibility: public
---
# C

See [how it was run](#how-it-was-run), [the list](#checklist) and [nothing](#nowhere).

## How it was run {.detail}

Three jars.

## Checklist {.agent-only}

Step one.
"""


def test_detail_section_keeps_its_anchor(tmp_path):
    html = chapter_html(_write(tmp_path, "c.md", LINKS))
    # inside the collapsed content, so a browser opens the section on arrival
    assert re.search(
        r'<details class="detail">\s*<summary>[^<]*</summary>\s*<div id="how-it-was-run"></div>',
        html,
    )
    assert '<a href="#how-it-was-run">how it was run</a>' in html


def test_links_to_left_out_parts_are_dropped_text_kept(tmp_path):
    html = chapter_html(_write(tmp_path, "c.md", LINKS))
    assert "Step one" not in html  # agent-only is left out of the human edition
    assert 'href="#checklist"' not in html and "the list" in html
    assert 'href="#nowhere"' not in html and "nothing" in html


def test_book_keeps_detail_anchor_and_drops_dangling(tmp_path):
    _write(tmp_path, "c.md", LINKS)
    html = assemble_book(tmp_path, title="T")
    assert 'id="ch-c-how-it-was-run"' in html
    assert 'href="#ch-c-how-it-was-run"' in html
    assert "#ch-c-checklist" not in html


def test_endnotes_keep_the_anchor(tmp_path):
    html = chapter_html(_write(tmp_path, "c.md", LINKS), edition="human-pdf")
    assert '<span id="how-it-was-run"></span>' in html
    assert 'href="#how-it-was-run"' in html


def test_lint_reports_dangling_anchors(tmp_path):
    r = lint_chapter(_write(tmp_path, "c.md", LINKS))
    dangling = [f for f in r["findings"] if f["code"] == "dangling_anchor"]
    assert {f["severity"] for f in dangling} == {"warning"}
    messages = " ".join(f["message"] for f in dangling)
    assert "'#checklist'" in messages and "leaves out" in messages
    assert "'#nowhere'" in messages and "no heading" in messages
    assert "how-it-was-run" not in messages
    assert all(f["line"] == 3 for f in dangling)  # numbered as figure lines are


# --- theme CSS extends the default --------------------------------------------------


def test_theme_css_extends_the_default(tmp_path):
    tokens = _write(tmp_path, "theme.yaml", "css: 'h1 { color: hotpink; }'\n")
    sheet = load_theme(tokens).stylesheet()
    assert _default_css() in sheet and sheet.index("hotpink") > sheet.index(
        "details.detail"
    )


def test_theme_css_replaces_on_request(tmp_path):
    tokens = _write(
        tmp_path, "theme.yaml", "css: 'h1 { color: hotpink; }'\nreplace_css: true\n"
    )
    sheet = load_theme(tokens).stylesheet()
    assert "hotpink" in sheet and "details.detail" not in sheet
    assert "--c1:" in sheet  # the tokens are always there
    assert Theme(css="x{}", replace_css=True).stylesheet().endswith("x{}")


# --- colour lint reads colour values only -------------------------------------------


def test_colour_lint_ignores_text_content(tmp_path):
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" class="bm">'
        '<text class="fg">PR #171 closed issue #abc</text>'
        '<rect class="c1" stroke="#123456"/></svg>'
    )
    assert foreign_colours(svg, {"#16202a"}) == ["#123456"]
    figs = tmp_path / "figures"
    figs.mkdir()
    _write(figs, "f1.svg", svg.replace(' stroke="#123456"', ""))
    _write(
        tmp_path,
        "c.md",
        "---\nvisibility: public\n---\n# C\n\nSee f1.\n\n![**A claim.** Text.](figures/f1.svg)\n",
    )
    report = lint(tmp_path)
    assert not [f for f in report["findings"] if f["code"] == "figure_colour"]


def test_colour_lint_reads_style_blocks():
    svg = "<svg><style>.a{fill:#ff0000}</style><text>#00ff00</text></svg>"
    assert foreign_colours(svg, set()) == ["#ff0000"]


@pytest.mark.parametrize(
    "caption",
    ["**A claim.** Measured [3].", "See [the run](#r) [1, 2]", "Nested [see [3]]."],
)
def test_caption_with_brackets_is_still_a_figure(caption):
    assert parse_figure_line(f"![{caption}](x.svg)").caption == caption


@pytest.mark.parametrize(
    "line", ["![a](x.svg) and ![b](y.svg)", "![a ] b](x.svg)", "![a [ b](x.svg)"]
)
def test_unbalanced_or_two_images_are_not_a_figure(line):
    assert parse_figure_line(line) is None

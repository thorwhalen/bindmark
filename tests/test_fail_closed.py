# SPDX-License-Identifier: MIT
"""Every route private text could take to an output goes through the cut rules."""

import pytest

from bindmark import CutError, build, chapter_html
from bindmark.cut import clean_svg, write_checked

FRONT = "---\nvisibility: public\n{extra}---\n"


def _chapter(tmp_path, body, extra=""):
    p = tmp_path / "c.md"
    p.write_text(FRONT.format(extra=extra) + body)
    return p


def test_front_matter_markers_refused(tmp_path):
    p = _chapter(
        tmp_path,
        "# C\n",
        extra='summary: "x <!-- private:begin -->y<!-- private:end -->"\n',
    )
    with pytest.raises(CutError, match="front matter"):
        chapter_html(p, cut="public")


def test_figure_registry_markers_refused(tmp_path):
    (tmp_path / "f.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"></svg>')
    (tmp_path / "figures.yaml").write_text(
        'f: {description: "<!-- private:begin -->secret<!-- private:end -->"}\n'
    )
    p = _chapter(tmp_path, "# C\n\n![**Claim.** Cap.](f.svg)\n")
    with pytest.raises(CutError, match="figures.yaml"):
        build(p, out_dir=tmp_path / "out", cut="public", outputs=["agent"])


def test_svg_internals_go_through_the_cut(tmp_path):
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg"><!-- drafted for a client -->'
        "<metadata>owner notes</metadata><script>alert(1)</script>\n"
        "<!-- private:begin -->\n<title>secret title</title>\n<!-- private:end -->\n"
        '<rect class="c1"/></svg>'
    )
    (tmp_path / "f.svg").write_text(svg)
    p = _chapter(tmp_path, "# C\n\n![**Claim.** Cap.](f.svg)\n")
    html = chapter_html(p, cut="public")
    for leak in ("drafted for a client", "owner notes", "alert(1)", "secret title"):
        assert leak not in html
    full = chapter_html(p, cut="full")
    assert (
        "secret title" in full and "alert(1)" not in full
    )  # scripts never reach a page
    out = build(p, out_dir=tmp_path / "out", cut="public", outputs=["agent"])
    copied = (tmp_path / "out" / "agent" / "figures" / "f.svg").read_text()
    assert "secret title" not in copied and "owner notes" not in copied
    assert out["agent"]


def test_clean_svg_refuses_broken_markers():
    with pytest.raises(CutError):
        clean_svg("<svg><!-- private:begin --></svg>", "public")


def test_web_images_refused_in_public_cut(tmp_path):
    p = _chapter(tmp_path, "# C\n\n![**Claim.** Cap.](https://example.org/x.png)\n")
    assert 'src="https://example.org/x.png"' in chapter_html(p, cut="full")
    with pytest.raises(CutError, match="web image"):
        chapter_html(p, cut="public")
    with pytest.raises(CutError, match="web image"):
        build(p, out_dir=tmp_path / "out", cut="public", outputs=["agent"])


def test_title_markers_refused(tmp_path):
    p = _chapter(tmp_path, "# C\n")
    with pytest.raises(CutError):
        build(
            p,
            out_dir=tmp_path / "o",
            title="<!-- private:begin -->T<!-- private:end -->",
        )


def test_writer_scans_every_file(tmp_path):
    with pytest.raises(CutError, match="reached the output"):
        write_checked(tmp_path / "x.md", "fine\n<!-- private:begin -->\n")
    assert not (tmp_path / "x.md").exists()

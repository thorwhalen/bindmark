# SPDX-License-Identifier: MIT
from bindmark.agent import build_agent_edition, chapter_markdown, llms_txt


def test_chapter_markdown_describes_figures(chapters_dir, tmp_path):
    md = chapter_markdown(
        chapters_dir / "01-starter.md", cut="public", out_dir=tmp_path
    )
    assert md.startswith("# Keeping a starter\n\n> A starter is a culture")
    assert "![" not in md
    assert "> **Figure 1.**" in md and "Three horizontal bars" in md
    assert (
        "(figures/f01-rise.svg)" in md
        and (tmp_path / "figures" / "f01-rise.svg").is_file()
    )
    assert "Checklist for feeding" in md  # agent-only is in the agent edition
    assert "How the test was run" in md  # detail inline
    assert "mill whose name" not in md


def test_agent_edition_files(chapters_dir, tmp_path):
    out = build_agent_edition(
        chapters_dir,
        out_dir=tmp_path,
        title="Bread",
        summary="A test book.",
        cut="public",
    )
    assert [p.name for p in out["chapters"]] == ["01-starter.md", "02-method.md"]
    assert [p.name for p in out["skipped"]] == ["03-notes.md"]
    index = out["llms_txt"].read_text()
    assert index.startswith("# Bread\n\n> A test book.\n\n## Chapters")
    assert "- [The method](02-method.md): Three steps" in index
    full = out["llms_full"].read_text()
    assert "Keeping a starter" in full and "The three steps" in full


def test_llms_txt_shape():
    assert (
        llms_txt("T", "", [("A", "a.md", "")]) == "# T\n\n## Chapters\n\n- [A](a.md)\n"
    )

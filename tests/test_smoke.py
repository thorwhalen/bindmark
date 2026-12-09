# SPDX-License-Identifier: MIT
"""The one-command test: build the fixture book end to end, both cuts, through the CLI surface."""

from pathlib import Path

from bindmark import build as core_build
from bindmark.tools import build, cut, lint


def test_build_everything(chapters_dir, tmp_path):
    out = build(str(chapters_dir), out_dir=str(tmp_path / "full"), title="Bread")
    for key in ("book", "llms_txt", "llms_full", "print"):
        assert Path(out[key]).is_file()
    assert [Path(p).parent.name for p in out["chapters"]] == ["human"] * 3
    assert (
        Path(out["book"]).parent.name == "human"
        and Path(out["llms_txt"]).parent.name == "agent"
    )
    assert out["skipped"] == [] and Path(out["print"]).as_posix().endswith("human/print/book.print.html")
    printed = open(out["print"]).read()
    assert (
        "<details" not in printed and "How the test was run" in printed
    )  # detail moved to notes

    pub = build(
        str(chapters_dir), out_dir=str(tmp_path / "public"), title="Bread", cut="public"
    )
    assert len(pub["chapters"]) == 2 and pub["skipped"][0].endswith("03-notes.md")
    for path in Path(pub["out_dir"]).rglob("*"):
        if path.is_file():
            text = path.read_text(errors="ignore")
            assert (
                "mill whose name" not in text and "never leave the project" not in text
            )


def test_outputs_keyword(chapters_dir, tmp_path):
    out = core_build(chapters_dir, out_dir=tmp_path, cut="public", outputs=["agent"])
    assert set(out) == {"out_dir", "skipped", "agent", "llms_txt", "llms_full"}
    assert not (tmp_path / "human").exists()


def test_custom_renderer(chapters_dir, tmp_path):
    seen = {}

    def renderer(html, stem):
        seen["html"] = html
        p = Path(f"{stem}.txt")
        p.write_text("rendered")
        return p

    out = core_build(
        chapters_dir, out_dir=tmp_path, renderer=renderer, outputs=["print"]
    )
    assert out["print"].read_text() == "rendered" and "<html" in seen["html"]


def test_cli_lint_and_cut(chapters_dir, tmp_path):
    text = lint(str(chapters_dir))
    assert "0 errors" in text
    report = lint(str(chapters_dir), as_json=True)
    assert report["ok"] and set(report) == {"ok", "counts", "chapters", "findings"}
    assert set(report["findings"][0]) == {
        "code",
        "severity",
        "path",
        "line",
        "message",
        "section",
    }
    out = cut(str(chapters_dir / "01-starter.md"))
    assert (
        out.startswith("---\n")
        and "mill whose name" not in out
        and "ordinary unbleached" in out
    )
    written = cut(
        str(chapters_dir / "01-starter.md"), cut="full", out=str(tmp_path / "x.md")
    )
    assert "mill whose name" in open(written).read()

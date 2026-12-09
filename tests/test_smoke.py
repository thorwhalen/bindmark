"""The one-command test: build the fixture book end to end, both cuts, through the CLI surface."""

from bindmark.tools import build, cut, lint


def test_build_everything(chapters_dir, tmp_path):
    out = build(str(chapters_dir), out_dir=str(tmp_path / "full"), title="Bread")
    for key in ("book", "llms_txt", "llms_full", "print"):
        assert (tmp_path / "full").exists() and __import__("pathlib").Path(
            out[key]
        ).is_file()
    assert len(out["chapters"]) == 3 and out["skipped"] == []
    assert out["print"].endswith("book.print.html")
    printed = open(out["print"]).read()
    assert (
        "<details" not in printed and "How the test was run" in printed
    )  # detail moved to notes

    pub = build(
        str(chapters_dir), out_dir=str(tmp_path / "public"), title="Bread", cut="public"
    )
    assert len(pub["chapters"]) == 2 and pub["skipped"][0].endswith("03-notes.md")
    for path in pub["chapters"] + [pub["book"], pub["llms_full"], pub["print"]]:
        text = open(path).read()
        assert "mill whose name" not in text and "never leave the project" not in text


def test_custom_renderer(chapters_dir, tmp_path):
    from bindmark import build as core_build

    seen = {}

    def renderer(html, stem):
        seen["html"] = html
        p = stem.with_suffix(".txt")
        p.write_text("rendered")
        return p

    out = core_build(chapters_dir, out_dir=tmp_path, renderer=renderer)
    assert out["print"].read_text() == "rendered" and "<html" in seen["html"]


def test_cli_lint_and_cut(chapters_dir, tmp_path):
    text = lint(str(chapters_dir))
    assert "0 errors" in text
    assert lint(str(chapters_dir), as_json=True)["ok"]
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

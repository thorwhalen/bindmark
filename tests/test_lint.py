# SPDX-License-Identifier: MIT
from bindmark import lint
from bindmark.checks import lint_chapter, load_thresholds


def _codes(report):
    return {f["code"] for f in report["findings"]}


def test_fixture_corpus_is_clean_of_errors(chapters_dir):
    report = lint(chapters_dir)
    assert report["ok"]
    stats = {c["path"].rsplit("/", 1)[-1]: c["stats"] for c in report["chapters"]}
    s = stats["01-starter.md"]
    assert s["figures"] == 1
    # detail block, agent-only section, code, captions and references are not visible words
    assert 90 < s["visible_words"] < 140


def test_thresholds_produce_warnings(chapters_dir):
    strict = {
        "figures_per_1000_words": 10,
        "longest_run_words": 50,
        "section_words_without_figure": 100,
    }
    r = lint_chapter(chapters_dir / "02-method.md", thresholds=strict)
    codes = _codes(r)
    assert {"density", "longest_run", "section_without_figure"} <= codes
    assert all(f["severity"] in ("warning", "note") for f in r["findings"])


def test_figure_record_checks(tmp_path):
    (tmp_path / "a.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"></svg>')
    p = tmp_path / "c.md"
    p.write_text(
        "---\nvisibility: public\n---\n# C\n\n![No claim here.](a.svg)\n\n![**Gone.**](b.svg)\n"
    )
    r = lint_chapter(p)
    codes = _codes(r)
    assert {
        "figure_claim",
        "figure_description",
        "figure_reference",
        "figure_sees",
        "figure_source",
    } <= codes
    missing = [f for f in r["findings"] if f["code"] == "figure_missing"]
    assert missing and missing[0]["severity"] == "error"


def test_count_only_purposeful(chapters_dir):
    r = lint_chapter(
        chapters_dir / "02-method.md", thresholds={"count_only_purposeful": True}
    )
    assert r["stats"]["figures"] == 0  # f02-steps has no 'sees' line


def test_lint_reports_markers_and_roles_without_raising(tmp_path):
    p = tmp_path / "c.md"
    p.write_text("# C\n\n<!-- private:begin -->\nx\n\n::: {.bogus}\ny\n:::\n")
    r = lint_chapter(p)
    codes = _codes(r)
    assert "markers" in codes and "edition" in codes and "visibility" in codes


def test_levels_override():
    cfg = load_thresholds({"severity": {"density": "error"}})
    assert (
        cfg["severity"]["density"] == "error"
        and cfg["severity"]["longest_run"] == "warning"
    )

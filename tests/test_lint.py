# SPDX-License-Identifier: MIT
import pytest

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


# --- the report profile (an ordinary page, not a book chapter) ---------------------------


def _page(tmp_path, body, name="page.md"):
    p = tmp_path / name
    p.write_text(body, encoding="utf-8")
    return p


def _words(n):
    return " ".join(["word"] * n)


def test_off_mutes_a_check_and_bare_yaml_off_works(tmp_path):
    page = _page(tmp_path, "# T\n\n" + _words(40) + "\n")
    assert "visibility" in _codes(lint_chapter(page))  # a book chapter needs front matter
    yml = tmp_path / "t.yaml"
    yml.write_text("severity:\n  visibility: off\n", encoding="utf-8")  # YAML reads off as False
    assert "visibility" not in _codes(lint_chapter(page, thresholds=yml))
    with pytest.raises(ValueError, match="unknown lint severities"):
        load_thresholds({"severity": {"density": "loud"}})


def test_unknown_profile_is_refused():
    with pytest.raises(ValueError, match="unknown lint profile"):
        load_thresholds(profile="slides")


def test_report_profile_turns_book_checks_off(tmp_path):
    page = _page(tmp_path, "# T\n\n" + _words(300) + "\n")
    book = lint_chapter(page)
    report = lint_chapter(page, profile="report")
    assert "visibility" in _codes(book) and "visibility" not in _codes(report)


def test_details_blocks_are_folded_and_counted(tmp_path):
    body = (
        "# T\n\nShort lead [one](a.md) [two](b.md).\n\n"
        "<details><summary>More</summary>\n\n" + _words(500) + "\n\n</details>\n\n"
        "<details>\n" + _words(100) + "\n</details>\n\n" + _words(300) + "\n"
    )
    s = lint_chapter(_page(tmp_path, body), profile="report")["stats"]
    assert s["folds"] == 2
    assert 300 <= s["visible_words"] < 330  # the folded 600 words are not on show
    assert s["links"] == 2


def test_tables_and_diagram_fences_are_visuals(tmp_path):
    body = (
        "# T\n\nLead.\n\n" + _words(200) + "\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n"
        + _words(200) + "\n\n```mermaid\ngraph TD; A-->B\n```\n\n" + _words(200) + "\n\n```python\nx = 1\n```\n"
    )
    page = _page(tmp_path, body)
    report = lint_chapter(page, profile="report")
    assert report["stats"]["figures"] == 2  # the table and the mermaid, not the python
    assert report["stats"]["first_visual_at"] == 201
    book = lint_chapter(page)
    assert book["stats"]["figures"] == 0  # book chapters keep counting figures only
    assert book["stats"]["longest_run_words"] == 400  # the table breaks a run there, a diagram fence does not
    assert report["stats"]["longest_run_words"] == 201


def test_report_reading_checks(tmp_path):
    long_lead = _words(80)
    body = "# T\n\n" + long_lead + "\n\n" + "\n\n".join(_words(100) for _ in range(8)) + "\n"
    r = lint_chapter(_page(tmp_path, body), profile="report")
    codes = _codes(r)
    assert {"lead", "words_on_show", "page_first_visual", "links", "longest_run", "density"} <= codes
    assert r["stats"]["lead_words"] == 80
    # the same page under the book profile does not run the reading checks
    assert not {"lead", "words_on_show", "page_first_visual", "links"} & _codes(
        lint_chapter(_page(tmp_path, body, "b.md"))
    )


def test_short_pages_are_not_judged(tmp_path):
    r = lint_chapter(_page(tmp_path, "# T\n\n" + _words(60) + "\n"), profile="report")
    assert not {"lead", "links", "density", "page_first_visual"} & _codes(r)


def test_a_good_page_is_clean(tmp_path):
    body = (
        "# T\n\nA short lead with a [link](a.md) and another [link](b.md).\n\n"
        "| a | b |\n|---|---|\n| 1 | 2 |\n\n" + _words(120) + " [x](c.md) [y](d.md)\n\n"
        "```mermaid\ngraph TD; A-->B\n```\n\n" + _words(120) + " [z](e.md)\n"
    )
    r = lint_chapter(_page(tmp_path, body), profile="report")
    assert r["findings"] == [], r["findings"]

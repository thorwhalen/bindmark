# SPDX-License-Identifier: MIT
import re

import re
import xml.etree.ElementTree as ET

import pytest

from bindmark import Theme, bar_chart, chapter_html, timeline
from bindmark.charts import series_class
from bindmark.charts import series_class
from bindmark.theme import default_theme, load_theme, resolve_theme


def test_one_token_set_styles_page_and_svg():
    t = Theme(light={**default_theme().light, "c1": "#123456"})
    assert "--c1: #123456" in t.stylesheet()
    assert ".bm .c1{fill:var(--c1, #123456)}" in t.svg_style()


def test_svg_style_scoped_and_respects_data_theme():
    css = default_theme().svg_style()
    scopes = re.findall(r"([^}{\s]+(?:\[[^\]]*\])?\)?) \.c1\{", css)
    assert scopes and all(sc.startswith(".bm") for sc in scopes)  # every rule is scoped
    assert (
        '.bm:not([data-theme="light"]) .c1' in css
        and '.bm[data-theme="dark"] .c1' in css
    )


def test_resolve_theme(tmp_path):
    assert resolve_theme(None) is default_theme()
    t = Theme()
    assert resolve_theme(t) is t
    with pytest.raises(FileNotFoundError):
        resolve_theme("no/such.css")


def test_tokens_file_restyles_page_and_figures(tmp_path, chapters_dir):
    (tmp_path / "extra.css").write_text("body { letter-spacing: 0.01em; }")
    tokens = tmp_path / "theme.yaml"
    tokens.write_text('light: {c1: "#7a3cff"}\ndark: {c1: "#a98bff"}\ncss: extra.css\n')
    th = load_theme(tokens)
    assert th.light["c1"] == "#7a3cff" and th.light["fg"] == default_theme().light["fg"]
    html = chapter_html(chapters_dir / "01-starter.md", theme=tokens)
    assert "--c1: #7a3cff" in html and "letter-spacing: 0.01em" in html
    # the figure was drawn with the default theme; it reads the page's token first
    assert "fill:var(--c1, #2a78d6)" in html
    with pytest.raises(ValueError, match="unknown theme keys"):
        bad = tmp_path / "bad.yaml"
        bad.write_text("colours: {}\n")
        load_theme(bad)


def test_charts_are_themed_and_labelled():
    svg = bar_chart([("a", 3, 1), ("b", 1, None)], title="T", unit="u")
    assert svg.startswith('<svg xmlns="http://www.w3.org/2000/svg" class="bm"')
    assert 'class="c1"' in svg and 'class="muted"' in svg and "<style>" in svg
    tl = timeline(
        [("2026-02-01", "later", 2), ("2026-01-01", "first", 1)], title="When"
    )
    assert tl.index("first") < tl.index("later")


def test_series_class():
    assert series_class(2) == "c2" and series_class(2, kind="stroke") == "s2"
    with pytest.raises(ValueError):
        series_class(9)


def _bar_widths(svg):
    return [int(w) for w in re.findall(r'<rect [^>]*width="(\d+)"', svg)]


def test_bar_chart_reference_is_a_rule_not_a_bar():
    rows = [("Rules", 0.1, 1), ("Model A", 139, 1)]
    plain = bar_chart(rows, title="T")
    svg = bar_chart(rows, title="T", reference=(330, "budget"))
    assert svg.count("<rect") == plain.count("<rect") == 2
    assert "<line" in svg and "budget 330" in svg
    # the scale grows to include the limit: the longest bar is shorter than without it
    assert _bar_widths(svg)[1] < _bar_widths(plain)[1]
    # a reference at the maximum sits at the end of the plot (width 640, label_w 150, margin 60)
    top = bar_chart(rows, title="T", reference=(330, "budget"))
    assert 'x1="580"' in top and 'text-anchor="end"' in top


def test_bar_chart_reference_label_is_escaped():
    svg = bar_chart([("a", 3, 1)], title="T", reference=(2, "<b>&"))
    ET.fromstring(svg)
    assert "&lt;b&gt;&amp;" in svg


def test_series_accepts_any_integral():
    class Whole(int):  # stands in for numpy's ints, which register as numbers.Integral
        pass

    assert series_class(Whole(2)) == "c2"
    assert series_class(2, kind="stroke") == "s2"


def test_bar_chart_several_references():
    svg = bar_chart([("a", 3, 1)], title="T", reference=[(2, "low"), (9, "high")])
    assert svg.count("<line") == 2 and "low 2" in svg and "high 9" in svg


@pytest.mark.parametrize(
    "bad", ["x", 5, (1,), [(1, "a"), "b"], (True, "a"), (float("nan"), "a"), (float("inf"), "a"), (-5, "neg")]
)
def test_bar_chart_bad_reference_is_named(bad):
    with pytest.raises(ValueError, match="reference must be"):
        bar_chart([("a", 3, 1)], title="T", reference=bad)


@pytest.mark.parametrize("bad", ["2", 2.5, 0, 99, True])
def test_bad_series_names_the_range_and_the_value(bad):
    with pytest.raises(ValueError, match=r"series must be a whole number 1\.\.\d+ or None, not "):
        bar_chart([("a", 3, bad)], title="T")


def test_a_bar_chart_takes_six_series_and_refuses_a_seventh():
    rows = [(f"r{n}", n, n) for n in range(1, 7)]
    svg = bar_chart(rows, title="six")
    assert all(f'class="c{n}"' in svg for n in range(1, 7))
    for n in range(4, 7):  # every series has a colour in both themes' styles
        assert f".c{n}{{fill:var(--c{n}, #" in default_theme().svg_style()
    with pytest.raises(ValueError, match=r"1\.\.6"):
        bar_chart([("x", 1, 7)], title="seven")


def test_a_legend_names_the_series_under_the_bars():
    legend = {1: "chord tone", 2: "tension", 4: "avoid & <outside>"}
    svg = bar_chart([("a", 3, 1)], title="t", legend=legend)
    ET.fromstring(svg.replace("&nbsp;", " "))  # still well-formed (labels escaped)
    assert "avoid &amp; &lt;outside&gt;" in svg
    swatches = re.findall(r'<rect x="\d+" y="(\d+)" width="10" height="10" rx="2" class="(c\d)"/>', svg)
    assert [c for _, c in swatches] == ["c1", "c2", "c4"]
    bar_y = float(re.search(r'<rect x="150" y="(\d+)"', svg).group(1))
    assert all(int(y) > bar_y for y, _ in swatches)  # beneath the bars
    no_legend = bar_chart([("a", 3, 1)], title="t")
    height = lambda x: int(re.search(r'viewBox="0 0 \d+ (\d+)"', x).group(1))  # noqa: E731
    assert height(svg) > height(no_legend)


def test_a_long_legend_wraps_onto_more_rows_inside_the_width():
    legend = {n: f"a fairly long label {n}" for n in range(1, 7)}
    svg = bar_chart([("a", 3, 1)], title="t", legend=legend, width=400)
    rows = set(re.findall(r'<rect x="\d+" y="(\d+)" width="10" height="10"', svg))
    assert len(rows) >= 2
    xs = [int(x) for x in re.findall(r'<rect x="(\d+)" y="\d+" width="10" height="10"', svg)]
    assert max(xs) < 400


def test_a_legend_for_an_unknown_series_is_refused():
    with pytest.raises(ValueError, match=r"series must be a whole number"):
        bar_chart([("a", 1, 1)], title="t", legend={9: "nope"})
    assert bar_chart([("a", 1, 1)], title="t", legend={}) == bar_chart([("a", 1, 1)], title="t")

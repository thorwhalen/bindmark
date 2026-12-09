import pytest

from bindmark import (
    Theme,
    bar_chart,
    default_theme,
    resolve_theme,
    series_class,
    timeline,
)


def test_one_token_set_styles_page_and_svg():
    t = Theme(light={**default_theme().light, "c1": "#123456"})
    assert "--c1: #123456" in t.stylesheet()
    assert ".c1{fill:#123456}" in t.svg_style()


def test_resolve_theme():
    assert resolve_theme(None) is default_theme()
    t = Theme()
    assert resolve_theme(t) is t
    with pytest.raises(FileNotFoundError):
        resolve_theme("no/such.css")


def test_charts_are_themed_and_labelled():
    svg = bar_chart([("a", 3, 1), ("b", 1, None)], title="T", unit="u")
    assert svg.startswith("<svg") and svg.endswith("</svg>")
    assert 'class="c1"' in svg and 'class="muted"' in svg and "<style>" in svg
    tl = timeline(
        [("2026-02-01", "later", 2), ("2026-01-01", "first", 1)], title="When"
    )
    assert tl.index("first") < tl.index("later")


def test_series_class():
    assert series_class(2) == "c2" and series_class(2, kind="stroke") == "s2"
    with pytest.raises(ValueError):
        series_class(9)

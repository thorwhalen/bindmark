# SPDX-License-Identifier: MIT
import math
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
        '.bm:where(:not([data-theme="light"])) .c1' in css
        and '.bm:where([data-theme="dark"]) .c1' in css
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
    assert "fill:var(--c1, #0d5bd5)" in html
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


def _lab(hexcolour):
    c = [int(hexcolour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return _lab_of_linear([x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c])


def _lab_of_linear(lin):
    m = ((0.4124, 0.3576, 0.1805), (0.2126, 0.7152, 0.0722), (0.0193, 0.1192, 0.9505))
    white = (0.95047, 1.0, 1.08883)
    f = []
    for row, w in zip(m, white):
        t = sum(a * b for a, b in zip(row, lin)) / w
        f.append(t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116)
    return (116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2]))


def _seen_by(hexcolour, matrix):
    c = [int(hexcolour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    out = [max(0.0, min(1.0, sum(a * b for a, b in zip(row, lin)))) for row in matrix]
    return _lab_of_linear(out)


_DEUTERANOPIA = ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881))
_TRITANOPIA = ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900))
_PROTANOPIA = ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998))
MIN_STATUS_DISTANCE = 12  # series 4-6 from the text and status colours (a yellow cannot be both clear of amber and 3:1 on white)
MIN_SERIES_DISTANCE = 12  # Lab distance below which two series are hard to tell apart
MIN_SERIES_CIEDE2000 = 10  # the perceptual gate: CIE76 passes pairs (purple, blue) that CIEDE2000 does not


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("matrix", [None, _DEUTERANOPIA, _PROTANOPIA, _TRITANOPIA], ids=["normal", "deut", "prot", "trit"])
def test_the_six_series_colours_stay_apart_for_colour_blind_readers(mode, matrix):
    import itertools

    tokens = getattr(default_theme(), mode)
    seen = [(_lab(tokens[f"c{n}"]) if matrix is None else _seen_by(tokens[f"c{n}"], matrix)) for n in range(1, 7)]
    for a, b in itertools.combinations(range(6), 2):
        d = sum((x - y) ** 2 for x, y in zip(seen[a], seen[b])) ** 0.5
        assert d >= MIN_SERIES_DISTANCE, (mode, f"c{a + 1}", f"c{b + 1}", round(d, 1))


def test_a_theme_that_defines_only_three_series_still_styles_six():
    from bindmark.checks import foreign_colours
    from bindmark.theme import DARK_TOKENS, LIGHT_TOKENS

    three = {k: v for k, v in LIGHT_TOKENS.items() if k not in ("c4", "c5", "c6")}
    t = Theme(light={**three, "c1": "#123456"}, dark={**DARK_TOKENS, "c1": "#654321"})
    assert t.light["c4"] == LIGHT_TOKENS["c4"] and t.dark["c6"] == DARK_TOKENS["c6"]
    assert t.light["c1"] == "#123456" and t.dark["c1"] == "#654321"  # the theme's own tokens win
    assert all(f".c{n}{{fill:var(--c{n}, #" in t.svg_style() for n in range(1, 7))
    assert all(f"--c{n}: #" in t.root_css() for n in range(1, 7))  # the page defines them too
    svg = bar_chart([("a", 1, 1), ("b", 2, 4), ("c", 3, 6)], title="t", theme=t, legend={4: "x"})
    assert foreign_colours(svg, t.colours()) == []  # the figure colour lint agrees


def test_the_reference_line_stops_above_the_legend():
    svg = bar_chart([("a", 3, 1)], title="t", reference=(5, "budget"), legend={1: "x", 2: "y"}, width=300)
    y2 = int(re.search(r'<line [^>]*y2="(\d+)"', svg).group(1))
    legend_top = min(int(y) for y in re.findall(r'<rect x="\d+" y="(\d+)" width="10" height="10"', svg))
    assert y2 < legend_top


def test_a_label_wider_than_the_figure_is_cut_and_a_non_mapping_legend_refused():
    svg = bar_chart([("a", 1, 1)], title="t", legend={1: "x" * 200}, width=300)
    assert "…" in svg and "x" * 100 not in svg
    with pytest.raises(TypeError, match="mapping"):
        bar_chart([("a", 1, 1)], title="t", legend=[(1, "x")])


def test_the_timeline_takes_a_legend_that_sits_inside_the_canvas():
    svg = timeline([("2026-01", "a", 1), ("2026-02", "b", 4)], title="t", legend={1: "plan", 4: "tension"})
    height = int(re.search(r'viewBox="0 0 \d+ (\d+)"', svg).group(1))
    assert "plan" in svg and "tension" in svg and 'class="c4"' in svg
    assert all(int(y) + 10 <= height for y in re.findall(r'<rect x="\d+" y="(\d+)" width="10"', svg))
    assert "<rect" not in timeline([("2026-01", "a", 1)], title="t")  # no legend, none drawn
    rail_end = int(re.search(r'<line [^>]*y2="(\d+)"', svg).group(1))
    legend_top = min(int(y) for y in re.findall(r'<rect x="\d+" y="(\d+)" width="10"', svg))
    assert rail_end < legend_top  # the rail does not run through the labels


def test_wide_and_capital_labels_are_measured_wider_than_latin_lowercase():
    from bindmark.charts import _label_width

    assert _label_width("日本語", 10) == 30 and _label_width("ABC") > _label_width("abc")
    svg = bar_chart([("a", 1, 1)], title="t", legend={1: "日本語の凡例" * 10}, width=300)
    shown = re.search(r'class="muted t-small">([^<]*)<', svg).group(1)
    assert shown.endswith("…") and _label_width(shown) <= 300 - 8 - 10 - 6  # fits, where len() would have let 40 through


@pytest.mark.parametrize("matrix", [None, _DEUTERANOPIA, _PROTANOPIA, _TRITANOPIA], ids=["normal", "deut", "prot", "trit"])
def test_the_light_series_four_to_six_stay_clear_of_the_text_and_status_colours(matrix):
    tokens = default_theme().light
    seen = lambda h: _lab(h) if matrix is None else _seen_by(h, matrix)  # noqa: E731
    for n in (4, 5, 6):
        assert 35 <= _lab(tokens[f"c{n}"])[0] <= 65, f"c{n} is not mid lightness"
        for other in ("fg", "warn", "bad", "good"):
            d = sum((x - y) ** 2 for x, y in zip(seen(tokens[f"c{n}"]), seen(tokens[other]))) ** 0.5
            assert d >= MIN_STATUS_DISTANCE, (f"c{n}", other, round(d, 1))


def test_a_legend_label_is_cut_in_linear_time_and_never_wider_than_the_room():
    import time

    from bindmark.charts import _cut_to, _label_width

    t = time.monotonic()
    assert _cut_to("x" * 200_000, 100).endswith("…")
    assert time.monotonic() - t < 2
    assert _cut_to("日本語", 10) == "…" and _label_width(_cut_to("日本語の凡例", 60)) <= 60


def test_long_bar_and_timeline_labels_are_shrunk_then_cut_to_their_room():
    from bindmark.charts import _label_width

    short = bar_chart([("north", 1, 1)], title="t")
    assert "font-size:" not in short.split("</style>")[1]
    for svg, room in (
        (bar_chart([("a rather long bar label here", 1, 1)], title="t"), 142),
        (bar_chart([("W" * 80, 1, 1)], title="t"), 142),
        (bar_chart([("日本語の凡例" * 8, 1, 1)], title="t"), 142),
        (timeline([("2026-01", "an event " * 30, 1)], title="t", width=300), 194),
        (timeline([("the first week of January 2026", "a", 1)], title="t"), 80),
    ):
        size, shown = re.search(r'style="font-size:([\d.]+)px">(?:<title>[^<]*</title>)?([^<]*)<', svg).groups()
        assert _label_width(shown, float(size)) <= room
        assert float(size) >= 0.75 * (12 if room != 80 else 10.5)  # never below the floor
        if "W" * 9 in svg:
            assert shown.endswith("…")
        assert ("<title>" in svg) == shown.endswith("…")


def test_a_label_is_shrunk_no_more_than_it_needs():
    from bindmark.charts import _label_width

    for svg, label, room in (
        (bar_chart([("Average response time (ms)", 1, 1)], title="t"), "Average response time (ms)", 142),
        (timeline([("September 2026", "x", 1)], title="t"), "September 2026", 80),
    ):
        size = float(re.search(r'style="font-size:([\d.]+)px">', svg).group(1))
        assert f">{label}<" in svg and _label_width(label, size) <= room < _label_width(label, size + 0.11)
    for empty in ("", "\u0301"):
        assert "<title>" not in bar_chart([(empty, 1, 1)], title="t", label_w=0)


def test_a_cut_keeps_an_accent_with_its_letter():
    from bindmark.charts import _cut_to

    accented = "e\u0301"
    for room in range(10, 60):
        assert set(_cut_to(accented * 40, room)[:-1].split(accented)) == {""}


def test_backticks_are_measured_as_drawn():
    from bindmark.charts import _label_width

    assert _label_width("`ab`") == _label_width("'ab'")


def _rules(css):
    """``(in_media, selector, body)`` of every rule in a style block, in source order."""
    css, out, depth_media, i = css.split("</style>")[0].replace("<style>", ""), [], False, 0
    while i < len(css):
        if css.startswith("@media", i):
            depth_media, i = True, css.index("{", i) + 1
        elif css[i] == "}":  # the end of the media block
            depth_media, i = False, i + 1
        elif css[i].isspace():
            i += 1
        else:
            j = css.index("{", i)
            k = css.index("}", j)
            out.append((depth_media, css[i:j].strip(), css[j + 1 : k]))
            i = k + 1
    return out


def _applied(css, *, os_dark, forced):
    """``{(selector class, property): fallback colour}`` that applies for a mode (last rule wins).

    ``forced`` is None, ``"light"`` or ``"dark"`` (``data-theme`` on the figure's root).
    """
    applied, names = {}, {}
    for in_media, sel, body in _rules(css):
        if not sel.startswith(".bm"):
            continue
        if in_media and not (os_dark and ':not([data-theme="light"])' in sel and forced != "light"):
            continue
        if '[data-theme="dark"]' in sel and forced != "dark":
            continue
        cls = sel.split(" ")[-1]
        for prop, value in re.findall(r"([\w-]+):([^;]+)", body):
            m = re.match(r"var\(--([\w-]+), (#[0-9a-fA-F]+)\)", value)
            if m:
                applied[(cls, prop)] = m.group(2)
                names[(cls, prop)] = m.group(1)
    assert all(names[(f".c{n}", "fill")] == f"c{n}" for n in range(1, 7))  # the right token
    return applied


@pytest.mark.parametrize(
    "os_dark,forced,mode",
    [(False, None, "light"), (True, None, "dark"), (True, "dark", "dark"), (False, "dark", "dark"), (True, "light", "light"), (False, "light", "light")],
)
def test_every_class_keeps_its_colour_in_light_os_dark_and_forced_modes(os_dark, forced, mode):
    theme = default_theme()
    tokens = getattr(theme, mode)
    got = _applied(theme.svg_style(), os_dark=os_dark, forced=forced)
    for n in range(1, 7):
        assert got[(f".c{n}", "fill")] == tokens[f"c{n}"] and got[(f".s{n}", "stroke")] == tokens[f"c{n}"]
    assert got[(".fg", "fill")] == tokens["fg"] and got[(".muted", "fill")] == tokens["muted"]
    assert got[(".stroke", "stroke")] == tokens["fg"] and got[(".rule", "stroke")] == tokens["rule"]
    assert got[(".box", "fill")] == tokens["surface"] and got[(".bg", "fill")] == tokens["bg"]


def _ciede2000(lab1, lab2):
    """The CIEDE2000 colour difference (Sharma, Wu and Dalal, 2005)."""
    (L1, a1, b1), (L2, a2, b2) = lab1, lab2
    mean_c = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2
    g = 0.5 * (1 - math.sqrt(mean_c**7 / (mean_c**7 + 25**7)))
    a1, a2 = (1 + g) * a1, (1 + g) * a2
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    h1, h2 = math.degrees(math.atan2(b1, a1)) % 360, math.degrees(math.atan2(b2, a2)) % 360
    dh = (h2 - h1 + 180) % 360 - 180 if c1 * c2 else 0
    dH = 2 * math.sqrt(c1 * c2) * math.sin(math.radians(dh / 2))
    L, C = (L1 + L2) / 2, (c1 + c2) / 2
    h = (h1 + h2) / 2 if abs(h1 - h2) <= 180 else (h1 + h2 + (360 if h1 + h2 < 360 else -360)) / 2
    if not c1 * c2:
        h = h1 + h2
    t = (
        1
        - 0.17 * math.cos(math.radians(h - 30))
        + 0.24 * math.cos(math.radians(2 * h))
        + 0.32 * math.cos(math.radians(3 * h + 6))
        - 0.20 * math.cos(math.radians(4 * h - 63))
    )
    rt = -2 * math.sqrt(C**7 / (C**7 + 25**7)) * math.sin(math.radians(60 * math.exp(-(((h - 275) / 25) ** 2))))
    x = (L2 - L1) / (1 + 0.015 * (L - 50) ** 2 / math.sqrt(20 + (L - 50) ** 2))
    y = (c2 - c1) / (1 + 0.045 * C)
    z = dH / (1 + 0.015 * C * t)
    return math.sqrt(x * x + y * y + z * z + rt * y * z)


@pytest.mark.parametrize(
    "lab1, lab2, expected",
    [  # pairs of the published test data
        ((50.0, 2.6772, -79.7751), (50.0, 0.0, -82.7485), 2.0425),
        ((50.0, 2.5, 0.0), (73.0, 25.0, -18.0), 27.1492),
        ((50.0, 2.49, -0.001), (50.0, -2.49, 0.0009), 7.1792),
        ((2.0776, 0.0795, -1.135), (0.9033, -0.0636, -0.5514), 0.9082),
    ],
)
def test_the_ciede2000_used_by_the_gate_matches_published_values(lab1, lab2, expected):
    assert _ciede2000(lab1, lab2) == pytest.approx(expected, abs=1e-4)


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("matrix", [None, _DEUTERANOPIA, _PROTANOPIA, _TRITANOPIA], ids=["normal", "deut", "prot", "trit"])
def test_the_six_series_colours_pass_the_ciede2000_gate(mode, matrix):
    import itertools

    tokens = getattr(default_theme(), mode)
    seen = [(_lab(tokens[f"c{n}"]) if matrix is None else _seen_by(tokens[f"c{n}"], matrix)) for n in range(1, 7)]
    for a, b in itertools.combinations(range(6), 2):
        d = _ciede2000(seen[a], seen[b])
        assert d >= MIN_SERIES_CIEDE2000, (mode, f"c{a + 1}", f"c{b + 1}", round(d, 1))


def test_every_series_colour_is_at_least_3_to_1_on_its_surface():
    def luminance(colour):
        c = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    for mode in ("light", "dark"):
        tokens = getattr(default_theme(), mode)
        for n in range(1, 7):
            for ground in ("surface", "bg"):
                high, low = sorted((luminance(tokens[f"c{n}"]), luminance(tokens[ground])), reverse=True)
                assert (high + 0.05) / (low + 0.05) >= 3, (mode, n, ground)
        # c1 is also the colour of the page's links (data/book.css): text needs 4.5:1
        high, low = sorted((luminance(tokens["c1"]), luminance(tokens["bg"])), reverse=True)
        assert (high + 0.05) / (low + 0.05) >= 4.5, mode


@pytest.mark.parametrize("matrix", [None, _DEUTERANOPIA, _PROTANOPIA, _TRITANOPIA], ids=["normal", "deut", "prot", "trit"])
def test_the_orange_series_stays_clear_of_the_status_colours(matrix):
    tokens = default_theme().light
    seen = lambda h: _lab(h) if matrix is None else _seen_by(h, matrix)  # noqa: E731
    for status in ("warn", "bad"):
        assert _ciede2000(seen(tokens["c2"]), seen(tokens[status])) >= 10, status


@pytest.mark.parametrize("matrix", [None, _DEUTERANOPIA, _PROTANOPIA, _TRITANOPIA], ids=["normal", "deut", "prot", "trit"])
def test_no_series_looks_like_the_muted_colour_of_unassigned_marks(matrix):
    tokens = default_theme().light
    seen = lambda h: _lab(h) if matrix is None else _seen_by(h, matrix)  # noqa: E731
    for n in range(1, 7):
        assert _ciede2000(seen(tokens[f"c{n}"]), seen(tokens["muted"])) >= 10, f"c{n}"

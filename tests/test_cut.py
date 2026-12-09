# SPDX-License-Identifier: MIT
import pytest

from bindmark import CutError, PrivateFileError, apply_cut
from bindmark.cut import find_spans

SRC = """intro
<!-- private:begin not cleared -->
secret line
<!-- private:end -->
<!-- public:begin -->
public wording
<!-- public:end -->
| a | b |
|---|---|
| 1 | 2 |
<!-- private:begin -->
| 3 | secret row |
<!-- private:end -->
end
"""


def test_public_cut_drops_private_keeps_public():
    out = apply_cut(SRC, "public", visibility="public")
    assert "secret" not in out
    assert "public wording" in out
    assert "<!--" not in out
    assert "| 1 | 2 |\nend" in out  # a private table row leaves no gap in the table


def test_full_cut_keeps_private_drops_public():
    out = apply_cut(SRC, "full")
    assert "secret line" in out and "secret row" in out
    assert "public wording" not in out
    assert "<!--" not in out


def test_inline_span():
    assert (
        apply_cut(
            "a <!-- private:begin -->b<!-- private:end --> c",
            "public",
            visibility="public",
        )
        == "a  c"
    )


@pytest.mark.parametrize(
    "text, msg",
    [
        ("<!-- private:begin -->\nx\n", "never closed"),
        ("x\n<!-- private:end -->\n", "no open span"),
        (
            "<!-- private:begin -->\n<!-- private:begin -->\n<!-- private:end -->\n",
            "do not nest",
        ),
        ("<!-- private:begin -->\nx\n<!-- public:end -->\n", "closes a"),
        ("<!-- secret:begin -->\nx\n<!-- secret:end -->\n", "unknown marker"),
    ],
)
def test_fails_closed_on_bad_markers(text, msg):
    with pytest.raises(CutError, match=msg):
        apply_cut(text, "public", visibility="public")
    with pytest.raises(CutError):
        find_spans(text)


def test_visibility_rules():
    with pytest.raises(PrivateFileError):
        apply_cut("x", "public", visibility="private")
    with pytest.raises(CutError, match="no 'visibility'"):
        apply_cut("x", "public", visibility=None)
    with pytest.raises(CutError, match="unknown visibility"):
        apply_cut("x", "full", visibility="secretish")
    assert apply_cut("x", "full", visibility="private") == "x"
    assert apply_cut("x", "public", visibility="public-after-scrub") == "x"


def test_unknown_cut():
    with pytest.raises(CutError, match="unknown cut"):
        apply_cut("x", "partial")

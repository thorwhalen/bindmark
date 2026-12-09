# SPDX-License-Identifier: MIT
import pytest

from bindmark import select_edition
from bindmark.editions import EditionError, load_editions, resolve_actions

SRC = """# Title

Body text.

::: {.detail title="Method"}
How it was done.
:::

::: {.human-only}
A pull line for people.
:::

::: callout
Always visible.
:::

## Checklist {.agent-only}

Step one.

### Sub step

Still in the checklist.

## Back to the body

Visible to all.

```
::: {.not-a-block}
## Not a heading {.agent-only}
```
"""


def test_untagged_text_in_every_edition():
    for edition in ("human", "agent"):
        out = select_edition(SRC, edition, fmt="markdown")
        assert (
            "Body text." in out
            and "Visible to all." in out
            and "Always visible." in out
        )


def test_human_edition_html():
    out = select_edition(SRC, "human")
    assert '<details class="detail" markdown="1">' in out
    assert "<summary>Method</summary>" in out
    assert "A pull line for people." in out
    assert "Step one." not in out and "Still in the checklist." not in out
    assert '<div class="callout" markdown="1">' in out


def test_agent_edition_markdown():
    out = select_edition(SRC, "agent", fmt="markdown")
    assert "**Method**" in out and "How it was done." in out
    assert "A pull line for people." not in out
    assert "## Checklist\n" in out and "Still in the checklist." in out
    assert ":::" not in out.split("```")[0]


def test_code_blocks_are_untouched():
    out = select_edition(SRC, "human", fmt="markdown")
    assert "::: {.not-a-block}" in out and "## Not a heading {.agent-only}" in out


def test_endnotes_output():
    out = select_edition(SRC, "human-pdf", fmt="markdown")
    assert "*Note 1: Method, at the end of the chapter.*" in out
    assert out.rstrip().endswith("Still in the checklist.") is False
    notes = out.split("## Notes")[1]
    assert "### 1. Method" in notes and "How it was done." in notes


@pytest.mark.parametrize(
    "text, msg",
    [
        ("::: {.secret}\nx\n:::\n", "unknown class"),
        ("## H {.detailz}\n", "unknown class"),
        ("::: {.detail .agent-only}\nx\n:::\n", "more than one role"),
        ("::: detail\nx\n", "never closed"),
        ("x\n:::\n", "no open block"),
    ],
)
def test_unknown_or_broken_blocks_stop(text, msg):
    with pytest.raises(EditionError, match=msg):
        select_edition(text, "human")


def test_project_classes_and_custom_mapping():
    cfg = load_editions()
    cfg["classes"] = ["wide"]
    assert "x" in select_edition("::: wide\nx\n:::\n", "human", editions=cfg)
    with pytest.raises(EditionError, match="unknown edition"):
        resolve_actions("print", cfg)
    cfg["editions"]["teacher"] = {
        "detail": "include",
        "agent-only": "exclude",
        "human-only": "exclude",
    }
    assert resolve_actions("teacher", cfg)["figures"] == "show"
    with pytest.raises(EditionError, match="unknown role"):
        load_editions({"roles": ["detail"], "editions": {"e": {"aside": "include"}}})

# SPDX-License-Identifier: MIT
"""A public build into a folder that already holds a build: nothing now private stays."""

import json
import warnings
from pathlib import Path

import pytest

from bindmark import build
from bindmark.agent import build_agent_edition
from bindmark.cut import CutError
from bindmark.output import MANIFEST_NAME, LeftoverWarning

SVG = '<svg xmlns="http://www.w3.org/2000/svg"><text>{}</text></svg>'
PRIVATE = "<!-- private:begin -->\n{}\n<!-- private:end -->\n"


@pytest.fixture(autouse=True)
def _warnings_are_errors():
    with warnings.catch_warnings():
        warnings.simplefilter("error", LeftoverWarning)
        yield


@pytest.fixture
def book(tmp_path):
    root = tmp_path / "book"
    root.mkdir()
    for name in ("kiln", "glaze"):
        (root / f"{name}.svg").write_text(SVG.format(name))
    write(root, "one", "# One\n\n![**Hot.** Kiln.](kiln.svg)\n")
    write(root, "two", "# Two\n\n![**Blue.** Glaze.](glaze.svg)\n")
    return root


def write(root, stem, body, visibility="public"):
    (root / f"{stem}.md").write_text(f"---\nvisibility: {visibility}\n---\n{body}")


def files(folder):
    return {
        p.relative_to(folder).as_posix()
        for p in Path(folder).rglob("*")
        if p.is_file() and p.name != MANIFEST_NAME
    }


def make_private(book):
    """Chapter two becomes private, and chapter one's figure moves into a private span."""
    write(book, "two", "# Two\n\nSecret.\n", visibility="private")
    write(
        book,
        "one",
        "# One\n\nText.\n\n" + PRIVATE.format("![**Hot.** Kiln.](kiln.svg)"),
    )


def test_second_public_build_leaves_nothing_now_private(book, tmp_path):
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public")
    assert {"agent/figures/kiln.svg", "agent/two.md", "human/two.html"} <= files(out)
    make_private(book)
    build(book, out_dir=out, cut="public")
    build(book, out_dir=tmp_path / "fresh", cut="public")
    assert files(out) == files(tmp_path / "fresh")
    assert not (out / "agent" / "figures").exists()
    assert "two" not in (out / MANIFEST_NAME).read_text()


def test_public_build_after_a_full_one(book, tmp_path):
    out = tmp_path / "out"
    make_private(book)
    build(book, out_dir=out)
    build(book, out_dir=out)  # a second full build still lists the first one's files
    assert "agent/two.md" in files(out)
    build(book, out_dir=out, cut="public")
    assert "agent/two.md" not in files(out) and "human/two.html" not in files(out)


def test_full_build_removes_nothing_and_keeps_listing_it(book, tmp_path):
    out = tmp_path / "out"
    build(book, out_dir=out)
    (book / "two.md").unlink()
    build(book, out_dir=out)
    assert "agent/two.md" in files(out)
    build(book, out_dir=out, cut="public")
    assert "agent/two.md" not in files(out)


def test_files_bindmark_did_not_write_are_left_and_named(book, tmp_path):
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public")
    (out / "agent" / "figures" / "mine.svg").write_text("mine")
    (out / "human" / "two.html").write_text("edited by hand")
    (out / "CNAME").write_text("example.org")  # not in a folder bindmark writes to
    make_private(book)
    with pytest.warns(LeftoverWarning) as record:
        build(book, out_dir=out, cut="public")
    assert len(record) == 1
    message = str(record[0].message)
    assert "agent/figures/mine.svg" in message and "human/two.html" in message
    assert "CNAME" not in message and "one" not in message.split(":\n")[1]
    assert (out / "agent" / "figures" / "mine.svg").read_text() == "mine"
    assert (out / "human" / "two.html").read_text() == "edited by hand"
    assert not (out / "agent" / "two.md").exists()


def test_a_folder_built_before_there_was_a_manifest_is_named(book, tmp_path):
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public")
    (out / MANIFEST_NAME).unlink()
    make_private(book)
    with pytest.warns(LeftoverWarning, match="agent/two.md"):
        build(book, out_dir=out, cut="public")
    assert (out / "agent" / "two.md").exists()


def test_outputs_built_one_after_the_other(book, tmp_path):
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public", outputs=["agent"])
    build(book, out_dir=out, cut="public", outputs=["book"], title="Other")
    assert {"agent/two.md", "human/book.html"} <= files(out)
    make_private(book)
    with pytest.warns(LeftoverWarning, match="not rebuilt(.|\n)*human/book.html"):
        build(book, out_dir=out, cut="public", outputs=["agent"])
    assert files(out) == {"agent/one.md", "agent/llms.txt", "agent/llms-full.txt"}


@pytest.mark.parametrize("change", ["svg", "png", "registry"])
def test_a_changed_figure_outdates_the_other_outputs(book, tmp_path, change):
    (book / "dots.png").write_bytes(b"first")
    write(book, "one", "# One\n\n![**Hot.** Kiln.](kiln.svg)\n\n![**Dots.**](dots.png)\n")
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public", outputs=["agent", "book"])
    if change == "svg":
        (book / "kiln.svg").write_text(SVG.format(PRIVATE.format("kiln")))
    elif change == "png":
        (book / "dots.png").write_bytes(b"second")
    else:
        (book / "figures.yaml").write_text("kiln: {description: A new one}\n")
    with pytest.warns(LeftoverWarning, match="human/book.html"):
        build(book, out_dir=out, cut="public", outputs=["agent"])
    assert "human/book.html" not in files(out)


def test_the_manifest_does_not_depend_on_private_text(book, tmp_path):
    out = tmp_path / "out"
    manifests = []
    for secret in ("first guess", "second guess"):
        write(book, "one", "# One\n\n" + PRIVATE.format(secret))
        (book / "glaze.svg").write_text(SVG.format(PRIVATE.format(secret)))
        build(book, out_dir=out, cut="public", title="T")
        manifests.append((out / MANIFEST_NAME).read_text())
    assert manifests[0] == manifests[1]


def test_a_build_that_raises_changes_nothing(book, tmp_path):
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public")
    before = {p: (out / p).read_bytes() for p in files(out)}
    write(book, "one", "# One, new\n\n![**Web.**](https://example.org/x.svg)\n")
    with pytest.raises(CutError):
        build(book, out_dir=out, cut="public")
    assert {p: (out / p).read_bytes() for p in files(out)} == before


@pytest.mark.parametrize("bad", ["../keep.txt", "/keep.txt", "a/../../keep.txt", ""])
def test_a_manifest_cannot_reach_outside_the_folder(book, tmp_path, bad):
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public")
    keep = tmp_path / "keep.txt"
    keep.write_text("keep")
    manifest = json.loads((out / MANIFEST_NAME).read_text())
    listed = manifest["outputs"]["agent"]["files"]
    path = str(keep) if bad == "/keep.txt" else bad
    import hashlib

    listed[path] = hashlib.sha256(b"keep").hexdigest()
    (out / MANIFEST_NAME).write_text(json.dumps(manifest))
    build(book, out_dir=out, cut="public")
    assert keep.read_text() == "keep"


@pytest.mark.parametrize("text", ["", "[]", "{", '{"version": 1, "outputs": {"agent": 3}}'])
def test_an_unreadable_manifest_counts_as_none(book, tmp_path, text):
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public")
    (out / MANIFEST_NAME).write_text(text)
    build(book, out_dir=out, cut="public")  # every file is made again: nothing to name
    make_private(book)
    build(book, out_dir=out, cut="public")
    assert "agent/two.md" not in files(out)


def test_a_chapter_renamed_only_in_case(book, tmp_path):
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public")
    (book / "two.md").rename(book / "Two.md")
    build(book, out_dir=out, cut="public")
    assert "agent/Two.md" in files(out) and "agent/two.md" not in files(out)


def test_agent_edition_alone(book, tmp_path):
    out = tmp_path / "agent"
    build_agent_edition(book, out_dir=out, title="T", cut="public")
    make_private(book)
    made = build_agent_edition(book, out_dir=out, title="T", cut="public")
    assert files(out) == {"one.md", "llms.txt", "llms-full.txt"}
    assert made["chapters"] == [out / "one.md"] and made["llms_txt"] == out / "llms.txt"


def test_a_renderer_with_side_files(book, tmp_path):
    def renderer(html, stem):
        Path(f"{stem}.css").write_text("side")
        out = f"{stem}.pdf"
        Path(out).write_text(html)
        return out

    out = tmp_path / "out"
    result = build(
        book, out_dir=out, cut="public", outputs=["print"], renderer=renderer
    )
    assert result["print"] == str(out / "human" / "print" / "book.pdf")
    assert files(out) == {"human/print/book.pdf", "human/print/book.css"}
    build(book, out_dir=out, cut="public", outputs=["print"])
    assert files(out) == {"human/print/book.print.html"}

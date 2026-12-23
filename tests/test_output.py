# SPDX-License-Identifier: MIT
"""A public build into a folder that already holds a build: nothing now private stays."""

import hashlib
import json
import shutil
import subprocess
import sys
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
def _unexpected_warnings_are_errors():
    with warnings.catch_warnings():
        warnings.simplefilter("error", LeftoverWarning)
        yield


def quiet(func, *args, **kwargs):
    """Call ``func`` where a :class:`LeftoverWarning` is expected; the result is the test."""
    with pytest.warns(LeftoverWarning):
        return func(*args, **kwargs)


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
    result = quiet(build, book, out_dir=out, cut="public")
    assert "leftovers" not in result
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
    quiet(build, book, out_dir=out, cut="public")
    assert "agent/two.md" not in files(out) and "human/two.html" not in files(out)


def test_full_build_removes_nothing_and_keeps_listing_it(book, tmp_path):
    out = tmp_path / "out"
    build(book, out_dir=out)
    (book / "two.md").unlink()
    build(book, out_dir=out)
    assert "agent/two.md" in files(out)
    quiet(build, book, out_dir=out, cut="public")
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
    message = str(record[0].message).replace("\\", "/")
    message = message[: message.index("removed, made by")]
    assert "agent/figures/mine.svg" in message and "human/two.html" in message
    assert "CNAME" not in message and "one." not in message
    assert not (out / "agent" / "two.md").exists()
    again = quiet(build, book, out_dir=out, cut="public")  # named until it is gone
    assert {p.name for p in again["leftovers"]} == {"mine.svg", "two.html"}
    assert (out / "agent" / "figures" / "mine.svg").read_text() == "mine"
    assert (out / "human" / "two.html").read_text() == "edited by hand"
    assert not (out / "agent" / "two.md").exists()


def test_a_folder_built_before_there_was_a_manifest_is_named(book, tmp_path):
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public")
    (out / MANIFEST_NAME).unlink()
    make_private(book)
    with pytest.warns(LeftoverWarning, match="left in place") as record:
        build(book, out_dir=out, cut="public")
    assert "two.md" in str(record[0].message)
    assert (out / "agent" / "two.md").exists()


def test_a_public_folder_holds_one_build(book, tmp_path):
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public", outputs=["agent"])
    with pytest.warns(LeftoverWarning, match="agent/llms.txt|agent.llms.txt") as record:
        result = build(book, out_dir=out, cut="public", outputs=["book"])
    assert len(record) == 1 and files(out) == {"human/book.html"}
    assert out / "agent" / "two.md" in result["removed"] and "leftovers" not in result


def test_a_page_rewritten_by_another_call_does_not_stay_unseen(book, tmp_path):
    out = tmp_path / "out"
    write(book, "one", "# One\n\n" + PRIVATE.format("zebrafish"))
    build(book, out_dir=out, cut="public", outputs=["agent", "book"])
    build_agent_edition(book, out_dir=out / "agent", title="T")  # the full cut
    result = quiet(build, book, out_dir=out, cut="public", outputs=["book"])
    left = {p.relative_to(out).as_posix() for p in result["leftovers"]}
    assert left == files(out) - {"human/book.html"} | {f"agent/{MANIFEST_NAME}"}


def test_the_manifest_says_nothing_of_private_text(book, tmp_path):
    manifests = []
    for secret in ("first guess", "second guess"):
        out = tmp_path / secret.split()[0]
        write(book, "one", "# One\n\n" + PRIVATE.format(secret))
        (book / "glaze.svg").write_text(SVG.format(PRIVATE.format(secret)))
        build(book, out_dir=out, cut="public", title="T")
        manifests.append((out / MANIFEST_NAME).read_text())
    assert manifests[0] == manifests[1]


def test_refuses_to_write_over_its_own_sources(book, tmp_path):
    """The agent edition of ``one.md`` is a ``one.md``; a figure in ``figures/`` is copied there."""
    before = files(book)
    with pytest.raises(ValueError, match="is a source of this book"):
        build_agent_edition(book, out_dir=book, title="T")
    chapters = book / "chapters"
    chapters.mkdir()
    (book / "figures").mkdir()
    (book / "figures" / "k.svg").write_text(SVG.format("k"))
    write(chapters, "three", "# Three\n\n![**K.** K.](../figures/k.svg)\n")
    with pytest.raises(ValueError, match="is a source of this book"):
        build_agent_edition(chapters, out_dir=book, title="T", cut="public")
    assert (book / "figures" / "k.svg").is_file()
    assert files(book) == before | {"chapters/three.md", "figures/k.svg"}


def test_nothing_is_removed_through_a_symlink(book, tmp_path):
    out, elsewhere = tmp_path / "out", tmp_path / "elsewhere"
    elsewhere.mkdir()
    (out / "agent").mkdir(parents=True)
    try:
        (out / "agent" / "figures").symlink_to(elsewhere, target_is_directory=True)
    except OSError:
        pytest.skip("this system makes no symlinks")
    build(book, out_dir=out, cut="public")
    make_private(book)
    result = quiet(build, book, out_dir=out, cut="public")
    assert files(elsewhere) == {"kiln.svg", "glaze.svg"}
    assert {p.name for p in result["leftovers"]} == {"kiln.svg", "glaze.svg"}
    again = quiet(build, book, out_dir=out, cut="public")
    assert again["leftovers"] == result["leftovers"]
    (out / MANIFEST_NAME).unlink()
    unlisted = quiet(build, book, out_dir=out, cut="public")
    assert unlisted["leftovers"] == result["leftovers"]


def test_a_private_original_is_neither_written_over_nor_removed(book):
    """The public variant has the private figure's name, and goes to ``figures/`` too."""
    for folder in ("figures", "pub"):
        (book / folder).mkdir()
        (book / folder / "k.svg").write_text(SVG.format(folder))
    private = PRIVATE.format("![**K.** K.](figures/k.svg)")
    chapters = book / "chapters"
    chapters.mkdir()
    write(
        chapters,
        "three",
        "# Three\n\n"
        + private.replace("(figures", "(../figures")
        + "\n![**K.** K.](../pub/k.svg)\n",
    )
    with pytest.raises(ValueError, match="is a source of this book"):
        build_agent_edition(chapters, out_dir=book, title="T", cut="public")
    assert "figures" in (book / "figures" / "k.svg").read_text()


def test_a_copy_that_became_a_source_is_kept(book, tmp_path):
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public")
    copy = out / "agent" / "figures" / "kiln.svg"
    image = f"![**Hot.** Kiln.]({copy.as_posix()})"
    write(book, "one", "# One\n\nText.\n\n" + PRIVATE.format(image))
    result = quiet(build, book, out_dir=out, cut="public")
    assert copy.is_file() and result["leftovers"] == [copy]


def test_chapters_from_an_iterator(book, tmp_path):
    build(book.glob("*.md"), out_dir=tmp_path / "out", cut="public")
    paths = map(str, book.glob("*.md"))
    build_agent_edition(paths, out_dir=tmp_path / "agent", title="T", cut="public")
    assert "two.md" in files(tmp_path / "agent")


def test_an_impossible_figure_path_in_a_private_span_stops_nothing(book, tmp_path):
    write(book, "one", "# One\n\n" + PRIVATE.format(f"![**X.** X.]({'x' * 400}.svg)"))
    for _ in range(2):
        build(book, out_dir=tmp_path / "out", cut="public")
    assert "human/one.html" in files(tmp_path / "out")


def test_a_renderer_that_writes_elsewhere_still_clears_the_folder(book, tmp_path):
    def renderer(html, stem):
        (tmp_path / "book.pdf").write_text(html)
        return tmp_path / "book.pdf"

    out = tmp_path / "out"
    build(book, out_dir=out)
    result = quiet(
        build, book, out_dir=out, cut="public", outputs=["print"], renderer=renderer
    )
    assert files(out) == set() and result["print"] == tmp_path / "book.pdf"


def test_a_copy_that_fails_half_way_is_cleared_by_the_next_build(
    book, tmp_path, monkeypatch
):
    out = tmp_path / "out"
    write(book, "one", "# One\n\n" + PRIVATE.format("zebrafish"))
    build(book, out_dir=out)
    copyfile, done = shutil.copyfile, []

    def failing(source, target):
        if Path(target).is_relative_to(out):
            if len(done) == 3:
                raise PermissionError(target)
            done.append(target)
        return copyfile(source, target)

    monkeypatch.setattr(shutil, "copyfile", failing)
    with pytest.raises(PermissionError):
        build(book, out_dir=out, cut="public")
    monkeypatch.undo()
    result = quiet(build, book, out_dir=out, cut="public", outputs=["chapters"])
    assert files(out) == {"human/one.html", "human/two.html"}
    assert "leftovers" not in result
    assert "zebrafish" not in (out / "human" / "one.html").read_text()


def test_a_build_with_no_output_touches_nothing(book, tmp_path):
    out = tmp_path / "out"
    build(book, out_dir=out, outputs=[], cut="public")
    assert not out.exists()
    build(book, out_dir=out, cut="public")
    before = files(out)
    build(book, out_dir=out, outputs=[], cut="public")
    assert files(out) == before


def test_the_command_line_says_what_was_removed_and_left(book, tmp_path):
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public")
    (out / "human" / "mine.html").write_text("mine")
    make_private(book)
    args = [sys.executable, "-m", "bindmark", "build", str(book), "--cut", "public"]
    done = subprocess.run(
        [*args, "--out-dir", str(out)], capture_output=True, text=True, check=True
    )
    result = json.loads(done.stdout)
    assert [Path(p).name for p in result["leftovers"]] == ["mine.html"]
    assert "two.md" in {Path(p).name for p in result["removed"]}
    assert "warning: left in place" in done.stderr and "\nremoved, " in done.stderr
    assert ".py" not in done.stderr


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
    path = str(keep) if bad == "/keep.txt" else bad
    manifest["files"][path] = [hashlib.sha256(b"keep").hexdigest()]
    (out / MANIFEST_NAME).write_text(json.dumps(manifest))
    build(book, out_dir=out, cut="public")
    assert keep.read_text() == "keep"


@pytest.mark.parametrize(
    "text", ["", "[]", "{", '{"version": 1, "files": {"agent": 3}}']
)
def test_an_unreadable_manifest_counts_as_none(book, tmp_path, text):
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public")
    (out / MANIFEST_NAME).write_text(text)
    build(book, out_dir=out, cut="public")  # every file is made again: nothing to name
    make_private(book)
    quiet(build, book, out_dir=out, cut="public")
    assert "agent/two.md" not in files(out)


def test_a_chapter_renamed_only_in_case(book, tmp_path):
    out = tmp_path / "out"
    build(book, out_dir=out, cut="public")
    (book / "two.md").rename(book / "Two.md")
    result = quiet(build, book, out_dir=out, cut="public")
    assert "leftovers" not in result
    assert "agent/Two.md" in files(out) and "agent/two.md" not in files(out)


def test_agent_edition_alone(book, tmp_path):
    out = tmp_path / "agent"
    build_agent_edition(book, out_dir=out, title="T", cut="public")
    make_private(book)
    made = quiet(build_agent_edition, book, out_dir=out, title="T", cut="public")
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
    quiet(build, book, out_dir=out, cut="public", outputs=["print"])
    assert files(out) == {"human/print/book.print.html"}

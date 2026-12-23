# SPDX-License-Identifier: MIT
"""What a build leaves in its output folder: the files it made, and none of an earlier build's.

A public cut is published by the folder, so a file an earlier build left there (a figure
that is now inside a private span, a chapter that is now private) would be published with
it. Every build therefore goes through :func:`fill_folder`: it is made in a temporary
folder, then copied in, and the files are listed with their digests in a small manifest
(:data:`MANIFEST_NAME`) at the root of the output folder. The next **public** build removes
what an earlier build listed and this one did not make. A full build removes nothing, but
lists its files, so that a later public build into the same folder can remove them.

Only a listed file whose content is still what bindmark wrote is ever removed. Any other
file in the folders a public build writes to is left alone and named in a
:class:`LeftoverWarning`. A build that raises leaves the folder as it was.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import warnings
from contextlib import contextmanager, suppress
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Iterable, Iterator, Optional

from bindmark.cut import CutError, clean_svg
from bindmark.figures import complete_figure, iter_figures

MANIFEST_NAME = ".bindmark.json"
MANIFEST_VERSION = 1


class LeftoverWarning(UserWarning):
    """The output folder of a public build holds, or held, files this build did not make."""


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sources_digest(chapters: list, cut: str) -> Optional[str]:
    """A digest of what already-cut chapters and their figures say, or ``None`` if one cannot be read.

    It is taken after the cut, because the manifest that holds it is published: a digest of
    the private text would let a reader check a guess at it.
    """
    parts = [cut]
    try:
        for ch in chapters:
            parts += [ch.stem, ch.title, ch.summary, ch.body]
            for fig in iter_figures(ch.body):
                fig = complete_figure(fig, ch.base_dir)
                parts.append(fig.description or "")
                if fig.is_remote:
                    continue
                path = fig.path(ch.base_dir)
                if path.suffix.lower() == ".svg":
                    svg = clean_svg(path.read_text(encoding="utf-8"), cut)
                    parts.append(svg)
                else:
                    parts.append(_digest(path.read_bytes()))
    except (CutError, OSError, ValueError):
        return None
    return _digest(json.dumps(parts).encode())


def _is_inside(rel: str) -> bool:
    """True for a relative path that stays in its folder, on any system."""
    paths = PurePosixPath(rel), PureWindowsPath(rel)
    return bool(rel) and not any(p.anchor or ".." in p.parts for p in paths)


def _read_manifest(out_dir: Path) -> dict:
    """``{output: {"sources": digest or None, "files": {path: digest}}}``; empty if unreadable."""
    try:
        data = json.loads((out_dir / MANIFEST_NAME).read_text(encoding="utf-8"))
        if data["version"] != MANIFEST_VERSION:
            return {}
        return {
            str(name): {
                "sources": entry["sources"],
                "files": {p: d for p, d in entry["files"].items() if _is_inside(p)},
            }
            for name, entry in data["outputs"].items()
        }
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def _write_manifest(out_dir: Path, outputs: dict) -> None:
    text = json.dumps(
        {"version": MANIFEST_VERSION, "outputs": outputs}, indent=1, sort_keys=True
    )
    (out_dir / MANIFEST_NAME).write_text(text + "\n", encoding="utf-8")


def _paths(entries: Iterable[dict]) -> dict:
    return {path: digest for e in entries for path, digest in e["files"].items()}


def _remove(out_dir: Path, files: dict) -> list:
    """Remove the listed files that still hold what was written; return their paths."""
    removed = []
    for rel, digest in sorted(files.items()):
        path = out_dir / rel
        if path.is_file() and _digest(path.read_bytes()) == digest:
            path.unlink()
            removed.append(rel)
            folder = path.parent
            with suppress(OSError):  # stops at the first folder that is not empty
                while folder != out_dir:
                    folder.rmdir()
                    folder = folder.parent
    return removed


def _unlisted(out_dir: Path, folders: Iterable[str], listed: Iterable[str]) -> list:
    listed = set(listed)
    found = (
        path.relative_to(out_dir).as_posix()
        for folder in folders
        if (out_dir / folder).is_dir()
        for path in (out_dir / folder).iterdir()
        if path.is_file() and not path.name.startswith(".")
    )
    return sorted(p for p in found if p not in listed)


def _warn(out_dir: Path, what: str, paths: list) -> None:
    if paths:
        names = "".join(f"\n  {p}" for p in paths)
        warnings.warn(f"{out_dir}: {what}:{names}", LeftoverWarning, stacklevel=5)


@contextmanager
def fill_folder(
    out_dir: Path,
    *,
    outputs: Iterable[str],
    folders: Iterable[str],
    cut: str,
    sources: Optional[str],
) -> Iterator[dict]:
    """Yield ``{output: folder to write it to}``; on success, move the files to ``out_dir``.

    Each output's folder stands for ``out_dir`` itself. ``folders`` are the subfolders a
    build may write to, the ones searched for files bindmark did not make. ``sources`` is
    the :func:`sources_digest` of this build: the files of an output that is not rebuilt
    are kept by a public build only if they were made from the same sources.
    """
    with tempfile.TemporaryDirectory(prefix="bindmark-") as tmp:
        stages = {name: Path(tmp).resolve() / name for name in outputs}
        for stage in stages.values():
            stage.mkdir()
        yield stages
        made = {
            name: {
                "sources": sources,
                "files": {
                    p.relative_to(stage).as_posix(): _digest(p.read_bytes())
                    for p in sorted(stage.rglob("*"))
                    if p.is_file()
                },
            }
            for name, stage in stages.items()
        }
        out_dir.mkdir(parents=True, exist_ok=True)
        before = _read_manifest(out_dir)
        others = {name: e for name, e in before.items() if name not in made}
        outdated: list = []
        if cut == "public":
            kept = {
                name: e
                for name, e in others.items()
                if sources is not None and e["sources"] == sources
            }
            current = {**_paths(kept.values()), **_paths(made.values())}
            old = _paths(before.values())
            # Before the copy: on a disk that ignores case, a chapter renamed from
            # Notes.md to notes.md has one file under both names.
            removed = _remove(
                out_dir, {p: d for p, d in old.items() if p not in current}
            )
            not_rebuilt = _paths(e for n, e in others.items() if n not in kept)
            outdated = [p for p in removed if p in not_rebuilt]
            manifest = {**kept, **made}
        else:
            manifest = dict(others)
            for name, entry in made.items():
                earlier = before.get(name, {"files": {}})["files"]
                manifest[name] = {**entry, "files": {**earlier, **entry["files"]}}
        _write_manifest(out_dir, manifest)
        for name, stage in stages.items():
            for rel in made[name]["files"]:
                (out_dir / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(stage / rel, out_dir / rel)
    if cut == "public":
        what = "removed, made from other sources and not rebuilt by this build"
        _warn(out_dir, what, outdated)
        what = (
            "not made by this build nor listed by an earlier one, or changed since; "
            "left in place, so check them before publishing"
        )
        _warn(out_dir, what, _unlisted(out_dir, folders, _paths(manifest.values())))


def final_path(path, stages: dict, out_dir: Path):
    """Where a file written under one of the ``stages`` ends up in ``out_dir``.

    Lists are mapped item by item; a path outside the stages is returned unchanged.
    """
    if isinstance(path, list):
        return [final_path(p, stages, out_dir) for p in path]
    for stage in stages.values():
        if isinstance(path, (str, Path)) and Path(path).is_relative_to(stage):
            return type(path)(out_dir / Path(path).relative_to(stage))
    return path

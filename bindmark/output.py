# SPDX-License-Identifier: MIT
"""What a build leaves in its output folder: the files it made, and none of an earlier build's.

A public cut is published by the folder, so a file an earlier build left there (a figure
that is now inside a private span, a chapter that is now private) would be published with
it. Every build therefore goes through :func:`fill_folder`: it is made in a temporary
folder, then copied in, and its files are listed with their digests in a small manifest
(:data:`MANIFEST_NAME`) at the root of the output folder. A **public** build then removes
every listed file it did not make. A full build removes nothing, but its files are listed
too, so that a later public build into the same folder can remove them.

Only a listed file whose content is still what bindmark wrote is ever removed. Any other
file found where bindmark writes is left alone and named. What was removed and what was
left are in the result of the build, and in a :class:`LeftoverWarning`.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import warnings
from contextlib import suppress
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Callable, Iterable

from bindmark.figures import iter_figures

MANIFEST_NAME = ".bindmark.json"
MANIFEST_VERSION = 1


class LeftoverWarning(UserWarning):
    """The folder of a public build held files that the build did not make."""


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _is_inside(rel: str) -> bool:
    """True for a relative path that names a file under its folder, on any system."""
    paths = PurePosixPath(rel), PureWindowsPath(rel)
    return bool(rel) and not any(p.anchor or ".." in p.parts for p in paths)


def _read_manifest(out_dir: Path) -> dict:
    """``{path: [digest, ...]}`` for the files earlier builds wrote; empty if unreadable."""
    try:
        data = json.loads((out_dir / MANIFEST_NAME).read_text(encoding="utf-8"))
        if data["version"] != MANIFEST_VERSION:
            return {}
        return {p: list(ds) for p, ds in data["files"].items() if _is_inside(p)}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def _write_manifest(out_dir: Path, files: dict) -> None:
    data = {"version": MANIFEST_VERSION, "files": files}
    text = json.dumps(data, indent=1, sort_keys=True) + "\n"
    (out_dir / MANIFEST_NAME).write_text(text, encoding="utf-8")


def _refuse_sources(out_dir: Path, made: Iterable[str], chapters: list) -> None:
    """Raise if a file to write is one of the book's own chapters or figures."""
    sources = set()
    for ch in chapters:
        figures = (
            f.path(ch.base_dir) for f in iter_figures(ch.body) if not f.is_remote
        )
        for path in (ch.path, *figures):
            if path.is_file():
                sources.add((path.stat().st_dev, path.stat().st_ino))
    for rel in made:
        path = out_dir / rel
        if path.is_file() and (path.stat().st_dev, path.stat().st_ino) in sources:
            raise ValueError(
                f"{path} is a source of this book, and the build would write over it; "
                "choose another output folder"
            )


def _remove(out_dir: Path, files: dict) -> list:
    """Remove the listed files that still hold what was written; return their paths."""
    root, removed = out_dir.resolve(), []
    for rel, digests in sorted(files.items()):
        path = out_dir / rel
        inside = path.parent.resolve().is_relative_to(root)  # not through a symlink
        if inside and path.is_file() and _digest(path) in digests:
            path.unlink()
            removed.append(path)
            folder = path.parent
            with suppress(OSError):  # stops at the first folder that is not empty
                while folder != out_dir:
                    folder.rmdir()
                    folder = folder.parent
    return removed


def _leftovers(
    out_dir: Path, patterns: Iterable[str], *, made: Iterable[str], stale: Iterable[str]
) -> list:
    """The ``stale`` files still there, and those matching ``patterns`` this build did not make.

    Hidden files are passed over, except a manifest in a subfolder: it lists the files
    of some other build.
    """
    # Compared as files, since a disk that ignores case may keep a file's older name.
    ours = {(out_dir / rel).stat().st_ino for rel in made}
    seen = {
        path
        for pattern in patterns
        for path in out_dir.glob(pattern)
        if path.name == MANIFEST_NAME
        or not any(part.startswith(".") for part in path.relative_to(out_dir).parts)
    }
    seen |= {out_dir / rel for rel in stale}
    return sorted(p for p in seen if p.is_file() and p.stat().st_ino not in ours)


def _final(path, stage: Path, out_dir: Path):
    """``path`` (or each of a list), moved from ``stage`` to ``out_dir`` if it is in there."""
    if isinstance(path, list):
        return [_final(p, stage, out_dir) for p in path]
    if isinstance(path, (str, Path)) and Path(path).is_relative_to(stage):
        return type(path)(out_dir / Path(path).relative_to(stage))
    return path


def fill_folder(
    out_dir: Path,
    make: Callable[[Path], dict],
    *,
    chapters: list,
    cut: str,
    patterns: Iterable[str],
) -> dict:
    """Run ``make(folder)`` on a temporary folder, copy its files to ``out_dir``, return its result.

    ``make`` returns a dict whose paths under the temporary folder are given back as paths
    under ``out_dir``. In the public cut the listed files of earlier builds that ``make``
    did not write are removed; the dict then has ``'removed'``, the paths removed, and
    ``'leftovers'``, the other files matching ``patterns`` (globs), each only if there are any.

    If ``make`` raises, ``out_dir`` is untouched. If the copy fails half way, the manifest
    already lists both the old files and the new, so the next build can still clear them.
    """
    with tempfile.TemporaryDirectory(prefix="bindmark-") as tmp:
        stage = Path(tmp).resolve()
        result = make(stage)
        staged = sorted(p for p in stage.rglob("*") if p.is_file())
        made = {p.relative_to(stage).as_posix(): [_digest(p)] for p in staged}
        if not made:
            return result
        _refuse_sources(out_dir, made, chapters)
        out_dir.mkdir(parents=True, exist_ok=True)
        before = _read_manifest(out_dir)
        both = {p: before.get(p, []) + made.get(p, []) for p in {**before, **made}}
        _write_manifest(out_dir, both)
        stale = {p: ds for p, ds in before.items() if p not in made}
        removed = _remove(out_dir, stale) if cut == "public" else []
        for rel in made:
            (out_dir / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(stage / rel, out_dir / rel)
        _write_manifest(out_dir, made if cut == "public" else {**before, **made})
    result = {key: _final(value, stage, out_dir) for key, value in result.items()}
    if cut == "public":
        found = {
            "removed": (
                removed,
                "removed: an earlier build made them, this one did not",
            ),
            "leftovers": (
                _leftovers(out_dir, patterns, made=made, stale=stale),
                "left in place: this build did not make them, and no earlier one lists "
                "them as they are. Check them before publishing",
            ),
        }
        for key, (paths, what) in found.items():
            if paths:
                result[key] = paths
                names = "".join(f"\n  {p}" for p in paths)
                warnings.warn(f"{what}:{names}", LeftoverWarning, stacklevel=3)
    return result

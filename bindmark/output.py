# SPDX-License-Identifier: MIT
"""What a build leaves in its output folder: the files it made, and none of an earlier build's.

A public cut is published by the folder, so a file an earlier build left there (a figure
that is now inside a private span, a chapter that is now private) would be published with
it. Every build therefore goes through :func:`fill_folder`: it is made in a temporary
folder, then copied in, and its files are listed with their digests in a small manifest
(:data:`MANIFEST_NAME`) at the root of the output folder. A **public** build then removes
every listed file it did not make. A full build removes nothing, but its files are listed
too, so that a later public build into the same folder can remove them.

Only a listed file whose content is still what bindmark wrote is ever removed, and never
one of the book's own sources. Any other file found beside the build's own is left alone
and named (one that stands where the build writes a file is written over, as by any
build). What was removed and what was left are in the result of the build, and in a
:class:`LeftoverWarning`.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import warnings
from contextlib import suppress
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Callable, Iterable, Optional

from bindmark.figures import iter_figures
from bindmark.source import read_chapter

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


def source_files(chapter_files: Iterable[Path]) -> set:
    """The chapter files and the local figures they show, before any cut.

    What the cut leaves out counts: a private original must not be written over by its
    public variant, nor removed.
    """
    sources = set()
    for path in chapter_files:
        ch = read_chapter(path)
        sources.add(path)
        for fig in iter_figures(ch.body):
            if not fig.is_remote:
                # A path that resolves to nothing is the build's to report, if it is used.
                with suppress(OSError, RuntimeError, ValueError):
                    sources.add(fig.path(ch.base_dir))
    return sources


def _identity(path: Path) -> Optional[tuple]:
    """What tells one file from another, whatever its name or link; ``None`` if there is none."""
    with suppress(OSError, ValueError):
        if path.is_file():
            return path.stat().st_dev, path.stat().st_ino
    return None


def _remove(out_dir: Path, files: dict, *, keep: set) -> list:
    """Remove the listed files that still hold what was written; return their paths.

    ``keep`` holds the :func:`_identity` of files never to remove.
    """
    root, removed = out_dir.resolve(), []
    for rel, digests in sorted(files.items()):
        path = out_dir / rel
        inside = path.parent.resolve().is_relative_to(root)  # not through a symlink
        if not (inside and path.is_file() and _digest(path) in digests):
            continue
        if _identity(path) not in keep:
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
    ours = {_identity(out_dir / rel) for rel in made}
    seen = {
        path
        for pattern in patterns
        for path in out_dir.glob(pattern)
        if path.name == MANIFEST_NAME
        or not any(part.startswith(".") for part in path.relative_to(out_dir).parts)
    }
    seen |= {out_dir / rel for rel in stale}
    return sorted(p for p in seen if p.is_file() and _identity(p) not in ours)


def _final(path, stage: Path, out_dir: Path):
    """``path`` (or each of a list), moved from ``stage`` to ``out_dir`` if it is in there."""
    if isinstance(path, list):
        return [_final(p, stage, out_dir) for p in path]
    if isinstance(path, (str, Path)) and Path(path).is_relative_to(stage):
        return type(path)(out_dir / Path(path).relative_to(stage))
    return path


def _listing(paths: list) -> str:
    return ":" + "".join(f"\n  {p}" for p in paths)


def fill_folder(
    out_dir: Path,
    make: Callable[[Path], dict],
    *,
    sources: Iterable[Path],
    cut: str,
    patterns: Iterable[str],
) -> dict:
    """Run ``make(folder)`` on a temporary folder, copy its files to ``out_dir``, return its result.

    ``make`` returns a dict whose paths under the temporary folder are given back as paths
    under ``out_dir``. In the public cut the listed files of earlier builds that ``make``
    did not write are removed, but for the book's own ``sources`` (:func:`source_files`);
    the dict then has ``'removed'``, the paths removed, and ``'leftovers'``, the listed
    files that could not be and the others matching ``patterns`` (globs), each only if
    there are any. A build that would write over one of the ``sources`` is refused.

    If ``make`` raises, ``out_dir`` is untouched. If the copy fails half way, the manifest
    already lists both the old files and the new, so the next build can still clear them.
    """
    with tempfile.TemporaryDirectory(prefix="bindmark-") as tmp:
        stage = Path(tmp).resolve()
        result = make(stage)
        staged = sorted(p for p in stage.rglob("*") if p.is_file())
        made = {p.relative_to(stage).as_posix(): [_digest(p)] for p in staged}
        own = {_identity(path) for path in sources} - {None}
        for path in (out_dir / rel for rel in made):
            if _identity(path) in own:
                raise ValueError(
                    f"{path} is a source of this book, and the build would write over "
                    "it; choose another output folder"
                )
        out_dir.mkdir(parents=True, exist_ok=True)
        before = _read_manifest(out_dir)
        both = {p: before.get(p, []) + made.get(p, []) for p in {**before, **made}}
        _write_manifest(out_dir, both)
        stale = {p: ds for p, ds in before.items() if p not in made}
        removed = _remove(out_dir, stale, keep=own) if cut == "public" else []
        for rel in made:
            (out_dir / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(stage / rel, out_dir / rel)
        kept = {p: ds for p, ds in stale.items() if (out_dir / p).is_file()}
        _write_manifest(out_dir, {**kept, **made})
    result = {key: _final(value, stage, out_dir) for key, value in result.items()}
    if cut == "public":
        left = _leftovers(out_dir, patterns, made=made, stale=stale)
        parts = []
        if left:
            result["leftovers"] = left
            parts.append(
                "left in place, not made by this build and not safe to remove; "
                "check before publishing" + _listing(left)
            )
        if removed:
            result["removed"] = removed
            parts.append("removed, made by an earlier build only" + _listing(removed))
        if parts:
            warnings.warn("\n".join(parts), LeftoverWarning, stacklevel=3)
    return result

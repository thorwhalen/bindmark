# bindmark.output

What a build leaves in its output folder: the files it made, and none of an earlier build’s.

A public cut is published by the folder, so a file an earlier build left there (a figure
that is now inside a private span, a chapter that is now private) would be published with
it. Every build therefore goes through [`fill_folder()`](#bindmark.output.fill_folder): it is made in a temporary
folder, then copied in, and its files are listed with their digests in a small manifest
(`MANIFEST_NAME`) at the root of the output folder. A **public** build then removes
every listed file it did not make. A full build removes nothing, but its files are listed
too, so that a later public build into the same folder can remove them.

Only a listed file whose content is still what bindmark wrote is ever removed, and never
one of the book’s own sources. Any other file found beside the build’s own is left alone
and named (one that stands where the build writes a file is written over, as by any
build). What was removed and what was left are in the result of the build, and in a
[`LeftoverWarning`](#bindmark.output.LeftoverWarning).

### Functions

| [`fill_folder`](#bindmark.output.fill_folder)(out_dir, make, \*, sources, cut, ...)   | Run `make(folder)` on a temporary folder, copy its files to `out_dir`, return its result.   |
|------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------|
| [`source_files`](#bindmark.output.source_files)(chapter_files)                         | The chapter files and the local figures they show, before any cut.                          |

### Exceptions

| [`LeftoverWarning`](#bindmark.output.LeftoverWarning)   | The folder of a public build held files that the build did not make.   |
|--------------------------------------------------------------------|------------------------------------------------------------------------|

### *exception* bindmark.output.LeftoverWarning

Bases: [`UserWarning`](https://docs.python.org/3/builtins/exceptions.html#UserWarning)

The folder of a public build held files that the build did not make.

### bindmark.output.fill_folder(out_dir, make, `*`, sources, cut, patterns)

Run `make(folder)` on a temporary folder, copy its files to `out_dir`, return its result.

`make` returns a dict whose paths under the temporary folder are given back as paths
under `out_dir`. In the public cut the listed files of earlier builds that `make`
did not write are removed, but for the book’s own `sources` ([`source_files()`](#bindmark.output.source_files));
the dict then has `'removed'`, the paths removed, and `'leftovers'`, the listed
files that could not be and the others matching `patterns` (globs), each only if
there are any. A build that would write over one of the `sources` is refused.

If `make` raises, `out_dir` is untouched. If the copy fails half way, the manifest
already lists both the old files and the new, so the next build can still clear them.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### bindmark.output.source_files(chapter_files)

The chapter files and the local figures they show, before any cut.

What the cut leaves out counts: a private original must not be written over by its
public variant, nor removed.

* **Return type:**
  [`set`](https://docs.python.org/3/builtins/stdtypes.html#set)

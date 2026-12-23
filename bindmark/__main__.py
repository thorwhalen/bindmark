# PYTHON_ARGCOMPLETE_OK
# SPDX-License-Identifier: MIT
"""The ``bindmark`` command line: ``bindmark build``, ``bindmark lint``, ``bindmark cut``.

A thin adapter over :mod:`bindmark.tools`: expected failures (a cut or edition error,
a missing figure) become one line on stderr and a non-zero exit, not a traceback.
"""

import functools
import sys
import warnings

import cw

from bindmark.cut import CutError
from bindmark.editions import EditionError
from bindmark.render import FigureError
from bindmark.tools import _dispatch_funcs

_EXPECTED = (CutError, EditionError, FigureError, FileNotFoundError, ValueError)


def _one_line_errors(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except _EXPECTED as e:
            raise cw.CommandError(f"{type(e).__name__}: {e}") from e

    return wrapper


def _print_warning(message, *args, **kwargs):
    print(f"warning: {message}", file=sys.stderr)


def main():
    """Run the command line."""
    warnings.showwarning = _print_warning  # the text, without a line of our source
    commands = {f.__name__: _one_line_errors(f) for f in _dispatch_funcs}
    raise SystemExit(
        cw.dispatch(
            commands,
            prog="bindmark",
            egress=functools.partial(cw.json_egress, passthrough=(str,)),
        )
    )


if __name__ == "__main__":
    main()

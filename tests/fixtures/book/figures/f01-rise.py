# SPDX-License-Identifier: MIT
"""Regenerates f01-rise.svg (invented data)."""

from pathlib import Path

from bindmark import bar_chart

rows = [("cold kitchen", 14, 1), ("warm kitchen", 6, 2), ("proofing box", 4, 3)]
svg = bar_chart(rows, title="Hours to double in volume", unit="h")
Path(__file__).with_suffix(".svg").write_text(svg)

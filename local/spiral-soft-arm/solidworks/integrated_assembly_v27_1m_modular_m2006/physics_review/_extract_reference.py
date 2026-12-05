"""Extract the reference's PURE GEOMETRY functions from DesignTool.py.

`DesignTool.py` imports PySide6 and vtk at module level, so it cannot
be imported here (the environment has no PySide6). But the geometry
that matters - `_build_polar_units`, `_build_unfold_polygons`,
`_polar_to_cart`, `_cart_to_polar`, `_reflect_point_across_line` - is
pure Python with no dependencies.

This script copies those functions out by parsing the source with
`ast` and writing a standalone module. It does NOT modify the
reference; it only reads it. The provenance is recorded in the output
file's docstring, so the result can always be checked against the
original.

This is the right way to reuse the author's construction: no
re-implementation, no transcription errors.
"""
from __future__ import annotations

import ast
import io
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
HERE = Path(__file__).resolve().parent
REF = HERE.parents[5] / "design-tool" / "DesignTool.py"
if not REF.exists():
    for _b in HERE.parents:
        _c = _b / "design-tool" / "DesignTool.py"
        if _c.exists():
            REF = _c
            break
if not REF.exists():
    raise SystemExit("DesignTool.py was not found")

OUT = HERE / "v29_reference_geometry.py"

WANTED = [
    "_polar_to_cart",
    "_cart_to_polar",
    "_reflect_point_across_line",
    "_line_segment_intersection",
    "_build_polar_units",
    "_build_unfold_polygons",
]

HEADER = '''"""The reference's pure geometry, extracted verbatim from DesignTool.py.

SOURCE: {ref}
EXTRACTED: {date}

This module is a MECHANICAL EXTRACTION, not a re-implementation. The
functions below are the author's own code, copied out of
`design-tool/DesignTool.py` by parsing it with `ast` and writing only
the function definitions. The reference cannot be imported here
because it imports PySide6 at module level, which this environment
does not have.

Everything in the reference that matters for the arm's geometry is
here, so the V29 arm is built from the AUTHOR'S construction rather
than from a paraphrase of it. That matters: an earlier version of this
project paraphrased the construction, got the wrong unit shape (a
wedge pinching to a point on the axis instead of a bored drum), and
the error was invisible until it was measured against the author's own
3MF.

If the reference changes, re-run _extract_reference.py.
"""

import math
from typing import List, Tuple

Point2D = Tuple[float, float]


'''


def main():
    src = REF.read_text(encoding="utf-8")
    tree = ast.parse(src)
    lines = src.splitlines()

    found = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in WANTED:
            start = node.lineno - 1
            # the decorator list shifts the start; take the first
            # decorator's line if there is one
            if node.decorator_list:
                start = min(d.lineno for d in node.decorator_list) - 1
            end = node.end_lineno
            body = "\n".join(lines[start:end])
            found[node.name] = body

    missing = [w for w in WANTED if w not in found]
    if missing:
        print("MISSING from the reference: %s" % missing)
        return 1

    # the type aliases the extracted code needs
    text = HEADER.format(ref=REF, date="2026-11-20")
    for name in WANTED:
        text += "\n\n" + found[name] + "\n"

    OUT.write_text(text, encoding="utf-8")
    print("written: %s" % OUT.name)
    print("  the functions: %s" % ", ".join(WANTED))

    # a self-check: import it and reproduce a known value
    sys.path.insert(0, str(HERE))
    import importlib
    mod = importlib.import_module("v29_reference_geometry")
    importlib.reload(mod)
    print()
    print("the self-check:")
    # for the author's 45 cm / 24 unit robot: the tip size and the base
    # size, computed by the reference's own functions
    a = 0.5 * 4.8477     # the tip drum's outer radius, measured from the 3MF
    b = 0.14613214
    dtheta_deg = 30.391651
    p = 0.5
    turns = 1.0 + 24 * dtheta_deg / 360.0
    tv, rv, rcv, up, um, uc = mod._build_polar_units(a, b, dtheta_deg, turns, p)
    prim, mir = mod._build_unfold_polygons(a, b, dtheta_deg, p, turns, uc)
    base = 2.0 * max(y for _x, y in prim[-1])
    tip = 2.0 * max(y for _x, y in prim[0])
    length = max(x for x, _y in prim[-1])
    print("  with a = %.4f (the 3MF's tip radius):" % a)
    print("     the units: %d" % uc)
    print("     the tip diameter:  %.4f mm" % tip)
    print("     the base diameter: %.4f mm" % base)
    print("     the length:        %.4f mm" % length)
    print("  (the author's 45 cm robot: the base diameter should come")
    print("   out at 50.22 mm and the length at 464.08 mm.)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""PROBE: does any drum silently fail to hollow?

*** THE QUESTION. *** `v30_cad._cut_the_cavity` has THREE `return solid`
paths that DEGRADE A HOLLOW DRUM INTO A SOLID ONE, with no record:

    if r_max < cad.SHELL_MIN_R_MM:  return solid   -- BY DESIGN (too small)
    if prof is None:                return solid   -- the offset FAILED
    if len(inner) < 2:              return solid   -- no pocket could be built

*** THE FIRST ONE IS BY DESIGN. *** The tip's drums are 2.5 mm across --
there is nothing to hollow. *** But the SECOND AND THIRD ARE FAILURES:
*** the offset2D blew up, or no pocket could be built, and the drum came
*** back SOLID. *** A solid drum is HEAVIER than a hollow one, so the
*** mass would be overstated -- and the module would still report
*** success. *** Nothing counted the hollowed drums. ***

*** SO THIS PROBE COUNTS THEM. *** It re-implements the three branches
by calling the same functions the producer calls, and reports which
drums take which path.

Run:  python.exe -X utf8 probe_cavity.py
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_layout as vl
import v30_cad as vc
import _v29_cad as cad


def main() -> int:
    lay = vl.the_layout()
    by_design = []
    offset_failed = []
    too_few = []
    hollowed = []

    for j in range(lay.unit_count):
        u = lay.unit(j)
        r_max = u.r_out_max
        if r_max < cad.SHELL_MIN_R_MM:
            by_design.append(j)
            continue
        prof, wall_now = vc._the_cavity_profile(r_max, cad.SHELL_WALL_MM,
                                                 r_max)
        if prof is None:
            offset_failed.append(j)
            continue
        inner = []
        for xl in u.stations():
            r_out = u.outer_radius(xl)
            if r_out < r_max * 0.92:
                continue
            p, _w = vc._the_cavity_profile(r_out, wall_now, r_out)
            if p is None:
                continue
            r_lobe = vc._the_profile_radius(p, 0.0)
            if r_lobe <= r_max * 0.6:
                continue
            inner.append((xl, p))
        if len(inner) < 2:
            too_few.append(j)
            continue
        hollowed.append(j)

    print("the units:", lay.unit_count)
    print()
    print("  HOLLOWED              : %d  %s" % (len(hollowed), hollowed))
    print("  SOLID BY DESIGN (r<%g): %d  %s"
          % (cad.SHELL_MIN_R_MM, len(by_design), by_design))
    print("  SILENT FAILURE (offset): %d  %s"
          % (len(offset_failed), offset_failed))
    print("  SILENT FAILURE (pockets): %d  %s"
          % (len(too_few), too_few))
    print()
    n_silent = len(offset_failed) + len(too_few)
    print("  the SILENT failures: %d" % n_silent)
    if n_silent:
        print("  *** THE DEGRADATION IS FIRING -- the mass is OVERSTATED. ***")
    else:
        print("  the degradation is NOT firing -- every hollowable drum")
        print("  got its cavity.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""WHAT DRIVES THE SAG? AND WHAT IS THE CURE?

*** (2026-12-01) *** The bore must fit inside the drum, and it does
*** not, because the bore must hold the core's SAG. *** This module
*** isolates the sag's drivers, because the cure depends on which one
*** dominates.

*** THE MODEL: *** `a1 + a2 = theta` (the drum's share of the turn and
*** the gap's), `R*sin(a1) = L_drum - L_bond` (the drum's axial reach)
*** and `R*sin(a2) = L_gap` (the gap's). *** And
*** `sag = R*(1 - cos(a1))`.
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_drum as vd
import v30_const as vc


def the_run():
    lay = vl.the_layout(n_units=38, dtheta_deg=1230.0 / 37.0,
                        tip_dia_mm=8.8, length_mm=1800)
    th = math.radians(lay.dtheta_deg)

    print("THE SAG vs THE DRUM's LENGTH, at a FIXED gap")
    print("=" * 66)
    print()
    print("  %12s %12s %12s %12s" % ("L_drum", "R", "a1", "the sag"))
    print()
    for gap in (1.0725, 3.0, 6.0):
        print("  *** the gap %6.3f mm ***" % gap)
        for Ld in (2, 3, 4, 5, 6, 8, 10, 14, 20):
            R, a1, sag = vd.the_unit_geometry(Ld, gap, 0.0, th)
            print("  %12.1f %12.4f %12.4f %12.4f"
                  % (Ld, R, math.degrees(a1), sag))
        print()

    print("THE SAG vs THE GAP, at a FIXED drum's length")
    print("=" * 66)
    print()
    print("  %12s %12s %12s %12s" % ("L_gap", "R", "a1", "the sag"))
    print()
    for Ld in (4.0, 8.0, 16.0):
        print("  *** the drum %6.2f mm ***" % Ld)
        for gap in (0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0):
            R, a1, sag = vd.the_unit_geometry(Ld, gap, 0.0, th)
            print("  %12.1f %12.4f %12.4f %12.4f"
                  % (gap, R, math.degrees(a1), sag))
        print()

    print("THE CURE: SHORT DRUMS, LONG GAPS")
    print("=" * 66)
    print()
    print("  *** THE SAG IS SET BY THE DRUM's LENGTH, *** because `R` is")
    print("  *** (L_drum - L_bond)/sin(a1) and the gap only bounds it")
    print("  *** from above. *** So shortening the drums IS the cure, and")
    print("  *** the gap has to pay for it in the span. ***")
    print()
    print("  %12s %12s %12s %12s %12s" %
          ("L_drum", "L_gap", "R", "the sag", "the turn's a1"))
    print()
    for Ld in (2.0, 4.0, 6.0, 8.0, 12.0):
        for gap in (4.0, 8.0, 16.0):
            R, a1, sag = vd.the_unit_geometry(Ld, gap, 0.0, th)
            print("  %12.1f %12.1f %12.4f %12.4f %12.4f"
                  % (Ld, gap, R, sag, math.degrees(a1)))
        print()


if __name__ == "__main__":
    the_run()

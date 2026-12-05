"""MEASURE the cable's path and its wrap, unit by unit.

This is the number that decides the motor, so it is measured from the
built geometry, not assumed.

WHAT THE GEOMETRY ACTUALLY IS (measured)
-----------------------------------------
Each unit is a WEDGE: its drum's outer radius is 0 at BOTH end planes
and reaches its maximum on the barrel in the middle. Verified:
    unit 0:  x 0.000..3.232, R(x_start) = 0.000, R(mid) = 2.500,
             R(x_end) = 0.000
    unit 41: x 922.423..1000.000, R_max = 60.000

So consecutive units touch at their common end plane, where BOTH have
r = 0: there is no gap in the axial sense, but the material at the
joint plane is only the elastic core on the axis.

The cable hole is a straight generatrix, so the hole's axis is a
straight cone, and consecutive units' holes are COLLINEAR: the cable
runs STRAIGHT through the whole arm in the open state, and the total
wrap is ZERO.

THE FRICTION THEREFORE COMES FROM THE JOINT CLOSURE. As a joint
closes by phi, its two units rotate relative to each other by phi,
and the hole's generatrix rotates with them, so the cable's direction
changes by phi at that joint. Over the whole arm the cable wraps by
the sum of the closure angles.

This is what the paper's mechanism says and it is what the reference
code's capstan term (exp(mu * n * dTheta)) encodes.

BUT THERE IS A SECOND, FIXED CONTACT: the cable must clear the drum's
RIM as it passes each unit, because the hole is at 0.5-0.9 of the
drum's radius and the drum is a cone whose radius peaks on the
barrel. Where the hole's generatrix is tangent to (or inside) the
drum's outer surface, the cable is pressed against the drum, and
that contact is a capstan surface with a real wrap angle.

This script measures, for every unit:
  * the hole's generatrix position relative to the drum's outer
    surface - is the hole inside the material, or does the cable
    run in free air beyond the drum?
  * the wrap angle the cable incurs at the rim.
"""
from __future__ import annotations

import io
import math
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
from v28_arm import _outer_radius_at, build_arm_2d
from v28_design import solve_paper_1m


def main():
    lay = solve_paper_1m()
    arm2d = build_arm_2d(
        a=lay.a, b=lay.b, dtheta_deg=lay.dtheta_deg, p=lay.p,
        elastic_percent=lay.elastic_percent, unit_count=lay.unit_count,
    )
    n = lay.unit_count
    total = lay.length_mm

    r_hole_tip = 0.50 * lay.tip_drum_radius_mm
    r_hole_root = 0.90 * lay.root_drum_radius_mm
    slope = (r_hole_root - r_hole_tip) / total

    def hole_r(x):
        return r_hole_tip + slope * x

    def R_of(k, x):
        """the drum's outer radius of tip-index k at station x"""
        return _outer_radius_at(arm2d.units[k].poly, x)

    print("the hole's generatrix: r %.3f (tip) -> %.3f (root), slope %.6f"
          % (r_hole_tip, r_hole_root, slope))
    print("  direction inside a unit: %.4f deg from the axis"
          % math.degrees(math.atan(abs(slope))))
    print()
    print("  unit   x_start   x_end   R_max   hole_r@start  hole_r@end"
          "   hole OUTSIDE the drum?")
    n_out = 0
    for k in (0, 1, 2, 5, 10, 20, 30, 40, 41):
        u = arm2d.units[k]
        hs = hole_r(u.x_start)
        he = hole_r(u.x_end)
        # the hole is OUTSIDE the drum if the hole's radius exceeds the
        # drum's outer radius at that station
        out_s = hs > R_of(k, u.x_start) + 1e-9
        out_e = he > R_of(k, u.x_end) + 1e-9
        print("  %4d %9.3f %8.3f %8.3f %11.3f %13.3f   start=%s end=%s"
              % (k, u.x_start, u.x_end, u.r_max, hs, he,
                 "OUT" if out_s else "in", "OUT" if out_e else "in"))

    # --- the wrap at the rim, for every unit ----------------------------
    print()
    print("the cable's turn as it passes each unit's tip end (the joint)")
    print("  unit   x_end    R(x_end-)  hole_r   R_max  gap(hole vs drum)")
    worst_press = 0.0
    for k in range(n - 1):
        u = arm2d.units[k]
        # just inboard of the joint
        x = u.x_end - 1e-6
        r_rim = R_of(k, x)
        hr = hole_r(x)
        # if the hole's centre is OUTSIDE the drum, the cable runs in
        # free air: no rim contact.
        # if the hole's centre is INSIDE the drum, the cable is inside
        # the material - impossible, so the hole must break out of the
        # drum's surface, and the cable is pressed against the rim.
        press = hr - r_rim
        if press > worst_press:
            worst_press = press
        if k in (0, 1, 2, 5, 10, 20, 30, 40):
            print("  %4d %9.3f %10.3f %8.3f %7.3f  %+8.3f"
                  % (k, u.x_end, r_rim, hr, u.r_max, press))
    print()
    print("  the largest hole-outside-drum offset: %+.3f mm" % worst_press)
    return 0


if __name__ == "__main__":
    sys.exit(main())

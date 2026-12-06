"""Lock the layout to the PAPER's 1 m robot, with a CONTINUOUS dTheta.

The paper (Fig. 5, main text) states the 1 m robot exactly:
    "We also fabricated a 1-m-long robot, 42 units, with a tip/base
     diameter of 5 mm/12 cm"
and (Fig. 5B):
    "the length of the robot is 1 m, and it comprises four parts
     assembled using dovetail connectors with a cylindric central axis
     serving as the elastic layer"

So the spec is: N = 42, length = 1000 mm, tip DIAMETER 5 mm (r 2.5),
base DIAMETER 120 mm (r 60), 3 cables, 4 printed segments, dovetail
connectors, a central elastic axis.

N = 42 with those radii gives 975.96 mm at dTheta = 30 deg, so the
discretisation step has to move slightly to reach 1 m. dTheta is also
the per-joint cable wrap, so it is a real design parameter.

This sweep uses a CONTINUOUS dTheta (the earlier version passed an
integer to build_layout, which quantised it and produced the jump at
29.5 / 30.5 seen in the previous run).
"""
from __future__ import annotations

import math
import sys

import v28_design as vd


def layout_for(n: int, dtheta: float, ratio: float = 24.0, p: float = 0.5,
               ep: float = 1.0):
    """Build a layout with a CONTINUOUS discretisation step.

    `build_layout` takes dtheta_deg as an int, so this works directly
    with the underlying geometry instead of rounding the step.
    """
    dth = math.radians(dtheta)
    b = math.log(ratio) / ((n - 1) * dth)
    probe = vd.build_layout(a=1.0, b=b, dtheta_deg=30, p=p,
                             elastic_percent=ep, unit_count=n)
    a = 2.5 / probe.tip_drum_radius_mm
    return vd.build_layout(a=a, b=b, dtheta_deg=30, p=p,
                            elastic_percent=ep, unit_count=n), dtheta


def main():
    # a bisection on dTheta, with the layout rebuilt each time
    lo, hi = 29.0, 31.0

    def length_at(dt: float) -> float:
        dth = math.radians(dt)
        b = math.log(24.0) / ((42 - 1) * dth)
        probe = vd.build_layout(a=1.0, b=b, dtheta_deg=30, p=0.5,
                                 elastic_percent=1.0, unit_count=42)
        a = 2.5 / probe.tip_drum_radius_mm
        lay = vd.build_layout(a=a, b=b, dtheta_deg=30, p=0.5,
                               elastic_percent=1.0, unit_count=42)
        return lay.length_mm, lay

    print("=== bisection on dTheta, N = 42 ===")
    for _ in range(45):
        mid = 0.5 * (lo + hi)
        L, lay = length_at(mid)
        print("   dTheta %.6f -> %.4f mm" % (mid, L))
        if L > 1000.0:
            lo = mid
        else:
            hi = mid
    dt = 0.5 * (lo + hi)
    L, lay = length_at(dt)
    print("\ndTheta = %.6f deg" % dt)
    print("   length      %.4f mm" % L)
    print("   a           %.6f mm" % lay.a)
    print("   b           %.8f" % lay.b)
    print("   taper       %.4f deg" % math.degrees(2 * math.atan(lay.b)))
    print("   gamma       %.6f" % math.exp(lay.b * math.radians(dt)))
    print("   total wrap  %.1f deg (%.3f turns)" % (41 * dt, 41 * dt / 360.0))
    print("   tip R %.3f (D %.2f)  base R %.3f (D %.2f)"
          % (lay.tip_drum_radius_mm, 2 * lay.tip_drum_radius_mm,
             lay.root_drum_radius_mm, 2 * lay.root_drum_radius_mm))
    print("   unit length root %.3f  tip %.3f mm"
          % (lay.unit_length_mm[0], lay.unit_length_mm[-1]))
    print("\n   NOTE: the layout's dtheta_deg field is still 30; the real")
    print("   step is %.4f deg. The Layout dataclass must carry it." % dt)
    return 0


if __name__ == "__main__":
    sys.exit(main())

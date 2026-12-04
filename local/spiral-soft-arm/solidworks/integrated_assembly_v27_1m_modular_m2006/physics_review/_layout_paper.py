"""Lock the layout to the PAPER's 1 m robot.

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

N = 42 with those radii gives 975.96 mm at the nominal dTheta = 30 deg.
To get exactly 1 m with N = 42 the discretisation step has to move
slightly, and dTheta is also the per-joint wrap angle, so it is a real
design parameter, not a free formatting choice. This sweeps it.

WHY NOT JUST USE N = 43 (1000 mm at dTheta = 30 deg)?
Because then the arm is 43 units, not the paper's 42, and the joint
count, the total cable wrap (N-1)*dTheta = 1260 deg and the taper
angle all differ from the published machine. Matching the published
machine is worth 2 % of length.
"""
from __future__ import annotations

import math
import sys

from v28_design import build_layout


def layout_for(n: int, dtheta: float, ratio: float = 24.0, p: float = 0.5,
               ep: float = 1.0):
    dth = math.radians(dtheta)
    b = math.log(ratio) / ((n - 1) * dth)
    probe = build_layout(a=1.0, b=b, dtheta_deg=int(round(dtheta)), p=p,
                          elastic_percent=ep, unit_count=n)
    a = 2.5 / probe.tip_drum_radius_mm
    return build_layout(a=a, b=b, dtheta_deg=int(round(dtheta)), p=p,
                         elastic_percent=ep, unit_count=n)


def main():
    print("=== N = 42, sweep dTheta for exactly 1000 mm ===")
    print("  dTheta   length(mm)    err      taper(deg)   gamma     wrap(deg)")
    best = None
    dt = 29.0
    while dt <= 31.001:
        try:
            l = layout_for(42, dt)
        except Exception:
            dt += 0.05
            continue
        err = abs(l.length_mm - 1000.0)
        g = math.exp(l.b * math.radians(round(dt)))
        wrap = (l.unit_count - 1) * round(dt)
        print("   %5.2f  %9.3f  %+8.4f   %8.4f  %.6f   %7.1f"
              % (dt, l.length_mm, l.length_mm - 1000.0,
                 math.degrees(2 * math.atan(l.b)), g, wrap))
        if best is None or err < best[0]:
            best = (err, dt, l)
        dt += 0.05
    err, dt, l = best
    print("\nbest: dTheta = %.2f deg -> %.4f mm (err %.4f mm)"
          % (dt, l.length_mm, l.length_mm - 1000.0))
    print("   a = %.6f mm, b = %.8f, taper = %.4f deg"
          % (l.a, l.b, math.degrees(2 * math.atan(l.b))))
    print("   gamma = %.6f, total wrap = %.1f deg (%.3f turns)"
          % (math.exp(l.b * math.radians(round(dt))), (l.unit_count - 1) * round(dt),
             (l.unit_count - 1) * round(dt) / 360.0))
    print("   tip drum R %.3f -> D %.2f ; base drum R %.3f -> D %.2f"
          % (l.tip_drum_radius_mm, 2 * l.tip_drum_radius_mm,
             l.root_drum_radius_mm, 2 * l.root_drum_radius_mm))
    print("   unit length root %.3f mm, tip %.3f mm"
          % (l.unit_length_mm[0], l.unit_length_mm[-1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

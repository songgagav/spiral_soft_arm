"""Measure the arm's outer taper from the geometry, not from a formula.

Two different "taper" definitions are in circulation:

  * `taper_angle_deg(b)` in v28_design.py, which is the reference's
    formula: 2*atan( b*(eb-1) / (sqrt(1+b^2)*(eb+1)) ).
  * 2*atan(b), the half-angle of the tangent to the log spiral.

They disagree (7.10 deg vs 16.63 deg for b = 0.1461), and the
difference matters: the elastic layer's slope is derived from the
taper, so getting it wrong by 2.3x changes the core radius and hence
the joint stiffness, which goes as the core's FOURTH power.

So measure it: the arm's outer envelope, sampled from the built
geometry, fitted to a cone. The cone's half-angle from the axis is
the taper that the packing geometry actually sees.
"""
from __future__ import annotations

import math
import sys

import v28_design as vd
from v28_design import solve_paper_1m


def main():
    lay = solve_paper_1m()
    print("layout: %d units, %.4f mm, b = %.8f"
          % (lay.unit_count, lay.length_mm, lay.b))
    print("  reference formula taper_angle_deg(b) = %.4f deg" % vd.taper_angle_deg(lay.b))
    print("  2*atan(b)                           = %.4f deg"
          % math.degrees(2 * math.atan(lay.b)))
    print()

    # the outer envelope: for each unit, the barrel's radius and the
    # axial position of the barrel's midpoint
    print("  unit  barrel_r   barrel_x_mid   r/x")
    pts = []
    for k, prof in enumerate(lay.drum_profile):
        # the profile is ROOT first; find the plateau
        r_max = max(r for _x, r in prof)
        band = [x for x, r in prof if r >= r_max - 1e-6]
        if not band:
            continue
        xm = 0.5 * (min(band) + max(band))
        pts.append((xm, r_max))
        if k % 6 == 0 or k == len(lay.drum_profile) - 1:
            print("  %4d  %9.4f  %13.4f   %8.5f"
                  % (k, r_max, xm, r_max / xm if xm else 0.0))

    # the cone through the origin that best fits the envelope:
    # r = x * tan(half_angle)
    print("\n  fit r = x*tan(psi) through the envelope's midpoints:")
    num = sum(x * r for x, r in pts)
    den = sum(x * x for x, r in pts)
    t = num / den if den else 0.0
    psi = math.degrees(math.atan(t))
    print("    tan(psi) = %.6f -> half-angle %.4f deg, full %.4f deg"
          % (t, psi, 2 * psi))
    # the fit through the barrel's OUTER edge instead
    num = sum(x * r for x, r in pts)
    print("    (the envelope's own slope varies; see the residuals below)")

    resid = [(r - t * x) for x, r in pts]
    print("    residual min %.4f max %.4f mm" % (min(resid), max(resid)))

    # a better fit: least squares on (x, r) with the intercept free
    n = len(pts)
    sx = sum(x for x, _r in pts)
    sy = sum(r for _x, r in pts)
    sxx = sum(x * x for x, _r in pts)
    sxy = sum(x * r for x, r in pts)
    denom = n * sxx - sx * sx
    if abs(denom) > 1e-9:
        slope = (n * sxy - sx * sy) / denom
        icept = (sy - slope * sx) / n
        print("    least squares with intercept: r = %.6f*x %+.4f"
              % (slope, icept))
        print("    -> the envelope's slope is %.4f deg from the axis"
              % math.degrees(math.atan(slope)))
        print("    -> it does NOT pass through the origin (offset %.3f mm)"
              % icept)

    print("\n  the elastic band's law r = m*(x + l_vtip):")
    print("    l_vtip = %.4f mm, m = %.6f -> slope angle %.4f deg"
          % (lay.l_vtip_mm, lay.ray_slope,
             math.degrees(math.atan(lay.ray_slope))))
    return 0


if __name__ == "__main__":
    sys.exit(main())

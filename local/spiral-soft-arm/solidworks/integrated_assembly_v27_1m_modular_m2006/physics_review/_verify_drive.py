"""Cross-check the drive module's segment functions against the
analytic solve.

This is a CONSISTENCY CHECK, not new physics: it confirms that
`apply_closure` and `friction_segments` now reproduce the numbers
that `_solve_drive.py` derives analytically.

WHAT IS CHECKED
---------------
1. `apply_closure` counts each joint ONCE. With every joint closed to
   dTheta the total wrap must be 41 * 30.391651 = 1246.06 deg
   (3.4611 turns), NOT the 2492.12 deg that the double-counted
   version produced.

2. `friction_segments` must give a capstan ratio of
   exp(mu * 1246.06 deg) at the root, matching the analytic value.

3. `uniform_curl_core_radii` must satisfy the uniform-curl law: the
   radius at every unit must be s*(a*L)^(1/4), so that the tension
   computed from the law is the SAME at every joint.

4. `uniform_curl_tension` must be consistent with the moment arm
   cancelling: T = M/a must equal E*pi*s^4*phi/4 at every joint.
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
import v28_drive2 as dr
from v28_design import solve_paper_1m


def main() -> int:
    lay = solve_paper_1m()
    dth = math.radians(lay.dtheta_deg)
    n = lay.unit_count
    ok = True

    path = dr.build_cable_path(lay)
    print("=== 1. the wrap is counted once ===")
    print("  the open state's total wrap: %.4f deg (must be 0)"
          % path.total_wrap_deg)

    # the layout's arrays are ROOT first, so closure_deg[0] is the
    # root-most joint
    closure = [lay.dtheta_deg] * (n - 1)
    closed = dr.apply_closure(path, closure)
    expect = (n - 1) * lay.dtheta_deg
    print("  the closed state's total wrap: %.4f deg" % closed.total_wrap_deg)
    print("  the expected: %.4f deg = %.4f turns" % (expect, expect / 360.0))
    good = abs(closed.total_wrap_deg - expect) < 1e-9
    print("  -> %s" % ("PASS" if good else "FAIL"))
    ok = ok and good

    print()
    print("=== 2. the capstan ratio over the whole arm ===")
    for mu in (0.04, 0.08, 0.12):
        segs = dr.friction_segments(closed, mu=mu)
        r_seg = segs[-1]["tension_ratio_to_tip"]
        r_analytic = math.exp(mu * math.radians(expect))
        good = abs(r_seg - r_analytic) / r_analytic < 1e-9
        print("  mu = %.2f: the segments give x%.6f, the analytic gives"
              " x%.6f -> %s" % (mu, r_seg, r_analytic,
                               "PASS" if good else "FAIL"))
        ok = ok and good

    print()
    print("=== 3. the uniform-curl law holds at every joint ===")
    s = 0.34914
    radii = dr.uniform_curl_core_radii(lay, scale=s)
    worst = 0.0
    for i in range(n):
        z = lay.unit_z_mm[i]
        f = z / lay.length_mm
        a = 0.90 * lay.root_drum_radius_mm + (
            0.50 * lay.tip_drum_radius_mm
            - 0.90 * lay.root_drum_radius_mm) * f
        L = lay.unit_length_mm[i]
        want = s * (a * L) ** 0.25
        worst = max(worst, abs(radii[i] - want))
    print("  the worst deviation from s*(a*L)^(1/4): %.3e mm" % worst)
    good = worst < 1e-12
    print("  -> %s" % ("PASS" if good else "FAIL"))
    ok = ok and good

    print()
    print("=== 4. the tension is the same at every joint ===")
    E = dr.TPU95A_E_MPA
    tensions = []
    for i in range(n):
        a = 0.90 * lay.root_drum_radius_mm + (
            0.50 * lay.tip_drum_radius_mm
            - 0.90 * lay.root_drum_radius_mm) * (lay.unit_z_mm[i] / lay.length_mm)
        L = lay.unit_length_mm[i]
        k = E * math.pi * radii[i] ** 4 / (4.0 * L) / 1000.0   # N*m/rad
        M = k * dth                                          # N*m
        tensions.append(M / (a / 1000.0))                     # N
    lo, hi = min(tensions), max(tensions)
    print("  the per-joint tension: %.6f .. %.6f N (spread %.2e)"
          % (lo, hi, hi - lo))
    t_law = dr.uniform_curl_tension(scale=s, dtheta_rad=dth, E_mpa=E)
    print("  the law's single value: %.6f N" % t_law)
    good = (hi - lo) < 1e-9 and abs(t_law - hi) < 1e-9
    print("  -> %s" % ("PASS" if good else "FAIL"))
    ok = ok and good

    print()
    print("=== 5. the curl's geometry ===")
    sp = dr.packed_log_spiral(lay, dtheta_rad=dth)
    print("  is a log spiral: %s (b_fit %.8f vs %.8f, resid %.2e)"
          % (sp["is_log_spiral"], sp["b_fit"], sp["b_expected"],
             sp["max_log_residual"]))
    ok = ok and bool(sp["is_log_spiral"])

    tr = dr.curl_travel(lay, dtheta_rad=dth)
    print("  the travel (the straight-line shortening): %.2f mm"
          % tr["travel_mm"])
    print("  the packed chord: %.2f mm, the packed arc: %.2f mm"
          % (tr["packed_chord_mm"], tr["packed_arc_length_mm"]))

    print()
    print("OVERALL: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

"""THE SEAT, SEAT BY SEAT -- DOES THE BALL FIT ITS POCKET?

*** (2026-12-01) *** The candidates' comparison found that the seat's
*** BALL must fit its POCKET, and that the socket's DEPTH is the
*** binding constraint at the TIP -- where the drum is short. *** But
*** the tip seam is also the seam with the LEAST moment, so a shallow
*** socket there is not automatically a failure: what matters is
*** whether that seam's own seat fits ITS socket. *** So the check is
*** PER SEAM, and it is reported per seam. ***

*** AND THE DEPTH's CAP MUST BE UNDERSTOOD, NOT ASSUMED. *** The
*** socket is bored into the boundary drum's root-ward CYLINDER, and
*** the cylinder's length is `u.length - (u.cone_b - u.trim_a)` -- so
*** the tip drum, which is only a few mm long, gives a socket only a
*** few mm deep. *** So the cap is the tip drum's length, and the
*** lever is the tip drum's length. *** See
*** [[v29-the-joints-lock-is-a-flange-not-a-pin]] and
*** [[the-seat-is-a-parallel-path-not-a-stiffness-match]].
"""
import sys
import math
import json

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v29_print_segments as ps
from v30_drum import the_unit_geometry

CLEAR = seat.BALL_CLEAR_MM

CANDIDATES = [22, 24, 26, 28, 30, 32, 34]

all_rows = {}
for n in CANDIDATES:
    dtheta = vc.TOTAL_CURL / (n - 1)
    lay = vl.the_layout(n_units=n, dtheta_deg=dtheta)
    theta = math.radians(lay.dtheta_deg)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    segs, _, _ = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)

    print("=" * 112)
    print("n = %d, the turn %.4f deg" % (n, lay.dtheta_deg))
    print("=" * 112)
    print("  %-5s %-9s %-11s %-10s %-10s %-10s %-10s %-9s %-9s"
          % ("the unit", "the mom", "the reach", "the depth",
             "r_neck", "r_ball", "the need", "the slack", "the verdict"))
    rows = []
    for jd in joints:
        x = jd["the_x_mm"]
        idx = None
        for k in range(n):
            u = lay.unit(k)
            if u.x_start <= x <= u.x_start + u.length:
                idx = k
                break
        if idx is None:
            continue
        R, a1, sag = the_unit_geometry(lengths[idx], gaps[idx], bonds[idx], theta)
        reach = jd["the_spigot_length_mm"]
        depth = jd["the_socket_depth_mm"]
        res = seat.the_seat_design(m_acc[idx], theta, R * theta,
                                   lengths[idx] + gaps[idx], vc.E, reach)
        if res is None:
            print("  %-5d *** NO DESIGN ***" % idx)
            continue
        r_neck = res["the_r_seat"]
        r_ball = max(r_neck, seat.BALL_MIN_R_MM)
        # *** THE BALL MUST FIT THE SOCKET. *** The ball's centre sits
        # *** at the socket's depth less the ball's radius, so the
        # *** socket must be at least the ball's DIAMETER deep for the
        # *** ball to be recessed; a shallower socket still works if
        # *** the ball PROTRUDES, and then the pocket's bearing is
        # *** reduced. *** So the honest measure is the slack: the
        # *** socket's depth minus the ball's diameter.
        need = 2.0 * (r_ball + CLEAR)
        slack = depth - need
        # *** AND THE BALL MAY PROTRUDE, BUT NOT BY MUCH: a ball that
        # *** sticks out more than its own radius has no bearing at
        # *** all, and the joint would pivot on the socket's rim. ***
        protrude = need - depth
        if slack >= 0.0:
            verdict = "recessed"
        elif protrude <= r_ball:
            verdict = "PROTRUDES %.2f" % protrude
        else:
            verdict = "NO BEARING"
        print("  %-5d %-9.1f %-11.4f %-10.3f %-10.3f %-10.3f %-10.3f %-9.3f %-9s"
              % (idx, m_acc[idx], reach, depth, r_neck, r_ball, need,
                 slack, verdict))
        rows.append({"the_unit": idx, "the_m": m_acc[idx],
                     "the_reach": reach, "the_depth": depth,
                     "the_r_neck": r_neck, "the_r_ball": r_ball,
                     "the_need": need, "the_slack": slack,
                     "the_verdict": verdict,
                     "the_balanced": res["the_balanced"],
                     "the_sigma_seat": res["the_sigma_seat"],
                     "the_drum_len": lengths[idx]})
    all_rows[n] = rows
    print()

print("=" * 112)
print("THE SUMMARY: the binding seam at each candidate")
print("=" * 112)
print("  %-4s %-9s %-11s %-11s %-11s %-11s %-9s"
      % ("n", "the turn", "the tip's d", "the tip's need", "the tip's r_neck",
         "the tip's mom", "the verdict"))
for n in CANDIDATES:
    rows = all_rows[n]
    if not rows:
        continue
    tip = min(rows, key=lambda r: r["the_unit"])
    print("  %-4d %-9.4f %-11.3f %-11.3f %-11.3f %-11.1f %-9s"
          % (n, vc.TOTAL_CURL / (n - 1), tip["the_depth"], tip["the_need"],
             tip["the_r_neck"], tip["the_m"], tip["the_verdict"]))
print()
print("  the tip drum's length at each candidate:")
for n in CANDIDATES:
    rows = all_rows[n]
    if not rows:
        continue
    tip = min(rows, key=lambda r: r["the_unit"])
    print("     n = %2d: the tip drum %.3f mm, the socket's depth %.3f mm"
          % (n, tip["the_drum_len"], tip["the_depth"]))

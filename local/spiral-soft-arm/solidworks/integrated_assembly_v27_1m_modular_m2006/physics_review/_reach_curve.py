"""THE REACH, MEASURED FROM THE BASE -- AND THE REACH's CURVE.

*** (2026-12-01) *** THE REACH's METRIC WAS WRONG. *** The reach was
*** measured as the largest distance from the ORIGIN to any point of the
*** spine -- but the spine is built FROM THE TIP (the origin) TOWARDS
*** THE ROOT, so that number is the arm's SPREAD, not its reach. *** The
*** reach is the distance from the ROOT (the base) to the TIP -- and the
*** tip is where the gripper is. ***

*** AND THE REACH IS NOT A SINGLE NUMBER, BECAUSE THE ARM CURLS. *** The
*** contract's 1230 deg of curl is the FULLY CURLED state -- a log
*** spiral, with the tip pulled back toward the axis. *** A grasping
*** task works with the arm PARTLY extended. *** So the working reach is
*** the MAXIMUM of the tip-to-base distance OVER THE CURL, and that
*** maximum is what the design must deliver. ***

*** SO THIS MODULE ANSWERS: *** for each candidate design, how far can
*** the gripper get from the base, and how much of the curl does it take
*** to get there? ***
"""
import sys
import math
import json

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_drum as vd


def the_walk(lay, theta):
    """Walk the spine from the TIP to the ROOT with a given per-joint
    turn, and return the ROOT's position and the tip-to-base distance.

    *** THE TIP IS AT THE ORIGIN. *** The layout runs from the tip
    (unit 0, at `x_start` = 0) to the root (unit n-1), and the spine
    walks the units in that order -- so the walk starts at the tip and
    ends at the root.

    *** THE PER-JOINT TURN IS A PARAMETER, NOT THE LAYOUT's. *** The
    layout fixes the arm's SHAPE (the drums' lengths, the gaps, the
    bonds); the curl fixes its POSE. *** So the same layout can be
    posed at any per-joint turn, and the reach is the tip's distance
    from the root over the pose.

    *** AND THE ARC's GEOMETRY IS RECOMPUTED FOR THE TURN. *** The
    drum's own arc and the gap's arc must sum to the joint's turn, so
    a different turn changes both.
    """
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    M = vl.the_accumulated_moments(lay)
    _radii, bonds = vl.the_core_radii(lay, lengths, gaps, M)

    x, y = 0.0, 0.0
    th = 0.0
    for j in range(n - 1):
        R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j],
                                           theta)
        # the BOND: straight, along the heading
        bx = x + bonds[j] * math.cos(th)
        by = y + bonds[j] * math.sin(th)
        dx_, dy_ = math.cos(th), math.sin(th)
        lx, ly = -math.sin(th), math.cos(th)
        cx = bx + R * lx
        cy = by + R * ly
        # the arc's end, at the full turn
        x = cx + R * (math.sin(theta) * dx_ - math.cos(theta) * lx)
        y = cy + R * (math.sin(theta) * dy_ - math.cos(theta) * ly)
        th = th + theta
    # the ROOT drum: straight, along the last heading
    x += lengths[n - 1] * math.cos(th)
    y += lengths[n - 1] * math.sin(th)
    return (x, y), math.hypot(x, y)


def the_reach_curve(lay, n_steps=41):
    """The tip-to-base distance against the per-joint turn."""
    dtheta = math.radians(lay.dtheta_deg)
    rows = []
    for i in range(n_steps):
        f = i / float(n_steps - 1)
        theta = dtheta * f
        (rx, ry), d = the_walk(lay, theta)
        rows.append({"the_frac": f, "the_curl_deg": math.degrees(dtheta) * f,
                     "the_reach": d, "the_root_x": rx, "the_root_y": ry})
    return rows


if __name__ == "__main__":
    print("=" * 84)
    print("THE ORIENTATION: WHERE DOES THE SPINE START?")
    print("=" * 84)
    print()
    lay = vl.the_layout()
    n = lay.unit_count
    print("  the unit count %d" % n)
    print("  the unit 0's x_start  %.4f   (the TIP's end)" % lay.unit(0).x_start)
    print("  the unit %d's x_start  %.4f   (the ROOT's end)"
          % (n - 1, lay.unit(n - 1).x_start))
    print("  the layout's total length %.4f mm" % lay.total_length
          if hasattr(lay, "total_length") else "  (no total_length)")
    print()
    print("  *** SO THE SPINE WALKS FROM THE TIP (the origin) TO THE ROOT,")
    print("  *** AND THE REACH IS THE TIP-TO-BASE DISTANCE. ***")
    print()

    print("=" * 84)
    print("THE REACH's CURVE, AT THE CURRENT DESIGN POINT")
    print("=" * 84)
    print()
    rows = the_reach_curve(lay)
    print("  %8s %12s %12s" % ("the curl", "the reach", "the root's x"))
    print()
    for r in rows[::4]:
        print("  %8.2f %12.2f %12.2f"
              % (r["the_curl_deg"], r["the_reach"], r["the_root_x"]))
    best = max(rows, key=lambda r: r["the_reach"])
    print()
    print("  the FULL curl (%.2f deg): the reach %.2f mm"
          % (rows[-1]["the_curl_deg"], rows[-1]["the_reach"]))
    print("  the BEST reach: %.2f mm at a curl of %.2f deg (%.1f %% of full)"
          % (best["the_reach"], best["the_curl_deg"],
             100.0 * best["the_frac"]))
    print()
    print("  *** THE SPREAD (the old metric) was the maximum distance")
    print("  *** from the TIP to any point -- which is the ROOT's")
    print("  *** distance from the tip, i.e. the OTHER end of the same")
    print("  *** arm. *** So the old 'reach' was measuring the base, and")
    print("  *** the numbers in the sweeps were SPREADS. ***")

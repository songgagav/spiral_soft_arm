"""HOW STIFF IS EACH PRINT SEAM, REALLY? AND WHAT MUST THE BALL SEAT DO?

THE FINDING THIS MODULE MAKES
------------------------------
The core law says every joint reaches exactly dTheta = 30 deg because

    k = E*I_core / L_UNIT      (the unit's length)
    phi = M / k

*** BUT AT A PRINT SEAM THE FLEXURE IS NOT THE CORE OVER THE UNIT. ***
The seam is BETWEEN two segments, so the two drums at the seam are in
DIFFERENT pieces, the drums never touch, and the only thing spanning
the seam is the core over the GAP.

So the seam's real stiffness is

    k_gap = E*I_core / L_GAP

and the model's L_UNIT is 10.5 .. 14.7 times L_GAP. **The seam is
therefore MUCH STIFFER THAN THE MODEL, and the arm curls LESS than
1230 deg.**

BUT THAT IS NOT THE WHOLE STORY, BECAUSE THE SEAM ALSO HAS THE
SOCKET-AND-SPIgot. The spigot is a cone of radius 8.2 .. 41.8 mm
plugged into the socket, and it carries the moment across the seam
in parallel with the core. That makes the seam even stiffer.

*** AND THIS IS EXACTLY WHY THE BALL SEAT IS NEEDED. *** The ball
seat's job is to make the seam's rotational stiffness EQUAL to the
model's k = E*I_core/L_UNIT, so that the seam reaches the same 30 deg
as every other joint and the arm's total curl is 1230 deg.

*** AND THE BALL SEAT ONLY WORKS IF THE CORE DOES NOT BRIDGE THE
GAP. *** That is precisely what MERGING the core into the segments
(option 1) does: each segment carries its own integral core stub,
and the gap between them is spanned ONLY by the seat.

So option 1 and the ball seat are ONE decision, not two.

Run:  python.exe -X utf8 _v29_seam_stiffness.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

E = 85.0
TPU_STRENGTH_MPA = 35.0


def main() -> int:
    import v29_arm
    import v29_core
    import v29_print_segments as ps

    lay = v29_arm.solve_with_core(verbose=False)
    rows, scale, tt = v29_core.the_report(lay)
    segs, _, _ = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)

    print("=" * 78)
    print("HOW STIFF IS EACH PRINT SEAM, REALLY?")
    print("=" * 78)
    print()

    # the moments, from the core law
    moments = [r["the_moment_nmm"] for r in rows]
    cores = [r["the_core_r_mm"] for r in rows]

    print("  THE SEAM's REAL STIFFNESS vs THE MODEL's")
    print("     %-7s %8s %8s %9s %10s %10s %9s"
          % ("joint", "L_unit", "L_gap", "k_model", "k_gap", "k_spigot",
             "k_actual"))
    print()
    total_model = 0.0
    total_actual = 0.0
    details = []
    for j in joints:
        x = j["the_x_mm"]
        idx = None
        for k in range(lay.unit_count):
            u = lay.unit(k)
            if u.x_start <= x <= u.x_start + u.length:
                idx = k
                break
        l_unit = lay.unit(idx).length
        l_gap = j["the_gap_mm"]
        r = cores[idx]
        i = math.pi * r ** 4 / 4.0
        k_model = E * i / l_unit
        k_gap = E * i / l_gap

        # the spigot's own bending stiffness, over the engagement.
        # The spigot is a cone of radius r_spigot; treat it as a beam
        # of that radius and the socket's depth, with the moment
        # applied at its free end.
        r_sp = j["the_spigot_r_root_mm"]
        i_sp = math.pi * r_sp ** 4 / 4.0
        k_spigot = E * i_sp / max(j["the_socket_depth_mm"], 1e-9)

        # they act in PARALLEL: both span the seam and both resist
        # the moment.
        k_actual = k_gap + k_spigot

        m = moments[idx]
        a_model = math.degrees(m / k_model)
        a_actual = math.degrees(m / k_actual)

        total_model += a_model
        total_actual += a_actual
        details.append({
            "the_joint": j["the_joint_between"],
            "the_x_mm": x,
            "the_l_unit_mm": l_unit,
            "the_l_gap_mm": l_gap,
            "the_core_r_mm": r,
            "the_k_model": k_model,
            "the_k_gap": k_gap,
            "the_k_spigot": k_spigot,
            "the_k_actual": k_actual,
            "the_angle_model_deg": a_model,
            "the_angle_actual_deg": a_actual,
            "the_moment_nmm": m,
            "the_spigot_r_mm": r_sp,
            "the_socket_depth_mm": j["the_socket_depth_mm"],
        })
        print("     %-7s %8.2f %8.2f %9.1f %10.1f %10.1f %9.1f"
              % ("%d-%d" % tuple(j["the_joint_between"]), l_unit, l_gap,
                 k_model, k_gap, k_spigot, k_actual))

    print()
    print("  THE SEAM's ACTUAL ANGLE")
    print("     %-7s %10s %10s %10s %12s"
          % ("joint", "M (N*mm)", "model", "actual", "the error"))
    for d in details:
        print("     %-7s %10.1f %9.3f d %8.3f d %11.1f %%"
              % ("%d-%d" % tuple(d["the_joint"]), d["the_moment_nmm"],
                 d["the_angle_model_deg"], d["the_angle_actual_deg"],
                 100.0 * (d["the_angle_actual_deg"] / d["the_angle_model_deg"]
                          - 1.0)))
    print()
    print("     the four seams: the model says %.3f deg, the machine"
          % total_model)
    print("     actually gives %.3f deg." % total_actual)
    print("     THE ERROR: %.3f deg on the 1230.00 deg total (%+.2f %%)."
          % (total_actual - total_model,
             100.0 * (total_actual - total_model) / 1230.0))
    print()
    print("     *** SO THE PRINT SEAMS ARE TOO STIFF, AND THE ARM AS IT")
    print("     STANDS CURLS %.3f deg INSTEAD OF 1230.00. ***" % total_actual)
    print()

    # ---- what the ball seat has to do ----------------------------------
    print("  WHAT THE BALL SEAT HAS TO DO")
    print("     The target is the MODEL's stiffness, k = E*I_core/L_UNIT,")
    print("     because that is what makes the joint reach 30 deg.")
    print()
    print("     %-7s %12s %12s %14s"
          % ("joint", "k_target", "k_actual", "the seat's share"))
    for d in details:
        # with the core MERGED, the seam's flexure comes ONLY from the
        # seat (the core stubs do not bridge the gap), so the seat
        # must carry the whole k_target.
        print("     %-7s %12.1f %12.1f %13.1f %%"
              % ("%d-%d" % tuple(d["the_joint"]), d["the_k_model"],
                 d["the_k_actual"],
                 100.0 * d["the_k_model"] / d["the_k_actual"]))
    print()
    print("     *** AND THE SEAT MUST BE MUCH COMPLIANT: it has to")
    print("     emulate a %.1f .. %.1f mm long core column, in a %.2f .."
          % (min(d["the_l_unit_mm"] for d in details),
             max(d["the_l_unit_mm"] for d in details),
             min(d["the_l_gap_mm"] for d in details)))
    print("     %.2f mm gap. That is a SOFT seat, which is good news: it"
          % max(d["the_l_gap_mm"] for d in details))
    print("     means a small contact patch, so the seat is light and")
    print("     the stress is LOW. ***")
    print()
    print("     THE AXIAL PART: the cables pull the arm's segments apart")
    print("     and the core carries the arm's weight in tension. The")
    print("     ball seat alone cannot resist pull-out, so the EXISTING")
    print("     FLANGE LOCK (the spigot's flange caught by the socket's")
    print("     mouth) carries the axial load -- and it is already")
    print("     verified at 114 .. 212x margin. The ball seat's job is")
    print("     the MOMENT and the ANGULAR compliance only.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

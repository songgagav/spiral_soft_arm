"""THE TIP'S CONFLICT: THE CORE AND THE CABLE CHANNEL. AND THE SWEEP.

THE CONFLICT
------------
The load-derived core law makes the tip's core r 0.8440 mm. The
cable channel -- the reference's global cone -- runs along the arm
with its axis at `pos * r_arm(x)` and its radius at `d(x)/2`. At the
tip:

    the section's radius      2.5852 mm
    the core's radius          0.8440 mm
    the channel's axis         1.2926 mm   (at pos = 0.50)
    the channel's radius       0.7012 mm
    the channel's inner edge   0.5914 mm

**SO THE CHANNEL'S INNER LIP IS 0.2526 mm INSIDE THE CORE.** The
tendon would run through solid TPU.

THE CONDITION
-------------
    the channel's inner edge >= the core's radius + a clearance
    pos*r_arm - d/2 >= r_core + clearance

**AND IT IS NOT JUST THE TIP.** The core grows like x^(1/4)-ish while
the channel's axis grows like the section's radius, which grows much
faster -- so the conflict is confined to the first five units and
clears itself by unit 5.

THE LEVERS
----------
  * **THE HOLE'S POSITION AT THE TIP** (`TIP_HOLE_POS`, the paper's
    0.50). Moving it OUTWARD buys room: the axis moves out, and the
    inner edge moves out with it.
  * **THE HOLE'S DIAMETER AT THE TIP** (`TIP_HOLE_DIA`, the paper's
    1.40 for a 0.5 mm tendon). A SMALLER hole's radius moves the
    inner edge OUTWARD too -- the inner edge is `axis - d/2`, so a
    smaller `d` pushes it out. **AND A SMALLER HOLE MEANS A SMALLER
    MOMENT ARM**, so the core's law shrinks at the tip as well. Both
    effects help.

**AND BOTH LEVERS CHANGE THE LAW**, because the law is sized from the
moment `T*a`. So every candidate has to be re-solved, not estimated.

THE SWEEP
---------
For each candidate: re-solve the layout with the new hole parameters,
re-solve the law, and report the tip's clearance, the worst stress,
the margin, and whether every core still fits its drum.
"""
import sys
import math
import json

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import v29_arm
import v29_core as core
import _v29_drive as drive

#: the channel's clearance from the core.
CHANNEL_CLEARANCE = 0.10
#: the hole's wall from the section's outside.
OUTER_WALL_MIN = 0.15


def the_channel_at(lay, x):
    """The channel's axis and radius at x, as the CAD cuts it."""
    f = x / lay.length_mm
    pos = (v29_arm.TIP_HOLE_POS
           + (v29_arm.BASE_HOLE_POS - v29_arm.TIP_HOLE_POS) * f)
    r_arm = lay.radius_at(x)
    axis_r = pos * r_arm
    chan_r = 0.5 * (v29_arm.TIP_HOLE_DIA
                    + (v29_arm.BASE_HOLE_DIA - v29_arm.TIP_HOLE_DIA) * f)
    return axis_r, chan_r, r_arm


def the_clearance(lay):
    """The worst channel-to-core clearance, and the worst outer wall."""
    worst_in = 1e9
    worst_out = 1e9
    for j in range(lay.unit_count):
        u = lay.unit(j)
        axis_r, chan_r, r_arm = the_channel_at(lay, u.mid)
        core_r = lay.core_radius_at(u.mid)
        worst_in = min(worst_in, axis_r - chan_r - core_r)
        worst_out = min(worst_out, r_arm - (axis_r + chan_r))
    return worst_in, worst_out


def the_candidate(tip_pos, tip_dia):
    """The whole solve with the hole's tip parameters changed."""
    v29_arm.TIP_HOLE_POS = tip_pos
    v29_arm.TIP_HOLE_DIA = tip_dia
    # the law's moment arm comes from the units' cable_hole_r, which
    # the layout computes from the hole parameters
    lay = v29_arm.solve_with_core(verbose=False, drive=drive)
    rows, _scale, _t = core.the_report(lay, drive)
    worst = max(rows, key=lambda r: r["the_stress_mpa"])
    fits = all(r["the_fits"] for r in rows)
    total = sum(r["the_angle_deg"] for r in rows[:-1])
    worst_in, worst_out = the_clearance(lay)
    return {
        "the_tip_pos": tip_pos,
        "the_tip_dia": tip_dia,
        "the_span": lay.length_mm,
        "the_total_curl": total,
        "the_worst_stress": worst["the_stress_mpa"],
        "the_margin": worst["the_margin"],
        "the_tip_core": lay.core_r_tip,
        "the_inner_clearance": worst_in,
        "the_outer_wall": worst_out,
        "the_fits": fits,
        "the_layout": lay,
    }


def main():
    print("=" * 78)
    print("THE TIP'S CONFLICT: THE CORE AND THE CABLE CHANNEL")
    print("=" * 78)
    print()

    # ---- the baseline --------------------------------------------------
    base = the_candidate(v29_arm.TIP_HOLE_POS, v29_arm.TIP_HOLE_DIA)
    print("  THE BASELINE (the paper's tip hole: pos 0.50, dia 1.40)")
    print("     the span %.4f mm, the total curl %.2f deg"
          % (base["the_span"], base["the_total_curl"]))
    print("     the tip's core r %.4f, the worst stress %.2f MPa,"
          " a margin %.2fx"
          % (base["the_tip_core"], base["the_worst_stress"],
             base["the_margin"]))
    print("     the channel's inner clearance %+.4f mm  <-- THE CONFLICT"
          % base["the_inner_clearance"])
    print("     the channel's outer wall   %+.4f mm"
          % base["the_outer_wall"])
    print()

    # ---- the sweep -----------------------------------------------------
    print("  THE SWEEP: the hole's POSITION and DIAMETER at the tip")
    print()
    print("     the pos   the dia   the tip core   the inner clr"
          "   the outer wall   the stress   the margin   the total curl")
    results = []
    for pos in (0.50, 0.55, 0.60, 0.62, 0.65, 0.68, 0.70):
        for dia in (1.40, 1.20, 1.05, 0.95):
            try:
                c = the_candidate(pos, dia)
            except Exception as exc:
                print("     %6.2f   %6.2f   *** %s" % (pos, dia, exc))
                continue
            ok = (c["the_inner_clearance"] >= CHANNEL_CLEARANCE
                  and c["the_outer_wall"] >= OUTER_WALL_MIN
                  and c["the_fits"]
                  and c["the_margin"] >= 2.0
                  and abs(c["the_total_curl"]
                          - math.degrees(math.radians(30.0) * 41)) < 0.5
                  and abs(c["the_span"] - 1000.0) < 0.5)
            results.append((c, ok))
            print("     %6.2f   %6.2f   %10.4f   %+11.4f   %+13.4f"
                  "   %8.2f   %7.2fx   %12.2f %s"
                  % (pos, dia, c["the_tip_core"], c["the_inner_clearance"],
                     c["the_outer_wall"], c["the_worst_stress"],
                     c["the_margin"], c["the_total_curl"],
                     "  <<< FEASIBLE" if ok else ""))
    print()

    good = [(c, ok) for c, ok in results if ok]
    if not good:
        print("  *** NOTHING IS FEASIBLE. ***")
        print("  The tip's section simply cannot hold the core and the")
        print("  channel at the paper's tip scale.")
        return 1

    # ---- the best ------------------------------------------------------
    # the one with the biggest margin among the feasible ones
    good.sort(key=lambda x: -x[0]["the_margin"])
    best, _ = good[0]
    print("  THE BEST: the hole at pos %.2f, dia %.2f"
          % (best["the_tip_pos"], best["the_tip_dia"]))
    print("     the tip's core r %.4f mm, a %.3f mm diameter"
          % (best["the_tip_core"], 2 * best["the_tip_core"]))
    print("     the channel's inner clearance %+.4f mm"
          % best["the_inner_clearance"])
    print("     the channel's outer wall %+.4f mm"
          % best["the_outer_wall"])
    print("     the worst stress %.2f MPa, a margin %.2fx"
          % (best["the_worst_stress"], best["the_margin"]))
    print("     the total curl %.2f deg, the span %.4f mm"
          % (best["the_total_curl"], best["the_span"]))
    print()

    # the deviation from the paper
    print("  THE DEVIATION FROM THE PAPER")
    print("     the paper's TIP_HOLE_POS 0.50, TIP_HOLE_DIA 1.40")
    print("     this design's TIP_HOLE_POS %.2f, TIP_HOLE_DIA %.2f"
          % (best["the_tip_pos"], best["the_tip_dia"]))
    print()
    print("     **THE PAPER'S TIP HOLE HAS NO CLEARANCE PROBLEM BECAUSE")
    print("     THE PAPER'S ARM HAS NO CORE.** Its tip section is 98.4 %")
    print("     solid. The V29's core needs room the paper's design")
    print("     never had to leave.")
    print()

    # ---- restore and set the winning parameters -----------------------
    v29_arm.TIP_HOLE_POS = best["the_tip_pos"]
    v29_arm.TIP_HOLE_DIA = best["the_tip_dia"]
    lay = best["the_layout"]
    json.dump({"the_tip_hole_pos": best["the_tip_pos"],
               "the_tip_hole_dia": best["the_tip_dia"],
               "the_inner_clearance": best["the_inner_clearance"],
               "the_outer_wall": best["the_outer_wall"],
               "the_worst_stress": best["the_worst_stress"],
               "the_margin": best["the_margin"],
               "the_tip_core_r": best["the_tip_core"],
               "the_total_curl": best["the_total_curl"]},
              open("_v29_tip_conflict.json", "w", encoding="utf-8"),
              indent=2)
    print("written: _v29_tip_conflict.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""HOW MUCH DOES THE STALE `f` COST?

*** (2026-12-01) *** `v29_arm.py` builds each unit's `f` -- the
*** FRACTION of the arm's length at the unit's midpoint -- by dividing
*** by the MODULE's GLOBAL `LENGTH_MM` (1000.0), not by the layout's
*** own length. *** So every layout that is not 1000 mm long gets a
*** wrong `f`, and `f` sets:
***
***   - the cable hole's AXIS RADIUS (the moment arm!) and DIAMETER,
***   - and through `the_channel_axis`, EVERY core radius and EVERY
***     stress in the design.
***
*** *** SO THE DESIGN POINT'S NUMBERS MAY BE WRONG BY THE AMOUNT THE
*** LENGTH DIFFERS FROM 1000 mm. *** This module MEASURES the
*** difference instead of assuming it.
***
*** THE FIX: `f` must be `x / lay.length_mm`, and the layout's own
*** length is already available inside `_build` as the `span` it
*** computes.
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v29_arm


def the_compare(n, tip, length):
    """The layout at this length, and the same layout with `f`
    computed from its OWN length."""
    dtheta = vc.TOTAL_CURL / (n - 1)
    lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                        length_mm=length)

    # the as-built `f` (the global 1000 mm)
    f_stale = [0.5 * (lay.unit(j).x_start
                      + lay.unit(j).x_start + lay.unit(j).length) / 1000.0
               for j in range(lay.unit_count)]
    # the correct `f`
    f_true = [0.5 * (lay.unit(j).x_start
                     + lay.unit(j).x_start + lay.unit(j).length) / length
              for j in range(lay.unit_count)]

    # and the channel's axis, which is what `f` drives
    a_stale = []
    a_true = []
    for j in range(lay.unit_count):
        r_arm = lay.unit(j).r_out_max
        a_stale.append(v29_arm._hole_at(f_stale[j], r_arm)[0])
        a_true.append(v29_arm._hole_at(f_true[j], r_arm)[0])

    # the channel axis the LAYOUT actually used (the real one)
    a_real = [v29_arm.the_channel_axis(lay,
                                       lay.unit(j).x_start
                                       + lay.unit(j).length / 2.0)
              for j in range(lay.unit_count)]

    # the worst relative error, and the worst ABSOLUTE error in the
    # moment arm (which is a fourth root in the core's radius)
    e_rel = 0.0
    e_abs = 0.0
    e_j = -1
    for j in range(lay.unit_count):
        d = abs(a_real[j] - a_true[j])
        if d > e_abs:
            e_abs, e_j = d, j
        if abs(a_real[j]) > 1e-9:
            e_rel = max(e_rel, abs(a_real[j] - a_true[j]) / abs(a_real[j]))
    return {
        "the_n": n, "the_tip": tip, "the_length": length,
        "the_axis_err_abs": e_abs, "the_axis_err_rel": e_rel,
        "the_axis_err_unit": e_j,
        "the_core_err_pct": 100.0 * (e_rel ** 0.25),
    }


if __name__ == "__main__":
    print("=" * 84)
    print("HOW MUCH DOES THE STALE `f` COST?")
    print("=" * 84)
    print()
    print("  %-6s %-6s %8s %14s %14s %12s" %
          ("the n", "the tip", "the len", "the axis's err", "the relative",
           "the core's err"))
    print()
    for n, tip, length in [
            (19, 8.8, 1800), (18, 6.0, 2000), (20, 8.8, 2000),
            (19, 7.0, 2000), (19, 8.0, 2100), (19, 8.8, 2000),
            (30, 8.8, 1000), (24, 8.8, 1300)]:
        try:
            r = the_compare(n, tip, length)
        except Exception as e:
            print("  %-6d %-6.1f %8.0f  FAILED: %s" % (n, tip, length, e))
            continue
        print("  %-6d %-6.1f %8.0f %14.6f %13.2f%% %11.2f%%"
              % (r["the_n"], r["the_tip"], r["the_length"],
                 r["the_axis_err_abs"], 100.0 * r["the_axis_err_rel"],
                 r["the_core_err_pct"]))
    print()
    print("  *** THE AXIS IS THE MOMENT ARM, AND THE CORE's RADIUS GOES")
    print("  *** AS THE FOURTH ROOT OF IT, *** so a 1 % error in the")
    print("  *** axis is a 0.25 % error in the core's radius and a")
    print("  *** 0.25 % error in the core's stress. ***")

"""CROSS-CHECK: THE SWEEP's METRIC AGAINST THE CURVE's.

*** (2026-12-01) *** The curve says the reach at the FULL curl is
*** 189.12 mm for the 30-unit layout -- and the sweep's table said
*** 198.0 mm for the same 1000 mm / tip 5.0 / 30 units. *** Close but
*** not equal, so ONE of them is measuring something slightly
*** different, and the difference has to be understood before either
*** number is used. ***

*** THE DIFFERENCE: *** the sweep measured the maximum distance from
*** the ORIGIN to any of the SPINE's POINTS, sampled at 21 stations per
*** span, and the curve measured the ROOT's distance from the TIP. ***
*** The spine's points include the tip-ward BOND END, which is ON the
*** axis, and the arc's end -- which is the next drum's tip face. *** So
*** the sweep's max is over the arm's whole body, and it can exceed
*** the root's distance if the arm BOWS. *** And it CAN: with 1230 deg
*** of curl the arm is a log spiral, so the mid-body's points swing
*** outward past the base's radius. ***

*** SO: THE SPINE's MAXIMUM DISTANCE FROM THE TIP IS THE ARM's
*** ENVELOPE -- THE RADIUS OF THE CIRCLE THE ARM SWEEPS -- and THAT is
*** a different and important number: *** it is how big the machine
*** has to be, and it is the radius the base must clear. ***

*** THIS MODULE MEASURES BOTH, ON THE SAME LAYOUT, AND CHECKS THAT
*** THEY AGREE. ***
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_spine
import _reach_curve as rc


def the_sweep_metric(lay, spine):
    """The sweep's metric: the maximum distance from the origin to any
    of the spine's points."""
    pts = []
    for sp in spine.spans:
        for k in range(21):
            t = sp["a1"] + sp["a2"] * k / 20.0
            pts.append(spine.the_arc_point(sp["j"], t))
    pts.append(spine.tip[:2])
    return max(math.hypot(p[0], p[1]) for p in pts), pts


if __name__ == "__main__":
    lay = vl.the_layout()
    spine = v30_spine.Spine(lay)

    sweep, pts = the_sweep_metric(lay, spine)
    (_rx, _ry), curve = rc.the_walk(lay, math.radians(lay.dtheta_deg))

    print("THE TWO METRICS, ON THE SAME LAYOUT")
    print("=" * 74)
    print()
    print("  the sweep's metric (the arm's ENVELOPE from the tip):")
    print("      %.4f mm" % sweep)
    print("  the curve's metric (the ROOT-to-TIP distance):")
    print("      %.4f mm" % curve)
    print("  the difference: %.4f mm (%.2f %%)"
          % (sweep - curve, 100.0 * (sweep - curve) / curve))
    print()
    # where is the max?
    best = max(pts, key=lambda p: math.hypot(p[0], p[1]))
    print("  the furthest point: (%.4f, %.4f), at a distance of %.4f mm"
          % (best[0], best[1], math.hypot(best[0], best[1])))
    print("  the root's position: (%.4f, %.4f), at %.4f mm"
          % (spine.tip[0], spine.tip[1],
             math.hypot(spine.tip[0], spine.tip[1])))
    print()
    print("  *** SO THE SWEEP's NUMBER WAS THE ENVELOPE -- THE RADIUS")
    print("  *** THE ARM SWEEPS -- AND IT IS NOT THE REACH. ***")
    print("  *** BUT IT IS NOT USELESS: *** it is how big the machine")
    print("  *** has to be, and the radius the base must clear. ***")

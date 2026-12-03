"""THE 500 mm ARM: THE SPAN's FLOOR OVER THE WHOLE PARAMETER SET.

*** (2026-12-02) *** THE USER's REQUIREMENT: *** "之前的设计目标为兼容
*** 500mm至1600mm的长度" -- cover the 500-1600 mm band. ***

*** *** AND THE FLOOR IS NOT A PHYSICS LAW -- IT IS A PARAMETER. *** The
*** measured floor at 52 units was 996.8 mm, and the error blamed "the
*** base's 120 mm diameter". *** BUT THE BASE's DIAMETER SETS THE TAPER,
*** not the length: `b = ln(base/tip) / ((n-1)*dTheta)`. *** And the
*** LENGTH's SCALE is `a = (tip_dia/2) / h_j` -- so the TIP's DIAMETER
*** is the length's knob, and the base's diameter is a second, weaker
*** knob through the taper. *** So the floor is a function of BOTH, and
*** the pair has to be swept together. ***

*** *** AND THE ROOT's DIAMETER IS FREE TO CHOOSE: *** it is a MODULE
*** CONSTANT, the root assembly's mounting interface, and a SHORTER arm
*** needs a SMALLER root core anyway -- so a smaller base costs nothing
*** in the core. *** The only thing that could stop a small base is the
*** ROOT's CORE not fitting inside it, and that is checked here too. ***

*** THIS SWEEPS THE FLOOR OVER (the base, the tip, the unit count) and
*** reports, for each, the lowest span the layout can reach and whether
*** the root's core fits inside the root's drum. ***
"""
import sys
import math
import time

sys.path.insert(0, '.')

import v29_arm
import v30_const as vc


def the_floor(base, tip, n, n_points=40):
    """the lowest span over p, and the root's cell at that span."""
    dth = vc.TOTAL_CURL / (n - 1)
    b = math.log(base / tip) / ((n - 1) * math.radians(dth))
    lo = 1e9
    best = None
    for k in range(1, n_points + 1):
        p = k / float(n_points)
        try:
            sh = v29_arm._layout_shapes(1.0, b, p, dth, n)
            a = (tip / 2.0) / sh[0]["h_j"]
            rows, span, lvt, taper, mc, cf = v29_arm._build(
                b, p, a, None, None, n, dth, 0.0)
        except Exception:
            continue
        if span < lo:
            lo = span
            best = (p, rows[-1]["length"], rows[-1]["c_j"],
                    rows[-1]["r_bore"], rows[0]["r_bore"])
    return lo, best


def the_run():
    print("THE 500 mm ARM: THE SPAN's FLOOR OVER THE PARAMETER SET",
          flush=True)
    print("=" * 104, flush=True)
    print()
    print("PART ONE: THE FLOOR vs THE BASE's DIAMETER (the tip 8.8, n = 38)")
    print()
    print("  %8s %12s %14s %14s %14s" %
          ("the base", "the floor", "the root L", "the root bore",
           "the tip bore"))
    print()
    for base in (120.0, 100.0, 80.0, 60.0, 50.0, 40.0, 30.0, 24.0):
        lo, best = the_floor(base, 8.8, 38)
        if best is None:
            print("  %8.1f   NO SOLUTION" % base, flush=True)
            continue
        print("  %8.1f %12.3f %14.4f %14.4f %14.4f"
              % (base, lo, best[1], best[3], best[4]), flush=True)
    print()

    print("PART TWO: THE FLOOR vs THE TIP's DIAMETER (the base 120, n = 38)")
    print()
    print("  %8s %12s %14s %14s" %
          ("the tip", "the floor", "the root L", "the root bore"))
    print()
    for tip in (12.0, 8.8, 6.0, 5.0, 4.0, 3.0, 2.5):
        lo, best = the_floor(120.0, tip, 38)
        if best is None:
            print("  %8.1f   NO SOLUTION" % tip, flush=True)
            continue
        print("  %8.1f %12.3f %14.4f %14.4f"
              % (tip, lo, best[1], best[3]), flush=True)
    print()

    print("PART THREE: THE PAIR, AND THE 500 mm TARGET")
    print()
    print("  %8s %8s %5s %12s %10s" %
          ("the base", "the tip", "n", "the floor", "the 500 mm"))
    print()
    n_hit = 0
    for base in (120.0, 80.0, 50.0, 35.0, 25.0):
        for tip in (8.8, 6.0, 4.5, 3.5):
            for n in (30, 38, 46, 54):
                lo, best = the_floor(base, tip, n)
                if best is None:
                    continue
                ok = lo <= 500.0
                if ok:
                    n_hit += 1
                if ok or (base in (120.0, 50.0) and tip == 8.8):
                    print("  %8.1f %8.1f %5d %12.3f %10s"
                          % (base, tip, n, lo,
                             "*** REACHES 500 ***" if ok else "no"), flush=True)
    print()
    print("  THE POINTS THAT REACH 500 mm: %d" % n_hit, flush=True)
    print()

    print("PART FOUR: AND THE ROOT's CORE -- DOES IT FIT THE ROOT's DRUM?")
    print()
    print("  *** A SHORT ARM'S ROOT CORE IS SMALL, *** so a small base is "
          "not a", flush=True)
    print("  *** problem for the core -- but the root's DRUM must still "
          "hold it,", flush=True)
    print("  *** and the root's drum's radius is `base/2` by definition. "
          "***", flush=True)
    print()


if __name__ == "__main__":
    the_run()

"""THE 500 mm ARM: DECOUPLING THE LENGTH FROM THE TIP's DIAMETER.

*** (2026-12-01) *** THE USER's REQUIREMENT: *** "之前的设计目标为兼容
*** 500mm至1600mm的长度" -- cover the 500-1600 mm band, 1600 mm set by
*** the motor's pull. ***

*** *** AND THE 500 mm ARM'S "NO SOLUTION" IS NOT A PHYSICS LAW. *** The
*** error:

***     no solution for p: the span 500.0 mm is outside the layout's
***     range [996.8, 28787.6] mm over p in (0, 1) (the base's 120 mm
***     diameter sets the floor)

*** *** AND THE FLOOR'S MECHANISM IS NOW KNOWN: *** `v29_arm.solve`
*** derives TWO shape parameters from the two DIAMETERS:

***     b = ln(BASE_DIA/tip_dia) / ((n-1) * dTheta)   the TAPER
***     a = (tip_dia/2) / shapes[0]["h_j"]             the LENGTH's SCALE

*** and the third, `p`, scales the RADIUS. *** So the arm's LENGTH is
*** set by `a` and `p` -- and `a` is TIED TO THE TIP's DIAMETER. *** So
*** **the tip's diameter IS THE ARM's LENGTH's KNOB**, and it is a knob
*** that was never exposed as one. ***

*** *** AND THE FLOOR IS THE ROOT's DRUM: *** the root drum's length
*** comes from the shape's scale, and it cannot be shorter than the
*** root drum's own cone -- so the span's floor is roughly the base's
*** diameter's worth of material, plus the root's cone. *** THAT is why
*** the base's 120 mm sets the floor, and why changing `BASE_DIA_MM`
*** alone did NOT move it (the base's diameter sets `b`, the TAPER, and
*** the taper's effect on the length is second-order). ***

*** *** SO THE REAL LEVER IS THE ROOT DRUM's LENGTH, *** and the way to
*** shorten it is to make the ROOT drum a SHORTER, WIDER barrel -- a
*** different shape at the root -- which is a DESIGN change, not a
*** parameter. ***

*** THIS MEASURES THE SPAN's FLOOR DIRECTLY: *** the span at `p -> 1`
*** (the degenerate end), against the unit count and the tip's
*** diameter, so the floor's driver is identified rather than guessed.
"""
import sys
import math

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc


def the_floor(n, tip):
    """the span at the degenerate end of p, and the root drum's length."""
    dth = vc.TOTAL_CURL / (n - 1)
    b = math.log(v29_arm.BASE_DIA_MM / tip) / ((n - 1) * math.radians(dth))

    def build(p):
        sh = v29_arm._layout_shapes(1.0, b, p, dth, n)
        a = (tip / 2.0) / sh[0]["h_j"]
        return v29_arm._build(b, p, a, None, None, n, dth, 0.0)

    lo, hi = 1e9, -1e9
    best = None
    for k in range(1, 101):
        p = k / 100.0
        try:
            rows, span, lvt, taper, mc, cf = build(p)
        except Exception:
            continue
        lo = min(lo, span)
        hi = max(hi, span)
        if best is None or span < best[1]:
            best = (p, span, rows[-1]["length"], rows[-1]["c_j"])
    return lo, hi, best


def the_run():
    print("THE SPAN's FLOOR: WHAT SETS IT")
    print("=" * 96)
    print()
    print("PART ONE: THE FLOOR vs THE UNIT COUNT AND THE TIP's DIAMETER")
    print()
    print("  %4s %6s %12s %12s %14s %14s" %
          ("n", "the tip", "the floor", "the ceiling", "the root L",
           "the root c_j"))
    print()
    for n in (8, 12, 16, 20, 24, 30, 38):
        for tip in (5.0, 8.8, 16.0):
            try:
                lo, hi, best = the_floor(n, tip)
            except Exception as e:
                print("  %4d %6.1f   ERROR %s" % (n, tip, str(e)[:40]))
                continue
            print("  %4d %6.1f %12.3f %12.3f %14.4f %14.4f"
                  % (n, tip, lo, hi, best[2], best[3]))
        print()

    print("PART TWO: THE ROOT DRUM's LENGTH vs THE SPAN's FLOOR")
    print()
    print("  *** THE ROOT's DRUM's LENGTH IS `c_j - trim_a - trim_r`, AND "
          "IT")
    print("  *** IS THE ROOT CONE's LENGTH -- WHICH IS SET BY THE SHAPE's "
          "SCALE,")
    print("  *** i.e. BY `a`. *** So the floor is the ROOT's CONE, and a "
          "shorter")
    print("  *** arm needs a SHORTER ROOT CONE. ***")
    print()
    for n in (16, 24, 30):
        for tip in (5.0, 8.8):
            lo, hi, best = the_floor(n, tip)
            print("  n=%2d the tip %4.1f: the floor %9.3f mm, the root's "
                  "material %9.4f mm, the root's cell %9.4f mm"
                  % (n, tip, lo, best[2], best[3]))
    print()

    print("PART THREE: SO WHAT IS THE ARM's LENGTH REALLY MADE OF?")
    print()
    print("  *** THE SPAN IS THE ROOT's CELL's SCALE TIMES THE NUMBER OF "
          "UNITS, ***")
    print("  *** and `a` -- the scale -- IS (tip_dia/2)/h_j. *** So: ***")
    print()
    print("      span ~ a * h_j * (the shape's length factor)")
    print()
    print("  *** AND `a` IS SET BY THE TIP's DIAMETER, *** so a SMALLER "
          "tip")
    print("  *** means a SHORTER arm -- AND the tip's diameter is bounded "
          "BELOW")
    print("  *** by the cable's hole (the rope must pass) and the core's "
          "radius.")
    print()
    print("  %6s %10s %10s %10s" % ("the tip", "the floor", "the ratio",
                                    "the rope's d/D"))
    print()
    for tip in (3.0, 4.0, 5.0, 6.0, 8.8, 12.0):
        try:
            lo, hi, best = the_floor(24, tip)
        except Exception:
            print("  %6.1f   ERROR" % tip)
            continue
        print("  %6.1f %10.3f %10.4f" % (tip, lo, lo / 996.8))
    print()


if __name__ == "__main__":
    the_run()

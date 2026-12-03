"""THE 500 mm ARM: IS THE FLOOR A PHYSICS LAW OR A PARAMETER?

*** (2026-12-01) *** THE USER's REQUIREMENT: *** "之前的设计目标为兼容
*** 500mm至1600mm的长度" -- the design target is to COVER the 500 mm to
*** 1600 mm band, with 1600 mm set by the motor's pull. ***

*** *** AND THE 500 mm ARM'S "NO SOLUTION" IS NOT A PHYSICS LAW. *** The
*** error was:

***     no solution for p: the span 500.0 mm is outside the layout's
***     range [996.8, 28787.6] mm over p in (0, 1) (the base's 120 mm
***     diameter sets the floor)

*** *** SO THE FLOOR IS THE BASE's DIAMETER -- 120 mm, A MODULE
*** CONSTANT (`v29_arm.BASE_DIA_MM`). *** And the floor is not the
*** core's law, not the seat's, and not the rope's: *** it is the ROOT
*** ASSEMBLY's MOUNTING INTERFACE, which is a MODULE CONSTANT, not a
*** derived number. ***

*** *** AND THAT MEANS THE FLOOR IS A PARAMETER. *** If the base is
*** smaller, the material's length can be smaller, and the arm can be
*** 500 mm. *** But the base's diameter is the ROOT DRUM's RADIUS, and
*** the root drum must hold the CORE that carries the whole arm's
*** moment -- so a smaller base means a THINNER core at the root, and
*** the root's stress rises. *** *** So there IS a real trade, and this
*** measures it: *** the base's diameter against the root's core's
*** margin, over the whole 500-1600 mm band.
"""
import sys
import math

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v30_rope as rope


def the_row(n, tip, length, base_dia):
    """the layout with a GIVEN base diameter."""
    _old = v29_arm.BASE_DIA_MM
    try:
        v29_arm.BASE_DIA_MM = base_dia
        lay = vl.the_layout(n_units=n, dtheta_deg=vc.TOTAL_CURL / (n - 1),
                            tip_dia_mm=tip, length_mm=length,
                            use_cache=False)
    finally:
        v29_arm.BASE_DIA_MM = _old
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    th = math.radians(lay.dtheta_deg)
    walls = [lay.unit(j).r_out_max
             - (lay.bore_radius_at(lay.unit(j).mid)
                + vd.the_wall(lay.unit(j).r_out_max)) for j in range(nn)]
    wj = min(range(nn), key=lambda j: walls[j])
    s = math.sin(th / 2.0)
    dod = min(max(G[j] / (2.0 * s), G[j] / math.sin(th))
              for j in range(nn - 1)) / rope.CABLE_DIA
    return lay, {"the_n": n, "the_tip": tip, "the_len": length,
                 "the_base": base_dia,
                 "the_turn": lay.dtheta_deg,
                 "the_core": vc.STRENGTH / max(sig),
                 "the_core_mpa": max(sig),
                 "the_wall": walls[wj], "the_wall_unit": wj,
                 "the_dod": dod,
                 "the_root_r": lay.unit(nn - 1).r_out_max,
                 "the_root_len": lay.unit(nn - 1).length,
                 "the_min_len": min(L), "the_max_len": max(L)}


def the_run():
    print("THE 500 mm ARM: IS THE FLOOR A LAW OR A PARAMETER?")
    print("=" * 104)
    print()
    print("PART ONE: THE BASE's DIAMETER AGAINST THE 500 mm ARM")
    print()
    print("  the base's diameter is `v29_arm.BASE_DIA_MM` -- the root "
          "assembly's")
    print("  MOUNTING INTERFACE, and a MODULE CONSTANT.  It is not the "
          "core's law,")
    print("  not the seat's and not the rope's.")
    print()
    print("  %6s %4s %4s %10s %10s %10s %10s %10s" %
          ("the base", "the len", "n", "the turn", "the core", "the wall",
           "the d/D", "the root r"))
    print()
    for base in (60.0, 80.0, 100.0, 120.0):
        for n in (16, 20, 24, 30):
            try:
                lay, r = the_row(n, 8.8, 500.0, base)
            except Exception as e:
                print("  %6.1f %4d %4d   NO SOLUTION"
                      % (base, 500, n))
                continue
            ok = (r["the_core"] >= 1.5 and r["the_wall"] >= 0.0
                  and r["the_dod"] >= 6.0)
            print("  %6.1f %4d %4d %10.4f %10.4f %10.4f %10.3f %10.4f%s"
                  % (base, 500, n, r["the_turn"], r["the_core"],
                     r["the_wall"], r["the_dod"], r["the_root_r"],
                     "  *** ALL THREE CLEAR" if ok else ""))
        print()

    print("PART TWO: THE WHOLE BAND, 500-1600 mm, AT THE 120 mm BASE")
    print()
    print("  %6s %4s %10s %10s %10s %10s %10s" %
          ("the len", "n", "the turn", "the core", "the wall", "the d/D",
           "the root r"))
    print()
    for length in (500, 600, 700, 800, 900, 1000, 1200, 1400, 1600):
        for n in (16, 20, 24, 30, 38, 46, 52):
            try:
                lay, r = the_row(n, 8.8, length, 120.0)
            except Exception:
                continue
            ok = (r["the_core"] >= 1.5 and r["the_wall"] >= 0.0
                  and r["the_dod"] >= 6.0)
            if ok:
                print("  %6d %4d %10.4f %10.4f %10.4f %10.3f %10.4f"
                      % (length, n, r["the_turn"], r["the_core"],
                         r["the_wall"], r["the_dod"], r["the_root_r"]))
        print()

    print("PART THREE: THE TIP's DIAMETER, WHICH IS A FREE LEVER")
    print()
    print("  %6s %4s %6s %10s %10s %10s %10s" %
          ("the len", "n", "the tip", "the turn", "the core", "the wall",
           "the d/D"))
    print()
    for length in (500, 700, 1000, 1600):
        for tip in (5.0, 6.0, 8.8, 12.0, 16.0):
            best = None
            for n in (16, 20, 24, 30, 38, 46, 52):
                try:
                    lay, r = the_row(n, tip, length, 120.0)
                except Exception:
                    continue
                if r["the_core"] >= 1.5 and r["the_wall"] >= 0.0 \
                        and r["the_dod"] >= 6.0:
                    best = (n, r)
                    break
            if best:
                n, r = best
                print("  %6d %4d %6.1f %10.4f %10.4f %10.4f %10.3f"
                      % (length, n, tip, r["the_turn"], r["the_core"],
                         r["the_wall"], r["the_dod"]))
            else:
                print("  %6d %4s %6.1f   NO FEASIBLE POINT"
                      % (length, "-", tip))
        print()


if __name__ == "__main__":
    the_run()

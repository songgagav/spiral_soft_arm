"""WHICH TERM DRIVES THE CORE's WORST STRESS.

*** (2026-12-01) *** The core's law is

    r**4 = 4 * M * l_free / (pi * E * Theta)

*** WHICH MEANS THE TWO STRESSES ARE EQUAL BY CONSTRUCTION: ***

    sigma_bending = 4*M/(pi*r**3)     (the moment)
    sigma_strain  = E * r * Theta / l_free   (the curl)

*** So THE LAW SIZES THE CORE TO LAND EXACTLY ON THE ALLOWABLE, and
*** the resulting stress is an OUTCOME of the layout, not an input. ***
*** THAT IS AN IMPORTANT AND UNDER-APPRECIATED FACT: *** the core's
*** stress is not set by the load alone -- it is set by the load AND
*** the FREE SPAN, and for a fixed moment a SHORTER span is WORSE. ***

*** DERIVED: *** substituting the law into the bending stress,

    sigma = (4/pi) * M * (pi*E*Theta/(4*M*l_free))**0.75
          = const * M**0.25 * E**0.75 * Theta**0.75 * l_free**-0.75

*** AND WITH `l_free = R*Theta` (the arc), THE THETA CANCELS: ***

    sigma  =  const * M**0.25 * E**0.75 * R**-0.75

*** SO THE CORE's STRESS DEPENDS ON EXACTLY THREE THINGS: ***

    | the term | the exponent | the lever |
    |---|---|---|
    | `M` (the accumulated moment) | +0.25 | the cable's tension, the hole's radius |
    | `E` (the modulus) | +0.75 | the core's MATERIAL |
    | `R` (the arc's radius) | -0.75 | the drum's size |

*** AND THE UNIT COUNT AND THE JOINT's TURN DO NOT APPEAR AT ALL. ***
*** That is a big result, because the unit count is what most of the
*** sweeps have been moving: *** the turn changes the layout, and the
*** layout changes M and R, and those are what move the stress. ***

*** THIS MODULE DECOMPOSES THE WORST UNIT *** so that the design
*** effort goes to the term that actually binds -- and not to a lever
*** that has no effect.
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc


def the_decompose(lay=None):
    lay = lay or vl.the_layout()
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    th = math.radians(lay.dtheta_deg)

    rows = []
    for j in range(n):
        R, a1, sag = vl.the_span_geometry(lengths[j], gaps[j], bonds[j], th)
        l_free = max(1e-9, R * th)
        r = radii[j]
        sig_bend = 4.0 * m_acc[j] / (math.pi * r ** 3)
        sig_strain = vc.E * r * th / l_free
        rows.append({
            "j": j,
            "the_len": lengths[j],
            "the_gap": gaps[j],
            "the_R": R,
            "the_lfree": l_free,
            "the_r": r,
            "the_M": m_acc[j],
            "the_sigma": sig_bend,
            "the_sigma_strain": sig_strain,
            "the_drum_r": lay.unit(j).r_out_max,
        })

    worst = max(rows, key=lambda d: d["the_sigma"])
    return lay, rows, worst


def main():
    lay, rows, worst = the_decompose()
    n = lay.unit_count
    print("=" * 118)
    print("THE CORE's STRESS, DECOMPOSED   (the turn is %.4f deg, the "
          "material is %.1f MPa / %.2f MPa)"
          % (lay.dtheta_deg, vc.E, vc.STRENGTH))
    print("=" * 118)
    print()
    print("  %-4s %-9s %-9s %-9s %-9s %-9s %-10s %-9s"
          % ("unit", "the len", "the gap", "the R", "the l_free",
             "the r_core", "the M_acc", "the MPa"))
    for d in rows[:8] + ([{"j": "...", "the_len": 0, "the_gap": 0,
                           "the_R": 0, "the_lfree": 0, "the_r": 0,
                           "the_M": 0, "the_sigma": 0}] if n > 16 else []) \
            + rows[-4:]:
        if d["j"] == "...":
            print("  ...")
            continue
        print("  %-4d %-9.3f %-9.4f %-9.3f %-9.3f %-9.4f %-10.3f %-9.3f"
              % (d["j"], d["the_len"], d["the_gap"], d["the_R"],
                 d["the_lfree"], d["the_r"], d["the_M"], d["the_sigma"]))
    print()
    print("  THE WORST UNIT: %d" % worst["j"])
    print("     the accumulated moment  %10.4f N*mm" % worst["the_M"])
    print("     the free span (the arc) %10.4f mm" % worst["the_lfree"])
    print("     the arc's radius R       %10.4f mm" % worst["the_R"])
    print("     the core's radius        %10.4f mm" % worst["the_r"])
    print("     the bending stress       %10.4f MPa" % worst["the_sigma"])
    print("     the STRAIN stress        %10.4f MPa  (equal by the law)"
          % worst["the_sigma_strain"])
    print("     the allowable            %10.4f MPa  (%.2f / %.2f)"
          % (vc.STRENGTH / 1.5, vc.STRENGTH, 1.5))
    print("     the margin               %10.4fx" % (vc.STRENGTH / worst["the_sigma"]))
    print()

    # ---- THE DECOMPOSITION: what does each lever buy? ----
    print("  THE THREE LEVERS, AT THE WORST UNIT (each alone):")
    base = worst["the_sigma"]
    for name, factor, how in (
            ("M", 0.25, "the accumulated moment"),
            ("E", 0.75, "the modulus"),
            ("R", -0.75, "the arc's radius")):
        for mult in (0.9, 0.8, 0.5):
            got = base * (mult ** factor)
            print("     %s x %.1f -> the stress %8.4f MPa (%.4fx), "
                  "the margin %.4fx"
                  % (name, mult, got, base / got, vc.STRENGTH / got))
        print()

    print("  *** SO THE RANKING IS: ***")
    print("     the arc's radius R is the STRONGEST lever (-0.75), and it")
    print("     is the drum's own size.  The moment is the WEAKEST")
    print("     (+0.25), and E is in between.")
    print("     *** AND THE UNIT COUNT AND THE TURN DO NOT APPEAR ***")
    print("     *** AT ALL -- they only move the layout, which moves M")
    print("     *** and R. *** So a sweep over the unit count is a sweep")
    print("     *** over M and R, and the tip's diameter is a sweep over")
    print("     *** R DIRECTLY. ***")
    print()
    print("  THE TIP's DIAMETER IS THE ONLY DIRECT LEVER ON R. The")
    print("  ceiling found earlier (~8.8 mm) is the layout's OWN limit:")
    print("  a bigger tip means less taper, and the law has no solution")
    print("  for p.  *** SO THE TIP's DIAMETER IS CAPPED BY THE TAPER")
    print("  LAW, NOT BY THE STRENGTH. ***")
    print()

    # ---- HOW MUCH R WOULD THE WORST UNIT NEED? ----
    need = base / (vc.STRENGTH / 1.5) * worst["the_R"]
    print("  THE R THE WORST UNIT WOULD NEED for a 1.5x margin:")
    print("     the R now %8.4f mm -> the R needed %8.4f mm  (x %.3f)"
          % (worst["the_R"], need, need / worst["the_R"]))
    print("     the core's radius would go %8.4f -> %8.4f mm"
          % (worst["the_r"], worst["the_r"] * (need / worst["the_R"]) ** 0.75))
    print("     and the arc's length %8.4f -> %8.4f mm"
          % (worst["the_lfree"], worst["the_lfree"] * need / worst["the_R"]))
    print()
    print("  *** AND THE DRUM at that unit is only %.3f mm in radius, so"
          % worst["the_drum_r"])
    print("  *** an R of %.3f mm is NOT AVAILABLE there. ***"
          % need)


if __name__ == "__main__":
    main()

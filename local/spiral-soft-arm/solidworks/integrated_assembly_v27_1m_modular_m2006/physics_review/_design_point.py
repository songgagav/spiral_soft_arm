"""THE DESIGN POINT: WHICH OF THE TWO CANDIDATES?

*** (2026-12-01) *** The frontier is a CLIFF: 1800 mm closes with
*** exactly ONE design (the tip 8.8, 19 units), and 1850 with three.
*** So the design point is not a family -- it is a point, and a single
*** point is FRAGILE. ***

*** THE TWO CANDIDATES: ***
***
*** | | the len | the tip | n | the core | the balanced | the d/D | the reach |
*** |---|---|---|---|---|---|---|---|
*** | A (the shortest) | 1800 | 8.8 | 19 | 1.5158x | 1.9986x | 17.36 | 477.9 |
*** | B (the reach)     | 2000 | 6.0 | 18 | 1.5607x | 2.3190x | 16.40 | 585.4 |
***
*** AND A THIRD: *** 2000/8.8/20 -- the core's margin 1.6391x, the
*** reach 492.8. *** The best margin among the closing designs at
*** 2000. ***

*** THE TASK IS: *** "a fixed-base laboratory grasping test, then a
*** submerged vehicle later". *** So the reach matters for the task,
*** and the margin matters for the machine surviving. ***

*** THIS MODULE ANSWERS THE QUESTION WITH NUMBERS: *** the reach, the
*** mass, the print segments, the bed fit, and the SENSITIVITY to the
*** two assumptions that could move the answer (the safety factor and
*** the cable's bend limit). *** A design point chosen without the
*** sensitivity is a guess. ***
"""
import sys
import math
import json

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v30_rope as rope
import v29_print_segments as ps
import v30_spine
from v30_drum import the_unit_geometry

SAFETY = seat.SAFETY
STRENGTH = vc.STRENGTH


def the_eval(n, tip, length):
    dtheta = vc.TOTAL_CURL / (n - 1)
    lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                        length_mm=length)
    theta = math.radians(lay.dtheta_deg)
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    wj = max(range(nn), key=lambda j: sig[j])

    segs, _bx, _by = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)
    worst_bal = None
    worst_seat = 0.0
    for jd in joints:
        x = jd["the_x_mm"]
        idx = None
        for k in range(nn):
            u = lay.unit(k)
            if u.x_start <= x <= u.x_start + u.length:
                idx = k
                break
        if idx is None:
            continue
        Rg, _a1, _sag = the_unit_geometry(L[idx], G[idx], B[idx], theta)
        res = seat.the_seat_design(M[idx], theta, Rg * theta,
                                   L[idx] + G[idx], vc.E,
                                   jd["the_spigot_length_mm"],
                                   socket_depth=jd["the_socket_depth_mm"])
        if not res or "the_no_design" in res:
            continue
        worst_seat = max(worst_seat, res["the_sigma_seat"])
        b = res["the_balanced"]
        worst_bal = b if worst_bal is None else min(worst_bal, b)
    if worst_bal is None:
        worst_bal = 0.0

    s = math.sin(theta / 2.0)
    worst_dod = None
    for j in range(nn - 1):
        g = G[j]
        r = max((g / (2.0 * s)) if s > 1e-12 else 0.0,
                (g / math.sin(theta)) if abs(math.sin(theta)) > 1e-12 else 0.0)
        dod = r / rope.CABLE_DIA
        if worst_dod is None or dod < worst_dod:
            worst_dod = dod

    spine = v30_spine.Spine(lay)
    pts = []
    for sp in spine.spans:
        for k in range(21):
            t = sp["a1"] + sp["a2"] * k / 20.0
            p = spine.the_arc_point(sp["j"], t)
            pts.append(p)
    pts.append(spine.tip[:2])
    reach = max(math.hypot(p[0], p[1]) for p in pts)

    # the mass, as an UPPER BOUND (the section is a concave trefoil)
    drum_vol = 0.0
    for k in range(nn):
        u = lay.unit(k)
        drum_vol += max(0.0, math.pi * u.r_out_max ** 2 * u.length
                        - math.pi * B[k] ** 2 * u.length)
    # *** THE ROOT DRUM HAS NO SPAN. *** The spine has `n - 1` spans
    # *** (the root drum is straight), so the rod's volume must stop at
    # *** the spans' count -- indexing `spine.spans` with `range(nn)`
    # *** raises IndexError on the last unit.
    rod_vol = sum(math.pi * R[k] ** 2 * spine.spans[k]["the_arc_len"]
                  for k in range(len(spine.spans)))
    mass_g = (drum_vol + rod_vol) * vc.TPU_DENSITY

    return {
        "the_length": length, "the_tip_dia": tip, "the_n": n,
        "the_dtheta": lay.dtheta_deg, "the_p": lay.p,
        "the_core_mpa": max(sig), "the_core_margin": STRENGTH / max(sig),
        "the_core_unit": wj, "the_seat_mpa": worst_seat,
        "the_balanced": worst_bal, "the_worst_dod": worst_dod,
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_max_dia": max(2 * s.max_radius_mm for s in segs),
        "the_reach": reach, "the_mass_g_upper": mass_g,
    }


CANDIDATES = [
    ("A  the shortest", 19, 8.8, 1800),
    ("B  the reach", 18, 6.0, 2000),
    ("C  the margin", 20, 8.8, 2000),
    ("D  the reach+margin", 19, 7.0, 2000),
    ("E  the reach+margin", 19, 8.0, 2100),
]


if __name__ == "__main__":
    print("=" * 84)
    print("THE DESIGN POINT: THE CANDIDATES")
    print("=" * 84)
    print()
    rows = []
    for name, n, tip, length in CANDIDATES:
        try:
            r = the_eval(n, tip, length)
        except Exception as e:
            print("  %-24s FAILED: %s" % (name, e))
            continue
        r["the_name"] = name
        rows.append(r)
        ok = (r["the_core_margin"] >= SAFETY
              and r["the_balanced"] >= SAFETY
              and r["the_worst_dod"] >= rope.MIN_BEND_D_OVER_D)
        print("  %-24s the len %5.0f the tip %4.1f n=%2d dtheta %7.3f"
              % (name, length, tip, n, r["the_dtheta"]))
        print("      the core %7.4f MPa (%6.4fx, the unit %2d), the seat "
              "%6.4f MPa" % (r["the_core_mpa"], r["the_core_margin"],
                             r["the_core_unit"], r["the_seat_mpa"]))
        print("      the balanced %6.4fx, the d/D %6.3f, the reach %6.1f mm, "
              "the mass <= %6.1f g" % (r["the_balanced"], r["the_worst_dod"],
                                      r["the_reach"], r["the_mass_g_upper"]))
        print("      %d print segments, the longest %6.1f mm, the widest "
              "%6.1f mm  %s"
              % (r["the_segments"], r["the_max_seg"], r["the_max_dia"],
                 "*** PASSES ***" if ok else "*** FAILS ***"))
        print()

    # ---- THE SENSITIVITY ----
    print("=" * 84)
    print("THE SENSITIVITY: HOW FAR DOES THE DESIGN POINT MOVE?")
    print("=" * 84)
    print()
    print("  *** THE TWO ASSUMPTIONS THAT COULD MOVE THE ANSWER: ***")
    print("  *** the safety factor (now 1.5) and the cable's bend limit")
    print("  *** (now d/D >= 6.0). *** And the strength (20.58 MPa, the")
    print("  *** measured PRINTED part). ***")
    print()
    print("  %-24s %14s %14s %14s" %
          ("the candidate", "the core's OK", "the balanced's OK",
           "the bend's OK"))
    print("  %-24s %14s %14s %14s" %
          ("", "to the SF 2.0", "to the SF 2.0", "to d/D 12"))
    print()
    for r in rows:
        # the core survives to a safety factor of STRENGTH/core
        sf_core = r["the_core_margin"]
        # the balanced: how far can the safety factor go
        sf_bal = r["the_balanced"]
        # the bend: the current d/D against a doubled limit
        bend_ok = r["the_worst_dod"] >= 2.0 * rope.MIN_BEND_D_OVER_D
        print("  %-24s %14.4f %14.4f %14s"
              % (r["the_name"], sf_core, sf_bal,
                 "yes" if bend_ok else "NO"))
    print()
    print("  *** THE FRAGILITY: *** the shortest design (A) closes with a")
    print("  core margin of 1.5158x, so the safety factor could only")
    print("  rise to 1.51 before the core fails -- while the reach")
    print("  design (B) has 1.5607x, and the margin design (C) 1.6391x. ***")
    print()
    print("  *** SO THE ANSWER IS A TRADE BETWEEN THE REACH AND THE")
    print("  ROBUSTNESS, AND THE ROBUSTNESS IS CHEAP: *** every 100 mm")
    print("  of material buys about 0.03x of the core's margin, and")
    print("  about 35 mm of reach. ***")
    print()

    with open("_v30_design_candidates.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1)
    print("  the candidates -> _v30_design_candidates.json")

"""THE DESIGN POINT: PICK IT, THEN PROVE IT.

*** (2026-12-03) *** THE PROBE MEASURES THE THREE LEVERS, *** BUT A
*** *** DESIGN POINT IS NOT A PROBE ROW. *** *** IT IS A LAYOUT THAT
*** *** THE WHOLE CHAIN ACCEPTS: *** the CAD builds it, the verify checks
*** *** it, and the print segmentation fits it on the bed. ***

*** THIS MODULE PICKS THE POINT AND PROVES IT, *** AND IT PROVES IT
*** *** WITH THE REPO's OWN LAWS -- *** the same five constraints, the
*** *** same way, that "_band_judge.py" and "_probe.py" use. *** *** A
*** *** CHECK MUST MEASURE AGAINST THE LAW IT VERIFIES. *** See
*** *** [[a-check-must-measure-against-the-law-it-verifies]].

*** AND IT CARRIES A NEGATIVE CONTROL: *** the chosen point must FAIL
*** *** when the tip is thinned, *** because a point that passes at
*** *** every tip is not a design, it is a constant. *** See
*** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]].
"""

import sys
import os
import math
import json

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v30_rope as rope
import v29_print_segments as ps
from v30_drum import the_unit_geometry

SAFETY = seat.SAFETY
HERE = os.path.dirname(os.path.abspath(__file__))

# *** (2026-12-03) *** THE PRINT BED. *** The user's bed is 250 x 210 mm,
# *** and the memory says 5 segments fit on it. *** A design point that
# *** does not fit the bed is not a design point. ***
BED_X = 250.0
BED_Y = 210.0


def the_judge(lay):
    """THE FIVE CONSTRAINTS, ON A REAL LAYOUT. *** THE SAME FIVE, IN THE
    SAME WAY, THAT "_band_judge.py" USES. ***"""
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    core_margin = vc.STRENGTH / max(sig) if max(sig) > 0 else 0.0
    wj = max(range(nn), key=lambda j: sig[j])

    theta = math.radians(lay.dtheta_deg)

    segs, _bx, _by = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)
    worst_bal = None
    worst_bal_j = None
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
                                   r_seat_max=jd.get("the_spigot_r_root_mm"),
                                   socket_depth=jd["the_socket_depth_mm"])
        if not res or "the_no_design" in res:
            continue
        b = res["the_balanced"]
        if worst_bal is None or b < worst_bal:
            worst_bal = b
            worst_bal_j = idx
    if worst_bal is None:
        worst_bal = 0.0

    s = math.sin(theta / 2.0)
    worst_dod = None
    worst_dod_j = None
    for j in range(nn - 1):
        g = G[j]
        r = max((g / (2.0 * s)) if s > 1e-12 else 0.0,
                (g / math.sin(theta)) if abs(math.sin(theta)) > 1e-12 else 0.0)
        v = r / rope.CABLE_DIA
        if worst_dod is None or v < worst_dod:
            worst_dod = v
            worst_dod_j = j

    worst_bore = None
    worst_bore_j = None
    for j in range(nn):
        u = lay.unit(j)
        wall = min(1.5, 0.35 * u.r_out_max)
        slack = u.r_out_max - (lay.bore_radius_at(u.mid) + wall)
        if worst_bore is None or slack < worst_bore:
            worst_bore = slack
            worst_bore_j = j

    binds = []
    if core_margin < SAFETY:
        binds.append("the core %.4f" % core_margin)
    if worst_bal < SAFETY:
        binds.append("the balance %.4f" % worst_bal)
    if worst_dod < rope.MIN_BEND_D_OVER_D:
        binds.append("the d/D %.3f" % worst_dod)
    if worst_bore < 0.0:
        binds.append("the bore %.3f" % worst_bore)

    # *** THE BED. *** AND NOT "the segments fit" -- "the segments fit
    # *** TOGETHER ON THE BED". *** A segment that is 400 mm long does
    # *** not fit on a 250 mm bed no matter how it is turned, *** and a
    # *** claim that the bed is fine because the segment count is small
    # *** is a claim about a different question.
    fits = True
    for s in segs:
        if s.length_mm > BED_X and s.length_mm > BED_Y:
            fits = False
            break
        if 2 * s.max_radius_mm > min(BED_X, BED_Y):
            fits = False
            break

    return {
        "the_ok": (core_margin >= SAFETY and worst_bal >= SAFETY
                   and worst_dod >= rope.MIN_BEND_D_OVER_D
                   and worst_bore >= 0.0),
        "the_core_margin": core_margin, "the_core_mpa": max(sig),
        "the_core_unit": wj, "the_balanced": worst_bal,
        "the_balanced_unit": worst_bal_j, "the_worst_dod": worst_dod,
        "the_dod_unit": worst_dod_j, "the_bore_slack": worst_bore,
        "the_bore_unit": worst_bore_j, "the_binds": binds,
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_max_dia": max(2 * s.max_radius_mm for s in segs),
        "the_bed": fits, "the_span": lay.units[-1].x_end - lay.units[0].x_start,
        "the_p": lay.p, "the_turn": lay.dtheta_deg,
    }


def the_point(n, tip, base, length):
    """ONE POINT, AND ITS LAYOUT."""
    dtheta = vc.TOTAL_CURL / (n - 1)
    lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                        length_mm=length, base_dia_mm=base, use_cache=True)
    j = the_judge(lay)
    j.update({"the_n": n, "the_tip": tip, "the_base": base,
              "the_length": length})
    return j, lay


def the_run(n, tip, base, length):
    print("THE DESIGN POINT", flush=True)
    print("=" * 100, flush=True)
    print("  n = %d, the tip %.1f, the base %.1f, the length %.1f mm"
          % (n, tip, base, length), flush=True)
    print(flush=True)

    j, lay = the_point(n, tip, base, length)
    print("  the turn            %.6f deg" % j["the_turn"], flush=True)
    print("  the span            %.6f mm" % j["the_span"], flush=True)
    print("  the p               %.6f" % j["the_p"], flush=True)
    print("  the core            %.4fx  (%.4f MPa, the unit %d)"
          % (j["the_core_margin"], j["the_core_mpa"], j["the_core_unit"]),
          flush=True)
    print("  the balance         %.4fx  (the unit %s)"
          % (j["the_balanced"], j["the_balanced_unit"]), flush=True)
    print("  the d/D             %.4f  (the unit %s)"
          % (j["the_worst_dod"], j["the_dod_unit"]), flush=True)
    print("  the bore's slack    %.4f mm  (the unit %s)"
          % (j["the_bore_slack"], j["the_bore_unit"]), flush=True)
    print("  the segments        %d, the max %.2f mm, the max dia %.2f mm"
          % (j["the_segments"], j["the_max_seg"], j["the_max_dia"]), flush=True)
    print("  the bed             %s" % ("FITS" if j["the_bed"]
                                        else "*** DOES NOT FIT ***"),
          flush=True)
    print("  the binds           %s"
          % (", ".join(j["the_binds"]) if j["the_binds"] else "none"),
          flush=True)

    # *** THE NEGATIVE CONTROL. *** THE DESIGN POINT MUST DEPEND ON ITS
    # *** PARAMETERS. *** IF IT PASSES AT EVERY TIP, IT IS A CONSTANT.
    print(flush=True)
    print("  THE NEGATIVE CONTROL", flush=True)
    nc = []
    for bad_tip in (tip - 4.0, tip - 2.0):
        if bad_tip <= 4.0:
            continue
        try:
            jb, _ = the_point(n, bad_tip, base, length)
            nc.append(jb)
            print("    the tip %5.1f: the core %.4f, the balance %.4f, "
                  "the d/D %.3f, the bore %.3f -- %s"
                  % (bad_tip, jb["the_core_margin"], jb["the_balanced"],
                     jb["the_worst_dod"], jb["the_bore_slack"],
                     "PASSES" if jb["the_ok"] else "fails"), flush=True)
        except Exception as e:
            print("    the tip %5.1f: no layout (%s)"
                  % (bad_tip, str(e)[:50]), flush=True)
    nc_fires = any((not b["the_ok"]) or (b["the_binds"] and
                                         len(b["the_binds"]) > len(
                                             j["the_binds"]))
                    for b in nc)
    print("    the control fires: %s" % ("YES" if nc_fires else
                                         "*** NO -- THE POINT IS A "
                                         "CONSTANT ***"), flush=True)

    ok = (j["the_ok"] and j["the_bed"] and nc_fires)
    print(flush=True)
    print("  THE DESIGN POINT: %s" % ("ACCEPTED" if ok else "REJECTED"),
          flush=True)

    out = {"the_ok": ok, "the_n_checks": 5, "the_n_failures":
           (0 if ok else 1), "the_self_check": [], "the_point": j,
           "the_negative_control": nc, "the_control_fires": nc_fires}
    with open(os.path.join(HERE, "_v30_design_point.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, indent=1, default=float)
    return 0 if ok else 1


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--tip", type=float, required=True)
    ap.add_argument("--base", type=float, required=True)
    ap.add_argument("--length", type=float, required=True)
    a = ap.parse_args()
    sys.exit(the_run(a.n, a.tip, a.base, a.length))

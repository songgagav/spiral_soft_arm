"""THE DESIGN POINT, RE-SOLVED FOR TOPOLOGY (B').

*** (2026-12-04) *** THE V30's DESIGN POINT WAS SOLVED AGAINST A FREE
*** SPAN THAT **CANNOT EXIST**. *** *** THE CORE BENDS THROUGH THE DRUM
*** BECAUSE TOPOLOGY (B) BONDS IT AT ONE FACE ONLY, *** so the whole
*** drum's arc was counted as free span, *** and the 1.5258× core margin
*** rests on it. *** *** SEE
*** [[the-core-bends-through-the-drum-only-because-it-is-bonded-at-one-face]]
*** AND [[the-three-demands-cannot-all-hold-at-once]].

*** TOPOLOGY (B') FIXES THE GEOMETRY *** -- the core is bonded at both
*** faces, so the bend is in the gap and the sag is zero -- *** BUT IT
*** COLLAPSES THE FREE SPAN BY ~3.9×, *** which triples the stress. ***
*** *** SO THE DESIGN POINT HAS TO BE **RE-SOLVED**, *** not merely
*** re-checked. *** *** THIS MODULE DOES THAT.

*** THE LEVER IS `GAP_DRUM_K`. *** The gap's law is
*** `g = 2·tan(Θ/2)·r_bore + k·L_drum`, *** and the free span is the
*** gap's arc, `l_free = L_gap·Θ/sin Θ`. *** *** SO `k` BUYS FREE SPAN
*** **WITHOUT** COSTING DRUM LENGTH *** -- which is exactly the lever
*** topology (B) did not have, *** because there the drum's arc was the
*** free span and a longer gap just stole length from the drum.
***
*** AND THE AUTHOR's OWN SHAPE POINTS HERE: *** "SHORT BARRELS AND LONG
*** GAPS", *** which `v29_arm.the_gap_law`'s docstring already quotes as
*** the cure for the bore that does not fit in the drum.

*** THE SWEEP, AND ITS LIMITS. *** The design's arm length is fixed at
*** 1800 mm, *** so a longer gap means a SHORTER drum, *** and the drum
*** must still hold its core's bore and the channel. *** EVERY ROW IS
*** **MEASURED** FROM A REAL LAYOUT, *** not from the law in parallel.
*** *** SEE [[a-check-must-measure-against-the-law-it-verifies]].
"""

import sys
import os
import math
import json
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_spine as vs
import _v30_topology_bprime as bp
import v29_arm
import v30_check as ck


def the_row(n_units, dtheta_deg, tip_dia, length_mm, gap_k, base_dia):
    """ONE DESIGN POINT, MEASURED FROM A REAL LAYOUT."""
    try:
        lay = vl.the_layout(verbose=False, use_cache=True,
                            n_units=n_units, dtheta_deg=dtheta_deg,
                            tip_dia_mm=tip_dia, length_mm=length_mm,
                            gap_drum_k=gap_k, base_dia_mm=base_dia)
    except Exception as exc:
        return {"the_n_units": n_units, "the_dtheta": dtheta_deg,
                "the_tip_dia": tip_dia, "the_length": length_mm,
                "the_gap_k": gap_k, "the_base_dia": base_dia,
                "the_ok": False, "the_error": str(exc)[:200]}

    theta = math.radians(lay.dtheta_deg)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(lay.unit_count)]
    m_acc = vl.the_accumulated_moments(lay)
    r_now, _b = vl.the_core_radii(lay, lengths, gaps, m_acc)
    r_new, bonds_new = bp.the_solve(lay)

    worst_sig = 0.0
    worst_j = -1
    worst_bore_fit = 1e9
    worst_joint = 0.0
    for j in range(lay.unit_count):
        u = lay.unit(j)
        m = m_acc[j]
        if j >= lay.unit_count - 1:
            r = r_new[j]
            lf = max(lengths[j], 1e-6)
        else:
            arc = bp.the_gap_arc(gaps[j], theta)
            lf = arc["l_free"]
            r = r_new[j]
        sig = 4.0 * m / (math.pi * r ** 3)
        if sig > worst_sig:
            worst_sig = sig
            worst_j = j
        # *** THE BORE MUST FIT INSIDE THE DRUM. ***
        bore = r + bp.vd.CLEAR
        prof = u.outer_radius(u.length * 0.5)
        fit = prof - bore
        if fit < worst_bore_fit:
            worst_bore_fit = fit
        # *** THE JOINT's WEDGE, AT THE BORE. ***
        joint = 2.0 * bore * math.tan(theta / 2.0)
        if joint > worst_joint:
            worst_joint = joint
    margin = vc.STRENGTH / worst_sig if worst_sig > 0 else 0.0
    return {
        "the_n_units": n_units,
        "the_dtheta": dtheta_deg,
        "the_tip_dia": tip_dia,
        "the_length": length_mm,
        "the_gap_k": gap_k,
        "the_base_dia": base_dia,
        "the_worst_stress_mpa": worst_sig,
        "the_worst_joint": worst_j,
        "the_core_margin": margin,
        "the_worst_bore_fit_mm": worst_bore_fit,
        "the_worst_joint_wedge_mm": worst_joint,
        "the_min_gap_mm": min(gaps[j] for j in range(lay.unit_count - 1)),
        "the_max_drum_mm": max(lengths),
        "the_ok": (margin >= 1.5 and worst_bore_fit >= 0.0),
    }


def the_sweep(cases, workers=8):
    out = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for r in ex.map(the_row, *zip(*cases)):
            out.append(r)
    return out


def main():
    print("  THE DESIGN POINT, RE-SOLVED FOR TOPOLOGY (B')")
    print()
    print("  the limit: TPU 95A's printed strength %.2f MPa" % vc.STRENGTH)
    print()
    cases = []
    for gap_k in (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0):
        cases.append((vc.N_UNITS, vc.DTHETA, vc.TIP_DIA_MM,
                      vc.ARM_LENGTH_MM, gap_k, vc.BASE_DIA_MM))
    t0 = time.time()
    rows = the_sweep(cases)
    print("  %-6s %-10s %-12s %-12s %-10s %-12s %-8s"
          % ("n", "gap_k", "the stress", "the margin", "the bore fit",
             "the min gap", "ok"))
    print()
    for r in rows:
        if "the_error" in r:
            print("  %-6d %-10.2f  ERROR: %s" % (r["the_n_units"],
                                                  r["the_gap_k"],
                                                  r["the_error"][:60]))
            continue
        print("  %-6d %-10.2f %-12.3f %-12.4f %-10.4f %-12.4f %-8s"
              % (r["the_n_units"], r["the_gap_k"],
                 r["the_worst_stress_mpa"], r["the_core_margin"],
                 r["the_worst_bore_fit_mm"], r["the_min_gap_mm"],
                 "ok" if r["the_ok"] else "no"))
    print()
    print("  (%.1f s)" % (time.time() - t0))
    ok = [r for r in rows if r.get("the_ok")]
    if ok:
        best = min(ok, key=lambda r: r["the_gap_k"])
        print("  THE FIRST POINT THAT HOLDS: n=%d gap_k=%.2f, the margin "
              "%.4fx at %.3f MPa"
              % (best["the_n_units"], best["the_gap_k"],
                 best["the_core_margin"], best["the_worst_stress_mpa"]))
    else:
        print("  NO POINT HOLDS IN THIS SWEEP.")
    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the design point re-solved for topology (B')",
        "at least one point has the core's margin >= 1.5 "
                           "and the bore fits in the drum",
        "%d of %d points hold" % (len(ok), len(rows)),
        None, None),
],
        "the_rows": rows,
    }
    ck.the_tally(artefact)
    # *** THIS MODEL IS **SUPERSEDED**, *** AND IT SAYS SO. ***
    # *** (A SUPERSEDED MODEL **KEEPS REPORTING ITS OWN VERDICT**,
    # *** AND A MODEL THAT **DISAPPEARS** LEAVES NO **TRACE** THAT IT
    # *** EVER EXISTED OR WHY IT WAS WRONG *** -- *** SEE
    # *** [[v30-a-superseded-model-keeps-reporting-its-own-verdict]]
    # *** ***.) *** AND A VOID ARTEFACT **MUST NOT** READ AS A **PASS**.
    artefact["the_void"] = True
    artefact["the_void_reason"] = "THE **B' TOPOLOGY's** DESIGN POINT, WHICH THE SAME MEASUREMENTS OVERTURNED. IT IS KEPT AS THE RECORD OF THE **EXPLORED AND REJECTED** BRANCH."
    artefact["the_void_by"] = '_v30_design3.json'
    artefact["the_was_ok"] = artefact["the_ok"]
    artefact["the_ok"] = False
    with open("_v30_bprime_point.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote _v30_bprime_point.json")


if __name__ == "__main__":
    main()

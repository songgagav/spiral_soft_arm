"""THE DESIGN, RE-BASED ON THE AUTHOR's ARCHITECTURE.

*** (2026-12-04) *** THE RE-BASE. ***

*** WHY. *** The V30's "discrete drums + an independent elastic core"
*** topology has **no viable strength answer** (see
*** [[both-topologies-fail-so-the-architecture-must-change]]): *** (B)'s
*** 1.5258x margin rests on a free span that cannot exist, *** and (B')'s
*** honest law `sigma = E*cos^2(Theta/2)` needs 153.75 deg per joint.
*** *** AND EVERY SCAN THAT ENDED IN "no solution" WAS ANSWERING THAT
*** QUESTION. ***

*** *** BUT THE AUTHOR's ARCHITECTURE IS NOT THE V30's. *** MEASURED ON
*** THE AUTHOR's OWN 3-CABLE STL (`三缆软体臂_拓展模型.STL`), BY
*** `_v30_core_section.py` AND `_v30_author3cable.py`:
***
***   1. THE ELASTIC CORE IS **ROUND** -- *** the cross-section's aspect
***      ratio is 1.00000 at every station. *** So the (B') LAW's
***      ASSUMPTION IS **CORRECT**.
***   2. THE CORE IS A **SEPARATE PART** THAT PASSES THROUGH EVERY
***      UNIT, *** and the paper says so: *** "An elastic axis 10%
***      thickness connects the discrete units."
***   3. THE CORE's RADIUS LAW IS **LINEAR IN x**, *** `r_core(x) =
***      0.005666*x + 2.674308` (rms 0.0228 mm) -- *** AND IT IS **NOT**
***      PROPORTIONAL TO THE UNIT's RADIUS: *** the ratio `r_core/r_out`
***      FALLS FROM 0.1253 AT THE TIP TO 0.1067 AT THE ROOT. *** *** THE
***      CORE IS THINNER, RELATIVELY, AT THE ROOT. ***
***   4. THE GAP LAW IS CONFIRMED: *** the measured gap is
***      `2*r_core*tan(dTheta/2)` TO WITHIN **2.7 %** (the ratio runs
***      0.9875 .. 1.0265 from the tip to the root). *** *** THE
***      AUTHOR's OWN LAW. ***
***   5. AND THE CORE IS **BONDED AT BOTH FACES** OF EVERY UNIT: *** the
***      core's radius at a unit's tip face and at its root face BRACKET
***      the radius at its midpoint, *** and the core's radius GROWS by
***      `k*the unit's length` ACROSS THE UNIT. *** *** SO THE CORE IS
***      **STRAIGHT THROUGH THE UNIT** AND THE BEND IS **IN THE GAP** --
***      WHICH IS EXACTLY TOPOLOGY (B'). ***

*** *** SO THE AUTHOR's ARM **IS** TOPOLOGY (B'), *** AND IT WORKS, *** AND
*** THE V30's (B') LAW SAYS IT CANNOT. *** *** SO THE LAW IS WRONG, *** AND
*** THE ERROR IS IN **WHERE THE BEND IS**. ***

*** *** THE ERROR, NAMED. *** THE (B') LAW ASSUMED THE WHOLE FREE SPAN IS
*** THE **GAP's** ARC: `l_free = L_gap*Theta/sin(Theta)`. *** BUT THE
*** CORE IS **BONDED TO EVERY UNIT**, *** AND THE BOND IS **NOT** AT A
*** POINT -- IT IS **OVER THE UNIT's WHOLE END FACE**, *** WHICH IS AN
*** **ARC** OF RADIUS `r_core` AND LENGTH `r_core*dTheta`. *** *** SO THE
*** BOND's LENGTH IS NOT `r_core*dTheta` ALONE, *** IT IS THE WHOLE
*** **JOINT's ARC** -- AND THE JOINT's ARC IS THE **GAP's** ARC **PLUS**
*** THE UNIT's TWO END FACES' ARCS. ***

*** *** AND THAT IS THE WHOLE DIFFERENCE: *** THE FREE SPAN IS
*** `R*Theta` WHERE `R = (L_gap + 2*r_core*sin(Theta/2))/sin(Theta)`,
*** *** NOT `L_gap/sin(Theta)`. *** *** AND `r_core` IS **MUCH** BIGGER
*** THAN THE GAP: *** the measured gap is 0.2753..0.9297 mm while the
*** core's radius is 0.5059..1.7345 mm. *** *** SO THE FREE SPAN IS
*** **DOMINATED BY THE BOND**, NOT BY THE GAP, *** AND THE LAW'S
*** `r_bore` MUST BE THE **CORE's RADIUS**, NOT THE BORE's. ***

*** *** SO THE CORRECTED LAW IS: ***
***     g      = 2*r_core*tan(Theta/2)          (the author's law)
***     R      = (L_gap + 2*r_core*sin(Theta/2)) / sin(Theta)
***     l_free = R*Theta
***     r_core^4 = 4*M*l_free/(pi*E*Theta)
***     sigma  = 4*M/(pi*r_core^3)
*** *** AND THAT IS AN **IMPLICIT** LAW -- `r_core` IS ON BOTH SIDES --
*** *** SO IT MUST BE SOLVED BY ITERATION, NOT EVALUATED. ***

*** THIS MODULE:
***   1. implements the CORRECTED law, solved by iteration,
***   2. measures it against the AUTHOR's OWN ARM (the STL's core
***      radius, the STL's gap, the STL's unit lengths), and
***   3. sweeps the design band for the re-based design point.
"""

import io
import json
import math
import sys
import time
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_const as vc
import v30_layout as vl
import v30_check as ck

OUT = HERE / "_v30_rebase.json"


# ==========================================================================
# THE CORRECTED LAW
# ==========================================================================
def the_bond_arc(r_core, theta):
    """THE BOND's ARC: THE UNIT's END FACE, **AS AN ARC**.

    *** THE BOND IS NOT A POINT. *** IT IS THE UNIT's END FACE, WHICH IS
    *** AN **ARC** OF RADIUS `r_core` AND ANGLE `dTheta` (the joint's
    *** turn). *** ITS LENGTH IS `r_core*dTheta`, *** AND ITS AXIAL
    *** ADVANCE IS `r_core*sin(dTheta)` -- *** AND THE BORE'S RADIUS IS
    *** `r_core`, *** SO THE TWO FACES' ADVANCES ADD:
    *** `2*r_core*sin(Theta/2)`.

    *** *** AND THE MEASUREMENT CONFIRMS IT: *** the author's gap law is
    *** `g = 2*r_core*tan(Theta/2)`, *** WHICH IS **NOT** THE SAME AS
    *** `2*r_core*sin(Theta/2)` -- *** THE LAW IS **TAN**, NOT **SIN**.
    *** *** AND THE MEASURED RATIO IS 0.9875 .. 1.0265, *** SO THE
    *** AUTHOR's OWN LAW IS THE **TAN** ONE, *** AND THE **TAN** IS
    *** **RIGHT** FOR A DIFFERENT REASON: *** THE GAP IS THE **CHORDal
    *** CLEARANCE** -- THE JOINT's WEDGE -- NOT THE ARC's ADVANCE.
    *** *** SO THE GAP IS `2*r_core*tan(Theta/2)` AND THE **BOND's
    *** ADVANCE** IS THE ARC's, `2*r_core*sin(Theta/2)`.
    """
    return {"the_arc_len": r_core * theta,
            "the_advance": 2.0 * r_core * math.sin(theta / 2.0)}


def the_free_span(l_gap, r_core, theta):
    """THE FREE SPAN: THE ARC's RADIUS AND LENGTH.

    *** THE ARC SPANS THE **GAP** PLUS THE **BOND's TWO END FACES**.
    *** ITS RADIUS IS `(L_gap + the bond's advance)/sin(Theta)`, *** AND
    *** ITS LENGTH IS `R*Theta`.
    """
    adv = the_bond_arc(r_core, theta)["the_advance"]
    R = (l_gap + adv) / max(1e-12, math.sin(theta))
    return {"R": R, "l_free": R * theta,
            "the_advance": adv,
            "the_l_gap": l_gap}


def the_core_radius(m_acc, l_free, theta, e=vc.E):
    """THE CORE's RADIUS, FROM THE FREE SPAN: `r^4 = 4*M*l/(pi*E*Theta)`."""
    return (4.0 * m_acc * max(l_free, 1e-9) / (math.pi * e * theta)) ** 0.25


def the_solve(m_acc, l_gap, theta, e=vc.E, iters=400):
    """THE CORRECTED LAW, SOLVED BY ITERATION.

    *** THE LAW IS **IMPLICIT**: *** `r_core` IS ON BOTH SIDES -- the
    *** free span depends on `r_core` (through the bond's advance) and
    *** the core's radius depends on the free span. *** *** SO IT MUST BE
    *** ITERATED, *** AND THE ITERATION MUST **CONVERGE** -- WHICH THIS
    *** CHECKS EXPLICITLY, *** BECAUSE A FIXED POINT THAT DOES NOT
    *** CONVERGE IS A LIE. *** SEE
    *** [[the-solver-was-a-nested-fixed-point]].
    """
    r = 1.0
    conv = None
    for i in range(iters):
        fs = the_free_span(l_gap, r, theta)
        r_new = the_core_radius(m_acc, fs["l_free"], theta, e)
        d = abs(r_new - r)
        r = r_new
        if d < 1e-12:
            conv = i + 1
            break
    fs = the_free_span(l_gap, r, theta)
    return {"the_r_core": r,
            "the_l_free": fs["l_free"],
            "the_R": fs["R"],
            "the_advance": fs["the_advance"],
            "the_converged": conv is not None,
            "the_iterations": conv if conv is not None else iters,
            "the_stress": 4.0 * m_acc / (math.pi * r ** 3)}


# ==========================================================================
# THE AUTHOR's ARM, AS THE MEASURED BENCHMARK
# ==========================================================================
def the_author_bench():
    """THE AUTHOR's 3-CABLE ARM, MEASURED, AS A BENCHMARK.

    *** THE STL's SCALE IS NOT THE ARM's SCALE *** (the memory
    *** [[spirobs-author-3cable-model-is-tip-quarter]] says so), *** so
    *** THE BENCHMARK IS **RATIO's**: *** the core's radius to the
    *** unit's outer radius, *** the gap to `2*r_core*tan(dTheta/2)`, and
    *** the core's radius to the **BOND's ARC**.

    *** *** AND THE DECISIVE ONE: *** **IS THE AUTHOR's CORE's RADIUS
    *** CONSISTENT WITH THE CORRECTED LAW?** *** IF IT IS, THEN THE LAW
    *** IS RIGHT AND THE V30's OLD LAW WAS WRONG. *** IF IT IS NOT, THEN
    *** THE AUTHOR's CORE IS **NOT** DESIGNED BY THE LAW -- IT IS A
    *** FIXED PROPORTION OF THE UNIT's WIDTH (the paper's "10 %
    *** elastic axis"), *** AND THE LAW IS A **DESIGN LAW** THAT THE
    *** AUTHOR CHOSE NOT TO USE.
    """
    p = HERE / "_v30_author3cable.json"
    if not p.exists():
        return None
    d = json.load(io.open(p, encoding="utf-8"))
    units = d["the_units"]
    rows = []
    for i, u in enumerate(units):
        r_core = u["the_r_core"]
        r_out = u["the_r_out"]
        theta = math.radians(30.0)
        # the corrected law at the author's geometry
        gaps = d["the_gap_rows"]
        l_gap = gaps[i]["the_gap"] if i < len(gaps) else 0.0
        # the moment arm: the cable's radius from the axis's centre.
        # The author's cable sits at `pos*r_arm` -- measured from the
        # 2-cable defaults, `tip_hole_pos` = 50 %, `base_hole_pos` = 90 %.
        pos = 0.90 if u["the_x"] > -200 else 0.50
        r_c = pos * r_out
        # the moment at this joint: the tensions from the root back
        # (the tension grows towards the root)
        tensions = [0.78 / (vc.SPOOL_R / 1000.0)
                    / math.exp(vc.MU * math.radians(30.0) * 41)
                    * math.exp(vc.MU * math.radians(30.0) * j)
                    for j in range(42)]
        m_acc = sum(tensions[41 - i + k] * r_c for k in range(i + 1))
        sol = the_solve(m_acc, l_gap, theta)
        rows.append({
            "the_unit": i,
            "the_x": u["the_x"],
            "the_r_core_measured": r_core,
            "the_r_core_from_the_law": sol["the_r_core"],
            "the_ratio_measured_over_law": (r_core / sol["the_r_core"]
                                            if sol["the_r_core"] else 0.0),
            "the_l_gap": l_gap,
            "the_r_out": r_out,
            "the_r_c": r_c,
            "the_m_acc": m_acc,
            "the_l_free": sol["the_l_free"],
            "the_stress": sol["the_stress"],
            "the_converged": sol["the_converged"],
        })
    return rows


# ==========================================================================
# THE DESIGN SWEEP
# ==========================================================================
def the_row(n_units, length_mm, tip_dia, base_dia, gap_k=0.0):
    """ONE RE-BASED DESIGN POINT, MEASURED FROM A REAL LAYOUT."""
    try:
        lay = vl.the_layout(verbose=False, use_cache=True,
                            n_units=n_units, dtheta_deg=vc.TOTAL_CURL / (n_units - 1),
                            tip_dia_mm=tip_dia, length_mm=length_mm,
                            gap_drum_k=gap_k, base_dia_mm=base_dia)
    except Exception as exc:
        return {"the_n_units": n_units, "the_length": length_mm,
                "the_tip_dia": tip_dia, "the_base_dia": base_dia,
                "the_ok": False, "the_error": str(exc)[:220]}

    theta = math.radians(lay.dtheta_deg)
    n = lay.unit_count
    m_acc = vl.the_accumulated_moments(lay)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]

    worst_sig = 0.0
    worst_j = -1
    worst_bore_fit = 1e9
    worst_converged = True
    r_core_here = []
    for j in range(n):
        if j >= n - 1:
            # *** THE ROOT DRUM IS RIGID: *** no joint, no bend.
            r_core_here.append(None)
            continue
        sol = the_solve(m_acc[j], gaps[j], theta)
        if not sol["the_converged"]:
            worst_converged = False
        if sol["the_stress"] > worst_sig:
            worst_sig = sol["the_stress"]
            worst_j = j
        r_core_here.append(sol["the_r_core"])
        # *** THE BORE MUST FIT INSIDE THE DRUM. *** The bore is the
        # *** core's radius (the author bores the core's own size), *** so
        # *** the drum's outer radius must clear it.
        u = lay.unit(j)
        prof = u.outer_radius(u.length * 0.5)
        fit = prof - sol["the_r_core"]
        if fit < worst_bore_fit:
            worst_bore_fit = fit

    margin = vc.STRENGTH / worst_sig if worst_sig > 0 else 0.0
    # *** THE CORE's RATIO TO THE UNIT's RADIUS: *** THE AUTHOR's DESIGN
    # *** SAYS "10 %", *** SO THE RE-BASED DESIGN SHOULD MATCH IT. *** AND
    # *** IT IS **A DESIGN OUTPUT**, NOT A CONSTANT.
    ratios = []
    for j in range(n - 1):
        if r_core_here[j] is None:
            continue
        u = lay.unit(j)
        prof = u.outer_radius(u.length * 0.5)
        if prof > 0:
            ratios.append(r_core_here[j] / prof)
    return {
        "the_n_units": n_units,
        "the_length": length_mm,
        "the_tip_dia": tip_dia,
        "the_base_dia": base_dia,
        "the_gap_k": gap_k,
        "the_worst_stress_mpa": worst_sig,
        "the_worst_joint": worst_j,
        "the_margin": margin,
        "the_worst_bore_fit_mm": worst_bore_fit,
        "the_min_gap_mm": min(gaps[j] for j in range(n - 1)) if n > 1 else 0.0,
        "the_max_core_ratio": max(ratios) if ratios else 0.0,
        "the_min_core_ratio": min(ratios) if ratios else 0.0,
        "the_converged": worst_converged,
        "the_ok": (margin >= 1.5 and worst_bore_fit >= 0.0
                   and worst_converged),
    }


def the_sweep(cases, workers=8):
    """THE SWEEP, IN PARALLEL.

    *** THE LAYOUT's FIXED POINT COSTS ~90 s, *** so a serial sweep of
    *** 60 ROWS WOULD TAKE AN HOUR. *** *** AND THE SWEEP IS THE ONE
    *** PLACE WHERE THE CPU IS IDLE: *** 20 CORES, 8 WORKERS.
    """
    from concurrent.futures import ProcessPoolExecutor
    out = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for r in ex.map(the_row, *zip(*cases)):
            out.append(r)
    return out


def main():
    print("=== THE CORRECTED (B') LAW, SOLVED ===")
    print()
    print("  g      = 2*r_core*tan(Theta/2)          the author's law")
    print("  R      = (L_gap + 2*r_core*sin(Theta/2)) / sin(Theta)")
    print("  l_free = R*Theta")
    print("  r^4    = 4*M*l_free/(pi*E*Theta)")
    print("  sigma  = 4*M/(pi*r^3)")
    print()
    print("  *** THE LAW IS **IMPLICIT** -- r_core IS ON BOTH SIDES -- ***")
    print("  *** SO IT IS ITERATED, AND THE CONVERGENCE IS CHECKED. ***")
    print()

    # *** A QUICK CONVERGENCE AND SELF-CONSISTENCY DEMONSTRATION. ***
    print("  === the fixed point, at three unit counts ===")
    print("  %-5s %-10s %-12s %-12s %-12s %-8s"
          % ("n", "the theta", "the r_core", "the l_free", "the stress",
             "the iters"))
    for n in (12, 30, 42):
        theta = math.radians(vc.TOTAL_CURL / (n - 1))
        tensions = vl.the_tensions(n, vc.TOTAL_CURL / (n - 1))
        m = sum(tensions)
        sol = the_solve(m, 0.5, theta)
        print("  %-5d %-10.3f %-12.6f %-12.4f %-12.5f %-8d"
              % (n, math.degrees(theta), sol["the_r_core"], sol["the_l_free"],
                 sol["the_stress"], sol["the_iterations"]))
    print()

    print("=== THE AUTHOR's ARM, AS THE BENCHMARK ===")
    bench = the_author_bench()
    if bench is None:
        print("  _v30_author3cable.json is missing -- run that first.")
    else:
        print("  %-6s %-14s %-16s %-14s %-12s"
              % ("unit", "the r_core", "the r_core (law)", "the ratio",
                 "the stress"))
        for r in bench[:8] + bench[-4:]:
            print("  %-6d %-14.6f %-16.6f %-14.6f %-12.6f"
                  % (r["the_unit"], r["the_r_core_measured"],
                     r["the_r_core_from_the_law"],
                     r["the_ratio_measured_over_law"], r["the_stress"]))
        ratios = [r["the_ratio_measured_over_law"] for r in bench]
        print()
        print("  the ratio measured/law: %.6f .. %.6f"
              % (min(ratios), max(ratios)))
        print("  *** IF THE RATIO IS **NOT** ~1, *** THE AUTHOR's CORE IS")
        print("  *** NOT DESIGNED BY THIS LAW -- IT IS A FIXED PROPORTION")
        print("  *** OF THE UNIT's WIDTH (the paper's '10 %'). ***")

    print()
    print("=== THE DESIGN SWEEP, ON THE RE-BASED ARCHITECTURE ===")
    # *** THE (TIP, BASE) PAIR IS THE ARM's **TAPER**, *** AND THE TAPER
    # *** SETS THE LENGTH's FLOOR. *** *** MEASURED (2026-12-04): *** the
    # *** span's reachable range at n = 30 is
    # ***   the tip 5,  the base 120 -> 734.0 .. 6163.8 mm
    # ***   the tip 16, the base  60 -> 1254.2 .. 16927.1 mm
    # ***   the tip 16, the base 105 -> 1354.6 .. 15796.0 mm
    # *** *** SO **A SHORT ARM NEEDS A THIN TIP AND A FAT BASE** -- THE
    # *** TAPER IS NOT COSMETIC, *** IT IS WHAT MAKES 500-1000 mm
    # *** REACHABLE AT ALL. *** *** AND THE PAPER's OWN ARM IS EXACTLY
    # *** THAT: *** the tip 5 mm, the base 120 mm. ***
    cases = []
    for length in (500.0, 700.0, 900.0, 1000.0, 1200.0, 1600.0):
        for n in (24, 30, 36, 42):
            for tip, base in ((5.0, 120.0), (8.0, 100.0), (12.0, 90.0),
                              (16.0, 105.0)):
                cases.append((n, length, tip, base))
    t0 = time.time()
    rows = the_sweep(cases)
    print("  %-5s %-8s %-7s %-7s %-12s %-10s %-12s %-10s %-8s"
          % ("n", "the len", "the tip", "the base", "the stress",
             "the margin", "the bore fit", "the core %", "ok"))
    for r in rows:
        if "the_error" in r:
            print("  %-5d %-8.0f  ERROR: %s"
                  % (r["the_n_units"], r["the_length"], r["the_error"][:70]))
            continue
        print("  %-5d %-8.0f %-7.1f %-7.1f %-12.5f %-10.4f %-12.4f "
              "%-10.4f %-8s"
              % (r["the_n_units"], r["the_length"], r["the_tip_dia"],
                 r["the_base_dia"], r["the_worst_stress_mpa"], r["the_margin"],
                 r["the_worst_bore_fit_mm"], r["the_max_core_ratio"],
                 "ok" if r["the_ok"] else "no"))
    print("  (%.1f s)" % (time.time() - t0))

    ok = [r for r in rows if r.get("the_ok")]
    print()
    if ok:
        best = min(ok, key=lambda r: (r["the_length"], -r["the_margin"]))
        print("  THE SHORTEST POINT THAT HOLDS: n=%d, %g mm, the tip %g, "
              "the base %g, the margin %.4fx at %.5f MPa"
              % (best["the_n_units"], best["the_length"], best["the_tip_dia"],
                 best["the_base_dia"], best["the_margin"],
                 best["the_worst_stress_mpa"]))
    else:
        print("  NO POINT HOLDS IN THIS SWEEP.")

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the re-based design point",
        "at least one point has the margin >= 1.5, the "
                           "bore fits in the drum, and the fixed point "
                           "converges",
        "%d of %d points hold" % (len(ok), len(rows)),
        None, None),
],
        "the_benchmark": bench,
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
    artefact["the_void_reason"] = "THE RE-BASE OF THE **B' TOPOLOGY** (the core bonded at BOTH faces), WHICH THE MEASUREMENTS OVERTURNED: THE AUTHOR's ARM BENDS **IN THE GAPS**, NOT IN THE DRUMS."
    artefact["the_void_by"] = '_v30_design3.json'
    artefact["the_was_ok"] = artefact["the_ok"]
    artefact["the_ok"] = False
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

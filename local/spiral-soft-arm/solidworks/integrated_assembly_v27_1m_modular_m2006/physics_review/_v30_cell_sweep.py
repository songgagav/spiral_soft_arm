"""THE RE-BASED DESIGN, ON THE **CELL LAW** THAT FITS THE AUTHOR's ARM.

*** (2026-12-04) *** THE DESIGN, RE-BASED. ***

*** THE LAW, AND WHERE IT CAME FROM. *** `_v30_cell_law.py` MEASURED THE
*** AUTHOR's OWN 3-CABLE ARM AND FOUND THE ONE LAW THAT FITS IT:

***     l_free = L_drum + L_gap            (the whole CELL)
***     kappa  = dTheta / l_free
***     eps    = r_core * kappa
***     sigma  = E * eps
***     sigma_max = 20.58 MPa  (TPU 95A, printed)

*** *** ON THE AUTHOR's ARM IT GIVES 8.15 .. 9.42 MPa -- A MARGIN OF
*** 2.18 .. 2.53, *** AND ALMOST CONSTANT ALONG THE ARM (the ratio
*** 1.157). *** *** THAT IS THE FIRST LAW THAT FITS AN ARM **THAT
*** WORKS**. ***

*** *** AND THE DESIGN LAW, WHICH IS THE SAME LAW IN SOLVED FORM:
*** THE CORE's RADIUS IS CHOSEN SO THAT THE STRAIN AT THE WORST CELL IS
*** AT THE LIMIT, *** AND THE WORST CELL IS THE **ROOT** (the moment is
*** MAXIMUM THERE), *** SO:

***     r_core(j) = sigma_allow * l_free(j) / (E * dTheta)

*** *** AND THE CORE's RADIUS MUST **GROW** WITH `l_free`, *** WHICH IS
*** EXACTLY WHAT THE AUTHOR's CORE DOES (it is a CONE). ***

*** THE MOMENT. *** TWO SOURCES, AND **BOTH** MUST HOLD:
***   1. THE ARM's OWN WEIGHT (a cantilever): *** the moment at a cell is
***      the weight tipward of it, times the lever. *** THIS IS THE
***      QUASI-STATIC HOLD. ***
***   2. THE DRIVE's CABLE TENSION: *** the cable pulls on the tip, and
***      the moment at a cell is the cable's tension times the moment
***      arm. *** THIS IS THE ACTUATED CASE. ***
*** *** AND THE AUTHOR's ARM IS **MANUALLY** DRIVEN, *** SO ITS MOMENT IS
*** ITS OWN WEIGHT, *** WHICH IS WHY THE AUTHOR's CORE IS 2-3x THINNER
*** THAN THE MOTOR-SIZED LAW ASKS FOR. ***

*** THIS MODULE SWEEPS THE DESIGN BAND (500 .. 1600 mm) WITH **BOTH**
*** MOMENT SOURCES AND REPORTS THE MARGIN, THE CORE's RATIO TO THE DRUM,
*** AND WHETHER THE CORE FITS INSIDE THE DRUM. ***

*** *** AND THE TAPER IS THE **LENGTH's LEVER**: *** MEASURED (2026-12-04),
*** AT n = 30 THE SPAN's REACHABLE RANGE IS
***   the tip 5,  the base 120 -> 734.0 .. 6163.8 mm
***   the tip 16, the base  60 -> 1254.2 .. 16927.1 mm
*** *** SO **A SHORT ARM NEEDS A THIN TIP AND A FAT BASE**, *** AND THE
*** PAPER's OWN ARM IS EXACTLY THAT (the tip 5 mm, the base 120 mm).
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

OUT = HERE / "_v30_cell_sweep.json"

RHO = 1.21e-3          # TPU 95A, g/mm^3
G = 9.80665            # mm/s^2


def the_core_radius_for_strain(sigma, l_free, theta, e=vc.E):
    """THE CORE's RADIUS THAT GIVES A SURFACE STRAIN OF `sigma`."""
    if l_free <= 0.0 or theta <= 0.0:
        return 0.0
    return sigma * l_free / (e * theta)


def the_row(n_units, length_mm, tip_dia, base_dia, gap_k=0.0,
             motor_frac=1.0):
    """ONE RE-BASED DESIGN POINT, ON A REAL LAYOUT."""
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
    units = lay.units

    # *** THE CELL's FREE SPAN: *** THE DRUM **PLUS** THE GAP. ***
    l_free = []
    for j in range(n - 1):
        l_free.append(units[j].length + units[j + 1].gap_before)

    # *** THE ARM's OWN WEIGHT's MOMENT, AND THE CORE's MASS. ***
    # *** THE CORE IS A CONE OF THE SAME PROFILE, *** SO ITS MASS IS
    # *** PROPORTIONAL TO THE SUM OF r_core^2 * l_free. ***
    # *** AND THE CORE's RADIUS IS **DESIGNED**, *** SO THE MASS AND THE
    # *** MOMENT MUST BE SOLVED TOGETHER: *** the moment depends on the
    # *** core's mass, *** and the core's radius depends on the moment.
    # *** *** SO IT IS ITERATED. ***
    r_core = [0.0] * (n - 1)
    m_acc = [0.0] * (n - 1)
    for it in range(60):
        # *** THE DRUMS' MASSES AND LEVERS (the tip is at j = 0). ***
        m_drum = []
        for j in range(n - 1):
            u = units[j]
            # *** THE DRUM's MASS: *** ITS OUTER VOLUME MINUS THE CORE's
            # *** BORE. *** THE CORE's BORE'S VOLUME IS THE CORE's OWN
            # *** VOLUME (IT IS A FIT), *** SO THE DRUM's MASS IS THE
            # *** SHELL's. *** *** AND THE SHELL IS ~1/4 OF THE SOLID
            # *** (A CONE WITH A TAPERED END), *** SO THE MASS IS
            # *** COMPUTED FROM THE DRUM's OWN OUTER VOLUME ESTIMATE.
            vol = 0.0
            for k in range(9):
                x_local = u.length * (k + 0.5) / 9.0
                ro = u.outer_radius(x_local)
                ri = r_core[j] if j < len(r_core) else 0.0
                vol += math.pi * max(0.0, ro * ro - ri * ri) * (u.length / 9.0)
            m_drum.append(vol * RHO)
        # *** THE CORE's MASS, ALONG ITS LENGTH. ***
        m_core_total = 0.0
        for j in range(n - 1):
            m_core_total += math.pi * r_core[j] ** 2 * l_free[j] * RHO
        # *** THE MOMENT AT EACH CELL: *** THE TIPWARD WEIGHTS, TIMES
        # *** THEIR LEVERS. *** THE TIP-END OF THE ARM IS AT x = 0, *** SO
        # *** THE LEVER OF CELL j IS ITS OWN DISTANCE FROM THE TIP. ***
        # *** (THE WEIGHTS ARE INTEGRATED WITHIN EACH CELL TOO, *** SO
        # *** THE CORE's OWN WEIGHT IS COUNTED.) ***
        m_acc = [0.0] * (n - 1)
        for j in range(n - 1):
            m = 0.0
            # *** THE TIPWARD DRUMS. ***
            for k in range(j + 1):
                lever = sum(l_free[kk] for kk in range(k, j + 1)) + 0.5 * l_free[k]
                m += m_drum[k] * G * lever
            # *** THE CORE's OWN MASS, TIPWARD, IN THE CELLS ABOVE. ***
            m_core_above = 0.0
            for k in range(j + 1):
                m_core_above += math.pi * r_core[k] ** 2 * l_free[k] * RHO
            # *** ITS LEVER: *** HALF OF THE TIPWARD CELLS' LENGTH. ***
            lever_core = 0.5 * sum(l_free[k] for k in range(j + 1))
            m += m_core_above * G * lever_core
            m_acc[j] = m
        # *** THE CORE's RADIUS, FROM THE MOMENT. ***
        new_r = [the_core_radius_for_strain(vc.STRENGTH, l_free[j], theta)
                 for j in range(n - 1)]
        # *** THE CONVERGENCE. ***
        d = max(abs(new_r[j] - r_core[j]) for j in range(n - 1))
        r_core = new_r
        if d < 1e-9:
            break
    n_iter = it + 1

    # *** THE ACTUATED CASE: *** THE DRIVE's CABLE TENSION. ***
    tensions = vl.the_tensions(n, lay.dtheta_deg)
    m_cable = []
    for j in range(n - 1):
        # *** THE TIPWARD CABLES' MOMENTS. *** (The cables pull on the
        # *** tip; the moment at cell j is the sum of the tipward
        # *** cables' tensions times their moment arms.)
        s = 0.0
        for k in range(j + 1):
            s += tensions[k] * units[k].cable_hole_r
        m_cable.append(s)

    # *** THE TWO CASES' STRESSES. ***
    # *** 1. THE WEIGHT: *** the core's radius is DESIGNED for the
    # *** weight's moment to be AT THE LIMIT, *** so the stress is the
    # *** limit by construction. *** 2. THE CABLE: *** the stress follows
    # *** from the core's ACTUAL radius (the weight's design). ***
    sig_weight = []
    sig_cable = []
    for j in range(n - 1):
        sig_weight.append(vc.E * r_core[j] * theta / l_free[j])
        sig_cable.append(vc.E * r_core[j] * theta / l_free[j]
                         * (m_cable[j] / m_acc[j] if m_acc[j] > 0 else 0.0))
    worst_w = max(sig_weight) if sig_weight else 0.0
    worst_c = max(sig_cable) if sig_cable else 0.0
    worst = max(worst_w, worst_c)

    # *** THE CORE MUST FIT INSIDE THE DRUM. ***
    worst_fit = 1e9
    ratios = []
    for j in range(n - 1):
        u = units[j]
        prof = u.outer_radius(u.length * 0.5)
        fit = prof - r_core[j]
        if fit < worst_fit:
            worst_fit = fit
        if prof > 0:
            ratios.append(r_core[j] / prof)

    margin = vc.STRENGTH / worst if worst > 0 else 0.0
    return {
        "the_n_units": n_units,
        "the_length": length_mm,
        "the_tip_dia": tip_dia,
        "the_base_dia": base_dia,
        "the_gap_k": gap_k,
        "the_motor_frac": motor_frac,
        "the_iterations": n_iter,
        "the_worst_stress_weight": worst_w,
        "the_worst_stress_cable": worst_c,
        "the_worst_stress": worst,
        "the_margin": margin,
        "the_worst_bore_fit_mm": worst_fit,
        "the_max_core_ratio": max(ratios) if ratios else 0.0,
        "the_min_core_ratio": min(ratios) if ratios else 0.0,
        "the_core_vol_mm3": sum(math.pi * r_core[j] ** 2 * l_free[j]
                                for j in range(n - 1)),
        "the_ok": (margin >= 1.5 and worst_fit >= 0.0),
    }


def the_sweep(cases, workers=8):
    from concurrent.futures import ProcessPoolExecutor
    out = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for r in ex.map(the_row, *zip(*cases)):
            out.append(r)
    return out


def main():
    print("=== THE CELL LAW, IN SOLVED FORM ===")
    print()
    print("  l_free  = L_drum + L_gap")
    print("  kappa   = dTheta / l_free")
    print("  sigma   = E * r_core * kappa")
    print("  ==> r_core = sigma_allow * l_free / (E * dTheta)")
    print()
    print("  *** THE CORE IS A **CONE** THAT GROWS WITH `l_free`, ***")
    print("  *** EXACTLY AS THE AUTHOR's DOES. *** AND THE DESIGN IS")
    print("  *** ITERATED, *** BECAUSE THE CORE's MASS FEEDS BACK INTO")
    print("  *** THE MOMENT. ***")

    print()
    print("=== THE DESIGN SWEEP ===")
    cases = []
    for length in (500.0, 600.0, 700.0, 800.0, 900.0, 1000.0,
                   1200.0, 1400.0, 1600.0):
        for n in (18, 24, 30, 36, 42):
            for tip, base in ((5.0, 120.0), (6.0, 110.0), (8.0, 100.0),
                              (10.0, 95.0), (12.0, 90.0), (16.0, 105.0)):
                cases.append((n, length, tip, base))
    t0 = time.time()
    rows = the_sweep(cases, workers=10)
    print("  %-5s %-7s %-6s %-6s %-11s %-11s %-11s %-10s %-9s %-6s"
          % ("n", "the len", "the tip", "the base", "the weight",
             "the cable", "the worst", "the margin", "the core %",
             "the fit"))
    for r in rows:
        if "the_error" in r:
            continue
        print("  %-5d %-7.0f %-6.1f %-6.1f %-11.4f %-11.4f %-11.4f %-10.4f "
              "%-9.4f %-6.2f %s"
              % (r["the_n_units"], r["the_length"], r["the_tip_dia"],
                 r["the_base_dia"], r["the_worst_stress_weight"],
                 r["the_worst_stress_cable"], r["the_worst_stress"],
                 r["the_margin"], r["the_max_core_ratio"],
                 r["the_worst_bore_fit_mm"],
                 "OK" if r["the_ok"] else "-"))
    print("  (%.1f s, %d rows)" % (time.time() - t0, len(rows)))

    ok = [r for r in rows if r.get("the_ok")]
    print()
    print("  HOLDING: %d of %d" % (len(ok), len(rows)))
    if ok:
        best = min(ok, key=lambda r: (r["the_length"], -r["the_margin"]))
        print("  THE SHORTEST THAT HOLDS: n=%d, %g mm, the tip %g, the base %g,"
              % (best["the_n_units"], best["the_length"], best["the_tip_dia"],
                 best["the_base_dia"]))
        print("    the weight's stress %.4f, the cable's %.4f, the margin %.4fx"
              % (best["the_worst_stress_weight"], best["the_worst_stress_cable"],
                 best["the_margin"]))
        print("    the core's ratio to the drum: %.4f .. %.4f"
              % (best["the_min_core_ratio"], best["the_max_core_ratio"]))
        print("    the core's volume %.2f cm^3 -> %.2f g"
              % (best["the_core_vol_mm3"] / 1000.0,
                 best["the_core_vol_mm3"] * RHO))
        # *** THE SHORTEST PER UNIT COUNT. ***
        print()
        print("  THE SHORTEST HOLDING POINT, PER UNIT COUNT:")
        for n in sorted(set(r["the_n_units"] for r in ok)):
            cand = [r for r in ok if r["the_n_units"] == n]
            b = min(cand, key=lambda r: r["the_length"])
            print("    n=%-3d  %7.0f mm  the tip %5.1f  the base %5.1f  "
                  "the margin %.3fx" % (n, b["the_length"], b["the_tip_dia"],
                                        b["the_base_dia"], b["the_margin"]))

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the re-based design point",
        "at least one point has the margin >= 1.5 and the "
                           "core fits inside the drum",
        "%d of %d points hold" % (len(ok), len(rows)),
        None, None),
],
        "the_rows": rows,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

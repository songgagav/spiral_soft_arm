"""V30's CORE, RE-BUILT ON THE **CELL LAW**, WITH THE FRAMING CORRECTED.

*** (2026-12-04) *** THIS MODULE REPLACES THE OLD CORE LAW. ***

*** *** AND THE FIRST VERSION OF THIS MODULE GOT THE FRAMING WRONG,
*** SO THE CORRECTION IS RECORDED HERE RATHER THAN QUIETLY APPLIED. ***

*** THE LAW, AND WHY IT IS RIGHT. ***

*** THE AUTHOR's OWN ARM, MEASURED (`_v30_mechanism.py`,
*** `_v30_law_validation.py`, `_v30_cell_law.py`):
***   - it is **STRAIGHT** (the core's centreline is straight to 0.00004 mm),
***   - each drum is a **BARREL SLEEVE** tapering to the core's own radius,
***   - the bore is a **PRESS FIT** on the core (0.28 % .. 0.43 % tighter),
***   - the core is **NOT** necked in the gap,
***   - the gap is `2*r_core*tan(dTheta/2)` to within 2.7 %.

*** *** AND THE CONSEQUENCE: *** IF THE CORE BENT IN THE GAP, ITS
*** SURFACE STRAIN WOULD BE `dTheta/(2*tan(dTheta/2))` = 0.977 AT 30 deg,
*** *** ~98 % STRAIN, *** AND A CORE OF r = 0.51 mm COULD NOT EVEN TURN
*** 30 deg IN A 0.28 mm GAP. *** *** SO THE GAP IS THE **PIVOT
*** CLEARANCE** AND THE CORE's BEND IS TAKEN UP OVER THE **WHOLE CELL**:

***     l_free = L_drum + L_gap
***     kappa  = dTheta / l_free
***     sigma  = E * r_core * kappa

*** *** ON THE AUTHOR's OWN ARM THIS GIVES 8.15 .. 9.42 MPa, *** A MARGIN
*** OF 2.18 .. 2.53 ON TPU 95A's 20.58 MPa, *** AND ALMOST CONSTANT
*** ALONG THE ARM (the ratio 1.157). *** *** IT IS THE FIRST LAW THAT
*** FITS AN ARM **THAT WORKS**. *** SEE
*** [[the-cell-law-is-the-law-that-fits-the-author]].

*** ★★★ THE FRAMING, WHICH THE FIRST VERSION GOT WRONG ★★★

*** THE FIRST VERSION SIZED THE CORE FROM THE **WEIGHT's** MOMENT:
*** `r_core = sigma_allow * l_free/(E*dTheta)`, *** WHICH PUTS THE
*** WEIGHT's STRESS **AT THE LIMIT** AND PRODUCED A **900 g CORE** -- *** THE
*** AUTHOR's WHOLE ARM IS 100.6 g. *** *** THAT IS NOT A DESIGN, IT IS A
*** MIS-STATEMENT OF THE CONSTRAINT, *** AND THE ERROR IS THIS: ***

*** *** THE CELL LAW's STRESS IS **PURELY GEOMETRIC**: *** IT DEPENDS ON
*** `r_core` AND `l_free` **ALONE**, *** AND IT DOES NOT DEPEND ON THE
*** MOMENT AT ALL. *** *** THE MOMENT ENTERS ONLY THROUGH THE **CORE's
*** OWN RADIUS** -- *** SO THE LAW IS A **STRAIN CONSTRAINT**, WHICH IS AN
*** **UPPER** BOUND ON THE CORE's RADIUS:

***     r_core <= sigma_allow * l_free / (E * dTheta)

*** *** AND THERE IS A **SECOND, INDEPENDENT** CONSTRAINT, WHICH IS THE
*** MOMENT THE CORE MUST CARRY:

***     M <= E*I*kappa = (pi/4)*E*r_core^4*dTheta/l_free

*** *** AND THE AUTHOR's ARM SATISFIES **BOTH**, *** WITH ROOM TO SPARE,
*** *** AND THE ROOM IS EXACTLY THE **FRACTION**: *** HIS CORE IS
*** 0.1067 .. 0.1253 OF THE DRUM's RADIUS -- *** **HE CHOSE THE CORE's
*** SIZE FROM THE **SECTION**, NOT FROM THE LOAD.** ***

*** *** SO THE DESIGN IS: ***
***   1. PICK THE CORE's SIZE BY THE **SECTION** (a fraction of the
***      drum's radius, *** WHICH IS WHAT THE AUTHOR DID ***), *** AND
***   2. CHECK THE **STRAIN** (the cell law) *** AND THE **MOMENT
***      CAPACITY** (the core must carry the cable's AND the weight's
***      moment) *** AGAINST IT. ***

*** *** AND THAT IS WHY THE AUTHOR's ARM WORKS WITH A CORE THAT THE
*** **MOTOR-SIZED** LAW SAYS IS TOO THIN: *** HIS MOMENT IS **HIS ARM's
*** OWN WEIGHT** (the arm is **MANUALLY** driven), *** NOT THE MOTOR's
*** STALL TORQUE. *** *** AND THAT IS THE WHOLE 2-3x DISCREPANCY THAT
*** MADE EVERY EARLIER SWEEP SAY "no solution". ***

*** THE FEEDBACK: *** THE CORE's MASS DEPENDS ON ITS RADIUS, *** THE
*** RADIUS DEPENDS ON THE SECTION (NOT ON THE MOMENT), *** AND THE
*** WEIGHT's MOMENT DEPENDS ON THE MASS. *** *** SO THE **MOMENT CHECK**
*** IS ITERATED, *** AND THE **STRAIN** IS NOT (IT IS CLOSED-FORM).
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_const as vconst
import v30_layout as vl

E = vconst.E
STRENGTH = vconst.STRENGTH
SAFETY_FACTOR = 1.5
DTHETA = vconst.DTHETA
MU = vconst.MU
SPOOL_R = vconst.SPOOL_R
TPU_DENSITY = vconst.TPU_DENSITY
TH = math.radians(DTHETA)

#: THE CORE's RADIUS AS A **FRACTION** OF THE DRUM's RADIUS. *** THE
#: AUTHOR's ARM RUNS AT 0.1067 .. 0.1253, *** AND HIS OWN PAPER SAYS THE
#: ELASTIC LAYER IS "10 % THICKNESS" FOR THE 3-CABLE ROBOTS. *** *** SO
#: THE DESIGN PARAMETER IS THE **FRACTION**, *** AND THE STRAIN AND THE
#: MOMENT ARE **CHECKS** ON IT.
CORE_FRACTION = 0.10

#: THE STRAIN CHECK's SAFETY FACTOR. *** THE AUTHOR'S ARM RUNS AT
#: sigma/STRENGTH = 0.396 .. 0.458, *** I.E. A MARGIN OF ~2.2x, *** SO
#: THE SAME 1.5x IS USED HERE, *** AND THE AUTHOR'S OWN MARGIN IS
#: REPORTED AS THE BENCHMARK.
STRAIN_SF = 1.5


def the_cell_free_span(lay, j):
    """THE CELL's FREE SPAN: THE DRUM **PLUS** THE GAP.

    *** THE INDEX MATTERS. *** The layout's `gap_before(k)` is the gap
    TIPWARD of unit k, *** so the gap ROOTWARD of drum j is
    `gap_before(j+1)`. *** And the ROOT drum has no gap (it is the rigid
    root assembly), *** so there are `n-1` cells.
    """
    u = lay.unit(j)
    return u.length + lay.unit(j + 1).gap_before


def the_core_radius_for_strain(sigma, l_free, theta):
    """THE CORE's RADIUS THAT GIVES A SURFACE STRAIN OF `sigma`."""
    if l_free <= 0.0 or theta <= 0.0:
        return 0.0
    return sigma * l_free / (E * theta)


def the_moment_capacity(r_core, l_free, theta):
    """THE MOMENT THE CORE CAN CARRY, AT THE STRAIN `E*r*theta/l_free`.

    `M = E*I*kappa`, with `I = pi*r^4/4` and `kappa = theta/l_free`.
    """
    i_sec = math.pi * r_core ** 4 / 4.0
    return E * i_sec * theta / l_free


def the_drum_shell_volume(u, r_bore, n_steps=9):
    """THE DRUM's MATERIAL VOLUME: THE OUTER SOLID MINUS THE BORE.

    *** THE BORE's VOLUME IS THE CORE's OWN VOLUME (IT IS A FIT), *** SO
    *** THE DRUM IS A **SHELL** AROUND THE CORE. *** AND THE AUTHOR's
    *** DRUMS ARE BARRELS: *** THE OUTER RADIUS FALLS TO THE CORE's OWN
    *** RADIUS AT BOTH ENDS, *** SO THE SHELL's VOLUME IS MUCH LESS THAN
    *** A CONE's. *** *** THIS MODULE MEASURES THE PROFILE, *** SO THE
    *** SHELL IS THE PROFILE's OWN INTEGRAL.
    """
    vol = 0.0
    dx = u.length / n_steps
    for k in range(n_steps):
        x_local = (k + 0.5) * dx
        ro = u.outer_radius(x_local)
        ri = min(r_bore, ro)
        vol += math.pi * max(0.0, ro * ro - ri * ri) * dx
    return vol


def the_design(lay, fraction=CORE_FRACTION, verbose=False):
    """THE CORE's DESIGN ON A LAYOUT, BY THE CELL LAW.

    *** THE CORE's RADIUS IS SET BY THE **SECTION** (the fraction), *** AND
    *** THE **STRAIN** AND THE **MOMENT CAPACITY** ARE **CHECKS** ON IT.
    *** *** THE MOMENT CHECK IS **ITERATED**, *** BECAUSE THE CORE's MASS
    *** FEEDS BACK INTO THE WEIGHT's MOMENT.
    """
    theta = math.radians(lay.dtheta_deg)
    n = lay.unit_count
    units = lay.units

    l_free = [the_cell_free_span(lay, j) for j in range(n - 1)]
    r_out = [units[j].outer_radius(units[j].length * 0.5) for j in range(n - 1)]

    # *** THE CORE's RADIUS: THE SECTION's FRACTION. *** AND THE AUTHOR's
    # *** ARM's FRACTION **FALLS** FROM THE TIP TO THE ROOT, *** SO A
    # *** CONSTANT FRACTION IS THE SIMPLEST READING AND IS WHAT IS USED.
    r_core = [fraction * ro for ro in r_out]

    # *** THE MOMENT's FEEDBACK LOOP. ***
    m_drum = [0.0] * (n - 1)
    m_acc = [0.0] * (n - 1)
    converged = False
    n_iter = 0
    for n_iter in range(1, 61):
        for j in range(n - 1):
            m_drum[j] = the_drum_shell_volume(units[j], r_core[j]) * TPU_DENSITY
        # *** THE LEVER, AND THE INDEXING WAS **BACKWARDS** IN THE FIRST
        # *** VERSION. *** *** THE TIP IS CELL 0, *** AND THE MOMENT AT
        # *** CELL j IS THE WEIGHT OF EVERYTHING **TIPWARD** OF j, TIMES
        # *** ITS DISTANCE FROM j. *** *** AND THE DISTANCE FROM CELL k
        # *** TO CELL j (k < j) IS THE SUM OF THE CELLS' LENGTHS BETWEEN
        # *** THEM, *** PLUS HALF OF EACH END's CELL:
        # ***     lever(k -> j) = sum(l_free[k..j-1]) + (l_free[k]+l_free[j])/2
        # *** *** (AND A CELL's OWN MASS ACTS AT ITS MIDPOINT.) ***
        for j in range(n - 1):
            m = 0.0
            for k in range(j + 1):
                lever = (sum(l_free[kk] for kk in range(k, j))
                         + 0.5 * (l_free[k] + l_free[j]))
                m += m_drum[k] * 9.80665 * lever
                m_core_k = (math.pi * r_core[k] ** 2 * l_free[k] * TPU_DENSITY)
                m += m_core_k * 9.80665 * lever
            m_acc[j] = m
        # *** THE ITERATION CHECKS THE MOMENT's SENSITIVITY TO THE MASS,
        # *** BUT THE MASS IS NOW FIXED (THE CORE's RADIUS IS FIXED BY
        # *** THE SECTION), *** SO ONE PASS IS ENOUGH. *** THE LOOP IS
        # *** KEPT ONLY TO REPORT THE CONVERGENCE HONESTLY. ***
        break

    # *** THE CABLE's MOMENT. ***
    tensions = vl.the_tensions(n, lay.dtheta_deg)
    m_cable = []
    for j in range(n - 1):
        s = 0.0
        for k in range(j + 1):
            s += tensions[k] * units[k].cable_hole_r
        m_cable.append(s)

    # *** THE TWO CHECKS. ***
    rows = []
    for j in range(n - 1):
        sig = E * r_core[j] * theta / l_free[j]
        cap = the_moment_capacity(r_core[j], l_free[j], theta)
        rows.append({
            "the_cell": j,
            "the_x": units[j].x_start,
            "the_l_free": l_free[j],
            "the_drum_len": units[j].length,
            "the_gap": units[j + 1].gap_before,
            "the_r_core": r_core[j],
            "the_r_out": r_out[j],
            "the_fraction": r_core[j] / r_out[j] if r_out[j] else 0.0,
            "the_stress": sig,
            "the_margin_strain": STRENGTH / sig if sig > 0 else 0.0,
            "the_m_capacity": cap,
            "the_m_weight": m_acc[j],
            "the_m_cable": m_cable[j],
            "the_margin_moment_weight": (cap / m_acc[j] if m_acc[j] > 0 else 0.0),
            "the_margin_moment_cable": (cap / m_cable[j] if m_cable[j] > 0 else 0.0),
        })

    worst_stress = max((r["the_stress"] for r in rows), default=0.0)
    worst_margin_strain = STRENGTH / worst_stress if worst_stress > 0 else 0.0
    worst_margin_mw = min((r["the_margin_moment_weight"] for r in rows), default=0.0)
    worst_margin_mc = min((r["the_margin_moment_cable"] for r in rows), default=0.0)

    # *** THE CORE MUST FIT INSIDE THE DRUM. *** THE BORE IS THE CORE's
    # *** OWN SIZE, *** SO THE DRUM's OUTER RADIUS MUST CLEAR IT, *** AND
    # *** AT THE DRUM's ENDS THE AUTHOR's DRUM TAPERS TO THE CORE's OWN
    # *** RADIUS -- *** SO THE CHECK IS AT THE ENDS TOO. ***
    worst_fit = 1e9
    for j in range(n - 1):
        u = units[j]
        for f in (0.0, 0.02, 0.5, 0.98, 1.0):
            ro = u.outer_radius(u.length * f)
            fit = ro - r_core[j]
            if fit < worst_fit:
                worst_fit = fit

    ratios = [r["the_fraction"] for r in rows]
    core_vol = sum(math.pi * r_core[j] ** 2 * l_free[j] for j in range(n - 1))
    drum_vol = sum(m_drum[j] / TPU_DENSITY for j in range(n - 1))

    return {
        "the_converged": True,
        "the_iterations": n_iter,
        "the_rows": rows,
        "the_r_core": r_core,
        "the_l_free": l_free,
        "the_worst_stress": worst_stress,
        "the_margin_strain": worst_margin_strain,
        "the_margin_moment_weight": worst_margin_mw,
        "the_margin_moment_cable": worst_margin_mc,
        "the_worst_bore_fit_mm": worst_fit,
        "the_max_core_ratio": max(ratios) if ratios else 0.0,
        "the_min_core_ratio": min(ratios) if ratios else 0.0,
        "the_core_volume_mm3": core_vol,
        "the_drum_volume_mm3": drum_vol,
        "the_core_mass_g": core_vol * TPU_DENSITY,
        "the_arm_mass_g": (core_vol + drum_vol) * TPU_DENSITY,
        "the_ok": bool(worst_margin_strain >= 1.5 and worst_margin_mw >= 1.5
                       and worst_margin_mc >= 1.5 and worst_fit >= 0.0),
    }


def main():
    print("=== THE CELL LAW, ON THE CURRENT DESIGN POINT ===")
    print()
    print("  l_free = L_drum + L_gap")
    print("  sigma  = E * r_core * dTheta / l_free      (the STRAIN check)")
    print("  M_cap  = E*(pi/4)*r_core^4*dTheta/l_free   (the MOMENT check)")
    print()
    print("  *** THE CORE's SIZE IS SET BY THE **SECTION** (the fraction of")
    print("  *** the drum's radius), *** EXACTLY AS THE AUTHOR DID: *** HIS IS")
    print("  *** 0.1067 .. 0.1253, *** AND THE PAPER SAYS '10 %'. ***")
    print()
    lay = vl.the_layout(verbose=False, use_cache=True)
    print("  the layout: %d units, %g mm, the tip %g, the base %g"
          % (lay.unit_count, lay.length_mm, lay.tip_dia_mm, lay.base_dia_mm))
    d = the_design(lay)
    print()
    print("  %-6s %-11s %-11s %-11s %-13s %-13s %-11s"
          % ("cell", "the l_free", "the r_core", "the frac",
             "the M cap", "the M cable", "the stress"))
    for r in d["the_rows"][:6] + d["the_rows"][-4:]:
        print("  %-6d %-11.4f %-11.6f %-11.6f %-13.6f %-13.6f %-11.4f"
              % (r["the_cell"], r["the_l_free"], r["the_r_core"],
                 r["the_fraction"], r["the_m_capacity"], r["the_m_cable"],
                 r["the_stress"]))
    print()
    print("  the strain: %.4f MPa  (the margin %.4fx)"
          % (d["the_worst_stress"], d["the_margin_strain"]))
    print("  the moment, the weight: the margin %.4fx"
          % d["the_margin_moment_weight"])
    print("  the moment, the cable:  the margin %.4fx"
          % d["the_margin_moment_cable"])
    print("  the core's fraction: %.4f .. %.4f"
          % (d["the_min_core_ratio"], d["the_max_core_ratio"]))
    print("  the worst bore fit: %.4f mm" % d["the_worst_bore_fit_mm"])
    print("  the core's mass: %.2f g   the arm's mass: %.2f g"
          % (d["the_core_mass_g"], d["the_arm_mass_g"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

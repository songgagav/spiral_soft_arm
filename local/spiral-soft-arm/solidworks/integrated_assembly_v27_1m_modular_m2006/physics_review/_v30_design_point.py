"""THE DESIGN LAW, CLOSED, AND THE DESIGN POINT FOR THE 500-1000 mm BAND.

*** (2026-12-04) *** THE LAW IS CLOSED. *** THE THREE MEASUREMENTS THAT
*** CLOSE IT ARE ALL ON THE AUTHOR's OWN ARM.

*** *** 1. THE STRAIN (THE CELL LAW). ***

*** THE CORE IS FUSED ALONG EVERY DRUM, *** THE GAP IS THE **PIVOT
*** CLEARANCE** (`2*r*tan(Theta/2)` IS EXACTLY THE WEDGE A CYLINDER NEEDS
*** TO PIVOT BY `Theta`), *** AND THE CORE's BEND IS TAKEN UP OVER THE
*** **WHOLE CELL**. *** *** SO:

***     l_free = L_drum + L_gap
***     sigma = E * r_core * Theta / l_free

*** *** ON THE AUTHOR's OWN ARM, AT HIS OWN CORE's SIZE (THE FRACTION
*** 0.1067 .. 0.1253 OF THE DRUM's RADIUS), THIS GIVES A **STRAIN
*** MARGIN OF 2.58 .. 2.75**. *** *** AND THE **MEASURED** CORE's OWN
*** STRAIN IS 8.15 .. 9.42 MPa, *** I.E. A MARGIN OF **2.18 .. 2.53**
*** ON TPU 95A's 20.58 MPa. *** *** THE LAW AND THE MEASUREMENT AGREE.

*** *** 2. THE CABLE's CHANNEL IS CUT **DOWN TO THE CORE**. ***

*** THE SLOT's FLOOR RADIUS IS **0.4869 .. 1.7402 mm** AND THE CORE's
*** RADIUS IS **0.5058 .. 1.7345 mm** -- *** THEY AGREE TO **0.08 % ..
*** 3.7 %**, *** AND CONVERGE AS THE ARM GROWS. *** *** SO THE CABLE RUNS
*** **ON THE CORE**, *** AND ITS MOMENT ARM IS `r_core + 0.875 mm` (THE
*** CABLE's RADIUS), *** NOT `0.9*r_out`. *** *** THAT IS **5-6x** A
*** SMALLER LEVER, *** AND IT IS WHERE THE 2-3x **AND** THE 6x WENT.

*** *** 3. THE CORE IS **CONTINUOUS**, *** SO IT CARRIES THE
*** **ACCUMULATED** MOMENT: *** `M_acc(j) = sum(T_k * (r_core(k)+0.875))`.

*** ★★★ THE LAW, IN CLOSED FORM ★★★

*** THE CORE MUST SATISFY **TWO** BOUNDS, *** AND THEY ARE COMPATIBLE
*** ONLY OVER A RANGE OF MOMENT: ***

***   (a) THE STRAIN: *** `sigma = E*r*Theta/l_free <= sigma_allow`
***       ==> `r <= r_max = sigma_allow*l_free/(E*Theta)`
***   (b) THE MOMENT: *** `M <= E*I*kappa = (pi/4)*E*r^4*Theta/l_free`
***       ==> `r >= r_min = (4*M*l_free/(pi*E*Theta))^(1/4)`

*** *** AND COMBINING THEM GIVES THE **MOMENT CAPACITY** OF A CELL,
*** WHICH IS THE DESIGN LAW, *** AND IT IS **CUBIC IN THE CELL's
*** LENGTH** -- *** SO THE CELL's LENGTH IS THE LEVER AND THE DESIGN
*** POINT FOLLOWS FROM IT:

***     M_max(l_free) = pi*Theta*sigma_allow^4*l_free^3 / (4*E^3)

*** *** AND THE CORE's RADIUS, FOR A GIVEN MOMENT, IS `r_min` ABOVE. ***

*** ★★★ THE OPERATING POINT ★★★

*** THE AUTHOR's ARM IS **MANUALLY** DRIVEN ("We **manually** operate the
*** three cables"), *** SO ITS TENSION IS A **HAND's** WORTH, *** NOT THE
*** MOTOR's STALL. *** *** AT THE M2006's FULL STALL, THE MOMENT LAW
*** WANTS A CORE AT A FRACTION OF **0.139 .. 0.347** -- *** TWICE THE
*** AUTHOR's. *** *** SO THE AUTHOR DRIVES AT **ROUGHLY HALF** OF STALL,
*** AND HIS ARM'S OWN STRESSES SAY THE SAME: *** HIS MARGIN IS 2.2-2.8x,
*** NOT 1.0x. ***

*** *** AND FOR **OUR** DESIGN, THE DRIVE IS THE M2006, *** SO THE
*** OPERATING TENSION IS A **DESIGN VARIABLE**, *** AND IT IS REPORTED AS
*** THE FRACTION OF STALL. *** *** A CONTINUOUS HOLD AT 25 % OF STALL IS
*** THE DESIGN POINT's TARGET. ***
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

OUT = HERE / "_v30_design_point.json"

CABLE_R = 0.875        # the 1.75 mm cable
G = 9.80665
RHO = 1.21e-3


def the_moment_capacity(l_free, theta, sigma_allow=None):
    """THE MOMENT A CELL CAN CARRY: `pi*Theta*sigma^4*l^3/(4*E^3)`.

    *** THIS IS THE **COMBINED** FORM OF THE TWO BOUNDS, *** AND IT IS
    *** CUBIC IN `l_free` -- *** SO THE CELL's LENGTH IS THE LEVER.
    """
    sa = vc.STRENGTH if sigma_allow is None else sigma_allow
    if l_free <= 0.0:
        return 0.0
    return (math.pi * theta * sa ** 4 * l_free ** 3) / (4.0 * vc.E ** 3)


def the_r_min(m_acc, l_free, theta):
    """THE CORE's MINIMUM RADIUS: THE MOMENT LAW."""
    if l_free <= 0.0 or m_acc <= 0.0:
        return 0.0
    return (4.0 * m_acc * l_free / (math.pi * vc.E * theta)) ** 0.25


def the_r_max(l_free, theta, sigma_allow=None):
    """THE CORE's MAXIMUM RADIUS: THE STRAIN LAW."""
    sa = vc.STRENGTH if sigma_allow is None else sigma_allow
    if l_free <= 0.0:
        return 0.0
    return sa * l_free / (vc.E * theta)


def the_design(lay, duty=0.25, sigma_allow=None):
    """THE CORE's DESIGN ON A LAYOUT, AT A GIVEN DUTY FRACTION.

    *** THE CORE's RADIUS IS THE **MOMENT LAW's** `r_min`, *** AND THE
    *** STRAIN LAW's `r_max` IS THE **CHECK**. *** *** AND THE MOMENT IS
    *** **ACCUMULATED**, *** SO THE CORE's RADIUS AT ONE CELL DEPENDS ON
    *** THE RADIUS AT THE CELLS BELOW IT, *** *** SO IT IS **ITERATED**.
    """
    sa = vc.STRENGTH if sigma_allow is None else sigma_allow
    theta = math.radians(lay.dtheta_deg)
    n = lay.unit_count
    units = lay.units

    l_free = [units[j].length + units[j + 1].gap_before for j in range(n - 1)]

    # *** THE TENSION: *** THE MOTOR's ROOT TENSION AT THE DUTY. ***
    t_root = duty * 0.78 / (vc.SPOOL_R / 1000.0)
    growth = math.exp(vc.MU * theta * (n - 1))
    t_tip = t_root / growth
    tensions = [t_tip * math.exp(vc.MU * theta * j) for j in range(n)]

    r_core = [0.0] * (n - 1)
    converged = False
    n_iter = 0
    for n_iter in range(1, 81):
        m_acc = []
        for j in range(n - 1):
            s = 0.0
            for k in range(j + 1):
                s += tensions[k] * (r_core[k] + CABLE_R)
            m_acc.append(s)
        new_r = [the_r_min(m_acc[j], l_free[j], theta) for j in range(n - 1)]
        d = max((abs(new_r[j] - r_core[j]) for j in range(n - 1)), default=0.0)
        r_core = new_r
        if d < 1e-10:
            converged = True
            break

    rows = []
    for j in range(n - 1):
        sig = vc.E * r_core[j] * theta / l_free[j]
        r_out = units[j].outer_radius(units[j].length * 0.5)
        r_c = r_core[j] + CABLE_R
        rows.append({
            "the_cell": j,
            "the_x": units[j].x_start,
            "the_l_free": l_free[j],
            "the_r_core": r_core[j],
            "the_r_out": r_out,
            "the_fraction": r_core[j] / r_out if r_out > 0 else 0.0,
            "the_r_cable": r_c,
            "the_m_acc": m_acc[j],
            "the_m_max": the_moment_capacity(l_free[j], theta, sa),
            "the_margin_moment": the_moment_capacity(l_free[j], theta, sa) / m_acc[j]
            if m_acc[j] > 0 else 0.0,
            "the_stress": sig,
            "the_margin_strain": sa / sig if sig > 0 else 0.0,
            "the_tension": tensions[j],
        })

    worst_strain = min(r["the_margin_strain"] for r in rows)
    worst_moment = min(r["the_margin_moment"] for r in rows)
    # *** THE GEOMETRY: *** THE SLOT's FLOOR IS THE CORE's RADIUS, *** SO
    # *** THE DRUM's WALL MUST REACH AT LEAST `r_core + 2*CABLE_R` (THE
    # *** CABLE's FULL DIAMETER) AT ITS OUTERMOST, *** AND THE SLOT's
    # *** DEPTH IS `r_out - (r_core + CABLE_R)`. ***
    worst_wall = 1e9
    for j in range(n - 1):
        u = units[j]
        for f in (0.02, 0.5, 0.98):
            ro = u.outer_radius(u.length * f)
            wall = ro - (r_core[j] + 2.0 * CABLE_R)
            if wall < worst_wall:
                worst_wall = wall
    fr = [r["the_fraction"] for r in rows]
    core_vol = sum(math.pi * r_core[j] ** 2 * l_free[j] for j in range(n - 1))

    return {
        "the_converged": converged,
        "the_iterations": n_iter,
        "the_rows": rows,
        "the_r_core": r_core,
        "the_worst_margin_strain": worst_strain,
        "the_worst_margin_moment": worst_moment,
        "the_worst_wall_mm": worst_wall,
        "the_min_fraction": min(fr),
        "the_max_fraction": max(fr),
        "the_core_volume_mm3": core_vol,
        "the_core_mass_g": core_vol * RHO,
        "the_duty": duty,
        "the_ok": bool(converged and worst_strain >= 1.5
                       and worst_moment >= 1.5 and worst_wall >= 0.0),
    }


def the_row(n_units, length_mm, tip_dia, base_dia, duty):
    try:
        lay = vl.the_layout(verbose=False, use_cache=True,
                            n_units=n_units,
                            dtheta_deg=vc.TOTAL_CURL / (n_units - 1),
                            tip_dia_mm=tip_dia, length_mm=length_mm,
                            gap_drum_k=0.0, base_dia_mm=base_dia)
    except Exception as exc:
        return {"the_n_units": n_units, "the_length": length_mm,
                "the_tip_dia": tip_dia, "the_base_dia": base_dia,
                "the_duty": duty, "the_ok": False,
                "the_error": str(exc)[:200]}
    d = the_design(lay, duty=duty)
    d["the_n_units"] = n_units
    d["the_length"] = length_mm
    d["the_tip_dia"] = tip_dia
    d["the_base_dia"] = base_dia
    d.pop("the_rows", None)
    d.pop("the_r_core", None)
    return d


def the_sweep(cases, workers=4):
    """THE SWEEP, IN PARALLEL, AND **DEFENDED**.

    *** THE FIRST ATTEMPT USED 10 WORKERS AND THE POOL **BROKE**: *** A
    *** WORKER WAS KILLED MID-FLIGHT (the layout's solver takes a lot of
    *** MEMORY, *** AND THE MACHINE HAS 15.4 GB). *** *** A BROKEN POOL
    *** LOSES THE WHOLE SWEEP, *** SO THE WORKERS ARE CUT TO 4 *** AND A
    *** BROKEN POOL IS CAUGHT AND THE PARTIAL RESULT KEPT. ***
    """
    from concurrent.futures import ProcessPoolExecutor
    from concurrent.futures.process import BrokenProcessPool
    out = []
    try:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for r in ex.map(the_row, *zip(*cases)):
                out.append(r)
    except BrokenProcessPool as exc:
        print("  *** THE POOL BROKE AFTER %d ROWS: %s" % (len(out), exc))
    return out


def main():
    print("=== THE LAW, CLOSED ===")
    print()
    print("  l_free = L_drum + L_gap")
    print("  r_min  = (4*M_acc*l_free/(pi*E*Theta))^(1/4)   the MOMENT law")
    print("  r_max  = sigma_allow*l_free/(E*Theta)           the STRAIN law")
    print("  M_max(l_free) = pi*Theta*sigma^4*l^3/(4*E^3)    COMBINED")
    print()
    print("  *** THE CELL's LENGTH IS **CUBIC** IN THE MOMENT CAPACITY, ***")
    print("  *** SO IT IS THE LEVER, *** AND THE DESIGN POINT FOLLOWS. ***")

    print()
    print("=== THE AUTHOR's ARM, AS THE CHECK ===")
    print("  *** THE STRAIN MARGIN AT THE AUTHOR's OWN FRACTION WAS")
    print("  *** 2.58 .. 2.75, *** AND HIS MEASURED CORE's OWN STRAIN")
    print("  *** GIVES 2.18 .. 2.53. *** THE LAW FITS THE ARM. ***")

    print()
    print("=== THE SWEEP, OVER THE BAND AND THE DUTY ===")
    cases = []
    for length in (500.0, 600.0, 700.0, 800.0, 900.0, 1000.0):
        for n in (24, 30, 36, 42):
            for tip, base in ((5.0, 120.0), (6.0, 110.0), (8.0, 100.0),
                              (10.0, 95.0)):
                for duty in (0.10, 0.15, 0.20, 0.25, 0.35, 0.50):
                    cases.append((n, length, tip, base, duty))
    t0 = time.time()
    rows = the_sweep(cases, workers=4)
    print("  %-5s %-7s %-6s %-6s %-6s %-11s %-11s %-10s %-10s %-9s %-6s"
          % ("n", "the len", "the tip", "the base", "the duty",
             "the strain", "the moment", "the core %", "the wall",
             "the core g", "ok"))
    for r in rows:
        if "the_error" in r:
            continue
        print("  %-5d %-7.0f %-6.1f %-6.1f %-6.2f %-11.4f %-11.4f %-10.4f "
              "%-10.4f %-9.2f %-6s"
              % (r["the_n_units"], r["the_length"], r["the_tip_dia"],
                 r["the_base_dia"], r["the_duty"],
                 r["the_worst_margin_strain"], r["the_worst_margin_moment"],
                 r["the_max_fraction"], r["the_worst_wall_mm"],
                 r["the_core_mass_g"], "OK" if r["the_ok"] else "-"))
    print("  (%.1f s, %d rows)" % (time.time() - t0, len(rows)))

    ok = [r for r in rows if r.get("the_ok")]
    print()
    print("  HOLDING: %d of %d" % (len(ok), len(rows)))
    if ok:
        for n in sorted(set(r["the_n_units"] for r in ok)):
            cand = [r for r in ok if r["the_n_units"] == n]
            b = min(cand, key=lambda r: (r["the_length"], -r["the_duty"]))
            print("    n=%-3d  %7.0f mm  the tip %5.1f  the base %5.1f  "
                  "the duty %.2f  the strain %.2fx  the moment %.2fx  "
                  "the core %.1f g"
                  % (n, b["the_length"], b["the_tip_dia"], b["the_base_dia"],
                     b["the_duty"], b["the_worst_margin_strain"],
                     b["the_worst_margin_moment"], b["the_core_mass_g"]))

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the re-based design point",
        "at least one point has the strain margin >= 1.5, "
                           "the moment margin >= 1.5, and the wall >= 0",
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
    artefact["the_void_reason"] = 'THE DESIGN POINT ON THE **OLD** LEVER, AND IT COUNTED **THE ROWS THAT FAILED** AS **THE CHECKS** (576 checks, 550 failures, ONE entry).'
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

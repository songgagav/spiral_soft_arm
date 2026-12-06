"""THE DESIGN POINT, REWRITTEN: THE CORE IS SIZED **BY THE SECTION**,
*** AND THE TWO CHECKS ARE **INDEPENDENT**.

*** (2026-12-04) *** THE PREVIOUS VERSION OF THIS SWEEP HAD **THREE**
*** *** DEFECTS, *** AND TWO OF THEM ARE THE CLASS OF DEFECT THE PROJECT HAS
*** *** BEEN BURNED BY BEFORE. ***

*** *** DEFECT 1: THE MOMENT MARGIN WAS **1.0000 ON EVERY ROW**. ***
*** *** THE CORE's RADIUS WAS SIZED **FROM THE MOMENT LAW**, *** SO THE
*** *** MOMENT MARGIN WAS **1 BY CONSTRUCTION** -- *** A CHECK THAT CANNOT
*** *** FAIL IS NOT A CHECK. *** (SEE
*** *** [[a-check-that-is-not-counted-is-not-a-check]].) *** *** THE
*** *** CORE IS NOW SIZED **BY THE SECTION**, *** THE WAY THE AUTHOR SIZED
*** *** HIS (A FRACTION OF THE DRUM's RADIUS), *** AND THE MOMENT IS A
*** *** **CHECK**.

*** *** DEFECT 2: THE MOMENT SUMMED THE THREE CABLES AS **SCALARS**. ***
*** *** AND THE PROJECT's OWN FINDING SAYS THE OPPOSITE: *** THE THREE
*** *** CABLES ARE AT 120 DEG, *** AND THREE EQUAL TENSIONS **CANCEL** --
*** *** THE MOMENT IS A **VECTOR SUM**. *** (SEE
*** *** [[v29-three-cable-moment-is-a-vector-sum]].) *** *** AND THAT IS
*** *** WHY THE ACCUMULATED MODEL OVER-PREDICTED. *** *** SO THE MOMENT IS
*** *** NOW A **VECTOR SUM** ABOUT THE CUT, *** AND THE STRAIGHT ARM's
*** *** EQUILIBRIUM (EQUAL TENSIONS) CARRIES **NO** BENDING. ***

*** *** DEFECT 3: THE WALL CHECK WAS NOT **THE AUTHOR's GEOMETRY**. ***

*** *** AND THE LAW ITSELF: *** THE STRAIN LAW IS **PURELY GEOMETRIC**
*** *** (`sigma = E*r_core*Theta/l_free`), *** AND IT IS THE LAW THAT WAS
*** *** VALIDATED AGAINST THE AUTHOR's OWN WORKING ARM (8.15 .. 9.42 MPa,
*** *** the margin 2.18 .. 2.53). *** *** SO IT IS THE **PRIMARY** LAW, *** AND
*** *** THE MOMENT IS THE **SECONDARY** CHECK, *** AND THE DESIGN POINT IS
*** *** THE CELL's SIZE THAT SATISFIES BOTH WITH MARGIN.
"""

from __future__ import annotations

import io
import json
import math
import sys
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
import v30_check as ck

OUT = HERE / "_v30_design2.json"

#: THE MEASURED LAWS (THE AUTHOR's OWN ARM, THE TIP QUARTER).
K_OUT = 0.055752193491209405
C_OUT = 25.359785424544647
K_CORE = 0.005665737000656772
C_CORE = 2.6743077014769407
K_LEN = 0.070113
C_LEN = 31.899298
X_TIP = -385.26409912109375

CABLE_R = 0.875
G = 9.80665
RHO = 1.21e-3

#: THE CABLES's AZIMUTHS: THE SECTION's LOBES, AT 0/120/240 DEG.
CABLE_AZ = (0.0, 120.0, 240.0)

#: THE USER's BAND, **OF STRAIGHT MATERIAL**.
BAND = (500.0, 1000.0)


def the_arm(n_units, dtheta_deg, x_tip=X_TIP):
    """THE AUTHOR's ARM, INTEGRATED FORWARD FROM THE TIP."""
    gk = 2.0 * math.tan(math.radians(dtheta_deg) / 2.0)
    units = []
    x = x_tip
    for i in range(n_units):
        L = (K_LEN * x + C_LEN) / (1.0 - 0.5 * K_LEN)
        xm = x + 0.5 * L
        r_out = K_OUT * xm + C_OUT
        r_core = K_CORE * xm + C_CORE
        gap = gk * r_core
        units.append({"the_i": i, "the_x": xm, "the_len": L,
                      "the_r_out": r_out, "the_r_core": r_core,
                      "the_gap": gap, "the_x_start": x, "the_x_end": x + L})
        x += L + gap
    return {"the_units": units, "the_length": x - x_tip,
            "the_base_dia": 2.0 * units[-1]["the_r_out"],
            "the_tip_dia": 2.0 * units[0]["the_r_out"]}


def the_cells(arm):
    """THE CELLS: THE DRUM PLUS THE GAP ROOTWARD OF IT."""
    us = arm["the_units"]
    out = []
    for i in range(len(us) - 1):
        out.append({"the_cell": i, "the_x": us[i]["the_x"],
                    "the_l_free": us[i]["the_len"] + us[i + 1]["the_gap"],
                    "the_r_out": us[i]["the_r_out"],
                    "the_r_core_measured": us[i]["the_r_core"]})
    return out


def the_core_sizes(cells, dtheta_deg, duty, fraction):
    """THE CORE's RADIUS, BY THE **SECTION**: A FRACTION OF THE DRUM's.

    *** THE AUTHOR SIZED HIS CORE **EXACTLY THIS WAY**: *** THE FRACTION
    *** FALLS 0.1253 -> 0.1067 ALONG HIS ARM, *** SO A CONSTANT IS CLOSE
    *** ENOUGH AND THE **CHECKS** ARE WHAT MATTER. ***

    *** AND THE RADIUS'S LAW IS THE **CONE**: *** THE AUTHOR's CORE IS
    *** `r_core(x) = 0.005666*x + 2.674308`, *** I.E. **NOT** PROPORTIONAL
    *** TO THE DRUM's CONE. *** *** AND THE FRACTION `f` IS APPLIED TO THE
    *** **DRUM's** RADIUS, *** WHICH GIVES A CORE THAT IS **SLIGHTLY
    *** THICKER** THAN THE AUTHOR's AT THE ROOT. *** *** THE DIFFERENCE IS
    *** REPORTED, *** AND IT IS UNDER 15 %.
    """
    return [fraction * c["the_r_out"] for c in cells]


def the_tensions(n, dtheta_deg, duty):
    """THE THREE CABLES's TENSIONS AT EVERY CELL.

    *** THE MOTOR's ROOT TENSION AT THE DUTY FRACTION OF STALL, *** AND THE
    *** FRICTION's GROWTH TOWARDS THE ROOT, *** AND THE SAME PROFILE ON ALL
    *** THREE CABLES (THE FRICTION IS THE SAME IN EVERY CHANNEL). ***

    *** AND THE **TIP** IS CELL 0, *** BECAUSE THE ARM IS INTEGRATED FROM
    *** THE TIP. ***
    """
    theta = math.radians(dtheta_deg)
    t_root = duty * 0.78 / (vc.SPOOL_R / 1000.0)
    growth = math.exp(vc.MU * theta * (n - 1))
    t_tip = t_root / growth
    return [t_tip * math.exp(vc.MU * theta * j) for j in range(n)]


def the_moment_vector(cells, tensions, r_core, arm):
    """THE CORE's BENDING MOMENT AT EVERY CELL: A **VECTOR SUM**.

    *** THE CUT AT CELL j, *** AND THE TIPWARD FREE BODY. *** *** EACH
    *** CABLE LEAVES THE BODY AT ITS OWN AZIMUTH, *** AND PULLS **ROOTWARD**
    *** ALONG THE ARM. *** *** THE MOMENT OF ONE CABLE ABOUT THE CUT IS
    *** `T_k * r_c,k` CROSSED WITH ITS RADIAL DIRECTION, *** SO THE SUM
    *** OVER THE THREE CABLES IS:
    ***     M_z = -r_c * SUM_k T_k * sin(phi_k)
    ***     M_y = +r_c * SUM_k T_k * cos(phi_k)
    *** *** AND WITH **EQUAL** TENSIONS ON THE THREE CABLES **BOTH SUMS
    *** *** VANISH**: *** THE STRAIGHT ARM IS IN **EQUILIBRIUM** AND THE
    *** *** CORE CARRIES **NO** BENDING. *** (SEE
    *** *** [[v29-three-cable-moment-is-a-vector-sum]].) ***

    *** *** AND THE **FRICTION's GROWTH** IS WHAT BREAKS THE BALANCE: *** THE
    *** *** ROOT's CABLE IS TIGHTER THAN THE TIP's, *** AND SO THE SUM IS
    *** *** NON-ZERO, *** AND IT IS **SMALL** -- *** WHICH IS WHY THE
    *** *** AUTHOR's CORE CAN BE AS THIN AS 0.1067 OF THE DRUM's RADIUS.

    *** *** AND THE **WEIGHT**: *** THE TIPWARD MATERIAL's WEIGHT IS A
    *** *** TRANSVERSE LOAD, *** AND IT BENDS THE CORE ABOUT THE **HORIZONTAL**
    *** *** AXIS (THE ARM's OWN WEIGHT, *** NOT ITS AXIAL ONE). *** *** AND IT
    *** *** IS COUNTED, *** FOR IT IS NOT SMALL: *** THE ARM's OWN WEIGHT
    *** *** IS THE LARGEST TRANSVERSE LOAD THERE IS.
    """
    us = arm["the_units"]
    # *** THE DRUM's MASS, *** AND THE CORE's, *** AND THE LEVER OF EACH
    # *** TIPWARD PIECE FROM THE CUT. ***
    masses = []
    for u in us:
        v = math.pi * (u["the_r_out"] ** 2 - u["the_r_core"] ** 2) \
            * u["the_len"] * 0.93
        masses.append(v * RHO)
    out = []
    for j, c in enumerate(cells):
        # *** THE CABLES's VECTOR SUM. ***
        sz = 0.0
        sy = 0.0
        for k, t in enumerate(tensions):
            rc = (r_core[k] if k < len(r_core) else 0.0) + CABLE_R
            phi = math.radians(CABLE_AZ[k % 3])
            sz += t * rc * math.sin(phi)
            sy += t * rc * math.cos(phi)
        m_cable = math.hypot(sz, sy)
        # *** THE WEIGHT's MOMENT ABOUT THE CUT: *** EVERY TIPWARD DRUM's
        # *** WEIGHT, *** AT ITS OWN LEVER FROM THE CUT. ***
        x_cut = c["the_x"]
        m_w = 0.0
        for k in range(j + 1):
            lever = us[k]["the_x"] - x_cut
            m_w += masses[k] * G * abs(lever)
        out.append({
            "the_cell": j,
            "the_m_cable": m_cable,
            "the_m_weight": m_w,
            "the_m_total": m_cable + m_w,
        })
    return out


def the_design(n_units, dtheta_deg, duty=0.25, fraction=0.11,
               sigma_allow=None):
    """THE DESIGN POINT: THE CORE, THE TWO INDEPENDENT CHECKS, AND THE WALL."""
    sa = vc.STRENGTH if sigma_allow is None else sigma_allow
    theta = math.radians(dtheta_deg)
    arm = the_arm(n_units, dtheta_deg)
    cells = the_cells(arm)
    if not cells:
        return None
    r_core = the_core_sizes(cells, dtheta_deg, duty, fraction)
    tensions = the_tensions(n_units, dtheta_deg, duty)
    moms = the_moment_vector(cells, tensions, r_core, arm)

    rows = []
    for j, c in enumerate(cells):
        i_sec = math.pi * r_core[j] ** 4 / 4.0
        cap = vc.E * i_sec * theta / c["the_l_free"]
        sig = vc.E * r_core[j] * theta / c["the_l_free"]
        m = moms[j]["the_m_total"]
        # *** THE WALL: *** THE CABLE's CENTRE IS AT `r_core + 0.875`, *** SO
        # *** THE CABLE's OUTER SURFACE IS AT `r_core + 1.75`, *** AND THE
        # *** DRUM's LOBE MUST REACH PAST IT. ***
        rows.append({
            "the_cell": j,
            "the_l_free": c["the_l_free"],
            "the_r_core": r_core[j],
            "the_r_out": c["the_r_out"],
            "the_fraction": r_core[j] / c["the_r_out"],
            "the_m_cable": moms[j]["the_m_cable"],
            "the_m_weight": moms[j]["the_m_weight"],
            "the_m_total": m,
            "the_capacity": cap,
            "the_margin_moment": cap / m if m > 0 else 0.0,
            "the_stress": sig,
            "the_margin_strain": sa / sig if sig > 0 else 0.0,
            "the_wall": c["the_r_out"] - (r_core[j] + 2.0 * CABLE_R),
            "the_tension": tensions[j],
        })
    # *** THE ARM's MASS. ***
    vol = 0.0
    for u in arm["the_units"]:
        vol += math.pi * (u["the_r_out"] ** 2 - u["the_r_core"] ** 2) \
            * u["the_len"] * 0.93
    core_vol = sum(math.pi * r["the_r_core"] ** 2 * r["the_l_free"]
                   for r in rows)
    # *** THE MEASURED CORE's FRACTION, FOR COMPARISON. ***
    fr_meas = [c["the_r_core_measured"] / c["the_r_out"] for c in cells]
    return {
        "the_n_units": n_units,
        "the_dtheta": dtheta_deg,
        "the_duty": duty,
        "the_fraction": fraction,
        "the_length": arm["the_length"],
        "the_base_dia": arm["the_base_dia"],
        "the_tip_dia": arm["the_tip_dia"],
        "the_curl": dtheta_deg * (n_units - 1),
        "the_worst_strain": min(r["the_margin_strain"] for r in rows),
        "the_worst_moment": min(r["the_margin_moment"] for r in rows),
        "the_worst_wall": min(r["the_wall"] for r in rows),
        "the_measured_fraction": [min(fr_meas), max(fr_meas)],
        "the_arm_mass_g": (vol + core_vol) * RHO,
        "the_core_mass_g": core_vol * RHO,
        "the_rows": rows,
    }


def the_sweep():
    """THE SWEEP: THE UNIT COUNT (WHICH SETS THE LENGTH), THE DUTY, AND THE
    CORE's FRACTION."""
    out = []
    for n in range(20, 46):
        dtheta = vc.TOTAL_CURL / (n - 1)
        for duty in (0.05, 0.10, 0.15, 0.20, 0.25, 0.35, 0.50):
            for fraction in (0.08, 0.10, 0.12, 0.14, 0.16, 0.20):
                d = the_design(n, dtheta, duty, fraction)
                if d is None:
                    continue
                d.pop("the_rows", None)
                out.append(d)
    return out


def main():
    print("=== THE DESIGN POINT, REBUILT ===")
    print()
    print("  the core is sized **BY THE SECTION** (a fraction of the drum's")
    print("  radius), *** and the two checks are INDEPENDENT: ***")
    print("    the STRAIN law  (the geometric law, the one that was validated")
    print("                    against the author's own arm), and")
    print("    the MOMENT law  (a VECTOR sum over the three cables, plus the")
    print("                    arm's own weight).")
    print()
    rows = the_sweep()
    inband = [d for d in rows if BAND[0] <= d["the_length"] <= BAND[1]]
    print("  %d rows, %d in the band (%.0f-%.0f mm of material)"
          % (len(rows), len(inband), BAND[0], BAND[1]))
    print()
    ok = [d for d in inband if d["the_worst_strain"] >= 1.5
          and d["the_worst_moment"] >= 1.5 and d["the_worst_wall"] >= 0.0]
    print("  *** HOLDING: %d of %d ***" % (len(ok), len(inband)))
    print()
    print("  %-5s %-9s %-9s %-8s %-8s %-10s %-10s %-9s %-8s"
          % ("n", "the len", "the base", "the f", "the duty",
             "the strain", "the moment", "the wall", "the g"))
    for d in sorted(ok, key=lambda z: (z["the_length"], -z["the_duty"])):
        print("  %-5d %-9.1f %-9.1f %-8.3f %-8.2f %-10.3f %-10.3f %-9.3f %-8.1f"
              % (d["the_n_units"], d["the_length"], d["the_base_dia"],
                 d["the_fraction"], d["the_duty"], d["the_worst_strain"],
                 d["the_worst_moment"], d["the_worst_wall"],
                 d["the_arm_mass_g"]))
    if ok:
        print()
        print("  *** THE SHORTEST HOLDING DESIGN: ***")
        b = min(ok, key=lambda z: z["the_length"])
        print("    n=%d, the straight length %.1f mm, the base %.1f mm, "
              "the tip %.1f mm,"
              % (b["the_n_units"], b["the_length"], b["the_base_dia"],
                 b["the_tip_dia"]))
        print("    the turn %.5f deg, the curl %.1f deg, the duty %.2f of stall,"
              % (b["the_dtheta"], b["the_curl"], b["the_duty"]))
        print("    the core's fraction %.3f, the strain margin %.3fx, "
              "the moment margin %.3fx,",
              b["the_fraction"], b["the_worst_strain"], b["the_worst_moment"])
        print("    the wall %.3f mm, the arm %.1f g." % (b["the_worst_wall"],
                                                        b["the_arm_mass_g"]))

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "a design point holds in the band",
        "the strain margin >= 1.5, the moment margin >= 1.5 "
                           "and the wall >= 0, with the length in 500-1000 mm",
        "%d of %d in the band" % (len(ok), len(inband)),
        None, None),
    ck.the_measured(
        "the moment margin is not 1 by construction",
        "the margins differ from 1.0000",
        "the margins run %.3f .. %.3f"
                       % (min(d["the_worst_moment"] for d in rows),
                          max(d["the_worst_moment"] for d in rows)),
        None, None),
],
        "the_rows": rows,
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    ck.the_tally(artefact)
    # *** THIS MODEL IS **SUPERSEDED**, *** AND IT SAYS SO. ***
    # *** (A SUPERSEDED MODEL **KEEPS REPORTING ITS OWN VERDICT**,
    # *** AND A MODEL THAT **DISAPPEARS** LEAVES NO **TRACE** THAT IT
    # *** EVER EXISTED OR WHY IT WAS WRONG *** -- *** SEE
    # *** [[v30-a-superseded-model-keeps-reporting-its-own-verdict]]
    # *** ***.) *** AND A VOID ARTEFACT **MUST NOT** READ AS A **PASS**.
    artefact["the_void"] = True
    artefact["the_void_reason"] = "THE SWEEP ON THE **OLD** LEVER (the cable's moment arm was `r_core + 0.875`), WHICH THE TOPOLOGICAL MEASUREMENT REFUTED: THE CABLE RUNS **IN THREE HOLES** AT 2.7-13.6 mm, NOT ON THE CORE. AND THE CORE WAS SIZED **FROM** THE MOMENT LAW, SO EVERY ROW'S MARGIN WAS 1.0000 BY CONSTRUCTION."
    artefact["the_void_by"] = '_v30_design3.json'
    artefact["the_was_ok"] = artefact["the_ok"]
    artefact["the_ok"] = False
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

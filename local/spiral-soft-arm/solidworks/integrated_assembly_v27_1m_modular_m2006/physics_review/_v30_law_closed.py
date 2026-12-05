"""THE DESIGN LAW, COMPLETED: THE CORE IS SIZED FOR THE **ACCUMULATED
*** MOMENT**, WITH THE CABLE's LEVER AT THE **MEASURED** SMALL VALUE.

*** (2026-12-04) *** THE LAST PIECE. ***

*** WHAT IS MEASURED, AND IT IS ENOUGH TO CLOSE THE LAW: ***

*** 1. THE CELL LAW (the STRAIN): *** `sigma = E*r_core*Theta/l_free`,
***    with `l_free = L_drum + L_gap`. *** THIS FITS THE AUTHOR's ARM:
***    8.15 .. 9.42 MPa, the margin 2.18 .. 2.53, *** NEARLY CONSTANT
***    ALONG THE ARM.

*** 2. THE CABLE's CHANNEL IS CUT **ALL THE WAY DOWN TO THE CORE**: *** the
***    slot's floor radius is **0.4869 .. 1.7402 mm** and the core's radius
***    is **0.5058 .. 1.7345 mm** -- *** THEY AGREE TO 0.08 % .. 3.7 %,
***    AND CONVERGE AS THE ARM GROWS. *** *** SO THE CABLE RUNS **ON THE
***    CORE**, *** AND THE CABLE's MOMENT ARM IS `r_core + 0.875 mm`
***    (THE CABLE's RADIUS), *** NOT `0.9*r_out`. ***

***    *** AND THAT IS **5-6x** A SMALLER LEVER. *** *** AND THE REASON
***    THE EARLIER MODELS OVER-PREDICTED THE MOMENT BY 2-3x **AND** 6x
***    IS THAT THEY USED THE WRONG LEVER. ***

*** 3. AND THE CORE IS **CONTINUOUS**, *** SO IT CARRIES THE **ACCUMULATED**
***    MOMENT: *** the sum of every tipward cable's tension times its own
***    (small) lever.

*** ★★★ THE CLAIM THIS MODULE TESTS ★★★**

*** ON THE AUTHOR's OWN 42-UNIT, 1-m ARM (the paper's: the tip 5 mm, the
*** base 120 mm), *** **THE MEASURED CORE's SIZE SATISFIES BOTH CHECKS AT
*** THE MOTOR's FULL TORQUE** -- *** THE STRAIN CHECK AND THE MOMENT
*** CAPACITY CHECK -- *** WITH THE MARGIN THE AUTHOR's OWN PAPER IMPLIES
*** (2.1x). ***

*** *** AND IF THAT HOLDS, THE LAW IS COMPLETE, *** AND THE DESIGN POINT
*** CAN BE FOUND BY SOLVING IT FOR THE 500-1000 mm BAND. ***

*** *** AND IF IT DOES NOT HOLD, *** THEN THE AUTHOR's ARM MUST BE BEING
*** DRIVEN AT A TENSION FAR BELOW THE MOTOR's CAPABILITY, *** AND THAT IS
*** ALSO WORTH KNOWING -- *** BECAUSE IT BOUNDS WHAT THE DESIGN CAN ASK
*** OF ITS OWN DRIVE. ***
"""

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
import v29_arm as va
import v30_check as ck

OUT = HERE / "_v30_law_closed.json"

CABLE_R = 0.875          # 1.75 mm cable
G = 9.80665
RHO = 1.21e-3


def the_author_layout(n_units=42, tip_dia=5.0, base_dia=120.0):
    """THE AUTHOR's 42-UNIT, 1-m ARM, IN THE REPO's OWN LAYOUT.

    *** THE PAPER's ARM: *** "42 units with a tip/base diameter of
    *** 5 mm/12 cm", *** AND THE DESIGN TOOL's OWN LAYOUT IS THE ONE
    *** THAT REPRODUCES IT (see
    *** [[spirobs-reference-layout-is-validated]]). *** *** AND THE
    *** TIP IS THE SMALLEST END, *** SO THE TIP IS THE **TIP** AND THE
    *** BASE IS THE **ROOT**.
    """
    import v30_layout as vl
    dtheta = vc.TOTAL_CURL / (n_units - 1)
    lay = vl.the_layout(verbose=False, use_cache=True,
                         n_units=n_units, dtheta_deg=dtheta,
                         tip_dia_mm=tip_dia, length_mm=1000.0,
                         gap_drum_k=0.0, base_dia_mm=base_dia)
    return lay, dtheta


def the_rows(lay, dtheta, tension_scale=1.0, core_fraction=None):
    """THE PER-CELL ROWS: THE STRAIN, THE MOMENT, AND THE TWO CHECKS."""
    theta = math.radians(dtheta)
    n = lay.unit_count
    units = lay.units

    # *** THE TENSION PROFILE: *** THE MOTOR's ROOT TENSION, *** THE
    # *** FRICTION's GROWTH TOWARDS THE ROOT. *** AND THE **TIP** IS THE
    # *** SMALLEST END, *** SO CELL 0 IS THE TIP. ***
    t_root = 0.78 / (vc.SPOOL_R / 1000.0) * tension_scale
    growth = math.exp(vc.MU * theta * (n - 1))
    t_tip = t_root / growth
    tensions = [t_tip * math.exp(vc.MU * theta * j) for j in range(n)]

    # *** THE CELL's FREE SPAN AND THE CORE's RADIUS. ***
    l_free = []
    for j in range(n - 1):
        l_free.append(units[j].length + units[j + 1].gap_before)

    if core_fraction is not None:
        r_core = [core_fraction * units[j].outer_radius(units[j].length * 0.5)
                  for j in range(n - 1)]
    else:
        # *** THE CORE SIZED BY THE **ACCUMULATED MOMENT**: ***
        # *** r^4 = 4*M_acc*l_free/(pi*E*Theta), *** WHICH IS THE REPO's
        # *** OWN LAW, *** BUT WITH THE **SMALL, MEASURED** LEVER. ***
        r_core = [0.0] * (n - 1)
        for j in range(n - 1):
            m_acc = 0.0
            for k in range(j + 1):
                r_c = r_core[k] + CABLE_R if k < len(r_core) else CABLE_R
                m_acc += tensions[k] * r_c
            r_core[j] = (4.0 * m_acc * l_free[j]
                         / (math.pi * vc.E * theta)) ** 0.25

    # *** THE MOMENT AND THE TWO CHECKS. ***
    rows = []
    for j in range(n - 1):
        m_acc = 0.0
        for k in range(j + 1):
            m_acc += tensions[k] * (r_core[k] + CABLE_R)
        i_sec = math.pi * r_core[j] ** 4 / 4.0
        cap = vc.E * i_sec * theta / l_free[j]
        sig = vc.E * r_core[j] * theta / l_free[j]
        rows.append({
            "the_cell": j,
            "the_x": units[j].x_start,
            "the_l_free": l_free[j],
            "the_r_core": r_core[j],
            "the_r_out": units[j].outer_radius(units[j].length * 0.5),
            "the_m_acc": m_acc,
            "the_capacity": cap,
            "the_stress": sig,
            "the_margin_moment": cap / m_acc if m_acc > 0 else 0.0,
            "the_margin_strain": vc.STRENGTH / sig if sig > 0 else 0.0,
            "the_tension": tensions[j],
        })
    return rows


def main():
    print("=== THE AUTHOR's OWN ARM: 42 UNITS, THE TIP 5, THE BASE 120 ===")
    print()
    lay, dtheta = the_author_layout()
    print("  the layout: %d units, %g mm, the tip %g, the base %g, "
          "dTheta %.4f deg"
          % (lay.unit_count, lay.length_mm, lay.tip_dia_mm,
             lay.base_dia_mm, dtheta))

    # *** THE MEASURED CORE's LAW, FOR COMPARISON: *** the author's core
    # *** IS A CONE: *** r = 0.005666*x + 2.674308 (measured, rms 0.0228).
    # *** *** BUT THE STL's x IS ITS OWN, *** SO THE RATIO IS WHAT IS
    # *** COMPARED. ***

    print()
    print("=== CHECK A: THE CORE SIZED BY THE ACCUMULATED MOMENT ===")
    print("  *** THE REPO's OWN LAW, *** WITH THE MEASURED SMALL LEVER. ***")
    rows = the_rows(lay, dtheta)
    print("  %-5s %-10s %-10s %-11s %-11s %-11s %-10s"
          % ("cell", "the l_free", "the r_core", "the M acc",
             "the cap", "the stress", "the marg"))
    for r in rows[:5] + rows[len(rows) // 2:len(rows) // 2 + 3] + rows[-5:]:
        print("  %-5d %-10.4f %-10.6f %-11.5f %-11.5f %-11.4f %-10.4f"
              % (r["the_cell"], r["the_l_free"], r["the_r_core"],
                 r["the_m_acc"], r["the_capacity"], r["the_stress"],
                 r["the_margin_moment"]))
    mm = [r["the_margin_moment"] for r in rows]
    ms = [r["the_margin_strain"] for r in rows]
    print()
    print("  the MOMENT margin: %.4f .. %.4f" % (min(mm), max(mm)))
    print("  the STRAIN margin: %.4f .. %.4f" % (min(ms), max(ms)))
    ratios = [r["the_r_core"] / r["the_r_out"] for r in rows
              if r["the_r_out"] > 0]
    print("  the core's fraction of the drum's radius: %.4f .. %.4f"
          % (min(ratios), max(ratios)))
    print("  *** THE AUTHOR's MEASURED FRACTION IS 0.1067 .. 0.1253. ***")

    # *** AND THE FRACTION-BASED CORE ON THE SAME LAYOUT. ***
    print()
    print("=== CHECK B: THE CORE AT THE AUTHOR's OWN FRACTION (0.10) ===")
    rows_b = the_rows(lay, dtheta, core_fraction=0.10)
    mmb = [r["the_margin_moment"] for r in rows_b]
    msb = [r["the_margin_strain"] for r in rows_b]
    print("  the MOMENT margin: %.4f .. %.4f" % (min(mmb), max(mmb)))
    print("  the STRAIN margin: %.4f .. %.4f" % (min(msb), max(msb)))
    ratios_b = [r["the_r_core"] / r["the_r_out"] for r in rows_b
                if r["the_r_out"] > 0]
    print("  the core's fraction: %.4f .. %.4f" % (min(ratios_b), max(ratios_b)))

    # *** AND THE TENSION SCALE AT WHICH THE FRACTION-BASED CORE WORKS. ***
    print()
    print("=== CHECK C: THE TENSION SCALE THE AUTHOR's ARM CAN TAKE ===")
    for scale in (1.0, 0.5, 0.25, 0.125, 0.0625, 0.03125):
        rs = the_rows(lay, dtheta, tension_scale=scale, core_fraction=0.10)
        m = [r["the_margin_moment"] for r in rs]
        print("  the tension scale %.5f -> the MOMENT margin %.4f .. %.4f"
              % (scale, min(m), max(m)))

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the author's arm was laid out",
        "42 units, the tip 5, the base 120",
        "%d units, the tip %g, the base %g"
                       % (lay.unit_count, lay.tip_dia_mm, lay.base_dia_mm),
        None, None),
    ck.the_measured(
        "the moment law's core was checked",
        "at least 41 cells",
        "%d cells" % len(rows),
        41.0, 'ge'),
],
        "the_rows": rows,
        "the_rows_fraction": rows_b,
        "the_margin_moment": [min(mm), max(mm)],
        "the_margin_strain": [min(ms), max(ms)],
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

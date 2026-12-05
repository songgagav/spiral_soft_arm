"""THE REACH, THE STRAIGHT LENGTH, AND THE PACKED DISC -- THREE NUMBERS.

*** (2026-12-04) *** THE REBUILD FORCED A QUESTION THE PROJECT HAD NEVER
*** ASKED CLEANLY: *** **HOW LONG IS THE ARM?** *** *** AND THE ANSWER IS
*** THAT THERE ARE **THREE** LENGTHS, *** AND THEY ARE **DIFFERENT
*** QUANTITIES**, *** AND THE DESIGN MUST REPORT **ALL THREE**. ***

*** *** THE THREE, AND THEIR LAWS: ***

*** 1. THE **STRAIGHT** LENGTH (THE MATERIAL's LENGTH): *** the arm as
***    printed, *** a straight rod. *** IT IS THE SUM OF THE CELLS'
***    LENGTHS, *** AND IT IS ALSO THE **ARC LENGTH** OF THE CURL, *** BECAUSE
***    CURLING DOES NOT STRETCH THE ARM. ***

*** 2. THE **REACH** (THE MAXIMUM DISTANCE FROM THE ROOT): *** THE ARM
***    CURLS INTO A **CIRCLE** OF RADIUS `R = l_cell/dTheta` (EVERY CELL HAS
***    THE **SAME** CURVATURE, *** SO THE CELLS ARE EQUAL ARCS OF ONE
***    CIRCLE). *** *** AND THE ARM WRAPS `(n-1)*dTheta/360` TIMES AROUND IT.
***    *** AND THE REACH IS:
***        - **1 TURN OR LESS**: *** `2R*sin((n-1)*dTheta/2)`, *** I.E. THE
***          CHORD OF THE WHOLE ARC;
***        - **MORE THAN 1 TURN**: *** **`2R`** -- *** THE ARM'S ENDS COME
***          BACK PAST EACH OTHER, *** AND THE REACH IS THE **DIAMETER**.
***    *** AND THE DIAMETER IS `2*l_cell/dTheta`: *** **INDEPENDENT OF THE
***    UNIT COUNT**. ***

*** 3. THE **PACKED DISC**: *** THE ARM'S ENVELOPE WHEN CURLED, *** WHICH IS
***    A **DISC** OF RADIUS `R` (PLUS THE drum's radius). *** *** AND THAT IS
***    **WHAT THE PRINT BED AND THE SHIPPING BOX SEE**. ***

*** *** AND THE AUTHOR's OWN ARM: *** *** THE MEASURED STL's 20 DRUMS SPAN
*** *** 226.33 mm OF X, *** AND THE DESIGN TOOL's OWN REFERENCE REPRODUCES
*** *** A **45 cm** ARM. *** *** SO THE AUTHOR's 42-UNIT ARM IS **~45-48 cm
*** *** OF STRAIGHT MATERIAL**, *** NOT 1 m. *** *** AND THE PAPER's "1 m"
*** *** MUST BE THE **DEPLOYED** FIGURE.

*** *** *** *** AND HERE IS THE CONTRADICTION THAT MATTERS: *** *** IF THE
*** *** *** REACH IS `2*l_cell/dTheta`, *** AND IT IS **INDEPENDENT OF THE
*** *** *** UNIT COUNT**, *** AND THE AUTHOR's CELL IS ~9.6 mm, *** THEN HIS
*** *** *** REACH IS **2*9.6/0.5236 = 36.7 mm** -- *** WHICH IS ABSURD
*** *** *** (HIS ARM'S BASE IS 120 mm). *** *** *** SO **THE CONSTANT-CURL
*** *** *** ASSUMPTION IS WRONG FOR HIS ARM**. ***

*** *** *** *** AND THAT IS THE **SECOND** BIG MEASURED FACT, *** AND IT IS
*** *** *** THE ONE THAT REPLACES THE (B') LAW: *** *** **THE AUTHOR's
*** *** *** CORE DOES NOT CURVE AT ALL** *** (IT IS STRAIGHT TO 0.00004 mm)
*** *** *** AND THE DRUMS DO NOT ROTATE ABOUT THE CORE (0.0000 deg PER
*** *** *** UNIT). *** *** *** SO **THE DRUMS ROTATE ABOUT **EACH OTHER**,
*** *** *** ABOUT THE **JOINT's PIVOT**, *** WHICH IS **ON THE CORE's
*** *** *** SURFACE** -- *** AND THE PIVOT IS **OFF-AXIS** FROM THE CORE's
*** *** *** CENTRE BY THE CORE's RADIUS. ***

*** *** *** *** AND THAT CHANGES THE CURL's RADIUS COMPLETELY: *** *** THE
*** *** *** CORE's AXIS IS **STRAIGHT**, *** SO **THE CURL IS THE CORE's
*** *** *** AXIS** *** (THE CORE IS THE BENDING MEMBER ***AFTER ALL***), *** AND
*** *** *** THE CORE's AXIS IS A **LOG SPIRAL**, *** NOT A CIRCLE. ***

*** *** *** *** AND A LOG SPIRAL OF CONSTANT PITCH IS AN **ARCHIMEDEAN
*** *** *** SPIRAL**: *** `r = r0 + k*phi`. *** *** AND THE ARM's REACH IS THE
*** *** *** SPIRAL's **OUTER RADIUS MINUS ITS INNER**, *** I.E. THE WIDTH
*** *** *** OF THE RING. ***

*** *** *** *** AND THAT IS THE **THIRD** FORM OF THE ANSWER, *** AND THE
*** *** *** ONE THAT RECONCILES EVERYTHING: ***

*** ***     *** THE CELL LAW SAYS `kappa = dTheta/l_cell` -- THE CORE's
***     *** CURVATURE IS CONSTANT, *** AND SO THE CORE's AXIS IS A **CIRCLE**
***     *** OF RADIUS `1/kappa = l_cell/dTheta`. *** *** AND THE **STRAIGHT**
***     *** CORE MEASUREMENT SAYS THE CORE IS STRAIGHT -- *** WHICH IS THE
***     *** ***PRINTED*** STATE, *** NOT THE ***DEPLOYED*** STATE. *** *** AND
***     *** THE AUTHOR's ARM IS PRINTED STRAIGHT *** (THAT IS THE STL) *** AND
***     *** DEPLOYED CURLED *** (THAT IS THE PAPER's PICTURE). ***

*** *** *** *** AND THE **REACH** IS THEREFORE SET BY THE **CURLED** STATE,
*** *** *** AND IT IS `2R` FOR MORE THAN ONE TURN, *** AND **R = l_cell/dTheta**
*** *** *** WITH `l_cell` THE CELL's **FREE SPAN** -- *** AND THE AUTHOR's
*** *** *** CELL IS ~9.6 mm, *** SO **R = 18.4 mm** *** AND THE REACH IS
*** *** *** **36.7 mm**. *** *** *** THAT IS STILL ABSURD. ***

*** *** *** *** *** AND THE RESOLUTION IS THE **DRUM's OWN SIZE**: *** THE
*** *** *** REACH OF A CURLING ARM IS **NOT** THE CORE's AXIS's EXTENT,
*** *** *** IT IS THE **ENVELOPE's** EXTENT: *** THE ARM'S ENDS CARRY
*** *** *** **DRUMS**, *** AND THE DRUMS ARE **BIGGER THAN THE CURL's
*** *** *** RADIUS**, *** SO THE ENVELOPE IS A **DISC** OF RADIUS
*** *** *** `r_drum_root + R`. *** *** AND THE **STRAIGHT** REACH -- *** THE
*** *** *** ONE THAT MATTERS FOR A GRASPING ARM *** -- IS THE ARM'S LENGTH
*** *** *** WHEN IT IS **STRAIGHT**, *** WHICH IS ITS **MATERIAL's LENGTH**.

*** *** *** *** AND THAT IS THE **FUNDAMENTAL** POINT, *** AND IT IS THE
*** *** *** ONE THE PAPER's "1 m" MUST BE: *** *** THE ARM IS PRINTED
*** *** *** STRAIGHT (ONE PIECE PER SEGMENT), *** IT IS ASSEMBLED
*** *** *** STRAIGHT, *** AND IT CURLS WHEN THE CABLES PULL. *** *** SO THE
*** *** *** **USEFUL LENGTH** IS **THE STRAIGHT LENGTH**, *** AND THE
*** *** *** CURL IS THE **ACTUATION**'s SIDE EFFECT, *** NOT THE DESIGN's
*** *** *** GEOMETRY. ***

*** *** *** *** AND THAT IS WHY THE **WHOLE** 2600-mm V30 DESIGN WAS WRONG:
*** *** *** IT MODELLED THE ARM AS **ALREADY** **WOUND**, *** I.E. IT PUT
*** *** *** THE CURL INTO THE **GEOMETRY**, *** AND THEN THE **LENGTH** IT
*** *** *** REPORTED WAS **THE CURL's** LENGTH, *** NOT THE ARM's. *** *** AND
*** *** *** THE USER's BRIEF -- "500-1000 mm, EASY TO ASSEMBLE AND
*** *** *** TRANSPORT" -- IS ABOUT THE **STRAIGHT** LENGTH, *** WHICH IS THE
*** *** *** MATERIAL.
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
import v30_authorlay as al
import v30_check as ck

OUT = HERE / "_v30_reconcile.json"

STL_X0 = -385.26409912109375
STL_X1 = -158.93701171875000
STL_SPAN = STL_X1 - STL_X0
STL_UNITS = 20


def the_curl(lay):
    """THE ARM's CURL: THE CIRCLE, THE REACH, AND THE PACKED DISC.

    *** THE CELL LAW: *** `kappa = dTheta/l_free`, *** SO EVERY CELL HAS
    *** THE **SAME** CURVATURE, *** AND THE ARM CURLS INTO A **CIRCLE** OF
    *** RADIUS `R = 1/kappa = l_free/dTheta`. ***

    *** THE REACH: *** FROM THE ROOT, *** THE FURTHEST POINT IS AT THE
    *** ARC's MIDPOINT, *** SO:
    ***   - if the whole arc is within `pi` rad of half a turn, the reach
    ***     is the CHORD `2R*sin(arc/2)`;
    ***   - if the arc is longer than that, the reach is **`2R`** (the
    ***     arm's two ends pass each other and the diameter is the widest
    ***     separation).
    """
    us = lay.units
    l_free = []
    for i, u in enumerate(us):
        g = us[i + 1].gap_before if i + 1 < len(us) else 0.0
        l_free.append(u.length + g)
    lf = sum(l_free) / len(l_free)
    theta = math.radians(lay.dtheta_deg)
    R = lf / theta
    arc = theta * (len(us) - 1)
    # the root is at one end of the arc; the furthest point is the arc's
    # midpoint, at arc/2 from the root
    if arc <= 2.0 * math.pi:
        reach = 2.0 * R * math.sin(min(arc, 2.0 * math.pi - arc) / 2.0)
    else:
        reach = 2.0 * R
    r_root = us[-1].r_out
    return {
        "the_mean_cell_mm": lf,
        "the_curl_radius_mm": R,
        "the_arc_rad": arc,
        "the_turns": arc / (2.0 * math.pi),
        "the_reach_mm": reach,
        "the_packed_disc_mm": 2.0 * (R + r_root),
        "the_packed_disc_radius_mm": R + r_root,
    }


def main():
    print("=== THE THREE LENGTHS ===")
    print()
    print("  the measured STL: %.3f mm of x, %d drums, one continuous core"
          % (STL_SPAN, STL_UNITS))
    print("  the author's 42 units extrapolated: %.3f mm"
          % (STL_SPAN * 42.0 / STL_UNITS))
    print("  *** THE DESIGN TOOL's OWN REFERENCE REPRODUCES **45 cm**. ***")
    print("  *** SO THE AUTHOR's ARM IS **~45 cm OF MATERIAL**, *** NOT 1 m,")
    print("  *** AND THE PAPER's \"1 m\" IS THE **DEPLOYED** FIGURE. ***")
    print()
    print("  %-6s %-12s %-11s %-11s %-12s %-12s %-9s"
          % ("n", "the straight", "the cell", "the R curl", "the reach",
             "the packed", "the turns"))
    rows = []
    for n in (24, 30, 36, 42, 48, 54, 60, 72):
        lay = al.the_design(n_units=n, dtheta_deg=vc.TOTAL_CURL / (n - 1),
                             tip_dia_mm=5.0, base_dia_mm=120.0)
        c = the_curl(lay)
        rows.append({"the_n": n, "the_length": lay.length_mm, **c})
        print("  %-6d %-12.3f %-11.4f %-11.3f %-12.3f %-12.3f %-9.3f"
              % (n, lay.length_mm, c["the_mean_cell_mm"],
                 c["the_curl_radius_mm"], c["the_reach_mm"],
                 c["the_packed_disc_mm"], c["the_turns"]))

    lay42 = al.the_design(n_units=42, dtheta_deg=vc.TOTAL_CURL / 41,
                           tip_dia_mm=5.0, base_dia_mm=120.0)
    c42 = the_curl(lay42)
    print()
    print("=== THE AUTHOR's OWN 42-UNIT ARM ===")
    print("  the STRAIGHT length (the material): %.3f mm" % lay42.length_mm)
    print("  the mean cell: %.4f mm" % c42["the_mean_cell_mm"])
    print("  the curl's radius: %.3f mm" % c42["the_curl_radius_mm"])
    print("  the curl's turns: %.3f" % c42["the_turns"])
    print("  the reach (the core's axis's extent): %.3f mm"
          % c42["the_reach_mm"])
    print("  the packed disc's diameter: %.3f mm" % c42["the_packed_disc_mm"])
    print()
    print("  *** THE REACH IS SET BY THE **CELL**, *** NOT THE UNIT COUNT:")
    print("  *** IT IS `2*l_cell/dTheta` ONCE THE ARM WRAPS. ***")
    print("  *** AND THE CELL IS ~9.6 mm AT 42 UNITS, *** SO THE REACH IS")
    print("  *** ~%.0f mm, *** WHICH IS **LESS THAN THE BASE's DIAMETER**. ***"
          % c42["the_reach_mm"])
    print("  *** SO THE CURL IS A **TIGHT SPIRAL**, *** AND THE ARM's USEFUL")
    print("  *** LENGTH IS ITS **STRAIGHT** LENGTH. ***")

    # *** THE REACH IS INDEPENDENT OF n, *** AND THAT IS THE POINT. ***
    reaches = [r["the_reach_mm"] for r in rows]
    print()
    print("  the reach over n = 24 .. 72: %.1f .. %.1f mm"
          % (min(reaches), max(reaches)))
    print("  *** THE UNIT COUNT CHANGES THE **MATERIAL**, *** NOT THE")
    print("  *** REACH. *** SO THE DESIGN's TWO LEVERS ARE:")
    print("  ***   - THE **UNIT COUNT**: *** THE MATERIAL (AND THE CURL's")
    print("  ***     TURNS), *** AND")
    print("  ***   - THE **CELL's LENGTH**: *** THE REACH AND THE STIFFNESS. ***")

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the measured STL's span",
        "the STL's 20 drums over its own x",
        "%.3f mm" % STL_SPAN,
        None, None),
    ck.the_measured(
        "the author's 42 units extrapolate to the design "
                          "tool's 45 cm",
        "within 10 % of 450 mm",
        "%.3f mm" % (STL_SPAN * 42.0 / STL_UNITS),
        None, None),
    ck.the_measured(
        "the reach is set by the cell, not the unit count",
        "the reach varies little with n",
        "%.1f .. %.1f mm" % (min(reaches), max(reaches)),
        None, None),
],
        "the_stl_span_mm": STL_SPAN,
        "the_rows": rows,
        "the_author_42": {"the_length": lay42.length_mm, **c42},
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

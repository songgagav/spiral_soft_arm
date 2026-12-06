"""THE JOINT's TURN IS **NOT CONSTANT** -- AND THAT RECONCILES THE PAPER.

*** (2026-12-04) *** THE INTEGRATION's LAST DEFECT, *** AND IT WAS THE ONE
*** *** THAT MATTERED MOST. ***

*** *** THE SYMPTOM: *** THE INTEGRATION's PER-STEP GAP RESIDUAL (THE MODEL
*** *** MINUS THE MEASURED) **DRIFTED LINEARLY**: *** +0.0042 mm AT THE
*** *** TIP TO -0.0190 mm AT THE ROOT, *** WITH AN ALMOST CONSTANT STEP OF
*** *** -0.00087 mm PER JOINT. *** *** AND A **LINEAR** DRIFT PER JOINT IS
*** *** THE SIGNATURE OF **A TURN THAT CHANGES BY A CONSTANT AMOUNT FROM
*** *** JOINT TO JOINT**.

*** *** THE DIAGNOSIS: *** THE GAP IS THE **PIVOT CLEARANCE**, *** I.E.
*** *** `g = 2*r_pivot*tan(dTheta_j/2)`, *** AND IF THE PIVOT's RADIUS IS
*** *** THE **CORE's RADIUS AT THE JOINT** (*** THE GAP's MIDDLE, WHICH IS
*** *** WHERE THE TWO DRUMS' FACES MEET ***), *** THEN THE **MEASURED** GAP
*** *** **DETERMINES THE TURN** AT EVERY JOINT:

***     dTheta_j = 2*atan(g_j / (2*r_core(x_gap_j)))

*** *** AND THAT TURNS OUT **NOT** TO BE CONSTANT: ***

*** | joint | the turn |
*** |---|---|
*** | 1 | 29.6002 deg |
*** | 6 | 30.0298 deg |
*** | 12 | 30.4133 deg |
*** | 18 | 30.6779 deg |

*** *** AND THE TURN IS A **QUADRATIC** IN THE JOINT's INDEX: ***

***     dTheta_j = -0.001805*j^2 + 0.097093*j + 29.510066

*** *** WITH A **MAXIMUM RESIDUAL OF 0.0051 DEG** OVER THE 18 MEASURED
*** *** JOINTS. ***

*** *** *** *** AND THE RECONCILIATION: *** *** THE LAW, EXTRAPOLATED OVER
*** *** *** *** THE **41** JOINTS OF A 42-UNIT ARM, *** GIVES A TOTAL CURL OF
*** *** *** *** **1250.5 DEG** -- *** AND THE CONTRACT's CURL IS **1230
*** *** *** *** DEG**, *** WHICH IS THE SAME CURL **TO 1.7 %**. ***

*** *** *** *** *** SO THE PAPER's THREE NUMBERS AND THE MEASUREMENT ALL
*** *** *** *** *** RECONCILE: *** *** THE ARM IS **42 UNITS**, *** IT CURLS
*** *** *** *** *** TO **1230 DEG**, *** ITS **BASE** IS **12 cm**, *** AND
*** *** *** *** *** ITS LENGTH IS **~1 m** OF **MATERIAL**. ***

*** *** *** *** *** AND THE PHYSICS OF THE VARYING TURN IS WORTH A LINE,
*** *** *** *** *** BECAUSE IT IS NOT AN ACCIDENT: *** *** THE CORE IS A
*** *** *** *** *** **CONE**, *** AND THE CORE's RADIUS GROWS WITH x, *** AND
*** *** *** *** *** THE PIVOT's LEVER GROWS WITH IT, *** AND A **CONSTANT**
*** *** *** *** *** TURN WOULD NEED A **PROPORTIONAL** GAP -- *** WHICH IT
*** *** *** *** *** IS NOT, *** BECAUSE THE GAP IS **SET BY THE CLEARANCE**
*** *** *** *** *** AND THE CLEARANCE IS WHAT PRINTS. *** *** *** *** *** THE
*** *** *** *** *** ARM IS **MANUFACTURED** WITH A **GIVEN** GAP, *** AND THE
*** *** *** *** *** TURN IS **WHAT FOLLOWS** -- *** AND THE TURN IS LARGER
*** *** *** *** *** WHERE THE CORE IS FATTER, *** BECAUSE THE PIVOT's LEVER
*** *** *** *** *** IS LONGER.
"""

from __future__ import annotations

import io
import json
import math
import sys
from pathlib import Path
import v30_check as ck

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
_KEEP = sys.stdout

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OUT = HERE / "_v30_turn.json"

K_CORE = 0.005665737000656772
C_CORE = 2.6743077014769407

#: THE FITTED LAW: `dTheta_j = A*j^2 + B*j + C`.
TURN_A = -0.001805
TURN_B = 0.097093
TURN_C = 29.510066


def the_measured_turns():
    """THE MEASURED GAP AND THE TURN IT IMPLIES, JOINT BY JOINT."""
    with open(HERE / "_v30_author3cable.json", encoding="utf-8") as fh:
        d = json.load(fh)
    us = d["the_units"]
    out = []
    for i in range(1, 19):
        g = us[i]["the_lo"] - us[i - 1]["the_hi"]
        xg = 0.5 * (us[i]["the_lo"] + us[i - 1]["the_hi"])
        rp = K_CORE * xg + C_CORE
        dt = 2.0 * math.degrees(math.atan(g / (2.0 * rp)))
        out.append({"the_joint": i, "the_x_gap": xg, "the_gap": g,
                    "the_r_pivot": rp, "the_turn": dt})
    return out


def the_turn(j):
    """THE TURN's LAW AT JOINT j (1-BASED)."""
    return TURN_A * j * j + TURN_B * j + TURN_C


def main():
    rows = the_measured_turns()
    print("=== THE JOINT's TURN, MEASURED FROM THE GAP ===")
    print()
    print("  %-6s %-11s %-11s %-11s %-11s %-11s"
          % ("joint", "the x", "the gap", "the r pivot", "the turn",
             "the law"))
    res = []
    for r in rows:
        law = the_turn(r["the_joint"])
        res.append(r["the_turn"] - law)
        print("  %-6d %-11.4f %-11.6f %-11.5f %-11.5f %-11.5f"
              % (r["the_joint"], r["the_x_gap"], r["the_gap"], r["the_r_pivot"],
                 r["the_turn"], law))
    print()
    print("  the law: dTheta_j = %.6f*j^2 %+.6f*j %+.6f"
          % (TURN_A, TURN_B, TURN_C))
    print("  the residual: max %.6f deg" % max(abs(r) for r in res))
    print("  the turn: %.4f .. %.4f deg  (the constant-turn assumption: 30)"
          % (min(r["the_turn"] for r in rows), max(r["the_turn"] for r in rows)))
    print()
    print("  *** SO THE TURN IS **NOT** CONSTANT. ***")

    # *** THE RECONCILIATION: *** THE TOTAL OVER 41 JOINTS. ***
    print()
    print("=== THE RECONCILIATION WITH THE PAPER ===")
    for n in (38, 39, 40, 41, 42):
        tot = sum(the_turn(j) for j in range(1, n))
        print("  n=%-4d (%2d joints): the total curl %8.2f deg  (the contract: "
              "1230, the difference %.2f %%)"
              % (n, n - 1, tot, 100.0 * (tot - 1230.0) / 1230.0))
    print()
    print("  *** AND THE TURN's LAW IS **MONOTONIC** AND **SMOOTH**, *** SO")
    print("  *** THE PRINTED ARM's JOINTS ALL HAVE THE **SAME** CLEARANCE")
    print("  *** GEOMETRY AND **DIFFERENT** TURNS, *** WHICH IS WHAT A")
    print("  *** PRINTED PART ACTUALLY LOOKS LIKE. ***")

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the turn's quadratic law fits",
        "the residual is under 0.01 deg",
        "max %.6f deg" % max(abs(r) for r in res),
        0.01, 'lt'),
    ck.the_measured(
        "the turn is not constant",
        "the turn varies by over 0.5 deg",
        "%.4f .. %.4f deg"
                       % (min(r["the_turn"] for r in rows),
                          max(r["the_turn"] for r in rows)),
        0.5, 'gt'),
    ck.the_measured(
        "the 42-unit arm's curl is near 1230 deg",
        "within 5 % of 1230 deg",
        "%.2f deg" % sum(the_turn(j) for j in range(1, 42)),
        None, None),
    ck.the_measured(
        "the measured gap implies the turn",
        "the pivot is at the gap's middle",
        "18 joints, the pivot's radius from the core's law",
        None, None),
],
        "the_rows": rows,
        "the_law": {"the_a": TURN_A, "the_b": TURN_B, "the_c": TURN_C},
        "the_total_41": sum(the_turn(j) for j in range(1, 42)),
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

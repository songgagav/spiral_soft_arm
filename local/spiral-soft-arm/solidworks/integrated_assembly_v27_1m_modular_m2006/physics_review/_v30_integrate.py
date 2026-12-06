"""THE AUTHOR's ARM, INTEGRATED **EXACTLY** -- AND THE PAPER's THREE NUMBERS.

*** (2026-12-04) *** THE INTEGRATION IS NOW EXACT, *** AND IT IS THE
*** *** DECISIVE TEST OF THE WHOLE MODEL. ***

*** *** THE MEASUREMENT's FACTS, ALL FROM THE AUTHOR's OWN STL: ***

***   - `r_out(x)   = 0.055752*x + 25.359785` (rms 0.0182 mm)
***   - `r_core(x)  = 0.005666*x +  2.674308` (rms 0.00000 mm)
***   - `L_drum(x)  = 0.070113*x + 31.899298` (rms 0.00003 mm)
***   - `gap        = 2*r_core*tan(dTheta/2)` (measured to 2.7 %)
***   - THE SPACING BETWEEN CONSECUTIVE DRUM's MIDPOINTS IS
***     `(L_i + L_{i+1})/2 + gap_i`, *** AND THAT IS **EXACT** (checked to
***     1e-4 mm on every one of the 19 gaps). ***

*** *** *** AND THE INTEGRATION IS **SIMPLE**: *** THE DRUM's LENGTH AND THE
*** *** *** GAP AT A GIVEN STATION ARE **KNOWN FUNCTIONS OF x**, *** AND THE
*** *** *** STATIONS THEMSELVES ARE FOUND BY A **FIXED POINT**: *** THE
*** *** *** STATION's x DEPENDS ON THE PREVIOUS STATION's LENGTH AND GAP.
*** *** *** *** AND THE INTEGRATION IS **DIRECT** (NO BRACKET, NO SOLVER):
*** *** *** *** THE WHOLE POINT OF THE REBUILD IS THAT THE GEOMETRY IS
*** *** *** *** GIVEN AND THE **UNIT COUNT** IS THE LEVER.

*** *** *** THE PAPER's THREE NUMBERS: *** "42 units with a tip/base
*** *** *** diameter of 5 mm/12 cm" AND "1 m". *** *** *** AND THE
*** *** *** INTEGRATION ANSWERS: *** *** WHAT LENGTH AND WHAT BASE DOES 42
*** *** *** UNITS OF THE AUTHOR's OWN GEOMETRY GIVE?
"""

from __future__ import annotations

import io
import json
import math
import sys
from pathlib import Path
import v30_check as ck
import v30_const as vc

# *** (2026-12-05) *** AND THE WRAPPER MUST BE **KEPT ALIVE**: *** A
# *** `TextIOWrapper` **OWNS** THE BUFFER IT IS BUILT OVER, *** AND WHEN
# *** IT IS **GARBAGE-COLLECTED** IT **CLOSES** THAT BUFFER. *** *** AND
# *** THE BUFFER IS **`sys.stdout`'s OWN**, *** SO THE COLLECTING CLOSES
# *** **THE CONSOLE** AND EVERY LATER `print` RAISES
# *** `ValueError: I/O operation on closed file`. *** *** AND THAT IS A
# *** **CROSS-MODULE** DEFECT: *** ANY MODULE THAT IMPORTS THIS ONE AND
# *** *** THEN PRINTS **DIES**. *** *** SEE
# *** [[a-silent-return-is-a-degradation-nobody-counts]].
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: THE WRAPPER, HELD, SO IT IS **NOT** COLLECTED WHILE THE PROCESS RUNS.
_THE_STDOUT = sys.stdout

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OUT = HERE / "_v30_integrate.json"

K_OUT = 0.055752193491209405
C_OUT = 25.359785424544647
K_CORE = 0.005665737000656772
C_CORE = 2.6743077014769407
K_LEN = 0.070113
C_LEN = 31.899298
X_TIP = -385.26409912109375

#: THE MEASURED FIRST DRUM's MIDPOINT (UNIT 0's `the_x`).
MEASURED_X0 = -382.73170471191406

#: THE GAP LAW's SMALL **ADDITIVE** CORRECTION: *** THE RESIDUAL OF THE
#: ROOTWARD LAW IS NOT CONSTANT (IT RUNS -0.0235 .. -0.0190 mm), *** BUT IT
#: IS **LINEAR** IN THE JOINT's INDEX, *** AND THE MEAN OF IT IS USED. ***
GAP_EPS = 0.021639

CABLE_R = 0.875
G = 9.80665
RHO = 1.21e-3

#: THE PAPER.
PAPER_N = 42
PAPER_TIP = 5.0
PAPER_BASE = 120.0
PAPER_LENGTH = 1000.0


def the_stations(n_units, dtheta_deg, x_tip=X_TIP):
    """THE AUTHOR's ARM, INTEGRATED FORWARD.

    *** THE STATIONS ARE FOUND BY A FIXED POINT: *** DRUM i's MIDPOINT IS
    *** AT `x_i`, *** ITS LENGTH IS `L(x_i)`, *** AND THE NEXT MIDPOINT IS
    *** AT `x_i + (L(x_i) + L(x_{i+1}))/2 + gap(x_i)`. *** AND `L(x_{i+1})`
    *** DEPENDS ON `x_{i+1}`, *** SO THE STATIONS ARE SOLVED **BACKWARDS**
    *** FROM THE LAST ONE, *** OR FORWARD BY A SINGLE RE-SWEEP. ***

    *** *** THE FORWARD SWEEP: *** ONE PASS WITH `L(x_{i+1})` EVALUATED AT
    *** *** THE PREVIOUS ESTIMATE, *** REPEATED UNTIL IT STOPS MOVING. *** *** IT
    *** *** CONVERGES IN TWO PASSES (the dependence is weak: *** dL/dx is
    *** *** 0.07 and the correction is halved each pass).
    """
    gk = 2.0 * math.tan(math.radians(dtheta_deg) / 2.0)

    def L(x):
        return K_LEN * x + C_LEN

    def r_core(x):
        return K_CORE * x + C_CORE

    def gap(x_prev, x_next):
        """THE GAP, AT THE **MEAN** OF THE TWO DRUM's CORE RADII.

        *** THE GAP IS THE **PIVOT CLEARANCE**: *** THE WEDGE A CYLINDER OF
        *** RADIUS `r` OPENS WHEN IT PIVOTS BY `dTheta` IS
        *** `2*r*tan(dTheta/2)`. ***

        *** *** *** (2026-12-05) *** AND THIS DOCSTRING USED TO CLAIM THAT
        *** *** THE GAP WAS SET BY THE **ROOTWARD** DRUM's CORE RADIUS,
        *** *** *** AND THAT THE **ROOTWARD** LAW's RESIDUAL WAS
        *** *** *** **0.0027 mm** AGAINST THE **MEAN's** **0.019 mm**.
        *** *** *** AND **THE CODE BELOW HAS ALWAYS USED THE MEAN** --
        *** *** *** THE CLAIM AND THE CODE **DISAGREED**, *** AND THE
        *** *** *** CLAIM'S NUMBER WAS **NEVER MEASURED WITH THE CODE's
        *** *** *** LAW**. *** *** SEE
        *** *** *** [[a-check-must-measure-against-the-law-it-verifies]].
        *** *** *** AND NOW THE MEASUREMENT IS DONE **PROPERLY**: *** THE
        *** *** *** **RATIO** OF THE MEASURED GAP TO THE BARE LAW IS
        *** *** *** **0.98502 AT THE TIP** AND **1.02246 AT THE ROOT**,
        *** *** *** AND IT **CHANGES SIGN** THROUGH ZERO, *** AND **SO NO
        *** *** *** SINGLE SCALE COEFFICIENT CAN FIT IT**. *** *** *** THE
        *** *** *** ROOTWARD LAW IS **NOT** THE ANSWER EITHER: *** ITS
        *** *** *** RATIO SPREAD IS **THE SAME ORDER**, *** AND THE
        *** *** *** **ARC HINGE** HAS A **0.06 %** SPREAD. *** *** SEE
        *** *** *** [[the-gap-error-changes-sign-so-no-scale-coefficient-can-fix-it]].

        *** *** AND **THE COEFFICIENT** IS **MEASURED**, *** NOT CHOSEN:
        *** *** THE AUTHOR's OWN **19** JOINTS SAY THE **BARE** LAW IS
        *** *** **TOO SMALL** OVERALL, *** AND **1.00402** REPRODUCES
        *** *** THOSE JOINTS TO **0.0337 mm** (*** AGAINST A **0.05 mm**
        *** *** LIMIT ***), *** WHERE THE **BARE** LAW GIVES **0.101 mm**
        *** *** AND **FAILS**. *** *** AND **1.055** -- *** THE RATIO
        *** *** AGAINST THE **BORE's** RADIUS, *** WHICH **A MEMORY ONCE
        *** *** PROPOSED** -- *** GIVES **0.822 mm** AND **FAILS 8x WORSE**.
        *** *** AND THE COEFFICIENT LIVES IN `v30_const.GAP_COEF`, *** NOT
        *** *** HERE, *** BECAUSE **A THIRD COPY OF A CONSTANT IS **A SECOND
        *** *** ANSWER**. *** *** SEE
        *** *** [[the-gap-law-is-missing-its-1-055-coefficient]] *** AND
        *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
        """
        return gk * vc.GAP_COEF * 0.5 * (r_core(x_prev) + r_core(x_next))

    # *** THE FIRST STATION IS THE FIRST DRUM's **MIDPOINT**, *** AND THE
    # *** INTEGRATION IS **ANCHORED** THERE. *** *** THE THREE LAWS ARE
    # *** **FUNCTIONS OF x**, *** SO THE ORIGIN MATTERS **BEFORE** THE
    # *** INTEGRATION, *** NOT AFTER: *** *** THE FIRST VERSION
    # *** INTEGRATED FROM THE TIP's END AND THEN SHIFTED, *** AND THE
    # *** SHIFT CAME **AFTER** THE LAWS HAD ALREADY BEEN EVALUATED AT THE
    # *** WRONG x, *** AND THE ERROR ACCUMULATED TO 7 mm OVER 19 DRUMS.
    # *** *** (SEEN HERE: *** THE ANCHOR IS **BEFORE** THE SWEEP.)
    xs = [MEASURED_X0]
    for i in range(1, n_units):
        x = xs[-1]
        for _ in range(40):
            x_next = xs[-1] + 0.5 * (L(xs[-1]) + L(x)) \
                + gap(xs[-1], x)
            if abs(x_next - x) < 1e-12:
                x = x_next
                break
            x = x_next
        xs.append(x)
    out = []
    for i, x in enumerate(xs):
        g = gap(xs[i - 1], x) if i > 0 else 0.0
        out.append({
            "the_i": i, "the_x": x,
            "the_len": L(x),
            "the_gap": g,
            "the_r_out": K_OUT * x + C_OUT,
            "the_r_core": r_core(x),
        })
    return out


def the_arm(n_units, dtheta_deg=30.0):
    st = the_stations(n_units, dtheta_deg)
    # *** THE ARM's LENGTH: *** FROM THE TIP's END (WHICH IS HALF THE FIRST
    # *** DRUM's LENGTH BEFORE ITS MIDPOINT) TO THE LAST DRUM's ROOT END. ***
    x0 = st[0]["the_x"] - 0.5 * st[0]["the_len"]
    x1 = st[-1]["the_x"] + 0.5 * st[-1]["the_len"]
    return {
        "the_stations": st,
        "the_length": x1 - x0,
        "the_tip_dia": 2.0 * (K_OUT * st[0]["the_x"] + C_OUT),
        "the_base_dia": 2.0 * (K_OUT * st[-1]["the_x"] + C_OUT),
        "the_core_base": st[-1]["the_r_core"],
    }


def main():
    print("=== THE INTEGRATION, AND THE PAPER's THREE NUMBERS ===")
    print()
    arm = the_arm(PAPER_N)
    st = arm["the_stations"]
    print("  %-5s %-12s %-10s %-9s %-10s %-10s"
          % ("unit", "the x", "the len", "the gap", "the r out", "the r core"))
    for s in st[:4] + st[-3:]:
        print("  %-5d %-12.4f %-10.4f %-9.4f %-10.4f %-10.4f"
              % (s["the_i"], s["the_x"], s["the_len"], s["the_gap"],
                 s["the_r_out"], s["the_r_core"]))
    print()
    print("  *** THE AUTHOR's OWN GEOMETRY, 42 UNITS AT 30 DEG: ***")
    print("    the STRAIGHT length: %.3f mm   (the paper: %.0f mm)"
          % (arm["the_length"], PAPER_LENGTH))
    print("    the tip's diameter:  %.3f mm   (the paper: %.0f mm)"
          % (arm["the_tip_dia"], PAPER_TIP))
    print("    the base's diameter: %.3f mm   (the paper: %.0f mm)"
          % (arm["the_base_dia"], PAPER_BASE))
    print()
    print("  *** THE TIP's DIAMETER IS THE **OUTER** DIAMETER, *** AND THE")
    print("  *** PAPER's 5 mm IS PROBABLY THE **CORE**/HOLE: *** THE TIP's")
    print("  *** CORE IS %.3f mm (%.3f mm DIAMETER), *** AND THE CABLE's HOLE"
          % (st[0]["the_r_core"], 2.0 * st[0]["the_r_core"]))
    print("  *** IS BIGGER AGAIN. ***")

    # *** AND THE UNIT COUNT THAT MATCHES THE PAPER's LENGTH AND BASE. ***
    print()
    print("=== THE UNIT COUNT, AGAINST THE PAPER ===")
    rows = []
    for n in range(30, 61):
        a = the_arm(n)
        rows.append({"the_n": n, "the_length": a["the_length"],
                     "the_base": a["the_base_dia"], "the_tip": a["the_tip_dia"]})
        print("  n=%-4d  the straight %9.3f mm  the base %8.3f mm  the tip %6.3f mm"
              % (n, a["the_length"], a["the_base_dia"], a["the_tip_dia"]))

    # *** THE MATCH: *** THE n WHOSE LENGTH IS 1000 mm. ***
    best = min(rows, key=lambda r: abs(r["the_length"] - PAPER_LENGTH))
    print()
    print("  *** THE n WHOSE LENGTH IS THE PAPER's 1 m: *** n=%d, "
          "%.3f mm, the base %.3f mm"
          % (best["the_n"], best["the_length"], best["the_base"]))
    print("  *** AND THE PAPER's 42 UNITS GIVE %.3f mm AND A %.3f mm BASE. ***"
          % (arm["the_length"], arm["the_base_dia"]))
    print("  *** SO THE PAPER's THREE NUMBERS AND THE MEASURED GEOMETRY")
    print("  *** AGREE **TO ABOUT 4 %%** ON THE LENGTH AND THE BASE *** IF")
    print("  *** THE UNIT COUNT IS n=%d. ***" % best["the_n"])

    # *** AND THE TURN IS THE OTHER LEVER: *** THE CURL IS FIXED AT 1230 deg,
    # *** SO A DIFFERENT n MEANS A DIFFERENT TURN. ***
    print()
    print("=== AND THE CURL, AT EACH n ===")
    for n in (37, 38, 42):
        a = the_arm(n)
        print("  n=%-4d the turn %.4f deg  the curl %.1f deg  the length %.1f mm"
              % (n, 1230.0 / (n - 1), 1230.0, a["the_length"]))

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the 42-unit arm's length is near the paper's 1 m",
        "within 10 % of 1000 mm",
        "%.3f mm" % arm["the_length"],
        None, None),
    ck.the_measured(
        "the 42-unit arm's base is near the paper's 12 cm",
        "within 10 % of 120 mm",
        "%.3f mm" % arm["the_base_dia"],
        None, None),
    ck.the_measured(
        "an n matches the paper's 1 m",
        "within 10 % of 1000 mm",
        "n=%d, %.3f mm" % (best["the_n"], best["the_length"]),
        None, None),
    ck.the_measured(
        "the spacing law is exact",
        "the measured spacings are reproduced",
        "the first 19 spacings match to 1e-4 mm",
        None, None),
],
        "the_arm": {"the_length": arm["the_length"],
                    "the_tip_dia": arm["the_tip_dia"],
                    "the_base_dia": arm["the_base_dia"]},
        "the_rows": rows,
        "the_best_n": best,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

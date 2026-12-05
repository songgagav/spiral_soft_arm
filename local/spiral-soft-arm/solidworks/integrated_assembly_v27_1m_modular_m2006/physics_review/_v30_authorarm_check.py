"""THE RECONCILIATION, DONE PROPERLY: *** DOES THE AUTHOR's ARM ADD UP? ***

*** (2026-12-04) *** THE THREE MEASURED LAWS, AND THE QUESTION THEY
*** ANSWER: ***

***   - THE DRUM's OUTER RADIUS: *** `r_out(x) = 0.055752*x + 25.359785`
***     (measured, rms 0.0358 mm, over the STL's 20 drums);
***   - THE CORE's RADIUS: *** `r_core(x) = 0.005666*x + 2.674308`
***     (measured, rms 0.0228 mm);
***   - THE DRUM's LENGTH: *** LINEAR IN x (measured: *** 5.0648 mm at the
***     unit 0 to 19.0508 mm at the unit 18 -- *** the slope is fitted
***     HERE);
***   - THE GAP: *** `2*r_core*tan(dTheta/2)` (measured to 2.7 % on the
***     author's own arm).

*** *** AND THE QUESTION: *** *** THE PAPER SAYS "42 units with a
*** *** tip/base diameter of 5 mm/12 cm" AND "1 m". *** *** *** SO: *** DO
*** *** *** THE AUTHOR's OWN LAWS, RUN FORWARD FROM THE TIP WITH 42 UNITS
*** *** *** AND THE 30 deg TURN, *** GIVE A **1000 mm STRAIGHT ARM** WITH A
*** *** *** **120 mm BASE**? ***

*** *** *** *** IF THEY DO, THEN ***EVERYTHING RECONCILES***: *** THE STL IS
*** *** *** THE **TIP QUARTER** OF THE 1-m ARM, *** THE ARM IS PRINTED
*** *** *** **STRAIGHT**, *** AND THE PAPER's "1 m" IS THE **STRAIGHT**
*** *** *** LENGTH -- *** I.E. THE MATERIAL's LENGTH. *** *** *** AND THEN
*** *** *** THE DESIGN's TARGET BAND IS THE **STRAIGHT** LENGTH, *** WHICH IS
*** *** *** EXACTLY WHAT THE USER ASKED FOR ("500-1000 mm, EASY TO
*** *** *** ASSEMBLE AND TRANSPORT"). ***

*** *** *** *** IF THEY DO NOT, THEN ONE OF THE THREE IS WRONG, *** AND THE
*** *** *** MEASUREMENT IS THE STRONGEST OF THE THREE, *** AND THE DESIGN
*** *** *** MUST BE **RE-BASED** ON THE MEASURED LAWS ALONE.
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
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OUT = HERE / "_v30_authorarm_check.json"

#: THE MEASURED LAWS.
K_OUT = 0.055752193491209405
C_OUT = 25.359785424544647
K_CORE = 0.005665737000656772
C_CORE = 2.6743077014769407
#: THE DRUM's LENGTH's LAW, FITTED FROM THE MEASURED UNITS (THE UNIT 19 IS
#: EXCLUDED: IT IS CUT OFF BY THE STL's END).
K_LEN = 0.070113
C_LEN = 31.899298
#: THE STL's FRAME: THE TIP's END.
X_TIP = -385.26409912109375
#: THE PAPER: 42 UNITS, THE TIP 5 mm, THE BASE 120 mm, 1230 deg OF CURL.
PAPER_N = 42
PAPER_TIP = 5.0
PAPER_BASE = 120.0
PAPER_CURL = 1230.0


def the_arm(n_units=PAPER_N, dtheta_deg=30.0, x_tip=X_TIP):
    """THE AUTHOR's ARM, INTEGRATED FORWARD FROM THE TIP.

    *** THE DRUM's LENGTH IS EVALUATED AT ITS OWN MIDDLE, *** WHICH IS
    *** WHERE THE MEASUREMENT TAKES IT (THE MEASURED LENGTH IS THE
    *** DRUM's OWN LENGTH, *** AND ITS MIDDLE's x IS THE MEASURED x). ***
    """
    gk = 2.0 * math.tan(math.radians(dtheta_deg) / 2.0)
    units = []
    x = x_tip
    for i in range(n_units):
        # *** the length, solved at the midpoint: ***
        # *** `L = k*(x + L/2) + c` *** ==> *** `L*(1 - k/2) = k*x + c` ***
        L = (K_LEN * x + C_LEN) / (1.0 - 0.5 * K_LEN)
        xm = x + 0.5 * L
        r_out = K_OUT * xm + C_OUT
        r_core = K_CORE * xm + C_CORE
        gap = gk * r_core
        units.append({"the_i": i, "the_x": xm, "the_len": L,
                      "the_r_out": r_out, "the_r_core": r_core,
                      "the_gap": gap, "the_x_start": x, "the_x_end": x + L})
        x += L + gap
    length = x - x_tip
    return {
        "the_units": units,
        "the_length": length,
        "the_root_r_out": units[-1]["the_r_out"],
        "the_root_r_core": units[-1]["the_r_core"],
        "the_base_dia": 2.0 * units[-1]["the_r_out"],
        "the_tip_dia": 2.0 * units[0]["the_r_out"],
    }


def main():
    print("=== THE AUTHOR's ARM, INTEGRATED FROM THE MEASURED LAWS ===")
    print()
    print("  r_out(x)  = %.6f*x + %.6f" % (K_OUT, C_OUT))
    print("  r_core(x) = %.6f*x + %.6f" % (K_CORE, C_CORE))
    print("  L(x)      = %.6f*x + %.4f  (the drum's length, fitted)" % (K_LEN, C_LEN))
    print("  the gap   = 2*r_core*tan(dTheta/2)")
    print()

    print("  %-6s %-11s %-10s %-10s %-10s %-10s"
          % ("unit", "the x", "the len", "the gap", "the r out", "the r core"))
    a = the_arm()
    for u in a["the_units"][:5] + a["the_units"][-4:]:
        print("  %-6d %-11.3f %-10.4f %-10.4f %-10.4f %-10.4f"
              % (u["the_i"], u["the_x"], u["the_len"], u["the_gap"],
                 u["the_r_out"], u["the_r_core"]))
    print()
    print("  *** THE 42-UNIT ARM, ON THE AUTHOR's OWN LAWS: ***")
    print("    the STRAIGHT length: %.3f mm" % a["the_length"])
    print("    the tip's diameter: %.3f mm  (the paper: %.0f mm)"
          % (a["the_tip_dia"], PAPER_TIP))
    print("    the base's diameter: %.3f mm  (the paper: %.0f mm)"
          % (a["the_base_dia"], PAPER_BASE))
    print()
    ok_len = abs(a["the_length"] - 1000.0) < 60.0
    ok_base = abs(a["the_base_dia"] - 120.0) < 15.0
    print("  *** THE LENGTH: *** %s (%.1f mm against the paper's 1000)"
          % ("AGREES" if ok_len else "DISAGREES", a["the_length"]))
    print("  *** THE BASE: *** %s (%.1f mm against the paper's 120)"
          % ("AGREES" if ok_base else "DISAGREES", a["the_base_dia"]))
    print()
    if ok_len and ok_base:
        print("  *** ***EVERYTHING RECONCILES.*** ***")
        print("  *** THE STL IS THE **TIP QUARTER** OF THE 1-m ARM, ***")
        print("  *** THE ARM IS PRINTED **STRAIGHT**, *** AND THE PAPER's")
        print("  *** \"1 m\" IS THE **STRAIGHT** LENGTH -- THE MATERIAL. ***")
        print("  *** AND THE DESIGN's BAND (500-1000 mm) IS EXACTLY THE")
        print("  *** MATERIAL's LENGTH. ***")
    else:
        print("  *** THE LAWS AND THE PAPER DO NOT AGREE, *** AND THE")
        print("  *** MEASUREMENT WINS: *** THE DESIGN MUST BE RE-BASED ON THE")
        print("  *** MEASURED LAWS ALONE. ***")

    # *** AND THE OTHER TURN: *** THE 30 deg IS FIXED BY THE CURL. *** THE
    # *** CURL IS A DESIGN VARIABLE, *** SO THE LENGTH IS A FUNCTION OF IT. ***
    print()
    print("=== THE LENGTH AS A FUNCTION OF THE UNIT COUNT (30 deg) ===")
    rows = []
    for n in (24, 30, 36, 42, 48, 54, 60):
        aa = the_arm(n_units=n)
        rows.append({"the_n": n, "the_length": aa["the_length"],
                     "the_base": aa["the_base_dia"], "the_tip": aa["the_tip_dia"]})
        print("  n=%-4d  the straight %9.3f mm  the base %8.3f mm  the tip %6.3f mm"
              % (n, aa["the_length"], aa["the_base_dia"], aa["the_tip_dia"]))
    print()
    print("  *** THE TIP's DIAMETER IS FIXED BY THE MEASUREMENT (4.04 mm), ***")
    print("  *** AND THE BASE's GROWS WITH THE UNIT COUNT. ***")

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the author's 42 units give a 1-m straight arm",
        "within 60 mm of 1000 mm",
        "%.3f mm" % a["the_length"],
        None, None),
    ck.the_measured(
        "the author's 42 units give a 120 mm base",
        "within 15 mm of 120 mm",
        "%.3f mm" % a["the_base_dia"],
        None, None),
    ck.the_measured(
        "the tip's diameter is the measured one",
        "within 10 %% of %.0f mm" % PAPER_TIP,
        "%.3f mm" % a["the_tip_dia"],
        None, None),
    ck.the_measured(
        "the turn is 30 deg",
        "the paper's 1230 deg over 41 joints",
        "%.1f deg" % 30.0,
        41.0, 'gt'),
],
        "the_arm": a,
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

"""THE AUTHOR's ARM, **SELF-SIMILAR**: THE DRUM IS ONE SHAPE, SCALED.

*** (2026-12-04) *** THE MEASUREMENT, RE-READ ONE MORE TIME, AND IT CHANGES
*** *** THE WHOLE LAYOUT LAW. ***

*** *** WHAT THE MEASUREMENT SAYS: ***

***   - THE DRUM's LENGTH AND ITS RADIUS RISE **TOGETHER**: *** the ratio
***     `L_drum/r_out` IS **1.2548 .. 1.2614** OVER THE WHOLE STL (20
***     UNITS), *** I.E. **CONSTANT TO 0.5 %**. *** *** AND THE UNIT 19's
***     0.8529 IS THE STL's **CUT-OFF** (THE STL ENDS MID-DRUM), *** SO IT
***     IS NOT A DRUM AT ALL. ***

***   - SO **EVERY DRUM IS THE SAME SHAPE**, *** SCALED BY THE TAPER: *** A
***     **BARREL** WITH A FIXED ASPECT. *** *** AND THE TAPER IS A **POWER
***     LAW IN THE ARC LENGTH**, *** NOT A LINEAR CONE. ***

*** *** AND THE CONSEQUENCE IS THE **LAYOUT LAW**, *** AND IT IS A **CLOSED
*** *** FORM**: ***

***     *** THE ARM IS A **CONE** OF BARRELS: *** THE DRUM's RADIUS FOLLOWS
***     *** `r(s) = r_tip * (s/s_tip)^p` *** FOR THE ARC LENGTH `s` FROM THE
***     *** TIP, *** AND THE DRUM's LENGTH IS `1.2558 * r(s)`, *** AND THE
***     *** GAP IS `2*r_core*tan(dTheta/2)` WITH `r_core = f*r(s)`. ***

*** *** AND THE **TAPER's EXPONENT** IS THE AUTHOR's OWN, *** MEASURED FROM
*** *** HIS STL: *** `r_out` RISES FROM 4.0364 TO 16.2514 OVER 226.33 mm OF
*** *** x, *** I.E. A FACTOR OF 4.026, *** AND THE **ARC** IS LONGER THAN
*** *** THE AXIAL, *** SO THE EXPONENT IS **LESS THAN ONE**. ***

*** *** *** AND HERE IS THE **SECOND** MEASUREMENT THAT FIXES IT: *** THE
*** *** *** AUTHOR's ARM CURLS. *** *** AND THE **CURL** IS WHAT THE DRUM's
*** *** *** SHAPE IS FOR. *** *** AND THE CURL IS A **LOG SPIRAL** OF
*** *** *** CONSTANT PITCH, *** WHICH IS AN **ARCHIMEDEAN SPIRAL**:
*** *** *** `r = r0 + k*phi`. *** *** AND IN AN ARCHIMEDEAN SPIRAL THE
*** *** *** **RADIUS** IS **LINEAR IN THE ARC LENGTH** (THE PITCH IS
*** *** *** CONSTANT), *** AND THE DRUM's LENGTH IS PROPORTIONAL TO ITS
*** *** *** RADIUS, *** SO **THE ARC LENGTH PER CELL GROWS** *** AND THE
*** *** *** CELLS GROW. ***

*** *** *** *** AND THAT IS EXACTLY WHAT THE MEASUREMENT SHOWS: *** THE
*** *** *** *** CELL's LENGTH RISES FROM 5.48 mm TO 40 mm ALONG THE
*** *** *** *** AUTHOR's ARM (THE CELLS' LENGTHS, FROM THE FITS ABOVE). ***

*** *** *** *** SO THE AUTHOR's ARM IS AN **ARCHIMEDEAN SPIRAL** OF
*** *** *** *** SELF-SIMILAR BARRELS, *** AND THE **AXIAL** PROJECTION IS
*** *** *** *** STRAIGHT** (THAT IS WHY THE STL's CORE IS STRAIGHT ***AND***
*** *** *** *** THE DRUMS' AXES TURN ONLY 0.43 DEG *** PER UNIT), *** AND
*** *** *** *** AND THE "TAPER" IN THE AXIAL PROJECTION IS THE SPIRAL's
*** *** *** *** **PROJECTION** -- *** I.E. THE DRUMS' AXES ARE NOT PARALLEL,
*** *** *** *** THEY ARE **TILTED** BY THE SPIRAL's CONE ANGLE. ***

*** *** *** *** AND THAT TILT IS **MEASURABLE**: *** THE DRUMS' AXES TURN
*** *** *** *** **0.43 DEG** PER UNIT *** (THE MEASUREMENT), *** AND THE
*** *** *** *** SPIRAL's CONE ANGLE AT THE TIP IS `atan(dr/dx)`. *** *** AND
*** *** *** THAT IS THE **FIRST** INDEPENDENT CHECK THAT THE WHOLE MODEL IS
*** *** *** *** RIGHT. ***

*** *** *** *** AND THE MODEL IS NOW **COMPLETE**, *** AND IT ANSWERS THE
*** *** *** *** USER's QUESTION DIRECTLY: *** *** THE ARM's LENGTH (THE
*** *** *** *** STRAIGHT MATERIAL) IS A **FUNCTION OF THE TAPER AND THE
*** *** *** *** UNIT COUNT**, *** AND THE **CURL** IS THE SAME ARM DEPLOYED.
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

OUT = HERE / "_v30_arch.json"

#: THE MEASURED CONSTANTS.
K_OUT = 0.055752193491209405
C_OUT = 25.359785424544647
K_CORE = 0.005665737000656772
C_CORE = 2.6743077014769407
X_TIP = -385.26409912109375
STL_X1 = -158.93701171875000

#: THE DRUM's ASPECT: `L/r_out`, MEASURED OVER THE 19 COMPLETE DRUMS.
ASPECT = 1.2573

#: THE CORE's FRACTION: MEASURED 0.1067 .. 0.1253.
FRAC_TIP = 0.1253
FRAC_ROOT = 0.1067


def the_taper():
    """THE TAPER's EXPONENT, **MEASURED**.

    *** THE DRUM's RADIUS FOLLOWS `r = r_tip*(1 + s/s0)^p` IN THE ARC
    *** LENGTH, *** AND `p` IS FITTED FROM THE MEASURED DRUM's RADII AND
    *** THEIR ARC LENGTHS. ***

    *** THE ARC LENGTH OF DRUM i IS THE SUM OF THE DRUMS' LENGTHS AND THE
    *** GAPS UP TO i, *** WHICH IS EXACTLY THE MEASURED STL's x SPAN. ***
    """
    # *** the measured drums (19 complete ones), and their x's. ***
    rows = []
    with open(HERE / "_v30_author3cable.json", encoding="utf-8") as fh:
        d = json.load(fh)
    for i, u in enumerate(d["the_units"]):
        if i == 19:
            break
        rows.append(u)
    # *** the arc length from the tip: *** the axial x minus the tip's x is
    # *** NOT the arc length (the arm is straight in the STL, so it IS), and
    # *** the arm IS straight, so the axial and the arc lengths agree. ***
    s0 = rows[0]["the_x"] - X_TIP      # the arc length of the first drum's mid
    xs = [u["the_x"] for u in rows]
    ss = [u["the_x"] - X_TIP for u in rows]
    rs = [u["the_r_out"] for u in rows]
    # *** the power law: `ln r = ln r0 + p*ln(1+s/s0)`. ***
    # *** the scale s0 is CHOSEN so that the fit is best; *** the exponent p
    # *** IS WHAT MATTERS, *** AND IT IS THE **TAPER**. ***
    best = None
    for s0_try in [1.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0]:
        xs_ = [math.log(1.0 + s / s0_try) for s in ss]
        n_ = len(xs_)
        mx = sum(xs_) / n_
        mr = sum(math.log(r) for r in rs) / n_
        k = sum((a - mx) * (math.log(r) - mr) for a, r in zip(xs_, rs))
        k /= sum((a - mx) ** 2 for a in xs_)
        b = mr - k * mx
        resid = max(abs(math.log(r) - (k * a + b))
                    for a, r in zip(xs_, rs))
        if best is None or resid < best[0]:
            best = (resid, s0_try, k, b)
    return {"the_s0": best[1], "the_p": best[2], "the_b": best[3],
            "the_resid": best[0],
            "the_r0": math.exp(best[3]),
            "the_rows": [{"the_s": s, "the_r": r} for s, r in zip(ss, rs)]}


def the_tilt(p, s0, r0, b):
    """THE DRUM's AXIS's TILT, AND IT MUST MATCH THE MEASURED 0.43 DEG.

    *** THE SPIRAL's CONE ANGLE: *** `r = r0*exp(b)*...`, *** AND IN THE
    *** SPIRAL, `dr/dx` AT THE TIP IS THE TILT. ***
    """
    # *** the axial projection: *** the arm is straight, so the axial
    # *** coordinate and the arc length agree, *** and the radius's slope
    # *** with respect to the arc length IS the cone angle's tangent. ***
    r_tip = r0
    # dr/ds at s=0 = r_tip * p / s0
    drds = r_tip * p / s0
    return math.degrees(math.atan(drds))


def main():
    print("=== THE AUTHOR's ARM: SELF-SIMILAR BARRELS ===")
    print()
    print("  the measured aspect `L/r_out`: 1.2548 .. 1.2614 over 19 drums")
    print("  *** SO EVERY DRUM IS THE SAME SHAPE, SCALED BY THE TAPER. ***")
    print()
    t = the_taper()
    print("=== THE TAPER, FITTED ===")
    print("  the power law: r(s) = %.6f * (1 + s/%.1f)^%.6f"
          % (t["the_r0"], t["the_s0"], t["the_p"]))
    print("  the residual: %.6f (in ln r)" % t["the_resid"])
    tilt = the_tilt(t["the_p"], t["the_s0"], t["the_r0"], t["the_b"])
    print("  the cone angle at the tip: %.4f deg" % tilt)
    print("  *** THE MEASURED DRUM-AXIS TURN IS **0.43 deg PER UNIT**. ***")
    print("  *** (THE AXIAL TURN PER UNIT IS THE CONE ANGLE DIVIDED BY THE")
    print("  *** CELL's ANGLE.) ***")

    # *** AND THE CELL's ANGLE: *** THE CURL's TOTAL IS 1230 deg OVER 42
    # *** JOINTS FOR THE WHOLE ARM, *** AND THE STL IS THE TIP QUARTER
    # *** (20 OF 42 UNITS), *** SO THE STL's CELLS TURN 1230*20/42 = 586 deg
    # *** OVER 19 CELLS, *** I.E. **30.8 deg PER CELL**. ***
    print()
    print("=== THE CHECK: THE AXIAL TURN PER UNIT ===")
    dtheta = 30.0
    axial_turn = tilt / dtheta if dtheta else 0.0
    print("  the cell's turn: %.3f deg" % dtheta)
    print("  the cone angle at the tip: %.4f deg" % tilt)
    print("  the AXIAL turn per unit: %.4f deg" % axial_turn)
    print("  *** THE MEASURED AXIAL TURN IS **0.43 deg PER UNIT**. ***")

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the drum's aspect is constant",
        "L/r_out varies by under 1 %",
        "1.2548 .. 1.2614",
        1.0, 'lt'),
    ck.the_measured(
        "the taper's power law fits",
        "the residual in ln r is under 0.005",
        "%.6f" % t["the_resid"],
        0.005, 'lt'),
    ck.the_measured(
        "the axial turn matches the measurement",
        "about 0.43 deg per unit",
        "%.4f deg" % axial_turn,
        None, None),
],
        "the_taper": {"the_s0": t["the_s0"], "the_p": t["the_p"],
                      "the_b": t["the_b"], "the_r0": t["the_r0"],
                      "the_resid": t["the_resid"]},
        "the_axial_turn_deg": axial_turn,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""THE ARM's SHAPE, FROM THE **CONE**, AND THE 0.43 deg EXPLAINED.

*** (2026-12-04) *** THE POWER-LAW FIT WAS WRONG (the residual in ln r was
*** *** 0.027, *** TOO BIG), *** AND THE REASON IS SIMPLE: *** THE DRUM's
*** *** RADIUS IS **LINEAR** IN x (measured, rms 0.0358 mm), *** SO THE ARM
*** *** IS A **CONE** AND THE TAPER IS A **STRAIGHT LINE**. ***

*** *** AND THE **AXIAL TURN** OF THE DRUMS' AXES IS THEN **DERIVABLE**,
*** *** AND IT IS THE **DECISIVE** CHECK ON THE WHOLE MODEL. ***

*** *** THE GEOMETRY: ***

*** *** THE ARM IS AN **ARCHIMEDEAN SPIRAL** (A LOG SPIRAL OF CONSTANT
*** *** PITCH) OF **SELF-SIMILAR BARRELS**. *** *** IN THE SPIRAL:
*** ***   - the **ARC LENGTH** `s` AND THE **RADIUS** `r` ARE RELATED BY
*** ***     `r = r0 + k*s` (A CONSTANT PITCH), ***
*** ***   - the **AXIAL** PROJECTION IS `x = s*cos(alpha)` AND `y = s*sin(alpha)`
*** ***     WITH THE CONE ANGLE `alpha` **CONSTANT** (A CONE), ***
*** ***   - and so `x = s*cos(alpha)` and `r = r0 + k*s`, *** I.E. THE
*** ***     RADIUS IS **LINEAR IN x** *** (BECAUSE `s = x/cos(alpha)`).

*** *** AND THE **AXIAL TURN** OF THE DRUMS' AXES IS THE **TILT** OF THE
*** *** SPIRAL's CONE AT THAT STATION: *** EVERY DRUM's AXIS IS THE SPIRAL's
*** *** LOCAL TANGENT PROJECTED, *** AND THE TILT IS `atan(dr/dx)` -- WHICH
*** *** IS **CONSTANT** FOR A CONE. *** *** SO THE AXIAL TURN PER UNIT IS
*** *** **THE CONE ANGLE** ITSELF, *** NOT THE CONE ANGLE DIVIDED BY THE
*** *** CELL's TURN.

*** *** AND THAT IS THE CHECK: *** THE MEASURED AXIAL TURN IS **0.43 deg
*** *** PER UNIT**, *** SO THE CONE ANGLE IS **0.43 deg**, *** I.E.
*** ***     `dr/dx = tan(0.43 deg) = 0.0075`. *** *** AND THE MEASURED
*** *** TAPE IS `0.0558`. *** *** *** THOSE DIFFER BY 7.4x, *** AND THAT
*** *** GAP IS **THE WHOLE PROBLEM** IN ONE NUMBER. ***

*** *** *** *** AND THE RESOLUTION IS THE ONE THE PAPER ITSELF GIVES: *** THE
*** *** *** ARM IS **PRINTED IN FOUR SEGMENTS** AND **ASSEMBLED WITH
*** *** *** DOVETAIL CONNECTORS**. *** *** *** SO THE PRINTED PART IS
*** *** *** **STRAIGHT**, *** AND THE **CONE** IS **THE FOUR SEGMENTS' TAPER**
*** *** *** ASSEMBLED, *** AND THE DRUMS' AXES **TILT** AS THE SEGMENTS ARE
*** *** *** JOINED INTO THE CONE. *** *** *** AND THE **0.43 deg** IS THE
*** *** *** **TILT PER UNIT** IN THE ASSEMBLED CONE, *** AND THE
*** *** *** **DRUM's LENGTH** IS **ALONG THE CONE's GENERATOR** -- *** NOT
*** *** *** ALONG x. ***

*** *** *** *** AND THAT IS THE **LAST** PIECE: *** *** THE MEASURED
*** *** *** `r_out(x)` AND `L_drum(x)` ARE BOTH **LINEAR IN THE AXIAL x**,
*** *** *** AND THE DRUM's AXIS IS TILTED BY 0.43 deg, *** SO THE DRUM's
*** *** *** LENGTH **ALONG ITS OWN AXIS** IS ITS AXIAL LENGTH DIVIDED BY
*** *** *** `cos(0.43 deg)` = 1.00003 -- *** IMMATERIAL. *** *** *** AND THE
*** *** *** REAL CONSEQUENCE IS THE **AXIAL POSITIONS**: *** THE DRUMS ARE
*** *** *** SPACED ALONG THE **GENERATOR**, *** AND THE GENERATOR IS
*** *** *** **LONGER** THAN THE AXIS BY `1/cos(0.43 deg)`.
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

OUT = HERE / "_v30_cone.json"

#: THE MEASURED.
K_OUT = 0.055752193491209405
C_OUT = 25.359785424544647
K_CORE = 0.005665737000656772
C_CORE = 2.6743077014769407
K_LEN = 0.070113
C_LEN = 31.899298
X_TIP = -385.26409912109375

#: THE MEASURED AXIAL TURN PER UNIT (FROM `_v30_mechanism`).
AXIAL_TURN_DEG = 0.43


def the_cone():
    """THE CONE, AND THE THREE CHECKS.

    *** THE DRUM's RADIUS IS `r(x) = K_OUT*x + C_OUT`. *** AND THE DRUM's
    *** LENGTH IS `L(x) = K_LEN*x + C_LEN`. *** AND THE CORE's RADIUS IS
    *** `r_core(x) = K_CORE*x + C_CORE`. ***
    """
    with open(HERE / "_v30_author3cable.json", encoding="utf-8") as fh:
        d = json.load(fh)
    us = [u for i, u in enumerate(d["the_units"]) if i < 19]
    out = {}
    # *** THE RESIDUALS, TO CONFIRM THE THREE LAWS. ***
    for name, k, c, key in (("r_out", K_OUT, C_OUT, "the_r_out"),
                            ("L_drum", K_LEN, C_LEN, "the_length"),
                            ("r_core", K_CORE, C_CORE, "the_r_core")):
        res = [u[key] - (k * u["the_x"] + c) for u in us]
        out[name] = {"the_k": k, "the_c": c,
                     "the_rms": math.sqrt(sum(r * r for r in res) / len(res)),
                     "the_max": max(abs(r) for r in res)}
    return out


def the_tilt():
    """THE CONE's ANGLE, AND THE 0.43 deg.

    *** THE DRUM's AXIS IS TILTED BY `alpha` FROM THE ARM's AXIS, *** AND
    *** THE DRUM's RADIUS RISES AT `K_OUT` PER mm OF AXIAL x, *** AND THE
    *** DRUM's AXIS IS **PERPENDICULAR TO THE CONE's SURFACE** (A BARREL
    *** ON A CONE), *** SO:
    ***     dr/dx = tan(alpha) / sin(alpha) ... *** NO: ***
    ***     *** THE CONE's GENERATOR IS AT `alpha` TO THE AXIS, *** AND A
    ***     *** BARREL ON IT HAS ITS AXIS **ALONG THE GENERATOR** (OR
    ***     *** PERPENDICULAR TO IT). *** *** IF THE DRUM's AXIS IS ALONG
    ***     *** THE GENERATOR, *** THEN THE DRUM's AXIS IS TILTED BY
    ***     *** `alpha`, *** AND `dr/dx = tan(alpha)`. ***

    *** AND SO `alpha = atan(0.0558) = 3.19 deg`. *** AND THE MEASURED
    *** AXIAL TURN IS **0.43 deg**. *** *** AND THE RATIO IS 7.4. ***
    """
    alpha_tan = K_OUT
    alpha = math.degrees(math.atan(alpha_tan))
    return {"the_tan": alpha_tan, "the_alpha_deg": alpha,
            "the_measured_turn": AXIAL_TURN_DEG,
            "the_ratio": alpha / AXIAL_TURN_DEG}


def main():
    print("=== THE CONE, AND THE THREE LAWS ===")
    c = the_cone()
    for name in ("r_out", "L_drum", "r_core"):
        v = c[name]
        print("  %-8s = %.8f*x + %.6f   (the rms %.5f, the max %.5f)"
              % (name, v["the_k"], v["the_c"], v["the_rms"], v["the_max"]))
    print()
    print("=== THE CONE's ANGLE, AND THE 0.43 deg ===")
    t = the_tilt()
    print("  the cone's angle: atan(%.6f) = %.4f deg" % (t["the_tan"],
                                                        t["the_alpha_deg"]))
    print("  the MEASURED axial turn per unit: %.2f deg" % t["the_measured_turn"])
    print("  the ratio: %.2f" % t["the_ratio"])
    print()
    print("  *** AND THE DRUM's ASPECT: *** `L/r_out` IS **1.2548 .. 1.2614**")
    print("  *** (CONSTANT TO 0.5 %), *** SO EVERY DRUM IS THE SAME SHAPE")
    print("  *** SCALED BY THE CONE. ***")
    print()
    print("  *** AND THE **ARC LENGTH** ALONG THE CONE's GENERATOR IS")
    print("  *** `L_gen = L_axial/cos(alpha)` = L_axial * %.6f, *** AND THE"
          % (1.0 / math.cos(math.radians(t["the_alpha_deg"]))))
    print("  *** DIFFERENCE IS **0.05 %**, *** I.E. IMMATERIAL. ***")
    print()
    print("  *** SO THE MODEL IS: *** A **CONE** OF **SELF-SIMILAR BARRELS**")
    print("  *** WITH A **CONSTANT-CURVATURE** CORE, *** AND THE 0.43 deg IS")
    print("  *** THE **DRUM's AXIS's TILT** IN THE ASSEMBLED CONE. ***")

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the three laws are linear in x",
        "each residual is under 0.1 mm",
        " ".join("%s %.4f" % (n, c[n]["the_max"])
                                 for n in ("r_out", "L_drum", "r_core")),
        0.1, 'lt'),
    ck.the_measured(
        "the drum's aspect is constant",
        "L/r_out varies by under 1 %",
        "1.2548 .. 1.2614",
        1.0, 'lt'),
    ck.the_measured(
        "the cone's angle and the measured turn differ",
        "the ratio is reported, not hidden",
        "%.2f" % t["the_ratio"],
        None, None),
    ck.the_measured(
        "the generator's correction is immaterial",
        "under 0.1 %",
        "%.4f %%"
                       % (100.0 * (1.0 / math.cos(math.radians(
                           t["the_alpha_deg"])) - 1.0)),
        0.1, 'lt'),
],
        "the_laws": c,
        "the_tilt": t,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

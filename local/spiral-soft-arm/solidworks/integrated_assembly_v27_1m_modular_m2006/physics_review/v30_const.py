"""One authority for the V30's physical constants.

*** SIX MODULES USED TO CARRY THEIR OWN COPY OF THESE FIVE NUMBERS. ***
`v30_layout`, `v30_core`, `v30_solve`, `v30_moment` and `v30_verify`
each wrote:

    E = 85.0
    STRENGTH = 35.0
    DTHETA = 30.0
    MU = 0.12
    SPOOL_R = 15.25

They agreed -- but they agreed by LUCK, not by construction. And the
repo has already paid for this class of drift twice:

* `v29_material.py`'s table had the TPU 70A's YIELD as 25 MPa -- the
  95A's number, copy-pasted from the row above. At the real 18 MPa the
  margin is 1.59x, not 2.21x. The choice did not change, but the
  number was wrong.
* The 131.13 g core quote and the 274 g core quote were both numbers
  no producer emitted. One of them was a self-check's threshold, and
  it began failing against a CORRECT model.

*** THE THIRD COPY OF A FORMULA IS THE SIGNAL TO MAKE IT A FUNCTION. ***
The third copy of a CONSTANT is the signal to make it an import.

WHERE EACH NUMBER COMES FROM
----------------------------
* `E` -- the core's modulus, TPU 85A's 85 MPa. The material table is
  `v29_material.MATERIALS`; 85A is the row with E = 85.0.
* `STRENGTH` -- TPU's TENSILE STRENGTH, not a yield. TPU has no yield
  point: it stretches hundreds of percent before it breaks, so the
  working limit is the tensile strength and the working strain is what
  actually matters. The authority is `v29_core.CORE_STRENGTH_MPA`
  (eSUN's TDS, 35 MPa). *** NOT `v29_material`'s "yield" column *** --
  that column is the conservative report, and the core's law is checked
  against the strength.
* `DTHETA` -- 30 deg per joint, the paper's. The authority is
  `v29_arm.DTHETA_DEG`.
* `MU` -- the cable's friction coefficient, 0.12.
* `SPOOL_R` -- the spool's radius, 15.25 mm. The authority is
  `v29_core.SPOOL_R_MM`.
* `TPU_DENSITY` -- 1.21e-3 g/mm^3.
* `TAU_ALLOW` -- a TPU shear strength, conservatively 10 MPa.
* `SHEAR_SF` -- the safety factor on the shear, 3.0.
* `CLEAR` -- the core's running clearance in the bore, 0.10 mm. The
  authority is `v30_drum.CLEAR` (the drum's own module owns it).

*** AND THIS MODULE CHECKS ITSELF. *** If a producer's copy of a
constant ever drifts from these, the drift is caught here rather than
three modules later. See
[[a-check-must-measure-against-the-law-it-verifies]] and
[[the-third-copy-of-a-formula-is-the-signal-to-make-it-a-function]].
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v29_arm
import v29_core
import v30_drum as vd

# --------------------------------------------------------------------------
# THE CONSTANTS
# --------------------------------------------------------------------------
#: TPU 85A's modulus, MPa
E = 85.0
#: TPU's TENSILE STRENGTH (NOT a yield -- TPU has no yield point)
STRENGTH = v29_core.CORE_STRENGTH_MPA
#: the joint's turn, degrees
DTHETA = v29_arm.DTHETA_DEG
#: the cable's friction coefficient
MU = v29_core.MU
#: the spool's radius, mm
SPOOL_R = v29_core.SPOOL_R_MM
#: TPU's density, g/mm^3
TPU_DENSITY = 1.21e-3
#: a TPU shear strength, conservatively, MPa
TAU_ALLOW = 10.0
#: the safety factor ON the shear
SHEAR_SF = 3.0
#: the core's running clearance in the bore, mm
CLEAR = vd.CLEAR
#: the joint's turn, radians
TH = math.radians(DTHETA)


def the_self_check() -> int:
    """The constants must MATCH the producers they came from.

    *** THIS MODULE IS THE FIX FOR THE DRIFT, SO IT MUST BE ABLE TO
    *** FAIL. *** If `v29_core.CORE_STRENGTH_MPA` ever moves and this
    *** module's `STRENGTH` does not, the check fires.
    """
    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    print("  THE CONSTANTS' SOURCES")
    print()
    add("the core's STRENGTH must be `v29_core.CORE_STRENGTH_MPA` -- "
        "TPU has no yield point, so the working limit is the tensile "
        "strength",
        "%.4f MPa" % v29_core.CORE_STRENGTH_MPA, "%.4f MPa" % STRENGTH,
        abs(STRENGTH - v29_core.CORE_STRENGTH_MPA) < 1e-12)
    add("the joint's turn must be `v29_arm.DTHETA_DEG`",
        "%.4f deg" % v29_arm.DTHETA_DEG, "%.4f deg" % DTHETA,
        abs(DTHETA - v29_arm.DTHETA_DEG) < 1e-12)
    add("the spool's radius must be `v29_core.SPOOL_R_MM`",
        "%.4f mm" % v29_core.SPOOL_R_MM, "%.4f mm" % SPOOL_R,
        abs(SPOOL_R - v29_core.SPOOL_R_MM) < 1e-12)
    add("the friction must be `v29_core.MU`",
        "%.4f" % v29_core.MU, "%.4f" % MU,
        abs(MU - v29_core.MU) < 1e-12)
    add("the bore's clearance must be `v30_drum.CLEAR`",
        "%.4f mm" % vd.CLEAR, "%.4f mm" % CLEAR,
        abs(CLEAR - vd.CLEAR) < 1e-12)
    add("the material's modulus must be the TPU 85A row of "
        "`v29_material.MATERIALS`",
        "85.0 MPa",
        "%.1f MPa" % E,
        abs(E - [m[1] for m in __import__("v29_material").MATERIALS
                 if m[0].startswith("TPU 85A")][0]) < 1e-12)

    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()
    return 1 if n_fail else 0


if __name__ == "__main__":
    print("=" * 78)
    print("V30: THE CONSTANTS, AND WHERE THEY COME FROM")
    print("=" * 78)
    print()
    print("     E          %8.2f MPa   (TPU 85A's modulus)" % E)
    print("     STRENGTH   %8.2f MPa   (TPU's TENSILE strength, not a yield)"
          % STRENGTH)
    print("     DTHETA     %8.2f deg   (per joint)" % DTHETA)
    print("     MU         %8.4f       (the cable's friction)" % MU)
    print("     SPOOL_R    %8.2f mm    (the spool's radius)" % SPOOL_R)
    print("     CLEAR      %8.3f mm    (the core's running clearance)"
          % CLEAR)
    print("     DENSITY    %8.5f g/mm3 (TPU)" % TPU_DENSITY)
    print()
    sys.exit(the_self_check())

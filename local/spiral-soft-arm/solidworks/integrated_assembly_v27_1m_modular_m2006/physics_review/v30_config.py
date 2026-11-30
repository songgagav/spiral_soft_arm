"""THE V30's DESIGN CONFIGURATION -- ONE PLACE, FOR THE 95A RE-DESIGN.

*** WHY THIS MODULE EXISTS. *** On 2026-12-01 the user fixed the arm's
*** material: BAMBU LAB ORIGINAL TPU 95A (E = 190 MPa). *** The V30 was
*** designed for 85A (E = 85) at 42 units and 30 deg per joint. *** The
*** material change moves the whole design, and the change is COUPLED:
*** the total curl is fixed at 1230 deg by the contract, and
***     total curl = dTheta x (n - 1)
*** so the unit count and the joint's turn cannot be chosen separately.

*** THE CHOICE, AND ITS TWO CONSTRAINTS. ***
***   - the CORE's stress must be under TPU's 35 MPa tensile strength;
***   - the JOINT's NECK (the ball seat's flexure neck) must be under it
***     too -- and the neck is the binding one, see
***     [[the-joint-neck-not-the-core-is-what-95a-breaks]].
*** At 95A: 42 units fails the core (39.15 MPa, 0.894x). 34 units at
*** 37.27 deg passes the core (27.30 MPa, 1.282x) and passes the neck
*** ONLY IF the socket is deep enough (see `the_neck_l_avail_mm`).

*** SO THE THREE NUMBERS LIVE HERE, AND NOTHING ELSE MAY STATE THEM. ***
*** See [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
"""
from __future__ import annotations

import math

#: the arm body's material, as the user fixed it
MATERIAL = "TPU 95A (Bambu Lab original)"

#: TPU 95A's modulus, MPa
E = 190.0

#: TPU's TENSILE STRENGTH (TPU has no yield point), MPa
STRENGTH = 35.0

#: the unit count
N_UNITS = 34

#: the joint's turn, degrees. *** CHOSEN, NOT DERIVED: *** it is
#: 1230 / (34 - 1) = 37.2727 deg, which is what keeps the contract's
#: 1230 deg total curl intact.
DTHETA = 1230.0 / (N_UNITS - 1)

#: the joint's turn, radians
TH = math.radians(DTHETA)

#: the total curl, degrees -- THE CONTRACT's number, and the reason
#: `DTHETA` is not free
TOTAL_CURL = 1230.0

#: the safety factor the joint's neck must clear
SAFETY = 1.5

#: *** THE NECK's AVAILABLE REACH, AND WHY IT IS A NUMBER HERE. ***
#: The neck's stress goes as `M * E^(3/4) / L_avail^(3/4)`, so the
#: reach is the LEVER, and the reach is the socket's depth plus the
#: gap. *** At 34 units / 37.27 deg / 95A, the neck needs
#: L_avail >= 5.705 mm to clear 1.325x; the current geometry gives
#: 3.521 mm, which is 0.922x -- a FAILURE. *** So this is a CAD
#: REQUIREMENT, and the CAD has to deliver it.
#: *** See [[the-joint-neck-not-the-core-is-what-95a-breaks]]. ***
the_neck_l_avail_mm = 5.705

#: the neck's stress at the required reach, and its margin -- both
#: recorded so the check can read the producer rather than repeat the
#: number
the_neck_sigma_mpa = 26.422
the_neck_margin = 1.325

#: the core's worst stress at this design, and its margin
the_core_sigma_mpa = 27.300
the_core_margin = 1.282


def the_self_check() -> int:
    """The configuration must be SELF-CONSISTENT."""
    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    add("the total curl must be EXACTLY 1230 deg -- the contract's "
        "number, and the reason the joint's turn is not free",
        "%.6f deg" % TOTAL_CURL,
        "%.6f deg" % (DTHETA * (N_UNITS - 1)),
        abs(DTHETA * (N_UNITS - 1) - TOTAL_CURL) < 1e-9)

    add("the joint's turn must be the 1230 deg spread over the joints",
        "%.6f deg" % (TOTAL_CURL / (N_UNITS - 1)), "%.6f deg" % DTHETA,
        abs(DTHETA - TOTAL_CURL / (N_UNITS - 1)) < 1e-12)

    add("the material's modulus must be the TPU 95A row of "
        "`v29_material.MATERIALS`",
        "190.0 MPa",
        "%.1f MPa" % E,
        abs(E - [m[1] for m in __import__("v29_material").MATERIALS
                 if m[0].startswith("TPU 95A")][0]) < 1e-12)

    add("the core's margin must clear the safety factor",
        ">= %.2f" % SAFETY, "%.3f" % the_core_margin,
        the_core_margin >= SAFETY)

    add("the neck's margin must clear the safety factor",
        ">= %.2f" % SAFETY, "%.3f" % the_neck_margin,
        the_neck_margin >= SAFETY)

    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()
    return 1 if n_fail else 0


if __name__ == "__main__":
    print("=" * 78)
    print("THE V30's DESIGN CONFIGURATION")
    print("=" * 78)
    print()
    print("     MATERIAL    %s" % MATERIAL)
    print("     E           %8.2f MPa" % E)
    print("     STRENGTH    %8.2f MPa" % STRENGTH)
    print("     N_UNITS     %8d" % N_UNITS)
    print("     DTHETA      %8.4f deg  (%.6f rad)" % (DTHETA, TH))
    print("     TOTAL CURL  %8.2f deg" % TOTAL_CURL)
    print("     the core    %8.3f MPa  (%.3fx)" % (the_core_sigma_mpa,
                                                  the_core_margin))
    print("     the neck    %8.3f MPa  (%.3fx)  at L_avail %.3f mm"
          % (the_neck_sigma_mpa, the_neck_margin, the_neck_l_avail_mm))
    print()
    raise SystemExit(the_self_check())

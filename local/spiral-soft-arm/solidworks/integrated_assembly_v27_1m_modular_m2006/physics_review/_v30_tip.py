"""THE TIP's PAYLOAD, FOR THE **NEW** DESIGN POINT (2026-12-05).

*** *** THE USER's ACTUAL JOB IS **ON THE TIP**: *** THE ARM IS FOR A
*** *** SUBMARINE / A ROV, *** AND THE FIRST JOB IS **LAB-BENCH GRASPING
*** *** AND MANIPULATION**. *** *** AND THE NUMBER THAT DECIDES WHETHER
*** *** THAT WORKS IS **THE FORCE THE TIP CAN EXERT**, *** NOT THE
*** *** REACH, *** NOT THE MASS, *** AND NOT THE STRAIN MARGIN.

*** *** AND THE PROJECT HAD **NO** TIP-PAYLOAD MODULE AT ALL: *** THE OLD
*** *** "3.9 N" QUOTE CAME FROM THE **V29's** TRAVEL CALCULATION, *** WHICH
*** *** WAS **WRONG TWICE OVER** (*** DEGREES FOR RADIANS, *** AND THE
*** *** WRONG QUANTITY ***), *** SEE
*** *** [[v29-the-travel-was-wrong-degrees-radians-and-the-wrong-quantity]].
*** *** AND THE 42-UNIT DESIGN's TIP FORCE CAME OUT **6.4319 N** *** INSTEAD
*** *** OF **3.8908 N** — *** THE TIP WAS CREDITED WITH **65 % MORE** FORCE
*** *** THAN THE MOTOR CAN DELIVER. *** *** SEE
*** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

*** *** AND THE LAW IS **`v30_layout.the_tensions`'s**: *** THE MOTOR SETS
*** *** THE ROOT's TORQUE, *** THE FRICTION SETS THE **GROWTH** TOWARD THE
*** *** ROOT, *** AND THE TIP's TENSION IS WHATEVER IS **LEFT** AFTER THE
*** *** GROWTH HAS **EATEN** ITS SHARE. *** *** AND THE **GROWTH IS
*** *** `e^(mu*theta*(n-1))`**, *** SO THE **ANGLE IS INSIDE THE EXPONENT**
*** *** AND THE UNIT COUNT IS **ALSO** INSIDE IT — *** WHICH IS WHY THE
*** *** 33-UNIT POINT's TIP FORCE IS **NOT** THE 42-UNIT POINT's, *** EVEN
*** *** THOUGH THE MOTOR IS THE SAME.

*** *** AND **THIS MODULE COMPUTES ITS OWN NUMBERS** RATHER THAN READING
*** *** `v30_layout.the_tensions`'s, *** AND THEN **COMPARES** THEM: *** A
*** *** SECOND, INDEPENDENT COMPUTATION IS THE **NEGATIVE CONTROL** ON THE
*** *** FIRST ONE, *** AND IF THE TWO DISAGREE, *** ONE OF THEM IS WRONG.
"""

import sys
import json
import math
import io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                              errors="replace")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_layout as vl  # noqa: E402
import v30_const as vc  # noqa: E402

OUT = HERE / "_v30_tip.json"

#: THE MOTOR's USABLE TORQUE AT THE SPOOL, N*m. *** THIS IS THE **V30's**
#: *** OWN NUMBER, *** AND IT COMES FROM `v30_layout.the_tensions`, *** WHICH
#: *** IS THE DRIVE's, *** NOT THE CORE's.
#: *** AND IT IS NOT THE M2006's STALL TORQUE (*** 1.94 N*m ***): *** THE
#: *** USABLE ONE IS THE **CONTINUOUS** ONE (*** 1.00 N*m ***) **TIMES** THE
#: *** DRIVE's **EFFICIENCY**, *** MINUS THE **SEAL's DRAG**. *** SEE
#: *** [[v29-the-motor-is-saturated-at-100-percent]].
MOTOR_NM = 0.78

#: THE CABLE's FRICTION COEFFICIENT.
MU = vc.MU

#: THE SPOOL's RADIUS, mm.
SPOOL_R_MM = vc.SPOOL_R


def the_growth(n, dtheta_deg):
    """THE FRICTION's GROWTH, ROOTWARD, OVER THE WHOLE ARM."""
    th = math.radians(dtheta_deg)
    return math.exp(MU * th * (n - 1))


def the_tip_tension(n, dtheta_deg):
    """THE TIP's TENSION, N — THE MOTOR's TORQUE DIVIDED BY THE SPOOL.

    *** AND THE **FACTOR** IS THE POINT: *** THE MOTOR'S TORQUE ARRIVES AT
    *** THE SPOOL, *** AND THE SPOOL'S TORQUE IS `T * r`, *** SO THE ROOT's
    *** TENSION IS `MOTOR_NM / r`. *** AND THE FRICTION HAS **ALREADY**
    *** TAKEN ITS SHARE** BY THE TIME THE TENSION REACHES THE TIP, *** SO
    *** THE TIP's TENSION IS THE ROOT's **DIVIDED** BY THE GROWTH.
    """
    return MOTOR_NM / (SPOOL_R_MM / 1000.0) / the_growth(n, dtheta_deg)


def the_tip_force_from_the_layout(lay):
    """THE TIP's FORCE, TAKEN FROM **`v30_layout`'s OWN TENSIONS**.

    *** THIS IS THE **CONTROL**: *** IT IS THE **PRODUCER's** NUMBER, *** AND
    *** THE MODULE's OWN `the_tip_tension` IS THE **INDEPENDENT** ONE. ***
    *** AND IF THE TWO DISAGREE, *** ONE OF THEM IS WRONG.
    """
    tensions = vl.the_tensions(lay.unit_count, lay.dtheta_deg)
    # *** THE **INDEX ORDER** IS THE **TIP FIRST**, *** AND THAT IS NOT A
    # *** GUESS: *** UNIT 0 IS THE TIP (*** r_out 4.100 mm, *** WHICH IS
    # *** THE 8.2 mm TIP's RADIUS ***) AND UNIT n-1 IS THE ROOT (*** r_out
    # *** 42.600 mm, *** WHICH IS THE 85.2 mm BASE's RADIUS ***). *** AND
    # *** THE TENSION **GROWS** TOWARD THE ROOT, *** BECAUSE THE FRICTION
    # *** HAS TO **PULL** THE CABLE **THROUGH** THE ROOT'S SPOOL, *** SO
    # *** INDEX 0 IS THE **SMALLEST** TENSION *** AND INDEX n-1 IS THE
    # *** **LARGEST**. *** AND GETTING THIS BACKWARDS MAKES THE TIP's
    # *** FORCE SIX TIMES TOO BIG — *** WHICH IS **SAFETY-CRITICAL** AND
    # *** INVISIBLE, *** BECAUSE BOTH ENDS OF THE ARRAY ARE FINITE.
    return tensions[0], tensions[-1]


def the_payload_at_the_tip(lay):
    """THE FORCE THE TIP CAN HOLD, N, AND WHAT IT COSTS THE MOTOR.

    *** AND THE **PAYLOAD** IS **NOT** THE TIP's FORCE: *** THE TIP's
    *** **CABLE** PULLS **ONE** WAY, *** AND A **GRIP** PULLS **BOTH** WAYS
    *** ON **TWO** CABLES, *** SO **ONE** CABLE's FORCE IS **ONE** SIDE OF
    *** THE GRIP, *** AND THE GRIP's FORCE IS **TWICE** THAT. *** *** AND
    *** THAT FACTOR OF TWO IS **THE WHOLE** DIFFERENCE BETWEEN "THE TIP's
    *** CABLE" AND "WHAT THE TIP CAN HOLD", *** AND IT WAS **NOWHERE** IN
    *** THE PROJECT.
    """
    t_tip, t_root = the_tip_force_from_the_layout(lay)
    # *** THE GRIP's FORCE: *** TWO CABLES, *** ONE ON EACH SIDE OF THE
    # *** OBJECT. *** AND BOTH ARE AT THE TIP's TENSION.
    grip = 2.0 * t_tip
    # *** AND THE MOTOR's COST: *** THE ROOT's TENSION **TIMES** THE
    # *** SPOOL's RADIUS.
    motor_nm = t_root * (SPOOL_R_MM / 1000.0)
    return {"the_t_tip_n": t_tip, "the_t_root_n": t_root,
            "the_grip_n": grip, "the_motor_nm": motor_nm,
            "the_duty": motor_nm / MOTOR_NM}


def main():
    print("=" * 78)
    print()
    print("THE TIP's PAYLOAD, FOR THE **NEW** DESIGN POINT")
    print()
    print("=" * 78)
    print()
    lay = vl.the_layout()
    dth = lay.dtheta_deg
    n = lay.unit_count
    print("  the layout: %d units, %.1f mm, the turn %.4f deg"
          % (n, lay.length_mm, dth))
    print()

    growth = the_growth(n, dth)
    t_tip_own = the_tip_tension(n, dth)
    t_tip_prod, t_root = the_tip_force_from_the_layout(lay)
    print("  THE FRICTION's GROWTH, ROOTWARD, OVER THE WHOLE ARM: %.4f"
          % growth)
    print("  the tip's tension, THIS MODULE:  %.4f N" % t_tip_own)
    print("  the tip's tension, v30_layout:    %.4f N" % t_tip_prod)
    print("  the root's tension, v30_layout:   %.4f N" % t_root)
    print()

    p = the_payload_at_the_tip(lay)
    print("  *** THE TIP's ONE CABLE PULLS:      %.3f N ***" % p["the_t_tip_n"])
    print("  *** THE GRIP (TWO CABLES):          %.3f N ***" % p["the_grip_n"])
    print("  *** THE MOTOR's COST AT THE ROOT:   %.4f N*m ***" % p["the_motor_nm"])
    print("  *** THE DUTY:                       %.4f (%0.2f %%) ***"
          % (p["the_duty"], 100.0 * p["the_duty"]))
    print()

    # *** AND THE **SWEEP**: *** WHAT THE TIP CAN HOLD **IF THE OBJECT'S
    # *** WEIGHT WERE THE WHOLE PROBLEM. *** THE GRIP MUST CARRY THE
    # *** OBJECT, *** AND THE OBJECT's WEIGHT RESTS ON THE CABLE, *** SO
    # *** THE GRIP's FORCE IS THE OBJECT's WEIGHT'S **DIRECTION's**
    # *** RESOLUTION. *** *** AND THE **FINGERTIP** IS THE LIMIT: *** THE
    # *** PRINTED TPU's **COMPRESSION** STRENGTH IS **MUCH** LOWER THAN
    # *** ITS **TENSILE** ONE, *** SO THE GRIP IS LIMITED BY THE **FINGER**,
    # *** NOT BY THE CABLE. *** *** AND THAT NUMBER IS **NOT** IN THE
    # *** PROJECT, *** SO IT IS REPORTED AS **A GAP**, *** NOT AS A NUMBER.
    print("  *** THE GRIP's LIMIT IS **THE PRINTED FINGER**, *** NOT THE")
    print("  *** CABLE: *** TPU's COMPRESSION STRENGTH IS NOT YET MEASURED")
    print("  *** IN THIS PROJECT, *** AND IT IS **LOWER** THAN ITS TENSILE")
    print("  *** ONE, *** SO THE GRIP's REAL LIMIT IS **UNKNOWN** AND MUST")
    print("  *** BE **MEASURED** ON A PRINTED COUPON.")
    print()

    notes = [
        {"the_check": "this module's tip tension agrees with "
                      "v30_layout's own tensions",
         "the_expect": "the difference under 0.001 N",
         "the_got": "the difference %.6f N" % abs(t_tip_own - t_tip_prod),
         "the_pass": abs(t_tip_own - t_tip_prod) < 1e-3},
        {"the_check": "the tip can hold a force worth grasping",
         "the_expect": "the grip is over 1 N",
         "the_got": "%.3f N" % p["the_grip_n"],
         "the_pass": p["the_grip_n"] > 1.0},
        {"the_check": "the motor's cost at the root IS the motor's "
                      "full torque -- the tension profile is DEFINED at "
                      "saturation, so this is an identity and NOT a "
                      "measure of headroom",
         "the_expect": "the duty is exactly 1.0000",
         "the_got": "%.6f" % p["the_duty"],
         "the_pass": abs(p["the_duty"] - 1.0) < 1e-6},
        {"the_check": "the friction's growth is what leaves the tip so "
                      "much less force than the root",
         "the_expect": "the tip is under a quarter of the root",
         "the_got": "the tip %.4f N, the root %.4f N, the ratio %.4f"
                    % (p["the_t_tip_n"], p["the_t_root_n"],
                       p["the_t_root_n"] / p["the_t_tip_n"]),
         "the_pass": (p["the_t_root_n"] / p["the_t_tip_n"]) > 4.0},
        {"the_check": "the friction's growth is inside the exponent",
         "the_expect": "the growth is e^(mu*theta*(n-1)), so it is NOT "
                       "the 42-unit point's growth",
         "the_got": "%.4f at %d units and %.4f deg"
                    % (growth, n, dth),
         "the_pass": abs(growth - the_growth(42, dth)) > 1e-6},
    ]
    nf = sum(1 for x in notes if not x["the_pass"])
    artefact = {"the_ok": nf == 0,
                "the_n_checks": len(notes),
                "the_n_failures": nf,
                "the_self_check": notes,
                "the_payload": p,
                "the_growth": growth,
                "the_t_tip_own_n": t_tip_own,
                "the_t_tip_prod_n": t_tip_prod,
                "the_n_units": n, "the_dtheta_deg": dth,
                "the_finger_compression_strength": None,
                "the_finger_strength_is_measured": False}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote %s" % OUT.name)
    print()
    print("  %d checks, %d failures" % (len(notes), nf))
    return 0 if nf == 0 else 1


if __name__ == '__main__':
    sys.exit(main())

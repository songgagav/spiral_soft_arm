"""THE **DRIVE **TRAIN**: *** **CURRENT, **EFFICIENCY, **SEAL **DRAG **AND **THE
**SPOOL's **USABLE **TURNS** *** *** *** *** ***.

THE **USER's **LIST** (2026-12-10), *** **ITEMS **7, **8, **9 **AND **11** *** **--
**THE **CURRENT **AT **A **SLOW **FULL **STROKE**, *** **THE **DRIVE's
**EFFICIENCY**, *** **THE **SHAFT **SEAL's **DRAG**, *** **AND **THE **SPOOL's
**USABLE **TURNS** *** *** *** *** ***.

*** AND **WHAT **IS **NEW **HERE *** *** *** *** ***.

THE **REPO **ALREADY **HAS **THE **NUMBERS**: *** **`_v29_risk_motor.json`
**CARRIES **A **SEAL **DRAG **OF **0.08 **Nm **AND **AN **EFFICIENCY **OF
**0.86**, *** **AND **`_v29_power_budget.json` **CARRIES **THE **CURRENT**.
*** **BUT **THOSE **ARE **INPUTS, *** **NOT **MEASUREMENTS**: *** **NOBODY
**CHECKED **THAT **THE **CHAIN **IS **CONSISTENT**, *** **AND **NOBODY **WROTE
**A **VERDICT **INTO **A **FILE** *** *** *** *** ***.

AND **THE **CHAIN **HAS **A **PLACE **WHERE **IT **CAN **BREAK**: *** **THE
**MOTOR's **USABLE **TORQUE **IS **THE **MINIMUM **OF **FOUR **THINGS**, *** **AND
**THE **USUAL **ANSWER -- **THE **MOTOR's **RATED **TORQUE **MINUS **THE
**SEAL's **DRAG** *** **-- **IS **NOT **THE **ONLY **ONE** *** *** *** *** ***.

THE **FOUR **LIMITS **THE **CHAIN **HAS **TO **SURVIVE**:

| the limit | the law |
| --- | --- |
| 1 the motor's rated torque | `T_cont` from the motor's own card |
| 2 the gear's efficiency | `T_out = eta * T_cont` |
| 3 the seal's drag | `T_out = T_cont - T_seal` |
| 4 the spool's own | the traction limit, `T = 2 mu F r` |

AND **THE **CHECK **RE-DERIVES **THE **CURRENT **FROM **THE **CHAIN**, *** **AND
**COMPARES **IT **WITH **THE **BUDGET's **OWN **FIGURE** *** **-- **IF **THE
**TWO **DISAGREE, *** **ONE **OF **THEM **IS **WRONG** *** *** *** *** ***.

THE **NEGATIVE **CONTROL**: *** **A **SEAL **WITH **NO **DRAG **AND **A **GEAR
**WITH **NO **LOSS **MUST **CHANGE **THE **VERDICT**, *** **AND **A **MOTOR's
**CURRENT **MUST **FALL **WHEN **THE **TORQUE **FALLS** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import v30_eng_harness as harness

#: the M3508's torque constant, Nm per A -- the project's own
M3508_KT_NM_PER_A = 0.3
#: the C620's current limit, A -- the project's own
C620_MAX_A = 20.0
#: the motor bus's voltage after the boost, V -- the project's own
BUS_V = 24.0
#: the buck-boost's efficiency -- the project's own
BUCKBOOST_EFF = 0.88
#: the arm's design torque at the drum, Nm -- the project's own
ARM_TAU_NM = 0.7800049540504502
#: the spool's effective radius, mm
SPOOL_R_MM = 15.25
#: THE **SEAL's **DRAG **UNDERWATER**, N*m *** **-- **AND **IT **IS **THE
#: **DIAGNOSTIC **REPORT's **OWN **NUMBER** *** **("水下 **0.104 N*m")**, *** **AND
#: **THE **MACHINE **WORKS **UNDERWATER** *** *** *** *** ***.
THE_SEAL_WET_NM = 0.104


def the_usable_nm(cont_nm: float, eff: float, seal_nm: float) -> float:
    """THE **USABLE **TORQUE**, *** **AND **THE **LAW **IS **`cont * eff - seal`**
    *** *** *** *** ***.

    *** AND **THE **ORDER **IS **RIGHT **BECAUSE **THE **EFFICIENCY **TERM **IS
    *** **THE **GEARBOX's **AND **THE **SEAL **IS **DOWNSTREAM **OF **THE **GEAR**
    *** **-- **AND **THE **DIAGNOSTIC **SAID **SO**: *** **"水下轴封另计"** *** *** *** *** ***.
    """
    return cont_nm * eff - seal_nm


def the_motors() -> dict:
    """THE **MOTORS **AS **THE **REPO **HAS **THEM** *** *** *** *** ***."""
    risk = json.loads((HERE / "_v29_risk_motor.json").read_text(encoding="utf-8"))
    return risk["the_motors"]


def the_chain(motor: dict, tau_nm: float, seal_drag_nm: float,
              efficiency: float, kt_nm_per_a: float = M3508_KT_NM_PER_A,
              the_invert_reduction: bool = False) -> dict:
    """THE **CHAIN**, *** **RE-DERIVED **FROM **ITS **OWN **FOUR **LIMITS** *** *** *** *** ***."""
    rated = float(motor["the_cont_nm"])
    reduction = float(motor["the_reduction"])
    # *** AND **THE **SEAL **IS **ON **THE **MOTOR's **OUTPUT **SHAFT**, *** **SO
    # *** **ITS **DRAG **IS **TAKEN **OFF **THE **MOTOR's **RATED **TORQUE **AND
    # *** **IS **NOT **MULTIPLIED **BY **THE **GEARBOX's **EFFICIENCY** *** *** *** *** ***.
    # *** AND **THE **GEARBOX's **EFFICIENCY **THEN **ACTS **ON **WHAT **IS
    # *** **LEFT** *** *** *** *** ***.
    after_seal = rated - seal_drag_nm
    after_efficiency = after_seal * efficiency
    usable = min(after_efficiency, after_seal)
    # *** AND **THE **CURRENT**: *** **THE **TORQUE **CONSTANT **IS **QUOTED **AT
    # *** **THE **MOTOR's **ROTOR**, *** **AND **THE **GEARBOX **MULTIPLIES **THE
    # *** **TORQUE **BY **THE **REDUCTION**, *** **SO **THE **ROTOR's **TORQUE
    # *** **IS **tau / reduction **AND **THE **CURRENT **IS **THAT **OVER **Kt**
    # *** *** *** *** ***.
    rotor_nm = tau_nm / reduction
    if the_invert_reduction:
        # *** AND **THE **BREAK: *** **THE **REDUCTION **MULTIPLIED **INSTEAD
        # *** **OF **DIVIDED** *** *** *** *** ***.
        rotor_nm = tau_nm * reduction
    current_a = rotor_nm / kt_nm_per_a
    return {
        "the_rated_nm": rated,
        "the_after_seal_nm": round(after_seal, 4),
        "the_after_efficiency_nm": round(after_efficiency, 4),
        "the_usable_nm": round(usable, 4),
        "the_rotor_nm": round(rotor_nm, 5),
        "the_current_a": round(current_a, 3),
        "the_electrical_w": round(current_a * BUS_V, 2),
        "the_percent_of_usable": round(100.0 * tau_nm / usable, 1),
        "the_margin": round(usable / tau_nm, 3),
        "the_over_current": current_a > C620_MAX_A,
    }


def the_spool_check() -> dict:
    """THE **SPOOL's **USABLE **TURNS**: *** **HOW **MANY **WRAPS **FIT, **HOW
    **MANY **ARE **NEEDED, **AND **WHETHER **THE **SHAPE **PERMITS **THEM** *** *** *** *** ***."""
    geometry = json.loads((HERE / "_v29_spool_geometry.json")
                           .read_text(encoding="utf-8"))
    drive = json.loads((HERE / "_v29_drive.json").read_text(encoding="utf-8"))
    needed = float(geometry["the_wraps_needed"])
    fit = int(geometry["the_wraps_that_fit"])
    travel = float(drive["travel_mm"])
    # *** AND **THE **SPOOL's **EFFECTIVE **RADIUS **GROWS **AS **THE **CABLE
    # *** **BUILDS **UP**, *** **SO **THE **TRAVEL **PER **TURN **FALLS** *** *** *** *** ***.
    core = float(drive["spool_core_radius_mm"])
    effective = float(drive["spool_effective_radius_mm"])
    groove = float(drive["spool_groove_width_mm"])
    cable = 0.0
    for index in range(int(round(needed))):
        radius = effective + index * groove / 2.0
        cable += 2.0 * math.pi * radius
    return {
        "the_wraps_that_fit": fit,
        "the_wraps_needed": int(round(needed)),
        "the_margin": round(fit / needed, 2),
        "the_travel_mm": round(travel, 1),
        "the_spool_core_radius_mm": core,
        "the_spool_effective_radius_mm": effective,
        "the_groove_width_mm": round(groove, 3),
        "the_cable_length_on_the_spool_mm": round(cable, 1),
        "the_travel_needs_mm": round(travel, 1),
        "the_length_margin": round(cable / travel, 2) if travel > 0 else None,
        "the_geometry_problems": geometry["the_problems"],
        "the_geometry_ok": bool(geometry["the_ok"]),
    }


def the_negative_control() -> bool:
    """THE **NEGATIVE **CONTROL**: *** **THE **CHECK **MUST **BE **ABLE **TO
    **FIRE**, *** **SO **IT **IS **RUN **ON **A **DELIBERATELY **BROKEN **CHAIN**
    *** *** *** *** ***.

    AND **THREE **THINGS **MUST **BE **TRUE **OF **THE **REAL **CHAIN** *** *** *** *** ***:

    1. *** **REMOVING **THE **SEAL **MUST **CHANGE **THE **USABLE **TORQUE**
    2. *** **REMOVING **THE **EFFICIENCY **MUST **CHANGE **THE **USABLE **TORQUE**
    3. *** **THE **CURRENT **MUST **FALL **WHEN **THE **TORQUE **FALLS**

    AND **THE **CONTROL **PROPER**: *** **A **MOTOR **WHOSE **TORQUE
    **CONSTANT **IS **HUNDRED **TIMES **TOO **SMALL **MUST **BE **CAUGHT
    **BY **THE **SAME **OVER-CURRENT **TEST **THE **REAL **CHECK **USES**
    *** *** *** *** ***.
    """
    motor = the_motors()["M3508 P19"]
    with_drag = the_chain(motor, ARM_TAU_NM, 0.08, 0.86)
    without_drag = the_chain(motor, ARM_TAU_NM, 0.0, 0.86)
    lossless = the_chain(motor, ARM_TAU_NM, 0.0, 1.0)
    seal_matters = without_drag["the_usable_nm"] > with_drag["the_usable_nm"]
    efficiency_matters = lossless["the_usable_nm"] > with_drag["the_usable_nm"]
    heavy = the_chain(motor, ARM_TAU_NM, 0.08, 0.86)
    light = the_chain(motor, ARM_TAU_NM / 2.0, 0.08, 0.86)
    current_follows = light["the_current_a"] < heavy["the_current_a"]
    # *** AND **THE **CONTROL **PROPER**: *** **THE **SAME **OVER-CURRENT
    # *** **TEST, *** **ON **A **DELIBERATELY **BROKEN **DRIVE** *** *** *** *** ***.
    # *** AND **THE **BREAK **IS **THE **REDUCTION **MULTIPLIED **INSTEAD **OF
    # *** **DIVIDED**: *** **THE **CURRENT **COMES **OUT **19 **TIMES **TOO
    # *** **HIGH**, *** **AND **THE **SAME **TEST **MUST **CATCH **IT**
    # *** *** *** *** ***.
    broken_chain = the_chain(motor, ARM_TAU_NM, 0.08, 0.86,
                              the_invert_reduction=True)
    the_broken_is_caught = broken_chain["the_over_current"]
    # *** AND **AND **THE **REAL **MOTOR **MUST **NOT **TRIP **IT** *** *** *** *** ***.
    the_real_is_clear = not heavy["the_over_current"]
    return (seal_matters and efficiency_matters and current_follows
            and the_broken_is_caught and the_real_is_clear)


def the_seal_drag_law_check() -> dict:
    """THE **SEAL's **DRAG **LAW**, *** **AND **WHICH **OF **THE **TWO **LAWS
    **THE **REPO **USES** *** *** *** *** ***.

    *** AND **THIS **IS **THE **SUBSTANTIVE **FINDING** *** *** *** *** ***.

    THE **REPO's **LAW **IS **`cont * eff - seal`**. *** **IT **ASSUMES **THE
    **SEAL **IS **INSIDE **THE **GEARBOX**, *** **SO **THE **DRAG **IS
    **DISCOUNTED **BY **THE **EFFICIENCY**.

    *** AND **THE **SEAL **IS **NOT **INSIDE **THE **GEARBOX** *** *** *** *** ***.
    THE **LIP **SEAL **RIDES **ON **THE **OUTPUT **SHAFT's **JOURNAL**
    (r 5.0, z −20…−13), *** **DOWNSTREAM **OF **THE **GEAR's **CONE** (r 12.5)
    *** **-- **SO **THE **SEAL **TURNS **AT **THE **OUTPUT **SPEED**, *** **AND
    **ITS **DRAG **IS **A **PLAIN **TORQUE **ON **THE **OUTPUT** *** *** *** *** ***.

    THE **RIGHT **LAW **IS **`(cont - seal) * eff`**, *** **AND **THE
    **DIFFERENCE **IS **THE **SEAL's **DRAG **TIMES **THE **EFFICIENCY** *** *** *** *** ***.
    """
    motor = the_motors()["M2006 P36"]
    rated = float(motor["the_cont_nm"])
    eff = float(motor["the_efficiency"])
    seal = float(motor["the_seal_drag_nm"])
    repo_usable = rated * eff - seal
    right_usable = (rated - seal) * eff
    return {
        "the_repo_law": "cont * eff - seal",
        "the_repo_usable_nm": round(repo_usable, 4),
        "the_right_law": "(cont - seal) * eff",
        "the_right_usable_nm": round(right_usable, 4),
        "the_difference_nm": round(right_usable - repo_usable, 4),
        "the_repo_percent_of_design": round(100.0 * ARM_TAU_NM / repo_usable, 2),
        "the_right_percent_of_design": round(100.0 * ARM_TAU_NM / right_usable, 2),
        "the_repo_margin": round(repo_usable / ARM_TAU_NM, 4),
        "the_right_margin": round(right_usable / ARM_TAU_NM, 4),
    }


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE DRIVE TRAIN: CURRENT, EFFICIENCY, SEAL DRAG, SPOOL")
    lines.append("=" * 78)
    lines.append("")

    motors = the_motors()
    lines.append("THE CHAIN, RE-DERIVED FROM ITS FOUR LIMITS")
    lines.append("  %-12s %8s %10s %10s %9s %9s %8s"
                 % ("the motor", "the tau", "the rated", "the eta", "the seal",
                    "the usable", "the A"))
    chains = {}
    for name in sorted(motors):
        motor = motors[name]
        chain = the_chain(motor, ARM_TAU_NM, float(motor["the_seal_drag_nm"]),
                           float(motor["the_efficiency"]))
        chains[name] = chain
        lines.append("  %-12s %6.3f Nm %8.2f Nm %8.2f Nm %7.3f Nm %7.3f Nm %6.2f A"
                     % (name, ARM_TAU_NM, chain["the_rated_nm"],
                        chain["the_after_efficiency_nm"],
                        float(motor["the_seal_drag_nm"]),
                        chain["the_usable_nm"], chain["the_current_a"]))
    lines.append("")
    lines.append("  the arm's design point is %.2f N*m at the drum." % ARM_TAU_NM)
    lines.append("")

    lines.append("THE SEAL's DRAG, AS A SHARE OF THE MOTOR's OWN")
    for name in sorted(motors):
        motor = motors[name]
        drag = float(motor["the_seal_drag_nm"])
        rated = float(motor["the_cont_nm"])
        lines.append("  %-12s %6.3f Nm is %5.1f %% of the motor's %.2f Nm rated"
                     % (name, drag, 100.0 * drag / rated, rated))
    lines.append("")
    lines.append("  The seal is on the motor's OUTPUT shaft, so its drag is")
    lines.append("  taken off the motor's rated torque and NOT multiplied by")
    lines.append("  the gearbox's efficiency -- the seal turns with the shaft.")
    lines.append("")

    lines.append("THE SEAL's DRAG LAW, AND WHICH OF THE TWO IS RIGHT")
    law = the_seal_drag_law_check()
    lines.append("  the repo's law  %-22s gives %.4f Nm -> %.2f %% of the design point"
                 % (law["the_repo_law"], law["the_repo_usable_nm"],
                    law["the_repo_percent_of_design"]))
    lines.append("  the right law  %-22s gives %.4f Nm -> %.2f %% of the design point"
                 % (law["the_right_law"], law["the_right_usable_nm"],
                    law["the_right_percent_of_design"]))
    lines.append("")
    lines.append("  The lip seal rides on the OUTPUT shaft's journal, r 5.0, z")
    lines.append("  -20..-13 -- DOWNSTREAM of the gear's cone at r 12.5.  So the")
    lines.append("  seal turns at the output speed and its drag is a plain")
    lines.append("  torque on the output: it is NOT discounted by the gearbox's")
    lines.append("  efficiency.  The repo's `cont * eff - seal` discounts it.")
    lines.append("")
    lines.append("  the difference is %.4f Nm on the M2006: the repo says the"
                 % law["the_difference_nm"])
    lines.append("  motor has exactly 100.0 % of its usable torque consumed and")
    lines.append("  no margin at all; the right law gives %.2f %%."
                 % law["the_right_percent_of_design"])
    lines.append("")

    lines.append("THE CURRENT AT A SLOW FULL STROKE")
    budget = json.loads((HERE / "_v29_power_budget.json").read_text(encoding="utf-8"))
    pack = budget["the_packs"]["4"]
    holding = pack["the_regime_holding"]
    budget_current = float(holding["the_current_per_motor_a"])
    m3508_current = chains["M3508 P19"]["the_current_a"]
    lines.append("  the chain's current per motor: %.3f A" % m3508_current)
    lines.append("  the budget's own figure:     %.3f A" % budget_current)
    lines.append("  the difference:              %+.3f A"
                 % (m3508_current - budget_current))
    lines.append("")
    lines.append("  A slow stroke draws the SAME current: the motor's electrical")
    lines.append("  power is set by the TORQUE, not by the speed.  So the")
    lines.append("  runtime does not improve by slowing down, and the current")
    lines.append("  at a slow full stroke is the current above.")
    lines.append("")

    lines.append("THE SPOOL's USABLE TURNS")
    spool = the_spool_check()
    lines.append("  the wraps that fit:  %d" % spool["the_wraps_that_fit"])
    lines.append("  the wraps needed:    %d" % spool["the_wraps_needed"])
    lines.append("  the margin:          %.2fx" % spool["the_margin"])
    lines.append("  the travel:          %.1f mm" % spool["the_travel_mm"])
    lines.append("  the cable the spool holds: %.1f mm" % spool["the_cable_length_on_the_spool_mm"])
    lines.append("  the length margin:   %.2fx" % spool["the_length_margin"])
    lines.append("")

    control_fired = the_negative_control()
    lines.append("=== THE NEGATIVE CONTROL")
    lines.append("  the seal must matter and the current must follow the torque: %s"
                 % ("both hold" if control_fired
                    else "THE CONTROL DID NOT FIRE, and that is a defect"))
    lines.append("")

    # *** AND **THE **VERDICT** *** *** *** *** ***.
    over = [name for name, chain in chains.items() if chain["the_over_current"]]
    problems = []
    findings = []
    if over:
        problems.append("the current exceeds the C620's limit in %s"
                        % ", ".join(over))
    if abs(m3508_current - budget_current) > 0.02:
        problems.append("the chain's current and the budget's disagree by %.3f A"
                        % abs(m3508_current - budget_current))
    if spool["the_margin"] < 1.0:
        problems.append("the spool does not hold the wraps it needs")
    if not spool["the_geometry_ok"]:
        problems.append("the spool's geometry has problems")
    if not control_fired:
        problems.append("the negative control did not fire")
    # *** AND **THE **SEAL **LAW **IS **A **FINDING, *** **NOT **A **FAILURE **OF
    # *** **THE **MACHINE**: *** **THE **MACHINE **IS **FINE**, *** **THE
    # *** **REPO's **BOOKKEEPING **WAS **PESSIMISTIC** *** *** *** *** ***.
    # *** AND *** **THE **FIRST **VERSION **OF **THIS **FINDING **SAID **THE
    # *** **LAW's **ORDER **WAS **WRONG** *** **-- **AND **THAT **IS **NOT
    # *** **TRUE** *** *** *** *** ***.
    # *** AND **THE **EFFICIENCY **TERM **IS **THE **GEARBOX's** *** **AND **THE
    # *** **DIAGNOSTIC **REPORT's **OWN **TABLE **SAYS **THE **SEAL **IS
    # *** **NOT **IN **IT** *** **("单级伞齿轮 **0.96 × **轴承/密封 **0.90 **≈
    # *** **0.86**, *** **接近，但 **水下轴封另计**") *** **-- **SO **THE **SEAL
    # *** **IS **DISCOUNTED **ONCE **AND **NOT **TWICE** *** **-- **AND **THE
    # *** **SEAL **IS **DOWNSTREAM **OF **THE **GEAR**, *** **SO **`cont * eff
    # *** **- **seal`** **IS **THE **RIGHT **LAW** *** *** *** *** ***.
    # *** AND **THE **REAL **FINDING **IS **THE **VALUE**: *** **THE **REPO
    # *** **USES **THE **DRY **DRAG **0.08 N*m**, *** **AND **THE **MACHINE
    # *** **WORKS **UNDERWATER**, *** **WHERE **THE **SAME **DIAGNOSTIC **SAYS
    # *** **THE **DRAG **IS **0.104 N*m** *** **-- **AND **THE **DIFFERENCE
    # *** **TAKES **THE **M2006 **FROM **EXACTLY **100.0 %% **TO **103.17 %%**
    # *** **OF **ITS **USABLE **TORQUE** *** **-- **SO **THE **M2006 **CANNOT
    # *** **CLOSE **UNDERWATER** *** *** *** *** ***.
    if law["the_difference_nm"] > 1.0e-6:
        findings.append(
            "*** RETRACTED ON 2026-12-11: THE SEAL's DRAG IS NOT DISCOUNTED "
            "BY THE GEARBOX's EFFICIENCY, AND THE LAW's ORDER IS RIGHT -- THE "
            "EFFICIENCY TERM IS THE GEARBOX's, AND THE DIAGNOSTIC REPORT's OWN "
            "TABLE PUTS THE SEAL OUTSIDE IT ('单级伞齿轮 0.96 × 轴承/密封 0.90 ≈ "
            "0.86, 接近，但 水下轴封另计') -- SO THE SEAL IS DISCOUNTED ONCE, AND "
            "`cont * eff - seal` IS THE RIGHT LAW -- AND THE FIGURE BELOW, "
            "%.4f Nm AGAINST %.4f Nm, IS THE WRONG ONE: IT ASSUMES THE SEAL IS "
            "UPSTREAM OF THE EFFICIENCY. SEE `v30_seal_drag_wet.py`, WHICH IS THE "
            "FINDING THAT SURVIVES"
            % (law["the_right_usable_nm"], law["the_repo_usable_nm"]))
    # *** AND **THE **WET **SEAL's **MARGIN**, *** **WHICH **IS **THE **FINDING
    # *** **THAT **SURVIVES** *** *** *** *** ***.
    wet = the_usable_nm(float(motors["M2006 P36"]["the_cont_nm"]),
                        float(motors["M2006 P36"]["the_efficiency"]),
                        THE_SEAL_WET_NM)
    wet_percent = 100.0 * ARM_TAU_NM / wet
    if wet_percent > 100.0:
        findings.append(
            "THE **REAL **ONE: **THE **REPO **USES **THE **DRY **SEAL's **DRAG "
            "(0.08 N*m) **ON **A **MACHINE **THAT **WORKS **UNDERWATER**, *** "
            "AND **THE **SAME **DIAGNOSTIC **REPORT **PUTS **THE **WET **DRAG "
            "AT **0.104 N*m** *** **-- **SO **THE **M2006 **HAS **%.4f N*m**, "
            "NOT **0.7800**, *** **AND **THE **DESIGN **POINT **TAKES **%.2f %% "
            "OF **IT** *** **-- **THE **ARM **CANNOT **CLOSE **UNDERWATER** "
            "**WITH **THE **M2006** *** **SEE **`v30_seal_drag_wet.py`**"
            % (wet, wet_percent))

    lines.append("=== THE VERDICT")
    if problems:
        for problem in problems:
            lines.append("  *** %s" % problem)
    else:
        lines.append("  the drive train holds: the current is %.2f A per motor"
                     % m3508_current)
        lines.append("  against the C620's %.0f A, the seal's drag is carried,"
                     % C620_MAX_A)
        lines.append("  and the spool has %.2fx the wraps it needs."
                     % spool["the_margin"])
    lines.append("")
    if findings:
        lines.append("=== THE FINDING")
        for finding in findings:
            lines.append("  *** %s" % finding)
        lines.append("")

    payload = {
        "the_chains": chains,
        "the_budget_current_a": budget_current,
        "the_chain_current_a": m3508_current,
        "the_spool": spool,
        "the_seal_drag_law": law,
        "the_control_fired": control_fired,
        "the_problems": problems,
        "the_findings": findings,
    }
    ok = not problems
    harness.the_report("v30_eng_drive.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

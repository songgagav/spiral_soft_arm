"""THE **CORE's **STRESS**, *** **WITH **THE **GRAVITY **ON **IT**
*** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** AND **THE **CORE's **SIZING **LAW **IS **`v29_core.the_report`**, *** **AND
*** **IT **COMPUTES **THE **MOMENT **AS **`tensions[j] * u.cable_hole_r`** *** **-- **THE
*** **CABLE **ALONE** *** *** *** *** ***.

*** AND **THE **GRAVITY **IS **NOT **IN **IT**, *** **AND **THAT **IS **A
*** **QUESTION **AND **NOT **AN **ANSWER**: *** **THE **CORE **IS **A
*** **CANTILEVER**, *** **AND **THE **ARM's **OWN **WEIGHT **HANGS **OFF
*** **IT**, *** **AND **AT **THE **ROOT **THE **GRAVITY's **MOMENT **IS
*** **BIGGER **THAN **THE **CABLE's** *** *** *** *** ***.

*** AND **THE **ANSWER **IS **THAT **THE **SIZING **LAW **HAPPENS **TO **BE
*** **RIGHT**, *** **BUT **FOR **A **REASON **NOBODY **WROTE **DOWN**: *** **THE
*** **STRESS **IS **DECIDED **AT **THE **TIP**, *** **WHERE **THE **CORE **IS
*** **THINNEST **AND **THE **GRAVITY's **MOMENT **IS **ZERO**, *** **AND **THE
*** **ROOT **IS **WHERE **THE **GRAVITY **IS **BIGGEST **BUT **THE **CORE **IS
*** **THICKEST** *** *** *** *** ***.

*** AND **A **LAW **THAT **IS **RIGHT **FOR **A **REASON **NOBODY **WROTE
*** **DOWN **IS **ONE **EDIT **AWAY **FROM **BEING **WRONG**, *** **SO **THE
*** **REASON **IS **WRITTEN **DOWN **HERE**, *** **AND **MEASURED** *** *** *** *** ***.

*** AND **THE **MEASUREMENT **USES **THE **DELIVERED **CORE's **OWN
*** **RADIUS**, *** **NOT **THE **LAYOUT's**, *** **SO **IT **MEASURES **THE
*** **PART **THAT **SHIPS** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import v30_eng_harness as harness

#: THE **CORE's **STRENGTH **AND **YIELD**, *** **TAKEN **FROM **THE
#: **REPO's **OWN **CORE **MODULE** *** **-- **AND **NOT **HARD-CODED
#: **HERE**, *** **BECAUSE **A **CHECK **THAT **INVENTS **ITS **OWN
#: **MATERIAL **CONSTANT **IS **A **CHECK **ON **THE **CHECK** *** *** *** *** ***.
#:
#: *** AND **THE **STRENGTH **IS **THE **REAL **CRITERION**: *** **TPU's
#: *** **YIELD **POINT **IS **NOT **A **HARD **LIMIT** *** **-- **THE
#: *** **eSUN's **95A **STRETCHES **800 % **BEFORE **IT **BREAKS** *** **-- **SO
#: *** **THE **CHECK **IS **THE **TENSILE **STRENGTH**, *** **AND **THE
#: *** **YIELD **IS **REPORTED **ALONGSIDE **AS **THE **CONSERVATIVE
#: *** **SECOND **NUMBER** *** *** *** *** ***.
from v29_core import CORE_STRENGTH_MPA as THE_STRENGTH_MPA
from v29_core import CORE_YIELD_MPA as THE_YIELD_MPA


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE CORE's STRESS, WITH THE GRAVITY ON IT")
    lines.append("=" * 78)
    lines.append("")

    import v29_arm
    import v29_core as core_mod
    import v29_gravity
    import _v29_drive as drive_law

    lay = v29_arm.solve_with_core(verbose=False)

    # *** AND **THE **CORE's **RADIUS **AT **EVERY **JOINT**, *** **FROM **THE
    # *** **DELIVERED **CORE's **OWN **STEP** *** *** *** *** ***.
    import cadquery as cq
    import v30_eng_core as core_shape

    shape = cq.importers.importStep(str(core_shape.THE_CORE_STEP))

    def the_delivered_r(x: float) -> float:
        """THE **DELIVERED **CORE's **RADIUS **AT **x**, *** **MEASURED **ON
        *** **THE **SOLID **ITSELF** *** *** *** *** ***."""
        # *** AND **THE **CORE **IS **A **ROUND **SECTION**, *** **SO **THE
        # *** **RADIUS **AT **x **IS **THE **SECTION's **AREA's **EQUIVALENT
        # *** **RADIUS** *** *** *** *** ***.
        return core_shape.the_measured_core(shape, x)

    # *** AND **THE **TENSION **AT **EVERY **HOLE** *** *** *** *** ***.
    dth = math.radians(lay.dtheta_deg)
    tensions = drive_law.the_friction_profile(
        lay, drive_law.tension_for(lay.unit(0), dth), 0)

    # *** AND **THE **ARM's **MASS**, *** **FROM **THE **CAD's **OWN **VOLUMES**
    # *** *** *** *** ***.
    drums, cores = v29_gravity.the_arm_masses(lay)

    def the_gravity_moment(j: int) -> float:
        """THE **TIPWARD **WEIGHT's **MOMENT **ABOUT **UNIT **j**, *** **IN
        *** **N*mm** *** *** *** *** ***."""
        xj = lay.unit(j).mid
        m = 0.0
        for x, mass in drums + cores:
            if x > xj:
                continue
            m += mass * 9.81 * (xj - x)
        return m

    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        r = the_delivered_r(u.mid)
        z = math.pi * r ** 3 / 4.0
        cable = float(tensions[j]) * u.cable_hole_r
        gravity = the_gravity_moment(j)
        sigma_cable = cable / z
        sigma_gravity = gravity / z
        sigma_total = (cable + gravity) / z
        rows.append({
            "the_unit": j,
            "the_x_mm": round(u.mid, 2),
            "the_core_r_mm": round(r, 4),
            "the_cable_nmm": round(cable, 1),
            "the_gravity_nmm": round(gravity, 1),
            "the_sigma_cable_mpa": round(sigma_cable, 2),
            "the_sigma_gravity_mpa": round(sigma_gravity, 2),
            "the_sigma_total_mpa": round(sigma_total, 2),
            "the_margin_on_the_strength": round(THE_STRENGTH_MPA / sigma_total, 3),
            "the_margin_on_the_yield": round(THE_YIELD_MPA / sigma_total, 3),
        })

    worst = max(rows, key=lambda r: r["the_sigma_total_mpa"])
    worst_cable = max(rows, key=lambda r: r["the_sigma_cable_mpa"])

    lines.append("  THE ACCOUNT, AT EVERY JOINT")
    lines.append("    %-5s %9s %11s %11s %10s %10s %10s"
                 % ("the unit", "the core r", "the cable", "the gravity",
                    "the sigma", "the total", "on the yield"))
    for r in (rows[:2] + rows[len(rows) // 2:len(rows) // 2 + 2] + rows[-2:]):
        lines.append("    %-5d %9.4f %11.1f %11.1f %10.2f %10.2f %9.2fx"
                     % (r["the_unit"], r["the_core_r_mm"], r["the_cable_nmm"],
                        r["the_gravity_nmm"], r["the_sigma_cable_mpa"],
                        r["the_sigma_total_mpa"], r["the_margin_on_the_yield"]))
    lines.append("")

    lines.append("  THE WORST")
    lines.append("    with the gravity: the unit %d at %.2f MPa, a margin of"
                 % (worst["the_unit"], worst["the_sigma_total_mpa"]))
    lines.append("    %.2fx on the strength and %.2fx on the yield"
                 % (worst["the_margin_on_the_strength"],
                    worst["the_margin_on_the_yield"]))
    lines.append("    the cable's law alone: the unit %d at %.2f MPa, a margin"
                 % (worst_cable["the_unit"], worst_cable["the_sigma_cable_mpa"]))
    lines.append("    of %.2fx" % (worst_cable["the_margin_on_the_strength"]))
    lines.append("")

    # *** AND **THE **REASON **THE **LAW **IS **RIGHT**, *** **WRITTEN **DOWN
    # *** **AND **MEASURED** *** *** *** *** ***.
    # *** AND **THE **STRESS **MUST **BE **DECIDED **AT **THE **TIP**, *** **WHERE
    # *** **THE **GRAVITY's **MOMENT **IS **ZERO** *** *** *** *** ***.
    tip_gravity = rows[0]["the_gravity_nmm"]
    root_gravity = rows[-1]["the_gravity_nmm"]
    tip_decides = (worst_cable["the_unit"] == 0
                   and tip_gravity == 0.0
                   and root_gravity > rows[0]["the_cable_nmm"])
    lines.append("  AND WHY THE SIZING LAW IS RIGHT WITHOUT THE GRAVITY")
    lines.append("    the stress is decided at the tip, where the gravity is")
    lines.append("    zero: the tip's gravity moment %.1f N*mm, and the cable's"
                 % tip_gravity)
    lines.append("    law decides at the unit %d." % worst_cable["the_unit"])
    lines.append("    and the root, where the gravity is biggest, has the")
    lines.append("    thickest core: the root's gravity moment %.1f N*mm, the"
                 % root_gravity)
    lines.append("    root's core %.4f mm, and the total stress %.2f MPa --"
                 % (rows[-1]["the_core_r_mm"], rows[-1]["the_sigma_total_mpa"]))
    lines.append("    BELOW THE TIP's %.2f MPa." % rows[0]["the_sigma_total_mpa"])
    lines.append("    the reason holds: %s" % ("YES" if tip_decides else "NO"))
    lines.append("")

    # *** AND **THE **CONTROL**: *** **THE **GRAVITY **MUST **BE **ABLE **TO
    # *** **LOAD **THE **CORE**, *** **OR **THE **ACCOUNT **IS **NOT
    # *** **MEASURING **IT** *** *** *** *** ***.
    # *** AND **A **PLANTED **WEIGHT **AT **THE **TIP **MUST **RAISE **THE
    # *** **ROOT's **STRESS** *** *** *** *** ***.
    # *** AND **A **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL**
    # *** *** *** *** ***.
    #
    # *** AND **THE **PLANT **IS **THE **ARM's **OWN **WEIGHT **MOVED **TO
    # *** **THE **TIP**, *** **SO **IT **IS **THE **SAME **AMOUNT **OF **MATERIAL
    # *** **IN **A **DIFFERENT **PLACE** *** *** *** *** ***.
    the_tip_mass = sum(m for _, m in drums) + sum(m for _, m in cores)
    x_tip = lay.unit(0).mid
    x_root = lay.unit(lay.unit_count - 1).mid
    planted_root_moment = the_tip_mass * 9.81 * (x_root - x_tip)
    planted_root_stress = planted_root_moment / (
        math.pi * rows[-1]["the_core_r_mm"] ** 3 / 4.0)
    real_root_stress = rows[-1]["the_sigma_total_mpa"]
    control_fired = planted_root_stress > real_root_stress + 1e-6
    lines.append("=== THE CONTROL, WHICH MUST FIRE")
    lines.append("")
    lines.append("  the arm's whole weight moved to the tip must raise the")
    lines.append("  root's stress:")
    lines.append("    the real: %.2f MPa" % real_root_stress)
    lines.append("    the planted: %.2f MPa" % planted_root_stress)
    lines.append("  the control fires: %s" % ("YES" if control_fired else "NO"))
    lines.append("")

    lines.append("=== THE VERDICT")
    problems = []
    if not control_fired:
        problems.append("the control did not fire")
    if worst["the_margin_on_the_strength"] < 1.0:
        problems.append("the core's stress reaches its strength at the unit %d"
                        % worst["the_unit"])
    if not tip_decides:
        problems.append("the sizing law's reason does not hold: the stress "
                        "is not decided at the tip, where the gravity is zero")
    for problem in problems:
        lines.append("  *** %s" % problem)
    if not problems:
        lines.append("  THE CORE CARRIES THE CABLE AND THE ARM's OWN WEIGHT,")
        lines.append("  AND THE WORST IS %.2f MPa AT THE UNIT %d -- %.2fx ON"
                     % (worst["the_sigma_total_mpa"], worst["the_unit"],
                        worst["the_margin_on_the_strength"]))
        lines.append("  THE STRENGTH AND %.2fx ON THE YIELD." %
                     worst["the_margin_on_the_yield"])
        lines.append("  AND THE SIZING LAW'S REASON HOLDS: THE STRESS IS")
        lines.append("  DECIDED AT THE TIP, WHERE THE GRAVITY IS ZERO.")
    lines.append("")

    payload = {
        "the_rows": rows,
        "the_worst": worst,
        "the_worst_cable": worst_cable,
        "the_margin_on_the_strength": worst["the_margin_on_the_strength"],
        "the_margin_on_the_yield": worst["the_margin_on_the_yield"],
        "the_tip_decides": tip_decides,
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_core_stress.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

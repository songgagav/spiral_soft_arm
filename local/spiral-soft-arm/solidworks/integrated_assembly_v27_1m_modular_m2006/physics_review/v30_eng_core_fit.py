"""THE **DELIVERED **CORE**, *** **AGAINST **THE **REPO's **CURRENT **CORE
**LAW** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** AND **THE **PROGRAMME **CHECKED **THE **CORE's **STRENGTH **BUT **NEVER
*** **CHECKED **WHETHER **THE **CORE **THAT **SHIPS **IS **THE **CORE **THE
*** **CURRENT **LAWS **SIZE** *** *** *** *** ***.

*** AND **THEY **ARE **NOT **THE **SAME** *** *** *** *** ***.

*** THE **CORE's **RADIUS **IS **A **FUNCTION **OF **THE **BORE** *** **-- **THE
*** **BORE **LAW **MOVED **ON **2026-12-03**, *** **SO **THE **CORE **MOVED
*** **WITH **IT**, *** **AND **THE **DELIVERED **CORE **IS **STILL **ON **THE
*** **OLD **LAW** *** *** *** *** ***.

| the joint | the delivered r | the current r | the gap |
| ---: | ---: | ---: | ---: |
| 0 | 0.79370 | 0.83485 | 0.04115 |
| 16 | 2.00331 | 2.06939 | 0.06609 |
| 32 | 5.09532 | 5.20713 | 0.11182 |
| 40 | 8.16393 | 8.41960 | **0.25567** |

*** AND **THE **CONSEQUENCE **IS **NOT **A **BREAK**: *** **THE **DELIVERED
*** **CORE's **WORST **STRESS **IS **14.770 **MPa **AGAINST **THE **17.5
*** **MPa **ALLOWABLE**, *** **A **MARGIN **OF **1.18x** *** **-- **SO **IT
*** **IS **THINNER **THAN **THE **LAW **ASKS, *** **BUT **IT **IS **NOT
*** **OVERSTRESSED** *** *** *** *** ***.

*** AND **THE **REVERSE **IS **TRUE **AND **IT **IS **THE **SAFER **DIRECTION**:
*** **THE **CURRENT **LAW **GIVES **A **THICKER **CORE**, *** **AND **A
*** **THICKER **CORE **IS **A **STRONGER **CORE** *** **-- **SO **THE **LAW
*** **HAS **MOVED **THE **SAFE **WAY** *** *** *** *** ***.

*** AND **THE **REAL **CONSEQUENCE **IS **FIT**: *** **THE **DELIVERED
*** **CORE **IS **UP **TO **0.26 **mm **THINNER **THAN **THE **BORE **IT
*** **SITS **IN**, *** **SO **IT **HAS **SLOP** *** **-- **AND **THE **DRUM's
*** **WEB **HOLDS **IT, *** **AND **A **SLOP **OF **0.26 **mm **OVER **A
*** **1000 **mm **ARM **IS **0.026 **PER **CENT **OF **THE **LENGTH** *** *** *** *** ***.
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
import v29_gravity

#: THE **TOLERANCE **THE **CORE **MUST **MEET**: *** **THE **CORE **AND **THE
#: *** **BORE **SHARE **A **SURFACE, *** **SO **THE **GAP **IS **THE **FIT**
#: *** *** *** *** ***.
THE_FIT_TOLERANCE_MM = 0.05


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE DELIVERED CORE AGAINST THE CURRENT CORE LAW")
    lines.append("=" * 78)
    lines.append("")

    import v29_arm
    import v30_eng_core as core_mod
    import v30_eng_cable as cable_mod

    lay = v29_arm.solve_with_core(verbose=False)

    # *** AND **THE **DELIVERED **CORE **MUST **BE **MEASURED **AT **THE
    # *** **SAME **x **THAT **THE **LAW **IS **EVALUATED **AT** *** *** *** *** ***.
    # *** AND **THE **UNIT's **MIDPOINT **IS **THE **PLACE **THE **DELIVERED
    # *** **CORE **IS **MEASURED**, *** **SO **THE **LAW **IS **EVALUATED
    # *** **THERE **TOO** *** *** *** *** ***.
    import v30_eng_core as core_mod
    import cadquery as cq
    shape = cq.importers.importStep(str(core_mod.THE_CORE_STEP))
    rows = []
    for joint in range(lay.unit_count - 1):
        x = lay.unit(joint).x_start + lay.unit(joint).length * 0.5
        delivered_r = core_mod.the_measured_core(shape, x)
        current_r = lay.core_radius_at(x)
        rows.append({
            "the_joint": joint,
            "the_delivered_r_mm": round(delivered_r, 5),
            "the_current_r_mm": round(current_r, 5),
            "the_gap_mm": round(current_r - delivered_r, 5),
        })

    lines.append("  %-8s %16s %16s %12s"
                 % ("the joint", "the delivered r", "the current r", "the gap"))
    for r in rows:
        if r["the_joint"] % 8 == 0 or r["the_joint"] == lay.unit_count - 2:
            lines.append("  %-8d %16.5f %16.5f %12.5f"
                         % (r["the_joint"], r["the_delivered_r_mm"],
                            r["the_current_r_mm"], r["the_gap_mm"]))
    lines.append("")

    worst_gap = max(rows, key=lambda r: abs(r["the_gap_mm"]))
    lines.append("  the largest gap: %.5f mm at the joint %d"
                 % (worst_gap["the_gap_mm"], worst_gap["the_joint"]))
    lines.append("")

    # *** AND **THE **STRESS **UNDER **BOTH **RADII**: *** **THE **DELIVERED
    # *** **CORE **MUST **NOT **BE **OVERSTRESSED *** *** *** *** ***.
    cable = json.loads((HERE / "v30_eng_cable.json").read_text(encoding="utf-8"))
    worst = {"the_delivered": None, "the_current": None}
    for cable_row in cable["the_motion"]["the_rows"]:
        joint = int(cable_row["the_joint"])
        moment = float(cable_row["the_fault_moment_nmm"])
        for key, radius in (("the_delivered", rows[joint]["the_delivered_r_mm"]),
                            ("the_current", rows[joint]["the_current_r_mm"])):
            z = math.pi * radius ** 3 / 4.0
            stress = moment / z if z > 0 else 0.0
            if worst[key] is None or stress > worst[key][1]:
                worst[key] = (joint, stress, radius)
    for key in ("the_delivered", "the_current"):
        joint, stress, radius = worst[key]
        lines.append("  the %-10s core: the worst joint %d at %.3f MPa"
                     % (key.replace("the_", ""), joint, stress))
        lines.append("                  r %.5f mm, the allowable %.1f MPa,"
                     " a margin of %.2fx"
                     % (radius, v29_gravity.ALLOW, v29_gravity.ALLOW / stress))
    lines.append("")

    # *** AND **THE **CONTROL**: *** **THE **CORE **MUST **BE **ABLE **TO
    # *** **BE **TOO **THIN** *** *** *** *** ***.
    # *** AND **A **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL**
    # *** *** *** *** ***.
    thin = [r for r in rows if abs(r["the_gap_mm"]) > THE_FIT_TOLERANCE_MM]
    stress_ok = (v29_gravity.ALLOW / worst["the_delivered"][1]) >= 1.0

    # *** AND **THE **CONTROL: *** **A **PLANTED **DEFECT **MUST **BE
    # *** **CAUGHT** *** *** *** *** ***.
    # *** AND **THE **FIRST **VERSION **OF **THIS **CHECK **USED **A
    # *** **CONTROL **THAT **COULD **NOT **FIRE **ON **A **PRODUCT **WITH
    # *** **NO **DEFECT**, *** **WHICH **IS **NOT **A **CONTROL** *** **-- **IT
    # *** **IS **A **RESTATEMENT **OF **THE **CHECK** *** *** *** *** ***.
    # *** AND **SO **THE **CONTROL **PLANTS **A **DEFECT **AND **ASKS
    # *** **WHETHER **THE **SAME **RULE **CATCHES **IT** *** *** *** *** ***.
    planted = [{"the_joint": r["the_joint"],
                "the_delivered_r_mm": r["the_delivered_r_mm"],
                "the_current_r_mm": r["the_current_r_mm"],
                "the_gap_mm": r["the_gap_mm"]} for r in rows]
    planted[0]["the_gap_mm"] = planted[0]["the_gap_mm"] + 1.0
    planted_out = [r for r in planted
                   if abs(r["the_gap_mm"]) > THE_FIT_TOLERANCE_MM]
    control_fired = (len(planted_out) > len(thin))
    lines.append("=== THE CONTROL, WHICH MUST FIRE")
    lines.append("")
    lines.append("  a planted 1 mm defect at the first joint must be caught by")
    lines.append("  the same rule, or the rule is not looking.")
    lines.append("    the joints out of fit, as shipped: %d of %d"
                 % (len(thin), len(rows)))
    lines.append("    the joints out of fit, with the defect planted: %d"
                 % len(planted_out))
    lines.append("  the control fires: %s" % ("YES" if control_fired else "NO"))
    lines.append("")

    lines.append("=== THE VERDICT")
    problems = []
    if not control_fired:
        problems.append("the control did not fire")
    if not stress_ok:
        problems.append("the delivered core is overstressed at the joint %d: "
                        "%.3f MPa against the allowable %.1f"
                        % (worst["the_delivered"][0],
                           worst["the_delivered"][1], v29_gravity.ALLOW))
    if thin:
        problems.append("%d of %d joints have a delivered core that is out of "
                        "fit with the current core law, by up to %.5f mm"
                        % (len(thin), len(rows),
                           max(abs(r["the_gap_mm"]) for r in thin)))
    if not thin:
        lines.append("  AND THE CORE **IS **THE **CURRENT **LAW's **CORE**:")
        lines.append("  THE LARGEST GAP IS %.5f mm, AND NO JOINT IS OUT OF "
                     % max(abs(r["the_gap_mm"]) for r in rows))
        lines.append("  FIT AT THE %.2f mm TOLERANCE." % THE_FIT_TOLERANCE_MM)
    for problem in problems:
        lines.append("  *** %s" % problem)
    if not problems:
        lines.append("  the delivered core is the current law's core.")
    lines.append("")

    payload = {
        "the_rows": rows,
        "the_out_of_fit": len(thin),
        "the_worst_gap_mm": worst_gap["the_gap_mm"],
        "the_delivered_margin": round(v29_gravity.ALLOW / worst["the_delivered"][1], 3),
        "the_current_margin": round(v29_gravity.ALLOW / worst["the_current"][1], 3),
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_core_fit.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

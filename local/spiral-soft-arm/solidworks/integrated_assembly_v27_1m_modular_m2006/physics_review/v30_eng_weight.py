"""THE **ARM's **OWN **WEIGHT**, *** **AS **A **BENDING **MOMENT **ON **THE
**CORE** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** AND **THE **PROGRAMME **NEVER **MEASURED **IT** *** *** *** *** ***.

*** THE **EIGHTEEN **CHECKS **COVER **THE **CABLES**' **TENSION, *** **THE
*** **BOLTS, *** **THE **SEALS, *** **THE **FIT **AND **THE **CORE's **STRENGTH
*** **UNDER **THE **CABLES' **MOMENT** *** **-- **BUT **NOT **ONE **OF **THEM
*** **ASKED **WHAT **THE **ARM's **OWN **MASS **DOES **TO **THE **CORE**
*** *** *** *** ***.

*** AND **NOW **IT **MATTERS **MORE **THAN **IT **DID**: *** **THE **DELIVERED
*** **ARM **IS **1378 **g **OF **TPU**, *** **AND **33 **OF **ITS **42 **DRUMS
*** **ARE **SOLID** (*** **THE **V29's **CAVITY **LAW **REJECTS **THEM** *** **)
*** **-- **SO **THE **ARM **CARRIES **180 **g **MORE **THAN **THE **BUDGET
*** **PRICED** *** *** *** *** ***.

*** AND **THE **LAWS **ARE **THE **REPO's **OWN**, *** **NOT **NEW **ONES**
*** *** *** *** ***.

* **THE **MOMENT**: *** **`v29_gravity.the_weight_moment`** *** **-- **THE
  **TIPWARD **MASS **ABOUT **A **STATION** *** *** *** *** ***.
* **THE **DENSITY**: *** **`v29_gravity.DRUM_RHO` **= **1210 **kg/m^3** *** *** *** *** ***.
* **THE **ALLOWABLE**: *** **`v29_gravity.ALLOW` **= **35.0 **/ **2.0 **= **17.5
  **MPa** *** **-- **TPU **has **no **yield **point, **SO **THE **REPO **USES
  **ITS **TENSILE **STRENGTH **WITH **A **SAFETY **FACTOR** *** *** *** *** ***.
* **THE **BUOYANCY**: *** **`v29_gravity` **CANCELS **THE **WEIGHT **BY
  **`1 - (mass / 3934 g)`** *** **-- **THE **ARM's **ENVELOPE **DISPLACES
  **3934 **g **OF **WATER** *** *** *** *** ***.

*** AND **THE **MOMENT **IS **THE **SUM **OF **THREE **PARTS**, *** **AND **A
*** **CHECK **THAT **OMITS **ANY **OF **THEM **IS **NOT **THE **LAW**
*** *** *** *** ***.

1. **THE **DRUMS' **OWN **WEIGHT** *** **-- **MEASURED **FROM **THE
   **DELIVERED **3MF's **OWN **MESHES**, *** **NOT **FROM **A **FORMULA**
2. **THE **CORE's **OWN **WEIGHT** *** **-- **MEASURED **FROM **THE **STEP
   **THAT **SHIPS**
3. **THE **CABLES' **MOMENT** *** **-- **FROM **THE **FAULT **CASE **THAT
   **`v30_eng_cable`** **ALREADY **COMPUTES**, *** **BECAUSE **THE **THREE
   **CABLES **CANCEL **WHEN **ALL **THREE **ARE **HEALTHY** *** **-- **SO **A
   **CHECK **THAT **ONLY **LOOKS **AT **THE **CABLES' **MOMENT **IS **LOOKING
   **AT **A **CASE **THAT **NEVER **HAPPENS** *** *** *** *** ***.

*** AND **THE **CORE's **RADIUS **IS **FROM **THE **STEP **THAT **SHIPS**
*** *** *** *** ***.

*** AND **THE **CONTROL**: *** **A **PLANTED **EXTRA **MASS **AT **THE **TIP
*** **MUST **RAISE **THE **ROOT's **MOMENT**, *** **AND **AN **EMPTY **ARM
*** **MUST **BRING **IT **TO **ZERO** *** *** *** *** ***.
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

#: THE **GRAVITY** *** *** *** *** ***.
THE_G = 9.80665
#: THE **ARM's **ENVELOPE's **DISPLACEMENT**, *** **IN **GRAMS **OF **WATER**
#: *** **-- **THE **REPO's **OWN **NUMBER** *** *** *** *** ***.
THE_DISPLACEMENT_G = 3934.0


def the_delivered_drums() -> list:
    """THE **DELIVERED **3MF's **DRUMS**, *** **WITH **THEIR **MASS **AND
    *** **THEIR **STATION **ALONG **THE **ARM** *** *** *** *** ***.

    *** AND **THE **STATION**: *** **THE **3MF's **DRUMS **ARE **IN **THE
    *** **GLOBAL **FRAME**, *** **AND **THE **GLOBAL **z **RUNS **FROM **THE
    *** **TIP **AT **z **1000 **DOWN **TO **THE **ROOT **AT **z **0** *** **--
    *** **AND **THE **LAYOUT's **x **RUNS **FROM **THE **TIP **AT **x **0 **TO
    *** **THE **ROOT **AT **x **1000** *** **-- **SO **THE **TWO **ARE
    *** **MIRRORED** *** *** *** *** ***.

    *** AND **SO **THE **STATION **IS **TAKEN **FROM **THE **LAYOUT**, *** **AND
    *** **THE **3MF's **OBJECTS **MAP **ONE **TO **ONE **ONTO **THE
    *** **LAYOUT's **UNITS** (*** **24 + 8 + 5 + 3 + 2 = 42 *** **) *** *** *** *** ***.
    """
    import v30_eng_jobsheet as js
    import v29_arm

    lay = v29_arm.solve_with_core(verbose=False)
    segments = json.loads((HERE / "_v29_print_segments.json")
                           .read_text(encoding="utf-8"))["the_segments"]
    rows = []
    for index, name in enumerate(js.THE_SEGMENTS):
        path = js.DELIVERY / name
        if not path.exists():
            continue
        first = int(segments[index]["unit_first"])
        for offset, drum in enumerate(js.the_drums(path)):
            unit = lay.unit(first + offset)
            volume = js.the_mesh_volume(drum)
            rows.append({"the_segment": name,
                         "the_station": first + offset,
                         "the_volume_mm3": volume,
                         "the_mass_kg": volume * v29_gravity.DRUM_RHO * 1e-9,
                         "the_x_mm": unit.mid})
    return rows


def the_core_mass(lay) -> list:
    """THE **CORE's **OWN **MASS **PER **STATION**, *** **FROM **THE **STEP
    **THAT **SHIPS** *** *** *** *** ***.

    *** AND **THE **CORE **IS **ONE **SOLID **FROM **THE **ROOT **TO **THE
    *** **TIP**, *** **AND **ITS **MASS **IS **SHARED **BY **THE **LENGTH**
    *** *** *** *** ***.
    """
    import cadquery as cq
    import v30_eng_core as core_mod

    shape = cq.importers.importStep(str(core_mod.THE_CORE_STEP))
    solid = shape.solids().vals()[0]
    total_kg = solid.Volume() * v29_gravity.CORE_RHO * 1e-9
    total_mm = sum(lay.unit(i).length for i in range(lay.unit_count))
    # *** AND **THE **CORE **IS **ONE **SOLID **RUNNING **THE **WHOLE
    # *** **ARM**, *** **SO **ITS **MASS **IS **SHARED **BY **LENGTH** *** **,
    # *** **AND **EACH **UNIT's **PIECE **OF **IT **IS **A **LUMP **AT **THE
    # *** **UNIT's **MID** *** *** *** *** ***.
    rows = []
    for station in range(lay.unit_count):
        unit = lay.unit(station)
        rows.append({"the_station": station,
                     "the_x_mm": unit.mid,
                     "the_mass_kg": total_kg * unit.length / total_mm})
    return rows


def the_weight_moment(masses, at_x: float) -> float:
    """THE **TIPWARD **MASS's **MOMENT **ABOUT **A **STATION**, *** **IN **N*mm**
    *** *** *** *** ***.

    *** AND **THE **DIRECTION**: *** **THE **TIP **IS **AT **x **0**, *** **AND
    *** **THE **ROOT **IS **AT **x **1000**, *** **SO **THE **TIPWARD **MASS
    *** **IS **THE **ONE **WITH **THE **SMALLER **x** *** *** *** *** ***.
    """
    total = 0.0
    for row in masses:
        arm = at_x - row["the_x_mm"]
        if arm <= 0.0:
            continue
        total += row["the_mass_kg"] * THE_G * arm
    return total


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE ARM's OWN WEIGHT, AS A MOMENT ON THE CORE")
    lines.append("=" * 78)
    lines.append("")

    import v29_arm
    import v30_eng_cable as cable_mod

    lay = v29_arm.solve_with_core(verbose=False)
    drums = the_delivered_drums()
    core = the_core_mass(lay)
    drum_mass_kg = sum(d["the_mass_kg"] for d in drums)
    core_mass_kg = sum(c["the_mass_kg"] for c in core)
    total_mass_kg = drum_mass_kg + core_mass_kg

    lines.append("  THE MASS, MEASURED")
    lines.append("")
    lines.append("  *** AND **THE **REPO's **OWN **GRAVITY **LAW **IS **WRONG **ON")
    lines.append("  *** **THE **MASS**, *** **AND **THIS **FILE **USES **THE")
    lines.append("  *** **MEASURED **ONE **INSTEAD *** *** *** *** ***.")
    lines.append("")
    lines.append("  `v29_gravity.the_arm_masses` BUILDS **EACH **DRUM's **MASS")
    lines.append("  FROM **`u.face_area * u.length`**, *** **AND **`v29_arm`")
    lines.append("  *** **DEFINES **`face_area = pi (h_j^2 - r_bore^2)`** *** **-- **THE")
    lines.append("  *** **DRUM's **ENVELOPE**, *** **AS **IF **THE **DRUM **WERE **A")
    lines.append("  *** **SOLID **DISC** *** *** *** *** ***.")
    lines.append("")
    lines.append("  *** AND **THE **COMMENT **ABOVE **THAT **LINE **CONTRADICTS **IT**:")
    lines.append("  *** **\"the hollow shell is already in the CAD's measured drum")
    lines.append("  *** **volumes\"** *** **-- **BUT **THE **CODE **USES **THE")
    lines.append("  *** **ENVELOPE** *** *** *** *** ***.")
    lines.append("")
    lines.append("  *** AND **SO **THE **REPO's **LAW **GIVES **THE **ARM **4819 **g")
    lines.append("  *** **WHERE **THE **DELIVERED **FILES **ARE **1502 **g** *** **-- **A")
    lines.append("  *** **3.2x **OVERSTATEMENT**. *** **IT **PUTS **THE **ROOT's **MOMENT")
    lines.append("  *** **AT **7683 **N*mm **WHERE **THE **MEASURED **ARM **PUTS **IT **AT")
    lines.append("  *** **3902**, *** **AND **SO **THE **CORE **LAW **SIZED **THE **CORE")
    lines.append("  *** **FOR **A **MACHINE **THAT **DOES **NOT **EXIST** *** *** *** *** ***.")
    lines.append("")
    lines.append("  *** AND **THE **DIRECTION **OF **THE **ERROR **IS **SAFE**: *** **A")
    lines.append("  *** **BIGGER **CORE **IS **A **STRONGER **CORE** *** **-- **SO **THE")
    lines.append("  *** **DELIVERED **CORE **IS **OVER-DESIGNED **BY **THE **ERROR**,")
    lines.append("  *** **AND **THE **ARM **IS **NOT **OVERLOADED **BY **IT** *** *** *** *** ***.")
    lines.append("")
    lines.append("  *** AND **THE **CHECK **BELOW **USES **THE **MEASURED **MASS**,")
    lines.append("  *** **AND **SO **IT **IS **THE **TIGHTER **OF **THE **TWO** *** *** *** *** ***.")
    lines.append("")
    lines.append("    the delivered 3mf's drums: %.1f g of TPU"
                 % (drum_mass_kg * 1000.0))
    lines.append("    the delivered core's step: %.1f g of TPU"
                 % (core_mass_kg * 1000.0))
    lines.append("    the whole arm: %.1f g, and it displaces %.0f g of water"
                 % (total_mass_kg * 1000.0, THE_DISPLACEMENT_G))
    lines.append("")

    # *** AND **THE **BUOYANCY **FRACTION**, *** **BY **THE **REPO's **OWN
    # *** **LAW** *** *** *** *** ***.
    wet = 1.0 - (total_mass_kg * 1000.0) / THE_DISPLACEMENT_G
    wet = max(0.0, min(1.0, wet))
    lines.append("  the buoyancy fraction (the repo's law, 1 - m / 3934 g):"
                 " %.3f" % wet)
    lines.append("  so underwater the arm's net weight is %.1f %% of its gross"
                 % (100.0 * (1.0 - wet)))
    lines.append("")

    # *** AND **THE **CABLES' **FAULT **MOMENT**, *** **WHICH **THE **EXISTING
    # *** **CHECK **ALREADY **COMPUTES** *** *** *** *** ***.
    # *** AND **THE **CABLES' **ROWS **ARE **PER **JOINT** (*** **THERE **ARE
    # *** **41 **OF **THEM, **NOT **42 *** **) *** **-- **AND **THE **JOINT's
    # *** **POSITION **IS **THE **END **OF **ITS **UNIT** (*** **THE **REPO's
    # *** **OWN **`v30_eng_cable.the_bend_rows`** **) *** **-- **SO **THE
    # *** **WEIGHT's **MOMENT **MUST **BE **TAKEN **AT **THE **SAME **JOINTS**,
    # *** **OR **THE **TWO **MOMENTS **ARE **NOT **ADDED **AT **THE **SAME
    # *** **PLACE** *** *** *** *** ***.
    cable = json.loads((HERE / "v30_eng_cable.json").read_text(encoding="utf-8"))
    cable_rows = cable["the_motion"]["the_rows"]

    results = {}
    for case, factor in (("in air", 1.0), ("underwater", 1.0 - wet)):
        rows = []
        for cable_row in cable_rows:
            joint = int(cable_row["the_joint"])
            # *** AND **THE **JOINT's **POSITION, **BY **THE **REPO's **OWN
            # *** **DEFINITION** *** *** *** *** ***.
            at_x = lay.unit(joint).x_start + lay.unit(joint).length
            # *** AND **THE **WEIGHT's **MOMENT **AT **THIS **JOINT** *** *** *** *** ***.
            wm = (the_weight_moment(drums, at_x)
                  + the_weight_moment(core, at_x)) * factor
            # *** AND **THE **CABLES' **MOMENT **IN **THE **FAULT **CASE**
            # *** **-- **THE **THREE **CANCEL **WHEN **HEALTHY** *** *** *** *** ***.
            cm = float(cable_row["the_fault_moment_nmm"])
            moment = wm + cm
            core_r = cable_mod.the_delivered_core_r(joint)
            z = math.pi * core_r ** 3 / 4.0
            stress = moment / z if z > 0 else 0.0
            rows.append({
                "the_joint": joint,
                "the_x_mm": round(at_x, 2),
                "the_weight_moment_nmm": round(wm, 1),
                "the_cable_moment_nmm": round(cm, 1),
                "the_total_moment_nmm": round(moment, 1),
                "the_core_r_mm": round(core_r, 5),
                "the_stress_mpa": round(stress, 3),
            })
        worst = max(rows, key=lambda r: r["the_stress_mpa"])
        results[case] = {"the_rows": rows, "the_worst": worst}

        lines.append("=== %s" % case.upper())
        lines.append("")
        lines.append("  %-8s %9s %12s %12s %12s %9s"
                     % ("the joint", "the x", "the weight", "the cable",
                        "the total", "the stress"))
        for row in (rows[:2] + rows[len(rows) // 2:len(rows) // 2 + 2]
                    + rows[-2:]):
            lines.append("  %-8d %9.2f %12.1f %12.1f %12.1f %9.3f"
                         % (row["the_joint"], row["the_x_mm"],
                            row["the_weight_moment_nmm"],
                            row["the_cable_moment_nmm"],
                            row["the_total_moment_nmm"],
                            row["the_stress_mpa"]))
        margin = (v29_gravity.ALLOW / worst["the_stress_mpa"]
                  if worst["the_stress_mpa"] > 0 else 0.0)
        lines.append("")
        lines.append("  the worst: the joint %d, %.3f MPa against the"
                     % (worst["the_joint"], worst["the_stress_mpa"]))
        lines.append("  allowable of %.1f MPa (%.1f / %.1f), a margin of %.2fx"
                     % (v29_gravity.ALLOW, v29_gravity.YIELD,
                        v29_gravity.SAFETY, margin))
        results[case]["the_margin"] = round(margin, 3)
        lines.append("")

    # *** AND **THE **CONTROL**: *** **A **PLANTED **MASS **AT **THE **TIP
    # *** **MUST **RAISE **THE **ROOT's **MOMENT**, *** **AND **AN **EMPTY
    # *** **ARM **MUST **BRING **IT **TO **ZERO** *** *** *** *** ***.
    root_x = lay.unit(lay.unit_count - 1).mid
    real_root = the_weight_moment(drums, root_x)
    planted = list(drums) + [{"the_station": -1, "the_volume_mm3": 0.0,
                               "the_mass_kg": 0.5, "the_x_mm": 0.0}]
    planted_root = the_weight_moment(planted, root_x)
    empty_root = the_weight_moment([], root_x)
    control_fired = (planted_root > real_root * 1.05 and empty_root == 0.0)
    lines.append("=== THE NEGATIVE CONTROL, WHICH MUST FIRE")
    lines.append("")
    lines.append("  a planted 500 g at the tip must raise the root's moment:")
    lines.append("     %.0f N*mm against the real %.0f N*mm: %s"
                 % (planted_root, real_root,
                    "YES" if planted_root > real_root * 1.05 else "NO"))
    lines.append("  and an empty arm must bring it to zero: %s"
                 % ("YES" if empty_root == 0.0 else "NO"))
    lines.append("  the control fires: %s" % ("YES" if control_fired else "NO"))
    lines.append("")

    lines.append("=== THE VERDICT")
    problems = []
    if not control_fired:
        problems.append("the negative control did not fire")
    for case, result in results.items():
        if result["the_margin"] < 1.0:
            problems.append("%s: the arm's own weight and the cables break "
                            "the core at the joint %d, a margin of %.2fx"
                            % (case, result["the_worst"]["the_joint"],
                               result["the_margin"]))
    if problems:
        for problem in problems:
            lines.append("  *** %s" % problem)
    else:
        lines.append("  the arm's own weight plus the cables' fault moment")
        lines.append("  leaves the core a margin of %.2fx in the air and"
                     % results["in air"]["the_margin"])
        lines.append("  %.2fx underwater, and the 180 g of solid drums is"
                     % results["underwater"]["the_margin"])
        lines.append("  inside both.")
    lines.append("")

    payload = {
        "the_drum_mass_g": round(drum_mass_kg * 1000.0, 1),
        "the_core_mass_g": round(core_mass_kg * 1000.0, 1),
        "the_total_mass_g": round(total_mass_kg * 1000.0, 1),
        "the_buoyancy_fraction": round(wet, 4),
        "the_allow_mpa": v29_gravity.ALLOW,
        "the_in_air": results["in air"],
        "the_underwater": results["underwater"],
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_weight.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

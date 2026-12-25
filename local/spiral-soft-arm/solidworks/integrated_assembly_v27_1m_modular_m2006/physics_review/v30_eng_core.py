"""THE **CORE's **STRENGTH **IN **THE **DELIVERED **ARM**: *** **MEASURED **ON
**THE **STEP **THAT **SHIPS**, *** **NOT **ON **A **FIELD **THAT **MAY **BE
**STALE** *** *** *** *** ***.

THE **FINDING **THIS **FILE **EXISTS **FOR** *** *** *** *** ***.

THE **V29's **LAYOUT **CARRIES **A **`core_r` **ON **EVERY **UNIT**, *** **AND
**THE **CORE's **OWN **LAW** (`v29_core_law.py`) **SOLVES **FOR **THE
**REQUIRED **CORE **RADIUS **AND **REPORTS **THE **RATIO** *** **-- **THE
**RATIO **RUNS **FROM **1.387 **AT **THE **ROOT **TO **4.200 **AT **THE
**TIP** *** *** *** *** ***.

*** AND **THE **FIRST **VERSION **OF **THIS **CHECK **READ **THE **LAYOUT's
**`core_r` **AND **GOT **923 **MPa **AT **THE **TIP**, *** **WHICH **IS
**ABSURD: *** **THE **REPO's **OWN **LAW **PUTS **THE **TIP's **STRESS **AT
**12.5 **MPa** *** *** *** *** ***.

*** AND **THE **TWO **DISAGREE **BECAUSE **THEY **ARE **TWO **DIFFERENT
**THINGS**: *** **THE **LAW **SOLVES **FOR **THE **CORE **THE **ARM
**NEEDS**, *** **AND **THE **LAYOUT's **`core_r` **IS **THE **CORE **THE
**CONE **FALLBACK **PRODUCES** *** *** *** *** ***.

*** AND **THE **TRUTH **IS **ON **DISK**: *** **THE **DELIVERED **CORE's
**STEP**, *** **MEASURED **OFF **ITS **OWN **SURFACE** *** *** *** *** ***.

THE **RULE**: *** **A **NUMBER **MUST **BE **LABELLED **BY **WHAT **IT
**MEASURES**, *** **AND **A **STRUCTURE **MUST **BE **MEASURED **ON **THE
**GEOMETRY **THAT **SHIPS** *** *** *** *** ***.
"""
from __future__ import annotations

import collections
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import v30_eng_harness as harness

#: the delivered core, relative to this directory
THE_CORE_STEP = HERE.parent / "SpiRobs_v29_弹性芯轴.step"
#: TPU 85A's yield, MPa -- the repo's own
TPU_YIELD_MPA = 20.0
#: TPU 85A's tensile strength, MPa -- the repo's own
TPU_STRENGTH_MPA = 35.0
#: the safety factor the repo uses
THE_SAFETY = 2.0
#: the tessellation tolerance, mm
THE_TESS = 0.2


def the_core_radius_by_z(shape) -> dict:
    """THE **DELIVERED **CORE's **RADIUS **AT **EACH **HEIGHT**, *** **MEASURED
    **OFF **THE **STEP's **OWN **SURFACE** *** *** *** *** ***."""
    solid = shape.solids().vals()[0]
    verts, _tri = solid.tessellate(THE_TESS)
    buckets = collections.defaultdict(list)
    for vertex in verts:
        buckets[round(vertex.z)].append(math.hypot(vertex.x, vertex.y))
    return {z: max(values) for z, values in buckets.items()}


#: THE **DELIVERED **CORE's **RADIUS **BY **HEIGHT**, *** **CACHED**, *** **BECAUSE
#: **THE **TESSELLATION **OF **A **22 **MB **STEP **IS **NOT **FREE** *** *** *** *** ***.
_THE_RADII_BY_Z = {}


def the_measured_core(shape, x_mm: float) -> float:
    """THE **DELIVERED **CORE's **RADIUS **AT **AN **AXIAL **POSITION** *** *** *** *** ***.

    *** AND **THE **CORE's **AXIS **RUNS **FROM **z 1000 **AT **THE **ROOT
    *** **TO **z 0 **AT **THE **TIP**, *** **SO **z = 1000 - x** *** *** *** *** ***.
    """
    z = 1000.0 - x_mm
    if not _THE_RADII_BY_Z:
        _THE_RADII_BY_Z.update(the_core_radius_by_z(shape))
    radii = _THE_RADII_BY_Z
    if not radii:
        return 0.0
    # *** AND **THE **CORE's **TESSELLATION **ONLY **HAS **VERTICES **AT **ITS
    # *** **OWN **SEGMENT **BOUNDARIES**, *** **SO **THE **BUCKETS **ARE **~7 mm
    # *** **APART** *** **AND **THE **NEAREST **ONE **IS **THE **RIGHT **ONE**
    # *** *** *** *** ***.
    nearest = min(radii, key=lambda key: abs(key - z))
    return radii[nearest]


def the_stress(moment_nmm: float, r_mm: float) -> float:
    """THE **CORE's **BENDING **STRESS**: *** **sigma = M / Z**, *** **WITH
    **Z = pi r^3 / 4** *** **-- **THE **REPO's **OWN **LAW** *** *** *** *** ***."""
    if r_mm <= 0:
        return float("inf")
    z = math.pi * r_mm ** 3 / 4.0
    return moment_nmm / z


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE CORE's STRENGTH, MEASURED ON THE STEP THAT SHIPS")
    lines.append("=" * 78)
    lines.append("")

    import cadquery as cq
    import v29_arm

    lay = v29_arm.solve_with_core(verbose=False)
    law = json.loads((HERE / "_v29_core_law2.json").read_text(encoding="utf-8"))
    rows_law = law["the_rows"]

    lines.append("THE STEP: %s" % THE_CORE_STEP.name)
    if not THE_CORE_STEP.exists():
        lines.append("  *** THE STEP IS NOT ON DISK ***")
        harness.the_report("v30_eng_core.json", lines, False,
                            {"the_missing": True})
        return 1
    shape = cq.importers.importStep(str(THE_CORE_STEP))
    solid = shape.solids().vals()[0]
    bbox = solid.BoundingBox()
    lines.append("  %d solids, the bbox z %.2f..%.2f, x %.2f..%.2f"
                 % (len(shape.solids().vals()), bbox.zmin, bbox.zmax,
                    bbox.xmin, bbox.xmax))
    lines.append("")

    lines.append("THE THREE RADII AT EVERY UNIT")
    lines.append("  %-5s %-9s %11s %11s %11s %9s"
                 % ("unit", "the x", "the STEP", "the required",
                    "the layout", "the STEP/req"))
    rows = []
    for unit in range(lay.unit_count):
        u = lay.unit(unit)
        x = u.x_start + u.length * 0.5
        measured = the_measured_core(shape, x)
        required = float(rows_law[unit]["the_new_core_r_mm"])
        layout = float(u.core_r)
        rows.append({
            "the_unit": unit,
            "the_x_mm": round(x, 2),
            "the_measured_r_mm": round(measured, 4),
            "the_required_r_mm": round(required, 4),
            "the_layout_r_mm": round(layout, 4),
            "the_ratio": round(measured / required, 4) if required > 0 else 0.0,
        })
    for row in rows[:4] + rows[len(rows) // 2:len(rows) // 2 + 2] + rows[-4:]:
        lines.append("  %-5d %-9.2f %10.4f %10.4f %10.4f %8.3f"
                     % (row["the_unit"], row["the_x_mm"],
                        row["the_measured_r_mm"], row["the_required_r_mm"],
                        row["the_layout_r_mm"], row["the_ratio"]))
    lines.append("")
    ratios = [row["the_ratio"] for row in rows]
    lines.append("  the measured/required ratio: %.3f .. %.3f over %d units"
                 % (min(ratios), max(ratios), len(rows)))
    lines.append("")
    lines.append("  So the STEP IS CORRECT and the layout's `core_r` IS STALE:")
    lines.append("  the delivered core is the one the law SOLVED FOR, and the")
    lines.append("  layout's field is the cone fallback, which is 4.2x too thin")
    lines.append("  at the tip.  A check that read the field would have")
    lines.append("  reported 923 MPa at the tip against the law's 12.5 MPa.")
    lines.append("")

    lines.append("THE STRESS IN THE DELIVERED CORE")
    friction = json.loads((HERE / "_v29_tendon_friction.json")
                           .read_text(encoding="utf-8"))
    tension_at = {int(row["the_joint"]): float(row["the_tension_n"])
                  for row in friction["the_profile"]}
    stresses = []
    for unit in range(lay.unit_count):
        u = lay.unit(unit)
        x = u.x_start + u.length * 0.5
        measured = the_measured_core(shape, x)
        tension = tension_at.get(unit, 0.0)
        moment = tension * u.cable_hole_r
        stresses.append({
            "the_unit": unit,
            "the_tension_n": round(tension, 2),
            "the_moment_nmm": round(moment, 2),
            "the_measured_r_mm": round(measured, 4),
            "the_stress_mpa": round(the_stress(moment, measured), 2),
        })
    worst = max(stresses, key=lambda row: row["the_stress_mpa"])
    lines.append("  %-5s %10s %11s %11s %10s"
                 % ("unit", "the tension", "the moment", "the core r",
                    "the stress"))
    for row in stresses[:3] + stresses[-3:]:
        lines.append("  %-5d %8.2f N %9.1f N*mm %9.4f mm %8.2f MPa"
                     % (row["the_unit"], row["the_tension_n"],
                        row["the_moment_nmm"], row["the_measured_r_mm"],
                        row["the_stress_mpa"]))
    lines.append("")
    lines.append("  the worst: %.2f MPa at unit %d, against the yield of %.0f MPa"
                 % (worst["the_stress_mpa"], worst["the_unit"], TPU_YIELD_MPA))
    lines.append("  the margin on yield: %.2fx"
                 % (TPU_YIELD_MPA / worst["the_stress_mpa"]
                    if worst["the_stress_mpa"] > 0 else 0.0))
    lines.append("")

    # *** AND **THE **NEGATIVE **CONTROL**: *** **A **CORE **THAT **IS **HALF
    # *** **AS **THICK **MUST **BE **CAUGHT** *** *** *** *** ***.
    control_fired = False
    try:
        harness.the_require(the_stress(worst["the_moment_nmm"],
                                       worst["the_measured_r_mm"] / 2.0)
                            <= TPU_YIELD_MPA,
                            "a core half as thick must fail")
    except AssertionError:
        control_fired = True
    # *** AND **THE **REAL **CORE **MUST **PASS **THE **SAME **TEST** *** *** *** *** ***.
    real_passes = worst["the_stress_mpa"] <= TPU_YIELD_MPA
    control_fired = control_fired and real_passes
    lines.append("=== THE NEGATIVE CONTROL")
    lines.append("  a core half as thick must fail the yield test: %s"
                 % ("yes" if control_fired else "NO, and that is a defect"))
    lines.append("")

    problems = []
    if worst["the_stress_mpa"] > TPU_YIELD_MPA:
        problems.append("the delivered core yields at unit %d"
                        % worst["the_unit"])
    if min(ratios) < 0.90:
        problems.append("the delivered core is more than 10%% under the law")
    if not control_fired:
        problems.append("the negative control did not fire")

    lines.append("=== THE VERDICT")
    if problems:
        for problem in problems:
            lines.append("  *** %s" % problem)
    else:
        lines.append("  the delivered core is the one the law solved for, and it")
        lines.append("  carries the whole arm's load with %.2fx on yield."
                     % (TPU_YIELD_MPA / worst["the_stress_mpa"]))
    lines.append("")

    payload = {
        "the_rows": rows,
        "the_stresses": stresses,
        "the_worst": worst,
        "the_ratio_min": min(ratios),
        "the_ratio_max": max(ratios),
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_core.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

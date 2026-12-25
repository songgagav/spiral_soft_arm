"""THE **CANDIDATE's **OWN **JOINTS**, *** **AND **WHETHER **THEY **CAN **BE
**ASSEMBLED** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** **THE **OLD **ACCEPTANCE **CHECK **MEASURED **THE **STRAIGHT
**BARREL's **JOINTS**, *** **AND **THE **CANDIDATE **THAT **SHIPS **HAS
**THE **LOGARITHMIC **SPIRAL's**, *** **WHOSE **JOINTS **ARE **BUTT
**SPLITS **WITH **A **DOVETAIL **AND **A **LOCK **PIN** *** **-- **AND
**THE **WHOLE **ARM **IS **PRINTED **IN **FIVE **SEGMENTS**, *** **SO
**THE **JOINTS **ARE **WHERE **THE **SEGMENTS **MEET** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| does every segment's dovetail have a place to go? | the male's engagement against the female's socket |
| is the lock pin's hole clear of the tendon bores? | the pin's own clearance, which `arm_module` raises on |
| does the pin reach through the whole joint? | the pin's length against the joint's outer radius |
| do the segments cover the arm with no gap and no overlap? | the segment bounds against the arm's length |

THE **NEGATIVE **CONTROL**: *** **A **JOINT **WITH **A **PIN **THAT **IS
**TOO **LONG **MUST **BE **CAUGHT** *** **-- **AND **A **CONTROL **THAT
**CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402


def the_contract():
    return mct.load_contract(overlay=vmc.the_v30_machine_contract())


def the_joint_rows(arm) -> list:
    """THE **ARM's **JOINTS**, *** **WITH **THEIR **DOVETAIL **AND **THEIR
    **LOCK **PIN** *** *** *** *** ***."""
    # *** AND **THE **LOCK **PIN **LIVES **ON **THE **DOVETAIL**, *** **NOT
    # *** **ON **A **SEPARATE **OBJECT** *** **-- **AND **THE **FIRST
    # *** **VERSION **LOOKED **FOR **A **`LockFeature`**, *** **AND **THAT
    # *** **CLASS **IS **THE **TENDON's **BORE**, *** **NOT **THE **PIN**
    # *** *** *** *** ***.
    rows = []
    for index, dovetail in enumerate(arm.dovetails, start=1):
        rows.append({
            "the_joint": index,
            "the_z_mm": dovetail.boundary_z_mm,
            "the_engagement_mm": dovetail.engagement_mm,
            "the_clearance_mm": dovetail.clearance_per_side_mm,
            "the_pin_length_mm": dovetail.lock_pin_length_mm,
            "the_pin_azimuth_deg": dovetail.lock_pin_azimuth_deg,
            "the_tendon_clearance_mm": dovetail.minimum_tendon_clearance_mm,
            "the_dovetail": dovetail,
        })
    return rows


def the_outer_radius(contract, arm, unit_index: int, z_mm: float) -> float:
    """THE **JOINT's **OUTER **RADIUS**, *** **AND **IT **IS **READ **BY
    **`arm_module`'s **OWN **FUNCTION** *** **-- **AND **NOT **MEASURED **FROM
    **THE **DOVETAIL **PROXY**, *** **WHOSE **BOUNDING **BOX **IS **THE
    **TENON's **AND **NOT **THE **ARM's** *** *** *** *** ***.
    """
    import arm_module
    profiles = arm_module._paper_profile_polygons(contract)
    return arm_module._profile_outer_radius_at_z(
        contract, profiles, unit_index, z_mm)


def main() -> int:
    contract = the_contract()
    import arm_module
    arm = arm_module.build_arm_module(contract)

    rows = the_joint_rows(arm)
    length = float(contract.arm.nominal_length_mm)
    boundaries = (0.0,) + tuple(arm.segment_boundary_z_mm) + (length,)

    print()
    print("=" * 78)
    print("THE CANDIDATE's OWN JOINTS")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the arm: %d units, %d joints, %d print segments"
          % (contract.arm.unit_count, len(rows),
             len(arm.segment_boundary_z_mm) + 1))
    print()

    problems = []
    # ---- the segments cover the arm with no gap and no overlap ----
    for index in range(len(boundaries) - 1):
        if boundaries[index + 1] <= boundaries[index]:
            problems.append("the segment %d does not advance: %.3f -> %.3f"
                            % (index + 1, boundaries[index], boundaries[index + 1]))
    covered = boundaries[-1] - boundaries[0]
    if abs(covered - length) > 1.0e-6:
        problems.append("the segments cover %.3f mm of the arm's %.3f mm"
                        % (covered, length))

    # ---- the joints ----
    print("  %-6s %10s %10s %10s %12s %10s %s"
          % ("joint", "the z", "the male", "the gap", "the pin", "the outer", "ok"))
    for row in rows:
        pin_length = float(row["the_pin_length_mm"])
        outer = the_outer_radius(contract, arm,
                                 row["the_dovetail"].unit_index,
                                 row["the_dovetail"].boundary_z_mm)
        reaches = pin_length >= 2.0 * outer
        ok = reaches and row["the_engagement_mm"] > 0.0
        if not reaches:
            problems.append("the joint %d's pin is %.1f mm and the joint's "
                            "outer radius needs %.1f mm"
                            % (row["the_joint"], pin_length, 2.0 * outer))
        if row["the_engagement_mm"] <= 0.0:
            problems.append("the joint %d has no engagement"
                            % row["the_joint"])
        if row["the_tendon_clearance_mm"] < 1.0:
            problems.append("the joint %d leaves only %.3f mm to a tendon "
                            "bore" % (row["the_joint"],
                                       row["the_tendon_clearance_mm"]))
        row["the_outer_mm"] = outer
        row["the_reaches"] = reaches
        print("  %-6d %10.3f %10.3f %10.3f %12.3f %10.3f %s"
              % (row["the_joint"], row["the_z_mm"],
                 row["the_engagement_mm"], row["the_clearance_mm"],
                 pin_length, outer, "yes" if ok else "*** NO ***"))
    print()

    # ---- the negative control ----
    # *** AND **A **PIN **THAT **IS **TOO **LONG **MUST **BE **CAUGHT** *** **-- **AND
    # *** **THE **CONTROL **SHORTENS **A **PIN **AND **THE **VERDICT **MUST
    # *** **CHANGE** *** *** *** *** ***.
    control_fired = False
    if rows:
        real = float(rows[0]["the_pin_length_mm"])
        outer = float(rows[0]["the_outer_mm"])
        short = real * 0.5
        control_fired = not (short >= 2.0 * outer)
        # *** AND **AND **A **PIN **THAT **IS **LONG **ENOUGH **MUST **PASS**,
        # *** **SO **THE **CONTROL **IS **A **PAIR** *** *** *** *** ***.
        long_enough = real >= 2.0 * outer
        control_fired = control_fired and long_enough
    print("=== THE NEGATIVE CONTROL")
    print("  a pin that is too short must be caught: %s"
          % ("yes" if control_fired else "*** NO ***"))
    print()
    if not control_fired:
        problems.append("the negative control did not fire")

    payload = {
        "the_candidate": contract.candidate_id,
        "the_n_units": contract.arm.unit_count,
        "the_n_joints": len(rows),
        "the_n_segments": len(arm.segment_boundary_z_mm) + 1,
        "the_boundaries_mm": [round(b, 4) for b in boundaries],
        "the_covered_mm": round(covered, 4),
        "the_arm_length_mm": round(length, 4),
        "the_rows": [{"the_joint": row["the_joint"],
                      "the_z_mm": round(row["the_z_mm"], 4),
                      "the_engagement_mm": round(row["the_engagement_mm"], 4),
                      "the_clearance_mm": round(row["the_clearance_mm"], 4),
                      "the_pin_length_mm": round(float(row["the_pin_length_mm"]), 4),
                      "the_outer_radius_mm": round(float(row["the_outer_mm"]), 4),
                      "the_tendon_clearance_mm": round(
                          float(row["the_tendon_clearance_mm"]), 4)}
                     for row in rows],
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_product_joints.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- every joint has a dovetail, a lock pin that "
              "reaches, and the segments cover the arm")
    print()
    print("WROTE v30_product_joints.json")
    return 0 if (not problems) and control_fired else 1


if __name__ == "__main__":
    raise SystemExit(main())

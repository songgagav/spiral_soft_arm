"""WHERE **THE M3508's CAN** GOES, AND **WHAT **IT **HITS** -- MEASURED, WITH
*** **VERDICTS** *** AND *** **NEGATIVE **CONTROLS** ***.

THE QUESTION
------------
THE M3508's CAN IS Ø42.000 AND ITS BACK IS AT z -135.60.  WHEREVER THE MOTOR
IS MOUNTED, THE CAN's BOTTOM IS AT z -135.60.  THE v27's ELECTRONICS CANISTER
SPANS z -230 .. -8, AND **THE MOTOR AXIS IS AT r 113.7585** -- SO THE CAN's
RADIAL BAND IS r 92.7585 .. 134.7585, **AND THE CANISTER's CORNERS REACH
r 106.78**.

*** SO: DOES THE CAN ENTER THE CANISTER? *** A BOOLEAN, NOT AN ESTIMATE.

*** AND *** **THE CONTRACT USED HERE IS **THE **OVERLAY** (*** THE M3508's ***),
*** NOT **THE v27's OWN *** -- *** BECAUSE **THE OVERLAY **IS **WHAT **MOVES
*** THE CHAMBER's INNER WALL FROM r 128.0 TO r 138.0, *** AND **THE v27's OWN
*** WALL IS **AT r 128.0, *** WHERE **THE M3508's CAN **STICKS **OUT **OF **IT***
*** (*** 6.76 mm ***).

THE PARTS THAT ARE **NOT** OBSTACLES
------------------------------------
**THE M3508 **REPLACES **THE M2006**, *** SO *** THE M2006's OWN PARTS (*** THE
MOTOR BODIES ***, *** THE CRADLES ***, *** THE CROSS PINS ***) **ARE **NOT
*** OBSTACLES **TO **THE **CAN** -- *** THEY **ARE **WHAT **THE **CAN **REPLACES** ***.
*** AND COUNTING THEM WOULD **MAKE **THE **RESULT **MEAN **NOTHING**: *** EVERY
CANDIDATE **MOTOR **PLACEMENT *** *** WOULD **"COLLIDE **WITH **THE MACHINE"***.
*** SEE *** [[v29-risk-m3508-change-list]].

THE CONTROLS, AND WHY EACH ONE **CAN **FAIL**
---------------------------------------------
  C1. THE CAN MUST CLEAR **THE **PARTS **THAT **STAY**.
      *** THE CONTROL: *** THE CAN **MOVED 30 mm OUTWARD** MUST HIT **MORE**
      THAN **THE REAL ONE** -- *** THE INWARD **CONTROL **IS **STRUCTURALLY
      *** INCAPABLE **OF **FIRING*** (*** IT MOVES **THE CAN **AWAY **FROM
      *** THE **WALL ***, *** SO **IT HITS **LESS***), *** AND *** THAT IS **THE
      *** REPO's **OWN **FAILURE **MODE*** -- *** SEE
      *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
  C2. THE CAN MUST **CLEAR **THE **ELECTRONICS **CANISTER** -- *** THE CAN's
      RADIAL BAND'S INNER EDGE IS AT r 92.76, *** AND *** THE CANISTER's
      CORNERS REACH r 106.78, *** SO **THIS **IS **THE **ONE **THAT **COULD
      *** FAIL** *** AND *** **IT **MUST BE **MEASURED, *** NOT **ASSUMED***.

Run:  python.exe -X utf8 v30_m3508_can_placement.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import cadquery as cq  # noqa: E402

import model_contract as mct  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402
import drive_and_base as db  # noqa: E402
import v30_machine_contract as mc  # noqa: E402


#: THE M3508's CAN, **FROM **THE STEP** (*** MEASURED ***).
THE_CAN_R = 21.000
THE_CAN_BACK_Z = -135.600
THE_CAN_TOP_Z = -92.200


def _the_can(center, r: float, z0: float, z1: float) -> cq.Shape:
    """THE CAN, AS **A CYLINDER** -- *** THE REPO's OWN VERTICAL CYLINDER ***."""
    return db._vertical_cylinder(center, r, z0, z1)


def main() -> int:
    # *** THE CONTRACT: *** THE OVERLAY, *** THE SAME PATH THE CAD TAKES ***.
    contract = mct.load_contract(overlay=mc.the_v30_machine_contract())
    result = gen.build_v27_assembly(contract)
    comps = result.components

    checks: list[dict] = []

    def add(name: str, expect: str, got: str, ok: bool) -> None:
        checks.append({"the_check": name, "the_expect": expect,
                       "the_got": got, "the_pass": bool(ok)})

    r_axis = math.hypot(
        float(contract.drive.tendon_tangent_radius_mm),
        float(contract.integration["motor_tangent_offset_mm"]),
    )
    wall_r = float(contract.integration["chamber_inner_radius_mm"])

    print("=" * 78)
    print("THE M3508's CAN, ON THE v27's OWN MOTOR AXES (*** THE OVERLAY ***)")
    print("=" * 78)
    print("  the motor axis's r    : %.4f mm" % r_axis)
    print("  the can's radial band : %.4f .. %.4f"
          % (r_axis - THE_CAN_R, r_axis + THE_CAN_R))
    print("  the can's z           : %.2f .. %.2f"
          % (THE_CAN_BACK_Z, THE_CAN_TOP_Z))
    print("  the chamber's inner r : %.3f mm  (the v27's own is 128.000)"
          % wall_r)
    print("  the can's far edge    : %.4f  ->  the clearance to the wall "
          "is %.4f mm" % (r_axis + THE_CAN_R, wall_r - (r_axis + THE_CAN_R)))
    print()

    keep = ("v24_central_electronics_canister", "fixed_common_motor_chamber",
            "fixed_top_plate", "fixed_root_receiver")
    obstacles = {n: comps[n] for n in keep if n in comps}
    print("THE OBSTACLES: %s" % ", ".join(sorted(obstacles)))
    print()

    axes = db.optimize_drive_axes(contract, result.root)

    hits: dict[str, float] = {}
    control_hits: dict[str, float] = {}
    for axis_index, axis in enumerate(axes, start=1):
        center = axis.motor_center
        can = _the_can(center, THE_CAN_R, THE_CAN_BACK_Z, THE_CAN_TOP_Z)
        # *** THE CONTROL: *** THE CAN **MOVED 30 mm OUTWARD** -- *** WHICH
        # *** MOVES IT **INTO **THE WALL***, *** AND *** SO **THE CONTROL
        # *** **CAN **FAIL***.
        ctrl = _the_can((center[0] * 1.3, center[1] * 1.3, 0.0),
                        THE_CAN_R, THE_CAN_BACK_Z, THE_CAN_TOP_Z)
        for oname, oshape in obstacles.items():
            v = oshape.intersect(can).Volume()
            if v > 1e-6:
                hits[oname] = hits.get(oname, 0.0) + v
            cv = oshape.intersect(ctrl).Volume()
            if cv > 1e-6:
                control_hits[oname] = control_hits.get(oname, 0.0) + cv

    print("=== THE CAN AGAINST **THE PARTS **THAT **STAY** ===")
    for oname in sorted(obstacles):
        print("  %-40s %12.1f mm3" % (oname, hits.get(oname, 0.0)))
    total = sum(hits.values())
    add("*** THE M3508's CAN MUST CLEAR **THE **PARTS **THAT **STAY",
        "the total overlap is 0.0000 mm3", "it is %.4f mm3" % total,
        total < 1e-6)
    print()

    print("=== THE NEGATIVE CONTROL: *** A CAN 30 mm OUTWARD ***")
    print("    (*** IT MUST HIT **MORE **THAN **THE REAL ONE *** ELSE *** THE")
    print("    *** CHECK **CANNOT **FAIL ***).")
    for oname in sorted(obstacles):
        print("  %-40s %12.1f mm3" % (oname, control_hits.get(oname, 0.0)))
    ctrl_total = sum(control_hits.values())
    add("*** THE NEGATIVE CONTROL: *** A CAN **30 mm **OUTWARD",
        "the control hits more than the real one",
        "the control's total is %.4f mm3, the real one is %.4f mm3"
        % (ctrl_total, total), ctrl_total > total)
    print()

    # ---- C2: THE CANISTER, SPECIFICALLY -------------------------------
    can_hit = hits.get("v24_central_electronics_canister", 0.0)
    add("*** THE CAN MUST CLEAR **THE **ELECTRONICS **CANISTER **SPECIFICALLY",
        "the overlap is 0.0000 mm3", "it is %.4f mm3" % can_hit,
        can_hit < 1e-6)

    failures = [c for c in checks if not c["the_pass"]]
    print("=" * 78)
    print("THE CHECKS: %d, THE FAILURES: %d" % (len(checks), len(failures)))
    for c in checks:
        print("  [%s] %s" % ("PASS" if c["the_pass"] else "FAIL", c["the_check"]))
    print("=" * 78)

    out = {
        "the_motor_axis_radius_mm": r_axis,
        "the_can_radius_mm": THE_CAN_R,
        "the_can_back_z_mm": THE_CAN_BACK_Z,
        "the_can_top_z_mm": THE_CAN_TOP_Z,
        "the_chamber_inner_radius_mm": wall_r,
        "the_hits_mm3": hits,
        "the_control_hits_mm3": control_hits,
        "the_checks": checks,
        "the_failures": len(failures),
        "the_ok": not failures,
    }
    (HERE / "_v30_m3508_can_placement.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8")
    print("  (written to _v30_m3508_can_placement.json)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

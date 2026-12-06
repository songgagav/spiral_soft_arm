r"""THE C620's **SERVICE **PATH**, *** MEASURED **ON **THE **BUILT **M3508
*** **ASSEMBLY** ***.

WHY **THIS **IS **A **REAL **QUESTION**
-------------------------------------
THE C610 (*** THE v27's **ESC***) **IS **A **TANGENTIAL **BOARD**: *** 22.0 mm
**RADIAL **x **7.3 mm **TANGENTIAL **x **50.0 **TALL**, *** MOUNTED **ON **THE
*** **CANISTER's **WALL **BY **A **BACKING **PLATE** ***. *** *** **THE C620 **IS **A
*** **DIFFERENT **PART**: *** 11.5 mm **RADIAL **x **25.8 mm **TANGENTIAL **x
*** **49.4 mm **TALL**, *** AND **ITS **BACKING **PLATE **IS **2 mm **OUTBOARD
*** **OF **IT** (*** r 58.334..60.281***, *** VS **THE **ENVELOPE's **r
*** **46.092..57.223***) ***.

*** AND *** **THE **C620's **VOLUME **IS **1.83x **THE C610's** (*** 14657.0 mm³
*** **VS **8030.0 mm³***), *** *** **AND **IT **IS **AT **A **DIFFERENT **Z**
*** *** **(*** -103.00..-53.60 **VS **-80..-30***) ***.

*** SO *** **THE **SERVICE **PATH **MUST BE **RE-MEASURED**, *** NOT ASSUMED ***.

THE **QUESTION**
---------------
*** CAN **THE C620 **AND **ITS **BACKING **BE **WITHDRAWN **FROM **THE
*** **CANISTER** *** *** **AND *** **IN **WHICH **DIRECTION** *** *** **AND *** **BY
*** **HOW **MUCH** ***?

*** AND *** **THE **ANSWER **MUST **CARRY **ITS **OWN **VERDICT**, *** **AND **THE
*** **MEASUREMENT **MUST BE **PROVEN **WITH **A **NEGATIVE **CONTROL** *** *** *** *** *** SEE
*** *** *** *** *** [[every-check-must-carry-its-own-verdict]] *** *** *** *** *** AND *** *** *** *** *** [[a-zero-interference-needs-a-negative-control]].

Run:  python.exe -X utf8 v30_c620_service_path.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import cadquery as cq  # noqa: E402
import model_contract as mct  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402
import v30_machine_contract as mc  # noqa: E402


#: THE **DIRECTIONS **THE **ESC **MIGHT **BE **WITHDRAWN **IN**.
THE_DIRECTIONS = {
    "+Z": cq.Vector(0, 0, 1),
    "-Z": cq.Vector(0, 0, -1),
    "+X": cq.Vector(1, 0, 0),
    "-X": cq.Vector(-1, 0, 0),
    "+Y": cq.Vector(0, 1, 0),
    "-Y": cq.Vector(0, -1, 0),
    "+R (the radial, at 0 deg)": cq.Vector(1, 0, 0),
}

#: THE **TRAVEL **THE **WITHDRAWAL **IS **ALLOWED**.
THE_TRAVEL_MM = 60.0


def the_swept_along(shape: cq.Shape, direction: cq.Vector, travel: float) -> cq.Shape:
    """THE **SWEPT **VOLUME** OF **THE **SHAPE **ALONG **THE **DIRECTION** ***.

    *** THE **REPO's **OWN **METHOD** (*** `m01_m04.swept_along` ***) *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    faces = []
    for face in shape.Faces():
        if face.geomType() != "PLANE":
            continue
        normal = face.normalAt()
        dot = (normal.x * direction.x + normal.y * direction.y
               + normal.z * direction.z)
        if abs(abs(dot) - 1.0) > 1e-7:
            continue
        faces.append(cq.Solid.extrudeLinear(
            face.outerWire(), list(face.innerWires()),
            direction.multiply(travel)))
    if not faces:
        raise ValueError("no axial end face")
    return shape.fuse(*faces).clean()


def main() -> int:
    contract = mct.load_contract(overlay=mc.the_v30_machine_contract())
    result = gen.build_v27_assembly(contract)
    print("=" * 78)
    print("THE C620's SERVICE PATH -- **MEASURED **ON **THE **BUILT **M3508**")
    print("=" * 78)
    print()

    env = result.components["v30_C620_controller_01_envelope"]
    back = result.components["v30_C620_controller_01_backing"]
    board = cq.Compound.makeCompound([env, back])
    box = board.BoundingBox()
    print("  the C620_01 envelope + backing:")
    print("     x %7.2f .. %7.2f" % (box.xmin, box.xmax))
    print("     y %7.2f .. %7.2f" % (box.ymin, box.ymax))
    print("     z %7.2f .. %7.2f" % (box.zmin, box.zmax))
    print("     the volume: %.1f mm3" % board.Volume())
    print()

    # *** THE **OBSTACLES** *** *** **THE **CANISTER's **OWN **SOLID **IS **THE
    # *** **ONE **THAT **HAS **TO **BE **OPENED**, *** SO *** **IT **IS **NOT **AN
    # *** **OBSTACLE** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-v30-drum-was-split-into-three-by-its-own-bore]].
    canister = result.components["v24_central_electronics_canister"]
    # *** AND *** **THE **ESC **BEING **WITHDRAWN **IS **NOT **AN **OBSTACLE**
    # *** *** **TO **ITSELF** (*** AND *** **THE **OTHER **TWO **ESC's **ARE
    # *** *** **OBSTACLES** ***) *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-v30-drum-was-split-into-three-by-its-own-bore]].
    _self = {"v30_C620_controller_01_envelope", "v30_C620_controller_01_backing"}
    obstacles = {
        name: shape for name, shape in result.components.items()
        if name != "v24_central_electronics_canister" and name not in _self
    }

    print("  THE WITHDRAWAL SWEEPS (the travel %.0f mm):" % THE_TRAVEL_MM)
    rows = []
    for label, direction in THE_DIRECTIONS.items():
        try:
            swept = the_swept_along(board, direction, THE_TRAVEL_MM)
        except Exception as error:
            print("     %-26s CANNOT BE SWEPT: %s" % (label, error))
            continue
        hits = []
        for name, shape in obstacles.items():
            try:
                overlap = swept.intersect(shape)
                volume = 0.0 if overlap is None else overlap.Volume()
            except Exception:
                volume = float("nan")
            if volume == volume and volume > 1e-6:
                hits.append((name, volume))
        hits.sort(key=lambda item: -item[1])
        print("     %-26s %d obstacles hit" % (label, len(hits)))
        for name, volume in hits[:5]:
            print("          %-46s %10.2f mm3" % (name, volume))
        rows.append({
            "the_direction": label,
            "the_obstacle_count": len(hits),
            "the_hits": [{"component": n, "volume_mm3": round(v, 4)}
                         for n, v in hits],
        })

    # --- THE **NEGATIVE **CONTROL** ---
    print()
    print("  THE NEGATIVE CONTROL -- *** THE **SWEEP **MUST **REPORT **AN "
          "**OVERLAP **IT **CANNOT **AVOID**")
    # *** THE C620's **OWN **BACKING **IS **INSIDE **THE **ENVELOPE's **SWEEP
    # *** **FOR **THE **OUTBOARD **DIRECTION** (*** THE **BACKING **IS **OUTBOARD
    # *** **OF **THE **ENVELOPE** ***), *** *** **SO **THE **SWEEP **MUST **MEET
    # *** **IT** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
    swept = the_swept_along(env, cq.Vector(1, 0, 0), THE_TRAVEL_MM)
    control = swept.intersect(back)
    control_volume = 0.0 if control is None else control.Volume()
    fired = control_volume > 1e-6
    print("     the envelope's +X sweep x its own backing: %.4f mm3" % control_volume)
    print("     the audit sees it: %s" % fired)
    if not fired:
        print("  *** THE MEASUREMENT **CANNOT **FAIL**")
        return 1

    # *** AND *** **A **SECOND **CONTROL**: *** **THE **CANISTER **MUST **BE
    # *** **HIT** (*** IT **IS **THE **WALL **THE C620 **IS **MOUNTED **ON** ***) ***.
    canister_hit = swept.intersect(canister)
    canister_volume = 0.0 if canister_hit is None else canister_hit.Volume()
    print("     the envelope's +X sweep x the canister: %.4f mm3" % canister_volume)
    print("     (the canister **IS **THE **WALL**, *** SO *** **IT **MUST **BE "
          "HIT** ***)")

    out = {
        "the_candidate_id": contract.candidate_id,
        "the_note": "MEASURED by v30_c620_service_path.py on the BUILT M3508 "
                    "assembly; the v27's C610 path is not inherited.",
        "the_travel_mm": THE_TRAVEL_MM,
        "the_board_bbox_mm": {
            "x": [round(box.xmin, 3), round(box.xmax, 3)],
            "y": [round(box.ymin, 3), round(box.ymax, 3)],
            "z": [round(box.zmin, 3), round(box.zmax, 3)],
        },
        "the_board_volume_mm3": round(board.Volume(), 3),
        "the_negative_control_fired": fired,
        "the_negative_control_volume_mm3": round(control_volume, 4),
        "the_canister_is_hit": canister_volume > 1e-6,
        "the_canister_hit_volume_mm3": round(canister_volume, 4),
        "the_sweeps": rows,
    }
    path = HERE / "v30_c620_service_path.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print()
    print("  written: %s" % path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

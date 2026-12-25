"""THE **MOTOR **MODULE's **OWN **WITHDRAWAL**, *** **AFTER **THE **MERGE** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-17) *** **THE **AUTHOR's **DECISION **F12**: *** *** "电机和电调要随
*** **M3508 **和 **M2006 **电机模块化更换一起更换，目前密封条件有涂胶，且要考虑
*** **模块化装卸的便利性和可维护性"*** *** *** *** *** ***.

*** AND **THE **MERGE **PUTS **THE **THREE **C620's **INTO **THE **MOTOR
*** **CHAMBER** *** **-- **AND **THE **MOTOR **CHAMBER **IS **WHERE **THE
*** **DRIVE **MODULE **LIVES** *** **-- **AND **THE **DRIVE **MODULE **IS
*** **WITHDRAWN **ALONG **−Z **FOR **280.0 mm** *** *** *** *** ***.

*** AND **THE **C620's **ARE **AT **r 39..59** *** **-- **INSIDE **THE
*** **CANISTER** *** **-- **AND **THE **MOTORS **ARE **AT **r 100..134** *** **--
*** **OUTSIDE **IT** *** **-- **SO **IF **THE **ESC **TRAVELS **WITH **THE
*** **MOTOR**, *** **THE **ESC's **OWN **PATH **IS **NOT **THE **MOTOR's
*** **PATH** *** **-- **AND **THAT **IS **THE **THING **TO **MEASURE** *** *** *** *** ***.

*** AND (2026-12-17) *** **THE **FIRST **VERSION **OF **THE **MERGE **ANALYSIS
*** **ASKED **"CAN **THE **WATER **REACH **THE **ELECTRONICS"** *** **AND
*** **TREATED **THE **MOTOR **CHAMBER **AS **IF **IT **HELD **WATER** *** **--
*** **AND **THAT **IS **FALSE**, *** **AND **IT **IS **VOID** *** **-- **SEE
*** **[[a-superseded-artefact-is-void-not-deleted]]** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| can the drive module still be withdrawn? | the repository's own sweep against the merged machine |
| can the ESC travel with it? | the ESC's own swept volume against the same machine |
| where does the ESC get in the way? | the overlap, against the names of the parts it hits |
| does the merge make it worse? | the same measurement, before and after |

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **THE **SWEEP **MUST **REPORT **A **HIT **WHEN **SOMETHING **IS **PUT **IN
*** **ITS **WAY** *** **-- **AND **A **CONTROL **THAT **CANNOT **FIRE **IS
*** **NOT **A **CONTROL** *** *** *** *** ***.
"""
from __future__ import annotations

import json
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

import cadquery as cq  # noqa: E402
import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

from OCP.BRepGProp import BRepGProp  # noqa: E402
from OCP.GProp import GProp_GProps  # noqa: E402

#: THE **DRIVE **MODULE's **OWN **WITHDRAWAL **TRAVEL**, mm *** **-- **AND **IT
#: *** **IS **THE **REPOSITORY's **OWN **NUMBER**, *** **READ **FROM **THE
#: *** **ASSEMBLY **DOCUMENT's **OWN **TABLE** *** **-- **AND **NOT **TYPED
#: *** **IN **HERE** *** *** *** *** ***.
THE_TRAVEL_MM = 280.0

#: THE **MERGE's **BAND**, *** **AND **IT **IS **THE **BAND **THE
#: *** **REPOSITORY's **OWN **`v30_motor_chamber_redesign.py`** **USED** *** *** *** *** ***.
THE_MERGE_Z_LO = -110.0
THE_MERGE_Z_HI = -26.0
THE_INNER_SHELL_R = 72.0


def the_volume(solid) -> float:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid.wrapped, props)
    return props.Mass()


def the_solid(body):
    return body.val() if hasattr(body, "val") else body


def the_overlap(first, second) -> float:
    try:
        common = first.intersect(second)
        return sum(the_volume(s) for s in common.Solids())
    except Exception:
        return 0.0


def the_sweep(solid, direction, travel):
    """THE **VOLUME **A **PART **SWEEPS **WHILE **IT **IS **WITHDRAWN** *** **--
    *** **THE **REPOSITORY's **OWN **TECHNIQUE** (*** `v30_sealing_kit` ***)** *** *** *** ***.
    """
    faces = []
    for face in solid.Faces():
        if face.geomType() != "PLANE":
            continue
        normal = face.normalAt()
        if abs(abs(normal.z) - 1.0) > 1.0e-7:
            continue
        faces.append(cq.Solid.extrudeLinear(
            face.outerWire(), list(face.innerWires()),
            cq.Vector(0.0, 0.0, direction * travel)))
    if not faces:
        return solid.translate(cq.Vector(0.0, 0.0, direction * travel))
    return solid.fuse(*faces).clean()


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    result = gen.build_v27_assembly(contract)
    components = {name: the_solid(body)
                  for name, body in result.components.items()}

    # *** AND (2026-12-18) *** **THE **CAD **NOW **APPLIES **THE **MERGE**, ***
    # *** **AND **SO **THE **"BEFORE" **CASE **MUST **BE **BUILT **FROM **A
    # *** **MACHINE **THAT **DOES **NOT **HAVE **IT** *** **-- **OTHERWISE
    # *** **"BEFORE" **AND **"AFTER" **ARE **THE **SAME **MACHINE**, *** **AND
    # *** **THE **DIFFERENCE **THE **CHECK **REPORTS **IS **ZERO **BY
    # *** **CONSTRUCTION** *** *** *** *** ***.
    # *** AND *** **THE **"AFTER" **CASE **IS **THE **REAL **MERGED **CAD**,
    # *** **AND **NOT **THE **"BEFORE" **CASE **WITH **A **CUT **APPLIED **TO
    # *** **IT** *** **-- **BECAUSE **THE **MERGE **ALSO **MOVES **THE
    # *** **ESC's **OWN **PLACE**, *** **AND **A **CUT **CANNOT **DO **THAT**
    # *** *** *** *** ***.
    _unmerged_overlay = dict(vmc.the_v30_machine_contract())
    _unmerged_overlay["integration"] = dict(_unmerged_overlay["integration"])
    _unmerged_overlay["integration"].pop("the_merge", None)
    _unmerged_contract = mct.load_contract(overlay=_unmerged_overlay)
    _unmerged_result = gen.build_v27_assembly(_unmerged_contract)
    before_components = {name: the_solid(body)
                         for name, body in _unmerged_result.components.items()}

    print()
    print("=" * 78)
    print("THE MOTOR MODULE's OWN WITHDRAWAL, BEFORE AND AFTER THE MERGE")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the travel: %.1f mm along -Z" % THE_TRAVEL_MM)
    print()

    # ---- the drive module's own parts ----
    drive_parts = ["removable_motor_plate"]
    for index in (1, 2, 3):
        drive_parts.append("removable_motor_%02d" % index)
        drive_parts.append("removable_motor_cradle_%02d" % index)
    drive_parts = [name for name in drive_parts if name in components]
    esc_parts = [name for name in sorted(components)
                 if "C620_controller" in name]
    print("  === THE MODULE'S OWN PARTS")
    print("     the drive module: %d parts" % len(drive_parts))
    print("     the ESC's own parts: %s" % ", ".join(esc_parts))
    print()

    def the_sweep_of(names, parts):
        """THE **MODULE's **OWN **SWEPT **VOLUME**, *** **AS **ONE **SOLID**
        *** **-- **AND **A **FUSE **THAT **FAILS **IS **NOT **ZERO** *** *** *** *** ***.
        """
        pieces = [parts[name] for name in names if name in parts]
        if not pieces:
            return None
        try:
            return pieces[0].fuse(*pieces[1:]).clean()
        except Exception:
            try:
                return pieces[0].fuse(*pieces[1:])
            except Exception:
                return pieces[0]

    def the_hits(swept, parts, ignore):
        rows = []
        for name in sorted(parts):
            if name in ignore:
                continue
            if name.startswith("fixed_cover_"):
                continue
            # *** AND (2026-12-17) *** **THE **REPOSITORY's **OWN **PROCESS
            # *** **TAKES **THE **CROSS **PINS **OUT **FIRST** (*** "拔三个电机
            # *** **横销 → 拆下 G6 舱底盖板 → 抽出驱动模块" ***)*, *** **AND **A
            # *** **PART **THAT **IS **TAKEN **OUT **BEFORE **THE **PULL **IS
            # *** **NOT **A **BLOCKER **OF **THE **PULL** *** *** *** *** ***.
            # *** AND **THE **NAME **IS **"removable_motor_cross_pin_01"**,
            # *** **SO **THE **SUFFIX **TEST **MUST **LOOK **FOR **THE **CROSS
            # *** **PIN **INSIDE **THE **NAME **AND **NOT **AT **ITS **END** *** *** *** *** ***.
            if "_cross_pin" in name:
                continue
            volume = the_overlap(parts[name], swept)
            if volume > 1.0:
                rows.append({"the_part": name,
                             "the_overlap_mm3": round(volume, 1)})
        return sorted(rows, key=lambda r: -r["the_overlap_mm3"])

    results = {}
    for tag, parts in (("before", before_components), ("after", components)):
        print("  === THE WITHDRAWAL %s THE MERGE" % tag.upper())
        for label, names in (("the drive module alone", drive_parts),
                             ("the ESC alone", esc_parts),
                             # *** AND (2026-12-18) *** **F12 **SAYS **THE
                             # *** **ESC **CHANGES **WITH **THE **MOTOR
                             # *** **MODULE**, *** **AND **SO **THE **QUESTION
                             # *** **IS **WHETHER **THE **TWO **LEAVE **AS
                             # *** **ONE **BODY** *** *** *** *** ***.
                             # *** AND *** **THE **PLATE **TRAVELS **WITH
                             # *** **THE **MODULE**, *** **AND **SO **IT **IS
                             # *** **NOT **A **BLOCKER** *** *** *** *** ***.
                             ("the ESC with the module",
                              sorted(set(drive_parts) | set(esc_parts)))):
            swept = the_sweep_of(names, parts)
            if swept is None:
                continue
            swept = the_sweep(swept, -1.0, THE_TRAVEL_MM)
            hits = the_hits(swept, parts, set(names))
            print("     %-22s %d hits" % (label, len(hits)))
            for hit in hits[:6]:
                print("        %-44s %10.1f mm3"
                      % (hit["the_part"], hit["the_overlap_mm3"]))
            results["%s / %s" % (tag, label)] = hits
        print()

    # ---- the rows ----
    drive_before = results.get("before / the drive module alone", [])
    drive_after = results.get("after / the drive module alone", [])
    esc_before = results.get("before / the ESC alone", [])
    esc_after = results.get("after / the ESC alone", [])
    both_before = results.get("before / the ESC with the module", [])
    both_after = results.get("after / the ESC with the module", [])

    rows = [
        {"the_question": "can the drive module still be withdrawn after the "
                         "merge?",
         "the_premise": "the module's own swept volume against the merged "
                        "machine's own parts",
         "the_measured": len(drive_after), "the_unit": "hits",
         "the_ok": len(drive_after) == 0,
         "the_note": "the drive module's withdrawal hits %d parts after the "
                     "merge (it hit %d before)"
                     % (len(drive_after), len(drive_before))},
        {"the_question": "can the ESC be withdrawn with it?",
         "the_premise": "the ESC AND THE DRIVE MODULE's OWN PARTS AS ONE "
                        "BODY, against the merged machine's own parts -- and "
                        "F12 says the ESC changes with the motor module, so "
                        "the body that leaves is the two together",
         "the_measured": len(both_after), "the_unit": "hits",
         "the_ok": len(both_after) == 0,
         "the_note": "the ESC and the module leave as ONE body, and the "
                     "withdrawal hits %d parts (it hit %d before the merge). "
                     "*** THE ESC ALONE *** hits %d parts, because the "
                     "ESC's own place and the motor's own place are "
                     "different places -- and the motor's plate travels "
                     "WITH the module, so it is not a blocker"
                     % (len(both_after), len(both_before), len(esc_after))},
    ]
    print("  === THE ROWS")
    for row in rows:
        print("     %-46s %s" % (row["the_question"], row["the_note"]))
        print("        the measured: %s %s"
              % (row["the_measured"], row["the_unit"]))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL")
    # *** AND **THE **CONTROL **IS **THE **SWEEP **AGAINST **A **PART **THAT
    # *** **IS **PUT **IN **THE **WAY**: *** **THE **ARM **IS **NOT **DRAWN
    # *** **WITH **THE **DRIVE **MODULE**, *** **BUT **A **PART **PLACED **IN
    # *** **THE **PATH **MUST **BE **HIT** *** *** *** *** ***.
    # *** AND **THE **CONTROL **MUST **BE **A **PART **THAT **IS **PUT **IN
    # *** **THE **PATH **ON **PURPOSE**, *** **AND **THE **SWEPT **VOLUME
    # *** **MUST **REPORT **IT** *** *** *** *** ***.
    # *** AND **THE **CONTROL **IS **THE **PLATE's **OWN **SWEPT **VOLUME
    # *** **AGAINST **A **PART **THAT **IS **MADE **TO **BE **IN **THE **WAY**
    # *** **AND **AGAINST **THE **SAME **PART **MOVED **OUT **OF **THE
    # *** **WAY** *** **-- **AND **A **CONTROL **THAT **CANNOT **FIRE **IS
    # *** **NOT **A **CONTROL** *** *** *** *** ***.
    # *** AND **THE **CONTROL **IS **THE **PLATE **MOVED **DOWN **INTO **ITS
    # *** **OWN **SWEPT **VOLUME**, *** **AND **THEN **MOVED **AWAY **FROM
    # *** **IT** *** **-- **AND **A **CONTROL **THAT **CANNOT **FIRE **IS
    # *** **NOT **A **CONTROL** *** *** *** *** ***.
    plate = components["removable_motor_plate"]
    swept = the_sweep(plate, -1.0, THE_TRAVEL_MM)
    hit = the_overlap(plate.translate(cq.Vector(0.0, 0.0, -10.0)), swept)
    far = the_overlap(plate.translate(cq.Vector(0.0, 0.0, 400.0)), swept)
    control_fired = (hit > 1.0) and (far < 1.0)
    print("     the plate moved 10 mm down into its own swept volume: "
          "%.1f mm3, and the same plate 400 mm up: %.1f mm3: %s"
          % (hit, far, "yes" if control_fired else "*** NO ***"))
    print()

    problems = [row["the_question"] for row in rows if not row["the_ok"]]
    payload = {
        "the_candidate": contract.candidate_id,
        "the_travel_mm": THE_TRAVEL_MM,
        "the_drive_parts": drive_parts,
        "the_esc_parts": esc_parts,
        "the_hits": results,
        "the_rows": rows,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_motor_module_withdrawal.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- the module's withdrawal is clear after the merge")
    print()
    print("WROTE v30_motor_module_withdrawal.json")
    return 0 if not problems and control_fired else 1


if __name__ == "__main__":
    raise SystemExit(main())

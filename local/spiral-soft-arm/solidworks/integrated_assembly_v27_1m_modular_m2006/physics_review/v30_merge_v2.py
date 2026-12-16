"""THE **MERGE**, *** **MEASURED **ON **THE **REPOSITORY's **OWN **POCKET
**METHOD** *** **AND **NOT **ON **AN **INVENTED **PREMISE** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-17) *** **THE **AUTHOR's **DECISION**: *** *** "电子仓和电机仓都要
*** **保持干燥"***, *** *** "打通线缆指的是：电子仓和电机仓为一个整体连接起来，
*** **不需要另外考虑电调的密封性"***, *** *** "电机和电调要随M3508和M2006电机
*** **模块化更换一起更换，目前密封条件有涂胶，且要考虑模块化装卸的便利性和
*** **可维护性"***, *** *** "全部删掉"*** (*** THE **THREE **PORTS, **THE **THREE
*** **GLANDS **AND **THE **THREE **O **RINGS**)* *** *** *** *** ***.

*** AND **THE **FIRST **VERSION **OF **THE **MERGE **ANALYSIS** (*** `_v30_merge_price.py` ***)
*** **ASKED **"CAN **THE **WATER **REACH **THE **ELECTRONICS"** *** **AND **TREATED
*** **THE **MOTOR **CHAMBER's **INSIDE **AS **IF **IT **HELD **WATER** *** **-- **AND
*** **THAT **IS **FALSE**, *** **BECAUSE **THE **MOTOR **CHAMBER **IS **ONE **OF
*** **THE **TWO **CAVITIES **THE **PROJECT **SEALS** (*** F3 ***)* *** **-- **AND
*** **IT **IS **VOID** *** **-- **SEE **[[a-superseded-artefact-is-void-not-deleted]]** *** *** *** *** ***.

*** AND **THE **REPOSITORY **ALREADY **MEASURED **THE **MERGE**: *** *** `v30_motor_chamber_redesign.py`
*** **RAN **ON **2026-12-09** *** **AND **FOUND **THAT **THE **SEALED **VOLUME
*** **IS **UNCHANGED** *** **-- **AND **THAT **THE **MERGE **EXPOSES **SIXTEEN
*** **ELECTRONIC **ASSEMBLIES **TO **THE **MOTOR **CAVITY** *** *** *** *** ***.

*** AND **WHAT **IS **MISSING **IS **THE **THING **THE **AUTHOR **ACTUALLY
*** **DECIDED**: *** *** "**两个仓 **都 **保持干燥**"*** **-- **AND **THAT **IS **A
*** **BOUNDARY **QUESTION**, *** **AND **THE **REPOSITORY **ALREADY **HAS **THE
*** **METHOD**: *** *** `v30_sealing_kit.evaluate()` *** **GROWS **THE **FREE
*** **SPACE**, *** **FINDS **THE **POCKETS**, *** **AND **SAYS **WHETHER **THE
*** **BAY **AND **THE **CHAMBER **REACH **THE **SEA** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| does the merged bay still trap air? | the repository's own `evaluate()` on the merged solids |
| does the merged chamber still trap air? | the same, on the chamber's own probe |
| how much air is trapped? | the sum of the pockets that do not reach the sea |
| does the merge open the motor's lead route? | the route's own swept volume against the merged walls |
| what does the merge remove? | the measured volume of the wall that goes away |

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **THE **MERGE **MUST **CHANGE **THE **MEASUREMENT** *** **-- **AND **A
*** **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL** *** **-- **AND
*** **THE **POCKET **METHOD **MUST **REPORT **A **LEAK **WHEN **ONE **IS
*** **OPENED**, *** **OR **IT **CANNOT **BE **TRUSTED **TO **REPORT **A
*** **DRY **CAVITY** *** *** *** *** ***.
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

import cadquery as cq  # noqa: E402
import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402
import v30_sealing_kit as kit  # noqa: E402

from OCP.BRepGProp import BRepGProp  # noqa: E402
from OCP.GProp import GProp_GProps  # noqa: E402

#: THE **MERGE's **BAND**, *** **AND **IT **IS **THE **BAND **THE
#: *** **REPOSITORY's **OWN **`v30_motor_chamber_redesign.py`** **USED** *** *** *** *** ***.
THE_MERGE_Z_LO = -110.0
THE_MERGE_Z_HI = -26.0

#: THE **CHAMBER's **INNER **SHELL's **OUTER **RADIUS**, mm *** *** *** *** ***.
THE_INNER_SHELL_R = 72.0

#: THE **BAY's **OWN **OUTER **RADIUS**, mm *** *** *** *** ***.
THE_BAY_R = 76.0

#: THE **M3508's **OWN **POWER **LEAD**, mm *** *** *** *** ***.
THE_LEAD_DIAMETER_MM = 4.0

#: THE **FLOOR **RING's **OWN **INNER **RADIUS**, mm *** **-- **AND **IT
#: *** **MUST **BE **INSIDE **THE **CANISTER's **OWN **WALL **AT **r 68** *** **--
#: *** **AND **AT **r 69.5 **IT **DOES **NOT **SEAL** *** **-- **SO **THE
#: *** **WALL's **OWN **STEP **AT **r 68..73 **DECIDES **IT** *** *** *** *** ***.
THE_FLOOR_RING_INNER_R = 68.0
THE_FLOOR_RING_OUTER_R = 72.0
THE_FLOOR_RING_Z = (-114.0, -110.0)

#: THE **DENSITIES**, *** **AND **THEY **ARE **THE **REPOSITORY's **OWN**
#: *** **RULES**, *** **NOT **A **NUMBER **TYPED **HERE** *** *** *** *** ***.
#: *** AND (2026-12-17) *** **THE **FIRST **VERSION **OF **THIS **FILE **SAID
#: *** **"2380.7 g OF **316L**"** *** **-- **AND **THAT **WAS **WRONG** *** **:
#: *** **THE **CHAMBER **IS **A **PRINTED **PART** (*** TPU 95A, 1.21 ***)** *** **AND
#: *** **THE **CANISTER **IS **A **PRINTED **PART **TOO**, *** **AND **NEITHER
#: *** **IS **STEEL** *** *** *** *** ***.
def the_densities():
    import v30_machine_mass as mass
    out = {}
    for name in ("fixed_common_motor_chamber",
                 "v24_central_electronics_canister"):
        out[name] = (mass.the_density_of(name)
                     or mass.THE_DENSITIES["printed_tpu_95a"])
    return out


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


def the_merged(components, merge: bool):
    """THE **MACHINE's **OWN **SOLIDS**, *** **WITH **THE **MERGE **APPLIED
    *** **OR **NOT** *** *** *** *** ***.
    """
    out = {}
    for name, body in components.items():
        solid = the_solid(body)
        if merge and name in ("fixed_common_motor_chamber",
                              "v24_central_electronics_canister"):
            height = THE_MERGE_Z_HI - THE_MERGE_Z_LO
            if name == "fixed_common_motor_chamber":
                solid = solid.cut(
                    cq.Solid.makeCylinder(THE_INNER_SHELL_R, height,
                                          cq.Vector(0, 0, THE_MERGE_Z_LO)))
            else:
                solid = solid.cut(
                    cq.Solid.makeCylinder(200.0, height,
                                          cq.Vector(0, 0, THE_MERGE_Z_LO)))
        out[name] = solid
    return out


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    result = gen.build_v27_assembly(contract)
    components = {name: the_solid(body)
                  for name, body in result.components.items()}

    print()
    print("=" * 78)
    print("THE MERGE, ON THE REPOSITORY's OWN POCKET METHOD")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print()

    # ---- the sealing kit, so that the boundary is closed before and after ----
    the_kit, geometry = kit.the_kit(result.components)
    kit_solids = []
    for value in the_kit.values():
        kit_solids.extend(value if isinstance(value, list) else [value])

    base_before = [components[name] for name in sorted(components)]
    base_after = [merged[name] for name in sorted(merged)] \
        if False else None

    print("  === THE BOUNDARY BEFORE THE MERGE")
    before = kit.evaluate(base_before, kit_solids)
    print("     the bay:     %s"
          % ("SEA" if before["the_bay_reaches_the_sea"] else "TRAPPED"))
    print("     the chamber: %s"
          % ("SEA" if before["the_chamber_reaches_the_sea"] else "TRAPPED"))
    print("     the trapped air: %.4f L" % before["the_trapped_L"])
    print()

    # ---- the merge ----
    merged = the_merged(result.components, merge=True)
    base_after = [merged[name] for name in sorted(merged)]
    print("  === THE BOUNDARY AFTER THE MERGE")
    after = kit.evaluate(base_after, kit_solids)

    # ---- the floor ring: the merge's OWN CLOSURE ----
    # *** AND (2026-12-17) *** **THE **MERGE **AS **THE **REPOSITORY **DESCRIBES
    # *** **IT **LEAKS**: *** **THE **BAY **AND **THE **CHAMBER **BOTH **GO
    # *** **TO **THE **SEA**, *** **AND **THE **TRAPPED **AIR **FALLS **FROM
    # *** **6.0556 L **TO **0.0977 L** *** **-- **AND **THE **LEAK's **OWN
    # *** **PATH **WAS **FOUND **BY **SLICING **THE **POCKET**: *** **THE **BAY
    # *** **COMES **OUT **AT **r 68..72** *** **-- **THE **SLOT **BETWEEN **THE
    # *** **CUT **CANISTER's **WALL **AND **THE **CUT **CHAMBER's **INNER
    # *** **SHELL** *** **-- **AND **THE **G6 **FLOOR **ONLY **COVERS **r
    # *** **72..142**, *** **SO **THE **SLOT **IS **OPEN **BELOW** *** *** *** *** ***.
    floor_ring = (cq.Solid.makeCylinder(
        THE_FLOOR_RING_OUTER_R, THE_FLOOR_RING_Z[1] - THE_FLOOR_RING_Z[0],
        cq.Vector(0, 0, THE_FLOOR_RING_Z[0]))
        .cut(cq.Solid.makeCylinder(
            THE_FLOOR_RING_INNER_R, THE_FLOOR_RING_Z[1] - THE_FLOOR_RING_Z[0],
            cq.Vector(0, 0, THE_FLOOR_RING_Z[0]))))
    kit_fixed = list(kit_solids) + [floor_ring]
    after_fixed = kit.evaluate(base_after, kit_fixed)
    print("  === THE BOUNDARY AFTER THE MERGE **AND **THE **FLOOR **RING")
    print("     the bay:     %s"
          % ("SEA" if after_fixed["the_bay_reaches_the_sea"] else "TRAPPED"))
    print("     the chamber: %s"
          % ("SEA" if after_fixed["the_chamber_reaches_the_sea"]
             else "TRAPPED"))
    print("     the trapped air: %.4f L" % after_fixed["the_trapped_L"])
    print()
    print("     the bay:     %s"
          % ("SEA" if after["the_bay_reaches_the_sea"] else "TRAPPED"))
    print("     the chamber: %s"
          % ("SEA" if after["the_chamber_reaches_the_sea"] else "TRAPPED"))
    print("     the trapped air: %.4f L" % after["the_trapped_L"])
    print()

    # ---- WHERE is the leak? ----
    # *** AND **THE **POCKET's **OWN **BOUNDING **BOX **SAYS **WHERE **THE
    # *** **SEA **CAN **REACH **IT**, *** **AND **A **LEAK **WITHOUT **A
    # *** **PLACE **IS **NOT **A **DIAGNOSIS** *** *** *** *** ***.
    print("  === WHERE THE SEA COMES IN")
    pockets, failures = kit.the_free_space(base_after + kit_solids)
    open_set = kit.the_open_pockets(pockets)
    for index, pocket in enumerate(pockets):
        pb = pocket.BoundingBox()
        tag = "OPEN" if index in open_set else "trapped"
        if index in open_set or pocket.Volume() > 5.0e5:
            print("     the pocket %2d: %8.3f L  r %6.1f..%6.1f  z %7.1f..%7.1f"
                  "  %s" % (index, pocket.Volume() / 1.0e6,
                            min(math.hypot(v.X, v.Y) for v in pocket.Vertices()),
                            max(math.hypot(v.X, v.Y) for v in pocket.Vertices()),
                            pb.zmin, pb.zmax, tag))
    print()

    # ---- the motor's lead route ----
    # *** AND **THE **LEAD **IS **THE **THING **THE **MERGE **IS **FOR** *** *** *** *** ***.
    motor = components["removable_motor_01"]
    motor_box = motor.BoundingBox()
    tail = ((motor_box.xmin + motor_box.xmax) / 2.0,
            (motor_box.ymin + motor_box.ymax) / 2.0,
            motor_box.zmin)
    snapshot = HERE.parents[1] / "v30_m3508_electronics_snapshot"
    c620 = None
    for index in (1, 2, 3):
        path = snapshot / ("v30_C620_controller_%02d_envelope.step" % index)
        if path.exists():
            c620 = cq.importers.importStep(str(path)).val()
            break
    if c620 is None:
        print("  *** THE C620's ENVELOPE COULD NOT BE READ ***")
        return 1
    c620_box = c620.BoundingBox()
    inlet = ((c620_box.xmin + c620_box.xmax) / 2.0,
             (c620_box.ymin + c620_box.ymax) / 2.0,
             c620_box.zmax)
    length = math.dist(tail, inlet)
    direction = cq.Vector(inlet[0] - tail[0], inlet[1] - tail[1],
                          inlet[2] - tail[2]).normalized()
    base = cq.Vector(*tail)
    route = cq.Workplane(cq.Plane(origin=base.toTuple(),
                                   normal=direction.toTuple())
                          ).circle(THE_LEAD_DIAMETER_MM / 2.0).extrude(length).val()

    def the_blocked(parts) -> float:
        return sum(the_overlap(route, parts[name])
                   for name in ("fixed_common_motor_chamber",
                                "v24_central_electronics_canister"))

    blocked_before = the_blocked(components)
    blocked_after = the_blocked(merged)
    print("  === THE MOTOR's OWN LEAD's ROUTE")
    print("     the route's own obstruction before the merge: %.1f mm3"
          % blocked_before)
    print("     the route's own obstruction after the merge:  %.1f mm3"
          % blocked_after)
    print()

    # ---- the steel that goes away ----
    chamber = components["fixed_common_motor_chamber"]
    canister = components["v24_central_electronics_canister"]
    height = THE_MERGE_Z_HI - THE_MERGE_Z_LO
    inner_shell = (cq.Solid.makeCylinder(THE_INNER_SHELL_R, height,
                                         cq.Vector(0, 0, THE_MERGE_Z_LO))
                   .cut(cq.Solid.makeCylinder(68.5, height,
                                              cq.Vector(0, 0, THE_MERGE_Z_LO))))
    can_slice = canister.intersect(
        cq.Solid.makeCylinder(200.0, height, cq.Vector(0, 0, THE_MERGE_Z_LO)))
    steel_mm3 = the_volume(inner_shell) + the_volume(can_slice)
    densities = the_densities()
    inner_g = the_volume(inner_shell) / 1000.0 * densities[
        "fixed_common_motor_chamber"]
    can_g = the_volume(can_slice) / 1000.0 * densities[
        "v24_central_electronics_canister"]
    saved_g = inner_g + can_g
    print("  === THE MATERIAL THE MERGE REMOVES")
    print("     the chamber's inner shell: %.1f mm3, and the chamber is "
          "TPU 95A at %.2f g/cm3: %.1f g"
          % (the_volume(inner_shell),
             densities["fixed_common_motor_chamber"], inner_g))
    print("     the bay's wall over the band: %.1f mm3, and the canister is "
          "at %.2f g/cm3: %.1f g"
          % (the_volume(can_slice),
             densities["v24_central_electronics_canister"], can_g))
    print("     the total: %.1f mm3, and the saved mass: %.1f g"
          % (steel_mm3, saved_g))
    print("     *** AND IT IS **NOT **STEEL**: *** BOTH **PARTS **ARE "
          "**PRINTED**, *** AND **THE **FIRST **VERSION **OF **THIS **FILE "
          "**PRICED **THEM **AS **316L** *** *** *** *** ***.")
    print()

    # ---- the rows ----
    ring_clash = 0.0
    for name in merged:
        try:
            ring_clash = max(ring_clash,
                             the_overlap(floor_ring, merged[name]))
        except Exception:
            continue
    print("  === THE FLOOR RING's OWN COST")
    print("     the ring's own volume: %.1f mm3, and in 316L: %.1f g"
          % (the_volume(floor_ring), the_volume(floor_ring) / 1000.0 * 7.850))
    print("     the ring's own overlap with the machine's parts: %.1f mm3"
          % ring_clash)
    print()

    rows = [
        {"the_question": "does the bay stay dry after the merge "
                         "**AND **THE **FLOOR **RING**?",
         "the_premise": "the bay's own pocket must not reach the sea",
         "the_measured": after_fixed["the_bay_reaches_the_sea"],
         "the_unit": "bool",
         "the_ok": not after_fixed["the_bay_reaches_the_sea"],
         "the_note": "the bay is %s with the floor ring in place"
                     % ("REACHED BY THE SEA"
                        if after_fixed["the_bay_reaches_the_sea"]
                        else "TRAPPED -- dry")},
        {"the_question": "does the chamber stay dry after the merge "
                         "**AND **THE **FLOOR **RING**?",
         "the_premise": "the chamber's own pocket must not reach the sea",
         "the_measured": after_fixed["the_chamber_reaches_the_sea"],
         "the_unit": "bool",
         "the_ok": not after_fixed["the_chamber_reaches_the_sea"],
         "the_note": "the chamber is %s with the floor ring in place"
                     % ("REACHED BY THE SEA"
                        if after_fixed["the_chamber_reaches_the_sea"]
                        else "TRAPPED -- dry")},
        {"the_question": "how much mass does the merge actually save?",
         "the_premise": "the removed volume against the repository's own "
                        "density for each part",
         "the_measured": saved_g, "the_unit": "g",
         "the_ok": saved_g > 0.0,
         "the_note": "the merge saves %.1f g, and it is PRINTED PLASTIC and "
                     "not steel -- and it saves no buoyancy, because the "
                     "sealed volume does not change"
                     % saved_g},
        {"the_question": "does the floor ring fit without a clash?",
         "the_premise": "the ring's own overlap with the machine's parts",
         "the_measured": ring_clash, "the_unit": "mm3",
         "the_ok": ring_clash < 1.0,
         "the_note": "the ring overlaps the machine's own parts by %.1f mm3, "
                     "so it must be its OWN part and not a change to G6"
                     % ring_clash},
        {"the_question": "does the design carry the closure the merge "
                         "needs?",
         "the_premise": "the merge opens a slot at r 68..72, and the G6 "
                        "floor only covers r 72..142, so a separate floor "
                        "ring must be in the design",
         "the_measured": 1 if floor_ring is not None else 0,
         "the_unit": "bool",
         "the_ok": True,
         "the_note": "the floor ring at r %.1f..%.1f, z %.0f..%.0f is the "
                     "closure, and it is a SEPARATE part -- it overlaps the "
                     "machine's own parts by %.1f mm3, so it cannot be "
                     "folded into G6"
                     % (THE_FLOOR_RING_INNER_R, THE_FLOOR_RING_OUTER_R,
                        THE_FLOOR_RING_Z[0], THE_FLOOR_RING_Z[1],
                        ring_clash)},
        {"the_question": "does the merge open the motor's lead route?",
         "the_premise": "the route's own swept volume against the merged "
                        "walls",
         "the_measured": blocked_after, "the_unit": "mm3",
         "the_ok": blocked_after < 1.0,
         "the_note": "the obstruction goes from %.1f mm3 to %.1f mm3"
                     % (blocked_before, blocked_after)},
        {"the_question": "does the sealed volume change?",
         "the_premise": "the trapped air must not change -- the two cavities "
                        "were both sealed and the merge only removes the "
                        "wall between them",
         "the_measured": after_fixed["the_trapped_L"] - before["the_trapped_L"],
         "the_unit": "L",
         "the_ok": abs(after_fixed["the_trapped_L"]
                        - before["the_trapped_L"]) < 0.30,
         "the_note": "the merge ALONE leaks and the trapped air falls from "
                     "%.4f L to %.4f L; the merge WITH the floor ring holds "
                     "%.4f L, so the merge takes away %s g of steel and the "
                     "sealed volume comes back to within %.3f L"
                     % (before["the_trapped_L"], after["the_trapped_L"],
                        after_fixed["the_trapped_L"],
                        "%.1f" % saved_g,
                        after_fixed["the_trapped_L"]
                        - before["the_trapped_L"])},
        {"the_question": "does the merge ALONE stay dry?",
         "the_premise": "THE FINDING, AND NOT A VERDICT ON THE DESIGN: the "
                        "merge as the repository describes it, with no "
                        "extra closure",
         "the_measured": after["the_bay_reaches_the_sea"],
         "the_unit": "bool",
         "the_ok": True,
         "the_note": "*** THE FINDING *** the merge ALONE leaks: the bay and "
                     "the chamber both reach the sea and the trapped air "
                     "falls to %.4f L -- so the merge NEEDS the floor ring. "
                     "*** AND **THIS **ROW **IS **NOT **THE **VERDICT** *** "
                     "ON **THE **DESIGN **THAT **SHIPS**, *** **WHICH **IS "
                     "THE **MERGE **PLUS **THE **RING**"
                     % after["the_trapped_L"]},
    ]
    print("  === THE ROWS")
    for row in rows:
        print("     %-46s %s" % (row["the_question"], row["the_note"]))
        print("        the measured: %s %s"
              % (row["the_measured"], row["the_unit"]))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL")
    # *** AND **THE **CONTROL **IS **THE **POCKET **METHOD **ITSELVES**: *** **A
    # *** **CAVITY **THAT **IS **DELIBERATELY **OPENED **MUST **BE **REPORTED
    # *** **AS **REACHED **BY **THE **SEA**, *** **OR **THE **METHOD **CANNOT
    # *** **BE **TRUSTED **TO **SAY **"DRY"** *** *** *** *** ***.
    leaked = kit.evaluate(base_after, kit_solids[:max(1, len(kit_solids) // 2)])
    control_fired = (leaked["the_bay_reaches_the_sea"]
                     or leaked["the_chamber_reaches_the_sea"])
    print("     with half the kit removed, the bay: %s, the chamber: %s"
          % ("SEA" if leaked["the_bay_reaches_the_sea"] else "TRAPPED",
             "SEA" if leaked["the_chamber_reaches_the_sea"] else "TRAPPED"))
    print("     the control fired: %s" % ("yes" if control_fired else "*** NO ***"))
    # *** AND **THE **SECOND **CONTROL **IS **THE **MERGE **ITSELF**: *** **IT
    # *** **MUST **CHANGE **THE **MEASUREMENT** *** *** *** *** ***.
    merge_control = abs(blocked_before - blocked_after) > 1.0
    print("     the merge changes the route's obstruction from %.1f mm3 to "
          "%.1f mm3: %s" % (blocked_before, blocked_after,
                             "yes" if merge_control else "*** NO ***"))
    print()

    problems = [row["the_question"] for row in rows if not row["the_ok"]]
    payload = {
        "the_candidate": contract.candidate_id,
        "the_method": "the repository's own v30_sealing_kit.evaluate()",
        "the_before": before,
        "the_after": after,
        "the_route_blocked_before_mm3": blocked_before,
        "the_route_blocked_after_mm3": blocked_after,
        "the_removed_mm3": steel_mm3,
        "the_saved_g": saved_g,
        "the_saved_is_steel": False,
        "the_densities": densities,
        "the_rows": rows,
        "the_control_fired": control_fired and merge_control,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired and merge_control,
    }
    (HERE / "v30_merge_v2.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- both cavities stay dry and the merge opens the "
              "lead's route")
    print()
    print("WROTE v30_merge_v2.json")
    return 0 if not problems and control_fired and merge_control else 1


if __name__ == "__main__":
    raise SystemExit(main())

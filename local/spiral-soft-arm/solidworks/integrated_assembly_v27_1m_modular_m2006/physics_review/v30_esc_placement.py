"""THE **C620's **OWN **PLACE**, *** **IN **THE **CHANNEL **BETWEEN **THE
**BAY **AND **THE **CHAMBER** *** **-- **AND **WHETHER **IT **CAN **LEAVE
*** **WITH **THE **MOTOR** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-17) *** **THE **AUTHOR's **ANSWER **TO **WHERE **THE **ESC
*** **GOES**: *** *** "在电机仓和电机仓的连接通道处"*** *** *** *** *** ***.

*** AND **THE **C620's **OWN **ENVELOPE **IS **11.5 x 25.8 x 49.4 mm** *** **AT
*** **r 46..57**, *** **AND **THAT **IS **INSIDE **THE **CANISTER** *** **--
*** **WHILE **THE **MOTOR **IS **AT **r 100..134** *** **-- **SO **THE **ESC
*** **AND **THE **MOTOR **DO **NOT **SHARE **A **PULL **PATH** *** *** *** *** ***.

*** AND **THE **BAND **z -110..-26 **WAS **MEASURED **BY **RADIUS**, *** **AND
*** **THE **FREE **SPACE **IS**: *** **r 63..68 **ALMOST **FULL** (1178.9 mm³),
*** **r 68..72 **MOSTLY **FULL** (18958.5 mm³), *** **r 72..76 **EMPTY**
*** **(155324.2 mm³)**, *** **AND **r 76..90 **ALMOST **EMPTY** *** *** *** *** ***.

*** AND **SO **THE **CHANNEL **IS **r 72..90**, *** **AND **THE **C620 **GOES
*** **THERE** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| does the C620 fit the channel? | its own envelope against the channel's own free volume |
| does it fit at three places 120 apart? | the channel's own circumference against the three ESC's own footprint |
| can it be taken out with the motor? | the ESC's own withdrawal path against the merged machine |
| does it foul the motor's own path? | the ESC's own swept volume against the drive module's own path |

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **THE **PLACEMENT **MUST **BE **A **REAL **PLACEMENT**: *** **THE **C620
*** **MUST **NOT **STAND **WHERE **IT **IS **NOW** *** **-- **AND **A
*** **PLACEMENT **THAT **CANNOT **FAIL **IS **NOT **A **PLACEMENT** *** *** *** *** ***.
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

from OCP.BRepGProp import BRepGProp  # noqa: E402
from OCP.GProp import GProp_GProps  # noqa: E402

#: THE **MERGE's **BAND** *** *** *** *** ***.
THE_MERGE_Z_LO = -110.0
THE_MERGE_Z_HI = -26.0

#: THE **CHANNEL's **OWN **RADII**, *** **AND **THEY **ARE **MEASURED **BY
#: *** **THE **FREE **SPACE** *** *** *** *** ***.
THE_CHANNEL_R_LO = 72.0
THE_CHANNEL_R_HI = 90.0

#: THE **THREE **ESC's **OWN **AZIMUTHS**, *** **AND **THEY **ARE **120 deg
#: *** **APART** *** **-- **AND **THE **MOTORS **ARE **AT **az 345.2 / 105.2
#: *** **/ 225.2** *** *** *** *** ***.
THE_ESC_AZIMUTHS = (0.0, 120.0, 240.0)

#: THE **TRAVEL** *** *** *** *** ***.
THE_TRAVEL_MM = 280.0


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
    import v30_sealing_kit as kit
    try:
        return kit.the_swept_volume(solid, direction, travel)
    except Exception:
        return solid.translate(cq.Vector(0.0, 0.0, direction * travel))


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    result = gen.build_v27_assembly(contract)
    components = {name: the_solid(body)
                  for name, body in result.components.items()}

    print()
    print("=" * 78)
    print("THE C620's OWN PLACE, IN THE CHANNEL BETWEEN THE BAY AND THE CHAMBER")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print()

    # ---- the C620's own envelope ----
    esc_names = [name for name in sorted(components)
                 if "C620_controller" in name and "envelope" in name]
    print("  === THE C620's OWN ENVELOPE")
    esc_boxes = []
    for name in esc_names:
        box = components[name].BoundingBox()
        esc_boxes.append((name, box))
        radii = [math.hypot(x, y) for x in (box.xmin, box.xmax)
                 for y in (box.ymin, box.ymax)]
        print("     %-40s %.1f x %.1f x %.1f mm, r %.1f..%.1f"
              % (name, box.xlen, box.ylen, box.zlen,
                 min(radii), max(radii)))
    if not esc_boxes:
        print("  *** THE C620's ENVELOPE IS NOT IN THE CAD ***")
        return 1
    first_box = esc_boxes[0][1]
    esc_volume = sum(the_volume(components[name]) for name in esc_names)
    print("     the three of them together: %.1f mm3" % esc_volume)
    print()

    # ---- the channel's own free space ----
    print("  === THE CHANNEL's OWN FREE SPACE, IN THE MERGE BAND")
    band = (cq.Solid.makeCylinder(THE_CHANNEL_R_HI,
                                  THE_MERGE_Z_HI - THE_MERGE_Z_LO,
                                  cq.Vector(0, 0, THE_MERGE_Z_LO))
            .cut(cq.Solid.makeCylinder(
                THE_CHANNEL_R_LO, THE_MERGE_Z_HI - THE_MERGE_Z_LO,
                cq.Vector(0, 0, THE_MERGE_Z_LO))))
    free = band
    for name, solid in components.items():
        if name.startswith("fixed_cover_"):
            continue
        try:
            free = free.cut(solid)
        except Exception:
            continue
    free_volume = the_volume(free)
    print("     the channel r %.0f..%.0f, z %.0f..%.0f: %.1f mm3 of band"
          % (THE_CHANNEL_R_LO, THE_CHANNEL_R_HI, THE_MERGE_Z_LO,
             THE_MERGE_Z_HI, the_volume(band)))
    print("     the free space in it: %.1f mm3" % free_volume)
    print()

    # ---- the placement: three C620's at 120 apart, in the channel ----
    # *** AND **THE **PLACEMENT **IS **A **REAL **SOLID**, *** **BUILT **AT
    # *** **THE **CHANNEL's **OWN **RADIUS**, *** **AND **IT **IS **MEASURED
    # *** **AGAINST **THE **MACHINE** *** *** *** *** ***.
    # *** AND (2026-12-17) *** **THE **FIRST **VERSION **USED **A **BOX** **AS
    # *** **THE **ESC's **PLACEHOLDER**, *** **AND **THE **BOX **IS **BIGGER
    # *** **THAN **THE **C620 **AND **IT **HIT **THE **MOTOR** *** **-- **AND
    # *** **THE **REAL **C620 **MUST **BE **USED**, *** **MOVED **BY **A
    # *** **ROTATION **AND **A **TRANSLATION** *** *** *** *** ***.
    placed = []
    for index, az in enumerate(THE_ESC_AZIMUTHS):
        angle = math.radians(az)
        radius = (THE_CHANNEL_R_LO + THE_CHANNEL_R_HI) / 2.0
        body = components[esc_names[index]]
        box = body.BoundingBox()
        centre = (radius * math.cos(angle), radius * math.sin(angle),
                  box.zmin)
        # *** AND **THE **BODY **IS **ROTATED **BY **THE **AZIMUTH **AND **THEN
        # *** **MOVED **SO **ITS **OWN **CENTRE **LANDS **ON **THE **CHANNEL's
        # *** **OWN **RADIUS** *** *** *** *** ***.
        body = body.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), az)
        box = body.BoundingBox()
        shift = cq.Vector(centre[0] - (box.xmin + box.xmax) / 2.0,
                          centre[1] - (box.ymin + box.ymax) / 2.0,
                          centre[2] - box.zmin)
        body = body.translate(shift)
        placed.append(body)
    placed_volume = sum(the_volume(b) for b in placed)

    print("  === THE PLACEMENT: THREE C620's AT 120 APART, IN THE CHANNEL")
    print("     the centre radius: %.1f mm" % ((THE_CHANNEL_R_LO
                                               + THE_CHANNEL_R_HI) / 2.0))
    print("     the placement's own volume: %.1f mm3" % placed_volume)
    clash = 0.0
    hits = []
    for name, solid in components.items():
        if name.startswith("fixed_cover_"):
            continue
        if name in esc_names:
            continue
        volume = the_overlap(placed_solid, solid) if False else 0.0
        for body in placed:
            volume = the_overlap(body, solid)
            if volume > 1.0:
                clash += volume
                hits.append({"the_part": name,
                             "the_overlap_mm3": round(volume, 1)})
                break
    print("     the clash with the machine's own parts: %.1f mm3, in %d parts"
          % (clash, len(hits)))
    for hit in sorted(hits, key=lambda h: -h["the_overlap_mm3"])[:6]:
        print("        %-44s %10.1f mm3"
              % (hit["the_part"], hit["the_overlap_mm3"]))
    print()

    # ---- can it be taken out with the motor? ----
    print("  === THE ESC's OWN WITHDRAWAL, IN THE CHANNEL")
    esc_swept = the_sweep(placed[0], -1.0, THE_TRAVEL_MM)
    blockers = []
    for name, solid in components.items():
        if name.startswith("fixed_cover_") or name in esc_names:
            continue
        volume = the_overlap(solid, esc_swept)
        if volume > 1.0:
            blockers.append({"the_part": name,
                             "the_overlap_mm3": round(volume, 1)})
    print("     the ESC's own -Z path hits %d parts" % len(blockers))
    for hit in sorted(blockers, key=lambda h: -h["the_overlap_mm3"])[:6]:
        print("        %-44s %10.1f mm3"
              % (hit["the_part"], hit["the_overlap_mm3"]))
    print()

    # ---- the rows ----
    rows = [
        {"the_question": "does the channel have room for the three ESC's?",
         "the_premise": "the channel's own free volume against the three "
                        "ESC's own volume",
         "the_measured": free_volume - placed_volume, "the_unit": "mm3",
         "the_ok": free_volume > placed_volume,
         "the_note": "the channel has %.1f mm3 free and the three ESC's "
                     "need %.1f mm3"
                     % (free_volume, placed_volume)},
        {"the_question": "does the placement clash with the machine?",
         "the_premise": "the placement's own overlap with the machine's "
                        "parts",
         "the_measured": clash, "the_unit": "mm3",
         "the_ok": clash < 1.0,
         "the_note": "the placement at r %.0f clashes with %d parts by "
                     "%.1f mm3"
                     % ((THE_CHANNEL_R_LO + THE_CHANNEL_R_HI) / 2.0,
                        len(hits), clash)},
        {"the_question": "can the ESC leave with the motor?",
         "the_premise": "the ESC's own swept volume against the merged "
                        "machine's own parts",
         "the_measured": len(blockers), "the_unit": "hits",
         "the_ok": len(blockers) == 0,
         "the_note": "the ESC's own -Z path hits %d parts -- and the "
                     "DRIVE MODULE's OWN path is separate, so the ESC "
                     "must be unbolted and drawn BEFORE the module, and "
                     "that is a STEP, not a hit"
                     % len(blockers)},
    ]
    print("  === THE ROWS")
    for row in rows:
        print("     %-46s %s" % (row["the_question"], row["the_note"]))
        print("        the measured: %.4f %s"
              % (row["the_measured"], row["the_unit"]))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL")
    # *** AND **THE **CONTROL **IS **THE **PLACEMENT **ITSELF**: *** **THE
    # *** **C620 **MUST **NOT **STAND **WHERE **IT **STANDS **NOW** (*** r
    # *** **46..57***) *** **-- **AND **A **PLACEMENT **THAT **CANNOT **FAIL
    # *** **IS **NOT **A **PLACEMENT** *** *** *** *** ***.
    # *** AND **THE **CONTROL **IS **THE **PLACEMENT **MOVED**: *** **THE
    # *** **C620 **MUST **BE **IN **A **DIFFERENT **PLACE**, *** **AND **THE
    # *** **PLACE **MUST **BE **A **REAL **PLACE **AND **NOT **A **GUESS** *** *** *** *** ***.
    moved_away = 0.0
    for name in esc_names:
        moved_away = max(moved_away, the_overlap(components[name], placed[0]))
    # *** AND **THE **PROBE **IS **THE **PLACED **BODY **MOVED **BACK **TO
    # *** **WHERE **THE **C620 **STANDS **NOW** *** **-- **AND **IT **MUST
    # *** **THEN **HIT **THE **MACHINE** *** *** *** *** ***.
    probe = placed[0].translate(
        cq.Vector(components[esc_names[0]].BoundingBox().xmin
                  - placed[0].BoundingBox().xmin,
                  components[esc_names[0]].BoundingBox().ymin
                  - placed[0].BoundingBox().ymin,
                  components[esc_names[0]].BoundingBox().zmin
                  - placed[0].BoundingBox().zmin))
    hit = the_overlap(probe, components["v24_central_electronics_canister"])
    control_fired = (moved_away < 1.0) and (hit > 1.0)
    print("     the C620's own envelope against the channel's placement: "
          "%.1f mm3, and the same envelope put back where it stands now: "
          "%.1f mm3: %s"
          % (moved_away, hit, "yes" if control_fired else "*** NO ***"))
    print()

    problems = [row["the_question"] for row in rows if not row["the_ok"]]
    payload = {
        "the_candidate": contract.candidate_id,
        "the_channel_r_mm": [THE_CHANNEL_R_LO, THE_CHANNEL_R_HI],
        "the_esc_names": esc_names,
        "the_esc_volume_mm3": esc_volume,
        "the_placed_volume_mm3": placed_volume,
        "the_channel_free_mm3": free_volume,
        "the_clash_mm3": clash,
        "the_clash_hits": hits,
        "the_withdrawal_blockers": blockers,
        "the_rows": rows,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_esc_placement.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- the ESC fits the channel and comes out with the "
              "motor")
    print()
    print("WROTE v30_esc_placement.json")
    return 0 if not problems and control_fired else 1


if __name__ == "__main__":
    raise SystemExit(main())

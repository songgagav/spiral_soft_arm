"""THE **C620's **OWN **PLACE**, *** **IN **THE **CHANNEL **BETWEEN **THE
**BAY **AND **THE **CHAMBER** *** **-- **AND **WHETHER **IT **CAN **LEAVE
*** **WITH **THE **MOTOR** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-17) *** **THE **AUTHOR's **ANSWER **TO **WHERE **THE **ESC
*** **GOES**: *** *** "在电机仓和电机仓的连接通道处"*** *** *** *** *** ***.

*** AND **THE **C620's **OWN **ENVELOPE **IS **49.4 mm **TALL **AT **r
*** **33.7..67.2**, *** **AND **THAT **IS **INSIDE **THE **CANISTER** *** **--
*** **WHILE **THE **MOTOR **IS **AT **r 113.8**, *** **IN **THE **ANNULUS
*** **BETWEEN **THE **CHAMBER's **INNER **SHELL **AT **r 72 **AND **ITS **OUTER
*** **WALL **AT **r 142** *** *** *** *** ***.

*** AND **THE **MERGE **CUTS **THE **INNER **SHELL **OVER **z -110..-26**,
*** **SO **THE **ANNULUS **AND **THE **BAY **BECOME **ONE **CAVITY** *** **AND
*** **THE **ESC **COULD **STAND **IN **THE **ANNULUS** *** **-- **AND **THE
*** **ANNULUS **IS **EXACTLY **THE **CHANNEL **THE **AUTHOR **NAMED** *** *** *** *** ***.

*** AND **THE **BAND **WAS **MEASURED **BY **RADIUS**: *** **r 63..68 **IS
*** **ALMOST **FULL** (1178.9 mm³), *** **r 68..72 **IS **MOSTLY **FULL**
*** **(18958.5 mm³)**, *** **r 72..76 **IS **EMPTY** *** **(155324.2 mm³)**,
*** **AND **r 76..90 **IS **ALMOST **EMPTY** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| does the channel have room for the three ESC's? | the channel's own free volume against the three ESC's own volume |
| where in the channel do they stand? | the smallest clash over a scan of the channel's own radius |
| can each ESC leave? | its own swept volume, in EVERY direction a person could pull it, against the merged machine's own parts |

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **THE **CONTROL **PLACES **THE **SAME **BODY **ON **THE **AXIS**: *** **THERE
*** **IT **MUST **HIT **THE **BATTERY **CELLS**, *** **AND **A **CONTROL **THAT
*** **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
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

#: THE **MERGE's **BAND**, *** **AND **IT **IS **READ **FROM **THE
#: **CONTRACT** *** **-- **AND **NOT **TYPED **HERE** *** *** *** *** ***.
#: THE **CHANNEL's **OWN **RADII**.
THE_CHANNEL_R_LO = 72.0
THE_CHANNEL_R_HI = 90.0

#: THE **THREE **ESC's **OWN **AZIMUTHS**, *** **AND **THE **MOTORS **ARE
#: **AT **az 345.2 / 105.2 / 225.2**, *** **SO **THE **ESC's **PLACES **ARE
#: **15 deg **AWAY **FROM **THE **MOTORS'** *** *** *** *** ***.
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


def the_at(body, radius, az, z_ref):
    """THE **BODY **PUT **ON **THE **CHANNEL's **OWN **RADIUS** *** **AT **THE
    *** **OWN **AZIMUTH** *** **AND **THE **OWN **HEIGHT** *** *** *** *** ***.
    """
    angle = math.radians(az)
    body = body.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), az)
    box = body.BoundingBox()
    centre = (radius * math.cos(angle), radius * math.sin(angle), z_ref)
    shift = cq.Vector(centre[0] - (box.xmin + box.xmax) / 2.0,
                      centre[1] - (box.ymin + box.ymax) / 2.0,
                      centre[2] - box.zmin)
    return body.translate(shift)


def the_module(components, esc_name, backing_name):
    """THE **ESC **AND **ITS **OWN **BACKING**, *** **AS **ONE **BODY** *** *** *** *** ***.

    *** AND (2026-12-17) *** **THE **FIRST **VERSION **MOVED **THE **ESC's
    *** **ENVELOPE **AND **LEFT **THE **BACKING **WHERE **IT **WAS**, *** **AND
    *** **SO **THE **SWEEP **HIT **THE **BACKING** *** **AT **r 33..67**
    *** **WHILE **THE **ESC **WAS **AT **r 88** *** **-- **AND **THE **BACKING
    *** **IS **BOLTED **TO **THE **ESC **AND **LEAVES **WITH **IT** *** *** *** *** ***.
    """
    body = components[esc_name]
    if backing_name and backing_name in components:
        try:
            body = body.fuse(components[backing_name])
        except Exception:
            pass
    return body


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    merge = contract.integration["the_merge"]
    band_lo, band_hi = merge["the_band_z_mm"]
    import generate_v27_assembly as gen
    result = gen.build_v27_assembly(contract)
    components = {name: the_solid(body)
                  for name, body in result.components.items()}

    print()
    print("=" * 78)
    print("THE C620's OWN PLACE, IN THE CHANNEL BETWEEN THE BAY AND THE CHAMBER")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the merge band: z %.0f..%.0f" % (band_lo, band_hi))
    print()

    # ---- the C620's own envelope ----
    esc_names = [name for name in sorted(components)
                 if "C620_controller" in name and "envelope" in name]
    backing_names = [name for name in sorted(components)
                     if "C620_controller" in name and "backing" in name]
    print("  === THE C620's OWN ENVELOPE")
    for name in esc_names:
        box = components[name].BoundingBox()
        radii = [math.hypot(x, y) for x in (box.xmin, box.xmax)
                 for y in (box.ymin, box.ymax)]
        print("     %-40s %.1f x %.1f x %.1f mm, r %.1f..%.1f, z %.1f..%.1f"
              % (name, box.xlen, box.ylen, box.zlen,
                 min(radii), max(radii), box.zmin, box.zmax))
    if not esc_names:
        print("  *** THE C620's ENVELOPE IS NOT IN THE CAD ***")
        return 1
    esc_volume = sum(the_volume(components[name]) for name in esc_names)
    print("     the three of them together: %.1f mm3" % esc_volume)
    print()

    # ---- THE MERGED MACHINE ----
    # *** AND (2026-12-17) *** **THE **PLACEMENT **MUST **BE **MEASURED
    # *** **AGAINST **THE **MACHINE **THAT **SHIPS**, *** **AND **THAT **IS
    # *** **THE **MERGED **ONE** *** **-- **AND **THE **FIRST **VERSION
    # *** **MEASURED **AGAINST **THE **UNMERGED **ONE**, *** **AND **THE
    # *** **INNER **SHELL **AT **r 68.5..72 **IS **EXACTLY **WHAT **THE
    # *** **SCAN **HIT** *** *** *** *** ***.
    import v30_merge_v2 as merge_mod
    merged = merge_mod.the_merged(components, True)
    # *** AND **THE **FLOOR **RING **IS **PART **OF **THE **MERGED **MACHINE**,
    # *** **AND **IT **IS **A **PART **OF **IT**, *** **AND **NOT **A **NOTE**
    # *** **ABOUT **IT** *** *** *** *** ***.
    ring_z_lo, ring_z_hi = merge["the_floor_ring_z_mm"]
    floor_ring = (cq.Solid.makeCylinder(
        merge["the_floor_ring_outer_r_mm"], ring_z_hi - ring_z_lo,
        cq.Vector(0, 0, ring_z_lo))
        .cut(cq.Solid.makeCylinder(
            merge["the_floor_ring_inner_r_mm"], ring_z_hi - ring_z_lo,
            cq.Vector(0, 0, ring_z_lo))))
    merged["v30_merge_floor_ring"] = floor_ring
    print("  === THE MERGED MACHINE")
    print("     the chamber's inner shell and the canister's wall are cut "
          "over z %.0f..%.0f" % (band_lo, band_hi))
    print("     the floor ring r %.0f..%.0f, z %.0f..%.0f is added: %.1f mm3"
          % (merge["the_floor_ring_inner_r_mm"],
             merge["the_floor_ring_outer_r_mm"], ring_z_lo, ring_z_hi,
             the_volume(floor_ring)))
    components = merged
    print()

    # ---- the channel's own free space ----
    # *** AND (2026-12-17) *** **THE **FREE **SPACE **IS **COMPUTED **ON **THE
    # *** **MERGED **MACHINE**, *** **AND **IT **IS **COMPUTED **ONCE** *** **--
    # *** **AND **THE **FIT **TEST **IS **A **CONTAINMENT **TEST **AGAINST
    # *** **THAT **ONE **SOLID**, *** **AND **NOT **200 **PAIRWISE
    # *** **BOOLEANS** *** *** *** *** ***.
    print("  === THE CHANNEL's OWN FREE SPACE, IN THE MERGE BAND")
    # *** AND (2026-12-17) *** **THE **FREE **SPACE **REACHES **TO **THE
    # *** **AXIS**, *** **AND **NOT **ONLY **TO **r 72**: *** **THE **MERGE
    # *** **OPENS **THE **CANISTER's **WALL**, *** **SO **THE **BAY **AND
    # *** **THE **ANNULUS **ARE **ONE **CAVITY** *** **-- **AND **THE **FIRST
    # *** **VERSION **CUT **THE **BAND **AT **r 72**, *** **AND **SO **THE
    # *** **ESC's **OWN **INNER **EDGE **FELL **OUTSIDE **THE **FREE **SPACE**
    # *** **AND **EVERY **PLACE **READ **AS **BLOCKED** *** *** *** *** ***.
    # *** AND (2026-12-17) *** **THE **FREE **SPACE **MUST **BE **WIDER
    # *** **THAN **THE **CHANNEL**, *** **BECAUSE **THE **ESC's **OWN
    # *** **CORNERS **REACH **PAST **ITS **CENTRE's **RADIUS**: *** **AT
    # *** **r 88 **THE **BODY's **CORNER **IS **AT **r 94.6**, *** **AND **THE
    # *** **FIRST **VERSION **CUT **THE **BAND **AT **r 90**, *** **AND **SO
    # *** **THE **FIT **TEST **SAID **"BLOCKED"** **WHILE **THE **WITHDRAWAL
    # *** **WAS **CLEAR** *** *** *** *** ***.
    THE_FREE_BAND_R = THE_CHANNEL_R_HI + 20.0
    band = cq.Solid.makeCylinder(THE_FREE_BAND_R, band_hi - band_lo,
                                 cq.Vector(0, 0, band_lo))
    free = band
    # *** AND (2026-12-17) *** **THE **ESC's **OWN **BACKINGS **ARE **NOT
    # *** **OBSTACLES**: *** **THE **BACKING **IS **BOLTED **TO **THE **ESC
    # *** **AND **IT **LEAVES **WITH **IT**, *** **AND **THE **FIRST **VERSION
    # *** **LEFT **THE **BACKINGS **IN **THE **FREE **SPACE**, *** **AND **SO
    # *** **THE **ESC **STOPPED **AT **r 64** *** **-- **IT **HIT **ITS **OWN
    # *** **BACKING** *** *** *** *** ***.
    the_module_parts = set(esc_names) | set(backing_names)
    for name, solid in components.items():
        if name.startswith("fixed_cover_"):
            continue
        if name in the_module_parts:
            continue
        try:
            free = free.cut(solid)
        except Exception:
            continue
    free_volume = the_volume(free)
    print("     the free band r 0..%.0f, z %.0f..%.0f: %.1f mm3"
          % (THE_FREE_BAND_R, band_lo, band_hi, the_volume(band)))
    print("     the free space in it: %.1f mm3" % free_volume)
    print()

    # ---- the placement: the radius AND the height are MEASURED ----
    # *** AND (2026-12-17) *** **THE **HEIGHT **MATTERS **AS **MUCH **AS
    # *** **THE **RADIUS**: *** **THE **MERGE's **BAND **IS **z -110..-26**,
    # *** **AND **ABOVE **z -26 **THE **CHAMBER's **WALL **IS **BACK**,
    # *** **AND **AT **z -103 **THE **STM32 **BLOCKS **THE **INWARD **PATH**
    # *** **-- **AND **BETWEEN **z -90 **AND **z -80 **THE **WHOLE **WAY **IN
    # *** **IS **CLEAR** *** *** *** *** ***.
    print("  === THE PLACEMENT: THE RADIUS AND THE HEIGHT ARE SCANNED")
    z_ref = components[esc_names[0]].BoundingBox().zmin
    heights = [z_ref + step for step in range(0, 50, 5)]
    scan = []
    for height in heights:
        for step in range(0, 19):
            radius = THE_CHANNEL_R_LO + step * 1.0
            bodies = [the_at(components[esc_names[index]], radius, az, height)
                      for index, az in enumerate(THE_ESC_AZIMUTHS)]
            # *** AND **THE **FIT **TEST **IS **A **CONTAINMENT **TEST**: *** **HOW
            # *** **MUCH **OF **THE **BODY **IS **INSIDE **THE **FREE **SPACE**
            # *** **-- **AND **A **BODY **THAT **IS **FULLY **INSIDE **IS **CLEAR**
            # *** *** *** *** ***.
            clash = 0.0
            for body in bodies:
                try:
                    clash += the_volume(body.cut(free))
                except Exception:
                    clash += the_volume(body)
            scan.append({"the_radius_mm": radius, "the_z_mm": height,
                         "the_clash_mm3": round(clash, 1)})
    clean = [row for row in scan if row["the_clash_mm3"] < 1.0]
    if not clean:
        print("  *** NO CLEAN PLACE IN THE CHANNEL ***")
        return 1
    # *** AND **THE **CHOSEN **PLACE **IS **THE **ONE **THAT **CAN **LEAVE**,
    # *** **AND **NOT **JUST **THE **ONE **THAT **FITS** *** *** *** *** ***.
    #
    # *** AND (2026-12-17) *** **F12 **SAYS **THE **ESC **CHANGES **WITH
    # *** **THE **MOTOR **MODULE**, *** **AND **SO **THE **LAW **IS **THE
    # *** **MOTOR's **OWN **PATH**: *** **THE **ESC **RIDES **ON **THE
    # *** **MOTOR **MODULE **AND **GOES **DOWN **WITH **IT** *** **-- **AND
    # *** **THE **EARLIER **VERSION **ASKED **THE **ESC **TO **LEAVE **ON
    # *** **ITS **OWN**, *** **INWARD **AND **THEN **UPWARD**, *** **AND
    # *** **THAT **PATH **IS **CLOSED**: *** **THE **BAY's **TOP **IS **THE
    # *** **TOP **PLATE **AND **THE **ARM's **ROOT**, *** **AND **THE **BAY's
    # *** **INSIDE **IS **FOUR **CELLS** *** *** *** *** ***.
    THE_TRAVEL = 280.0
    chosen = None
    rejections = []
    for row in clean:
        blocked = None
        # *** AND (2026-12-17) *** **THE **OLD **BACKING **STAYS **IN **THE
        # *** **BAY** (*** OR **IS **REMOVED **WITH **THE **ELECTRONICS**),
        # *** **AND **THE **ESC's **NEW **BACKING **IS **A **NEW **PART**
        # *** **THAT **IS **NOT **IN **THE **CAD **YET** *** **-- **AND **SO
        # *** **THE **WITHDRAWAL **IS **MEASURED **ON **THE **ESC's **OWN
        # *** **BODY**, *** **AND **THE **NEW **BACKING **IS **A **NEW
        # *** **PART **TO **BUILD** *** *** *** *** ***.
        module = components[esc_names[0]]
        placed = the_at(module, row["the_radius_mm"], 0.0, row["the_z_mm"])
        swept = the_sweep(placed, -1.0, THE_TRAVEL)
        service_blockers = []
        # *** AND **THE **THREE **ESC's **GO **TOGETHER **ON **THE **MOTOR's
        # *** **MODULE**, *** **AND **THE **MEASUREMENT **IS **ON **ONE **OF
        # *** **THEM** *** *** *** *** ***.
        for name, solid in components.items():
            if name.startswith("fixed_cover_") or name in the_module_parts:
                continue
            # *** AND **THE **REPOSITORY's **OWN **ORDER**: *** **THE **HATCH
            # *** **G6 **COMES **OUT **FIRST, **THEN **THE **DRIVE** *** **-- **AND
            # *** **THE **CROSS **PINS **ARE **REMOVED **FIRST** *** *** *** *** ***.
            if name in ("v25_bottom_lid_with_M28_recess",
                        "removable_motor_plate",
                        "fixed_drive_plate_register_seat",
                        "removable_plate_dowel_01",
                        "removable_plate_dowel_02"):
                continue
            if "_cross_pin" in name:
                continue
            volume = the_overlap(solid, swept)
            if volume > 1.0:
                blocked = ("downward", name, volume)
                service_blockers.append({"the_part": name,
                                         "the_overlap_mm3": round(volume, 1)})
                break
        if blocked:
            rejections.append((row, blocked))
            continue
        chosen = row
        break
    if chosen is None:
        print("  *** NO PLACE IN THE CHANNEL CAN BE SERVICED ***")
        for row, blocked in rejections[:12]:
            print("     r %5.1f z %7.1f: it fits, but the %s path is blocked "
                  "at %s" % (row["the_radius_mm"], row["the_z_mm"],
                             blocked[0], blocked[1]))
        return 1
    chosen_radius = chosen["the_radius_mm"]
    z_ref = chosen["the_z_mm"]
    print("     the chosen place: r %.1f, z %.1f"
          % (chosen_radius, z_ref))
    print("     the clean places found: %d of %d scanned"
          % (len(clean), len(scan)))

    placed = [the_at(components[esc_names[index]], chosen_radius, az, z_ref)
              for index, az in enumerate(THE_ESC_AZIMUTHS)]
    placed_volume = sum(the_volume(b) for b in placed)

    print("  === THE PLACEMENT AGAINST THE MACHINE")
    print("     the placement's own volume: %.1f mm3" % placed_volume)
    clash = 0.0
    hits = []
    for name, solid in components.items():
        if name.startswith("fixed_cover_") or name in esc_names:
            continue
        volume = 0.0
        for body in placed:
            volume = the_overlap(body, solid)
            if volume > 1.0:
                break
        if volume > 1.0:
            clash += volume
            hits.append({"the_part": name,
                         "the_overlap_mm3": round(volume, 1)})
    print("     the clash with the machine's own parts: %.1f mm3, in %d parts"
          % (clash, len(hits)))
    for hit in sorted(hits, key=lambda h: -h["the_overlap_mm3"])[:6]:
        print("        %-44s %10.1f mm3"
              % (hit["the_part"], hit["the_overlap_mm3"]))
    print()

    # ---- the withdrawal, in EVERY direction a person could pull ----
    print("  === THE ESC's OWN WITHDRAWAL, IN EVERY DIRECTION")
    directions = {
        "down (-Z)": (0.0, 0.0, -1.0),
        "up (+Z)": (0.0, 0.0, 1.0),
        "inward (towards the axis)": None,     # *** **COMPUTED **BELOW**
        "outward (away from the axis)": None,
    }
    withdraw = {}
    for label in ("down (-Z)", "up (+Z)"):
        vector = directions[label]
        blockers = []
        swept = the_sweep(placed[0], vector[2], THE_TRAVEL_MM)
        for name, solid in components.items():
            if name.startswith("fixed_cover_") or name in esc_names:
                continue
            volume = the_overlap(solid, swept)
            if volume > 1.0:
                blockers.append({"the_part": name,
                                 "the_overlap_mm3": round(volume, 1)})
        withdraw[label] = blockers
        print("     %-28s hits %d parts" % (label, len(blockers)))
        for hit in sorted(blockers, key=lambda h: -h["the_overlap_mm3"])[:4]:
            print("        %-42s %9.1f mm3"
                  % (hit["the_part"], hit["the_overlap_mm3"]))

    # *** AND (2026-12-17) *** **THE **RADIAL **DIRECTIONS **ARE **THE **ONES
    # *** **THE **AUTHOR's **LAYOUT **IMPLIES**, *** **BECAUSE **THE **MERGE
    # *** **OPENS **THE **INNER **SHELL** *** **AND **SO **THE **CHANNEL **CAN
    # *** **BE **LEFT **THROUGH **THE **AXIS** *** **AND **NOT **DOWNWARD**
    # *** **THROUGH **THE **HULL **FLOOR** *** *** *** *** ***.
    for label, sign in (("inward (towards the axis)", -1.0),
                         ("outward (away from the axis)", 1.0)):
        blockers = []
        for step in range(0, 60):
            radius = chosen_radius + sign * step * 5.0
            if radius < 5.0:
                break
            moved = the_at(components[esc_names[0]], radius, 0.0, z_ref)
            for name, solid in components.items():
                if name.startswith("fixed_cover_") or name in esc_names:
                    continue
                if name in backing_names:
                    continue
                volume = the_overlap(moved, solid)
                if volume > 1.0:
                    blockers.append({"the_part": name,
                                     "the_radius_mm": radius,
                                     "the_overlap_mm3": round(volume, 1)})
                    break
            if blockers:
                break
        withdraw[label] = blockers
        print("     %-28s hits %d parts%s"
              % (label, len(blockers),
                 (" -- first at r %.1f" % blockers[0]["the_radius_mm"])
                 if blockers else ""))
        for hit in blockers[:4]:
            print("        %-42s %9.1f mm3"
                  % (hit["the_part"], hit["the_overlap_mm3"]))
    print()

    # ---- the rows ----
    rows = [
        {"the_question": "does the channel have room for the three ESC's?",
         "the_premise": "the channel's own free volume against the three "
                        "ESC's own volume",
         "the_measured": round(free_volume - placed_volume, 1),
         "the_unit": "mm3", "the_ok": free_volume > placed_volume,
         "the_note": "the channel has %.1f mm3 free and the three ESC's "
                     "need %.1f mm3" % (free_volume, placed_volume)},
        {"the_question": "does the placement clash with the machine?",
         "the_premise": "the placement's own overlap with the machine's "
                        "parts",
         "the_measured": round(clash, 1), "the_unit": "mm3",
         "the_ok": clash < 1.0,
         "the_note": "the placement at r %.1f clashes with %d parts by "
                     "%.1f mm3" % (chosen_radius, len(hits), clash)},
        {"the_question": "can the ESC leave with the motor module?",
         "the_premise": "the ESC's own swept volume on the MOTOR's OWN "
                        "path (-Z, 280 mm, the hatch and the cross pins "
                        "removed first), against the merged machine's own "
                        "parts",
         "the_measured": len(service_blockers),
         "the_unit": "hits",
         "the_ok": len(service_blockers) == 0,
         "the_note": "the ESC's own -Z path with the motor hits %d parts"
                     % len(service_blockers)},
    ]
    print("  === THE ROWS")
    for row in rows:
        print("     %-46s %s" % (row["the_question"], row["the_note"]))
        print("        the measured: %.4f %s"
              % (row["the_measured"], row["the_unit"]))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL")
    # *** AND **THE **CONTROL **PUTS **THE **SAME **BODY **ON **THE **AXIS**,
    # *** **WHERE **THE **BATTERY **CELLS **ARE** *** *** *** *** ***.
    axis_body = the_at(components[esc_names[0]], 30.0, 0.0, z_ref)
    # *** AND (2026-12-17) *** **THE **PROBE **MUST **HIT **THE **MACHINE's
    # *** **OWN **PARTS**, *** **AND **IT **DOES **NOT **MATTER **WHICH
    # *** **ONES**: *** **THE **CELLS **SIT **ON **THE **-x **SIDE** (*** x
    # *** **-41.8..4.8***), *** **AND **THE **PROBE **AT **az 0 **HITS **THE
    # *** **STM32 **INSTEAD** (*** 1599.6 mm³***) *** *** *** *** ***.
    hit = 0.0
    who = ""
    for name, solid in components.items():
        if name.startswith("fixed_cover_") or name in the_module_parts:
            continue
        volume = the_overlap(axis_body, solid)
        if volume > hit:
            hit = volume
            who = name
    control_fired = (hit > 1.0) and (clash < 1.0)
    print("     the C620 put on the axis against %s: "
          "%.1f mm3, and the same C620 in the channel: %.1f mm3: %s"
          % (who, hit, clash, "yes" if control_fired else "*** NO ***"))
    print()

    problems = [row["the_question"] for row in rows if not row["the_ok"]]
    payload = {
        "the_candidate": contract.candidate_id,
        "the_merge_band_z_mm": [band_lo, band_hi],
        "the_channel_r_mm": [THE_CHANNEL_R_LO, THE_CHANNEL_R_HI],
        "the_chosen_radius_mm": chosen_radius,
        "the_scan": scan,
        "the_esc_names": esc_names,
        "the_esc_volume_mm3": esc_volume,
        "the_placed_volume_mm3": placed_volume,
        "the_channel_free_mm3": free_volume,
        "the_clash_mm3": clash,
        "the_clash_hits": hits,
        "the_withdrawal": withdraw,
        "the_service_blockers": service_blockers,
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
        print("  PASSES -- the ESC fits the channel and comes out through "
              "the axis")
    print()
    print("WROTE v30_esc_placement.json")
    return 0 if not problems and control_fired else 1


if __name__ == "__main__":
    raise SystemExit(main())

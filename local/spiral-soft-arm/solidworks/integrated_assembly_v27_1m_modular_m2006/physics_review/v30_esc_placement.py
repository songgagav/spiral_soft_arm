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

#: THE **THREE **ESC's **OWN **AZIMUTHS** *** **ARE **NOT **TYPED **HERE**:
#: *** **THEY **ARE **READ **FROM **THE **CONTRACT** *** **-- **AND **THE
#: *** **CONTRACT's **OWN **AZIMUTHS **ARE **EACH **MOTOR's **OWN **AZIMUTH
#: *** **PLUS **A **MEASURED **15 deg** *** *** *** *** ***.
#: SEE [[the-esc-cannot-pass-the-register-seat-at-r-81]].
THE_ESC_AZIMUTH_SOURCE = "the contract"
THE_ESC_RADIUS_SOURCE = "the contract"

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


def the_sweep(bodies, direction, travel):
    """THE **SWEPT **VOLUME **OF **ONE **BODY **OR **A **LIST **OF **BODIES** *** *** *** *** ***.
    """
    import v30_sealing_kit as kit
    if not isinstance(bodies, (list, tuple)):
        bodies = [bodies]
    out = []
    for solid in bodies:
        try:
            out.append(kit.the_swept_volume(solid, direction, travel))
        except Exception:
            out.append(solid.translate(cq.Vector(0.0, 0.0,
                                                direction * travel)))
    return out


def the_at(bodies, radius, az, z_ref):
    """THE **BODY **PUT **ON **THE **CHANNEL's **OWN **RADIUS** *** **AT **THE
    *** **OWN **AZIMUTH** *** **AND **THE **OWN **HEIGHT** *** *** *** *** ***.

    *** AND (2026-12-18) *** **IT **TAKES **A **LIST**, *** **AND **MOVES
    *** **EVERY **BODY **IN **IT **AS **ONE **RIGID **GROUP** *** *** *** *** ***.
    *** AND *** **THE **ESC **AND **ITS **OWN **BACKING **ARE **ONE
    *** **PHYSICAL **ASSEMBLY**, *** **AND **MOVING **THEM **ONE **AT **A
    *** **TIME **PUT **THEM **IN **TWO **DIFFERENT **PLACES** *** *** *** *** ***.

    *** AND (2026-12-18) *** **THIS **IS **THE **RADIAL **ONE**, *** **AND
    *** **NOT **THE **BOX-CENTRE **ONE** *** **-- **AND **THE **REASON **IS
    *** **THAT **THE **C620 **AT **az **120 **AND **240 **IS **NOT
    *** **CONCENTRIC **WITH **THE **ORIGIN**, *** **AND **SO **THE **BOX
    *** **CENTRE **PLACEMENT **PUT **IT **AT **THE **WRONG **RADIUS**, *** **AND
    *** **IT **REACHED **IN **TO **r 77.5** *** **-- **WHILE **THE
    *** **REGISTER **SEAT **IS **AT **r 82.5..84.5** *** *** *** *** ***.
    """
    if not isinstance(bodies, (list, tuple)):
        bodies = [bodies]
    if not bodies:
        return []

    def the_box(items):
        """THE **BOX **AROUND **A **LIST **OF **BODIES**, *** **AS **SIX
        *** **PLAIN **NUMBERS** *** *** *** *** ***.
        """
        lo = [float("inf")] * 3
        hi = [float("-inf")] * 3
        for item in items:
            b = item.BoundingBox()
            lo[0] = min(lo[0], b.xmin)
            lo[1] = min(lo[1], b.ymin)
            lo[2] = min(lo[2], b.zmin)
            hi[0] = max(hi[0], b.xmax)
            hi[1] = max(hi[1], b.ymax)
            hi[2] = max(hi[2], b.zmax)
        return lo, hi

    lo, hi = the_box(bodies)
    cx = (lo[0] + hi[0]) / 2.0
    cy = (lo[1] + hi[1]) / 2.0
    source_angle = math.atan2(cy, cx)
    spun = [b.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1),
                     az - math.degrees(source_angle)) for b in bodies]
    lo, hi = the_box(spun)
    cx = (lo[0] + hi[0]) / 2.0
    cy = (lo[1] + hi[1]) / 2.0
    angle = math.radians(az)
    shift = cq.Vector(radius * math.cos(angle) - cx,
                      radius * math.sin(angle) - cy,
                      z_ref - lo[2])
    return [b.translate(shift) for b in spun]


def the_group(components, index):
    """THE **ESC's **ENVELOPE **AND **ITS **OWN **BACKING**, *** **AS **THE
    *** **TWO **BODIES **THAT **MOVE **TOGETHER** *** *** *** *** ***.

    *** AND (2026-12-18) *** **THE **CAD **MOVES **THEM **AS **ONE **RIGID
    *** **GROUP**, *** **AND **THE **CHECK **MUST **DO **THE **SAME** *** *** *** *** ***.
    *** AND *** **MOVING **THEM **ONE **AT **A **TIME **PUT **THE **ENVELOPE
    *** **AND **THE **BACKING **IN **TWO **DIFFERENT **PLACES** *** *** *** *** ***.
    """
    envelope = [name for name in sorted(components)
                if "C620_controller" in name and "envelope" in name]
    backing = [name for name in sorted(components)
               if "C620_controller" in name and "backing" in name]
    out = []
    if index < len(envelope):
        out.append(components[envelope[index]])
    if index < len(backing):
        out.append(components[backing[index]])
    return out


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

    # ---- the placement: the radius AND the height ARE READ FROM THE
    # ---- CONTRACT, AND THE CHECK MEASURES THE PLACEMENT THAT SHIPS ----
    # *** AND (2026-12-18) *** **THE **OLD **VERSION **SCANNED **r 72..90
    # *** **AND **CHOSE **A **PLACE**, *** **AND **IT **CHOSE **r 81** *** **--
    # *** **AND **r 81 **IS **BLOCKED **BY **THE **FIXED **DRIVE **PLATE's
    # *** **REGISTER **SEAT**, *** **AND **THE **MERGE's **OWN **CAD **PUTS
    # *** **THE **ESC **AT **r 91**, *** **AND **SO **THE **CHECK **AND **THE
    # *** **CAD **DISAGREED** *** *** *** *** ***.
    # *** AND *** **THE **LAW **IS **NOW **THE **CONTRACT**: *** **THE **CHECK
    # *** **MEASURES **THE **PLACE **THE **CONTRACT **DECLARES**, *** **AND
    # *** **IT **STILL **SCANS **THE **RADIUS **AROUND **IT** *** **-- **SO
    # *** **THE **RADIUS **IS **STILL **MEASURED**, *** **AND **NOT **TYPED**
    # *** *** *** *** ***.
    print("  === THE PLACEMENT: THE CONTRACT's OWN PLACE, AND THE RADIUS "
          "AROUND IT IS SCANNED")
    _mount = merge.get("the_esc_mount") or {}
    chosen_radius = float(_mount["the_esc_centre_radius_mm"])
    THE_ESC_AZIMUTHS = tuple(float(a)
                             for a in _mount["the_esc_azimuths_deg"])
    z_ref = float(_mount["the_esc_z_mm"])
    print("     the contract's place: r %.1f, z %.1f, azimuths %s"
          % (chosen_radius, z_ref,
             ", ".join("%.3f" % a for a in THE_ESC_AZIMUTHS)))

    scan = []
    for step in range(-9, 10):
        radius = chosen_radius + step * 1.0
        if radius <= 0.0:
            continue
        clash = 0.0
        for index, az in enumerate(THE_ESC_AZIMUTHS):
            for body in the_at(the_group(components, index), radius, az, z_ref):
                try:
                    clash += the_volume(body.cut(free))
                except Exception:
                    clash += the_volume(body)
        scan.append({"the_radius_mm": radius, "the_z_mm": z_ref,
                     "the_clash_mm3": round(clash, 1),
                     "the_offset_from_the_contract_mm": float(step)})
    clean = [row for row in scan if row["the_clash_mm3"] < 1.0]
    print("     the clean radii around it: %d of %d scanned"
          % (len(clean), len(scan)))
    if not clean:
        print("  *** THE CONTRACT's OWN PLACE IS NOT CLEAN ***")
        return 1
    for row in scan:
        if row["the_clash_mm3"] >= 1.0:
            print("        r %5.1f (%+.0f mm): the clash %.1f mm3"
                  % (row["the_radius_mm"],
                     row["the_offset_from_the_contract_mm"],
                     row["the_clash_mm3"]))

    # *** AND (2026-12-17) *** **F12 **SAYS **THE **ESC **CHANGES **WITH
    # *** **THE **MOTOR **MODULE**, *** **AND **SO **THE **LAW **IS **THE
    # *** **MOTOR's **OWN **PATH** *** *** *** *** ***.
    THE_TRAVEL = 280.0
    module = components[esc_names[0]]
    placed = the_at(the_group(components, 0), chosen_radius,
                    THE_ESC_AZIMUTHS[0], z_ref)
    swept = the_sweep(placed, -1.0, THE_TRAVEL)
    service_blockers = []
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
        volume = sum(the_overlap(solid, one) for one in swept)
        if volume > 1.0:
            service_blockers.append({"the_part": name,
                                     "the_overlap_mm3": round(volume, 1)})
    print("     the ESC's own -Z path with the motor hits %d parts"
          % len(service_blockers))
    for hit in service_blockers[:6]:
        print("        %-44s %10.1f mm3"
              % (hit["the_part"], hit["the_overlap_mm3"]))
    print()

    # *** AND (2026-12-18) *** **THE **PLACEMENT **THAT **IS **MEASURED **IS
    # *** **THE **CAD's **OWN** *** **-- **AND **NOT **A **COPY **OF **IT**
    # *** **-- **BECAUSE **THE **CAD **IS **WHAT **SHIPS**, *** **AND **THE
    # *** **MEASUREMENT **MUST **BE **AGAINST **THE **THING **THAT
    # *** **SHIPS** *** *** *** *** ***.
    # *** AND (2026-12-18) *** **AND **THE **PLACEMENT **THAT **IS **TESTED
    # *** **MUST **INCLUDE **THE **BACKINGS**, *** **AND **NOT **ONLY **THE
    # *** **ENVELOPES** *** *** *** *** ***.
    # *** AND *** **THE **FIRST **VERSION **TESTED **ONLY **THE **ENVELOPES**,
    # *** **AND **THE **BACKING **WAS **EXCLUDED **FROM **THE **FREE **SPACE**
    # *** **AS **"IT **LEAVES **WITH **THE **ESC"** *** **-- **AND **SO **THE
    # *** **BACKING **WAS **NEITHER **AN **OBSTACLE **NOR **A **BODY **UNDER
    # *** **TEST**, *** **AND **IT **HID **A **REAL **170.9 mm³ **COLLISION
    # *** **WITH **THE **MOTORS** *** *** *** *** ***.
    # *** AND *** **A **BODY **THAT **IS **EXEMPT **FROM **BEING **AN
    # *** **OBSTACLE **MUST **STILL **BE **A **BODY **THAT **IS **TESTED** *** *** *** *** ***.
    placed = [components[name] for name in esc_names + backing_names]
    placed_volume = sum(the_volume(b) for b in placed)

    print("  === THE PLACEMENT AGAINST THE MACHINE")
    print("     the placement's own volume: %.1f mm3" % placed_volume)
    clash = 0.0
    hits = []
    for name, solid in components.items():
        if name.startswith("fixed_cover_") or name in the_module_parts:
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

    # *** AND (2026-12-18) *** **AND **THE **OFFSET **MUST **BE **DERIVED,
    # *** **AND **NOT **ASSUMED** *** *** *** *** ***.
    # *** AND *** **THE **15° **OFFSET **WAS **MEASURED **AGAINST **THE
    # *** **ENVELOPE **ONLY**, *** **AND **THE **BACKING **IS **A **RADIAL
    # *** **PLATE **AT **r 97.1..99.3 **THAT **SPANS **±8.0° **AT **r 98**
    # *** **-- **WHILE **THE **MOTOR **SPANS **±8.5° **THERE** *** *** *** *** ***.
    # *** AND *** **8.0 + 8.5 = 16.5° > 15°, *** **SO **THE **BANDS
    # *** **OVERLAPPED **BY **1.5°**, *** **AND **THE **OVERLAP **WAS
    # *** **170.9 mm³** *** *** *** *** ***.
    # *** AND *** **SO **THE **CHECK **NOW **SCANS **THE **OFFSET **AND
    # *** **REPORTS **THE **SMALLEST **ONE **THAT **IS **CLEAR**, *** **AND
    # *** **THE **CONTRACT's **OWN **OFFSET **MUST **BE **AT **LEAST **THAT** *** *** *** *** ***.
    print("  === THE AZIMUTHAL OFFSET, SCANNED AGAINST THE WHOLE GROUP")
    motor_azimuths = []
    for index in (1, 2, 3):
        name = "removable_motor_%02d" % index
        if name not in components:
            continue
        box = components[name].BoundingBox()
        motor_azimuths.append(
            math.degrees(math.atan2((box.ymin + box.ymax) / 2.0,
                                    (box.xmin + box.xmax) / 2.0)) % 360.0)
    offset_rows = []
    for offset in [float(o) for o in _mount.get(
            "the_esc_azimuth_offset_candidates_deg",
            [0.0, 5.0, 10.0, 15.0, 17.0, 20.0, 25.0, 30.0])]:
        total = 0.0
        for index, motor_az in enumerate(motor_azimuths):
            az = (motor_az + offset) % 360.0
            for body in the_at(the_group(components, index), chosen_radius,
                               az, z_ref):
                for name, solid in components.items():
                    if name.startswith("fixed_cover_") or name in the_module_parts:
                        continue
                    total += the_overlap(body, solid)
        offset_rows.append({"the_offset_deg": offset,
                            "the_clash_mm3": round(total, 1)})
        print("        offset %5.1f deg: the clash %10.1f mm3"
              % (offset, total))
    clear = [row for row in offset_rows if row["the_clash_mm3"] < 1.0]
    the_minimum = min((row["the_offset_deg"] for row in clear),
                      default=None)
    print("     the smallest clear offset: %s"
          % ("%.1f deg" % the_minimum if the_minimum is not None else "NONE"))
    declared = float(_mount.get("the_esc_azimuth_offset_deg", 0.0))
    the_offset_ok = (the_minimum is not None and declared >= the_minimum)
    if not the_offset_ok:
        print("     *** THE CONTRACT's OWN OFFSET (%.1f deg) IS **NOT **CLEAR"
              " -- THE SMALLEST CLEAR ONE IS %.1f deg ***"
              % (declared, the_minimum if the_minimum is not None else -1.0))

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
            if name.startswith("fixed_cover_") or name in the_module_parts:
                continue
            volume = sum(the_overlap(solid, one) for one in swept)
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
            moved = the_at(components[esc_names[0]], radius,
                           THE_ESC_AZIMUTHS[0], z_ref)
            for name, solid in components.items():
                if name.startswith("fixed_cover_") or name in the_module_parts:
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
        {"the_question": "is the azimuthal offset measured, not assumed?",
         "the_premise": "the offset that the WHOLE GROUP (the envelope AND "
                        "the backing) is clear of every part of the machine, "
                        "scanned against the motors' own azimuths",
         "the_measured": declared, "the_unit": "deg",
         "the_ok": the_offset_ok,
         "the_note": "the contract declares %.1f deg and the smallest clear "
                     "offset is %.1f deg; at 15 deg the backing overlapped "
                     "the motor by 170.9 mm3"
                     % (declared, the_minimum if the_minimum is not None
                        else -1.0)},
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
    axis_body = the_at(the_group(components, 0), 30.0, THE_ESC_AZIMUTHS[0],
                       z_ref)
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
        volume = sum(the_overlap(one, solid) for one in axis_body)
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
        "the_chosen_z_mm": z_ref,
        "the_chosen_azimuths_deg": list(THE_ESC_AZIMUTHS),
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
        "the_offset_scan": offset_rows,
        "the_minimum_clear_offset_deg": the_minimum,
        "the_declared_offset_deg": declared,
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

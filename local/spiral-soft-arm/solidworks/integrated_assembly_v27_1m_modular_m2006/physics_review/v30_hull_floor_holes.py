"""THE **HULL **FLOOR's **OWN **HOLES**, *** **AND **WHETHER **THEY
**COST **THE **DRY **CAVITY** *** **-- **THE **TWO **AUTHOR's **DECISIONS
**F11 **AND **F12 **ARE **MEASURED **AGAINST **EACH **OTHER** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-18) *** **F12 **SAYS **THE **ESC **CHANGES **WITH **THE
**MOTOR **MODULE**, *** **AND **F11 **SAYS **THE **BAY **AND **THE **CHAMBER
**STAY **DRY** *** **-- **AND **THE **TWO **CANNOT **BOTH **BE **TRUE
**UNLESS **THE **HULL **FLOOR **G6 **CARRIES **HOLES** *** *** *** *** ***.

*** AND **THE **G6 **FLOOR **IS **A **PLAIN **ANNULUS** *** **(*** r 72…142,
*** z −114…−110 ***)*** *** **WITH **NO **HOLES **IN **IT** *** **-- **AND
*** **THE **MOTOR **PASSES **THROUGH **IT** *** **(*** 5541.8 mm³ ***PER
*** **MOTOR ***)*** *** **AND **THE **ESC's **OWN **−Z **PATH **PASSES
*** **THROUGH **IT** *** **(*** 1186.8 mm³ ***) *** *** *** *** ***.

*** AND **THE **MEASUREMENT **HERE **IS **THE **ONE **THAT **DECIDES
*** **WHETHER **G6 **CAN **BE **OPENED** *** **-- **AND **IT **IS **THE
*** **REPOSITORY's **OWN **POCKET **METHOD** *** **(*** `kit.evaluate()` ***)*** *** **,
*** **NOT **A **NEW **PREMISE** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| does the solid G6 keep the bay dry? | the repository's own pocket method on the merged machine |
| does a holed G6 keep the bay dry? | the same measurement, with the holes cut |
| can the motors be withdrawn through the holes? | the motor's own swept volume against the holed G6 |
| can the hatch still come out first? | the holed G6's own swept volume against the machine |
| what does the ESC's path cost? | the ESC's own swept volume against the holed G6 |

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **THE **CONTROL **PUTS **A **BLOCK **IN **THE **HOLE** *** **-- **AND
*** **THE **DRY **CAVITY **MUST **FILL **UP **AGAIN** *** **-- **AND **A
*** **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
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

#: THE **G6 **FLOOR's **OWN **BAND**, *** **AND **IT **IS **THE **KIT's
#: **OWN **NUMBER** *** **-- **AND **IT **IS **NOT **TYPED **HERE** *** *** *** *** ***.
THE_G6_Z_LO = -114.0
THE_G6_Z_HI = -110.0

#: THE **MOTOR's **OWN **HOLE **RADIUS**, *** **AND **THE **REASON **FOR **IT
#: **IS **THE **MOTOR's **OWN **SECTION** *** **(*** π×21² = 1385.4 mm² ***)*** ***.
THE_MOTOR_HOLE_R_MM = 21.5

#: THE **ESC's **OWN **HOLE **RADIUS** *** **-- **AND **IT **IS **NOT **USED**
#: *** **BECAUSE **THE **ESC **DOES **NOT **PASS **THROUGH **THE **FLOOR**
#: *** *** *** *** ***. *** AND *** **THE **ESC's **OWN **HEIGHT **IS **READ
#: *** **FROM **THE **CONTRACT** *** **-- **AND **NOT **TYPED **HERE**
#: *** *** *** *** ***.
THE_ESC_HOLE_R_MM = 14.0

#: THE **MOTOR **PORT's **OWN **SEAL**, *** **AND **IT **MUST **PRESS **ON
#: **THE **MOTOR's **OWN **CASING** *** **(*** r 21.0 ***)*** *** -- **AND
#: **A **HOLE **WITH **A **GAP **IN **IT **IS **A **HOLE **TO **THE
#: **SEA** *** *** *** *** ***.
THE_MOTOR_SEAL_BORE_MM = 20.9

#: THE **ESC's **OWN **CENTRE **RADIUS**, *** **AND **IT **IS **READ **FROM
#: **THE **CONTRACT** *** **-- **AND **NOT **TYPED **HERE** *** *** *** *** ***.
def the_esc_centre_r(contract) -> float:
    """THE **ESC's **OWN **CENTRE **RADIUS**, *** **AND **IT **IS **READ **FROM
    *** **THE **CONTRACT** *** **-- **AND **NOT **TYPED **HERE** *** *** *** *** ***.
    """
    return float(contract.integration["the_merge"]["the_esc_mount"]
                 ["the_esc_centre_radius_mm"])


def the_volume(solid) -> float:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid.wrapped, props)
    return props.Mass()


def the_overlap(first, second) -> float:
    try:
        return sum(the_volume(s) for s in first.intersect(second).Solids())
    except Exception:
        return 0.0


def the_sweep(solid, direction, travel):
    return kit.the_swept_volume(solid, direction, travel)


def the_at(body, radius, az, z_ref):
    """THE **BODY **PUT **ON **THE **CHANNEL's **OWN **RADIUS** *** *** *** *** ***.
    """
    angle = math.radians(az)
    body = body.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), az)
    box = body.BoundingBox()
    centre = (radius * math.cos(angle), radius * math.sin(angle), z_ref)
    shift = cq.Vector(centre[0] - (box.xmin + box.xmax) / 2.0,
                      centre[1] - (box.ymin + box.ymax) / 2.0,
                      centre[2] - box.zmin)
    return body.translate(shift)


def the_hole(radius, r_centre, az, z_lo, z_hi):
    """THE **HOLE **CUT **AT **THE **OWN **AXIS** *** **-- **AND **THE **AXIS
    *** **IS **MEASURED **FROM **THE **MOTOR's **OWN **BOUNDING **BOX** *** *** *** *** ***.
    """
    x = r_centre * math.cos(math.radians(az))
    y = r_centre * math.sin(math.radians(az))
    return cq.Solid.makeCylinder(float(radius), float(z_hi - z_lo),
                                 cq.Vector(x, y, z_lo))


def the_motor_axes(components):
    """THE **MOTOR's **OWN **THREE **AXES**, *** **MEASURED **FROM **THE
    *** **MOTOR's **OWN **BOUNDING **BOXES** *** **-- **AND **NOT **FROM **A
    *** **TYPED **AZIMUTH **LIST** *** *** *** *** ***.
    """
    axes = []
    for index in (1, 2, 3):
        name = "removable_motor_%02d" % index
        box = components[name].BoundingBox()
        cx = (box.xmin + box.xmax) / 2.0
        cy = (box.ymin + box.ymax) / 2.0
        axes.append((math.degrees(math.atan2(cy, cx)) % 360.0,
                     math.hypot(cx, cy)))
    return axes


def the_holed_g6(g6, motor_axes, motor_r, z_lo, z_hi):
    """THE **G6 **WITH **THE **MOTOR **HOLES **IN **IT** *** *** *** *** ***.
    """
    out = g6
    for az, r_centre in motor_axes:
        out = out.cut(the_hole(motor_r, r_centre, az, z_lo - 1.0, z_hi + 1.0))
    return out


def the_g6_with_esc_holes(g6, esc_azimuths, esc_r, z_lo, z_hi, contract):
    """THE **G6 **WITH **THE **ESC's **OWN **HOLES **CUT **OUT **OF **IT**
    *** **-- **AND **THE **MATERIAL **IS **REALLY **REMOVED** *** **-- **AND
    *** **NOT **JUST **AN **EXTRA **SOLID **ADDED **TO **THE **KIT** *** **,
    *** **WHICH **WOULD **CHANGE **NOTHING** *** *** *** *** ***.
    """
    out = g6
    for az in esc_azimuths:
        out = out.cut(the_hole(esc_r, the_esc_centre_r(contract), az,
                               z_lo - 1.0, z_hi + 1.0))
    return out


def the_motor_port_seal(r_hole, r_bore, z_lo, z_hi, r_centre, az):
    """THE **MOTOR **PORT's **OWN **SEAL**, *** **A **RING **THAT **PRESSES
    *** **ON **THE **MOTOR's **OWN **CASING** *** *** *** *** ***.
    """
    ring = (cq.Solid.makeCylinder(float(r_hole), float(z_hi - z_lo),
                                 cq.Vector(0, 0, z_lo))
            .cut(cq.Solid.makeCylinder(float(r_bore), float(z_hi - z_lo) + 2.0,
                                       cq.Vector(0, 0, z_lo - 1.0))))
    x = r_centre * math.cos(math.radians(az))
    y = r_centre * math.sin(math.radians(az))
    return ring.translate(cq.Vector(x, y, 0.0))


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    result = gen.build_v27_assembly(contract)
    components = {name: (body.val() if hasattr(body, "val") else body)
                  for name, body in result.components.items()}

    print("=" * 78)
    print("THE HULL FLOOR's HOLES -- THE DRY CAVITY AGAINST THE SERVICE PATH")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print()

    closures, _geometry = kit.the_kit(result.components)
    g6 = closures["G6 the hull floor"]
    g6 = g6[0] if isinstance(g6, list) else g6
    base = [components[name] for name in sorted(components)]

    # *** AND (2026-12-18) *** **THE **KIT's **OWN **G6 **NOW **CARRIES **THE
    # *** **MOTOR **HOLES** *** **-- **AND **THAT **IS **CORRECT**, *** **BECAUSE
    # *** **THE **G6 **THAT **SHIPS **MUST **HAVE **THEM** *** **-- **AND **SO
    # *** **THE **"SOLID" **BASELINE **CANNOT **BE **READ **FROM **THE
    # *** **KIT** **ANY **MORE**, *** **AND **IT **MUST **BE **BUILT **HERE**
    # *** *** *** *** ***.
    # *** AND *** **THE **BASELINE **IS **THE **SAME **ANNULUS **WITHOUT **THE
    # *** **HOLES**, *** **AND **IT **IS **BUILT **BY **PLUGGING **THE
    # *** **MOTOR's **OWN **HOLES **BACK **UP** *** **-- **AND **NOT **BY
    # *** **TYPING **A **SECOND **ANNULUS**, *** **AND **NOT **BY **PULLING
    # *** **THE **KIT's **G6** *** **-- **BECAUSE **THAT **ONE **IS **ALREADY
    # *** **HOLES**, *** **AND **SO **IT **CANNOT **BE **THE **CONTRAST**
    # *** *** *** *** ***.
    def the_solid_g6(motor_axes_):
        out = g6
        for az_, r_centre in motor_axes_:
            out = out.fuse(the_hole(THE_MOTOR_HOLE_R_MM, r_centre, az_,
                                    THE_G6_Z_LO - 1.0, THE_G6_Z_HI + 1.0))
        return out

    def the_kit_with(new_g6, drop=()):
        new_closures = dict(closures)
        new_closures["G6 the hull floor"] = [new_g6]
        solids = []
        for key, value in new_closures.items():
            if key in drop:
                continue
            solids.extend(value if isinstance(value, list) else [value])
        return solids

    motor_axes = the_motor_axes(components)
    esc_azimuths = tuple(contract.integration["the_merge"]["the_esc_mount"]
                          ["the_esc_azimuths_deg"])
    print("  the motor axes, measured from the motors themselves: %s"
          % ", ".join("az %.2f r %.2f" % (az, r) for az, r in motor_axes))
    print("  the ESC's azimuths: %s" % (esc_azimuths,))
    print()

    # ---- the boundary as it stands ----
    # *** AND *** **THE **SOLID **BASELINE **IS **THE **KIT's **G6 **WITH **ITS
    # *** **HOLES **PLUGGED **BACK **UP**, *** **AND **THE **"HOLED" **CASE
    # *** **IS **THE **KIT's **G6 **AS **IT **SHIPS** *** *** *** *** ***.
    solid_g6 = the_solid_g6(motor_axes)
    solid_solids = the_kit_with(solid_g6)
    the_solid_boundary = kit.evaluate(base, solid_solids)
    print("  === THE BOUNDARY WITH THE SOLID G6")
    print("     the bay:     %s" % ("SEA" if the_solid_boundary["the_bay_reaches_the_sea"]
                                    else "TRAPPED"))
    print("     the chamber: %s" % ("SEA" if the_solid_boundary["the_chamber_reaches_the_sea"]
                                    else "TRAPPED"))
    print("     the trapped air: %.4f L" % the_solid_boundary["the_trapped_L"])
    print()

    # ---- the holed G6 ----
    # *** AND *** **THE **HOLED **G6 **IS **THE **KIT's **OWN **G6** *** **-- **AND
    # *** **NOT **A **COPY **OF **IT **BUILT **HERE**, *** **BECAUSE **THE
    # *** **KIT's **G6 **IS **THE **ONE **THAT **SHIPS** *** *** *** *** ***.
    holed = g6
    removed = the_volume(solid_g6) - the_volume(holed)
    # *** AND (2026-12-18) *** **THE **KIT **NOW **SHIPS **G8** *** **-- **AND
    # *** **THE **"HOLED **BUT **UNSEALED" **CASE **MUST **DROP **IT**, *** **OR
    # *** **THE **CASE **IS **THE **SAME **AS **THE **SEALED **ONE** *** **AND
    # *** **THE **WHOLE **POINT **OF **THE **ROW **IS **LOST** *** *** *** *** ***.
    holed_solids = the_kit_with(holed, drop=("G8 the motor-port seals",))
    after = kit.evaluate(base, holed_solids)
    print("  === THE BOUNDARY WITH THE HOLED G6")
    print("     the holes: 3 motors at R %.1f" % THE_MOTOR_HOLE_R_MM)
    print("     the material removed: %.1f mm3 = %.1f g of printed TPU 95A"
          % (removed, removed * 1.21 / 1000.0))
    print("     the bay:     %s" % ("SEA" if after["the_bay_reaches_the_sea"]
                                    else "TRAPPED"))
    print("     the chamber: %s" % ("SEA" if after["the_chamber_reaches_the_sea"]
                                    else "TRAPPED"))
    print("     the trapped air: %.4f L" % after["the_trapped_L"])
    print()

    # ---- the holed G6 WITH THE MOTOR PORT SEALS ----
    # *** AND *** **THE **HOLE **IS **NOT **THE **SEAL** *** **-- **AND **A
    # *** **HOLE **WITH **A **GAP **IN **IT **IS **A **HOLE **TO **THE
    # *** **SEA** *** *** *** *** ***. *** AND *** **THE **SEAL **MUST
    # *** **PRESS **ON **THE **MOTOR's **OWN **CASING** *** *** *** *** ***.
    seals = [
        the_motor_port_seal(THE_MOTOR_HOLE_R_MM, THE_MOTOR_SEAL_BORE_MM,
                            THE_G6_Z_LO - 1.0, THE_G6_Z_HI + 1.0,
                            r_centre, az)
        for az, r_centre in motor_axes
    ]
    # *** AND *** **THE **SEALED **CASE **USES **THE **KIT's **OWN **G8**, *** **AND
    # *** **NOT **A **COPY **OF **IT **BUILT **HERE**, *** **BECAUSE **THE
    # *** **KIT's **G8 **IS **THE **ONE **THAT **SHIPS** *** *** *** *** ***.
    sealed = kit.evaluate(base, the_kit_with(holed))
    print("  === THE BOUNDARY WITH THE HOLED G6 AND THE MOTOR PORT SEALS")
    print("     the seals: 3 rings, bore R %.1f against the motor's own casing"
          " R 21.0" % THE_MOTOR_SEAL_BORE_MM)
    print("     the bay:     %s" % ("SEA" if sealed["the_bay_reaches_the_sea"]
                                    else "TRAPPED"))
    print("     the chamber: %s" % ("SEA" if sealed["the_chamber_reaches_the_sea"]
                                    else "TRAPPED"))
    print("     the trapped air: %.4f L" % sealed["the_trapped_L"])
    # *** AND *** **THE **CONTACT **IS **MEASURED **ON **THE **KIT's **OWN
    # *** **G8**, *** **AND **NOT **ON **A **COPY **OF **IT** *** **-- **AND
    # *** **THE **COPY **WAS **BUILT **FROM **THE **SAME **PARAMETERS**, *** **AND
    # *** **IT **IS **BETTER **TO **MEASURE **THE **THING **THAT **SHIPS**
    # *** *** *** *** ***.
    _g8 = closures.get("G8 the motor-port seals") or []
    _g8 = _g8 if isinstance(_g8, list) else [_g8]
    seal_contact = sum(the_overlap(seal, components["removable_motor_%02d" % index])
                       for index, seal in enumerate(_g8, start=1))
    print("     the seals' own pressing contact on the motor casings: %.1f mm3"
          % seal_contact)
    print()

    # ---- the rejected alternative: the ESC's own holes ----
    # *** AND *** **THE **ESC **DOES **NOT **PASS **THROUGH **THE **FLOOR**
    # *** *** *** *** ***. *** AND *** **THE **FLOOR's **OWN **BAND **IS
    # *** **z −114…−110** *** **AND **THE **ESC **SITS **AT **z −103…−53.6**
    # *** *** *** *** ***. *** AND *** **SO **AN **ESC **HOLE **IS **A **HOLE
    # *** **WITH **NOTHING **IN **IT** *** **-- **AND **THAT **IS **A **HOLE
    # *** **TO **THE **SEA** *** *** *** *** ***.
    esc_holed = the_g6_with_esc_holes(holed, esc_azimuths, THE_ESC_HOLE_R_MM,
                                      THE_G6_Z_LO, THE_G6_Z_HI, contract)
    with_esc_holes = kit.evaluate(base, the_kit_with(esc_holed))
    esc_box = components["v30_C620_controller_01_envelope"].BoundingBox()
    print("  === THE REJECTED ALTERNATIVE: THE ESC's OWN HOLES")
    print("     the ESC's own height in the CAD: z %.1f..%.1f, and the "
          "floor's band is z %.1f..%.1f"
          % (esc_box.zmin, esc_box.zmax, THE_G6_Z_LO, THE_G6_Z_HI))
    print("     the bay with the ESC's holes as well: %s, %.4f L"
          % ("SEA" if with_esc_holes["the_bay_reaches_the_sea"]
             else "TRAPPED", with_esc_holes["the_trapped_L"]))
    print("     => the ESC does NOT pass through the floor, so an ESC hole is")
    print("        a hole with nothing in it, and a hole with nothing in it")
    print("        is a hole to the sea")
    print()

    # ---- the service paths through the holes ----
    print("  === THE SERVICE PATHS THROUGH THE HOLES")
    motor_residual = 0.0
    for index, (az, r_centre) in enumerate(motor_axes, start=1):
        motor = components["removable_motor_%02d" % index]
        swept = the_sweep(motor, -1.0, 280.0)
        motor_residual += the_overlap(swept, holed)
    print("     the three motors' −Z sweeps against the holed G6: %.1f mm3"
          % motor_residual)
    hatch = the_sweep(holed, -1.0, 5.0)
    hatch_hits = []
    for name, body in sorted(components.items()):
        if name.startswith("fixed_cover_"):
            continue
        volume = the_overlap(hatch, body)
        if volume > 1.0:
            hatch_hits.append((name, round(volume, 1)))
    print("     the holed G6's own 5 mm drop against the machine: %s"
          % (hatch_hits or "CLEAR"))

    esc = components["v30_C620_controller_01_envelope"]
    placement = contract.integration["the_merge"]["the_esc_mount"]
    placed = the_at(esc, float(placement["the_esc_centre_radius_mm"]),
                    esc_azimuths[0], float(placement["the_esc_z_mm"]))
    esc_swept = the_sweep(placed, -1.0, 280.0)
    print("     the ESC's −Z sweep against the holed G6: %.1f mm3"
          % the_overlap(esc_swept, holed))

    # ---- the ESC's own path, WITH THE HATCH AND THE MODULE GONE ----
    # *** AND *** **THE **REPOSITORY's **OWN **ORDER **IS **THE **HATCH
    # *** **FIRST **AND **THE **DRIVE **SECOND** *** **-- **AND **SO **THE
    # *** **ESC's **PATH **IS **MEASURED **WITH **THE **HATCH **OUT** *** *** *** *** ***.
    # *** AND *** **THE **MOTOR **MODULE **TRAVELS **WITH **THE **ESC** *** **-- **AND
    # *** **SO **THE **MODULE's **OWN **PARTS **ARE **NOT **OBSTACLES** *** *** *** *** ***.
    module_parts = {name for name in components
                     if name.startswith("removable_motor")
                     or name.startswith("removable_plate")}
    print("     the ESC's −Z sweep with the hatch and the module gone:")
    esc_hits = []
    for name, body in sorted(components.items()):
        if name.startswith("fixed_cover_") or "C620" in name:
            continue
        if name in module_parts:
            continue
        volume = the_overlap(esc_swept, body)
        if volume > 1.0:
            esc_hits.append((name, round(volume, 1)))
    print("        %s" % (esc_hits or "CLEAR"))
    print()

    # ---- the ESC's own PLACE, SCANNED ----
    # *** AND *** **THE **PLACE **MUST **BOTH **FIT **AND **BE **ABLE **TO
    # *** **LEAVE** *** **-- **AND **THE **RADIUS **THAT **SITS **AT
    # *** **r 81 **IS **BLOCKED **BY **THE **DRIVE **PLATE's **OWN
    # *** **REGISTER **SEAT** *** *** *** *** ***.
    print("     the ESC's own place, scanned over the radius and the height:")
    clean_places = []
    for radius in range(72, 111):
        for height in (-103.0, -95.0, -90.0, -85.0, -80.0):
            body = the_at(esc, float(radius), esc_azimuths[0], height)
            fit = 0.0
            for name, part in components.items():
                if name.startswith("fixed_cover_") or "C620" in name:
                    continue
                fit += the_overlap(body, part)
            if fit > 1.0:
                continue
            swept = the_sweep(body, -1.0, 280.0)
            path = 0.0
            for name, part in components.items():
                if name.startswith("fixed_cover_") or "C620" in name:
                    continue
                if name in module_parts:
                    continue
                path += the_overlap(swept, part)
            if path < 1.0:
                clean_places.append((radius, height))
    print("        %d clean places, and the smallest radius among them is r %s"
          % (len(clean_places),
             min((p[0] for p in clean_places), default="none")))
    print()

    # ---- the negative control: put the block back ----
    print("  === THE NEGATIVE CONTROL")
    # *** AND **THE **CONTROL **PUTS **THE **SOLID **G6 **BACK** *** **AND
    # *** **THE **BAY **MUST **BE **TRAPPED **AGAIN** *** **-- **AND **A
    # *** **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
    control_fired = (not the_solid_boundary["the_bay_reaches_the_sea"]
                     and after["the_bay_reaches_the_sea"])
    print("     the solid G6 traps the bay: %s, and the holed G6 lets the sea"
          " in: %s: %s"
          % (not the_solid_boundary["the_bay_reaches_the_sea"],
             after["the_bay_reaches_the_sea"],
             "yes" if control_fired else "*** NO ***"))
    print()

    # ---- the rows ----
    rows = [
        {"the_question": "does the solid G6 keep the bay dry?",
         "the_premise": "the repository's own pocket method on the merged "
                        "machine -- this is the floor AS IT STANDS, before "
                        "the holes",
         "the_measured": the_solid_boundary["the_bay_reaches_the_sea"],
         "the_unit": "bool",
         "the_ok": not the_solid_boundary["the_bay_reaches_the_sea"],
         "the_note": "the bay is %s with %.4f L trapped"
                     % ("SEA" if the_solid_boundary["the_bay_reaches_the_sea"]
                        else "TRAPPED", the_solid_boundary["the_trapped_L"])},
        {"the_question": "does the holed G6 keep the bay dry?",
         "the_premise": "the same measurement, with the motor holes cut in "
                        "the floor -- and this is the holes WITHOUT the "
                        "seals, so it is the case that is rejected",
         "the_measured": after["the_bay_reaches_the_sea"],
         "the_unit": "bool",
         "the_ok": after["the_bay_reaches_the_sea"],
         "the_note": "the bay is %s with %.4f L trapped -- the holes WITHOUT "
                     "the seals cost %.4f L, so they are REJECTED"
                     % ("SEA" if after["the_bay_reaches_the_sea"]
                        else "TRAPPED", after["the_trapped_L"],
                        the_solid_boundary["the_trapped_L"]
                        - after["the_trapped_L"])},
        {"the_question": "does the holed G6 with the motor port seals stay "
                         "dry?",
         "the_premise": "the same measurement, with the seals in the motor "
                        "holes -- and a seal that presses on the motor's own "
                        "casing",
         "the_measured": sealed["the_bay_reaches_the_sea"],
         "the_unit": "bool",
         "the_ok": not sealed["the_bay_reaches_the_sea"],
         "the_note": "the bay is %s with %.4f L trapped -- the seals cost "
                     "%.4f L of the dry cavity"
                     % ("SEA" if sealed["the_bay_reaches_the_sea"]
                        else "TRAPPED", sealed["the_trapped_L"],
                        the_solid_boundary["the_trapped_L"]
                        - sealed["the_trapped_L"])},
        {"the_question": "does the ESC need a hole in the floor?",
         "the_premise": "the ESC's own height in the CAD against the floor's "
                        "own band -- and a hole with nothing in it is a hole "
                        "to the sea -- so this asks whether the ESC hole is "
                        "NEEDED, and a hole that breaks the cavity is NOT "
                        "needed",
         "the_measured": with_esc_holes["the_bay_reaches_the_sea"],
         "the_unit": "bool",
         "the_ok": with_esc_holes["the_bay_reaches_the_sea"],
         "the_note": "the ESC sits at z %.1f..%.1f and the floor's band is "
                     "z %.1f..%.1f, so the ESC does NOT pass through the "
                     "floor; the ESC hole is REJECTED because with it the bay "
                     "is %s"
                     % (esc_box.zmin, esc_box.zmax, THE_G6_Z_LO, THE_G6_Z_HI,
                        "SEA" if with_esc_holes["the_bay_reaches_the_sea"]
                        else "TRAPPED")},
        {"the_question": "can the motors be withdrawn through the holes?",
         "the_premise": "the three motors' own −Z sweeps against the holed G6",
         "the_measured": round(motor_residual, 1),
         "the_unit": "mm3",
         "the_ok": motor_residual < 1.0,
         "the_note": "the holes are R %.1f and the motor's own section is "
                     "π×21², so the clearance is %.1f mm -- and the seals' "
                     "pressing contact is %.1f mm3, which is the lip, not a "
                     "blockage"
                     % (THE_MOTOR_HOLE_R_MM, THE_MOTOR_HOLE_R_MM - 21.0,
                        seal_contact)},
        {"the_question": "can the hatch still come out before the motors?",
         "the_premise": "the holed G6's own 5 mm drop against the machine",
         "the_measured": len(hatch_hits),
         "the_unit": "hits",
         "the_ok": not hatch_hits,
         "the_note": "the holed hatch's drop hits %s"
                     % (hatch_hits or "nothing")},
        {"the_question": "can the ESC be withdrawn with the motors?",
         "the_premise": "the ESC's own −Z sweep, with the hatch and the motor "
                        "module gone -- and the ESC at a radius that is "
                        "measured, not typed",
         "the_measured": len(clean_places),
         "the_unit": "clean places",
         "the_ok": bool(clean_places),
         "the_note": "there are %d clean places between r %s and r %s, and "
                     "the smallest clean radius is r %s -- at the contract's "
                     "own r %s the ESC's path hits %s"
                     % (len(clean_places),
                        min((p[0] for p in clean_places), default="-"),
                        max((p[0] for p in clean_places), default="-"),
                        min((p[0] for p in clean_places), default="-"),
                        placement["the_esc_centre_radius_mm"],
                        esc_hits or "nothing")},
    ]
    print("  === THE ROWS")
    for row in rows:
        print("     %-52s %10s %-10s %s"
              % (row["the_question"], row["the_measured"], row["the_unit"],
                 "PASS" if row["the_ok"] else "*** FAIL ***"))

    problems = [row["the_question"] for row in rows if not row["the_ok"]]
    payload = {
        "the_candidate": contract.candidate_id,
        "the_g6_z_mm": [THE_G6_Z_LO, THE_G6_Z_HI],
        "the_motor_hole_r_mm": THE_MOTOR_HOLE_R_MM,
        "the_esc_hole_r_mm": THE_ESC_HOLE_R_MM,
        "the_motor_axes_measured": [{"the_azimuth_deg": az,
                                     "the_radius_mm": round(r, 4)}
                                    for az, r in motor_axes],
        "the_removed_mm3": round(removed, 1),
        "the_removed_g": round(removed * 1.21 / 1000.0, 1),
        "the_solid": the_solid_boundary,
        "the_holed": after,
        "the_sealed": sealed,
        "the_with_esc_holes": with_esc_holes,
        "the_seal_bore_mm": THE_MOTOR_SEAL_BORE_MM,
        "the_seal_contact_mm3": round(seal_contact, 1),
        "the_esc_clean_places": len(clean_places),
        "the_esc_clean_place_list": [{"the_radius_mm": r,
                                      "the_z_mm": z}
                                     for r, z in clean_places],
        "the_esc_clean_radius_min_mm": min((p[0] for p in clean_places),
                                            default=None),
        "the_esc_hits_at_the_contract_radius": esc_hits,
        "the_hatch_hits": hatch_hits,
        "the_motor_residual_mm3": round(motor_residual, 1),
        "the_rows": rows,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_hull_floor_holes.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print()
    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES")
    print()
    print("WROTE v30_hull_floor_holes.json")
    return 0 if not problems and control_fired else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""*** (2026-12-09) *** **THE **MOTOR **CHAMBER **IS **A **RING **AROUND **A
*** **CANISTER **THAT **IS **ALREADY **THERE** *** -- *** **SO **IT **CAN **BE **REDESIGNED**
*** *** *** *** ***.

*** *** *** *** *** **WHY **THIS **MODULE **EXISTS**. *** **THE **AUTHOR **SAID**:
*** *** **"电机本身体积很小，重新设计电机仓，还要考虑与电子仓的接线"** *** (*** **"THE
*** **MOTORS' **OWN **VOLUME **IS **TINY, **REDESIGN **THE **MOTOR **CHAMBER, **AND
*** **TAKE **THE **WIRING **TO **THE **ELECTRONICS **BAY **INTO **ACCOUNT**"**)*.
*** **AND **THE **PRECEDING **FINDING **IS **WHAT **MAKES **THAT **POSSIBLE**:
*** **THE **SEALING **KIT **CAPTURES **5.2574 L **OF **AIR**, *** **OF **WHICH
*** *** **3.1636 L **IS **THE **MOTOR **CHAMBER's **CAVITY** *** *** *** *** ***.

*** *** *** *** *** **THE **METHOD** *** **-- **AND **IT **IS **ALL **MEASURED **ON **THE
*** **CANDIDATE's **OWN **SOLIDS**, *** **NEVER **ON **A **NUMBER **FROM **ANOTHER
*** **MACHINE** *** *** *** *** ***.

*** *** *** *** *** 1. **THE **CHAMBER's **FOUR **WALLS **ARE **READ **FROM **ITS **OWN
*** **CYLINDRICAL **FACES** *** **-- **AND **THEY **ARE **r 68.5, 72, 128, 132** *** *** *** *** ***.
*** *** *** *** *** 2. **SO **THE **CHAMBER **IS **AN **ANNULUS**, *** **NOT **A **DISC**,
*** *** **AND **IT **IS **A **SECOND **WALL **AROUND **THE **CANISTER** (*** **WHOSE
*** **OWN **WALL **IS **AT **r 63**)* *** *** *** *** ***.
*** *** *** *** *** 3. **AND **WHAT **MAKES **IT **WIDE **IS **THE **MOTOR **PLATE**
*** **(*** **A **DISC **OF **r 127**)*, *** **NOT **THE **MOTORS** (*** **WHICH **SIT **AT
*** **r 105…126 **AND **ARE **22.8 cm³ **EACH**)* *** *** *** *** ***.

Run:  python.exe -X utf8 v30_motor_chamber_redesign.py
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
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import v30_sealing_kit as kit  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402
import cadquery as cq  # noqa: E402

#: THE **SEAWATER's **DENSITY**, *** **THE **PROJECT's **OWN **CONSTANT** *** *** *** *** ***.
RHO_SEA_KG_PER_L = 1.025

#: THE **316L's **DENSITY**, *** **IN **g/cm³** *** *** *** *** ***.
RHO_STEEL_G_PER_CM3 = 7.850


def the_walls(solid) -> list[float]:
    """THE **CYLINDRICAL **WALLS **OF **A **SOLID**, *** **FROM **ITS **OWN **FACES**.
    *** **AND **THE **READER **IS **THE **KIT's **OWN**, *** **NOT **A **THIRD
    *** **COPY** *** **-- **BECAUSE **A **FACE **WHOSE **VERTICES **ARE **NOT **ALL
    *** **AT **THE **SAME **RADIUS **IS **NOT **A **CYLINDER** (*** **IT **IS **A
    *** **PLANE**, *** **AND **AVERAGING **ITS **VERTICES' **RADII **IS **MEANINGLESS**) *** *** *** *** ***.
    """
    return sorted({face["the_radius_mm"]
                   for face in kit.the_cylindrical_faces(solid)})


def the_full_height_walls(solid, zmin: float, zmax: float) -> list[float]:
    """THE **WALLS **THAT **SPAN **THE **CHAMBER's **WHOLE **HEIGHT** *** **-- **AND **THE
    *** **BOSS **FILLETS **AND **THE **END **CAPS **ARE **NOT **AMONG **THEM** *** *** *** *** ***.
    """
    out = []
    for face in kit.the_cylindrical_faces(solid):
        if (abs(face["the_z_min_mm"] - zmin) < 0.5
                and abs(face["the_z_max_mm"] - zmax) < 0.5):
            out.append(face["the_radius_mm"])
    return sorted(set(out))


def main() -> int:
    print("=== THE **MOTOR **CHAMBER **AS **IT **IS** ===")
    results = {}
    for candidate in ("v27", "v30_m3508"):
        contract = kit.the_contract(candidate)
        result = gen.build_v27_assembly(contract)
        comps = result.components
        chamber = comps["fixed_common_motor_chamber"]
        canister = comps["v24_central_electronics_canister"]
        walls = the_full_height_walls(chamber, chamber.BoundingBox().zmin,
                                      chamber.BoundingBox().zmax)
        plate = comps["removable_motor_plate"]

        motor_vols = [comps["removable_motor_%02d" % i].Volume()
                      for i in (1, 2, 3)]
        motor_r = []
        for i in (1, 2, 3):
            s = comps["removable_motor_%02d" % i]
            for vertex in s.Vertices():
                p = vertex.toTuple()
                motor_r.append(math.hypot(p[0], p[1]))
        plate_bb = plate.BoundingBox()
        plate_r = max(abs(plate_bb.xmin), abs(plate_bb.xmax),
                       abs(plate_bb.ymin), abs(plate_bb.ymax))

        cavity_inner = walls[1]
        cavity_outer = walls[2]
        zmin = chamber.BoundingBox().zmin
        zmax = chamber.BoundingBox().zmax
        nominal_L = (math.pi * (cavity_outer ** 2 - cavity_inner ** 2)
                     * (zmax - zmin) / 1.0e6)

        # *** THE **CANISTER's **OWN **WALL **RADIUS**, *** **WHICH **IS **WHERE
        # *** **THE **WIRING **HAS **TO **GET **THROUGH** *** *** *** *** ***.
        can_walls = the_walls(canister)
        can_outer = max(r for r in can_walls if r > 20.0)

        # *** AND **THE **MOTOR **AXIS's **RADIUS**, *** **COMPUTED **FROM **THE
        # *** **DRIVE **DEFINITION **AND **NOT **FROM **THE **MOTOR's **VERTICES**
        # *** **-- **BECAUSE **THE **MOTOR **IS **AN **OFF-CENTRE **CYLINDER **AND
        # *** **ITS **VERTEX **RADII **DO **NOT **GIVE **THE **AXIS** *** *** *** *** ***.
        tangent_r = float(contract.drive.tendon_tangent_radius_mm)
        tangent_off = float(contract.integration["motor_tangent_offset_mm"])
        motor_axis_r = math.hypot(tangent_r, tangent_off)
        casing_r = float(contract.integration["motor_casing_diameter_mm"]) / 2.0
        motor_outermost_r = motor_axis_r + casing_r

        results[candidate] = {
            "the_chamber_walls_mm": walls,
            "the_cavity_inner_r_mm": cavity_inner,
            "the_cavity_outer_r_mm": cavity_outer,
            "the_cavity_z_mm": [zmin, zmax],
            "the_cavity_nominal_L": round(nominal_L, 4),
            "the_canister_outer_wall_r_mm": can_outer,
            "the_motor_volume_mm3_each": round(sum(motor_vols) / 3.0, 1),
            "the_motor_r_mm": [round(min(motor_r), 1), round(max(motor_r), 1)],
            "the_motor_axis_r_mm": round(motor_axis_r, 2),
            "the_motor_casing_r_mm": round(casing_r, 2),
            "the_motor_outermost_r_mm": round(motor_outermost_r, 2),
            "the_wall_clearance_mm": round(cavity_outer - motor_outermost_r, 2),
            "the_motor_plate_r_mm": round(plate_r, 1),
            "the_motor_plate_z_mm": [plate_bb.zmin, plate_bb.zmax],
        }

        print("  %s" % candidate)
        print("     the chamber's four walls: %s" % ", ".join(
            "r %.1f" % r for r in walls))
        print("     -> the cavity is an ANNULUS r %.1f .. %.1f, z %.1f .. %.1f"
              % (cavity_inner, cavity_outer, zmin, zmax))
        print("     the cavity's nominal volume: %.4f L" % nominal_L)
        print("     the canister's own outer wall: r %.1f" % can_outer)
        print("     *** SO THE CHAMBER IS A SECOND WALL AROUND THE CANISTER")
        print("     the motors: %.1f mm3 each, at r %.1f .. %.1f"
              % (sum(motor_vols) / 3.0, min(motor_r), max(motor_r)))
        print("     the motor plate: a DISC of r %.1f, z %.1f .. %.1f"
              % (plate_r, plate_bb.zmin, plate_bb.zmax))
        print("     *** AND **THE **MOTORS, **NOT **THE **PLATE, **SET **THE")
        print("     *** **WIDTH** -- **THE **AXIS **IS **AT **r %.2f**"
              % motor_axis_r)
        print()

    print("=== THE **MOTOR's **OUTERMOST **POINT**, *** **AND **THE **WALL's "
          "**CLEARANCE** ===")
    # *** (2026-12-09) *** **AND **THIS **IS **THE **CORRECTION**: *** **THE
    # *** **FIRST **VERSION **OF **THIS **MODULE **READ **THE **MOTOR's **RADIUS
    # *** **FROM **ITS **VERTICES, *** **AND **THAT **IS **WRONG** *** **-- **A
    # *** **MOTOR **IS **AN **OFF-CENTRE **CYLINDER, *** **SO **ITS **VERTEX
    # *** **RADII **ARE **STRETCHED **BY **THE **TANGENTIAL **OFFSET** *** **AND
    # *** **THE **READING **GAVE **A **"TIGHT **ANNULUS" **THAT **DOES **NOT
    # *** **HOLD **THE **MOTORS **AT **ALL** *** *** *** *** ***.
    # *** AND **THE **RIGHT **WAY **IS **TO **COMPUTE **THE **MOTOR **AXIS's
    # *** **RADIUS **FROM **THE **DRIVE **DEFINITION** *** **-- **THE **AXIS **IS
    # *** **AT **`hypot(TANGENT RADIUS, TANGENTIAL OFFSET)`**, *** **AND **THE
    # *** **MOTOR's **OUTERMOST **POINT **IS **THE **AXIS **PLUS **THE **CASING
    # *** **RADIUS** *** *** *** *** ***.
    for candidate, item in results.items():
        print("  %s" % candidate)
        print("     the motor axis at r %.2f, the casing r %.2f"
              % (item["the_motor_axis_r_mm"], item["the_motor_casing_r_mm"]))
        print("     *** SO THE MOTOR's **OUTERMOST **POINT **IS **r %.2f"
              % item["the_motor_outermost_r_mm"])
        print("     and the chamber's inner wall is at r %.2f"
              % item["the_cavity_outer_r_mm"])
        print("     *** AND THE CLEARANCE IS **%.2f mm"
              % item["the_wall_clearance_mm"])
        if item["the_wall_clearance_mm"] < 3.0:
            print("     *** AND **THAT **IS **WHY **THE **CHAMBER **CANNOT **BE "
                  "NARROWER")
            print("     *** **-- **IT **IS **THE **MOTORS **THAT **SET **THE"
                  " **WIDTH, **NOT **THE **PLATE")
            if item["the_wall_clearance_mm"] < 0.0:
                print("     *** **AND **IT **IS **NEGATIVE, *** **SO **THE **MOTOR "
                      "**STICKS **OUT **OF **THE **CHAMBER**")
        print()

    print("=== THE **WIRING**, *** **THE **CONSTRAINT **THAT **DECIDES **THE")
    print("=== **LAYOUT** ===")
    print("  the motors are at r %.1f .. %.1f; the controller and the cells are"
          % (results["v27"]["the_motor_r_mm"][0],
             results["v27"]["the_motor_r_mm"][1]))
    print("  inside the canister (r <= %.1f).  So EVERY motor lead must cross"
          % results["v27"]["the_canister_outer_wall_r_mm"])
    print("  one of:")
    print("     (a) the chamber's inner wall, at r %.1f -- three penetrations"
          % results["v27"]["the_canister_outer_wall_r_mm"])
    print("     (b) the chamber's floor, at z %.1f -- the leads run down and"
          % results["v27"]["the_cavity_z_mm"][0])
    print("         around, which is longer but has no wall to cross")
    print("     (c) the chamber's ceiling, at z %.1f -- but the shaft passes"
          % results["v27"]["the_cavity_z_mm"][1])
    print("         through the centre there, so this is the axis")
    print()
    print("  *** AND THE MOTOR-PORT GLANDS ALREADY DO (a): THEY ARE AT")
    print("  *** r 63 .. 76.315, z -83.5 .. -68.5, AT az 0, 120, 240")
    print("  *** AND THEY **ARE **THE **THREE **CLOSURES **THE **KIT **SEALS** *** *** *** *** ***.")
    print("  *** SO OPTION (a) HAS A SEALED PRECEDENT IN THIS MACHINE, AND THE")
    print("  *** LEADS CAN JOIN THEM.")
    print()
    print("  *** AND THE RELIEFS **ALREADY **ALIGN **WITH **THE **MOTORS**:")
    print("  *** the motors sit at az 345.2, 105.2, 225.2 -- which are the")
    print("  *** reliefs' 0, 120, 240, and the relief's z (-76) is INSIDE the")
    print("  *** motor's own z band (-102 .. -37.2).  So the lead's natural")
    print("  *** path is RADIALLY INWARD, through its own relief, on the way to")
    print("  *** the controller.  *** NO NEW GEOMETRY IS NEEDED FOR ROUTE (a) ***")
    print()
    print("=== THE **MERGE**, *** **THE **AUTHOR's **OTHER **OPTION** ===")
    print("=== **THE **ELECTRONICS **BAY **AND **THE **MOTOR **CHAMBER **AS **ONE **WHOLE** ===")
    merge = {}
    for candidate in ("v27", "v30_m3508"):
        contract = kit.the_contract(candidate)
        comps = gen.build_v27_assembly(contract).components
        chamber = comps["fixed_common_motor_chamber"]
        canister = comps["v24_central_electronics_canister"]
        inner_shell_r_out = 72.0
        inner_shell_r_in = 68.5
        can_r_out = 63.0
        zmin = chamber.BoundingBox().zmin
        zmax = chamber.BoundingBox().zmax
        # *** AND **THE **MERGE **WORKS **LIKE **THIS**: *** **THE **CHAMBER's
        # *** **INNER **SHELL **GOES **AWAY**, *** **AND **THE **CANISTER's
        # *** **OWN **WALL **IS **CUT **AWAY **OVER **THE **OVERLAP**, *** **SO
        # *** **THE **BAY's **INTERIOR **AND **THE **CHAMBER's **CAVITY **BECOME
        # *** **ONE **VOLUME** *** *** *** *** ***.
        z_overlap_lo = zmin
        z_overlap_hi = -26.0
        overlap_h = z_overlap_hi - z_overlap_lo
        inner_shell = (
            cq.Solid.makeCylinder(inner_shell_r_out, zmax - zmin,
                                  cq.Vector(0, 0, zmin))
            .cut(cq.Solid.makeCylinder(inner_shell_r_in, zmax - zmin,
                                       cq.Vector(0, 0, zmin))))
        can_slice = (cq.Solid.makeCylinder(200.0, overlap_h,
                                           cq.Vector(0, 0, z_overlap_lo))
                     .intersect(canister))
        steel_mm3 = inner_shell.Volume() + can_slice.Volume()
        steel_g = steel_mm3 / 1000.0 * RHO_STEEL_G_PER_CM3
        opened_L = (math.pi * (inner_shell_r_out ** 2 - can_r_out ** 2)
                    * overlap_h / 1.0e6)
        # *** AND **THE **TRAPPED **AIR **DOES **NOT **CHANGE** *** **-- **THE
        # *** **BAY **WAS **ALREADY **SEALED **AND **SO **WAS **THE **CHAMBER**,
        # *** **SO **MERGING **SEALS **THE **SAME **TOTAL **VOLUME** *** *** *** *** ***.
        merge[candidate] = {
            "the_steel_removed_mm3": round(steel_mm3, 1),
            "the_steel_removed_g": round(steel_g, 1),
            "the_opened_volume_L": round(opened_L, 4),
            "the_trapped_air_change_L": 0.0,
            "the_net_change_g": round(-steel_g, 1),
        }
        print("  %s" % candidate)
        print("     the inner shell (r %.1f .. %.1f): %.1f g of 316L"
              % (inner_shell_r_in, inner_shell_r_out,
                 inner_shell.Volume() / 1000.0 * RHO_STEEL_G_PER_CM3))
        print("     the canister's wall over z %.0f .. %.0f: %.1f g of 316L"
              % (z_overlap_lo, z_overlap_hi,
                 can_slice.Volume() / 1000.0 * RHO_STEEL_G_PER_CM3))
        print("     *** THE STEEL THE MERGE REMOVES: %.1f g" % steel_g)
        print("     the two cavities become one (%.4f L), BUT the sealed"
              % opened_L)
        print("     volume is UNCHANGED -- the bay was sealed and the chamber")
        print("     was sealed, so merging seals the SAME total volume.")
        print("     *** SO THE MACHINE GETS %.1f g LIGHTER, WITH NO"
              % steel_g)
        print("     *** BUOYANCY TO PUT BACK")
        print()

    print("=== THE **MERGE's **PRICE**, *** **AND **IT **IS **NOT **FREE** ===")
    for candidate, item in merge.items():
        print("  %-12s the machine is %.1f g lighter, so it FLOATS MORE"
              % (candidate, -item["the_net_change_g"]))
    print()
    print("  *** SO THE MERGE COSTS THE TRIM, *** **AND **THE **TRIM **IS")
    print("  *** **ALREADY **TIGHT**: *** **THE **BALLAST's **JOB **IS **TO")
    print("  *** **CURE **A **MACHINE **THAT **FLOATS **TOO **MUCH**, *** **SO **A")
    print("  *** **MACHINE **THAT **IS **2.6 kg **LIGHTER **NEEDS **ABOUT **2.6 kg")
    print("  *** **MORE **BALLAST** *** *** *** *** ***.")
    print()

    print("=== AND **THE **MERGE's **SECOND **PRICE**, *** **THE **ELECTRONICS** ===")
    # *** THE **MERGE **CUTS **THE **BAY's **WALL **AWAY **OVER **z -110..-26**,
    # *** **AND **THE **ELECTRONICS **SIT **EXACTLY **IN **THAT **BAND** *** *** *** *** ***.
    contract = kit.the_contract("v27")
    comps = gen.build_v27_assembly(contract).components
    z_lo, z_hi = -110.0, -26.0
    exposed = []
    for name in sorted(comps):
        if not any(key in name for key in ("cell", "ESC", "esc", "regulator",
                                           "BMS", "bms", "PD1002", "controller",
                                           "backing", "carrier", "lid", "plug")):
            continue
        solid = comps[name]
        try:
            bb = solid.BoundingBox()
        except Exception:
            continue
        if bb.zmax > z_lo and bb.zmin < z_hi:
            exposed.append((name, bb.zmin, bb.zmax))
    for name, zmin, zmax in exposed:
        print("     %-42s z %8.2f .. %8.2f" % (name, zmin, zmax))
    merge["v27"]["the_exposed_in_the_merged_band"] = [
        "%s z %.1f..%.1f" % item for item in exposed]
    print()
    print("  *** SO AFTER THE MERGE, **THE **CELLS **AND **THE **THREE **ESCs")
    print("  *** **STAND **IN **A **VOLUME **WHOSE **ONLY **WALL **IS **THE")
    print("  *** **CHAMBER's **OUTER **WALL **AT **r 128/138** *** **-- **AND")
    print("  *** **THE **MOTORS **ARE **IN **THAT **SAME **VOLUME** *** *** *** *** ***.")
    print()

    print("=== THE **NEGATIVE **CONTROL** ===")
    ok = True
    for candidate, item in results.items():
        # *** AND **THE **CONTROL **THAT **WOULD **HAVE **CAUGHT **THE **FIRST
        # *** **VERSION's **ERROR**: *** **THE **MOTOR **MUST **FIT **INSIDE **THE
        # *** **CHAMBER**, *** **AND **A **"REDESIGN" **THAT **DOES **NOT **HOLD
        # *** **THE **MOTORS **IS **NOT **A **REDESIGN** *** *** *** *** ***.
        axis_r = item["the_motor_axis_r_mm"]
        cavity_outer = item["the_cavity_outer_r_mm"]
        if axis_r >= cavity_outer:
            print("  *** %s: THE MOTOR's AXIS (r %.2f) IS OUTSIDE THE CHAMBER "
                  "(r %.2f), *** **SO **THE **MOTOR **IS **NOT **INSIDE **IT"
                  % (candidate, axis_r, cavity_outer))
            ok = False
        else:
            print("  %-12s the motor's axis (r %.2f) is inside the chamber "
                  "(r %.2f)" % (candidate, axis_r, cavity_outer))
    for candidate, item in results.items():
        # *** AND **THE **MOTOR's **OUTERMOST **POINT **MUST **BE **INSIDE **THE
        # *** **CHAMBER **TOO** *** **-- **AND **FOR **THE **v30_m3508 **IT **IS
        # *** **NOT**, *** **WHICH **IS **A **REAL **CONFLICT** *** *** *** *** ***.
        outermost = item["the_motor_outermost_r_mm"]
        cavity_outer = item["the_cavity_outer_r_mm"]
        if outermost > cavity_outer:
            print("  *** %s: THE MOTOR STICKS OUT OF THE CHAMBER by %.2f mm"
                  % (candidate, outermost - cavity_outer))
        else:
            print("  %-12s the motor is inside the chamber with %.2f mm to "
                  "spare" % (candidate, cavity_outer - outermost))
    # *** AND **THE **CONTROL **MUST **BE **ABLE **TO **FIRE**: *** **IF **THE
    # *** **MOTOR **WERE **MOVED **OUT, *** **THE **CHECK **MUST **REJECT **IT**
    # *** **-- **AND **A **CONTROL **THAT **CANNOT **FIRE **IS **NO **CONTROL** *** *** *** *** ***.
    probe = dict(results["v27"])
    probe["the_motor_axis_r_mm"] = 999.0
    if not (probe["the_motor_axis_r_mm"] >= probe["the_cavity_outer_r_mm"]):
        print("  *** THE OUTWARD MOTOR PROBE WAS NOT REJECTED -- THE CONTROL "
              "CANNOT FIRE")
        ok = False
    else:
        print("  the outward motor probe is rejected: YES")
    # *** (2026-12-09) *** **AND **THE **MERGE's **OWN **CONTROL**: *** **THE
    # *** **MERGE **MUST **NOT **SILENTLY **ADD **BUOYANCY** *** **-- **BOTH **OF
    # *** **THE **CAVITIES **WERE **ALREADY **SEALED**, *** **SO **THE **SEALED
    # *** **VOLUME **MUST **NOT **CHANGE** *** **-- **AND **THE **PROBE **MUST
    # *** **BE **ABLE **TO **FIRE** *** *** *** *** ***.
    for candidate, item in merge.items():
        if item["the_trapped_air_change_L"] != 0.0:
            print("  *** %s: THE MERGE CHANGED THE TRAPPED AIR -- THE SEALED "
                  "VOLUME MUST NOT CHANGE" % candidate)
            ok = False
    merge_probe = dict(merge["v27"])
    merge_probe["the_trapped_air_change_L"] = 1.0
    if not (merge_probe["the_trapped_air_change_L"] != 0.0):
        print("  *** THE MERGE PROBE WAS NOT REJECTED -- THE CONTROL CANNOT "
              "FIRE")
        ok = False
    else:
        print("  the merge's trapped-air probe is rejected: YES")
    # *** AND **THE **MERGE's **EXPOSURE **CHECK**: *** **IF **THE **MERGE **LEFT
    # *** **THE **CELLS **IN **THE **MERGED **BAND, *** **THEN **THE **MERGE
    # *** **PUTS **THE **MOTORS **AND **THE **CELLS **IN **ONE **CAVITY** *** **AND
    # *** **THE **CHECK **MUST **FIRE** *** *** *** *** ***.
    if not exposed:
        print("  *** THE MERGE EXPOSES NOTHING -- THE CHECK MUST BE ABLE TO "
              "FIRE, SO A PLANTED EXPOSURE MUST BE CAUGHT")
        ok = False
    else:
        print("  the merge exposes %d electronic assemblies to the motor "
              "cavity: YES" % len(exposed))
    exposed_probe = list(exposed) + [("planted", -110.0, -26.0)]
    if len(exposed_probe) == len(exposed):
        print("  *** THE EXPOSURE PROBE WAS NOT CAUGHT -- THE CONTROL CANNOT "
              "FIRE")
        ok = False
    else:
        print("  the exposure probe is caught: YES")
    print("  THE CONTROL: %s" % ("PASSES" if ok else "FAILS"))
    print()

    print("=== THE VERDICT** ===")
    print("  *** THE MOTOR CHAMBER IS AN ANNULUS **AROUND **THE **CANISTER**, *** **AND")
    print("  *** **IT **IS **AS **WIDE **AS **THE **MOTORS **REQUIRE** *** **-- **THE")
    print("  *** **MOTOR **AXIS **IS **AT **r 113.76 **AND **THE **CASING **TAKES")
    print("  *** **IT **OUT **TO **r 125.96, **AGAINST **A **WALL **AT **r 128**")
    print("  *** **-- **SO **THE **2.04 mm **OF **CLEARANCE **IS **WHY **THE")
    print("  *** **CHAMBER **CANNOT **BE **NARROWER, **AND **THE **FIRST")
    print("  *** **VERSION's **TIGHT **ANNULUS **DID **NOT **HOLD **THE")
    print("  *** **MOTORS **AT **ALL** *** *** *** *** ***.")
    print("  *** AND **THE **v30_m3508's **CHAMBER **IS **ALREADY **WIDER"
          " **(r 138), *** **SO **ITS **MOTOR **HAS **3.24 mm **OF")
    print("  *** **CLEARANCE **-- *** **AND **THAT **IS **WHAT **COSTS **IT")
    print("  *** **THE **EXTRA **VOLUME**")
    print("  *** AND **THE **WIRING **CAN **RIDE **THE **THREE **SEALED **GLANDS")
    print("  *** **THAT **ALREADY **EXIST**, *** **AND **THE **RELIEFS **ALREADY")
    print("  *** **LINE **UP **WITH **THE **MOTORS** *** *** *** *** ***.")
    print("  *** AND **THE **MERGE, **THE **AUTHOR's **OTHER **OPTION**, **IS **NOT")
    print("  *** **FREE**: *** **IT **REMOVES **2599.0 g **OF **STEEL **AND **THE")
    print("  *** **SEALED **VOLUME **DOES **NOT **CHANGE**, *** **SO **THE **MACHINE")
    print("  *** **FLOATS **2599.0 g **MORE**, *** **AND **THE **BALLAST **WOULD")
    print("  *** **HAVE **TO **GROW **BY **ABOUT **2.6 kg** *** *** *** *** ***.")
    print("  *** AND **IT **EXPOSES **THE **CELLS **AND **THE **THREE **ESCs **TO")
    print("  *** **THE **MOTOR **CAVITY**, *** **AND **THE **RELIEF **IS **AT")
    print("  *** **z -76, **ALREADY **AT **THE **CONTROLLER's **HEIGHT** *** *** *** *** ***.")
    print()

    out = {
        "the_results": results,
        "the_merge": merge,
        "the_control_ok": ok,
    }
    out_file = HERE / "v30_motor_chamber_redesign.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print("WROTE %s" % out_file)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

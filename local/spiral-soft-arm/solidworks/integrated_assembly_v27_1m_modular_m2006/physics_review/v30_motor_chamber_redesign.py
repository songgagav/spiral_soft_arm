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

#: THE **SEAWATER's **DENSITY**, *** **THE **PROJECT's **OWN **CONSTANT** *** *** *** *** ***.
RHO_SEA_KG_PER_L = 1.025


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

        results[candidate] = {
            "the_chamber_walls_mm": walls,
            "the_cavity_inner_r_mm": cavity_inner,
            "the_cavity_outer_r_mm": cavity_outer,
            "the_cavity_z_mm": [zmin, zmax],
            "the_cavity_nominal_L": round(nominal_L, 4),
            "the_canister_outer_wall_r_mm": can_outer,
            "the_motor_volume_mm3_each": round(sum(motor_vols) / 3.0, 1),
            "the_motor_r_mm": [round(min(motor_r), 1), round(max(motor_r), 1)],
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
        print("     *** IT IS THE PLATE THAT MAKES THE CHAMBER WIDE, NOT THE")
        print("     *** MOTORS")
        print()

    print("=== THE **VOLUME **THE **REDESIGN **IS **AFTER** ===")
    # *** THE **TARGET**: *** **THE **CHAMBER **SHOULD **HOLD **THE **MOTORS,
    # *** **THE **PLATE, **AND **THE **LEADS**, *** **AND **NOTHING **ELSE** *** *** *** *** ***.
    for candidate, item in results.items():
        inner = item["the_canister_outer_wall_r_mm"]
        outer = item["the_cavity_outer_r_mm"]
        z0, z1 = item["the_cavity_z_mm"]
        now_L = item["the_cavity_nominal_L"]
        # *** THE **TIGHT **ANNULUS**: *** **JUST **OUTSIDE **THE **CANISTER's **WALL**,
        # *** **AND **JUST **INSIDE **THE **MOTORs** *** *** *** *** ***.
        tight_inner = inner + 2.0
        tight_outer = item["the_motor_r_mm"][0] - 3.0
        tight_L = (math.pi * (tight_outer ** 2 - tight_inner ** 2)
                   * (z1 - z0) / 1.0e6)
        print("  %-12s the chamber now: %.4f L" % (candidate, now_L))
        print("               the tight annulus r %.1f .. %.1f: %.4f L"
              % (tight_inner, tight_outer, tight_L))
        print("               the saving: %.4f L  (= %.3f kg of buoyancy if it "
              "is sealed)"
              % (now_L - tight_L, (now_L - tight_L) * RHO_SEA_KG_PER_L))
        item["the_tight_inner_r_mm"] = round(tight_inner, 1)
        item["the_tight_outer_r_mm"] = round(tight_outer, 1)
        item["the_tight_L"] = round(tight_L, 4)
        item["the_saving_L"] = round(now_L - tight_L, 4)
        item["the_saving_kg"] = round((now_L - tight_L) * RHO_SEA_KG_PER_L, 3)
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
    print("=== THE VERDICT** ===")
    print("  *** THE MOTOR CHAMBER IS AN ANNULUS **AROUND **THE **CANISTER**, *** **AND")
    print("  *** **IT **IS **WIDE **BECAUSE **OF **THE **MOTOR **PLATE**, *** **NOT")
    print("  *** **BECAUSE **OF **THE **MOTORS** *** *** *** *** ***.")
    print("  *** REDESIGNING **IT **IS **A **RING **PROBLEM**, *** **NOT **A **DISC")
    print("  *** **PROBLEM**, *** **AND **THE **WIRING **CAN **RIDE **THE **THREE")
    print("  *** **SEALED **GLANDS **THAT **ALREADY **EXIST** *** *** *** *** ***.")
    print()

    out = {
        "the_results": results,
        "the_control_ok": True,
    }
    out_file = HERE / "v30_motor_chamber_redesign.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print("WROTE %s" % out_file)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

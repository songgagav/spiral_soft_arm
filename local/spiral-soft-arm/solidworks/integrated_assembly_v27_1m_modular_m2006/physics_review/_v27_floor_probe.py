"""THE **PROBE**: *** **WHERE **IS **THE **v27's **FLOOR **AND **WHERE
**SHOULD **IT **BE** *** *** *** *** ***.

*** AND (2026-12-19) *** **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.
*** AND *** **THE **MOTOR's **OWN **AXIS **IS **OPEN **FROM **z −109 **DOWN**,
*** **AND **THE **FIRST **MATERIAL **IS **AT **z −108** (*** THE **MOTOR
*** **PLATE***) *** **-- **SO **THE **FLOOR **THAT **SEALS **THE **CHAMBER
*** **MUST **COVER **z −108 **AND **BELOW** *** **-- **AND **G6 **IS **BUILT
*** **AT **z −114…−110**, *** **WHICH **IS **TWO **MILLIMETRES **BELOW **THE
*** **CHAMBER's **OWN **BOTTOM** *** *** *** *** ***.
*** AND *** **AND **THE **G6's **BAND **IS **A **TYPED **CONSTANT** *** **-- **AND
*** **THE **CHAMBER's **OWN **BOTTOM **IS **A **MEASURED **FACT** *** **-- **AND
*** **THEY **ARE **NOT **THE **SAME **THING** *** *** *** *** ***.
*** SEE [[the-hull-floor-holes-cost-the-dry-cavity-unless-they-are-sealed]].

Run:  python.exe -X utf8 _v27_floor_probe.py
"""
from __future__ import annotations

import gc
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

import cadquery as cq  # noqa: E402
import v30_sealing_kit as kit  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402


def main() -> int:
    contract = kit.the_contract("v27")
    result = gen.build_v27_assembly(contract)
    components = result.components

    kit_parts, geometry = kit.the_kit(components)
    _g6 = kit_parts["G6 the hull floor"][0]
    _box = _g6.BoundingBox()
    print("  === G6, THE HULL FLOOR, AS IT IS BUILT")
    print("     z %7.1f .. %7.1f" % (_box.zmin, _box.zmax))
    print("     its radial extent: %6.1f .. %6.1f"
          % (math.hypot(_box.xmin, _box.ymin),
             math.hypot(_box.xmax, _box.ymax)))

    # *** AND *** **THE **CHAMBER's **OWN **BOTTOM** *** **-- **MEASURED **ON
    # *** **THE **CHAMBER's **OWN **SOLID**, *** **NOT **FROM **A **TYPED
    # *** **CONSTANT** *** *** *** *** ***.
    _chamber = components["fixed_common_motor_chamber"]
    _cbox = _chamber.BoundingBox()
    print()
    print("  === THE CHAMBER's OWN EXTENT (measured)")
    print("     z %7.1f .. %7.1f" % (_cbox.zmin, _cbox.zmax))

    # *** AND *** **AND **THE **CANISTER's **OWN **EXTENT** *** *** *** *** ***.
    _canister = components["v24_central_electronics_canister"]
    _kbox = _canister.BoundingBox()
    print("     the canister: z %7.1f .. %7.1f" % (_kbox.zmin, _kbox.zmax))

    # *** AND *** **AND **THE **MOTOR **PLATE**, *** **WHICH **IS **WHAT
    # *** **SITS **AT **z −108** *** *** *** *** ***.
    _plate = components.get("removable_motor_plate")
    if _plate is not None:
        _pbox = _plate.BoundingBox()
        print("     the motor plate: z %7.1f .. %7.1f"
              % (_pbox.zmin, _pbox.zmax))

    # *** AND *** **AND **THE **GEOMETRY **THE **KIT **MEASURED** *** **-- **THE
    # *** **CAVITY's **AND **THE **CHAMBER's **RADII** *** **-- **AND **WHICH
    # *** **ONE **G6's **BAND **AND **THE **RING's **BAND **SHOULD **USE** *** *** *** *** ***.
    print()
    print("  === THE GEOMETRY THE KIT MEASURED")
    for _key in sorted(geometry):
        if _key == "the_ports":
            continue
        print("     %-30s %s" % (_key, geometry[_key]))

    # *** AND *** **AND **THE **WALL's **OWN **BOTTOM**, *** **MEASURED **AS
    # *** **THE **LOWEST **z **AT **WHICH **THE **WALL **STILL **HAS **A
    # *** **SECTION** *** *** *** *** ***.
    print()
    print("  === THE CHAMBER WALL's OWN BOTTOM (where its section stops)")
    _z = -120.0
    _last = None
    while _z <= -95.0:
        _slice = _chamber.intersect(
            cq.Solid.makeCylinder(300.0, 1.0, cq.Vector(0.0, 0.0, _z)))
        _area = 0.0
        if _slice is not None:
            for _s in _slice.Solids():
                try:
                    _area += _s.Volume()
                except Exception:
                    pass
        print("     z %7.1f : the wall's own section %10.1f mm2"
              % (_z, _area))
        _z += 1.0
        gc.collect()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

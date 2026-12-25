"""THE **PROBE**: *** **WHERE **DOES **THE **v27's **CHAMBER **CONNECT **TO
**THE **SEA** *** *** *** *** ***.

*** AND (2026-12-19) *** **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.
*** AND *** **THE **v27's **SEALING **KIT **SAYS **THE **CHAMBER **REACHES
*** ***THE **SEA** *** **-- **WITH **THE **COMPLETE **KIT**, *** **AS **BUILT**,
*** **AND **WITH **ANY **ONE **CLOSURE **REMOVED** *** **-- **SO **IT **IS
*** **NOT **A **KIT **PROBLEM** *** **-- **IT **IS **A **PATH **THAT **NO
*** **CLOSURE **SITS **ON** *** *** *** *** ***.
*** AND *** **AND **THE **BASE **FREE **SPACE **HAS **ONLY **FIVE **POCKETS**,
*** **AND **THE **SEA **IS **ONE **OF **THEM** (*** 62 528 881 mm³, *** THE
*** **WHOLE **BOX ***)***, *** **AND **THE **CHAMBER's **OWN **PROBE **POINT
*** ***LANDS **IN **THAT **SEA **POCKET** *** **-- **SO **THE **CHAMBER
*** ***CAVITY **IS **NOT **A **POCKET **OF **ITS **OWN** *** *** *** *** ***.
*** AND *** **THIS **FILE **FINDS **THE **z **WHERE **THE **CAVITY **JOINS
*** ***THE **SEA** *** **-- **AND **THE **CANDIDATE's **OWN **GEOMETRY **AT
*** ***THAT **z** *** *** *** *** ***.

Run:  python.exe -X utf8 _v27_leak_probe.py
"""
from __future__ import annotations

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

    base = [components[key] for key in sorted(components)]
    pockets, failures = kit.the_free_space(base)
    open_set = kit.the_open_pockets(pockets)
    print("  the free space: %d pockets, %d failures, %d open"
          % (len(pockets), len(failures), len(open_set)))

    # *** AND *** **THE **CAVITY's **OWN **POINT **AT **EVERY **z** *** **-- **AND
    # *** **WHETHER **IT **IS **IN **THE **SEA **POCKET** *** **-- **THE **FIRST
    # *** **z **FROM **THE **BOTTOM **WHERE **IT **IS **OPEN **IS **WHERE **THE
    # *** **LEAK **IS** *** *** *** *** ***.
    print()
    print("  --- THE CAVITY's OWN POINT (r 100) AGAINST THE SEA")
    _z = -130.0
    while _z <= 4.0:
        _index = kit.the_pocket_of(pockets, (100.0, 0.0, _z))
        _state = "*** OPEN (SEA) ***" if _index in open_set else (
            "closed" if _index is not None else "not in a pocket")
        print("    z %7.1f : the pocket %-5s  %s"
              % (_z, _index, _state))
        _z += 2.0

    # *** AND *** **AND **THE **POINT **AT **THE **FLOOR **BAND **r 68…72**
    # *** **-- **THE **PLACE **WHERE **THE **M3508's **MERGE **NEEDED **A
    # *** **FLOOR **RING** *** *** *** *** ***.
    print()
    print("  --- THE FLOOR BAND (r 68…72) AGAINST THE SEA")
    for _r in (66.0, 68.0, 70.0, 72.0, 74.0, 76.0):
        for _zz in (-116.0, -112.0, -109.0, -106.0, -100.0):
            _index = kit.the_pocket_of(pockets, (_r, 0.0, _zz))
            _state = "*** OPEN (SEA) ***" if _index in open_set else (
                "closed" if _index is not None else "solid")
            print("    r %5.1f  z %7.1f : the pocket %-5s  %s"
                  % (_r, _zz, _index, _state))

    # *** AND *** **AND **WHAT **IS **ACTUALLY **THERE** *** **-- **THE **CANISTER
    # *** **AND **THE **CHAMBER's **OWN **SOLIDS** *** **-- **MEASURED **AT
    # *** **THE **FLOOR **BAND** *** *** *** *** ***.
    print()
    print("  --- WHAT IS AT THE FLOOR BAND")
    for _name in ("v24_central_electronics_canister",
                  "fixed_common_motor_chamber",
                  "v30_merge_floor_ring"):
        if _name not in components:
            print("    %-38s (NOT ON THIS MACHINE)" % _name)
            continue
        _solid = components[_name]
        _box = _solid.BoundingBox()
        print("    %-38s z %7.1f..%7.1f  r %6.1f..%6.1f"
              % (_name, _box.zmin, _box.zmax,
                 math.hypot(_box.xmin, _box.ymin), math.hypot(_box.xmax, _box.ymax)))
        for _zz in (-112.0, -109.0, -100.0):
            _slice = _solid.intersect(
                cq.Solid.makeCylinder(300.0, 1.0, cq.Vector(0.0, 0.0, _zz)))
            _area = 0.0
            if _slice is not None:
                for _s in _slice.Solids():
                    try:
                        _area += _s.Volume()
                    except Exception:
                        pass
            print("        z %7.1f : its own section %10.1f mm2" % (_zz, _area))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

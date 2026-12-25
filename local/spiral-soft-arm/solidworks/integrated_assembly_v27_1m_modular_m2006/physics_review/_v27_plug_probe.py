"""THE **PROBE**: *** **WHICH **OF **THE **TWO **THINGS **PLUG **C **ADDED
**IS **THE **LEAK** *** *** *** *** ***.

*** AND (2026-12-19) *** **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.
*** AND *** **PLUG **C **(*** r 68…132 **AT **THE **FLOOR ***) *** **CLOSED **THE
*** **v27's **CHAMBER** (*** 5.2625 L ***) *** **-- **BUT **G6 **IS **ALREADY
*** **r 72…132**, *** **SO **C **ADDED **TWO **THINGS**: *** **THE **RING
*** **r 68…72** *** **AND **THE **THREE **MOTOR **HOLES **THAT **G6 **CARRIES**
*** *** *** *** ***.
*** AND *** **AND **THE **THREE **MOTOR **HOLES **WERE **CUT **FOR **THE
*** **M3508** (*** THE **MERGED **MACHINE***) *** **-- **AND **THE **v27's
*** **MOTOR **GOES **THROUGH **THE **WALL**, *** **SO **ON **THE **v27 **THOSE
*** **THREE **HOLES **ARE **THREE **HOLES **TO **THE **SEA** *** **AND
*** **NOTHING **PLUGS **THEM** *** *** *** *** ***.
*** SEE [[the-hull-floor-holes-cost-the-dry-cavity-unless-they-are-sealed]].

*** AND *** **AND **THE **PROBE **IS **CHEAP **ON **PURPOSE** *** **-- **AND **THE
*** **FREE **SPACE **IS **COMPUTED **ONCE **PER **CASE** *** **-- **AND **THE
*** **MEMORY **REAPER **KILLED **THE **FIRST **VERSION **OF **THIS **FILE**
*** *** *** *** ***.

Run:  python.exe -X utf8 _v27_plug_probe.py
"""
from __future__ import annotations

import gc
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

    # ---- where the motors actually are on this machine ----
    print("  === WHERE THE MOTORS ARE ON THE v27")
    _axes = kit.the_motor_axes(components)
    for _az, _r in _axes:
        print("     the motor's axis: az %7.2f  r %7.2f" % (_az, _r))
    for _key in sorted(components):
        if _key.startswith("removable_motor_") and _key.count("_") == 2:
            _box = components[_key].BoundingBox()
            print("     %-24s z %7.1f..%7.1f" % (_key, _box.zmin, _box.zmax))
    print("     the floor band: z -114..-110")
    print("     the casing radius measured at the floor: %.3f mm"
          % kit.the_motor_casing_r(components))

    kit_parts, geometry = kit.the_kit(components)
    everything = []
    for value in kit_parts.values():
        everything.extend(value if isinstance(value, list) else [value])
    _g6 = kit_parts["G6 the hull floor"][0]

    # ---- the hole-less floor, built from the v27's own radii ----
    _floor = cq.Solid.makeCylinder(132.0, 4.0, cq.Vector(0.0, 0.0, -114.0))
    _floor = _floor.cut(cq.Solid.makeCylinder(68.0, 4.0,
                                               cq.Vector(0.0, 0.0, -114.0)))
    _ring = cq.Solid.makeCylinder(72.0, 4.0, cq.Vector(0.0, 0.0, -114.0))
    _ring = _ring.cut(cq.Solid.makeCylinder(68.0, 4.0,
                                            cq.Vector(0.0, 0.0, -114.0)))

    _cases = [
        ("the kit as it is (G6 with its three motor holes)", None),
        ("G6 with its three motor holes FILLED", _floor),
        ("the ring r 68..72 added to the kit as it is", _ring),
        ("the holes filled AND the ring added", "BOTH"),
    ]

    for _label, _swap in _cases:
        if _swap == "BOTH":
            _set = [_floor if _p is _g6 else _p for _p in everything]
            _set = _set + [_ring]
        elif _swap is None:
            _set = list(everything)
        else:
            _set = [_swap if _p is _g6 else _p for _p in everything]
        outcome = kit.evaluate(components and
                               [components[k] for k in sorted(components)],
                               _set)
        print("     %-46s the bay %-9s the chamber %-9s the air %9.4f L"
              % (_label,
                 "SEA" if outcome["the_bay_reaches_the_sea"] else "TRAPPED",
                 "SEA" if outcome["the_chamber_reaches_the_sea"] else "TRAPPED",
                 outcome["the_trapped_L"]))
        del _set
        gc.collect()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

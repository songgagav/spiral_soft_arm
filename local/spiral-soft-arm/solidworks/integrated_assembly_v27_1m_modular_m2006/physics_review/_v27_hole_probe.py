"""THE **PROBE**: *** **ARE **THE **v27's **THREE **MOTOR **HOLES **IN **G6
**THE **LEAK** *** *** *** *** ***.

*** AND (2026-12-19) *** **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.
*** AND *** **THE **MOTOR **ON **THE **v27 **SITS **AT **z −102…−37.2** (*** IT
*** **GOES **THROUGH **THE **WALL**) *** **-- **AND **G6's **THREE **MOTOR
*** **HOLES **ARE **CUT **AT **THE **MOTOR's **OWN **AXIS **BUT **IN **THE
*** **FLOOR **BAND** (*** z −114…−110 ***) *** **-- **WHICH **ON **THE **v27
*** **IS **BELOW **THE **MOTOR** *** *** *** *** ***.
*** AND *** **AND **EACH **HOLE **IS **r 21.5**, *** **CENTRED **AT **r 113.76**,
*** **SO **IT **SPANS **r 92.3…135.3** *** **-- **AND **G8 **IS **ONLY **A
*** **THIN **RING** (*** r 20.9…21.5 ***) *** **DESIGNED **TO **PRESS **ON
*** **THE **MOTOR's **CASING** *** **-- **AND **ON **THE **v27 **THERE **IS
*** **NO **CASING **AT **THAT **PLACE** (*** the **measured **casing **radius
*** **there **is **0.000 mm ***) *** **-- **SO **G8 **LEAVES **A **r 21.4
*** **HOLE **STRAIGHT **TO **THE **SEA** *** *** *** *** ***.
*** AND *** **AND **THIS **IS **WHY **G6's **HOLES **WERE **CUT**: *** **ON **THE
*** **M3508 **THE **MOTOR **DOES **GO **THROUGH **THE **FLOOR** *** **-- **AND
*** **THE **HOLES **ARE **CUT **BY **CODE **THAT **RUNS **FOR **EVERY
*** **CANDIDATE** *** *** *** *** ***.
*** SEE [[the-hull-floor-holes-cost-the-dry-cavity-unless-they-are-sealed]].

Run:  python.exe -X utf8 _v27_hole_probe.py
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
    base = [components[key] for key in sorted(components)]

    kit_parts, geometry = kit.the_kit(components)
    everything = []
    for value in kit_parts.values():
        everything.extend(value if isinstance(value, list) else [value])

    # ---- the three motor holes, and what G8 does about them ----
    print("  === THE THREE MOTOR HOLES IN G6")
    _axes = kit.the_motor_axes(components)
    for _az, _r in _axes:
        _angle = math.radians(_az)
        print("     az %7.2f  r %7.2f  the hole r %.1f : it spans r %.1f..%.1f"
              % (_az, _r, kit.THE_MOTOR_HOLE_R_MM,
                 _r - kit.THE_MOTOR_HOLE_R_MM, _r + kit.THE_MOTOR_HOLE_R_MM))
    print("     the motor's own z band on this machine: -102.0 .. -37.2")
    print("     the floor's own band:                   -114.0 .. -110.0")
    print("     => the hole is BELOW the motor on this machine")
    print("     the casing radius measured at the floor: %.3f mm"
          % kit.the_motor_casing_r(components))
    print("     G8's own bore: %.1f mm, so it leaves a hole of r %.1f mm"
          % (kit.THE_MOTOR_PORT_SEAL_BORE_MM, kit.THE_MOTOR_PORT_SEAL_BORE_MM))

    # ---- THE DECISIVE TEST: plug the three holes with a solid, and
    # ---- NOTHING ELSE CHANGES ----
    print()
    print("  === THE DECISIVE TEST")
    _outcome = kit.evaluate(base, everything)
    print("     the kit as it is:                        the bay %-9s "
          "the chamber %-9s the air %9.4f L"
          % ("SEA" if _outcome["the_bay_reaches_the_sea"] else "TRAPPED",
             "SEA" if _outcome["the_chamber_reaches_the_sea"] else "TRAPPED",
             _outcome["the_trapped_L"]))
    del _outcome
    gc.collect()

    _plugs = []
    for _az, _r in _axes:
        _angle = math.radians(_az)
        _plugs.append(cq.Solid.makeCylinder(
            kit.THE_MOTOR_HOLE_R_MM, 4.0,
            cq.Vector(_r * math.cos(_angle), _r * math.sin(_angle), -114.0)))
    _outcome = kit.evaluate(base, everything + _plugs)
    print("     the kit AND the three holes plugged solid: the bay %-9s "
          "the chamber %-9s the air %9.4f L"
          % ("SEA" if _outcome["the_bay_reaches_the_sea"] else "TRAPPED",
             "SEA" if _outcome["the_chamber_reaches_the_sea"] else "TRAPPED",
             _outcome["the_trapped_L"]))
    del _outcome
    gc.collect()

    # ---- and the control: the measurement must be able to see a hole ----
    _outcome = kit.evaluate(base, everything + [_plugs[0]])
    print("     ...and with ONLY ONE of the three plugged:       the bay %-9s "
          "the chamber %-9s the air %9.4f L"
          % ("SEA" if _outcome["the_bay_reaches_the_sea"] else "TRAPPED",
             "SEA" if _outcome["the_chamber_reaches_the_sea"] else "TRAPPED",
             _outcome["the_trapped_L"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

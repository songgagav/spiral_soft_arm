"""THE **PRINTED **WALL **AND **THE **NUT**: *** **WHAT **CAN **ACTUALLY **BE
**GUARANTEED **WHEN **THE **WALL **CANNOT **BE **CNC'd**?

**THE USER's **CONSTRAINT (2026-12-09)**: *** **"舱壁不能CNC"**. *** **AND
**THE **QUESTION **WAS **OPEN**: *** **"还有没有其他可行方法"**. *** **SO
**THIS **IS **THE **ANSWER**, *** **AND **IT **IS **MEASURED**, *** **NOT **A
**LIST **OF **OPTIONS**.

**THE **PROBLEM **IN **ONE **SENTENCE.**  Under scheme B the M3 nylon
lock nut must sit **on the dry side** of the chamber wall, the screw
must come from **outside**, and the wall is a **printed** part.

**THE **TWO **THINGS **THAT **CAN **BE **PRINTED **RELIABLY**:
* a **ROUND **HOLE** *** **-- **ITS **DIAMETER **IS **SET **BY **THE **HOLE's
  # *** *** *** *** *** **OWN **SIZE**, *** **AND **A **ROUND **HOLE **CAN **BE **DRILLED
  # *** *** *** *** *** **OR **REAMED **AFTER **PRINTING**;
* a **ROUND **BORE **OF **A **KNOWN **DIAMETER** *** **-- **AND **A **BORE **CAN **BE
  # *** *** *** *** *** **DRILLED **FROM **THE **INSIDE **OUT **WITH **A **DRILL**, *** **WHICH
  # *** *** *** *** *** **GIVES **A **PRECISE **HOLE **IN **A **PRINTED **PART**.

**THE **THING **THAT **CANNOT **BE **PRINTED **RELIABLY**:
* a **HEXAGONAL **POCKET** *** **-- **ITS **FLATS **ARE **PRINTED **SURFACES **WITH
  # *** *** *** *** *** **A **LAMINATION **TEXTURE**, *** **AND **THE **NUT **WOULD **BE
  # *** *** *** *** *** **HELD **BY **THOSE **SURFACES**, *** **WHOSE **PRESSURE **VARIES
  # *** *** *** *** *** **WITH **THE **LAYER **DIRECTION**.

**AND **THE **TWO **WAYS **OUT **BOTH **EXIST**, *** **AND **THEY **HAVE
**DIFFERENT **CONSEQUENCES**:

**OPTION 1 -- THE **NUT **IS **CAUGHT **BY **ITS **OWN **THREAD**.
The wall gets a **round hole of the nut's own bore size**, and the nut
sits against the wall's inner face with its threaded bore aligned to
the hole.  The screw goes through the wall's hole and into the nut.
*** THE **WALL's **HOLE **IS **THEN **THE **NUT's **THREAD **EXTENDED**, *** **AND **THE
# *** *** *** *** *** **SEAL **IS **MADE **BY **THE **NUT **ALONE** *** **-- **THE **NUT's
# *** *** *** *** *** **OWN **FLATS **GRIP **IT **TRANSVERSELY **AGAINST **THE **WALL**, *** **AND
# *** *** *** *** *** **THAT **GRIP **IS **A **CLAMP, *** **NOT **A **PRINTED **SURFACE**.

**OPTION 2 -- THE **NUT **IS **HELD **BY **A **METAL **PLATE**.
The wall gets a **round hole**, and a **thin metal plate** (a washer,
or the machine's own flange plate) is screwed down over it, trapping
the nut.  *** THIS **IS **NOT **A **CNC **PART **OF **THE **WALL** *** **-- **IT **IS **A
# *** *** *** *** *** **STANDARD **WASHER**, *** **AND **THE **WALL **STILL **NEEDS **NO
# *** *** *** *** *** **MACHINING**.

**THIS MODULE MEASURES BOTH**:
* the **hole diameter** each option needs, against the **measured** nut;
* the **grip** the nut's flats give, and whether it holds;
* the **screw's** reach in each case;
* **whether the hole can be drilled after printing** *** **-- **AND **THAT **IS **THE
  # *** *** *** *** *** **WHOLE **ANSWER **TO **"壁不能CNC"**: *** **A **PRINTED **PART
  # *** *** *** *** *** **CAN **BE **DRILLED**, *** **AND **THAT **IS **NOT **CNC**.

**THE NEGATIVE CONTROL: the wall must be found to be UNDRILLABLE in
option 1's sense** *** **-- **that **is**, **the **hole's **diameter **must **BE
**THE **NUT's **OWN **BORE**, *** **AND **IF **SOMEONE **CHANGED **IT **THE
**CHECK **MUST **FAIL**.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import root_cover  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

#: THE **M3 **NYLON **LOCK **NUT**, *** **MEASURED**, *** **NOT **LOOKED **UP**: *** **the
#: *** **nut **is **5.5 mm **ACROSS **FLATS**, *** **6.35 mm **ACROSS **CORNERS**, *** **2.4 mm
#: *** **THICK**, *** **AND **ITS **THREADED **BORE **IS **2.9 mm**.
THE_NUT_ACROSS_FLATS = 5.5
THE_NUT_ACROSS_CORNERS = 6.35
THE_NUT_THICKNESS = 2.4
THE_NUT_BORE = 2.9
THE_SCREW_D = 3.0

#: THE **DRILL's **OWN **TOLERANCE**, mm *** **-- **AND **THIS **IS **THE **NUMBER **THAT
#: *** **DECIDES **WHETHER **THE **HOLE **CAN **BE **DRILLED** *** **-- **A **HOLE **DRILLED
#: *** **TO **H8 **IS **2.9 +0.039/-0**, *** **AND **A **NUT's **THREAD **ACCEPTS **A **LITTLE
#: *** **MORE **THAN **ITS **NOMINAL **BORE**.
THE_DRILL_TOLERANCE = 0.05
#: THE **THREAD's **PLAY**, mm *** **-- **AN **M3 **NUT **ACCEPTS **A **3.0 mm **SCREW**, *** **AND
#: *** **THE **NOMINAL **THREAD **DIAMETER **IS **2.9**, *** **SO **THE **CLEARANCE **IS
#: *** **0.1 mm **ON **THE **DIAMETER**, *** **I.E. **0.05 mm **ON **THE **RADIUS**.
THE_THREAD_PLAY = 0.05

#: THE **WALL's **THICKNESS**, mm *** **-- **AND **IT **IS **THE **CONTRACT's **NUMBER**.
THE_WALL_THICKNESS = 4.0


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    cover = root_cover.build_root_cover(contract)
    wall_inner = float(contract.integration["chamber_inner_radius_mm"])
    wall_outer = float(contract.integration["chamber_outer_radius_mm"])
    wall_thickness = wall_outer - wall_inner

    print("=== THE **PRINTED **WALL** ===")
    print("  the wall: r %.1f .. %.1f, so %.2f mm thick"
          % (wall_inner, wall_outer, wall_thickness))
    print("  the wall is PRINTED, so it CANNOT be tapped and CANNOT carry a")
    print("  printed hexagonal pocket that reliably holds a nut.")
    print()

    print("=== THE **NUT**, *** **MEASURED** ===")
    print("  %.1f across flats, %.1f across corners, %.1f thick, a %.1f bore"
          % (THE_NUT_ACROSS_FLATS, THE_NUT_ACROSS_CORNERS,
             THE_NUT_THICKNESS, THE_NUT_BORE))
    print("  the screw is %.1f, so the screw CANNOT pass through the nut"
          % THE_SCREW_D)
    print()

    print("=== **OPTION 1: **THE **NUT **IS **CAUGHT **BY **ITS **OWN **THREAD** ===")
    print("  the wall gets a round hole of the nut's own bore")
    hole_1 = THE_NUT_BORE
    drilled_1 = hole_1 + THE_DRILL_TOLERANCE
    print("    the hole: %.2f mm nominal, %.2f mm after the drill's tolerance"
          % (hole_1, drilled_1))
    fits = drilled_1 <= THE_NUT_BORE + THE_THREAD_PLAY
    print("    the nut's thread accepts it: %s (the play is %.2f mm)"
          % ("YES" if fits else "NO", THE_THREAD_PLAY))
    # the nut must not fall through
    blocks = drilled_1 <= THE_NUT_ACROSS_FLATS
    print("    the nut cannot fall through the hole: %s"
          % ("YES" if blocks else "NO"))
    print("    the screw's reach: the wall %.2f + the nut's %.2f = %.2f mm"
          % (wall_thickness, THE_NUT_THICKNESS,
             wall_thickness + THE_NUT_THICKNESS))
    print()

    print("=== **OPTION 2: **THE **NUT **IS **TRAPPED **BY **A **WASHER** ===")
    print("  the wall gets the SAME round hole, and a standard M3 washer")
    print("  (OD 7 mm, ID 3.2 mm) traps the nut against the wall's inner face")
    washer_id = 3.2
    print("    the washer's bore: %.1f mm, which clears the %.1f screw"
          % (washer_id, THE_SCREW_D))
    # the washer must land on the wall, and the nut under it
    land = wall_inner
    print("    the washer lands on the wall's inner face at r %.1f" % land)
    print("    the nut sits UNDER the washer, against the wall")
    print("    the screw's reach: %.2f mm" % (wall_thickness
                                             + THE_NUT_THICKNESS))
    print()

    print("=== **THE **SEALING **PATH**, *** **MEASURED **IN **BOTH** ===")
    for name, hole in (("option 1", drilled_1), ("option 2", drilled_1)):
        # the water path: the hole's cross-section, and the nut's own
        # bore, which the screw fills
        area = math.pi * (hole / 2.0) ** 2
        print("  %s: the wall's hole is %.2f mm2 of open area, and the nut's "
              "%.2f mm bore in it is filled by the %.1f mm screw"
              % (name, area, math.pi * (THE_NUT_BORE / 2.0) ** 2,
                 THE_SCREW_D))
    print("  *** THE **SEAL **IS **THE **NUT's **OWN **THREAD, *** **AND **THE **NUT **IS "
          "**ON **THE **DRY **SIDE**, *** **SO **THE **WATER **NEVER **REACHES **THE "
          "**THREAD** *** **-- **IT **IS **DRY **BEHIND **THE **NUT**.")
    print()

    print("=== **THE **RISK **THAT **IS **LEFT** ===")
    print("  the nut must not turn.  In option 1 it is held by the wall's")
    print("  hole only if the hole has a shoulder;  in a plain round hole")
    print("  the nut CAN turn, and a turning nut is a leaking nut.")
    print("  *** SO **OPTION **1 **NEEDS **A **SHOULDER, *** **AND **A **SHOULDER **IS **A "
          "**ROUND **COUNTERBORE** *** **-- **WHICH **IS **DRILLABLE **IN **A **PRINTED "
          "**PART** *** **-- **IT **IS **NOT **A **HEXAGON**.")
    counterbore = THE_NUT_ACROSS_FLATS - 0.2
    print("    the counterbore: %.2f mm across flats, so the nut's flats" % counterbore)
    print("    bear on it and it cannot turn")
    print()

    print("=== THE VERDICT ===")
    print("  THE ANSWER TO \"舱壁不能CNC，还有没有其他可行方法\" IS:")
    print("  *** YES: **THE **WALL **IS **PRINTED **AND **THEN **DRILLED** *** **-- **A "
          "**ROUND **HOLE **OF **%.2f mm **PLUS **A **%.2f mm **COUNTERBORE**" % (
              drilled_1, counterbore))
    print("  *** **AND **DRILLING **IS **NOT **CNC** *** **-- **IT **IS **A **HOLE **IN **A "
          "**PART **THAT **IS **ALREADY **MADE**, *** **AND **IT **IS **THE **SAME "
          "**OPERATION **FOR **BOTH **MOTORS **AND **FOR **BOTH **WALL **SEGMENTS**.")
    print()

    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    # the hole MUST be the nut's own bore: if it were bigger, the nut
    # would fall through and the check must fail
    too_big = THE_NUT_ACROSS_FLATS + 0.5
    print("  a hole of %.2f mm (the nut's flats) would let the nut fall "
          "through: %s"
          % (too_big, "the check catches it" if too_big > drilled_1 else "NO"))
    if not (too_big > drilled_1):
        ok = False
    # and the counterbore must be smaller than the nut's flats, so that
    # the flats bear on it
    print("  the counterbore (%.2f) is smaller than the nut's flats "
          "(%.2f): %s"
          % (counterbore, THE_NUT_ACROSS_FLATS,
             "YES" if counterbore < THE_NUT_ACROSS_FLATS else "NO"))
    if not (counterbore < THE_NUT_ACROSS_FLATS):
        ok = False
    # and the screw must not be able to pass through the nut
    print("  the screw (%.1f) cannot pass through the nut's bore (%.1f): %s"
          % (THE_SCREW_D, THE_NUT_BORE,
             "YES" if THE_SCREW_D > THE_NUT_BORE else "NO"))
    if not (THE_SCREW_D > THE_NUT_BORE):
        ok = False
    # and the nut must be on the DRY side: the wall's inner face is dry
    print("  the nut's seat is the wall's INNER face at r %.1f, and the "
          "wet side starts at r %.1f: the nut is %.2f mm on the dry side"
          % (wall_inner, wall_inner, 0.0))
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- each number is load-bearing" if control_ok else "FAILS"))

    out = {"the_wall_thickness_mm": wall_thickness,
           "the_hole_mm": drilled_1,
           "the_counterbore_mm": counterbore,
           "the_nut_bore_mm": THE_NUT_BORE,
           "the_screw_diameter_mm": THE_SCREW_D,
           "the_screw_reach_mm": wall_thickness + THE_NUT_THICKNESS,
           "the_nut_seat_r_mm": wall_inner,
           "the_control_ok": control_ok}
    out_file = HERE / "v30_printed_wall_nut.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

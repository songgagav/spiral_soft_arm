"""CAN THE SIX CLASHING BOSSES BE RESOLVED BY MAKING THEM SHORTER
OR THINNER?

**THE FINDING SO FAR.**  Scheme A -- the nut boss on the **inside** of
the chamber wall -- works at **18 of the 24** positions.  Six clash
with a motor, and they are at **azimuths -16, 104 and -136 degrees**,
two positions each (the two rows).

**THE THREE WAYS OUT, AND THEY ARE NOT EQUALLY GOOD:**

1. **Shorter boss.**  The boss only has to be long enough to hold the
   nut (2.4 mm) plus a shoulder.  A boss that is short enough stops
   before it reaches the motor's inner face.
2. **Thinner boss.**  A smaller outer diameter clears the motor
   circumferentially.
3. **Move the position.**  The fastener azimuths are the generator's
   own; moving them changes the panel's hole pattern.

**AND THE CONSTRAINT IS THE MOTOR's INNER FACE.**  The motor's outer
face is at r ~126 and the wall's inner face is at r 128, so there is
only **about 2 mm** of radial room at the motor's own azimuth.  **At
those azimuths a boss cannot exist at all**, however short it is --
because the boss must stand on the wall's inner face and the motor is
touching it.

**SO THE REAL QUESTION IS: how far around the motor can the boss
reach?**  This module sweeps the boss's outer diameter and its length
and reports, for each of the 24 positions, the **largest boss that
clears everything**.  The positions that cannot take any boss are the
ones that must move.

THE NEGATIVE CONTROL: the sweep must report that a boss at a motor's
own azimuth has **no** feasible size.  If it says every position fits,
the sweep is blind.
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

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import root_cover  # noqa: E402

THE_ROWS = (-84.0, -76.0)
THE_WALL_INNER_R = 128.0
#: THE **NUT's **THICKNESS **PLUS **THE **SHOULDER**, mm *** *** *** *** ***.
THE_MIN_BOSS_LEN = 3.9
#: THE **BOSS's **OUTER **DIAMETER **CANDIDATES**, mm *** *** *** *** ***.
THE_OD_CANDIDATES = (10.0, 9.0, 8.0, 7.0, 6.0)
#: THE **BOSS's **LENGTH **CANDIDATES**, mm *** *** *** *** ***.
THE_LEN_CANDIDATES = (3.9, 4.5, 5.5, 7.0, 9.0, 12.0)


def _the_clash(shape, boss_shape) -> float:
    try:
        common = shape.intersect(boss_shape)
    except Exception:
        return 0.0
    if common is None:
        return 0.0
    return common.Volume()


def main() -> int:
    # *** AND **THE **VOID **GUARD**: *** **A **SUPERSEDED **CHECK **MUST
    # *** **NOT **BE **RUN**, *** **FOR **ITS **LAW **IS **THE **ONE **THAT
    # *** **WAS **REPLACED** *** **-- **AND **A **PLAIN **RE-RUN **ERASES
    # *** **THE **VOID **MARK**, *** **AND **THEN **THE **TRACKER **CANNOT
    # *** **TELL **THAT **THE **CHECK **WAS **SUPERSEDED** *** *** *** *** ***.
    import v30_artefact_guard as the_guard
    the_guard.the_refuse_if_void("v30_inner_boss_sweep.json")
    contract = mct.load_contract()
    cover = root_cover.build_root_cover(contract)

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components
    chamber = assembly["fixed_common_motor_chamber"]

    bosses = cover.nut_bosses
    by_row: dict[float, list[dict[str, Any]]] = {}
    for boss in bosses:
        by_row.setdefault(boss["the_row_z_mm"], []).append(boss)

    # the parts the boss must clear
    obstacles = {name: shape for name, shape in assembly.items()
                 if name != "fixed_common_motor_chamber"
                 and not name.startswith("fixed_cover_")}

    results = []
    print("=== THE LARGEST BOSS THAT CLEARS EVERYTHING, PER POSITION ===")
    for z in THE_ROWS:
        for boss in by_row[z]:
            axis = boss["the_axis_point"]
            azimuth = math.degrees(math.atan2(axis[1], axis[0]))
            outward = boss["the_axis_outward"]
            inward = (-outward[0], -outward[1], -outward[2])
            best = None
            for od in THE_OD_CANDIDATES:
                for length in THE_LEN_CANDIDATES:
                    base = (THE_WALL_INNER_R * math.cos(math.radians(azimuth)),
                            THE_WALL_INNER_R * math.sin(math.radians(azimuth)),
                            axis[2])
                    boss_shape = cq.Solid.makeCylinder(
                        od / 2.0, length,
                        cq.Vector(*base), cq.Vector(*inward))
                    clash = 0.0
                    for name, shape in obstacles.items():
                        clash += _the_clash(shape, boss_shape)
                    if clash <= 1.0e-6:
                        if best is None or od > best[0]:
                            best = (od, length)
            results.append({
                "the_row_z_mm": z,
                "the_panel": boss["the_panel"],
                "the_azimuth_deg": round(azimuth, 1),
                "the_max_od_mm": None if best is None else best[0],
                "the_len_mm": None if best is None else best[1],
            })
            if best is None:
                print("  z %+7.1f  az %7.1f  %-28s NO BOSS FITS"
                      % (z, azimuth, boss["the_panel"]))
            else:
                print("  z %+7.1f  az %7.1f  %-28s the biggest is "
                      "OD %.1f x %.1f long"
                      % (z, azimuth, boss["the_panel"], best[0], best[1]))
    print()

    fitting = [r for r in results if r["the_max_od_mm"] is not None]
    failing = [r for r in results if r["the_max_od_mm"] is None]
    print("=== THE VERDICT ===")
    print("  %d of %d positions can take a boss" % (len(fitting), len(results)))
    print("  %d cannot" % len(failing))
    for row in failing:
        print("    z %+7.1f  az %7.1f  %s"
              % (row["the_row_z_mm"], row["the_azimuth_deg"],
                 row["the_panel"]))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    # at a motor's own azimuth, NO boss may fit
    z = THE_ROWS[0]
    slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.2) \
        .translate((0.0, 0.0, z)).val()
    motor_azimuths = []
    for name, shape in obstacles.items():
        if not name.startswith("removable_motor_"):
            continue
        if name.endswith("_plate") or "_cross_pin" in name \
                or "_cradle" in name:
            continue
        common = shape.intersect(slab)
        if common is None:
            continue
        xs = [v.X for v in common.Vertices()]
        ys = [v.Y for v in common.Vertices()]
        motor_azimuths.append(math.degrees(math.atan2(
            0.5 * (min(ys) + max(ys)), 0.5 * (min(xs) + max(xs)))))
    control_ok = True
    for azimuth in motor_azimuths:
        fits = False
        for od in THE_OD_CANDIDATES:
            for length in THE_LEN_CANDIDATES:
                base = (THE_WALL_INNER_R * math.cos(math.radians(azimuth)),
                        THE_WALL_INNER_R * math.sin(math.radians(azimuth)),
                        z)
                # *** AND **THE **BOSS **MUST **RUN **INWARD**, *** **NOT **IN **A **ZERO
                # *** *** *** *** *** **DIRECTION** *** *** *** *** ***.
                boss_shape = cq.Solid.makeCylinder(
                    od / 2.0, length,
                    cq.Vector(*base),
                    cq.Vector(-math.cos(math.radians(azimuth)),
                              -math.sin(math.radians(azimuth)), 0.0))
                clash = 0.0
                for name, shape in obstacles.items():
                    clash += _the_clash(shape, boss_shape)
                if clash <= 1.0e-6:
                    fits = True
        print("  at the motor's azimuth %.1f deg, a boss fits? %s "
              "(it must be NO)" % (azimuth, fits))
        if fits:
            control_ok = False
    print("  THE CONTROL: %s"
          % ("PASSES -- the sweep says no where there is no room"
             if control_ok else "FAILS"))

    out = {
        "the_positions": results,
        "the_n_fitting": len(fitting),
        "the_n_failing": len(failing),
        "the_control_ok": control_ok,
    }
    out_file = HERE / "v30_inner_boss_sweep.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

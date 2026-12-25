"""THE RADIAL PROFILE ALONG A MIDDLE-ROW FASTENER AXIS.

**WHY.**  The user will allow CNC for the **input bearing posts** and
the **gear pods**, but wants the **top plate** and the **chamber wall**
to avoid CNC if possible.  **That rules out tapping the chamber
wall**, because a tapped hole needs metal.

**SO THE FASTENER's RECEIVER MUST MOVE TO A PART THAT IS EITHER
ALREADY ALLOWED TO BE CNC, *OR* IS A PRINTED BOSS WITH A PURCHASED
THREADED PART IN IT** -- an M3 nylon lock nut, which is already this
project's chosen fastener.

**AND FOR THAT, THE SPACE HAS TO BE MEASURED.**  The profile along a
middle-row axis answers it:
* where the panel's own material is, and how thick;
* where the chamber's outer face is;
* how much room is between them for a machine-side boss;
* and how long the screw must be.

THE NEGATIVE CONTROL: the same profile along an axis that is **not**
a fastener axis must differ -- otherwise the profile is a blur.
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

#: THE **ROWS **THAT **GET **A **MACHINE-SIDE **RECEIVER**, mm *** *** *** *** ***.
THE_MIDDLE_ROWS = (-84.0, -76.0)
#: THE **CHAMBER's **RADII**, mm *** *** *** *** ***.
THE_WALL_INNER_R = 128.0
THE_WALL_OUTER_R = 132.0
#: THE **M3 **NYLON **LOCK **NUT's **THICKNESS**, mm *** *** *** *** ***.
THE_NUT_T = 2.4
#: THE **SHOULDER **OF **A **NUT **TRAP**, mm *** *** *** *** *** -- *** **THE **PART
#: *** *** *** *** *** **THAT **STOPS **THE **NUT **FROM **COMING **OUT** *** *** *** *** ***.
THE_SHOULDER_T = 1.5


def _the_profile(shape: cq.Shape, axis_point, inward, r_from, r_to,
                 step=0.25):
    """Where the material is, as a function of the distance along the
    axis from the outside.

    *** AND **THIS **MEASUREMENT **CANNOT **SEE **THE **BOSS**, *** **BECAUSE
    # *** *** *** *** *** **THE **BOSS **IS **A **TUBE **WITH **A **HOLE **DOWN **ITS
    # *** *** *** *** *** **OWN **AXIS**, *** **AND **THE **WALK **GOES **DOWN **THE
    # *** *** *** *** *** **HOLE** *** *** *** *** ***.
    # *** *** *** *** *** **SO **THE **PROFILE **MUST **BE **TAKEN **AT **A **FIXED
    # *** *** *** *** *** **RADIUS **OFF **THE **AXIS** -- *** **ON **THE **BOSS's
    # *** *** *** *** *** **OWN **WALL** -- *** **AND **THEN **THE **AXIS **IS
    # *** *** *** *** *** **CORRECTED **FOR **THE **OFFSET** *** *** *** *** ***.
    """
    out = []
    span = r_from - r_to
    count = int(round(span / step))
    for index in range(count + 1):
        t = index * step
        point = (axis_point[0] + inward[0] * t,
                 axis_point[1] + inward[1] * t,
                 axis_point[2] + inward[2] * t)
        probe = cq.Solid.makeCylinder(
            0.05, step, cq.Vector(*point), cq.Vector(*inward))
        try:
            common = shape.intersect(probe)
        except Exception:
            out.append((t, False))
            continue
        inside = common is not None and common.Volume() > 1.0e-6
        out.append((t, inside))
    return out


def _the_radial_profile(shape: cq.Shape, axis_point, inward, outward,
                        offset_mm, r_from, r_to, step=0.25):
    """The material's extent along the AXIS, measured at a fixed
    offset from the axis -- so the boss's own wall is sampled."""
    out = []
    span = r_from - r_to
    count = int(round(span / step))
    # the offset direction, perpendicular to the axis
    tangent = (-outward[1], outward[0], 0.0)
    for index in range(count + 1):
        t = index * step
        base = (axis_point[0] + inward[0] * t,
                axis_point[1] + inward[1] * t,
                axis_point[2] + inward[2] * t)
        point = (base[0] + tangent[0] * offset_mm,
                 base[1] + tangent[1] * offset_mm,
                 base[2])
        probe = cq.Solid.makeCylinder(
            0.05, step, cq.Vector(*point), cq.Vector(*inward))
        try:
            common = shape.intersect(probe)
        except Exception:
            out.append((t, False))
            continue
        inside = common is not None and common.Volume() > 1.0e-6
        out.append((t, inside))
    return out


def _the_bands(profile):
    """The contiguous bands of material.

    *** AND **THE **MERGING **MUST **COMPARE **AGAINST **THE **PREVIOUS **STEP's
    # *** *** *** *** *** **TIME**, *** **NOT **AGAINST **ZERO** *** *** *** *** ***.
    # *** *** *** *** *** **THE **FIRST **VERSION **COMPARED **AGAINST **ZERO**, *** **SO
    # *** *** *** *** *** **EVERY **STEP **BECAME **ITS **OWN **BAND** *** *** *** *** ***.
    """
    bands = []
    previous_t = None
    for t, inside in profile:
        if not inside:
            previous_t = None
            continue
        if previous_t is not None and abs(t - previous_t) < 1e-6:
            bands[-1][1] = t
        else:
            bands.append([t, t])
        previous_t = t
    return bands


def main() -> int:
    # *** AND **THE **VOID **GUARD**: *** **A **SUPERSEDED **CHECK **MUST
    # *** **NOT **BE **RUN**, *** **FOR **ITS **LAW **IS **THE **ONE **THAT
    # *** **WAS **REPLACED** *** **-- **AND **A **PLAIN **RE-RUN **ERASES
    # *** **THE **VOID **MARK**, *** **AND **THEN **THE **TRACKER **CANNOT
    # *** **TELL **THAT **THE **CHECK **WAS **SUPERSEDED** *** *** *** *** ***.
    import v30_artefact_guard as the_guard
    the_guard.the_refuse_if_void("v30_middle_row_profile.json")
    contract = mct.load_contract()
    cover = root_cover.build_root_cover(contract)

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components
    chamber = assembly["fixed_common_motor_chamber"]

    bosses = cover.nut_bosses
    by_row: dict[float, list[dict[str, Any]]] = {}
    for boss in bosses:
        by_row.setdefault(boss["the_row_z_mm"], []).append(boss)

    out_rows = []
    print("=== THE PANEL's MATERIAL ALONG A MIDDLE-ROW AXIS ===")
    # *** AND **THE **OFFSET **MUST **LAND **ON **THE **BOSS's **OWN **WALL** *** **AND
    # *** *** *** *** *** **NOT **ON **THE **SCREW's **HOLE** *** *** *** *** ***.
    # *** *** *** *** *** **THE **BOSS's **OUTER **DIAMETER **IS **8.0 mm**, *** **SO
    # *** *** *** *** *** **A **PROBE **AT **3.0 mm **OFF **THE **AXIS **IS **IN **THE
    # *** *** *** *** *** **BOSS's **WALL**, *** **AND **A **PROBE **AT **THE **AXIS
    # *** *** *** *** *** **IS **IN **THE **Ø3.4 **HOLE** *** *** *** *** ***.
    THE_PROBE_OFFSET_MM = 3.0
    for z in sorted(by_row):
        if z not in THE_MIDDLE_ROWS:
            continue
        boss = by_row[z][0]
        axis = boss["the_axis_point"]
        outward = boss["the_axis_outward"]
        inward = (-outward[0], -outward[1], -outward[2])
        axis_r = math.hypot(axis[0], axis[1])
        panel = cover.components[boss["the_panel"]]
        # walk from the axis inward, 40 mm -- that covers the panel's
        # boss, its rib and the wall
        profile = _the_radial_profile(panel, axis, inward, outward,
                                      THE_PROBE_OFFSET_MM, 40.0, 0.0, 0.25)
        bands = _the_bands(profile)
        print()
        print("  z = %+7.1f  the panel = %s" % (z, boss["the_panel"]))
        print("    the axis at r %.2f; the walk goes INWARD from it" % axis_r)
        for start, end in bands:
            print("      the material from %.2f .. %.2f mm inward"
                  % (start, end))
        if not bands:
            print("      *** NOTHING at %.1f mm off the axis"
                  % THE_PROBE_OFFSET_MM)
        # where does the panel's material END (the innermost point)?
        inner_end = None
        if bands:
            inner_end = max(end for _s, end in bands)
        # the chamber's outer face along this axis: probe from outside
        wall_profile = _the_radial_profile(chamber, axis, inward, outward,
                                           THE_PROBE_OFFSET_MM,
                                           40.0, 0.0, 0.25)
        wall_bands = _the_bands(wall_profile)
        print("    the chamber's material along the same axis:")
        for start, end in wall_bands:
            print("      from %.2f .. %.2f mm inward" % (start, end))
        # the wall's OUTER face, measured from the axis
        wall_outer_t = None
        if wall_bands:
            wall_outer_t = min(start for _s, start in wall_bands)
        print("    so the gap from the panel's inner face to the wall's")
        print("       outer face = %s mm"
              % ("%.2f" % (inner_end - wall_outer_t)
                 if inner_end is not None and wall_outer_t is not None
                 else "UNKNOWN"))
        out_rows.append({
            "the_row_z_mm": z,
            "the_panel": boss["the_panel"],
            "the_axis_r_mm": round(axis_r, 2),
            "the_panel_bands": bands,
            "the_wall_bands": wall_bands,
            "the_gap_mm": (None if inner_end is None or wall_outer_t is None
                          else round(inner_end - wall_outer_t, 2)),
        })

    print()
    print("=== THE ROOM FOR A MACHINE-SIDE BOSS ===")
    # the boss has to hold the nut, so it needs the nut's thickness plus
    # a shoulder, plus a wall of material around it
    needed = THE_NUT_T + THE_SHOULDER_T
    print("  a machine-side boss needs at least %.1f mm for the nut and"
          % needed)
    print("  its shoulder, before any wall around it")
    gaps = [row["the_gap_mm"] for row in out_rows
            if row["the_gap_mm"] is not None]
    the_gap = min(gaps) if gaps else 0.0
    print("  the room available, measured = %.2f mm" % the_gap)
    room_ok = the_gap >= needed
    print("  THE ROOM: %s"
          % ("PASSES -- a boss fits" if room_ok else "FAILS -- no room"))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    z = THE_MIDDLE_ROWS[0]
    band = by_row[z]
    boss = band[0]
    axis = boss["the_axis_point"]
    outward = boss["the_axis_outward"]
    inward = (-outward[0], -outward[1], -outward[2])
    panel = cover.components[boss["the_panel"]]
    real = _the_radial_profile(panel, axis, inward, outward,
                               THE_PROBE_OFFSET_MM, 40.0, 0.0, 0.25)
    # an axis 30 mm along the panel's surface: it must miss the boss
    tangent = (-outward[1], outward[0], 0.0)
    off_axis = (axis[0] + tangent[0] * 30.0,
                axis[1] + tangent[1] * 30.0,
                axis[2])
    offset = _the_radial_profile(panel, off_axis, inward, outward,
                                 THE_PROBE_OFFSET_MM, 40.0, 0.0, 0.25)
    real_bands = _the_bands(real)
    off_bands = _the_bands(offset)
    print("  on the fastener axis: %d band(s)" % len(real_bands))
    print("  30 mm along the surface: %d band(s)" % len(off_bands))
    control_ok = len(real_bands) != len(off_bands)
    print("  THE CONTROL: %s"
          % ("PASSES -- the profile sees the local boss, not a blur"
             if control_ok else "FAILS"))

    out = {
        "the_rows": out_rows,
        "the_gap_mm": the_gap,
        "the_room_ok": room_ok,
        "the_control_ok": control_ok,
    }
    out_file = HERE / "v30_middle_row_profile.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if (control_ok and room_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())

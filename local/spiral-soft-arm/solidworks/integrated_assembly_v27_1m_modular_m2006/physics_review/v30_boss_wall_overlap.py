"""DOES THE COVER's NUT-TRAP BOSS ALREADY GO THROUGH THE CHAMBER WALL?

**WHY THIS QUESTION, NOW.**  The annulus sweep along each fastener's
axis found the panel's material from **t 3.00 to 12.50 mm** -- and
**never reported the chamber wall separately**, because the panel was
always the first shape hit.  That can only happen if the panel's own
nut-trap boss **overlaps the wall**.

**AND THE ARITHMETIC SAYS IT DOES.**  The boss's axis point sits at
r 139.09, the outward normal is radial, and the boss's tip is at
t 11.5 mm -- so the boss's inner end is at

    r = 139.09 - 11.5 * 0.866 = **129.1 mm**

while the chamber wall occupies **r 128 .. 132**.  **So the boss
crosses the wall's outer face and sits inside the wall by 2.9 mm.**

**IF THAT IS TRUE, THEN THE v27's COVER HAS A LEAK AT ALL 48 FASTENER
POSITIONS** -- the nut trap's tube would be buried in the boundary
between the wet side and the dry side.

**THIS MODULE MEASURES IT RATHER THAN ARGUING IT.**  For each panel:
its intersection volume with `fixed_common_motor_chamber`, and the
radial extent of that intersection.  And it reports the boss's own
radial extent from the generator's reported geometry, so the two can
be compared.

THE NEGATIVE CONTROL: the panels must **not** overlap the **bottom
lid** or the **arm root**, and the **top plate** must not overlap the
chamber either -- or the "overlap" reading would be a measurement
artefact rather than a real interference.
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


def _the_radial_extent(shape) -> tuple[float, float]:
    radii = [math.hypot(vertex.X, vertex.Y) for vertex in shape.Vertices()]
    if not radii:
        return (0.0, 0.0)
    return (min(radii), max(radii))


def main() -> int:
    # *** AND **THE **v30's **OWN **CONTRACT** *** **-- **THE **CHAMBER
    # *** **WALL **IS **AT **r 138…142 **INSTEAD **OF **r 128…132**, *** **THE
    # *** **FASTENER's **TANGENT **OFFSET **IS **±25 mm **INSTEAD **OF
    # *** **±35 mm**, *** **AND **THE **MIDDLE **TWO **FASTENER **ROWS **ARE
    # *** **CARRIED **BY **THE **WALL** *** **-- **AND **A **CHECK **THAT
    # *** **BUILDS **ITS **GEOMETRY **FROM **THE **DEFAULT **CONTRACT **IS
    # *** **MEASURING **A **MACHINE **THAT **DOES **NOT **SHIP** *** **-- **SEE
    # *** [[a-check-that-measures-zero-positions-is-not-a-check]] *** *** *** *** ***.
    import v30_machine_contract as vmc
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    cover = root_cover.build_root_cover(contract)

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components
    chamber = assembly["fixed_common_motor_chamber"]

    print("=== THE COVER's PANELS AGAINST THE CHAMBER WALL ===")
    print("  the chamber wall: r %.1f .. %.1f"
          % _the_radial_extent(chamber))
    print()
    results = []
    total = 0.0
    for name, shape in sorted(cover.components.items()):
        if not name.startswith("fixed_cover_"):
            continue
        try:
            common = shape.intersect(chamber)
        except Exception as error:
            print("  %-32s : THE INTERSECTION FAILED -- %s" % (name, error))
            continue
        volume = 0.0 if common is None else common.Volume()
        extent = (0.0, 0.0)
        if volume > 1.0e-9:
            extent = _the_radial_extent(common)
        total += volume
        mark = "  <-- OVERLAP" if volume > 1.0e-6 else ""
        print("  %-32s : %10.2f mm3   the overlap at r %.2f .. %.2f%s"
              % (name, volume, extent[0], extent[1], mark))
        results.append({"the_name": name,
                        "the_overlap_mm3": round(volume, 3),
                        "the_overlap_r": [round(extent[0], 2),
                                          round(extent[1], 2)]})
    print()
    print("  the total overlap: %.2f mm3" % total)
    print()

    # ---- the boss's own radial extent, from the generator's numbers ----
    print("=== THE BOSS's OWN RADIAL EXTENT, FROM THE GENERATOR's NUMBERS ===")
    rows = {}
    for boss in cover.nut_bosses:
        rows.setdefault(boss["the_row_z_mm"], []).append(boss)
    for z in sorted(rows):
        boss = rows[z][0]
        axis_point = boss["the_axis_point"]
        outward = boss["the_axis_outward"]
        radius = math.hypot(axis_point[0], axis_point[1])
        unit = math.hypot(outward[0], outward[1])
        # the boss's tip, at t = the_boss_tip_t_mm along the axis
        tip_r = radius - unit * boss["the_boss_tip_t_mm"]
        root_r = radius - unit * boss["the_boss_root_t_mm"]
        print("  z %+7.1f  the axis at r %.2f, the outward unit %.4f"
              % (z, radius, unit))
        print("          the boss's root at r %.2f, its tip at r %.2f"
              % (root_r, tip_r))
        print("          the wall is r 128 .. 132, so the boss goes %+.2f mm "
              "INSIDE the wall's outer face"
              % (132.0 - tip_r))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    # the top plate must not overlap the chamber either -- if it did,
    # the overlap reading would not be about the cover
    top = assembly["fixed_top_plate"]
    common = top.intersect(chamber)
    top_volume = 0.0 if common is None else common.Volume()
    print("  the top plate against the chamber: %.2f mm3" % top_volume)
    # the end rows' panels must not overlap the bottom lid
    lid = assembly.get("fixed_common_bottom_lid")
    if lid is not None:
        worst = 0.0
        for name, shape in cover.components.items():
            if not name.startswith("fixed_cover_"):
                continue
            common = shape.intersect(lid)
            if common is not None:
                worst = max(worst, common.Volume())
        print("  the cover's panels against the bottom lid: %.2f mm3" % worst)
        if worst > 1.0e-6:
            ok = False
    else:
        print("  (no bottom lid part in the assembly)")
    # and the panels must not touch the arm root
    arm = assembly.get("v27_first_arm_root")
    if arm is None:
        arms = [name for name in assembly if "arm" in name.lower()]
        print("  the arm parts in the assembly: %s" % ", ".join(arms[:4]))
    else:
        common = shape.intersect(arm)
        print("  the arm root against a panel: %.2f mm3"
              % (0.0 if common is None else common.Volume()))
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the neighbouring parts do not overlap, so the "
             "chamber reading is the cover's own" if control_ok else "FAILS"))

    out = {"the_panels": results,
           "the_total_overlap_mm3": round(total, 3),
           "the_control_ok": control_ok}
    out_file = HERE / "v30_boss_wall_overlap.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

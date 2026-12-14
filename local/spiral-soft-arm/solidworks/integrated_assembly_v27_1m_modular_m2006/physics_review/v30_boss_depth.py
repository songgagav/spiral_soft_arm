"""HOW DEEP MAY THE MACHINE-SIDE NUT BOSS BE?

**WHY THIS QUESTION IS NOW DECIDED BY GEOMETRY, NOT BY PREFERENCE.**

Scheme B puts the M3 nylon lock nut in a boss on the chamber wall's
inner face.  The boss is a tube with a hexagonal pocket for the nut,
and it stands **inward** from the wall's inner face -- which is
**where the motors are**.

**The nut is 2.4 mm thick**, so the pocket needs **2.8 mm** of depth
(2.4 plus a little clearance).  The boss's **depth** is that pocket
plus the material that carries the screw.  And **every extra
millimetre of depth is a millimetre closer to a motor.**

**SO THE MAXIMUM USEFUL DEPTH IS A MEASUREMENT, NOT A CHOICE.**
This module sweeps the boss's depth and finds the largest one that
clears every motor, on the **v30's own geometry** (chamber inner
radius 138.0) and at the **+-25 mm** offset.

**AND IT ALSO CHECKS THE OTHER WAY ROUND:** the screw has to reach
through the wall and into the nut.  So the boss's depth cannot be
less than the nut's thickness, or the nut cannot be pushed all the way
in and the screw cannot reach it.

**THE NEGATIVE CONTROL: a boss at a motor's own axis must clash, and
the swept depth must actually change the clash.**  If every depth
cleared, the sweep would be blind.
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
import v30_machine_contract as vmc  # noqa: E402

THE_WALL_ROWS = (-84.0, -76.0)
THE_BOSS_OD = 10.0
THE_WALL_OVERLAP = 0.6
#: THE **NUT's **OWN **THICKNESS**, mm *** **-- **THE **POCKET **CANNOT **BE
#: *** **SHALLOWER **THAN **THE **NUT**, *** **OR **THE **SCREW **CANNOT **REACH **IT**.
THE_NUT_THICKNESS = 2.4
#: THE **DEPTHS **SWEPT**, mm.
THE_DEPTHS = (2.8, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5)


def _the_boss(azimuth_deg: float, z_mm: float, wall_inner_r: float,
              depth_mm: float) -> cq.Shape:
    radial = (math.cos(math.radians(azimuth_deg)),
              math.sin(math.radians(azimuth_deg)), 0.0)
    inward = (-radial[0], -radial[1], 0.0)
    root = (wall_inner_r * radial[0], wall_inner_r * radial[1], z_mm)
    boss = cq.Solid.makeCylinder(
        THE_BOSS_OD / 2.0, depth_mm + THE_WALL_OVERLAP,
        cq.Vector(*root), cq.Vector(*inward))
    hex_circumradius = (5.5 + 0.2) / 2.0 / math.cos(math.radians(30.0))
    pocket = cq.Workplane(
        cq.Plane(origin=cq.Vector(root[0] + inward[0] * THE_WALL_OVERLAP,
                                  root[1] + inward[1] * THE_WALL_OVERLAP,
                                  z_mm),
                 xDir=cq.Vector(-radial[1], radial[0], 0.0),
                 normal=cq.Vector(*inward))
    ).polygon(6, diameter=hex_circumradius * 2.0) \
        .extrude(THE_NUT_THICKNESS + 0.4).val()
    return boss.cut(pocket).clean()


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    cover = root_cover.build_root_cover(contract)

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components
    motors = {name: shape for name, shape in assembly.items()
              if name.startswith("removable_motor_")
              and not name.endswith("_plate")
              and "_cross_pin" not in name
              and "_cradle" not in name}
    wall_inner = float(contract.integration["chamber_inner_radius_mm"])

    print("=== THE v30's CHAMBER ===")
    print("  the wall's inner face: r %.1f" % wall_inner)
    offsets = contract.integration["root_cover"][
        "panel_fastener_tangent_offsets_mm"]
    print("  the cover's tangent offset: %s" % (offsets,))
    print()

    print("=== THE BOSS's DEPTH, SWEPT ===")
    print("  (the nut is %.1f mm thick, so the pocket needs at least "
          "%.1f mm)" % (THE_NUT_THICKNESS, THE_NUT_THICKNESS + 0.4))
    results = []
    for depth in THE_DEPTHS:
        worst = 0.0
        n_clash = 0
        for boss in cover.nut_bosses:
            if boss["the_row_z_mm"] not in THE_WALL_ROWS:
                continue
            point = boss["the_axis_point"]
            azimuth = math.degrees(math.atan2(point[1], point[0]))
            shape = _the_boss(azimuth, point[2], wall_inner, depth)
            for name, motor in motors.items():
                try:
                    common = motor.intersect(shape)
                except Exception:
                    continue
                if common is None:
                    continue
                volume = common.Volume()
                if volume > 1.0e-6:
                    n_clash += 1
                worst = max(worst, volume)
        results.append({"the_depth_mm": depth,
                        "the_worst_mm3": round(worst, 3),
                        "the_n_clashing": n_clash})
        mark = "  <-- CLEARS" if worst <= 1.0e-6 else ""
        print("  the depth %5.2f mm : %2d positions clash, the worst "
              "%9.2f mm3%s" % (depth, n_clash, worst, mark))
    print()

    print("=== THE VERDICT ===")
    clearing = [item for item in results if item["the_worst_mm3"] <= 1.0e-6]
    usable = [item for item in clearing
              if item["the_depth_mm"] >= THE_NUT_THICKNESS + 0.4]
    if usable:
        deepest = max(item["the_depth_mm"] for item in usable)
        print("  the deepest boss that clears every motor AND holds the "
              "nut: %.2f mm" % deepest)
        print("  so the boss's depth must be between %.2f and %.2f mm"
              % (THE_NUT_THICKNESS + 0.4, deepest))
    elif clearing:
        print("  *** THE ONLY CLEARING DEPTHS ARE TOO SHALLOW **FOR **THE **NUT")
    else:
        print("  *** NO DEPTH CLEARS EVERY MOTOR")
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    for name, motor in motors.items():
        slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.4) \
            .translate((0.0, 0.0, THE_WALL_ROWS[0])).val()
        common = motor.intersect(slab)
        if common is None:
            continue
        centre = common.Center()
        azimuth = math.degrees(math.atan2(centre.y, centre.x))
        shape = _the_boss(azimuth, THE_WALL_ROWS[0], wall_inner, 6.5)
        try:
            hit = motor.intersect(shape)
        except Exception:
            hit = None
        volume = 0.0 if hit is None else hit.Volume()
        print("  a 6.5 mm boss at %s's own axis (%.1f deg) clashes by "
              "%.1f mm3" % (name, azimuth, volume))
        if volume <= 1.0e-6:
            ok = False
        # *** AND **THE **DEPTH **MUST **ACTUALLY **CHANGE **THE **CLASH** *** **AND
        # *** **IT **MUST **BE **MEASURED **AT **A **PLACE **WHERE **THERE
        # *** **IS **A **CLASH** *** **-- **AND **THE **FIRST **VERSION
        # *** **COMPARED **THE **SWEEP's **OWN **WORST **AT **TWO **DEPTHS**
        # *** **AND **THE **SWEEP **CLEARS **AT **EVERY **DEPTH**, *** **SO
        # *** **IT **COMPARED **ZERO **AGAINST **ZERO **AND **THE
        # *** **CONTROL **COULD **NOT **FIRE** *** *** *** *** ***.
        depths = []
        for depth in (3.0, 6.5, 7.5):
            probe = _the_boss(azimuth, THE_WALL_ROWS[0], wall_inner, depth)
            try:
                clash = motor.intersect(probe)
            except Exception:
                clash = None
            depths.append(0.0 if clash is None else clash.Volume())
        if not depths[0] or not depths[-1]:
            print("     the depth does NOT change the clash at %s's axis "
                  "(%.2f at 3.0 mm, %.2f at 7.5 mm) -- so the depth is not "
                  "what the reading sees" % (name, depths[0], depths[-1]))
            ok = False
        elif depths[0] == depths[-1]:
            print("     the depth does NOT change the clash at %s's axis "
                  "(%.2f at 3.0 mm, %.2f at 7.5 mm)"
                  % (name, depths[0], depths[-1]))
            ok = False
        else:
            print("     the depth changes the clash at %s's axis: "
                  "%.2f -> %.2f mm3" % (name, depths[0], depths[-1]))
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the sweep sees a boss that is really in the way, "
             "and the depth is what moves it" if control_ok else "FAILS"))

    out = {"the_sweep": results,
           "the_wall_inner_r": wall_inner,
           "the_nut_thickness_mm": THE_NUT_THICKNESS,
           "the_control_ok": control_ok}
    out_file = HERE / "v30_boss_depth.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

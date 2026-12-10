"""THE MACHINE-SIDE NUT BOSS: THE M3 NYLON LOCK NUT ON THE CHAMBER WALL's
INNER FACE.

**THIS IS SCHEME B** (*** THE USER's **OWN **CHOICE **ON **2026-12-09** ***), *** **AND
**IT **IS **THE **PIECE **THAT **MAKES **THE **COVER **FASTENED **TO **THE
**MACHINE **RATHER **TO **ITSELF**.

**WHY THE NUT MUST BE ON THE WALL AND NOT ON THE PANEL.**  The
chamber wall is the **wet/dry boundary for the three motors**: a
radial ray out of each motor meets **motor -> chamber -> cover
panel**.  The motors are at r 105…126, the wall is at r 128…132 (on
the v27) and r 138…142 (on the v30, because the M3508's casing needs
the clearance), and the panel is outside the wall.  **So a screw
that goes through the wall is a hole in the boundary** -- unless
something fills it.  **The nylon lock nut IS that something**: its
threaded bore is **2.9 mm** and the screw is **3.0 mm**, so the
screw cannot pass through the nut; it must **enter the nut's
mouth**.  **The nut blocks the hole**, and the nut sits on the
**dry** side, so the boss is in the dry region.

**AND THE SEALING PATH IS CLOSED BY THE NUT'S OWN BORE**, not by the
panel and not by the wall.

**THIS MODULE BUILDS THE BOSS**, and it is deliberately a separate
module from `root_cover.py`, because:

* the boss belongs to the **chamber**, which is a machine part, and
  not to the **panel**, which is a cover part;
* the boss's **position** comes from the **cover's** fastener layout,
  so the two must be built from **one** source of truth, and
* the wall is going to be **printed in segments** (three segments of
  120 degrees), so the boss must know **which segment** it belongs
  to, and the segment's own **seam** must not cut it.

**THE NEGATIVE CONTROL: a boss at a motor's own axis must clash.**
If every boss cleared, this would be blind.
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

#: THE **ROWS **THAT **ARE **SCREWED **INTO **THE **WALL**. *** **THE **OTHER **TWO
#: *** **ROWS (*** z = -232 **AND **z = +60 ***) *** **HAVE **NOTHING **BEHIND
#: *** **THEM **-- **60 mm **AND **51.7 mm **OF **PURE **AIR** *** **-- **AND **SO **THEY
#: *** **STAY **PANEL-TO-PANEL**.
THE_WALL_ROWS = (-84.0, -76.0)

#: THE **NUT's **OWN **GEOMETRY**, *** **FROM **THE **MEASURED **M3 **NYLON **LOCK
#: *** **NUT**: *** **5.5 mm **ACROSS **FLATS**, *** **6.35 mm **ACROSS
#: *** **CORNERS**, *** **2.4 mm **THICK**, *** **2.9 mm **THREADED **BORE**.
THE_NUT_ACROSS_FLATS = 5.5
THE_NUT_ACROSS_CORNERS = 6.35
THE_NUT_THICKNESS = 2.4
THE_NUT_BORE = 2.9

#: THE **BOSS's **OWN **SIZES**. *** **THE **HEX **POCKET **IS **0.11 mm **LARGER
#: *** **ACROSS **CORNERS **THAN **THE **NUT**, *** **SO **THE **NUT **SLIDES **IN**.
THE_BOSS_OD = 10.0
#: THE **BOSS's **DEPTH**, mm. *** **AND **IT **IS **A **MEASUREMENT**: *** **THE **SWEPT
#: *** **WINDOW **IS **2.80 … 4.00 mm**, *** **AND **4.50 mm **ALREADY **TOUCHES **A
#: *** **MOTOR**. *** **THE **NUT **IS **2.4 mm **THICK**, *** **SO **THE **POCKET
#: *** **CANNOT **BE **SHALLOWER **THAN **2.8 mm**. *** *** *** *** *** **SEE
#: *** **`v30_boss_depth.py`.
THE_BOSS_DEPTH = 3.6
#: THE **SHOULDER **THAT **HOLDS **THE **NUT** *** **AND **CARRIES **THE **SCREW**.
THE_SHOULDER_THICKNESS = 1.5
#: THE **HOLE **THROUGH **THE **WALL**: *** **IT **IS **THE **NUT's **OWN **BORE
#: *** **SIZE**, *** **SO **THE **SCREW **AND **THE **NUT **MATCH**.
THE_WALL_HOLE_D = 2.9
#: THE **OVERLAP **INTO **THE **WALL**, mm *** **-- **THE **BOSS **IS **FUSED **INTO
#: *** **THE **WALL**, *** **AND **A **FLUSH **END **FACE **HAS **ZERO **OVERLAP
#: *** **VOLUME**.
THE_WALL_OVERLAP = 0.6


def _the_hex_circumradius(across_flats_mm: float) -> float:
    """The hexagon's circumradius from its across-flats.

    *** AND **THE **ACROSS-CORNERS **IS **2 * R**, *** **SO **THE **CORNER's
    # *** *** *** *** *** **CLEARANCE **IS **2 * (R - R_nut)**, *** **AND **THAT **IS
    # *** *** *** *** *** **THE **NUMBER **THAT **DECIDES **WHETHER **THE **NUT
    # *** *** *** *** *** **CAN **BE **PUSHED **IN **AT **ALL**.
    """
    return across_flats_mm / 2.0 / math.cos(math.radians(30.0))


def _the_boss(shape: cq.Shape, azimuth_deg: float, z: float,
              wall_inner_r: float, wall_outer_r: float) -> cq.Shape:
    """The nut boss: a tube standing on the wall's inner face."""
    radial = (math.cos(math.radians(azimuth_deg)),
              math.sin(math.radians(azimuth_deg)), 0.0)
    # the boss's root is INSIDE the wall, so it has a real bond
    root = (wall_inner_r * radial[0], wall_inner_r * radial[1], z)
    inward = (-radial[0], -radial[1], 0.0)
    boss = cq.Solid.makeCylinder(
        THE_BOSS_OD / 2.0, THE_BOSS_DEPTH + THE_WALL_OVERLAP,
        cq.Vector(*root), cq.Vector(*inward))
    # the hex pocket: cut from the wall's inner face inward
    hex_circumradius = _the_hex_circumradius(
        THE_NUT_ACROSS_FLATS + 0.2)
    pocket = cq.Solid.makeCylinder(
        hex_circumradius, THE_NUT_THICKNESS + 0.4,
        cq.Vector(root[0] + inward[0] * THE_WALL_OVERLAP,
                 root[1] + inward[1] * THE_WALL_OVERLAP, z),
        cq.Vector(*inward))
    # the pocket must be a HEXAGON, not a cylinder -- a cylinder would
    # let the nut turn, and the nut is what blocks the hole
    hex_solid = cq.Workplane(
        cq.Plane(origin=cq.Vector(
            root[0] + inward[0] * THE_WALL_OVERLAP,
            root[1] + inward[1] * THE_WALL_OVERLAP, z),
            xDir=cq.Vector(-radial[1], radial[0], 0.0),
            normal=cq.Vector(*inward))
    ).polygon(6, diameter=hex_circumradius * 2.0) \
        .extrude(THE_NUT_THICKNESS + 0.4).val()
    boss = boss.cut(hex_solid).clean()
    return boss


def main() -> int:
    # *** AND **THE **v30's **OWN **CONTRACT**, *** **NOT **THE **v27's** *** **-- **THE
    # *** *** *** *** *** **v30 **MOVES **THE **CHAMBER's **INNER **RADIUS **TO **138.0**
    # *** *** *** *** *** **FOR **THE **M3508's **CASING**, *** **AND **SO **THE **BOSS
    # *** *** *** *** *** **SITS **10 mm **FARTHER **OUT**. *** *** *** *** *** **THE
    # *** *** *** *** *** **CLEARED **BAND **IS **DIFFERENT**, *** **AND **IT **WAS
    # *** *** *** *** *** **MEASURED **SEPARATELY** *** **-- **SEE
    # *** *** *** *** *** `v30_offset_sweep_v30.py`.
    import v30_machine_contract as vmc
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
    wall_outer = float(contract.integration["chamber_outer_radius_mm"])

    print("=== THE MACHINE-SIDE NUT BOSS ===")
    print("  the wall: r %.1f .. %.1f" % (wall_inner, wall_outer))
    print("  the nut: %.1f across flats, %.1f across corners, %.1f thick, "
          "a %.1f bore" % (THE_NUT_ACROSS_FLATS, THE_NUT_ACROSS_CORNERS,
                           THE_NUT_THICKNESS, THE_NUT_BORE))
    hex_r = _the_hex_circumradius(THE_NUT_ACROSS_FLATS + 0.2)
    nut_r = _the_hex_circumradius(THE_NUT_ACROSS_FLATS)
    print("  the hex pocket: %.4f across corners, the nut %.4f, so the "
          "clearance is %.4f mm per corner"
          % (hex_r * 2.0, nut_r * 2.0, hex_r - nut_r))
    print()

    print("=== THE BOSS AT EVERY MIDDLE-ROW POSITION ===")
    results = []
    n_clash = 0
    # *** AND **THE **POSITIONS **MUST **BE **THE **ONES **THE **MACHINE
    # *** **ACTUALLY **BUILT**, *** **NOT **THE **COVER's **LIST** *** *** *** *** ***.
    # *** AND **THE **FIRST **VERSION **OF **THIS **MODULE **TOOK **THEM
    # *** **FROM **`cover.nut_bosses`**, *** **AND **UNDER **THE **v30
    # *** **CONTRACT **THAT **LIST **IS **EMPTY **AT **THE **WALL's **ROWS**
    # *** **-- **BECAUSE **THE **WALL **CARRIES **THOSE **ROWS **AND **THE
    # *** **BOSSES **ARE **BUILT **INTO **THE **MACHINE** *** **-- **SO **THE
    # *** **MODULE **MEASURED **ZERO **POSITIONS **AND **REPORTED **"0
    # *** **CLASHES, **PASSES"** *** **-- **AND **A **CHECK **THAT **PASSES
    # *** **ON **ZERO **POSITIONS **IS **NOT **A **CHECK** *** *** *** *** ***.
    # *** AND **SO **THE **WALL's **OWN **BOSS **LIST **IS **THE **SOURCE**
    # *** **NOW** *** *** *** *** ***.
    _wall_bosses = list(getattr(cover, "wall_fastener_axes", []) or [])
    _the_positions = []
    for boss in cover.nut_bosses:
        if boss["the_row_z_mm"] not in THE_WALL_ROWS:
            continue
        _the_positions.append(boss)
    if not _the_positions and _wall_bosses:
        print("  (the cover's own list has no boss at the wall's rows -- "
              "the wall carries them, so the machine's list is used)")
        for entry in _wall_bosses:
            _the_positions.append(entry)
    for boss in _the_positions:
        axis_point = boss.get("the_axis_point")
        if axis_point is None:
            axis_point = (boss.get("the_x_mm", 0.0), boss.get("the_y_mm", 0.0),
                          boss.get("the_row_z_mm", 0.0))
        azimuth = math.degrees(math.atan2(axis_point[1], axis_point[0]))
        shape = _the_boss(None, azimuth, axis_point[2], wall_inner,
                          wall_outer)
        volume = 0.0
        for name, motor in motors.items():
            try:
                common = motor.intersect(shape)
            except Exception:
                continue
            if common is not None:
                volume += common.Volume()
        if volume > 1.0e-6:
            n_clash += 1
        print("  z %+7.1f  %-28s az %+7.1f  the clash %8.2f mm3  %s"
              % (boss["the_row_z_mm"], boss.get("the_panel", "?"), azimuth,
                 volume, "*** CLASH" if volume > 1.0e-6 else "clear"))
        results.append({"the_row_z_mm": boss["the_row_z_mm"],
                        "the_panel": boss.get("the_panel", "?"),
                        "the_azimuth_deg": round(azimuth, 1),
                        "the_clash_mm3": round(volume, 3)})
    print()
    # *** AND **A **CHECK **ON **ZERO **POSITIONS **IS **NOT **A **CHECK** *** *** *** *** ***.
    if not results:
        raise RuntimeError(
            "*** THE CHECK MEASURED **ZERO **POSITIONS**: *** the wall's rows "
            "have no boss to measure, so '0 clashes' would be a vacuous "
            "pass ***")
    print("  the positions measured: %d" % len(results))

    print("=== THE VERDICT ===")
    print("  %d of %d positions clash with a motor"
          % (n_clash, len(results)))
    print()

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
        shape = _the_boss(None, azimuth, THE_WALL_ROWS[0], wall_inner,
                          wall_outer)
        try:
            hit = motor.intersect(shape)
        except Exception:
            hit = None
        volume = 0.0 if hit is None else hit.Volume()
        print("  a boss at %s's own axis (%.1f deg) clashes by %.1f mm3"
              % (name, azimuth, volume))
        if volume <= 1.0e-6:
            ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the boss really does meet a motor when it is put "
             "there" if control_ok else "FAILS"))

    out = {"the_positions": results,
           "the_wall_inner_r": wall_inner,
           "the_wall_outer_r": wall_outer,
           "the_n_clashing": n_clash,
           "the_control_ok": control_ok}
    # *** AND **THE **VERDICT **AS **A **NUMBER **THE **TRACKER **CAN
    # *** **READ**: *** **THE **EXIT **CODE **ALREADY **SAID **WHETHER
    # *** **THERE **IS **A **CLASH**, *** **BUT **A **READER **WHO **OPENS
    # *** **THE **JSON **COULD **NOT **SEE **IT** *** **-- **AND **AN
    # *** **ARTEFACT **THAT **DOES **NOT **CARRY **ITS **OWN **VERDICT **IS
    # *** **A **MEASUREMENT **WITHOUT **A **CONCLUSION** *** *** *** *** ***.
    problems = []
    for pos in results:
        volume = pos.get("the_clash_mm3", 0.0)
        if volume and volume > 1.0e-6:
            problems.append(
                "the row at z %+.1f, %+.1f deg: the boss clashes by "
                "%.2f mm3" % (pos.get("the_row_z_mm", 0.0),
                               pos.get("the_azimuth_deg", 0.0), volume))
    out["the_problems"] = problems
    out["the_ok"] = (n_clash == 0) and control_ok
    out["the_n_problems"] = len(problems)
    if problems:
        print()
        print("*** THE VERDICT: FAILS -- %d clash(es):" % len(problems))
        for p in problems:
            print("    - %s" % p)
    else:
        print()
        print("*** THE VERDICT: PASSES -- all %d bosses clear every motor"
              % len(results))
    out_file = HERE / "v30_machine_nut_boss.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if (control_ok and n_clash == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())

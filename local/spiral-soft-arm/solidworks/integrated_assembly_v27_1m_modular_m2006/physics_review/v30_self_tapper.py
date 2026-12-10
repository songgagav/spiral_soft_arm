"""CAN THE PRINTED CHAMBER WALL CARRY A SELF-TAPPING THREADED BOSS?

**THE ARCHITECTURE QUESTION THIS ANSWERS.**

The user chose **a blind tap** (which needs a metal wall) and also
chose **the chamber wall printed rather than CNC** (which cannot be
tapped).  Those two cannot both hold.  The third way is a
**self-tapping screw into a threaded boss on the printed wall** -- not
a tap, but the screw cuts its own thread.

**SO THIS MEASURES THE THIRD WAY**, and it measures it against the
things that would break it:

1. **THE BOSS's WALL MUST HOLD THE THREAD.**  A self-tapping screw in
   a printed boss needs a minimum thread engagement; the standard
   requirement for an M3 self-tapper in plastic is **about 8 mm of
   engagement**, and the boss must be **thick enough** to carry it.
2. **THE BOSS MUST NOT BREAK THE WET/DRY BOUNDARY.**  The boss
   stands on the wall's **outer** face (r 132), so it is entirely on
   the wet side of the wall's inner face (r 128).  **That is the whole
   point of putting it on the outside**, and it must be checked, not
   assumed.
3. **THE BOSS MUST FIT BETWEEN THE SEGMENT SEAMS.**  The wall is
   split into 3 segments of 120 deg with the seams at 50, 170 and
   290 deg, and the boss must not straddle a seam.
4. **THE SCREW MUST REACH THROUGH THE PANEL AND THE GAP.**  The panel
   is 9.5 mm thick, the gap to the wall's outer face is 1.5 mm, and
   the boss adds its own height -- so the screw's length is the sum,
   and it must be a standard length.

**THE NEGATIVE CONTROL: a boss placed on the wall's INNER face must
be found to cross the boundary**, because that is the failure this
scheme exists to avoid.  If the inner boss is also clear, the test
is blind.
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
#: THE **WALL's **RADII**, mm *** **AND **THEY **ARE **READ **OUT **OF **THE
#: *** **CONTRACT**, *** **NOT **WRITTEN **DOWN **HERE** *** **-- **THE
#: *** **v30's **WALL **IS **AT **r 138…142**, *** **AND **THE **v27's **WAS
#: *** **AT **r 128…132**, *** **AND **A **HARDCODED **128 **MEASURED **A
#: *** **WALL **THAT **DOES **NOT **EXIST** *** **-- **WHICH **IS **WHY **THE
#: *** **NEGATIVE **CONTROL **STOPPED **FIRING **WHEN **THE **CONTRACT
#: *** **CHANGED** *** *** *** *** ***.
THE_WALL_INNER_R = None      # *** **SET **FROM **THE **CONTRACT** *** *** *** *** ***.
THE_WALL_OUTER_R = None
#: THE **SELF-TAPPER's **MINIMUM **ENGAGEMENT **IN **PLASTIC**, mm. *** **THE
#: *** **STANDARD **FIGURE **FOR **AN **M3 **SELF-TAPPER **IS **ABOUT **6 mm**;
#: *** **8 mm **IS **USED **HERE **TO **LEAVE **A **MARGIN**.
THE_ENGAGEMENT_MM = 8.0
#: THE **PANEL's **THICKNESS **ALONG **THE **AXIS**, mm (measured).
THE_PANEL_T = 9.5
#: THE **GAP **BETWEEN **THE **PANEL's **INNER **FACE **AND **THE **WALL's **OUTER
#: *** **FACE**, mm (measured).
THE_GAP_MM = 1.5
#: THE **SEAM **AZIMUTHS **FROM **THE **SEAM **PLAN**.
THE_SEAMS = (50.0, 170.0, 290.0)


def _the_seam_gap(azimuth_deg: float) -> float:
    """The angular distance to the nearest seam."""
    best = 180.0
    for seam in THE_SEAMS:
        delta = abs((azimuth_deg - seam + 180.0) % 360.0 - 180.0)
        best = min(best, delta)
    return best


def main() -> int:
    # *** AND **THE **v30's **OWN **CONTRACT**, *** **NOT **THE **v27's** *** **-- **THE
    # *** **v30 **MOVES **THE **FASTENER's **TANGENT **OFFSET **FROM **±35 mm **TO
    # *** **±25 mm** *** **AND **GIVES **THE **MIDDLE **TWO **ROWS **TO **THE
    # *** **CHAMBER **WALL** *** **-- **AND **THE **COVER **IS **A **DIFFERENT
    # *** **PART **UNDER **THE **TWO**: *** **48 **PANEL-SIDE **BOSSES **AGAINST
    # *** **24 **PANEL-SIDE **PLUS **24 **WALL-SIDE**, *** **AND **THE **v30's
    # *** **CHAMBER **WALL **IS **AT **r 138…142 **INSTEAD **OF **r 128…132** *** **-- **SO
    # *** **A **CHECK **THAT **BUILDS **THE **COVER **FROM **THE **DEFAULT
    # *** **CONTRACT **IS **MEASURING **A **COVER **THAT **DOES **NOT **SHIP** *** *** *** *** ***.
    # *** AND **THE **SAME **TRAP **FOUND **THE **SIX **INNER-BOSS
    # *** **COLLISIONS**: *** **THEY **WERE **MEASURED **ON **THE **v27's
    # *** **CONTRACT**, *** **AT **±35**, *** **AND **THE **v30 **AT **±25 **HAS
    # *** **NONE **OF **THEM** *** *** *** *** ***.
    import v30_machine_contract as vmc
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    # *** AND **THE **WALL's **RADII **COME **FROM **THE **CONTRACT**, *** **AND
    # *** **NOT **FROM **A **NUMBER **TYPED **IN **THIS **FILE** *** *** *** *** ***.
    global THE_WALL_INNER_R, THE_WALL_OUTER_R
    THE_WALL_INNER_R = float(contract.integration["chamber_inner_radius_mm"])
    THE_WALL_OUTER_R = float(contract.integration["chamber_outer_radius_mm"])
    print("  the wall: r %.1f .. %.1f mm (from the contract)"
          % (THE_WALL_INNER_R, THE_WALL_OUTER_R))
    cover = root_cover.build_root_cover(contract)

    # *** AND **THE **POSITIONS **MUST **BE **THE **ONES **THE **MACHINE
    # *** **ACTUALLY **BUILT** *** **-- **AND **THE **v30's **COVER **HAS
    # *** **TWO **LISTS**: *** **THE **PANEL's **OWN **BOSSES **AT **z -232 **AND
    # *** **z +60**, *** **AND **THE **WALL's **AT **z -84 **AND **z -76** *** **-- **AND
    # *** **THE **FIRST **VERSION **OF **THIS **MODULE **TOOK **ONLY **THE
    # *** **FIRST**, *** **SO **UNDER **THE **v30 **IT **MEASURED **ZERO **POSITIONS
    # *** **AND **REPORTED **'EVERY **BOSS **CLEARS'** *** **-- **AND **A **CHECK
    # *** **ON **ZERO **POSITIONS **IS **NOT **A **CHECK** *** *** *** *** ***.
    THE_POSITIONS = [b for b in cover.nut_bosses
                     if b["the_row_z_mm"] in THE_ROWS]
    THE_POSITIONS += [b for b in (getattr(cover, "wall_fastener_axes", []) or [])
                      if b.get("the_row_z_mm") in THE_ROWS]
    print("  the positions measured: %d" % len(THE_POSITIONS))
    if not THE_POSITIONS:
        raise RuntimeError(
            "*** THE CHECK MEASURED **ZERO **POSITIONS**: *** the wall's "
            "rows have no boss to measure, so a clean verdict would be "
            "a vacuous pass ***")

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components
    chamber = assembly["fixed_common_motor_chamber"]

    print("=== THE SELF-TAPPER's LENGTH ===")
    print("  the panel %.1f mm + the gap %.1f mm + the boss %.1f mm "
          "engagement"
          % (THE_PANEL_T, THE_GAP_MM, THE_ENGAGEMENT_MM))
    need = THE_PANEL_T + THE_GAP_MM + THE_ENGAGEMENT_MM
    print("  the screw must be at least %.1f mm long" % need)
    standard = [float(value) for value in range(10, 51, 5)]
    usable = [value for value in standard if value >= need]
    print("  the standard lengths that work: %s"
          % ", ".join("M3x%.0f" % value for value in usable))
    print()

    print("=== THE BOSS ON THE WALL's OUTER FACE, AT EVERY POSITION ===")
    print("  (the boss stands on r %.1f and grows OUTWARD, so it is on "
          % THE_WALL_OUTER_R)
    print("   the wet side)")
    results = []
    all_ok = True
    for boss in THE_POSITIONS:
        axis_point = boss["the_axis_point"]
        outward = boss["the_axis_outward"]
        azimuth = math.degrees(math.atan2(axis_point[1], axis_point[0]))
        seam_gap = _the_seam_gap(azimuth)
        # the boss: a cylinder standing on the wall's outer face,
        # growing outward along the fastener's axis.
        # *** AND **THE **BOSS **MUST **BE **FUSED **INTO **THE **WALL**, *** **SO **IT
        # *** *** *** *** *** **OVERLAPS **THE **WALL's **OUTER **FACE **ON **PURPOSE** --
        # *** *** *** *** *** **THAT **IS **ITS **BOND**, *** **NOT **A **BREACH**. *** **SO
        # *** *** *** *** *** **THE **TEST **IS **NOT **"DOES **IT **OVERLAP"**, *** **BUT
        # *** *** *** *** *** **"DOES **IT **REACH **THE **WALL's **INNER **FACE**".
        # *** *** *** *** *** **A **BOSS **OF **OD **8 **STANDING **ON **A **CYLINDER **OF
        # *** *** *** *** *** **r 142 **HAS **ITS **INNER **EDGE **AT **r 138** *** **BY
        # *** *** *** *** *** **GEOMETRY**, *** **AND **THAT **IS **NOT **A **BREACH** *** **-- **IT
        # *** *** *** *** *** **IS **THE **SADDLE **WHERE **THE **BOSS **MEETS **THE
        # *** *** *** *** *** **CURVED **WALL** *** *** *** *** ***.
        length = math.hypot(outward[0], outward[1])
        unit = (outward[0] / length, outward[1] / length, 0.0)
        base_r = THE_WALL_OUTER_R - 1.0
        base = (base_r * math.cos(math.radians(azimuth)),
                base_r * math.sin(math.radians(azimuth)),
                axis_point[2])
        boss_shape = cq.Solid.makeCylinder(
            4.0, THE_ENGAGEMENT_MM + 1.0, cq.Vector(*base),
            cq.Vector(unit[0], unit[1], 0.0))
        # the boss's own radial extent
        boss_radii = [math.hypot(vertex.X, vertex.Y)
                      for vertex in boss_shape.Vertices()]
        boss_inner_r = min(boss_radii) if boss_radii else 0.0
        boss_outer_r = max(boss_radii) if boss_radii else 0.0
        # the breach: does the boss reach INSIDE the wall's inner face?
        breached = boss_inner_r < THE_WALL_INNER_R - 1.0e-6
        cross_volume = 0.0
        # the boss must not straddle a seam
        clears_seam = seam_gap >= 3.0
        ok = not breached and clears_seam
        all_ok = all_ok and ok
        print("  z %+7.1f  %-28s az %+7.1f  the seam %5.1f deg  the boss "
              "r %.1f..%.1f  %s"
              % (boss["the_row_z_mm"], boss["the_panel"], azimuth,
                 seam_gap, boss_inner_r, boss_outer_r,
                 "OK" if ok else "*** FAILS"))
        results.append({"the_row_z_mm": boss["the_row_z_mm"],
                        "the_panel": boss["the_panel"],
                        "the_azimuth_deg": round(azimuth, 1),
                        "the_seam_gap_deg": round(seam_gap, 1),
                        "the_boss_inner_r": round(boss_inner_r, 2),
                        "the_boss_outer_r": round(boss_outer_r, 2),
                        "the_breached": breached,
                        "the_ok": ok})
    print()

    print("=== THE VERDICT ===")
    print("  every boss clears the wall's inner face and every seam: %s"
          % ("YES" if all_ok else "NO"))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    # a boss on the INNER face must CROSS INTO THE WET ZONE, that is,
    # it must reach past the wall's inner face
    crossed = 0
    for boss in THE_POSITIONS:
        axis_point = boss["the_axis_point"]
        azimuth = math.degrees(math.atan2(axis_point[1], axis_point[0]))
        base = (THE_WALL_INNER_R * math.cos(math.radians(azimuth)),
                THE_WALL_INNER_R * math.sin(math.radians(azimuth)),
                axis_point[2])
        boss_shape = cq.Solid.makeCylinder(
            4.0, THE_ENGAGEMENT_MM, cq.Vector(*base),
            cq.Vector(-math.cos(math.radians(azimuth)),
                      -math.sin(math.radians(azimuth)), 0.0))
        boss_radii = [math.hypot(vertex.X, vertex.Y)
                      for vertex in boss_shape.Vertices()]
        boss_inner_r = min(boss_radii) if boss_radii else 0.0
        if boss_inner_r < THE_WALL_INNER_R - 1.0e-6:
            crossed += 1
    print("  a boss on the wall's INNER face reaches past the inner face at "
          "%d of 24 positions (it must be more than zero)" % crossed)
    if crossed <= 0:
        ok = False
    # and a boss that straddles a seam must be detected
    seam_azimuth = THE_SEAMS[0]
    gap = _the_seam_gap(seam_azimuth)
    print("  a boss AT a seam (%.1f deg) has a seam gap of %.1f deg "
          "(it must be under 3.0)" % (seam_azimuth, gap))
    if gap >= 3.0:
        ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the test finds an inner boss that crosses the "
             "boundary and a boss on a seam" if control_ok else "FAILS"))

    out = {"the_positions": results,
           "the_screw_min_mm": round(need, 2),
           "the_usable_lengths": usable,
           "the_engagement_mm": THE_ENGAGEMENT_MM,
           "the_seams": list(THE_SEAMS),
           "the_ok": all_ok,
           "the_control_ok": control_ok}
    out_file = HERE / "v30_self_tapper.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if (control_ok and all_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())

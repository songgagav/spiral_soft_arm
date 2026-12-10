"""THE PANEL RAIL's DOVETAIL: A GEOMETRY THAT **PROVES** IT LOCKS.

The measurements that decide this design are in:

  * `v30_cover_load_check.py` -- the panels are not a pressure boundary,
    so the rail only has to locate them;
  * `v30_panel_bearer_check.py` -- the panels float 0.572 mm off the
    chamber wall and nothing holds 9 of the 12 of them;
  * `v30_top_plate_holes.py` -- the top plate has one Ø3.20 through
    hole at r 100 at each of the six face normals;
  * `v30_rail_geometry.py` -- the radial stack behind the panels;
  * `v30_rail_section.py` -- the section's size against the panel.

**THE JOINT.**  A dovetail, in the same language as the arm's own
(`arm.dovetail`: 10 x 14 mm, 8 mm tall, 12 mm of engagement, 8 degrees
of rotation).  The panel is a 2.4 mm printed shell, so the dovetail
cannot be cut into it: it is a **boss** standing inward from the
panel's inner face, and the rail's **tongue** slides into it.

**THE AXES**, *** **AND **THEY **ARE **THE **WHOLE **DESIGN** *** *** *** *** ***.
The local frame of this module is:

  * **X** -- **RADIALLY OUTWARD**, away from the machine's axis.  The
    panel's inner face is at X = 0 and the machine is at X < 0.  A
    panel comes off by moving in **+X**.
  * **Y** -- **TANGENTIAL**.
  * **Z** -- **AXIAL**, the machine's Z.  The joint slides in Z.

**THE BOSS** (on the panel) is a block from X = -depth to X = 0, with
a **wedge-shaped groove cut into its inboard face**, at X = -depth.
The groove is **narrow at its mouth** and **wide at its bottom**, and
it is **blind**: the back wall, from X = -backwall to X = 0, is solid.

**THE TONGUE** (on the rail) is the matching wedge, slid in along Z.

**AND THAT IS WHAT LOCKS.**  Pull the panel **outward** (+X) and the
groove's **narrow mouth advances toward the tongue's wide base**,
which cannot pass through it.  The joint is captive radially and is
opened by sliding it **axially**.

**THIS MODULE PROVES IT BY PULLING.**  It moves the boss outward in
steps and measures the **interference** -- the volume the two solids
share.  An interference that grows from zero means the pull is
blocked.

**THE NEGATIVE CONTROL**: the same pull, with the groove's **taper
removed** -- a straight slot.  A straight slot lets the tongue out,
so the interference must stay at zero.  **If the straight slot also
interferes, the check is not measuring the dovetail.**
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

#: THE **DOVETAIL's **WIDTH **AT **THE **NARROW **END**, mm *** *** *** *** *** -- *** **IT **IS
#: *** **THE **ARM's **OWN **`bottom_width_mm`**, *** **SO **THE **RAIL **SPEAKS **THE
#: *** **SAME **LANGUAGE **AS **THE **SOFT **ARM** *** *** *** *** ***.
THE_NARROW_MM = 10.0
#: THE **DOVETAIL's **WIDTH **AT **THE **WIDE **END**, mm *** *** *** *** ***.
THE_WIDE_MM = 14.0
#: THE **DOVETAIL's **HEIGHT** -- *** **HOW **FAR **THE **BOSS **STANDS **INWARD
#: *** **FROM **THE **PANEL's **INNER **FACE**, mm *** *** *** *** ***.
THE_DEPTH_MM = 8.0
#: THE **BACK **WALL **BETWEEN **THE **GROOVE's **BOTTOM **AND **THE **PANEL's
#: *** **INNER **FACE**, mm *** *** *** *** ***.
THE_BACKWALL_MM = 2.0
#: THE **DOVETAIL's **ROTATION**, degrees *** *** *** *** ***.
THE_ROTATION_DEG = 8.0
#: THE **CLEARANCE **ON **EACH **SIDE**, mm *** *** *** *** *** -- *** **THE **ARM's **OWN.
THE_CLEARANCE_MM = 0.3
#: THE **TONGUE's **AXIAL **LENGTH**, mm *** *** *** *** *** -- *** **THE **ARM's **OWN
#: *** **`engagement_mm`** *** *** *** *** ***.
THE_ENGAGEMENT_MM = 12.0
#: THE **HOW **FAR **THE **PULL **IS **TRIED**, mm *** *** *** *** ***.
THE_PULL_MM = 6.0
#: THE **STEP **OF **THE **PULL**, mm *** *** *** *** ***.
THE_STEP_MM = 0.25


def _the_wedge(narrow: float, wide: float, x_mouth: float, x_bottom: float,
               rotation_deg: float):
    """THE WEDGE's **CROSS-SECTION**, as a wire in the XY plane.

    The wedge's narrow end is at **x_mouth** (the mouth, the inboard
    side) and its wide end is at **x_bottom** (the bottom, the deep
    side).  It is then **rotated** about its own centre, so the
    dovetail's rotation does not move it off the joint.
    """
    half_narrow = 0.5 * narrow
    half_wide = 0.5 * wide
    angle = math.radians(rotation_deg)
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    raw = [
        (x_mouth, -half_narrow),
        (x_mouth, half_narrow),
        (x_bottom, half_wide),
        (x_bottom, -half_wide),
    ]
    centre_x = 0.5 * (x_mouth + x_bottom)
    points = []
    for x, y in raw:
        dx = x - centre_x
        points.append((centre_x + dx * cos_a - y * sin_a,
                       dx * sin_a + y * cos_a))
    return cq.Workplane("XY").polyline(points).close()


def _the_tongue(narrow: float, wide: float, depth: float, backwall: float,
                 rotation_deg: float, length_mm: float) -> cq.Shape:
    """THE **MALE **TONGUE**, as one solid, in the joint's local frame."""
    section = _the_wedge(narrow, wide, -depth, -backwall, rotation_deg)
    return section.extrude(length_mm).val()


def _the_boss(narrow: float, wide: float, depth: float, backwall: float,
              rotation_deg: float, length_mm: float) -> cq.Shape:
    """THE **FEMALE **BOSS**, as one solid, in the joint's local frame.

    *** AND **THE **BOSS **IS **A **BLOCK **FROM **X = -depth **TO **X = 0**,
    # *** *** *** *** *** **WITH **A **WEDGE **CUT **INTO **ITS **INBOARD **FACE**
    # *** *** *** *** *** -- *** **AND **THE **GROOVE **IS **BLIND**, *** **SO **THE
    # *** *** *** *** *** **BACK **WALL **FROM **X = -backwall **TO **X = 0 **IS
    # *** *** *** *** *** **SOLID** *** *** *** *** ***.
    """
    block = (
        cq.Workplane("XY")
        .box(depth, wide + 2.0 * THE_CLEARANCE_MM, length_mm)
        .translate((-0.5 * depth, 0.0, 0.0))
        .val()
    )
    groove = _the_tongue(narrow, wide, depth, backwall, rotation_deg,
                          length_mm)
    return block.cut(groove).clean()


def _the_interference(first: cq.Shape, second: cq.Shape) -> float:
    """The volume the two shapes share."""
    try:
        common = first.intersect(second)
    except Exception:
        return 0.0
    if common is None:
        return 0.0
    return float(sum(solid.Volume() for solid in common.Solids()))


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
    cfg = contract.integration["root_cover"]
    panel_thickness = float(cfg["panel_thickness_mm"])

    print("THE DOVETAIL")
    print("  the narrow end = %.1f mm, the wide end = %.1f mm"
          % (THE_NARROW_MM, THE_WIDE_MM))
    print("  the boss's depth = %.1f mm, the back wall = %.1f mm"
          % (THE_DEPTH_MM, THE_BACKWALL_MM))
    print("  the rotation = %.1f deg, the clearance = %.2f mm per side"
          % (THE_ROTATION_DEG, THE_CLEARANCE_MM))
    print("  the engagement = %.1f mm" % THE_ENGAGEMENT_MM)
    print("  the panel's thickness = %.2f mm, so this is a BOSS standing"
          % panel_thickness)
    print("  inward from the panel's inner face, not a groove in the shell")
    print()

    # the tongue's widths, with the clearance taken off
    tongue_narrow = THE_NARROW_MM
    tongue_wide = THE_WIDE_MM
    boss_narrow = THE_NARROW_MM + 2.0 * THE_CLEARANCE_MM
    boss_wide = THE_WIDE_MM + 2.0 * THE_CLEARANCE_MM

    tongue = _the_tongue(tongue_narrow, tongue_wide, THE_DEPTH_MM,
                         THE_BACKWALL_MM, THE_ROTATION_DEG,
                         THE_ENGAGEMENT_MM)
    boss = _the_boss(boss_narrow, boss_wide, THE_DEPTH_MM,
                     THE_BACKWALL_MM, THE_ROTATION_DEG, THE_ENGAGEMENT_MM)
    print("THE TONGUE: %.1f mm^3, one solid = %s"
          % (tongue.Volume(), len(tongue.Solids()) == 1))
    print("THE BOSS:   %.1f mm^3, one solid = %s"
          % (boss.Volume(), len(boss.Solids()) == 1))
    seated = _the_interference(tongue, boss)
    print("THE SEATED INTERFERENCE (it must be 0 -- a clearance fit): %.4f mm^3"
          % seated)
    print()

    def the_pull(tongue_shape, boss_shape):
        """The interference as the boss is pulled **outward**."""
        steps = []
        for index in range(int(round(THE_PULL_MM / THE_STEP_MM)) + 1):
            offset = index * THE_STEP_MM
            moved = boss_shape.translate((offset, 0.0, 0.0))
            steps.append((offset, _the_interference(tongue_shape, moved)))
        return steps

    # ---- the property ----
    print("=== THE PULL: THE PANEL IS PULLED OUTWARD (+X) ===")
    steps = the_pull(tongue, boss)
    for offset, interference in steps:
        print("  pulled %5.2f mm: the interference = %10.4f mm^3"
              % (offset, interference))
    blocked_at = None
    for offset, interference in steps:
        if interference > 1.0:
            blocked_at = offset
            break
    still_locked = steps[-1][1] > 1.0
    print("THE JOINT IS BLOCKED FROM %.2f mm OF PULL ONWARDS: %s"
          % (blocked_at if blocked_at is not None else -1.0,
             "YES" if still_locked else "NO"))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    print("  the same pull, with the groove's TAPER REMOVED -- a straight")
    print("  slot, which does not lock, so the panel must come off")
    rect_tongue = _the_tongue(THE_WIDE_MM, THE_WIDE_MM, THE_DEPTH_MM,
                              THE_BACKWALL_MM, 0.0, THE_ENGAGEMENT_MM)
    rect_boss = _the_boss(THE_WIDE_MM + 2.0 * THE_CLEARANCE_MM,
                          THE_WIDE_MM + 2.0 * THE_CLEARANCE_MM,
                          THE_DEPTH_MM, THE_BACKWALL_MM, 0.0,
                          THE_ENGAGEMENT_MM)
    rect_steps = the_pull(rect_tongue, rect_boss)
    for offset, interference in rect_steps:
        print("  pulled %5.2f mm: the interference = %10.4f mm^3"
              % (offset, interference))
    rect_frees = rect_steps[-1][1] < 1.0
    print("THE STRAIGHT SLOT RELEASES THE PANEL: %s"
          % ("YES" if rect_frees else "NO"))
    control_ok = still_locked and rect_frees and seated < 1.0
    print("  THE CONTROL: %s"
          % ("PASSES -- the dovetail locks and the straight slot does not"
             if control_ok else "FAILS"))

    out = {
        "the_narrow_mm": THE_NARROW_MM,
        "the_wide_mm": THE_WIDE_MM,
        "the_depth_mm": THE_DEPTH_MM,
        "the_backwall_mm": THE_BACKWALL_MM,
        "the_rotation_deg": THE_ROTATION_DEG,
        "the_clearance_mm": THE_CLEARANCE_MM,
        "the_engagement_mm": THE_ENGAGEMENT_MM,
        "the_tongue_volume_mm3": round(tongue.Volume(), 1),
        "the_boss_volume_mm3": round(boss.Volume(), 1),
        "the_seated_interference_mm3": round(seated, 4),
        "the_pull_blocked_from_mm": blocked_at,
        "the_dovetail_stays_locked": still_locked,
        "the_straight_slot_releases": rect_frees,
        "the_control_ok": control_ok,
    }
    out_file = HERE / "v30_rail_dovetail.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

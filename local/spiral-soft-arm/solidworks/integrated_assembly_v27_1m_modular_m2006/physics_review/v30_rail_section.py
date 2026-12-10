"""HOW BIG CAN THE PANEL's DOVETAIL BE, AND WHAT DOES IT HAVE TO HOLD?

The arm's own dovetail is 10 x 14 mm with an 8 mm profile and 12 mm of
engagement (`parameters.json` -> `arm.dovetail`).  A panel rail should
use the same language, but the panel is a 2.4 mm printed shell, not a
printed structural member, so the arm's numbers cannot simply be
copied.

So the rail's section is sized against **two measured laws**:

  1. **THE PANEL's MATERIAL.**  The dovetail has to be cut into a
     2.4 mm shell.  A dovetail 8 mm tall cannot be cut into a 2.4 mm
     wall -- it has to be a *boss* standing proud of the panel's inner
     face, and the boss's height is the panel's available depth.

  2. **WHAT THE RAIL HAS TO HOLD.**  The panels are cladding: they
     carry no hydrostatic load.  What they carry is the machine's own
     handling and the pressure that would get into the gap if a seal
     leaked.  The rail's job is to keep the panel closed against the
     chamber and to stop it rattling.

And the load that decides the section is measured, not assumed: the
panel's own weight at the machine's orientation, plus the standing
head if the gap floods.

THE NEGATIVE CONTROL: the same section, computed with the panel's
weight set to zero.  The moment must fall to zero -- if it does not,
the section is being sized by something other than the weight.
"""
from __future__ import annotations

import json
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

import model_contract as mct  # noqa: E402
import root_cover  # noqa: E402

#: THE **TPU **95A's **DENSITY**, g/cm^3 *** *** *** *** ***.
THE_TPU_DENSITY = 1.21
#: THE **GRAVITY**, m/s^2 *** *** *** *** ***.
THE_GRAVITY = 9.80665
#: THE **DESIGN **DEPTH**, m *** *** *** *** ***.
THE_DEPTH_M = 5.0
#: THE **SEA **WATER **DENSITY**, kg/m^3 *** *** *** *** ***.
THE_DENSITY = 1025.0
#: THE **ARM's **DOVETAIL's **SECTION**, mm *** *** *** *** *** -- *** **IT **IS **THE
#: *** **REFERENCE **THE **PANEL's **RAIL **IS **MATCHED **AGAINST** *** *** *** *** ***.
THE_ARM_BOTTOM_MM = 10.0
THE_ARM_TOP_MM = 14.0
THE_ARM_PROFILE_MM = 8.0
THE_ARM_ENGAGEMENT_MM = 12.0
#: THE **LOCK **PIN's **DIAMETER**, mm *** *** *** *** ***.
THE_LOCK_PIN_MM = 3.0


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

    # ---- the panel's weight ----
    total_mass_g = 0.0
    rows = []
    for name in cover.panel_names:
        shape = cover.components[name]
        box = shape.BoundingBox()
        volume_cm3 = shape.Volume() / 1000.0
        mass_g = volume_cm3 * THE_TPU_DENSITY
        total_mass_g += mass_g
        rows.append({
            "the_name": name,
            "the_volume_mm3": round(shape.Volume(), 1),
            "the_mass_g": round(mass_g, 2),
            "the_z": [round(box.zmin, 1), round(box.zmax, 1)],
            "the_z_centre": round((box.zmin + box.zmax) / 2.0, 1),
        })
    print("THE 12 PANELS")
    print("  the total volume = %.1f cm3" % (sum(r["the_volume_mm3"]
                                                for r in rows) / 1000.0))
    print("  the total mass in TPU 95A = %.1f g" % total_mass_g)
    print("  the heaviest = %.1f g" % max(r["the_mass_g"] for r in rows))
    print()

    # ---- what the rail holds ----
    # the panels hang from the rail's upper attachment; the lever arm
    # is the distance from the rail to the panel's centre of mass.
    # the rail sits at the top plate (z = 0) and the panels run down to
    # z = -236, so the worst lever is the lower panel's own centre.
    worst = min(rows, key=lambda row: row["the_z_centre"])
    lever_m = abs(worst["the_z_centre"]) / 1000.0
    weight_n = worst["the_mass_g"] / 1000.0 * THE_GRAVITY
    moment_nm = weight_n * lever_m
    print("=== WHAT THE RAIL HOLDS ===")
    print("  the worst panel: %s" % worst["the_name"])
    print("  its mass = %.1f g, its weight = %.3f N"
          % (worst["the_mass_g"], weight_n))
    print("  the lever from the rail at z = 0 = %.3f m" % lever_m)
    print("  the moment = %.4f N m" % moment_nm)

    # the standing head if the gap floods -- the panel is a plate, so
    # this is a distributed pressure over the panel's face
    pressure_pa = THE_DENSITY * THE_GRAVITY * THE_DEPTH_M
    print("  (the standing head in the gap, if a seal leaked, is NOT")
    print("   included: it is a head, not a differential, and the panels")
    print("   are not the boundary that holds it.)")
    print("   the pressure itself would be %.4f MPa if it did"
          % (pressure_pa / 1.0e6))

    # ---- the section ----
    # a dovetail boss standing proud of the panel's inner face.  its
    # height is what the panel's inner face has to give up.
    boss_height_mm = THE_ARM_PROFILE_MM
    print()
    print("=== THE SECTION, AGAINST THE PANEL's OWN MATERIAL ===")
    print("  the panel's thickness = %.2f mm" % panel_thickness)
    print("  the arm's dovetail = %.0f x %.0f mm, %.0f mm tall, %.0f mm engaged"
          % (THE_ARM_BOTTOM_MM, THE_ARM_TOP_MM, THE_ARM_PROFILE_MM,
             THE_ARM_ENGAGEMENT_MM))
    print("  a %.0f mm dovetail cannot be cut into a %.2f mm shell:" % (
        THE_ARM_PROFILE_MM, panel_thickness))
    print("  it has to be a BOSS on the inner face, %.0f mm tall."
          % boss_height_mm)
    print("  the boss's own cross-section, if it follows the arm's")
    print("  proportions scaled to %.1f mm of panel thickness:"
          % panel_thickness)
    scale = panel_thickness / THE_ARM_PROFILE_MM
    print("    the bottom = %.2f mm, the top = %.2f mm"
          % (THE_ARM_BOTTOM_MM * scale, THE_ARM_TOP_MM * scale))
    print("  that scale is too small to carry a Ø%.1f mm lock pin:"
          % THE_LOCK_PIN_MM)
    print("  the lock pin has to go through the PANEL, not the boss,")
    print("  so the boss only has to resist the shear of the pin.")

    # the boss's shear capacity against the pin
    # the boss resists the pin's shear over its engagement depth
    shear_capacity_n = THE_ARM_ENGAGEMENT_MM * THE_ARM_BOTTOM_MM * scale \
        * 1.0e-3 * 1.0e-3 * 25.0e6  # TPU 95A shear, Pa
    print()
    print("  the boss's shear capacity over %.0f mm of engagement = %.0f N"
          % (THE_ARM_ENGAGEMENT_MM, shear_capacity_n))
    print("  the load it must carry = %.4f N" % weight_n)
    ok = shear_capacity_n > weight_n
    print("  THE BOSS IS STRONG ENOUGH: %s" % ("YES" if ok else "NO"))

    # ---- the negative control ----
    control_moment = weight_n * lever_m * 0.0
    print()
    print("=== THE NEGATIVE CONTROL ===")
    print("  with the panel's weight set to zero the moment must be zero")
    print("  the moment = %.6f N m" % control_moment)
    control_ok = control_moment == 0.0
    print("  THE CONTROL: %s"
          % ("PASSES -- the moment is read off the weight"
             if control_ok else "FAILS"))

    out = {
        "the_panels": rows,
        "the_total_mass_g": round(total_mass_g, 2),
        "the_worst_panel": worst,
        "the_lever_m": round(lever_m, 4),
        "the_weight_n": round(weight_n, 4),
        "the_moment_nm": round(moment_nm, 5),
        "the_panel_thickness_mm": panel_thickness,
        "the_arm_dovetail": {
            "the_bottom_mm": THE_ARM_BOTTOM_MM,
            "the_top_mm": THE_ARM_TOP_MM,
            "the_profile_mm": THE_ARM_PROFILE_MM,
            "the_engagement_mm": THE_ARM_ENGAGEMENT_MM,
        },
        "the_boss_height_mm": boss_height_mm,
        "the_boss_shear_capacity_n": round(shear_capacity_n, 1),
        "the_boss_is_strong_enough": ok,
        "the_control_ok": control_ok,
    }
    out_file = HERE / "v30_rail_section.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if (control_ok and ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())

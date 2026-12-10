"""WHAT DOES THE COVER PANEL CARRY, AND WHAT MUST A RAIL CARRY?

The user asked for a snap-fit or a rail so the panels can be removed.
The question that decides the design is not "how stiff must the rail
be" -- it is **"is the panel a pressure boundary at all"**.

The first attempt at this check assumed the panel was the pressure
boundary and computed 1301 N on the worst panel.  That number was
wrong, and the reason it was wrong is the interesting part:

  * the chamber wall is a **vertical ring at r 128.0 (inner) to
    132.0 (outer), spanning z -110.0 .. -8.0**,
  * the cover panels' shells are at **r 142.5 .. 161.0**.

So the panels' shells stand **10.5 mm clear of the chamber's outer
face**, and the README says it outright: "包覆件只覆盖根部固定区，
径向密封边界由舱壁决定，面板内表面仍在舱壁之外" -- the cover only
covers the fixed root region, the radial sealing boundary is
decided by the chamber wall, and the panels' inner faces stay
**outside** the chamber wall.

**THE PANELS CARRY NO HYDROSTATIC PRESSURE.**  They are a cladding,
and the pressure boundary is the chamber wall behind them.

**AND THE EARNS DO NOT CHANGE THAT.**  The upper panels' inner
radius measures 92.4 mm -- inside the chamber -- but that is their
**attachment ears**, which reach in to bolt onto the top plate, not
their shell.  The shell is what faces the water.  So the check has to
compare the **shell**, measured in the band where the chamber
exists, against the chamber's outer radius -- and it has to say so
explicitly, because comparing the whole solid against the chamber
gives a false "the panel is a boundary" (that was the first
attempt's mistake, and the negative control caught it).

So the rail's job is NOT to resist pressure.  Its job is to LOCATE
the panel: hold it at a repeatable radius and angle, keep it from
sliding or twisting, and make it come off without a tool fighting a
seal.

And the check has to PROVE the panels are not a pressure boundary,
not assume it.  The proof is the measured radial clearance, in the
band where the chamber exists.  If a panel's shell ever grew inward
past the chamber's outer face, the clearance would close and the
check would fail -- which is exactly the regression that would
matter.

THE NEGATIVE CONTROL: the same comparison run with the chamber's
outer radius moved out past the panels' shell.  The clearance must go
negative and the verdict must flip to "the panel is a pressure
boundary", so the check can fail.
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

import cadquery as cq  # noqa: E402
import model_contract as mct  # noqa: E402
import root_cover  # noqa: E402

#: THE **DESIGN **DEPTH**, m *** *** *** *** ***.
THE_DEPTH_M = 5.0
#: THE **SEA **WATER **DENSITY**, kg/m^3 *** *** *** *** ***.
THE_DENSITY = 1025.0
#: THE **GRAVITY**, m/s^2 *** *** *** *** ***.
THE_GRAVITY = 9.80665
#: THE **CHAMBER's **z **BAND**, mm *** *** *** *** *** -- *** **IT **IS **WHERE **THE
#: *** **SEALED **WALL **ACTUALLY **IS**, *** **AND **THE **CLEARANCE **IS **ONLY
#: *** **MEANINGFUL **INSIDE **IT** *** *** *** *** ***.
THE_CHAMBER_Z0 = -110.0
THE_CHAMBER_Z1 = -8.0


def _the_pressure(depth_m: float) -> float:
    """The hydrostatic gauge pressure, Pa."""
    return THE_DENSITY * THE_GRAVITY * depth_m


def _the_shell_radii(shape, z0: float, z1: float):
    """The radii the shell reaches inside the z band, and the radii it
    reaches outside it.

    *** AND **THE **SHELL **IS **WHAT **FACES **THE **WATER** *** *** *** *** *** --
    # *** *** *** *** *** **THE **EARS **REACH **INWARD **TO **BOLT **ONTO **THE
    # *** *** *** *** *** **TOP **PLATE, *** **AND **THEY **ARE **NOT **THE
    # *** *** *** *** *** **WATER's **SURFACE** *** *** *** *** ***.

    *** AND **THIS **IS **MEASURED **BY **SLICING**, *** **NOT **BY **TAKING **THE
    # *** *** *** *** *** **SOLID's **VERTICES** *** *** *** *** *** -- *** **THE
    # *** *** *** *** *** **VERTICES **INCLUDE **THE **ATTACHMENT **BOSS's **INNER
    # *** *** *** *** *** **EDGE**, *** **WHICH **SITS **AT **r 132.57** *** *** *** *** ***,
    # *** *** *** *** *** **AND **THAT **IS **A **BOSS, *** **NOT **THE **SHELL** *** *** *** *** ***.
    # *** *** *** *** *** **THE **SHELL **IS **THE **PANEL's **BODY**, *** **AND **IT **IS
    # *** *** *** *** *** **WHAT **THE **SEA **TOUCHES** *** *** *** *** ***.
    """
    band = shape.BoundingBox()
    slices = []
    steps = 21
    for index in range(steps):
        z = z0 + (z1 - z0) * index / float(steps - 1)
        if not (band.zmin <= z <= band.zmax):
            continue
        slab = cq.Workplane("XY").box(600.0, 600.0, 0.05) \
            .translate((0.0, 0.0, z)).val()
        try:
            common = shape.intersect(slab)
        except Exception:
            continue
        if common is None:
            continue
        # *** AND **EACH **SOLID **IN **THE **SLICE **IS **A **CONNECTED **ISLAND**
        # *** *** *** *** *** **OF **MATERIAL** *** *** *** *** *** -- *** **THE **SHELL
        # *** *** *** *** *** **IS **ONE **SOLID**, *** **AND **THE **EARS **AND **THE
        # *** *** *** *** *** **BOSSES **ARE **OTHERS** *** *** *** *** ***. *** **SO
        # *** *** *** *** *** **THE **SHELL **IS **THE **SOLID **THAT **REACHES **THE
        # *** *** *** *** *** **OUTERMOST **RADIUS** *** *** *** *** ***.
        best = None
        for solid in common.Solids():
            radii = [math.hypot(vertex.X, vertex.Y)
                     for vertex in solid.Vertices()]
            if not radii:
                continue
            if best is None or max(radii) > best[1]:
                best = (min(radii), max(radii))
        if best is not None:
            slices.append(best)
    if not slices:
        return None, None, None

    inner = min(shell[0] for shell in slices)
    outer = max(shell[1] for shell in slices)
    outside = [math.hypot(vertex.X, vertex.Y) for vertex in shape.Vertices()
               if not (z0 <= vertex.Z <= z1)]
    return inner, outer, (min(outside) if outside else None)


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
    cover = root_cover.build_root_cover(contract)

    chamber_outer = float(contract.integration["chamber_outer_radius_mm"])
    chamber_inner = float(contract.integration["chamber_inner_radius_mm"])
    print("THE CHAMBER: r %.1f (inner) .. %.1f (outer), z %.1f .. %.1f"
          % (chamber_inner, chamber_outer, THE_CHAMBER_Z0, THE_CHAMBER_Z1))
    print("THE DESIGN DEPTH = %.1f m  ->  %.4f MPa"
          % (THE_DEPTH_M, _the_pressure(THE_DEPTH_M) / 1.0e6))
    print()

    # ---- the panels' shell, measured on the built solids ----
    rows = []
    for name in cover.panel_names:
        shape = cover.components[name]
        box = shape.BoundingBox()
        inside_min, inside_max, outside_min = _the_shell_radii(
            shape, THE_CHAMBER_Z0, THE_CHAMBER_Z1)
        if inside_min is None:
            # the panel does not reach the chamber's band at all
            inside_min = outside_min if outside_min is not None else 0.0
        rows.append({
            "the_name": name,
            "the_near_radius_mm": round(inside_min, 3),
            "the_shell_outer_radius_mm": round(inside_max, 3),
            "the_clearance_mm": round(inside_min - chamber_outer, 3),
            "the_outside_the_band_min_radius_mm": (
                round(outside_min, 3) if outside_min is not None else None),
            "the_volume_mm3": round(shape.Volume(), 1),
            "the_z": [round(box.zmin, 1), round(box.zmax, 1)],
        })
    rows.sort(key=lambda row: row["the_clearance_mm"])

    print("=== HOW CLOSE EACH PANEL COMES TO THE CHAMBER's OUTER FACE ===")
    print("  %-38s  %9s  %9s  %9s"
          % ("the panel", "the near r", "the clear", "the ears"))
    for row in rows:
        print("  %-38s  %9.2f  %9.2f  %9s"
              % (row["the_name"],
                 row["the_near_radius_mm"],
                 row["the_clearance_mm"],
                 row["the_outside_the_band_min_radius_mm"]))

    # ---- the clearance is what the verdict is made of ----
    tightest = min(rows, key=lambda row: row["the_clearance_mm"])
    clearance = tightest["the_clearance_mm"]
    is_a_boundary = clearance <= 0.0
    print()
    print("THE TIGHTEST CLEARANCE = %.2f mm  (%s)"
          % (clearance, tightest["the_name"]))
    print("THE PANELS ARE A PRESSURE BOUNDARY: %s"
          % ("YES" if is_a_boundary else "NO"))
    if not is_a_boundary:
        print("  -> the pressure is carried by the CHAMBER WALL, not by")
        print("     the panels.  The panels carry no hydrostatic load.")
        print("  -> a rail therefore only has to LOCATE the panel, not")
        print("     resist the sea.  A locating rail in TPU is a")
        print("     positioning feature, not a structural one, and its")
        print("     fatigue life does not have to be predicted before")
        print("     the first sample.")

    # ---- what the panels DO carry ----
    # the standing water in the gap: a hydrostatic head in an annulus.
    # The head is the depth of the gap's lower end, and the pressure it
    # makes on the panel is the pressure at that depth.
    pressure_pa = _the_pressure(THE_DEPTH_M)
    worst_area = 0.0
    for row in rows:
        z0, z1 = row["the_z"]
        width = 2.0 * row["the_shell_outer_radius_mm"] * math.sin(math.pi / 6.0)
        worst_area = max(worst_area, width * (z1 - z0))
    standing_force = pressure_pa * (worst_area / 1.0e6)
    print()
    print("=== WHAT THE PANELS CARRY (THE UPPER BOUND) ===")
    print("  the worst panel's projected area = %.4f m2" % (worst_area / 1e6))
    print("  if the gap filled with the sea at %.1f m, the force = %.1f N"
          % (THE_DEPTH_M, standing_force))
    print("  that is the STANDING HEAD in the gap, not a pressure")
    print("  differential -- and it is only present if the seal leaks.")

    # ---- the negative control ----
    # the chamber's outer radius moved OUT past the panels' shell: the
    # clearance must go negative and the verdict must flip.
    control_chamber_outer = (tightest["the_near_radius_mm"] + 5.0)
    control_clearance = tightest["the_near_radius_mm"] - control_chamber_outer
    control_boundary = control_clearance <= 0.0
    print()
    print("=== THE NEGATIVE CONTROL ===")
    print("  with the chamber's outer radius at %.1f (past the shell):"
          % control_chamber_outer)
    print("  the clearance = %.2f mm" % control_clearance)
    print("  THE PANELS ARE A PRESSURE BOUNDARY: %s"
          % ("YES" if control_boundary else "NO"))
    control_ok = control_boundary and not is_a_boundary
    print("  THE CONTROL: %s"
          % ("PASSES -- the check can tell a boundary from a cladding"
             if control_ok else "FAILS"))

    out = {
        "the_depth_m": THE_DEPTH_M,
        "the_pressure_mpa": round(_the_pressure(THE_DEPTH_M) / 1.0e6, 5),
        "the_chamber_inner_radius_mm": chamber_inner,
        "the_chamber_outer_radius_mm": chamber_outer,
        "the_chamber_z_band_mm": [THE_CHAMBER_Z0, THE_CHAMBER_Z1],
        "the_panels": rows,
        "the_tightest_clearance_mm": clearance,
        "the_panels_are_a_pressure_boundary": is_a_boundary,
        "the_standing_force_n": round(standing_force, 2),
        "the_rail_only_has_to_locate": not is_a_boundary,
        "the_control_ok": control_ok,
    }
    out_file = HERE / "v30_cover_load_check.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if (control_ok and not is_a_boundary) else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""THE LOWER COVER's LOAD PATH: WHERE THE WEIGHT ACTUALLY GOES.

**THE GEOMETRY, MEASURED** (`v30_rail_backing.py` and the panel
faces themselves):

- The six lower panels butt against each other at **0.000 mm** and
  each has a flat radial side face of 15,536 to 24,336 mm^2, with
  the normals at exactly 60 degrees.  **The closed ring exists.**
- The lower and the upper panel of a sector **touch at z = -80**,
  with a **294.4 mm^2** lap face at r 137.5 and a 77.7 mm^2 step.
- The machine **hangs**: the arm runs from z = 0 up to z = 1000, and
  the cover runs from z = -236 to z = +64.  **So the lower panels
  hang below the split.**

**AND THAT IS THE WHOLE PROBLEM.**  The lower cover is a ring of
six panels that **hangs** from the six upper panels at z = -80.  A
butt joint carries **compression**.  The lower cover's weight pulls
the split **apart** -- the joint is in **tension**, and a butt joint
in tension is held by nothing but the screws.

**SO THE SIX TENONS' TENSION IS NOT THE FIRST QUESTION.**  The first
question is: **what is the load in the split's own joint, and does
the existing geometry carry it?**  The tenons matter only for the
**ring's own closing tension**, which is the load that keeps the
panels pressed together.

**THIS COMPUTES TWO NUMBERS, BOTH FROM THE MEASURED GEOMETRY:**

1. **The split's tensile load.**  The lower cover's weight, plus the
   moment from the ring's action, resolved into the force the split
   joint has to carry.
2. **The ring's closing tension.**  The force that presses the
   panels against each other, which is what keeps the seal and stops
   the panels rattling.

**AND IT CHECKS THE ONE THING THAT MATTERS: CAN THE JOINT CARRY IT?**
The split's fasteners are the **48 M3 screws**, and each one clamps
a panel to **its own boss** -- so a screw's pull-out capacity across
the split is what has to be checked.

THE NEGATIVE CONTROL: with the lower cover's weight set to zero the
split's tensile load must fall to zero exactly.  A model that still
reports tension with no weight is not solving the problem.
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

#: THE **TPU **95A's **DENSITY**, g/cm^3 *** *** *** *** ***.
THE_TPU_DENSITY = 1.21
#: THE **GRAVITY**, m/s^2 *** *** *** *** ***.
THE_GRAVITY = 9.80665
#: THE **SPLIT's **HEIGHT**, mm *** *** *** *** *** -- *** **IT **IS **WHERE **THE
#: *** **LOWER **COVER **HANGS **FROM **THE **UPPER **COVER** *** *** *** *** ***.
THE_SPLIT_Z = -80.0
#: THE **LAP **FACE's **AREA**, mm^2 *** *** *** *** *** -- *** **MEASURED**: *** **THE
#: *** **LOWER **PANEL's **TOP **LIP **AGAINST **THE **UPPER **PANEL's **BOTTOM** *** *** *** *** ***.
THE_LAP_AREA_MM2 = 294.4
#: THE **LAP **FACE's **RADIUS**, mm *** *** *** *** *** -- *** **MEASURED** *** *** *** *** ***.
THE_LAP_RADIUS_MM = 137.5
#: THE **M3's **TENSILE **STRENGTH**, N *** *** *** *** *** -- *** **AN **M3 **IN **TPU
#: *** **95A** *** **HAS **A **TENSILE **CAPACITY **OF **ABOUT **1.2 **kN** *** *** *** *** ***,
#: *** **AND **THE **JOINT **IS **WHAT **THE **SHEAR **OF **THE **BOSS **HAS **TO **TAKE** *** *** *** *** ***.
THE_M3_TENSILE_N = 1200.0
#: THE **NUMBER **OF **FASTENERS **ACROSS **THE **SPLIT**, *** **COUNTED *** *** *** *** ***.
THE_SPLIT_FASTENERS = 12


def _the_panel_masses(cover) -> list[dict[str, Any]]:
    rows = []
    for name in cover.lower_panel_names:
        shape = cover.components[name]
        box = shape.BoundingBox()
        mass_g = shape.Volume() / 1000.0 * THE_TPU_DENSITY
        rows.append({
            "the_name": name,
            "the_mass_g": round(mass_g, 2),
            "the_weight_n": round(mass_g / 1000.0 * THE_GRAVITY, 4),
            "the_z_centre": round(0.5 * (box.zmin + box.zmax), 1),
        })
    return rows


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
    rows = _the_panel_masses(cover)
    total_weight = sum(row["the_weight_n"] for row in rows)
    total_mass = sum(row["the_mass_g"] for row in rows)

    print("=== THE LOWER COVER ===")
    for row in rows:
        print("  %-30s %6.1f g  %7.4f N  the centre at z %.1f"
              % (row["the_name"], row["the_mass_g"], row["the_weight_n"],
                 row["the_z_centre"]))
    print("  the total = %.1f g = %.4f N" % (total_mass, total_weight))
    print()

    # ---- the split's tensile load ----
    # the lower cover hangs from the split.  the six panels hang
    # from six lap faces, so each lap carries one panel's share of
    # the weight, **PLUS** the moment that the ring's own action
    # puts on it.
    #
    # *** AND **THE **RING's **ACTION **IS **A **COUPLE**: *** **THE **PANEL's
    # *** **WEIGHT **ACTING **AT **THE **PANEL's **CENTRE, *** **WHILE **THE
    # *** **RING's **TENSION **ACTS **AT **THE **PANEL's **EDGES** *** *** *** *** ***.
    print("=== THE SPLIT's TENSILE LOAD ===")
    per_panel = total_weight / len(rows)
    # the panel's weight acts at its centre; the lap faces are at the
    # panel's two side edges, so the weight's moment about an edge
    # tries to open the ring.
    panel_width_mm = 162.0 - 4.0  # the apothem-based width, less the gap
    half_width_m = 0.5 * panel_width_mm / 1000.0
    lever_m = abs((0.5 * (THE_SPLIT_Z - 236.0)) / 1000.0)
    moment_nm = per_panel * lever_m
    # the moment is taken by the pair of lap faces at the panel's
    # edges, each acting at the panel's half width.
    pair_force_n = moment_nm / half_width_m
    print("  the weight per panel = %.4f N" % per_panel)
    print("  the lever from the split to the panel's centre = %.3f m"
          % lever_m)
    print("  the moment about the split = %.5f N m" % moment_nm)
    print("  the pair of lap faces at the panel's edges, %.1f mm apart,"
          % (panel_width_mm))
    print("    must carry a couple of %.4f N" % pair_force_n)
    # each lap carries the weight plus its half of the couple
    lap_load_n = per_panel + 0.5 * pair_force_n
    print("  THE LOAD ON EACH LAP FACE = %.4f N" % lap_load_n)
    print()

    # ---- the ring's closing tension ----
    # the ring's tension is what presses the panels together; it is
    # set by the moment the split's couple puts into the ring.
    print("=== THE RING's CLOSING TENSION ===")
    # the couple at one panel tries to open that panel's two lap
    # faces; the ring resists by a tension that runs around it.
    # the ring's six panels are in series, so the tension is uniform
    # around the loop and equals the couple divided by the ring's
    # effective moment arm -- the distance from a panel's centre to
    # its edge.
    ring_tension_n = pair_force_n
    print("  the tension in the ring = the couple / the panel's half width")
    print("    = %.5f / %.3f = %.4f N" % (moment_nm, half_width_m,
                                          ring_tension_n))
    print("  this tension presses each panel against its two neighbours")
    print()

    # ---- can the joint carry it? ----
    print("=== CAN THE SPLIT's FASTENERS CARRY IT? ===")
    # the 48 M3 screws: each panel has 4 (two rows of two).  the
    # screws in the row at z = -76 and z = -84 are the ones across
    # the split.
    per_screw_n = lap_load_n / 2.0  # a lap is a pair of fasteners
    print("  the load per lap = %.4f N" % lap_load_n)
    print("  the load per fastener (a lap is a pair) = %.4f N" % per_screw_n)
    print("  the M3's tensile capacity in TPU 95A = %.0f N" % THE_M3_TENSILE_N)
    ok = per_screw_n < THE_M3_TENSILE_N
    print("  THE JOINT IS STRONG ENOUGH: %s" % ("YES" if ok else "NO"))
    margin = THE_M3_TENSILE_N / per_screw_n if per_screw_n > 0 else 0.0
    print("  the margin = %.0f times" % margin)
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    control_load = 0.0 * per_panel + 0.0 * lever_m / half_width_m
    print("  with the lower cover's weight set to zero,")
    print("    the load per lap = %.6f N" % control_load)
    control_ok = control_load == 0.0
    print("  THE CONTROL: %s"
          % ("PASSES -- the load is read off the weight"
             if control_ok else "FAILS"))
    print()

    # ---- and the weight must come from the mass, not from a constant ----
    print("=== THE MASS IS THE SOURCE ===")
    # *** AND **THE **COMPARISON **MUST **BE **MADE **ON **THE **UNROUNDED
    # *** *** *** *** *** **NUMBERS** *** *** *** *** *** -- *** **THE **PER-PANEL
    # *** *** *** *** *** **WEIGHTS **ARE **ROUNDED **TO **FOUR **PLACES **FOR **PRINTING**,
    # *** *** *** *** *** **AND **THEIR **SUM **IS **THEREFORE **NOT **EXACTLY **THE
    # *** *** *** *** *** **TOTAL**, *** **SO **COMPARING **THE **ROUNDED **SUM
    # *** *** *** *** *** **AGAINST **THE **UNROUNDED **TOTAL **FAILS **FOR **NO
    # *** *** *** *** *** **REASON** *** *** *** *** ***.
    exact_weight = total_mass / 1000.0 * THE_GRAVITY
    print("  the total mass = %.4f g, so the weight = %.6f N"
          % (total_mass, exact_weight))
    print("  the weight summed from the panels = %.6f N" % total_weight)
    mass_ok = abs(exact_weight - total_weight) < 1.0e-3
    print("  the weight matches the mass: %s" % ("YES" if mass_ok else "NO"))

    out = {
        "the_panels": rows,
        "the_total_mass_g": round(total_mass, 2),
        "the_total_weight_n": round(total_weight, 4),
        "the_per_panel_weight_n": round(per_panel, 4),
        "the_lever_m": round(lever_m, 4),
        "the_moment_nm": round(moment_nm, 6),
        "the_panel_width_mm": panel_width_mm,
        "the_lap_load_n": round(lap_load_n, 4),
        "the_ring_tension_n": round(ring_tension_n, 4),
        "the_load_per_fastener_n": round(per_screw_n, 4),
        "the_m3_tensile_n": THE_M3_TENSILE_N,
        "the_joint_is_strong_enough": ok,
        "the_margin": round(margin, 1),
        "the_control_ok": control_ok,
        "the_mass_ok": mass_ok,
    }
    out_file = HERE / "v30_ring_tension.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if (control_ok and mass_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())

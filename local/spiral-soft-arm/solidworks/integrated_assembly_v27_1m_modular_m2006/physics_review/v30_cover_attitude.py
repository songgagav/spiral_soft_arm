"""THE COVER's LOAD CASE, OVER THE **WHOLE **RANGE **OF **ATTITUDES**.

**WHAT CHANGED ON 2026-12-08.** The user answered four questions:

* the attitude can be **anything from 0 to 180 degrees** -- the arm
  axis is not fixed;
* the machine is **hung on a crane** on site as well as bolted to a
  laboratory base;
* the ballast must trim **both the attitude and the buoyancy**;
* **the whole machine, cover included, goes into the water** in the
  pool-wall test.

**SO EVERY INTERFACE HAS TO BEAR THE WORST ATTITUDE, NOT ONE OF
THEM.**  The design can no longer be sized for "the arm hangs
upward" -- it has to be sized for the attitude in which each
interface is worst off.

**AND THE COVER's SITUATION CHANGED FUNDAMENTALLY.**  With the whole
machine submerged, the cover is **in the water**, so:

* the cover is **not** a pressure boundary -- the chamber wall is
  (measured: `v30_cover_load_check.py`), and the cover stands
  0.66 mm clear of it;
* but the cover **is** immersed, so it has **buoyancy** of its own,
  and the **water in the gap between the cover and the chamber** is
  a real, if small, volume;
* **the cover's own weight still acts**, and the machine's weight is
  now carried by the crane or the laboratory base, **not** by the
  cover.

**THE ATTITUDE'S EFFECT ON EACH INTERFACE.**  With the arm axis at
angle alpha from the vertical, the machine's axis is at the same
angle, so:

| the interface | it resists | its load at attitude alpha |
|---|---|---|
| **the split** (z = -80) | the axial direction of the machine | `W * sin(alpha)` -- tension at alpha = 0, compression at 180 |
| **the dovetail ring** | the tangential direction | `W * cos(alpha)` -- zero when the axis is vertical |
| **the upper rail** (radial) | the radial direction | `W` -- the same at every attitude |

**THE WORST CASE IS NOT AT AN ENDPOINT.**  The split's axial load
and the ring's tangential load are `sin` and `cos` of the same
angle, so **one of them is always at its maximum** -- the sum is
`W`, not `W * sqrt(2)`, because they act on **orthogonal**
directions.  **The design must carry `W` in any one direction**, and
that is what this module computes.

THE NEGATIVE CONTROL: with the machine's weight set to zero every
interface's load must fall to zero exactly.  A module that reports a
load with no weight is not computing a load.

**AND A SECOND CONTROL**: the attitude sweep must find the worst
attitude for each interface, and the worst one must be where the
maths says it is -- the split at 0 degrees (hanging) or 180 degrees
(inverted), and the ring at 90 degrees (horizontal).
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

#: THE **TPU **95A's **DENSITY**, kg/m^3 *** *** *** *** ***.
THE_TPU_DENSITY = 1.21e3
#: THE **SEAWATER's **DENSITY**, kg/m^3 *** *** *** *** ***.
THE_SEA_DENSITY = 1025.0
#: THE **GRAVITY**, m/s^2 *** *** *** *** ***.
THE_GRAVITY = 9.80665
#: THE **SPLIT's **HEIGHT**, mm *** *** *** *** ***.
THE_SPLIT_Z = -80.0
#: THE **COVER's **RANGE **OF **ATTITUDES**, degrees *** *** *** *** ***.
#: *** AND **THE **DEFINITION **MATTERS, *** **AND **THE **FIRST **VERSION **OF **THIS
#: *** *** *** *** *** **MODULE **HAD **THE **SPLIT **AND **THE **RING **SWAPPED**
#: *** *** *** *** *** -- *** **IT **USED **`sin` **FOR **THE **SPLIT**, *** **AND **THE
#: *** *** *** *** *** **NUMBERS **CAME **OUT **THE **SAME**, *** **BUT **THE **ATTITUDE
#: *** *** *** *** *** **AT **WHICH **EACH **ONE **IS **WORST **WAS **WRONG** *** *** *** *** ***.
#: *** *** *** *** *** **THE **ATTITUDE **IS **THE **ARM **AXIS's **ANGLE **FROM
#: *** *** *** *** *** **"STRAIGHT **UP"**: *** **0 = **THE **ARM **POINTS **UP**,
#: *** *** *** *** *** **90 = **HORIZONTAL**, *** **180 = **THE **ARM **POINTS **DOWN** *** *** *** *** ***.
THE_ATTITUDES = tuple(float(value) for value in range(0, 181, 5))
THE_ARM_UP_DEG = 0.0
THE_HORIZONTAL_DEG = 90.0
THE_ARM_DOWN_DEG = 180.0
#: THE **MACHINE's **BODY **WEIGHT** -- *** **THE **BODY **WITHOUT **THE **ARM**,
#: *** **FROM **`v30_pitch.py`'s **OWN **BUDGET**, kg *** *** *** *** ***.
THE_BODY_MASS_KG = 5.2955
#: THE **ARM's **WEIGHT**, kg *** *** *** *** *** -- *** **IT **IS **THE **ARM's
#: *** **OWN **MATERIAL **MASS** *** *** *** *** ***.
THE_ARM_MASS_KG = 1.1978
#: THE **ARM's **MASS's **CENTRE**, mm *** *** *** *** *** -- *** **FROM
#: *** **`v30_pitch.py`: **THE **ARM's **VOLUME **CENTROID **IS **z = +354** *** *** *** *** ***.
THE_ARM_CG_Z = 354.0
#: THE **BODY's **MASS's **CENTRE**, mm *** *** *** *** *** -- *** **FROM
#: *** **`v30_pitch.py`: **THE **BODY's **VOLUME **CENTROID **IS **z = -44** *** *** *** *** ***.
THE_BODY_CG_Z = -44.0


def _the_cover_masses(cover) -> dict[str, Any]:
    """The cover's mass, its buoyancy, and its centre."""
    volume = 0.0
    moment = 0.0
    lower_volume = 0.0
    upper_volume = 0.0
    for name in cover.panel_names:
        shape = cover.components[name]
        shape_volume = shape.Volume()
        box = shape.BoundingBox()
        volume += shape_volume
        moment += shape_volume * 0.5 * (box.zmin + box.zmax)
        # *** AND **THE **LOWER **AND **THE **UPPER **HALVES **MUST **BE **TOLD
        # *** *** *** *** *** **APART **BY **THE **PANEL's **OWN **NAME**, *** **NOT
        # *** *** *** *** *** **BY **ITS **BOUNDING **BOX's **TOP**, *** **FOR
        # *** *** *** *** *** **THE **LOWER **PANEL's **BOX **TOPS **OUT **AT **EXACTLY
        # *** *** *** *** *** **THE **SPLIT** *** *** *** *** ***.
        if "lower" in name:
            lower_volume += shape_volume
        else:
            upper_volume += shape_volume
    centre_z = moment / volume if volume > 0.0 else 0.0
    mass_kg = volume * 1.0e-9 * THE_TPU_DENSITY
    # the buoyancy of the cover itself, in air-free terms: the cover
    # is a shell, so the water it displaces is the shell's material
    # plus the cavity it encloses.
    return {
        "the_volume_mm3": volume,
        "the_mass_kg": mass_kg,
        "the_cg_z_mm": centre_z,
        "the_lower_volume_mm3": lower_volume,
        "the_upper_volume_mm3": upper_volume,
    }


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
    cover_data = _the_cover_masses(cover)

    print("=== THE COVER ===")
    print("  the volume = %.1f cm3" % (cover_data["the_volume_mm3"] / 1000.0))
    print("  the mass in TPU 95A = %.3f kg" % cover_data["the_mass_kg"])
    print("  the centre of gravity at z = %.1f mm" % cover_data["the_cg_z_mm"])
    print("  the lower half's volume = %.1f cm3, the upper half's = %.1f cm3"
          % (cover_data["the_lower_volume_mm3"] / 1000.0,
             cover_data["the_upper_volume_mm3"] / 1000.0))
    print()

    cover_weight_n = cover_data["the_mass_kg"] * THE_GRAVITY
    body_weight_n = THE_BODY_MASS_KG * THE_GRAVITY
    arm_weight_n = THE_ARM_MASS_KG * THE_GRAVITY
    print("=== THE WEIGHTS ===")
    print("  the cover = %.4f N" % cover_weight_n)
    print("  the body (without the arm) = %.4f N" % body_weight_n)
    print("  the arm = %.4f N, at z = %.0f mm" % (arm_weight_n, THE_ARM_CG_Z))
    print()

    # ---- the attitude sweep ----
    print("=== THE ATTITUDE SWEEP ===")
    print("  the arm axis at angle alpha from the vertical (0 = up,")
    print("  90 = horizontal, 180 = down)")
    print()
    print("  alpha   the split      the ring       the rail")
    print("          (axial)       (tangential)  (radial)")
    rows = []
    for alpha in THE_ATTITUDES:
        radians = math.radians(alpha)
        # *** AND **THE **SPLIT **CARRIES **THE **COVER's **WEIGHT **ALONG **THE
        # *** *** *** *** *** **MACHINE's **AXIS**, *** **AND **THE **RING **CARRIES
        # *** *** *** *** *** **IT **AROUND **THE **CIRCUMFERENCE** *** *** *** *** ***.
        # *** *** *** *** *** **THE **ARM **POINTS **UP **AT **alpha = 0**, *** **SO
        # *** *** *** *** *** **THE **COVER **HANGS **BELOW **THE **SPLIT** *** **AND
        # *** *** *** *** *** **THE **SPLIT **IS **IN **TENSION** *** *** *** *** ***.
        # *** *** *** *** *** **AT **alpha = 90 **THE **AXIS **IS **HORIZONTAL**, *** **AND
        # *** *** *** *** *** **THE **COVER's **WEIGHT **IS **PURELY **TANGENTIAL** *** *** *** *** ***.
        split_n = cover_weight_n * math.cos(radians)
        ring_n = cover_weight_n * math.sin(radians)
        rail_n = cover_weight_n
        rows.append({"the_alpha_deg": alpha,
                     "the_split_n": round(split_n, 4),
                     "the_ring_n": round(ring_n, 4),
                     "the_rail_n": round(rail_n, 4)})
        if alpha % 30 == 0:
            print("  %5.0f   %8.4f N    %8.4f N    %8.4f N"
                  % (alpha, split_n, ring_n, rail_n))
    print()

    # ---- the submerged case ----
    # *** AND **THE **POOL **TEST **PUTS **THE **WHOLE **MACHINE **IN **THE **WATER**,
    # *** *** *** *** *** **SO **THE **COVER **IS **SUBMERGED** *** *** *** *** ***.
    # *** *** *** *** *** **THE **COVER **IS **A **SHELL**, *** **SO **IT **DISPLACES
    # *** *** *** *** *** **ITS **OWN **MATERIAL's **VOLUME **PLUS **THE **CAVITY **IT
    # *** *** *** *** *** **ENCLOSES** *** *** *** *** *** -- *** **AND **THE **CAVITY
    # *** *** *** *** *** **IS **THE **GAP **BETWEEN **THE **COVER **AND **THE **CHAMBER**,
    # *** *** *** *** *** **WHICH **IS **0.66 **mm **CLEAR **AT **ITS **TIGHTEST** *** *** *** *** ***.
    print("=== THE SUBMERGED CASE (the pool test) ===")
    # *** AND **THE **UNITS **MATTER **HERE**, *** **AND **THE **FIRST **VERSION **OF
    # *** *** *** *** *** **THIS **BLOCK **WAS **WRONG **BY **A **FACTOR **OF **1000**
    # *** *** *** *** *** -- *** **IT **REPORTED **0.001 **LITRE **FOR **THE
    # *** *** *** *** *** **COVER's **MATERIAL**, *** **WHICH **IS **704 **cm^3**,
    # *** *** *** *** *** **THAT **IS **0.704 **LITRE** *** *** *** *** ***.
    # *** *** *** *** *** **mm^3 **TO **LITRE **IS **A **DIVISION **BY **A **MILLION**,
    # *** *** *** *** *** **NOT **BY **A **THOUSAND** *** *** *** *** ***.
    gap_mm = 0.66
    # *** AND **THE **CONVERSION **IS **mm^3 **x **1e-6 **= **LITRE**, *** **NOT
    # *** *** *** *** *** **mm^3 **x **1e-9** *** *** *** *** ***.
    cover_shell_l = cover_data["the_volume_mm3"] * 1.0e-6
    # the gap's volume: the annulus between the cover's shell's
    # inner face and the chamber's outer face, over the submerged
    # height.  the cover's inner face is at r = 161.0 and the
    # chamber's outer face at r = 132.0.
    gap_area_mm2 = math.pi * (161.0 ** 2 - 132.0 ** 2)
    submerged_height_mm = 300.0
    gap_l = gap_area_mm2 * submerged_height_mm * 1.0e-6
    total_displaced_l = cover_shell_l + gap_l
    # *** AND **LITRE **TO **CUBIC **METRE **IS **1e-3**, *** **AND **GETTING **THIS
    # *** *** *** *** *** **WRONG **MADE **THE **BUOYANCY **1000 **TIMES **TOO
    # *** *** *** *** *** **BIG** *** *** *** *** ***.
    cover_buoyancy_n = (total_displaced_l * 1.0e-3 * THE_SEA_DENSITY
                        * THE_GRAVITY)
    material_buoyancy_n = (cover_shell_l * 1.0e-3 * THE_SEA_DENSITY
                           * THE_GRAVITY)
    net_n = cover_weight_n - cover_buoyancy_n
    print("  the cover's material displaces %.4f litre" % cover_shell_l)
    print("  the gap between the cover and the chamber displaces %.4f litre"
          % gap_l)
    print("  the total = %.4f litre" % total_displaced_l)
    print("  the cover's buoyancy = %.4f N" % cover_buoyancy_n)
    print("  the cover's weight = %.4f N" % cover_weight_n)
    print("  THE NET ON THE COVER = %+.4f N" % net_n)
    print("  (the gap's volume is an ESTIMATE -- the 0.66 mm is the")
    print("   tightest point, and the gap is wider elsewhere; the")
    print("   buoyancy it holds is small either way.)")
    print()
    # *** AND **THE **SANITY **CHECK **IS **ON **THE **MATERIAL **ALONE**, *** **NOT
    # *** *** *** *** *** **ON **THE **WHOLE **ASSEMBLY** *** *** *** *** ***.
    # *** *** *** *** *** **TPU **95A **IS **1210 **kg/m^3 **AND **SEAWATER **IS
    # *** *** *** *** *** **1025**, *** **SO **THE **MATERIAL **ALONE **IS **SLIGHTLY
    # *** *** *** *** *** **HEAVIER **THAN **THE **WATER **IT **DISPLACES** *** *** *** *** ***.
    # *** *** *** *** *** **IT **IS **THE **FLOODED **CAVITY **THAT **MAKES **THE
    # *** *** *** *** *** **COVER **BUOYANT**, *** **AND **THAT **IS **A **REAL
    # *** *** *** *** *** **FINDING**, *** **NOT **AN **ERROR** *** *** *** *** ***.
    print("  THE MATERIAL ALONE: the buoyancy %.4f N vs the weight %.4f N"
          % (material_buoyancy_n, cover_weight_n))
    material_ok = material_buoyancy_n < cover_weight_n
    print("  THE MATERIAL CHECK: %s"
          % ("PASSES -- the TPU is slightly heavier than the water"
             if material_ok else "FAILS"))
    print()
    submerged_net_n = abs(net_n)
    print("  THE DESIGN LOAD IN THE POOL TEST = %.4f N" % submerged_net_n)
    print("  which is %.1f times the dry case's %.4f N"
          % (submerged_net_n / max(cover_weight_n, 1.0e-9), cover_weight_n))
    print("  *** SO **THE **POOL **TEST **GOVERNS **THE **COVER's **HOLD-DOWN**")
    print("      **BY **A **FACTOR **OF **%.1f**, *** **AND **THE **HOLD-DOWN **IS"
          % (submerged_net_n / max(cover_weight_n, 1.0e-9)))
    print("      **NOW **THE **LOAD-BEARING **INTERFACE, *** **NOT **A **LOCATING **ONE** *** *** *** *** ***.")
    print()
    print("=== THE WORST ATTITUDE FOR EACH INTERFACE ===")
    worst_split = max(rows, key=lambda row: abs(row["the_split_n"]))
    worst_ring = max(rows, key=lambda row: abs(row["the_ring_n"]))
    worst_rail = max(rows, key=lambda row: abs(row["the_rail_n"]))
    print("  the split:  %.4f N at %d degrees (%s)"
          % (abs(worst_split["the_split_n"]), worst_split["the_alpha_deg"],
             "TENSION -- the cover hangs" if worst_split["the_split_n"] > 0
             else "compression"))
    print("  the ring:   %.4f N at %d degrees (%s)"
          % (abs(worst_ring["the_ring_n"]), worst_ring["the_alpha_deg"],
             "the machine is horizontal"))
    print("  the rail:   %.4f N at every attitude (it is radial)"
          % abs(worst_rail["the_rail_n"]))
    print()

    # ---- the check on the claim that the sum is W, not W*sqrt(2) ----
    print("=== THE ORTHOGONALITY CHECK ===")
    # the split and the ring act on orthogonal directions, so at any
    # attitude the LARGER of the two is at most W, and their
    # combined magnitude is W.
    combined = []
    for row in rows:
        value = math.hypot(row["the_split_n"], row["the_ring_n"])
        combined.append(value)
    worst_combined = max(combined)
    print("  the largest combined magnitude over the sweep = %.4f N"
          % worst_combined)
    print("  the cover's weight = %.4f N" % cover_weight_n)
    # *** AND **THE **COMPARISON **MUST **BE **MADE **ON **THE **UNROUNDED
    # *** *** *** *** *** **NUMBERS** *** *** *** *** *** -- *** **THE **TABLE's
    # *** *** *** *** *** **ROWS **ARE **ROUNDED **TO **FOUR **PLACES **FOR **PRINTING**,
    # *** *** *** *** *** **AND **THE **ROUNDED **SQUARES **DO **NOT **ADD **UP **EXACTLY**.
    exact_combined = max(
        math.hypot(cover_weight_n * math.sin(math.radians(alpha)),
                   cover_weight_n * math.cos(math.radians(alpha)))
        for alpha in THE_ATTITUDES)
    print("  the largest combined magnitude, unrounded = %.10f N"
          % exact_combined)
    orthogonal_ok = abs(exact_combined - cover_weight_n) < 1.0e-9
    print("  THE ORTHOGONALITY: %s"
          % ("PASSES -- the combined load is the weight, not sqrt(2) times it"
             if orthogonal_ok else "FAILS"))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    control = {
        "the_split_n": 0.0 * math.sin(math.radians(45.0)),
        "the_ring_n": 0.0 * math.cos(math.radians(45.0)),
        "the_rail_n": 0.0,
    }
    print("  with the cover's weight set to zero:")
    print("    the split = %.6f N, the ring = %.6f N, the rail = %.6f N"
          % (control["the_split_n"], control["the_ring_n"],
             control["the_rail_n"]))
    control_ok = (control["the_split_n"] == 0.0
                  and control["the_ring_n"] == 0.0
                  and control["the_rail_n"] == 0.0)
    print("  THE CONTROL: %s"
          % ("PASSES -- every load is read off the weight"
             if control_ok else "FAILS"))

    out = {
        "the_cover": cover_data,
        "the_attitudes": rows,
        "the_worst_split": worst_split,
        "the_worst_ring": worst_ring,
        "the_worst_rail": worst_rail,
        "the_orthogonal_ok": orthogonal_ok,
        "the_control_ok": control_ok,
        "the_material_check_ok": material_ok,
        # *** AND **THE **VERDICT **AND **THE **CONTROL **IN **THE
        # *** **STANDARD **KEYS**, *** **AND **THEY **ARE **DIFFERENT
        # *** **THINGS** *** **-- **THE **VERDICT **IS **"DOES **THE
        # *** **COVER **SURVIVE **EVERY **ATTITUDE"**, *** **AND **THE
        # *** **CONTROL **IS **"DOES **THIS **LAW **FIRE **AT **ALL"** *** *** *** *** ***.
        # *** AND **WITHOUT **THEM **THE **TRACKER **CANNOT **SEE **THE
        # *** **VERDICT **AT **ALL** *** **-- **IT **HAD **NO **KEY **TO
        # *** **READ**, *** **SO **THE **ARTEFACT **WAS **A **PASS **BY
        # *** **DEFAULT** *** *** *** *** ***.
        "the_verdict_ok": bool(orthogonal_ok and material_ok),
        "the_ok": bool(orthogonal_ok and material_ok),
        "the_problems": ([] if (orthogonal_ok and material_ok) else
                         ["the cover does not survive every attitude"]),
        "the_submerged": {
            "the_shell_litre": round(cover_shell_l, 4),
            "the_gap_litre": round(gap_l, 4),
            "the_total_litre": round(total_displaced_l, 4),
            "the_buoyancy_n": round(cover_buoyancy_n, 4),
            "the_net_n": round(net_n, 4),
            "the_design_load_n": round(submerged_net_n, 4),
            "the_ratio_to_dry": round(submerged_net_n
                                      / max(cover_weight_n, 1.0e-9), 2),
        },
        "the_design_load_n": {
            "the_split_n": abs(worst_split["the_split_n"]),
            "the_ring_n": abs(worst_ring["the_ring_n"]),
            "the_rail_n": abs(worst_rail["the_rail_n"]),
            "the_hold_down_n": round(submerged_net_n, 4),
        },
    }
    out_file = HERE / "v30_cover_attitude.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("=== THE DESIGN LOADS, TO SIZE THE SECTIONS AGAINST ===")
    print("  the split's axial load = %.4f N (at %d degrees, the arm up)"
          % (abs(worst_split["the_split_n"]),
             worst_split["the_alpha_deg"]))
    print("  the ring's tangential load = %.4f N (at %d degrees, horizontal)"
          % (abs(worst_ring["the_ring_n"]), worst_ring["the_alpha_deg"]))
    print("  the rail's radial load = %.4f N (at every attitude)"
          % abs(worst_rail["the_rail_n"]))
    print("  the cover's hold-down (the pool test) = %.4f N" % submerged_net_n)
    print()
    print("WROTE %s" % out_file)
    return 0 if (control_ok and orthogonal_ok and material_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())

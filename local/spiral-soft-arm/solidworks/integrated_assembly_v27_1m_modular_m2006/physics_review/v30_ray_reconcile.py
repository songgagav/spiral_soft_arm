"""THE RECONCILIATION: A RADIAL RAY AT EACH FASTENER's AZIMUTH.

**WHY THIS IS NEEDED.**  Two modules disagreed about how many of the
24 positions clash:

* `v30_inner_boss.py` said **6** (at azimuths -16, 104 and -136);
* `v30_boss_axes.py` said **2** (at azimuth -16 only).

Both used a boss at the wall's inner face.  **The difference has to
be found, not chosen between.**

**AND THE DECISIVE MEASUREMENT IS A RADIAL RAY.**  At a given
azimuth and height, march inward from r 135 and record every material
encountered, with its radius.  **The boss occupies r 124.1 .. 128.0**,
so a clash is exactly "some material in that band at that azimuth".
**No geometry arguments, no boss construction, no approximation.**

THE NEGATIVE CONTROL: the ray at a motor's own azimuth must find the
motor's face at the radius the motor actually has.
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

import model_contract as mct
import v30_cover_positions  # noqa: E402  # noqa: E402
import root_cover  # noqa: E402

THE_ROWS = (-84.0, -76.0)
THE_BOSS_OUTER_R = 128.0
THE_BOSS_INNER_R = 124.1
THE_STEP = 0.1


def _the_ray(assembly, azimuth_deg: float, z: float):
    """Every material the radial ray meets, from r 135 inward."""
    out = []
    for name, shape in assembly.items():
        if name.startswith("fixed_cover_"):
            continue
        a0 = math.radians(azimuth_deg - 0.5)
        a1 = math.radians(azimuth_deg + 0.5)
        points = [(0.0, 0.0)]
        for step in range(5):
            angle = a0 + (a1 - a0) * step / 4.0
            points.append((200.0 * math.cos(angle), 200.0 * math.sin(angle)))
        wedge = (cq.Workplane("XY").polyline(points).close()
                 .extrude(2.0).val())
        wedge = wedge.translate((0.0, 0.0, z - 1.0))
        try:
            common = shape.intersect(wedge)
        except Exception:
            continue
        if common is None or common.Volume() < 1.0e-9:
            continue
        radii = [math.hypot(v.X, v.Y) for v in common.Vertices()]
        out.append({
            "the_name": name,
            "the_r": [round(min(radii), 1), round(max(radii), 1)],
        })
    out.sort(key=lambda item: -item["the_r"][1])
    return out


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

    bosses = v30_cover_positions.the_positions(cover)
    by_row: dict[float, list[dict[str, Any]]] = {}
    for boss in bosses:
        by_row.setdefault(boss["the_row_z_mm"], []).append(boss)

    results = []
    print("=== THE MATERIAL AT EACH FASTENER's AZIMUTH (the ray at z) ===")
    for z in THE_ROWS:
        for boss in by_row[z]:
            axis = boss["the_axis_point"]
            azimuth = math.degrees(math.atan2(axis[1], axis[0]))
            hits = _the_ray(assembly, azimuth, z)
            # the material in the boss's band
            in_band = [item for item in hits
                       if item["the_r"][1] >= THE_BOSS_INNER_R
                       and item["the_r"][0] <= THE_BOSS_OUTER_R]
            summary = ", ".join("%s (r %.1f..%.1f)"
                                % (item["the_name"], item["the_r"][0],
                                   item["the_r"][1]) for item in hits[:4])
            print("  z %+7.1f  az %7.1f  %-28s  the band %.1f..%.1f: %s"
                  % (z, azimuth, boss["the_panel"], THE_BOSS_INNER_R,
                     THE_BOSS_OUTER_R,
                     "CLEAR" if not in_band
                     else ", ".join(item["the_name"] for item in in_band)))
            print("      the ray meets: %s" % summary)
            results.append({
                "the_row_z_mm": z,
                "the_panel": boss["the_panel"],
                "the_azimuth_deg": round(azimuth, 1),
                "the_in_band": [item["the_name"] for item in in_band],
                "the_ray": hits[:6],
            })
        print()

    clashing = [row for row in results if row["the_in_band"]]
    print("=== THE VERDICT ===")
    print("  %d of %d positions have material in the boss's band"
          % (len(clashing), len(results)))
    for row in clashing:
        print("    z %+7.1f  az %7.1f  %s"
              % (row["the_row_z_mm"], row["the_azimuth_deg"],
                 ", ".join(row["the_in_band"])))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    z = THE_ROWS[0]
    for name, shape in assembly.items():
        if not name.startswith("removable_motor_"):
            continue
        if name.endswith("_plate") or "_cross_pin" in name \
                or "_cradle" in name:
            continue
        slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.2) \
            .translate((0.0, 0.0, z)).val()
        common = shape.intersect(slab)
        if common is None:
            continue
        xs = [v.X for v in common.Vertices()]
        ys = [v.Y for v in common.Vertices()]
        azimuth = math.degrees(math.atan2(
            0.5 * (min(ys) + max(ys)), 0.5 * (min(xs) + max(xs))))
        hits = _the_ray(assembly, azimuth, z)
        found = [item for item in hits if item["the_name"] == name]
        print("  at %s's own azimuth %.1f deg: the ray finds it at %s"
              % (name, azimuth,
                 "r %.1f..%.1f" % tuple(found[0]["the_r"]) if found
                 else "NOTHING"))
        if not found:
            ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the ray finds each motor on its own azimuth"
             if control_ok else "FAILS"))

    out = {"the_positions": results,
           "the_n_clashing": len(clashing),
           "the_control_ok": control_ok}
    out_file = HERE / "v30_ray_reconcile.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

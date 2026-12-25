"""WHAT IS ON THE SCREW's PATH, FOR ONE FASTENER IN EACH ROW?

**WHY THIS IS NEEDED.**  The decision is to **screw the panels into the
machine** -- through the panel and into the structure behind it.  But
the boss is a **tube standing on the panel's inner face**, and the
screw runs from **outside**.  So the path has to be walked before the
boss can be changed, or the change will be made on a guess.

**THE METHOD.**  For one fastener per row, take the axis and walk
**inward** from the outer surface, and at each step find **what
material is there**: the panel's own material (the shell, the boss,
the rib) or the machine's structure.  The answer is a **profile**,
and the profile says whether a screw can reach the machine.

**AND IT MUST BE DONE ON THE **BUILT **PANEL**, *** **NOT **ON **A **SECTION
# *** *** *** *** *** **DRAWING**, *** **BECAUSE **THE **PANEL's **INNER **SURFACE **IS
# *** *** *** *** *** **A **LOFTED **RULE **SURFACE**, *** **NOT **A **PLANE** *** *** *** *** ***.

THE NEGATIVE CONTROL: the same walk along an axis that is **offset**
from the real hole must report a **different** profile -- if the walk
returns the same answer for every axis, it is not measuring the path.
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


def _the_material_at(shape: cq.Shape, point, direction, length: float):
    """Is there material at this point?  Probe inward with a thin
    cylinder, because a point probe on a boundary is ambiguous."""
    probe = cq.Solid.makeCylinder(
        0.05, length, cq.Vector(*point), cq.Vector(*direction))
    try:
        common = shape.intersect(probe)
    except Exception:
        return False
    if common is None:
        return False
    return common.Volume() > 1.0e-6


def _the_walk(shape: cq.Shape, axis_point, inward, span_mm: float,
              step_mm: float):
    """The profile along the axis: at each step, is there material?"""
    profile = []
    count = int(round(span_mm / step_mm))
    for index in range(count + 1):
        t = index * step_mm
        point = (axis_point[0] + inward[0] * t,
                 axis_point[1] + inward[1] * t,
                 axis_point[2] + inward[2] * t)
        profile.append({
            "the_t_mm": round(t, 2),
            "the_r_mm": round(math.hypot(point[0], point[1]), 2),
            "the_material": _the_material_at(shape, point, inward, step_mm),
        })
    return profile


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
    names = {index: name for index, name in enumerate(assembly)}

    bosses = v30_cover_positions.the_positions(cover)
    by_row: dict[float, list[dict[str, Any]]] = {}
    for boss in bosses:
        by_row.setdefault(boss["the_row_z_mm"], []).append(boss)

    out_rows = []
    print("=== THE PATH ALONG ONE FASTENER AXIS PER ROW ===")
    for z in sorted(by_row):
        boss = by_row[z][0]
        panel_name = boss["the_panel"]
        panel = cover.components[panel_name]
        axis = boss["the_axis_point"]
        outward = boss["the_axis_outward"]
        inward = (-outward[0], -outward[1], -outward[2])
        print()
        print("  z = %+7.1f  the panel = %s" % (z, panel_name))
        print("    the axis starts at r %.2f, z %.2f"
              % (math.hypot(axis[0], axis[1]), axis[2]))
        # the walk: 90 mm inward covers every case
        span = 90.0
        step = 0.5
        panel_profile = _the_walk(panel, axis, inward, span, step)
        # the machine's structure, one part at a time
        machine_profiles = {}
        for index, other in enumerate(assembly.values()):
            name = names.get(index, "solid_%d" % index)
            if name == panel_name or name.startswith("fixed_cover_"):
                continue
            prof = _the_walk(other, axis, inward, span, step)
            if any(item["the_material"] for item in prof):
                machine_profiles[name] = prof
        # summarise the panel's own material as contiguous bands
        bands = []
        for item in panel_profile:
            if item["the_material"]:
                if bands and abs(bands[-1][1] - item["the_t_mm"]) < 1e-6:
                    bands[-1][1] = item["the_t_mm"]
                else:
                    bands.append([item["the_t_mm"], item["the_t_mm"]])
        print("    THE PANEL's OWN MATERIAL, along the axis (t = mm inward):")
        for start, end in bands:
            print("      t %6.2f .. %6.2f   (r %6.2f .. %6.2f)"
                  % (start, end,
                     math.hypot(axis[0], axis[1]) - start * math.cos(0.0),
                     math.hypot(axis[0], axis[1]) - end))
        for name, prof in machine_profiles.items():
            machine_bands = []
            for item in prof:
                if item["the_material"]:
                    if machine_bands and \
                            abs(machine_bands[-1][1] - item["the_t_mm"]) < 1e-6:
                        machine_bands[-1][1] = item["the_t_mm"]
                    else:
                        machine_bands.append([item["the_t_mm"], item["the_t_mm"]])
            if machine_bands:
                print("    the machine: %s at t %s"
                      % (name,
                         ", ".join("%.2f..%.2f" % (b[0], b[1])
                                   for b in machine_bands)))
        out_rows.append({
            "the_row_z_mm": z,
            "the_panel": panel_name,
            "the_axis": [round(value, 3) for value in axis],
            "the_panel_bands": bands,
            "the_machine": {name: [
                [b[0], b[1]] for b in [
                    [item["the_t_mm"], item["the_t_mm"]]
                    for item in prof if item["the_material"]]]
                for name, prof in machine_profiles.items()},
        })

    # ---- the negative control ----
    print()
    print("=== THE NEGATIVE CONTROL ===")
    # an axis that is 25 mm away from the real hole must NOT give the
    # same answer -- the boss and the hole are local features
    boss = by_row[min(by_row)][0]
    axis = boss["the_axis_point"]
    outward = boss["the_axis_outward"]
    inward = (-outward[0], -outward[1], -outward[2])
    tangent = (-outward[1], outward[0], 0.0)
    offset_axis = (axis[0] + tangent[0] * 25.0,
                   axis[1] + tangent[1] * 25.0,
                   axis[2])
    panel = cover.components[boss["the_panel"]]
    real = _the_walk(panel, axis, inward, 30.0, 0.5)
    offset = _the_walk(panel, offset_axis, inward, 30.0, 0.5)
    real_count = sum(1 for item in real if item["the_material"])
    offset_count = sum(1 for item in offset if item["the_material"])
    print("  on the real axis: %d of %d steps are in material"
          % (real_count, len(real)))
    print("  on an axis 25 mm away: %d of %d steps are in material"
          % (offset_count, len(offset)))
    print("  the boss is a LOCAL feature, so the two must differ")
    control_ok = real_count != offset_count
    print("  THE CONTROL: %s"
          % ("PASSES -- the walk sees the local features, not a blur"
             if control_ok else "FAILS"))

    out = {"the_rows": out_rows, "the_control_ok": control_ok}
    out_file = HERE / "v30_screw_path.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

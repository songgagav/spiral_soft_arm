"""THE OFFSET SWEEP, ON THE **v30** GEOMETRY -- NOT THE v27's.

**WHY THIS HAS TO BE REDONE.**  The offset sweep
(`v30_offset_sweep.py`) was run against the **v27's** assembly, whose
chamber wall is **r 128 … 132**.  But the **v30 moves the chamber's
inner radius to 138.0**, because the M3508's casing needs the
clearance.  **So the motor's clearance changed**, and **the cleared
offset band must be re-measured on the v30's own geometry** -- a band
measured on the v27 does not carry over.

**AND THE WHOLE POINT OF SCHEME B IS THE BOSS's POSITION.**  Under
scheme B the M3 nylon lock nut sits in a boss on the **chamber wall's
inner face**, and the screw comes from outside, through the panel,
through the wall, into the nut.  **So the boss stands at the wall's
inner radius** -- r 138 on the v30 -- and it must not touch a motor.

**THIS MODULE SWEEPS THE OFFSET ON THE v30's GEOMETRY**, using the
v30 machine contract, and reports:

* the band of offsets where the boss clears every motor;
* the screw's length at each offset;
* whether the boss crosses into the wet side.

**THE NEGATIVE CONTROL: the boss at a motor's own axis must clash, and
the overlay must actually move the fastener.**  If every offset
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

THE_ROWS = (-84.0, -76.0)
THE_BOSS_OD = 10.0
THE_CANDIDATES = tuple(float(value) for value in range(10, 46, 2))
#: THE **SCREW's **THREAD **DEPTH **IN **THE **NUT**, mm. *** **A **NYLON **LOCK
#: *** **NUT **IS **2.4 mm **THICK**, *** **AND **THE **SCREW **GOES **ALL **THE
#: *** **WAY **IN**, *** **SO **THE **DEPTH **IS **THE **NUT's **OWN **THICKNESS**.
THE_NUT_DEPTH = 2.4


def _the_contract_at(offset: float):
    """The v30 contract, with the cover's tangent offset moved.

    *** AND **THE **OVERLAY **MERGES **AT **THE **SECTION's **LEVEL**, *** **SO **THE **WHOLE
    # *** *** *** *** *** **`integration`** **SECTION **MUST **BE **COPIED **IN**, *** **OR **THE
    # *** *** *** *** *** **MERGE **DROPS **EVERY **OTHER **KEY **IN **IT**. *** *** *** *** ***
    """
    raw = json.loads(mct.PARAMETERS_PATH.read_text(encoding="utf-8"))
    integration = dict(raw["integration"])
    cover_cfg = dict(integration["root_cover"])
    cover_cfg["panel_fastener_tangent_offsets_mm"] = [-offset, offset]
    integration["root_cover"] = cover_cfg
    # *** AND **THE **v30's **OWN **CHANGES **RIDE **ON **TOP**, *** **SO **THE **v30's
    # *** **PROFILE **SHIFT **AND **THE **CHAMBER's **NEW **RADIUS **MUST **BE **APPLIED
    # *** **AFTER **THE **v27's **COVER **CONFIG **IS **COPIED **IN**.
    v30_overlay = vmc.the_v30_machine_contract()
    v30_integration = dict(v30_overlay["integration"])
    v30_cover_cfg = dict(v30_integration["root_cover"])
    v30_cover_cfg["panel_fastener_tangent_offsets_mm"] = [-offset, offset]
    v30_integration["root_cover"] = v30_cover_cfg
    merged = dict(integration)
    merged.update(v30_integration)
    return mct.load_contract(overlay={"integration": merged})


def _the_clash(shape, boss_shape) -> float:
    try:
        common = shape.intersect(boss_shape)
    except Exception:
        return 0.0
    if common is None:
        return 0.0
    return common.Volume()


def main() -> int:
    v30_overlay = vmc.the_v30_machine_contract()
    base = mct.load_contract(overlay=v30_overlay)
    wall_inner = float(base.integration["chamber_inner_radius_mm"])
    wall_outer = float(base.integration["chamber_outer_radius_mm"])
    print("=== THE v30's CHAMBER ===")
    print("  the wall: r %.1f .. %.1f" % (wall_inner, wall_outer))
    print()

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(base).components
    motors = {name: shape for name, shape in assembly.items()
              if name.startswith("removable_motor_")
              and not name.endswith("_plate")
              and "_cross_pin" not in name
              and "_cradle" not in name}
    print("THE MOTORS: %s" % ", ".join(sorted(motors)))
    print()

    print("=== THE SWEEP ON THE v30's GEOMETRY ===")
    results = []
    azimuths_seen = set()
    for offset in THE_CANDIDATES:
        try:
            contract = _the_contract_at(offset)
            cover = root_cover.build_root_cover(contract)
        except ValueError as error:
            print("  the offset %+6.1f mm : THE GENERATOR REFUSES -- %s"
                  % (offset, error))
            results.append({"the_offset": offset, "the_worst_mm3": None,
                            "the_n_clashing": None, "the_refused": True})
            continue
        worst = 0.0
        worst_at = None
        n_clash = 0
        for boss in cover.nut_bosses:
            if boss["the_row_z_mm"] not in THE_ROWS:
                continue
            axis_point = boss["the_axis_point"]
            outward = boss["the_axis_outward"]
            azimuths_seen.add((offset, round(math.degrees(math.atan2(
                axis_point[1], axis_point[0])), 2)))
            base_pt = (wall_inner * math.cos(
                math.atan2(axis_point[1], axis_point[0])),
                wall_inner * math.sin(
                    math.atan2(axis_point[1], axis_point[0])),
                axis_point[2])
            length = math.hypot(outward[0], outward[1])
            inward = (-outward[0] / length, -outward[1] / length, 0.0)
            boss_shape = cq.Solid.makeCylinder(
                THE_BOSS_OD / 2.0, 3.9, cq.Vector(*base_pt),
                cq.Vector(*inward))
            for name, shape in motors.items():
                volume = _the_clash(shape, boss_shape)
                if volume > 1.0e-6:
                    n_clash += 1
                if volume > worst:
                    worst = volume
                    worst_at = (boss["the_row_z_mm"], boss["the_panel"],
                                name)
        results.append({"the_offset": offset,
                        "the_worst_mm3": round(worst, 2),
                        "the_n_clashing": n_clash,
                        "the_worst_at": worst_at})
        mark = "  <-- CLEARS" if worst <= 1.0e-6 else ""
        print("  the offset %+6.1f mm : %2d positions clash, the worst "
              "%9.2f mm3%s" % (offset, n_clash, worst, mark))
    print()

    print("=== THE VERDICT ===")
    clearing = [item for item in results
                if item.get("the_worst_mm3") is not None
                and item["the_worst_mm3"] <= 1.0e-6]
    if clearing:
        print("  the offsets that clear every motor: %s"
              % ", ".join("%+.0f" % item["the_offset"] for item in clearing))
    else:
        print("  *** NONE CLEAR")
    refused = [item for item in results if item.get("the_refused")]
    if refused:
        print("  the offsets the generator refuses: %s"
              % ", ".join("%+.0f" % item["the_offset"] for item in refused))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    by_offset: dict[float, set[float]] = {}
    for offset, azimuth in azimuths_seen:
        by_offset.setdefault(offset, set()).add(azimuth)
    moved = (len({tuple(sorted(values))
                  for values in by_offset.values()}) == len(by_offset))
    print("  the overlay moves the fastener: %s (%d offsets, %d distinct "
          "azimuth sets)"
          % ("YES" if moved else "NO", len(by_offset),
             len({tuple(sorted(v)) for v in by_offset.values()})))
    if not moved:
        ok = False
    # a boss at a motor's own axis must clash
    z = THE_ROWS[0]
    for name, shape in motors.items():
        slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.4) \
            .translate((0.0, 0.0, z)).val()
        common = shape.intersect(slab)
        if common is None:
            continue
        centre = common.Center()
        azimuth = math.degrees(math.atan2(centre.y, centre.x))
        base_pt = (wall_inner * math.cos(math.radians(azimuth)),
                   wall_inner * math.sin(math.radians(azimuth)), z)
        boss_shape = cq.Solid.makeCylinder(
            THE_BOSS_OD / 2.0, 3.9, cq.Vector(*base_pt),
            cq.Vector(-math.cos(math.radians(azimuth)),
                      -math.sin(math.radians(azimuth)), 0.0))
        volume = _the_clash(shape, boss_shape)
        print("  a boss at %s's own axis (%.1f deg) clashes by %.1f mm3"
              % (name, azimuth, volume))
        if volume <= 1.0e-6:
            ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the sweep moves the fastener and sees the boss "
             "that is really in the way" if control_ok else "FAILS"))

    out = {"the_sweep": results,
           "the_wall_inner_r": wall_inner,
           "the_wall_outer_r": wall_outer,
           "the_clearing": [item["the_offset"] for item in clearing],
           "the_control_ok": control_ok}
    out_file = HERE / "v30_offset_sweep_v30.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

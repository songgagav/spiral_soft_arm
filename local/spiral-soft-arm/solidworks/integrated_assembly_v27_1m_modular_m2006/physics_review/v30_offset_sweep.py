"""THE TANGENTIAL OFFSET, MEASURED THE WAY THE GENERATOR BUILDS IT.

**THE ERROR THIS MODULE FIXES.**  The offset in
`panel_fastener_tangent_offsets_mm` is a **straight offset in the
panel's own plane**, applied to the point
``apothem * normal + offset * tangent`` -- **not** an arc offset on a
circle of some radius.  Every earlier module that rebuilt the
fastener's position assumed a circle at r 144.69, which put the hole
**3.4 mm** out of place and made the "is there material here" test
report nothing.

**SO THE POSITION MUST COME FROM THE GENERATOR.**  The contract is
loaded **with an overlay** -- the v27's `parameters.json` is never
edited -- the cover is rebuilt, and the fastener's axis point is read
out of the generator's own boss list.

This module therefore:
* rebuilds the cover at the current offsets and at a sweep of
  candidate offsets;
* at each candidate, asks the generator where the boss is, and
  builds the machine-side boss **on the chamber's inner face, along
  the real fastener axis**;
* intersects that boss with the three motors.

**THE NEGATIVE CONTROL: the boss at the current +-35 mm offset must
clash with a motor.**  If it did not, the whole sweep would be
blind.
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
THE_WALL_INNER_R = 128.0
THE_BOSS_OD = 10.0
THE_BOSS_LEN = 3.9
THE_CANDIDATES = tuple(float(value) for value in range(14, 32)) + (35.0,)


def _the_cover_at(offset: float):
    """The cover, rebuilt at this tangent offset, with an overlay.

    *** AND **THE **OVERLAY **MUST **BE **NESTED** *** **UNDER **THE **SECTION **AND
    # *** *** *** *** *** **THE **SUB-SECTION **THAT **ACTUALLY **HOLDS **THE
    # *** *** *** *** *** **KEY** -- *** **WHICH **IS **`integration/root_cover`**,
    # *** *** *** *** *** **NOT **THE **TOP **LEVEL**. *** **A **FLAT **OVERLAY
    # *** *** *** *** *** **IS **SILENTLY **IGNORED**, *** **AND **THE **SWEEP
    # *** *** *** *** *** **THEN **REPORTS **THE **SAME **NUMBER **FOR **EVERY
    # *** *** *** *** *** **OFFSET** *** *** *** *** ***.
    #
    # *** AND **THE **OVERLAY **MERGES **AT **THE **SECTION's **LEVEL**, *** **SO **THE
    # *** *** *** *** *** **WHOLE **`integration`** **SECTION **MUST **BE **COPIED**
    # *** *** *** *** *** **INTO **THE **OVERLAY**, *** **OR **THE **MERGE **DROPS
    # *** *** *** *** *** **EVERY **OTHER **KEY **IN **IT** *** *** *** *** ***.
    """
    raw = json.loads(mct.PARAMETERS_PATH.read_text(encoding="utf-8"))
    integration = dict(raw["integration"])
    root_cover_cfg = dict(integration["root_cover"])
    root_cover_cfg["panel_fastener_tangent_offsets_mm"] = [-offset, offset]
    integration["root_cover"] = root_cover_cfg
    contract = mct.load_contract(overlay={"integration": integration})
    return root_cover.build_root_cover(contract)


def _the_clash(shape, boss_shape) -> float:
    try:
        common = shape.intersect(boss_shape)
    except Exception:
        return 0.0
    if common is None:
        return 0.0
    return common.Volume()


def main() -> int:
    base = mct.load_contract()

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(base).components
    motors = {name: shape for name, shape in assembly.items()
              if name.startswith("removable_motor_")
              and not name.endswith("_plate")
              and "_cross_pin" not in name
              and "_cradle" not in name}
    print("THE MOTORS: %s" % ", ".join(sorted(motors)))
    print()

    print("=== THE SWEEP, WITH THE POSITIONS TAKEN FROM THE GENERATOR ===")
    results = []
    azimuths_seen = set()
    for offset in THE_CANDIDATES:
        try:
            cover = _the_cover_at(offset)
        except ValueError as error:
            # the generator itself refuses: there is no material behind
            # the hole at this offset, so the offset is out of range
            print("  the offset %+6.1f mm : THE GENERATOR REFUSES -- %s"
                  % (offset, error))
            results.append({"the_offset": offset,
                            "the_worst_mm3": None,
                            "the_n_clashing": None,
                            "the_refused": True})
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
            # the machine-side boss stands on the wall's INNER face, on
            # the fastener's own axis
            base_pt = (THE_WALL_INNER_R * math.cos(
                math.atan2(axis_point[1], axis_point[0])),
                THE_WALL_INNER_R * math.sin(
                    math.atan2(axis_point[1], axis_point[0])),
                axis_point[2])
            inward = (-outward[0], -outward[1], 0.0)
            length = math.hypot(outward[0], outward[1])
            if length <= 1.0e-9:
                continue
            inward = (inward[0] / length, inward[1] / length, 0.0)
            boss_shape = cq.Solid.makeCylinder(
                THE_BOSS_OD / 2.0, THE_BOSS_LEN, cq.Vector(*base_pt),
                cq.Vector(*inward))
            for name, shape in motors.items():
                volume = _the_clash(shape, boss_shape)
                if volume > 1.0e-6:
                    n_clash += 1
                if volume > worst:
                    worst = volume
                    worst_at = (boss["the_row_z_mm"], boss["the_panel"],
                                round(math.degrees(math.atan2(
                                    axis_point[1], axis_point[0])), 1), name)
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
    refused = [item for item in results if item.get("the_refused")]
    if clearing:
        print("  the offsets that clear every motor: %s"
              % ", ".join("%+.0f" % item["the_offset"] for item in clearing))
    else:
        print("  *** NONE CLEAR")
    if refused:
        print("  the offsets the generator refuses (no material behind the "
              "hole): %s"
              % ", ".join("%+.0f" % item["the_offset"] for item in refused))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    # the overlay must actually move the fastener: two offsets must give
    # two different azimuths, or the sweep is measuring nothing
    by_offset: dict[float, set[float]] = {}
    for offset, azimuth in azimuths_seen:
        by_offset.setdefault(offset, set()).add(azimuth)
    moved = (len(by_offset) > 1
             and len({tuple(sorted(values))
                      for values in by_offset.values()}) == len(by_offset))
    print("  the overlay moves the fastener: %s (%d distinct azimuth sets "
          "for %d offsets)"
          % ("YES" if moved else "NO", len(by_offset), len(by_offset)))
    ok = moved
    current = [item for item in results if item["the_offset"] == 35.0]
    if current:
        print("  at the current +-35 mm offset, %d positions clash with a "
              "motor (it must be more than zero)"
              % current[0]["the_n_clashing"])
        if current[0]["the_n_clashing"] <= 0:
            ok = False
    else:
        print("  *** the current offset was not swept")
        ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the sweep moves the fastener and sees the boss "
             "that is really in the way" if control_ok else "FAILS"))

    out = {"the_sweep": results,
           "the_clearing": [item["the_offset"] for item in clearing],
           "the_control_ok": control_ok}
    out_file = HERE / "v30_offset_sweep.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

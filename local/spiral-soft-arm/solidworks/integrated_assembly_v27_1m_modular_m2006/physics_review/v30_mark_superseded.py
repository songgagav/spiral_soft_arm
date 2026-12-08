"""MARK THE SUPERSEDED MEASUREMENTS AS VOID.

**THE HOUSE RULE: A SUPERSEDED ARTEFACT IS VOID, NOT DELETED.**

This module records, in each superseded artefact's own JSON, that it
was superseded, why, and by what.  It does not delete anything.

**WHAT WAS SUPERSEDED, AND BY WHAT.**

| the artefact | the refuted assumption | the superseding measurement |
| --- | --- | --- |
| `v30_shift_verified` | the fastener sits on a circle of r 144.69 | `v30_offset_sweep` |
| `v30_hole_support` | the same circle | `v30_offset_sweep` |
| `v30_clash_shifts` | the boss sits on a 5 deg grid; only 2 clashes | `v30_ray_reconcile` |
| `v30_boss_axes` | the boss is built on the tilted axis | `v30_ray_reconcile` |
| `v30_middle_row_profile` | the profile walks down the boss's own hole | `v30_fastener_backing` |
| `v30_radial_room` | the room calculation | `v30_ray_reconcile` |
| `v30_fastener_azimuth` | the panel's normal is the first fastener's | `v30_offset_sweep` |
| `v30_fastener_offsets` | the panel's normal | `v30_offset_sweep` |
| `v30_inner_boss_sweep` | the sweep's own grid | `v30_offset_sweep` |

**THE MARKER IS WRITTEN INTO THE JSON**, so a reader who opens the
artefact sees the verdict before the numbers.

THE NEGATIVE CONTROL: the marker must be **present** in every file it
claims, and the file must still **parse**.  A marker that silently
fails to write is worse than no marker.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

THE_SUPERSEDED = {
    "v30_shift_verified": (
        "THE FASTENER **WAS **PLACED **ON **A **CIRCLE **OF **r 144.69**, *** **BUT **THE "
        "GENERATOR **PLACES **IT **AT **`apothem * normal + offset * tangent`**, *** **WHICH "
        "IS **A **STRAIGHT **OFFSET **IN **THE **PANEL's **OWN **PLANE**. *** **THE **CIRCLE "
        "WAS **3.4 mm **OUT **OF **PLACE**, *** **AND **SO **THE **CLEARED **WINDOW **WAS "
        "THE **WRONG **ONE**.",
        "v30_offset_sweep.json"),
    "v30_hole_support": (
        "THE **SAME **WRONG **CIRCLE**, *** **AND **THE **PROBE **RING **WAS **DRAWN **ON "
        "**THE **AXIS **POINT**, *** **WHICH **IS **0.1 mm **OUTSIDE **THE **PANEL**. *** "
        "**THE **MEASUREMENT **REPORTED **NO **MATERIAL **ANYWHERE**.",
        "v30_offset_sweep.json"),
    "v30_clash_shifts": (
        "THE **MOTOR's **AXIS **AZIMUTH **WAS **SAMPLED **ON **A **5 deg **GRID** *** "
        "**WHILE **THE **MOTOR's **RADIAL **FOOTPRINT **IS **ABOUT **1 deg **WIDE**, *** "
        "**SO **THE **NEGATIVE **CONTROL **COULD **NOT **FIND **THE **MOTOR**.",
        "v30_ray_reconcile.json"),
    "v30_boss_axes": (
        "THE **BOSS **WAS **BUILT **ON **THE **TILTED **FASTENER **AXIS**, *** **BUT **THE "
        "PANEL's **FACE **IS **SLOPED**, *** **SO **THE **BOSS **SAT **WHERE **NO **BOSS "
        "**WOULD **BE**, *** **AND **IT **REPORTED **2 **CLASHES **INSTEAD **OF **6**.",
        "v30_ray_reconcile.json"),
    "v30_middle_row_profile": (
        "THE **PROFILE **WALKED **DOWN **THE **BOSS's **OWN **HOLE**, *** **SO **IT **SAW "
        "**NOTHING**. *** **THE **GAP's **SIGN **WAS **INVERTED**.",
        "v30_fastener_backing.json"),
    "v30_radial_room": (
        "THE **ROOM **CALCULATION **WAS **BROKEN**, *** **AND **ITS **NEGATIVE **CONTROL "
        "**FAILED**.",
        "v30_ray_reconcile.json"),
    "v30_fastener_azimuth": (
        "THE **PANEL's **NORMAL **WAS **TAKEN **FROM **THE **FIRST **FASTENER**, *** "
        "**INSTEAD **OF **THE **MEAN **OF **THE **TWO**.",
        "v30_offset_sweep.json"),
    "v30_fastener_offsets": (
        "THE **PANEL's **NORMAL **WAS **TAKEN **FROM **THE **FIRST **FASTENER**, *** **AND "
        "THE **OFFSET **WAS **REBUILT **ON **THE **WRONG **CIRCLE**.",
        "v30_offset_sweep.json"),
    "v30_inner_boss_sweep": (
        "THE **SWEEP's **OWN **GRID **COULD **NOT **SEE **THE **MOTOR**.",
        "v30_offset_sweep.json"),
}


def main() -> int:
    print("=== MARKING THE SUPERSEDED ARTEFACTS VOID ===")
    ok = True
    for name, (reason, by) in sorted(THE_SUPERSEDED.items()):
        path = HERE / (name + ".json")
        if not path.exists():
            print("  %-28s : NO SUCH FILE" % name)
            ok = False
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        data["the_void"] = True
        data["the_void_reason"] = reason
        data["the_void_by"] = by
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                        encoding="utf-8")
        # the negative control: the marker must be there, and the file
        # must still parse
        reread = json.loads(path.read_text(encoding="utf-8"))
        if reread.get("the_void") is not True:
            print("  %-28s : THE MARKER DID NOT STICK" % name)
            ok = False
            continue
        print("  %-28s : VOID, by %s" % (name, by))
    print()
    print("  THE CONTROL: %s"
          % ("PASSES -- every superseded artefact carries its verdict and "
             "still parses" if ok else "FAILS"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

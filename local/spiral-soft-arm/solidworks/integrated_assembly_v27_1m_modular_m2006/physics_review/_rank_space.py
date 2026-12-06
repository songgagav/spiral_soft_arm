"""THE DESIGN SPACE, RANKED.

*** (2026-12-01) *** The sweep's shards are merged and ranked, and the
*** question is answered: *** DOES THE 1 m ARM IN TPU 95A CLOSE? *** ***

*** THE RANKING CRITERION: *** the design must satisfy ALL THREE:
***
*** | the constraint | the number | where it comes from |
*** |---|---|---|
*** | the core's stress | <= strength / 1.5 | the load path |
*** | the balanced margin | >= 1.5 | the core and the seat TOGETHER |
*** | the cable's bend | d/D >= 6.0 | UHMWPE's minimum bend radius |
***
*** AND THE REPORT MUST SHOW **WHY** each candidate passes or fails,
*** because a bare ranking hides which constraint binds -- and the
*** binding constraint is what the next design step has to move.
"""
import glob
import json
import sys

sys.path.insert(0, '.')

import v30_const as vc
import v30_seat as seat
import v30_rope as rope

SAFETY = seat.SAFETY

rows = []
for f in sorted(glob.glob("_v30_space_shard*.json")):
    with open(f, encoding="utf-8") as fh:
        rows.extend(json.load(fh))

print("=" * 126)
print("THE DESIGN SPACE, RANKED   (%d layouts)" % len(rows))
print("   the strength %.2f MPa (the printed part), the safety factor %.2f, "
      "the cable's minimum d/D %.1f"
      % (vc.STRENGTH, SAFETY, rope.MIN_BEND_D_OVER_D))
print("=" * 126)
print()

rows.sort(key=lambda r: -min(r["the_core_margin"], r["the_balanced"]))

print("  %-6s %-6s %-5s %-9s %-8s %-8s %-8s %-8s %-9s %s"
      % ("the len", "the tip", "n", "the turn", "the core", "core_m",
         "BALANCED", "the d/D", "the segs", "the verdict"))
for r in rows:
    core_ok = r["the_core_margin"] >= SAFETY
    seat_ok = r["the_balanced"] >= SAFETY
    rope_ok = r["the_worst_dod"] >= rope.MIN_BEND_D_OVER_D
    why = []
    if not core_ok:
        why.append("the CORE")
    if not seat_ok:
        why.append("the SEAT")
    if not rope_ok:
        why.append("the CABLE's BEND")
    verdict = ("*** PASSES ***" if not why
               else "fails on " + " and ".join(why))
    print("  %-6.0f %-6.1f %-5d %-9.4f %-8.3f %-8.4f %-8.4f %-8.3f %-9d %s"
          % (r["the_length"], r["the_tip_dia"], r["the_n"], r["the_dtheta"],
             r["the_core_mpa"], r["the_core_margin"], r["the_balanced"],
             r["the_worst_dod"], r["the_segments"], verdict))

print()
feas = [r for r in rows
        if r["the_core_margin"] >= SAFETY
        and r["the_balanced"] >= SAFETY
        and r["the_worst_dod"] >= rope.MIN_BEND_D_OVER_D]
print("  THE FEASIBLE DESIGNS: %d" % len(feas))
for r in feas:
    print("     the len %5.0f mm, the tip %4.1f mm, n = %2d, the turn "
          "%8.4f deg, the core %8.4fx, the balanced %8.4fx, the d/D %6.3f, "
          "%d segments, the largest %7.1f mm"
          % (r["the_length"], r["the_tip_dia"], r["the_n"], r["the_dtheta"],
             r["the_core_margin"], r["the_balanced"], r["the_worst_dod"],
             r["the_segments"], r["the_max_seg"]))

print()
print("  THE BINDING CONSTRAINT, COUNTED:")
for name, key, need in (("the core", "the_core_margin", SAFETY),
                         ("the seat", "the_balanced", SAFETY)):
    n_fail = sum(1 for r in rows if r[key] < need)
    print("     %-9s fails %d of %d" % (name, n_fail, len(rows)))
n_fail = sum(1 for r in rows if r["the_worst_dod"] < rope.MIN_BEND_D_OVER_D)
print("     %-9s fails %d of %d" % ("the cable", n_fail, len(rows)))

with open("_v30_space.json", "w", encoding="utf-8") as f:
    json.dump(rows, f, indent=1)
print()
print("  written: _v30_space.json")

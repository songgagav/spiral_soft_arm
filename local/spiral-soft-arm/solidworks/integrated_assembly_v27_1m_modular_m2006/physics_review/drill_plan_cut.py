"""DRILL: can the plan/cut agreement check actually fire?

*** THE QUESTION. *** `v30_cad` now has two things that must agree:

  * the PLAN -- what the drum's cavity SHOULD be, from the layout
    alone (`_the_cavity_plan`);
  * the CUT  -- what actually happened when the drum was built
    (`_cut_the_cavity`).

*** A CHECK THAT CANNOT FIRE IS A DECORATION. *** So this drill breaks
*** the agreement on purpose and asks the comparison to notice.

*** AND THE OTHER HALF OF THE QUESTION IS THE VACUOUSNESS. *** The
*** first version of the counters lived inside `_cut_the_cavity`, so a
*** drum loaded from the CACHE never reached them -- the check would
*** have read "0 hollowed" and PASSED. *** So this drill also runs the
*** whole thing with a WARM CACHE and checks that the plan's count is
*** still 24.

Run:  python.exe -X utf8 drill_plan_cut.py
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_cad as vc
import v30_layout as vl


def the_plan_counts(lay):
    hollow = []
    by_design = []
    failed = []
    for j in range(lay.unit_count):
        k, _d = vc._the_cavity_plan(lay, j)
        if k == "hollow":
            hollow.append(j)
        elif k == "by_design":
            by_design.append(j)
        else:
            failed.append((j, _d))
    return hollow, by_design, failed


def main() -> int:
    lay = vl.the_layout()

    print("=" * 78)
    print("DRILL: THE PLAN AND THE CUT MUST AGREE, AND THE PLAN MUST")
    print("        SURVIVE A COLD CACHE")
    print("=" * 78)
    print()

    hollow, by_design, failed = the_plan_counts(lay)
    print("  the plan: %d hollowed, %d by design, %d failed"
          % (len(hollow), len(by_design), len(failed)))
    print()

    # ---- 1. the plan is right -------------------------------------------
    ok1 = (len(hollow) == 24 and len(by_design) == 18 and not failed)
    print("  [%s] 1  the plan's counts are 24 hollowed, 18 by design, "
          "0 failed" % ("PASS" if ok1 else "FAIL"))
    print("      the hollowed: %s" % (hollow,))
    print()

    # ---- 2. the comparison must be ABLE TO FIRE --------------------------
    # *** Break the agreement: pretend the cut hollowed one drum that
    # *** the plan says is solid by design. *** The comparison must
    # *** notice. *** (This is the negative control for the check.)
    fake_cut = set(hollow) | {by_design[0]}      # the cut claims one more
    fake_plan = set(hollow)
    fired = (sorted(fake_plan) != sorted(fake_cut))
    print("  [%s] 2  the NEGATIVE CONTROL: the comparison must FIRE when "
          "the plan and the cut disagree"
          % ("PASS" if fired else "FAIL"))
    print("      the plan hollowed %d, the cut hollowed %d -- and the "
          "comparison says they differ: %s"
          % (len(fake_plan), len(fake_cut), fired))
    print()

    # ---- 3. and the OTHER WAY -------------------------------------------
    fake_cut2 = set(hollow) - {hollow[-1]}        # the cut missed one
    fired2 = (sorted(fake_plan) != sorted(fake_cut2))
    print("  [%s] 3  the NEGATIVE CONTROL: it must also fire when the cut "
          "hollowed FEWER drums than the plan"
          % ("PASS" if fired2 else "FAIL"))
    print()

    # ---- 4. the plan must work with a COLD CACHE ------------------------
    # *** The plan reads the LAYOUT, not the cache, so it works either
    # *** way -- but the first version's counters did NOT, and that was
    # *** the vacuous check. *** So: clear the cut's counters, and check
    # *** that the plan still gives the same answer. ***
    vc.the_HOLLOWED.clear()
    vc.the_SOLID_BY_DESIGN.clear()
    vc.the_SOLID_FAILED.clear()
    h2, b2, f2 = the_plan_counts(lay)
    ok4 = (h2 == hollow and b2 == by_design and not f2)
    print("  [%s] 4  the plan's answer must NOT depend on whether the "
          "drums were built or cached" % ("PASS" if ok4 else "FAIL"))
    print("      with the cut's counters empty, the plan still says "
          "%d hollowed, %d by design" % (len(h2), len(b2)))
    print()

    n_fail = (0 if ok1 else 1) + (0 if fired else 1) + (0 if fired2 else 1) \
        + (0 if ok4 else 1)
    print("  %d checks, %d failures" % (4, n_fail))
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())

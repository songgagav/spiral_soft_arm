"""THE BAND's RESULT -- WHERE THE DESIGN POINT GOES.

*** (2026-12-03) *** THE SWEEP ANSWERS "IS THERE A SOLUTION IN THE
*** 500-1600 mm BAND", AND THE USER's PREFERENCE IS: *** "2600MM 过于长,
*** 不方便组装及运输, 优先考虑 500-1000mm 的臂". ***

*** *** SO THE BAND's RESULT IS NOT JUST "FEASIBLE OR NOT" -- *** it is a
*** RANKING over the feasible points, and the ranking has to answer the
*** USER's ACTUAL question: *** which design should be built FIRST? ***

*** *** AND THE RANKING's CRITERIA ARE STATED, NOT ASSUMED: ***
***  1. THE LENGTH's HEADROOM: *** the arm must reach, and the shorter
***     the better for assembly and transport.
***  2. THE CORE's MARGIN: *** the printed 95A's strength against the
***     worst joint, with the 1.5 safety. *** THE MARGIN IS THE THING
***     THAT DECIDES THE LENGTH -- NOT THE MOTOR. *** See
***     [[the-motors-torque-does-not-contain-the-arm-length]].
***  3. THE ROPE's BEND: *** d/D, the tip's diameter against the rope.
***  4. THE PRINT: *** the segments, the biggest segment, and the
***     biggest diameter -- *** against the 250 x 210 mm bed. *** See
***     [[v29-print-segmentation-and-joint]].
***  5. THE SEGMENTS: *** fewer segments is easier to assemble.

*** *** AND THE RANKING IS DONE ON THE FULL CHAIN's NUMBERS, *** never on
*** the screen's, *** because the screen's tolerance is 10 % and the
*** ranking's whole job is to compare margins that differ by less than
*** that. *** See [[a-check-must-measure-against-the-law-it-verifies]].
"""
import sys
import os
import json

sys.path.insert(0, '.')

import v30_const as vc
import v30_rope as rope
import v29_print_segments as ps

HERE = os.path.dirname(os.path.abspath(__file__))
THE_JSON = os.path.join(HERE, "_v30_band.json")

# *** THE BED. *** THE REPO's OWN -- NOT A SECOND COPY. *** A third
# *** copy of a constant is the signal to make it an import. *** See
# *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
THE_BED = ps.DEFAULT_BED_MM


def the_rank(r):
    """THE SCORE, HIGHER IS BETTER.

    *** THE CORE's MARGIN IS THE HEADLINE, *** because it is what
    *** decides the length. *** BUT A MARGIN ALONE WOULD ALWAYS PICK THE
    *** SHORTEST ARM, *** which is not the same as the best arm -- so the
    *** LENGTH IS SCORED ON ITS OWN SCALE. ***
    """
    m = r["the_core_margin"]
    # *** THE LENGTH's BONUS: *** a shorter arm is easier to assemble
    # *** and to transport, *** which is the USER's stated preference.
    # *** AND THE BONUS IS BOUNDED, *** so it cannot buy a margin that
    # *** is too small to print.
    len_score = 1.0 + 0.5 * (1600.0 - r["the_length"]) / 1100.0
    core_score = min(m / 2.0, 2.0)
    dod_score = min(r["the_worst_dod"] / 10.0, 1.5) \
        if r["the_worst_dod"] else 0.0
    seg_score = 1.0 + 0.15 * (6 - min(r["the_segments"], 6))
    return core_score * len_score * dod_score * seg_score


def the_run():
    if not os.path.exists(THE_JSON):
        print("NO _v30_band.json -- the sweep has not finished")
        return 1
    with open(THE_JSON, encoding="utf-8") as f:
        d = json.load(f)
    full = d["the_full"]
    checked = d.get("the_screen_checked", {})
    feas = [r for r in full if r.get("the_ok")]

    print("THE 500-1600 mm BAND's RESULT", flush=True)
    print("=" * 118, flush=True)
    print()
    print("  the screen vs the full chain: %s compared, %s over 10 %%, "
          "the biggest %.4f %%"
          % (checked.get("the_n"), checked.get("the_n_diff"),
             100.0 * checked.get("the_worst", 0.0)), flush=True)
    print()
    print("  THE SCREENED: %d, THE FULL: %d, THE FEASIBLE: %d"
          % (len(d["the_screen"]), len(full), len(feas)), flush=True)
    print()

    if not feas:
        print("  *** NO FEASIBLE POINT IN THE BAND. ***", flush=True)
        # *** BUT THE BAND IS NOT EMPTY OF NEAR-MISSES, *** and they say
        # *** WHY it is empty. *** That is the useful answer.
        near = sorted(full, key=lambda r: -r.get("the_core_margin", 0.0))[:15]
        print()
        print("  THE NEAREST MISSES, AND WHAT EACH ONE FAILS", flush=True)
        print()
        print("  %6s %6s %6s %4s %10s %10s %8s %9s"
              % ("the len", "the tip", "the base", "n", "the core",
                 "BALANCED", "the d/D", "the bore"), flush=True)
        for r in near:
            print("  %6.0f %6.1f %6.1f %4d %10.4f %10.4f %8.3f %9.3f"
                  % (r["the_length"], r["the_tip"], r["the_base"], r["the_n"],
                     r.get("the_core_margin", 0.0), r.get("the_balanced", 0.0),
                     r.get("the_worst_dod") or 0.0,
                     r.get("the_bore_slack", 0.0)), flush=True)
        print()
        # *** WHY THEY FAIL, COUNTED. ***
        why = {"the_core": 0, "the_balanced": 0, "the_dod": 0, "the_bore": 0}
        for r in full:
            if r.get("the_core_margin", 0.0) < 1.5:
                why["the_core"] += 1
            if r.get("the_balanced", 0.0) < 1.5:
                why["the_balanced"] += 1
            if (r.get("the_worst_dod") or 0.0) < rope.MIN_BEND_D_OVER_D:
                why["the_dod"] += 1
            if r.get("the_bore_slack", 0.0) < 0.0:
                why["the_bore"] += 1
        print("  THE FAILURE COUNTS, OVER THE %d FULL-CHAIN POINTS:"
              % len(full), flush=True)
        for k in sorted(why):
            print("      %-14s %d" % (k, why[k]), flush=True)
        print()
        print("  *** AND THE LENGTHS THAT HAVE A POINT AT ALL: ***",
              flush=True)
        by_len = {}
        for r in full:
            by_len.setdefault(r["the_length"], []).append(r)
        for L in sorted(by_len):
            best = max(by_len[L], key=lambda r: r.get("the_core_margin", 0.0))
            print("      %6.0f mm: the best core margin %.4fx, the tip "
                  "%.1f, the base %.1f, n = %d"
                  % (L, best.get("the_core_margin", 0.0), best["the_tip"],
                     best["the_base"], best["the_n"]), flush=True)
        return 0

    print("  THE FEASIBLE POINTS", flush=True)
    print()
    print("  %6s %6s %6s %4s %8s %9s %9s %8s %9s %9s %5s %10s"
          % ("the len", "the tip", "the base", "n", "the turn", "the core",
             "BALANCED", "the d/D", "the bore", "the max seg", "segs",
             "the score"), flush=True)
    print()
    for r in sorted(feas, key=lambda r: (r["the_length"], r["the_n"],
                                         r["the_tip"])):
        print("  %6.0f %6.1f %6.1f %4d %8.3f %9.4f %9.4f %8.3f %9.3f "
              "%9.1f %5d %10.4f"
              % (r["the_length"], r["the_tip"], r["the_base"], r["the_n"],
                 r["the_dtheta"], r["the_core_margin"], r["the_balanced"],
                 r["the_worst_dod"], r["the_bore_slack"], r["the_max_seg"],
                 r["the_segments"], the_rank(r)), flush=True)
    print()

    # *** THE PRINT's FIT. *** The segments must go on the bed.
    print("  THE PRINT's FIT AGAINST THE %.0f x %.0f mm BED"
          % THE_BED, flush=True)
    print()
    over = [r for r in feas if r["the_max_seg"] > min(THE_BED)]
    print("  the feasible points whose longest segment exceeds %.0f mm: %d"
          % (min(THE_BED), len(over)), flush=True)
    if over:
        for r in sorted(over, key=lambda r: -r["the_max_seg"])[:10]:
            print("      the len %6.0f, the tip %4.1f, the base %5.1f, "
                  "n = %2d: the longest segment %8.1f mm, the diameter "
                  "%7.1f mm"
                  % (r["the_length"], r["the_tip"], r["the_base"], r["the_n"],
                     r["the_max_seg"], r["the_max_dia"]), flush=True)
    print()

    # *** THE RECOMMENDATION. ***
    ranked = sorted(feas, key=lambda r: -the_rank(r))
    print("  THE RECOMMENDATION, RANKED", flush=True)
    print()
    for i, r in enumerate(ranked[:10]):
        print("   %2d. the len %6.0f, the tip %4.1f, the base %5.1f, "
              "n = %2d, the turn %7.3f, the core %6.4fx, the balanced "
              "%6.4fx, the d/D %6.3f, %d segs, the score %8.4f"
              % (i + 1, r["the_length"], r["the_tip"], r["the_base"],
                 r["the_n"], r["the_dtheta"], r["the_core_margin"],
                 r["the_balanced"], r["the_worst_dod"], r["the_segments"],
                 the_rank(r)), flush=True)
    print()
    print("  THE LENGTHs WITH A SOLUTION: %s"
          % ", ".join("%.0f" % x for x in
                      sorted(set(r["the_length"] for r in feas))), flush=True)
    print()
    print("  *** AND THE FIRST ONE TO BUILD IS THE TOP OF THE RANKING, ***",
          flush=True)
    print("  *** WITHIN THE USER's 500-1000 mm PREFERENCE WHERE THE BAND",
          flush=True)
    print("  *** ALLOWS IT. ***", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(the_run())

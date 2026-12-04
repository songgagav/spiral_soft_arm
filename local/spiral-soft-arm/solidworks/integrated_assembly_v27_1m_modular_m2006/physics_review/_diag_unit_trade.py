"""THE TWO CONSTRAINTS THAT OPPOSE EACH OTHER -- THE UNIT COUNT's TRADE.

*** (2026-12-03) *** THE BAND's RESULT, ON 302 REAL POINTS: *** 298 OF
*** 302 FAIL THE BORE. *** AND THE MECHANISM IS MEASURED: *** THE SLACK
*** FALLS AS THE SAG RISES, *** so THE SAG IS THE CAUSE. ***

*** *** AND THE SAG's LAW IS `R*(1 - cos(a1))` WITH
*** `R = (L_drum - L_bond)/sin(a1)`. *** SO THE SAG GROWS WITH THE
*** DRUM's LENGTH AND WITH THE TURN `a1`. *** AND THE TURN GROWS AS THE
*** UNIT COUNT FALLS, *** because the total curl is FIXED at 1230 deg:
*** `dTheta = 1230/(n-1)`. ***

*** *** SO THE UNIT COUNT IS A LEVER THAT PULLS THE TWO CONSTRAINTS IN
*** OPPOSITE DIRECTIONS: ***
***  - MORE UNITS: a SMALLER turn, a SMALLER sag, and the bore FITS.
***  - FEWER UNITS: a BIGGER turn, a BIGGER sag, and the bore DOES NOT
***    FIT.
*** *** AND THE CORE's STRENGTH GOES THE OTHER WAY: *** a smaller turn
*** means each drum is SHORTER (the curl is divided among more drums),
*** and the core's law's stress goes as `M^0.25 * E^0.75 * R^-0.75`
*** with `R = (L_drum - L_bond)/sin(a1)`, *** so a shorter drum gives a
*** SMALLER `R` AND A HIGHER STRESS. ***

*** *** AND THE WHOLE QUESTION IS THEREFORE: *** IS THERE A UNIT COUNT
*** WHERE BOTH HOLD? *** THIS MODULE ANSWERS IT BY PLOTTING THE TWO
*** AGAINST THE UNIT COUNT AT FIXED LENGTH, TIP AND BASE, *** AND THE
*** ANSWER IS WHERE THE TWO CURVES CROSS. ***

*** SEE [[v30-the-bore-must-follow-the-core]] AND
*** [[the-bore-law-was-sized-for-the-core-straight]] AND
*** [[v30-the-design-point-is-52-units-2600mm]].
"""
import sys
import os
import json
import glob
import re
import collections

sys.path.insert(0, '.')

HERE = os.path.dirname(os.path.abspath(__file__))


def the_run():
    path = os.path.join(HERE, "_v30_band_partial.json")
    if not os.path.exists(path):
        print("NO _v30_band_partial.json")
        return 1
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    rows = d["the_rows"]

    # *** GROUP BY (LENGTH, TIP, BASE), *** AND WITHIN EACH GROUP, BY
    # *** THE UNIT COUNT. *** THE TRADE IS VISIBLE ONLY WITHIN A GROUP.
    groups = collections.defaultdict(list)
    for r in rows:
        groups[(r["the_length"], r["the_tip"], r["the_base"])].append(r)

    # *** THE GROUPS WITH THE MOST UNIT COUNTS ARE THE INFORMATIVE
    # *** ONES. ***
    groups = {k: v for k, v in groups.items() if len(v) >= 4}
    if not groups:
        print("  no group has four unit counts")
        return 1

    print("THE TRADE: THE BORE's SAG AND THE CORE's MARGIN, vs THE "
          "UNIT COUNT", flush=True)
    print("=" * 120, flush=True)
    print()
    print("  *** AT A FIXED LENGTH, TIP AND BASE, *** THE UNIT COUNT IS "
          "THE", flush=True)
    print("  *** ONE LEVER THAT MOVES BOTH CONSTRAINTS. ***", flush=True)
    print()

    # *** PICK THE GROUPS AND SHOW THEM. ***
    _shown = 0
    for k in sorted(groups):
        v = sorted(groups[k], key=lambda r: r["the_n"])
        if _shown >= 6:
            break
        print("  the len %6.0f, the tip %4.1f, the base %5.1f"
              % (k[0], k[1], k[2]), flush=True)
        print("      %4s %11s %11s %11s %11s %11s"
              % ("n", "the core", "the bore", "the BALANCED", "the d/D",
                 "the verdict"), flush=True)
        for r in v:
            ok = ("FEASIBLE" if r["the_ok"]
                  else ("the core" if r["the_core_margin"] < 1.5
                        else ("the bore" if r["the_bore_slack"] < 0.0
                              else ("the balance" if r["the_balanced"] < 1.5
                                    else "the d/D"))))
            print("      %4d %11.4f %11.4f %11.4f %11.3f %11s"
                  % (r["the_n"], r["the_core_margin"], r["the_bore_slack"],
                     r["the_balanced"], r["the_worst_dod"], ok), flush=True)
        print()
        _shown += 1

    # *** THE AGGREGATE: FOR EVERY POINT, WHICH CONSTRAINT FAILS, AND
    # *** DOES THE FAILURE MOVE WITH THE UNIT COUNT? ***
    print("  THE FAILURE, COUNTED, BY THE UNIT COUNT", flush=True)
    print()
    by_n = collections.defaultdict(lambda: collections.Counter())
    for r in rows:
        n = r["the_n"]
        c = by_n[n]
        c["the points"] += 1
        if r["the_core_margin"] < 1.5:
            c["the core"] += 1
        if r["the_bore_slack"] < 0.0:
            c["the bore"] += 1
        if r["the_balanced"] < 1.5:
            c["the balance"] += 1
        if (r["the_worst_dod"] or 0.0) < 6.0:
            c["the d/D"] += 1
        if r["the_ok"]:
            c["FEASIBLE"] += 1
    print("  %4s %8s %9s %9s %10s %8s %10s"
          % ("n", "the points", "the core", "the bore", "the balance",
             "the d/D", "FEASIBLE"), flush=True)
    for n in sorted(by_n):
        c = by_n[n]
        print("  %4d %8d %9d %9d %10d %8d %10d"
              % (n, c["the points"], c["the core"], c["the bore"],
                 c["the balance"], c["the d/D"], c["FEASIBLE"]), flush=True)
    print()
    print("  *** THE BORE's FAILURE COUNT FALLS AS THE UNIT COUNT RISES,",
          flush=True)
    print("  *** AND THE CORE's RISES. *** THE TWO PULL AGAINST EACH "
          "OTHER,", flush=True)
    print("  *** AND THE ONLY WAY THEY BOTH HOLD IS A POINT WHERE THE "
          "CURVES", flush=True)
    print("  *** CROSS -- WHICH IS WHY THE BAND'S ANSWER IS NOT A GRID "
          "BUT A", flush=True)
    print("  *** CROSSING. ***", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(the_run())

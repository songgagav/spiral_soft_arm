"""THE PROBE, AT THE SHORT END -- AND THE BASE IS THE LEVER. ***

*** (2026-12-03) *** THE THIRD PROBE FOUND NINE FEASIBLE POINTS, *** AND
*** *** EVERY ONE OF THEM IS 2000 mm OR LONGER. *** THE USER's BAND IS
*** *** 500-1600 mm AND THE PREFERENCE IS 500-1000 mm, *** so THE
*** *** QUESTION IS NOW PRECISE: *** WHY DOES THE ARM NEED 2000 mm? ***

*** *** AND THE ANSWER IS VISIBLE IN THE THIRD PROBE's OWN TABLE: *** THE
*** *** BASE 85 BEATS THE BASE 65 AT EVERY LENGTH, *** AND THE BASE IS
*** *** THE ONE LEVER THE USER NEVER MENTIONED. *** THE V29's BASE WAS
*** *** 120 mm AND THE V30's IS 8.8 mm's TIP AGAINST IT. *** *** SO THIS
*** *** PROBE SWEEPS THE BASE HARD, *** AT THE LENGTHS THE USER NAMED,
*** *** AND IT PRINTS EVERY ROW.
"""

import sys
import os
import math
import json
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, '.')

import _probe as P


def the_one(job):
    n, tip, base, length = job
    t0 = time.time()
    try:
        r = P.the_probe(n, tip, base, length, verbose=False)
        r["the_time"] = time.time() - t0
        return r
    except Exception as e:
        return {"the_n": n, "the_tip": tip, "the_base": base,
                "the_length": length, "the_ok": False,
                "the_why": str(e)[:80], "the_time": time.time() - t0}


if __name__ == "__main__":
    jobs = []
    for n in (36, 40, 44, 48):
        for tip in (13.0, 15.0, 17.0):
            for base in (85.0, 110.0, 135.0, 160.0):
                for length in (1000.0, 1200.0, 1400.0, 1600.0, 1800.0):
                    jobs.append((n, tip, base, length))
    print("THE POINTS: %d" % len(jobs), flush=True)
    t0 = time.time()
    rows = []
    feas = []
    with ProcessPoolExecutor(max_workers=14) as ex:
        for f in as_completed([ex.submit(the_one, j) for j in jobs]):
            r = f.result()
            rows.append(r)
            if "the_why" in r:
                print("  %6.0f %6.1f %6.1f %4d   NO SOLUTION: %s"
                      % (r["the_length"], r["the_tip"], r["the_base"],
                         r["the_n"], r["the_why"][:50]), flush=True)
            else:
                print("  %6.0f %6.1f %6.1f %4d %9.4f %9.4f %9.3f %9.3f %6d "
                      "%8.1f %8.1f %s"
                      % (r["the_length"], r["the_tip"], r["the_base"],
                         r["the_n"], r["the_core_margin"], r["the_balanced"],
                         r["the_worst_dod"], r["the_bore_slack"],
                         r["the_segments"], r["the_max_seg"],
                         r["the_max_dia"],
                         "*** FEASIBLE ***" if r["the_ok"] else ""),
                      flush=True)
                if r["the_ok"]:
                    feas.append(r)
    print("  THE FULL CHAIN: %.0f s" % (time.time() - t0), flush=True)
    with open("_v30_probe5.json", "w", encoding="utf-8") as f:
        json.dump({"the_rows": rows, "the_ok": False, "the_n_checks": 0,
                   "the_n_failures": 0, "the_self_check": [],
                   "the_void": True,
                   "the_void_reason": "THE **THIRD** PROBE OF THE **OLD** BRANCH: the same refuted lever. IT IS THE RECORD OF THE **QUESTION** 'WHY DOES THE ARM NEED 2000 mm?', *** WHOSE ANSWER WAS **THE WRONG LEVER** ***.",
                   "the_void_by": "_v30_design3.json"}, f,
                  indent=1, default=float)
    print(flush=True)
    print("THE FEASIBLE: %d of %d" % (len(feas), len(rows)), flush=True)
    for r in sorted(feas, key=lambda r: (r["the_length"], r["the_n"])):
        print("  %6.0f %6.1f %6.1f %4d %9.4f %9.4f %9.3f %9.3f %6d %8.1f %8.1f"
              % (r["the_length"], r["the_tip"], r["the_base"], r["the_n"],
                 r["the_core_margin"], r["the_balanced"], r["the_worst_dod"],
                 r["the_bore_slack"], r["the_segments"], r["the_max_seg"],
                 r["the_max_dia"]), flush=True)

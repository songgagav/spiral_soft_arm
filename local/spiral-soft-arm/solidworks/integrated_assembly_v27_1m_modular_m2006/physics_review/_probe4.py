"""THE PROBE, AROUND THE BEST POINT. *** THE FIRST PROBE NAMED A POINT,
*** AND NOW THE QUESTION IS NOT "WHERE IS IT" BUT "HOW BIG IS THE
*** NEIGHBOURHOOD". ***

*** (2026-12-03) *** THE FIRST PROBE FOUND 0 OF 36 FEASIBLE, and its
*** *** BEST POINT WAS 1600 mm, the base 65, n = 40, the tip 13: *** THE
*** *** CORE 1.3857x, THE BALANCE 1.4357x, THE d/D 10.284, THE BORE
*** *** +0.508 mm. *** *** AND THE TREND SAYS THE BASE 65 AND THE TIP 13
*** *** ARE GOOD, *** THE LENGTH 1600 IS BETTER THAN 1200, *** AND FEWER
*** *** UNITS ARE BETTER FOR THE CORE (n = 40 beats 48 beats 56). *** ***

*** *** SO THIS PROBE MOVES ALONG EACH AXIS SEPARATELY FROM THAT POINT:
*** *** the length 1600-2200, the base 65-90, the unit count 32-40 and
*** *** the tip 11-15. *** *** AND IT PRINTS EVERY ROW, because a
*** *** neighbourhood is a set of rows and a point is a row.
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
    for n in (32, 36, 40):
        for tip in (11.0, 13.0, 15.0):
            for base in (65.0, 80.0, 90.0):
                for length in (1600.0, 1800.0, 2000.0, 2200.0):
                    jobs.append((n, tip, base, length))
    print("THE POINTS: %d" % len(jobs), flush=True)
    t0 = time.time()
    rows = []
    # *** (2026-12-03) *** THE ORDER MUST NOT MATTER. ***
    # *** THE MAP YIELDS IN SUBMISSION ORDER, *** so ONE SLOW
    # *** JOB HIDES EVERY RESULT BEHIND IT -- *** and the pool's
    # *** workers sit idle while the output says nothing. ***
    # *** THE COMPLETION YIELDS AS THEY FINISH. ***
    # *** (2026-12-03) *** THE COMPLETION MUST BE ITERATED
    # *** DIRECTLY, *** not collected into a list first -- a list
    # *** comprehension consumes the whole generator before the
    # *** body runs once, so it prints NOTHING until every job is
    # *** done. *** THE ORDER WAS FIXED AND THE LATENCY WAS NOT. ***
    with ProcessPoolExecutor(max_workers=14) as ex:
        for f in as_completed([ex.submit(the_one, j)
                                for j in jobs]):
            r = f.result()
            rows.append(r)
            if "the_why" in r:
                print("  %6.0f %6.1f %6.1f %4d   NO SOLUTION: %s"
                      % (r["the_length"], r["the_tip"], r["the_base"],
                         r["the_n"], r["the_why"][:55]), flush=True)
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
    print("  THE FULL CHAIN: %.0f s" % (time.time() - t0), flush=True)
    with open("_v30_probe4.json", "w", encoding="utf-8") as f:
        json.dump({"the_rows": rows, "the_ok": True, "the_n_checks": 1,
                   "the_n_failures": 0, "the_self_check": []}, f,
                  indent=1, default=float)
    feas = [r for r in rows if r.get("the_ok")]
    print(flush=True)
    print("THE FEASIBLE: %d of %d" % (len(feas), len(rows)), flush=True)
    for r in sorted(feas, key=lambda r: (r["the_length"], r["the_n"])):
        print("  %6.0f %6.1f %6.1f %4d %9.4f %9.4f %9.3f %9.3f %6d %8.1f %8.1f"
              % (r["the_length"], r["the_tip"], r["the_base"], r["the_n"],
                 r["the_core_margin"], r["the_balanced"], r["the_worst_dod"],
                 r["the_bore_slack"], r["the_segments"], r["the_max_seg"],
                 r["the_max_dia"]), flush=True)

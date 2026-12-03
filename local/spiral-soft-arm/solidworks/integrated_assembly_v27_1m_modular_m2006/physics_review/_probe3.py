"""THE PROBE, EXTENDED. *** THE TREND POINTS SOMEWHERE, SO GO THERE. ***

*** (2026-12-03) *** THE FIRST PROBE MEASURED 36 POINTS AND READ:
*** *** THE LENGTH RAISES THE CORE AND THE BALANCE (1200 -> 1600 mm
*** *** moved the core from 1.0630 to 1.3361 and the balance from
*** *** 1.0990 to 1.4189), *** THE BASE 65 BEATS THE BASE 45 ON EVERY
*** *** MEASURE, *** and the tip 13 beats the tip 15 on the core while
*** *** the tip 15 beats it on the balance. *** *** AND THE BEST POINT
*** *** WAS 1600 / 65 / 48 / 13 AT THE CORE 1.3354 AND THE BALANCE
*** *** 1.3455 -- *** so the answer is FURTHER ALONG THE SAME
*** *** DIRECTIONS. *** *** SO THIS PROBE GOES FURTHER: the lengths
*** *** 1600-2200, the bases 65-85, the unit counts 48-64 and the tips
*** *** 12-16. *** *** AND EVERY ROW IS PRINTED, because the trend is
*** *** the answer.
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
    for n in (48, 56, 64):
        for tip in (12.0, 14.0, 16.0):
            for base in (65.0, 85.0):
                for length in (1800.0, 2000.0, 2200.0):
                    jobs.append((n, tip, base, length))
    print("THE POINTS: %d" % len(jobs), flush=True)
    t0 = time.time()
    rows = []
    n_done = 0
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
            n_done += 1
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
    with open("_v30_probe3.json", "w", encoding="utf-8") as f:
        json.dump({"the_rows": rows, "the_ok": False, "the_n_checks": 0,
                   "the_n_failures": 0, "the_self_check": [],
                   "the_void": True,
                   "the_void_reason": 'THE **SECOND** PROBE OF THE **OLD** BRANCH: the same refuted lever.',
                   "the_void_by": "_v30_design3.json"}, f,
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

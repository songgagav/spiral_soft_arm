"""THE PROBE, IN PARALLEL, OVER THE TWO LEVERS AND THE LENGTH. ***

*** (2026-12-03) *** THE PROBE ANSWERS ONE POINT IN ABOUT TWO MINUTES,
*** *** so IT NEEDS TO BE PARALLEL. *** *** AND THE GRID IS THE TWO
*** *** LEVERS *** (the unit count and the tip) *** CROSSED WITH THE
*** *** LENGTH, *** because the length moved the core's margin too
*** *** (measured: at n = 44 and the tip 11, the core is 0.9451 at
*** *** 1000 mm and 1.2546 at 1400 mm).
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
    # *** (2026-12-03) *** THE FIRST GRID WAS 540 POINTS, *** WHICH IS
    # *** *** TWO AND A HALF HOURS. *** *** AND THE THREE LEVERS SAY
    # *** *** WHERE TO LOOK: *** the unit count (the bore), the tip (the
    # *** *** balance) and the length (the core). *** *** SO THIS IS A
    # *** *** SMALLER GRID ON THE THREE OF THEM, *** AT THE RESOLUTION
    # *** *** THE MEASUREMENTS SUGGEST. *** *** AND EVERY ROW IS
    # *** *** PRINTED, *** because the TREND is the answer and the trend
    # *** *** is only visible if every row is printed.
    jobs = []
    for n in (40, 48, 56):
        for tip in (13.0, 15.0, 17.0):
            for base in (45.0, 65.0):
                for length in (1200.0, 1600.0):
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
            if r.get("the_ok"):
                print("  *** FEASIBLE *** the len %4.0f, the tip %4.1f, "
                      "the base %5.1f, n = %3d, the turn %7.3f, the core "
                      "%8.4fx, the balanced %8.4fx, the d/D %6.3f, the bore "
                      "%8.3f, %d segs, the max seg %6.1f mm, the max dia "
                      "%6.1f mm"
                      % (r["the_length"], r["the_tip"], r["the_base"],
                         r["the_n"], r["the_dtheta"], r["the_core_margin"],
                         r["the_balanced"], r["the_worst_dod"],
                         r["the_bore_slack"], r["the_segments"],
                         r["the_max_seg"], r["the_max_dia"]), flush=True)
            if "the_why" in r:
                print("  %6.0f %6.1f %6.1f %4d   NO SOLUTION: %s"
                      % (r["the_length"], r["the_tip"], r["the_base"],
                         r["the_n"], r["the_why"][:60]), flush=True)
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
    print("THE FULL CHAIN: %.0f s" % (time.time() - t0), flush=True)
    with open("_v30_probe.json", "w", encoding="utf-8") as f:
        json.dump({"the_rows": rows, "the_ok": False, "the_n_checks": 0,
                   "the_n_failures": 0, "the_self_check": [],
                   "the_void": True,
                   "the_void_reason": "THE **FIRST** PROBE OF THE **OLD** BRANCH: the cable's moment arm was `r_core + 0.875`, WHICH THE TOPOLOGICAL MEASUREMENT REFUTED.",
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

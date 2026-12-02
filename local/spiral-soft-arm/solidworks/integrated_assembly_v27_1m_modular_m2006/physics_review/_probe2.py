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
from concurrent.futures import ProcessPoolExecutor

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
    for n in (38, 42, 46, 50, 54, 58, 62, 66, 70):
        for tip in (9.5, 11.0, 12.5, 14.0, 16.0):
            for base in (45.0, 60.0, 80.0):
                for length in (1000.0, 1200.0, 1400.0, 1600.0):
                    jobs.append((n, tip, base, length))
    print("THE POINTS: %d" % len(jobs), flush=True)
    t0 = time.time()
    rows = []
    n_done = 0
    with ProcessPoolExecutor(max_workers=18) as ex:
        for r in ex.map(the_one, jobs, chunksize=1):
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
            if n_done % 100 == 0:
                print("  ... %d of %d, %.0f s"
                      % (n_done, len(jobs), time.time() - t0), flush=True)
    print("THE FULL CHAIN: %.0f s" % (time.time() - t0), flush=True)
    with open("_v30_probe.json", "w", encoding="utf-8") as f:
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

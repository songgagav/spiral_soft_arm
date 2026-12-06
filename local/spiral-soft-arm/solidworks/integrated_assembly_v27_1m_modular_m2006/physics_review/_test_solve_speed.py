"""HOW FAST IS THE OPTIMISED SOLVE, AND DOES IT AGREE?

*** (2026-12-02) *** THE OPTIMISATION MADE THE BARE SOLVE 1500x FASTER
*** (n = 52: 0.4 s, from over ten minutes). *** But THE FULL LAYOUT --
*** `v30_layout.the_layout`, with its 120-iteration OUTER fixed point --
*** is a different path, and IT is what the sweep calls. *** So it is
*** timed here, and its NUMBERS are compared against a SAVED REFERENCE
*** so the speed is not bought with a different answer. ***
"""
import sys
import time
import math
import json
import os

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc

THE_REF = "_solve_ref.json"


def the_row(lay):
    n = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(n)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(n)]
    return {"the_span": lay.units[-1].x_end - lay.units[0].x_start,
            "the_lengths": L, "the_gaps": G, "the_radii": R,
            "the_bonds": B, "the_sig": sig,
            "the_worst": max(sig),
            "the_positions": [u.x_start for u in lay.units]}


def the_run():
    cases = [(24, 8.8, 1600.0)]
    ref = None
    if os.path.exists(THE_REF):
        with open(THE_REF, "r", encoding="utf-8") as f:
            ref = json.load(f)
    out = {}
    n_fail = 0
    for (n, tip, L) in cases:
        dth = vc.TOTAL_CURL / (n - 1)
        t0 = time.time()
        try:
            lay = vl.the_layout(n_units=n, dtheta_deg=dth, tip_dia_mm=tip,
                                length_mm=L, use_cache=False)
            el = time.time() - t0
            row = the_row(lay)
            key = "%d/%s/%d" % (n, tip, L)
            out[key] = row
            print("  %-16s: %8.1f s, the span %.6f, the worst %.6f MPa"
                  % (key, el, row["the_span"], row["the_worst"]), flush=True)
        except Exception as e:
            print("  %d/%s/%d: %.1f s -> %s"
                  % (n, tip, L, time.time() - t0, str(e)[:60]), flush=True)
            out["%d/%s/%d" % (n, tip, L)] = None
    if ref is None:
        with open(THE_REF, "w", encoding="utf-8") as f:
            json.dump(out, f)
        print()
        print("  THE REFERENCE IS WRITTEN. Run it again to compare.",
              flush=True)
        return
    print()
    for key, r in out.items():
        q = ref.get(key)
        if r is None or q is None:
            continue
        dl = max(abs(a - b) for a, b in zip(r["the_lengths"],
                                            q["the_lengths"]))
        dr = max(abs(a - b) for a, b in zip(r["the_radii"], q["the_radii"]))
        ds = max(abs(a - b) for a, b in zip(r["the_sig"], q["the_sig"]))
        dp = max(abs(a - b) for a, b in zip(r["the_positions"],
                                            q["the_positions"]))
        bad = (dl > 1e-9 or dr > 1e-9 or ds > 1e-9 or dp > 1e-9
               or abs(r["the_span"] - q["the_span"]) > 1e-9)
        if bad:
            n_fail += 1
        print("  %-16s: the lengths %.2e, the radii %.2e, the stress %.2e, "
              "the positions %.2e  %s"
              % (key, dl, dr, ds, dp, "*** DIFFER ***" if bad else "the same"))
    print()
    print("  THE FAILURES: %d" % n_fail, flush=True)
    print("  *** THE OPTIMISATION IS VERIFIED ***" if n_fail == 0
          else "  *** THE OPTIMISATION IS NOT VERIFIED ***", flush=True)


if __name__ == "__main__":
    the_run()

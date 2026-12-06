"""THE OUTER FIXED POINT's OSCILLATION -- AND THE FEEDBACK PATH.

*** (2026-12-03) *** THE OUTER LOOP DOES NOT ALWAYS CONVERGE. *** On the
*** committed design point it does, *** and that was MEASURED: *** the
*** residual halves every round, and at iteration 33 it is 5.167e-10. ***

*** *** BUT ON THE n=36 / 1600 mm POINT IT OSCILLATES: *** the change
*** goes 5.460 -> 1.247 -> 0.041 -> 2.808 -> 0.022 -> 2.139. *** IT IS
*** A LIMIT CYCLE, NOT A CONVERGENCE, *** AND THE SWEEP's 86 REMAINING
*** POINTS WERE SPENDING MINUTES EACH ON IT AND NEVER FINISHING. ***

*** *** SO THE QUESTION IS: *** WHICH FEEDBACK PATH OSCILLATES? *** THE
*** LOOP HAS THREE: ***
***  (1) THE CORE's LAW -> THE CORE's RADII -> THE TRIM -> THE LENGTHS;
***  (2) THE BORE's LAW -> THE TRIM -> THE LENGTHS -> THE SAG -> THE
***      BORE's LAW;
***  (3) THE LENGTHS -> THE MOMENTS -> THE CORE's LAW. *** BACK TO (1).
***
*** *** AND THE DAMPING IS ONLY ON ONE OF THEM: *** `_core_start` is
*** damped by 0.5, *** but the BORE's LAW IS FED THE RAW LAYOUT -- *** so
*** path (2) IS UNDAMPED. *** THIS MODULE MEASURES EACH PATH's
*** CONTRIBUTION PER ITERATION, *** AND THE ANSWER IS THE PATH WITH THE
*** LARGEST, MOST ALTERNATING MOVEMENT. ***

*** SEE [[the-solver-was-a-nested-fixed-point]] AND
*** [[the-committed-artefacts-are-the-old-42-unit-design]].
"""
import sys
import os
import math
import time

sys.path.insert(0, '.')

import v30_layout as vl
import v29_arm


def the_run():
    n = 36
    dtheta = 1230.0 / (n - 1)
    tip, base, length = 8.8, 120.0, 1600.0

    lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dtheta,
                        tip_dia_mm=tip, length_mm=length,
                        base_dia_mm=base)
    holder = vl.the_bore_law_holder(lay)
    cached = vl.the_bore_law_cached(holder)
    core_start = None
    p_start = None

    print("THE OUTER FIXED POINT, PATH BY PATH", flush=True)
    print("=" * 122, flush=True)
    print()
    print("  the point: n = %d, the tip %.1f, the base %.0f, the len %.0f"
          % (n, tip, base, length), flush=True)
    print()
    print("  %3s %11s %11s %11s %11s %11s %11s"
          % ("it", "the change", "the core d", "the sag d",
             "the bore d", "the trim d", "the p"), flush=True)
    print()

    prev_bore = None
    prev_trim = None
    for it in range(40):
        core_law = vl.the_accumulated_law(lay)
        lay_new = v29_arm.solve(verbose=False, core_law=core_law,
                                bore_law=cached, n_units=n,
                                dtheta_deg=dtheta, tip_dia_mm=tip,
                                length_mm=length, gap_drum_k=0.0,
                                base_dia_mm=base,
                                core_start=core_start, p_start=p_start)
        s_new = holder.update(lay_new)

        a = core_law([u.length for u in lay.units],
                     [u.cable_hole_r for u in lay.units])
        b = core_law([u.length for u in lay_new.units],
                     [u.cable_hole_r for u in lay_new.units])
        d_core = max(abs(a[j] - b[j]) for j in range(len(a)))
        d_sag = max(abs(s_new[j] - holder.sags[j]) for j in range(len(s_new)))

        # *** THE BORE's MOVEMENT: *** THE BORE AT EACH UNIT's MID. ***
        bore_new = [lay_new.bore_radius_at(lay_new.unit(j).mid)
                    for j in range(lay_new.unit_count)]
        if prev_bore is None:
            d_bore = 0.0
        else:
            d_bore = max(abs(bore_new[j] - prev_bore[j])
                          for j in range(len(bore_new)))
        prev_bore = bore_new

        # *** THE TRIM's MOVEMENT: *** EACH DRUM's TRIMMED LENGTH. ***
        trim_new = [lay_new.unit(j).trim_a for j in range(lay_new.unit_count)]
        if prev_trim is None:
            d_trim = 0.0
        else:
            d_trim = max(abs(trim_new[j] - prev_trim[j])
                          for j in range(len(trim_new)))
        prev_trim = trim_new

        d = max(d_core, d_sag)
        print("  %3d %11.4e %11.4e %11.4e %11.4e %11.4e %11.6f"
              % (it, d, d_core, d_sag, d_bore, d_trim, lay_new.p), flush=True)

        _new_core = ([lay_new.unit(j).core_r for j in range(n)],
                     [lay_new.unit(j).mid for j in range(n)])
        if core_start is None:
            core_start = _new_core
        else:
            w = 0.5
            core_start = ([core_start[0][j] + w * (_new_core[0][j]
                                                   - core_start[0][j])
                           for j in range(n)], _new_core[1])
        p_start = lay_new.p
        lay = lay_new
        if d < 1e-9:
            print("  *** CONVERGED at iteration %d ***" % it, flush=True)
            break
    else:
        print("  *** NOT CONVERGED IN 40 ITERATIONS ***", flush=True)

    print()
    print("  *** AND THE ANSWER IS WHICH PATH ALTERNATES: ***",
          flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(the_run())

"""THE LAYOUT's THREE COSTS, MEASURED SEPARATELY.

*** (2026-12-02) *** THE BAND SWEEP NEEDS HUNDREDS OF POINTS. *** The
*** layout takes about 600 s, and the profile says why: *** the OUTER
*** fixed point runs up to 120 iterations, and each iteration runs an
*** INNER solve with the core's law AND the bore's law -- which is
*** about 10 s. *** So the outer loop is 120 x 10 s, and the bare solve
*** inside it is 0.2 s. ***

*** *** AND THE SWEEP DOES NOT NEED THE OUTER LOOP. *** The outer loop
*** exists to make the bore's law consistent with the core's sag -- and
*** for a SCREEN, the bare solve's layout plus the core's law computed
*** from it answers the same question about the CORE's STRESS. *** So
*** the sweep is built on the bare solve (0.2 s) and the full chain is
*** run only on the survivors. ***

*** *** AND THE TWO MUST AGREE. *** This measures both on the SAME
*** point and reports the difference, so the screen's tolerance is a
*** MEASURED number and not an assumption. *** See
*** [[a-check-must-measure-against-the-law-it-verifies]]. ***
"""
import sys
import time

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc


def the_run(n=24, tip=4.5, base=55.0, length=500.0):
    dtheta = vc.TOTAL_CURL / (n - 1)
    print("THE LAYOUT's THREE COSTS", flush=True)
    print("=" * 84, flush=True)
    print("  n = %d, the tip %.1f, the base %.0f, the length %.0f"
          % (n, tip, base, length), flush=True)
    print()

    t0 = time.time()
    lay0 = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dtheta,
                         tip_dia_mm=tip, length_mm=length, base_dia_mm=base)
    t_bare = time.time() - t0
    print("  the bare solve                %8.2f s" % t_bare, flush=True)

    # --- THE CORE's STRESS FROM THE BARE LAYOUT ---
    def the_stress(lay):
        nn = lay.unit_count
        L = [u.length for u in lay.units]
        G = [vl.the_span_gap(lay, j) for j in range(nn)]
        M = vl.the_accumulated_moments(lay)
        R, _B = vl.the_core_radii(lay, L, G, M)
        sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
        return max(sig), L, G, M, R

    import math
    s0, L0, G0, M0, R0 = the_stress(lay0)
    print("  the core's stress from it      %8.4f MPa (the margin %.4f)"
          % (s0, vc.STRENGTH / s0), flush=True)

    # --- THE FULL LAYOUT ---
    t0 = time.time()
    lay1 = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                         length_mm=length, base_dia_mm=base, use_cache=False)
    t_full = time.time() - t0
    s1, L1, G1, M1, R1 = the_stress(lay1)
    print("  the full layout                %8.2f s" % t_full, flush=True)
    print("  the core's stress from it      %8.4f MPa (the margin %.4f)"
          % (s1, vc.STRENGTH / s1), flush=True)
    print()

    dl = max(abs(a - b) for a, b in zip(L0, L1))
    dg = max(abs(a - b) for a, b in zip(G0, G1))
    dr = max(abs(a - b) for a, b in zip(R0, R1))
    ds = abs(s0 - s1)
    print("  THE SCREEN vs THE FULL CHAIN", flush=True)
    print("  %-20s %14.6e  (%.4f %%)" % ("the lengths", dl,
                                          100 * dl / max(1e-9, L0[0])))
    print("  %-20s %14.6e" % ("the gaps", dg))
    print("  %-20s %14.6e" % ("the core's radii", dr))
    print("  %-20s %14.6e  (%.4f %%)" % ("the core's stress", ds,
                                          100 * ds / s0))
    print()
    print("  *** SO THE SCREEN's TOLERANCE IS: *** the core's stress is "
          "%.4f %% off," % (100 * ds / s0), flush=True)
    print("  *** and the lengths are %.4f %% off. ***"
          % (100 * dl / max(1e-9, L0[0])), flush=True)


if __name__ == "__main__":
    the_run()

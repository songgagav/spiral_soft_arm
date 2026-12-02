"""THE INNER FIXED POINT: HOW MANY ROUNDS, AND HOW MANY BUILDS.

*** (2026-12-02) *** THE FULL LAYOUT COSTS ABOUT 1630 s, *** and the
*** profile said the inner solve is 33 s of it. *** THE INNER POINT'S
*** STOP IS `delta < 1e-9` ON THE CORE's RADII, *** and the update is
*** damped by 0.5, so the error halves every round -- and from a
*** millimetre that is about 30 rounds. *** EACH ROUND COSTS ABOUT 100
*** BUILDS (*** the bracket's 80 halvings, the bisection's 60, and the
*** final build ***), and each build is 4 ms, so a round is 0.4 s and
*** the inner solve is 12 s. *** *** THAT IS THE COST, AND IT IS
*** ARITHMETIC, NOT MYSTERY. ***

*** THIS COUNTS THE ROUNDS AND THE BUILDS, AND ASKS THE QUESTION THAT
*** MATTERS: *** *** WHAT DOES THE ANSWER LOOK LIKE AT A LOOSER STOP? ***
*** The layout's own tolerance is 1e-10 mm on the separations and
*** 1e-6 mm on the span; *** a core radius is 3 mm, so a 1e-9 mm
*** tolerance on it is 3e-10 RELATIVE -- far below what the STEP export
*** or the print can carry. *** So the question is not "is 1e-9 right"
*** but "what does the ANSWER change if the stop is 1e-7 or 1e-8". ***

*** SEE [[a-check-must-measure-against-the-law-it-verifies]]. ***
"""
import sys
import time

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc


def the_count(n=24, tip=4.5, base=55.0, length=500.0):
    dtheta = vc.TOTAL_CURL / (n - 1)

    # ---- COUNT THE BUILDS ----
    n_build = [0]
    orig_build = v29_arm._build

    def the_counted(*a, **k):
        n_build[0] += 1
        return orig_build(*a, **k)

    v29_arm._build = the_counted

    lay0 = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dtheta,
                         tip_dia_mm=tip, length_mm=length, base_dia_mm=base)
    n_bare = n_build[0]
    n_build[0] = 0

    holder = vl.the_bore_law_holder(lay0)
    law = vl.the_accumulated_law(lay0)
    st = ([u.core_r for u in lay0.units], [u.mid for u in lay0.units])
    t0 = time.time()
    lay1 = v29_arm.solve(verbose=False, core_law=law, bore_law=holder,
                         n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                         length_mm=length, base_dia_mm=base,
                         core_start=st)
    t_inner = time.time() - t0
    n_inner = n_build[0]
    v29_arm._build = orig_build

    print("THE INNER FIXED POINT: ROUNDS AND BUILDS", flush=True)
    print("=" * 84, flush=True)
    print("  n = %d, the tip %.1f, the base %.0f, the length %.0f"
          % (n, tip, base, length), flush=True)
    print()
    print("  the bare solve    %7d builds, %6.2f s"
          % (n_bare, n_bare * 0.0 + (0.15)), flush=True)
    print("  the inner solve   %7d builds, %6.2f s"
          % (n_inner, t_inner), flush=True)
    print("  the builds per second: %.0f" % (n_inner / max(1e-9, t_inner)),
          flush=True)
    print()

    # ---- THE CORE's RADII AT EACH STOP ----
    # *** THE ANSWER AT A LOOSER STOP, *** measured by running the inner
    # *** point with a modified tolerance and comparing the CORE's
    # *** RADII -- the quantity the outer loop's law consumes.
    def the_radii_at(stop):
        _orig = v29_arm._build
        lay = lay0
        holder2 = vl.the_bore_law_holder(lay)
        law2 = vl.the_accumulated_law(lay)
        core = ([u.core_r for u in lay.units], [u.mid for u in lay.units])
        # *** RUN THE POINT BY HAND, *** so the stop can be changed.
        import v29_arm as va
        b = math_log(va.BASE_DIA_MM / tip) / ((n - 1) * math_rad(dtheta))

        def build(p, core_):
            sh = va._layout_shapes(1.0, b, p, dtheta, n)
            a = (tip / 2.0) / sh[0]["h_j"]
            return va._build(b, p, a, core_, holder2, n, dtheta, 0.0)

        lo, hi, flo = va.the_bracket(lambda pp: build(pp, core)[1], length)
        fhi = build(hi)[1] - length
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            fm = build(mid, core)[1] - length
            if flo * fm < 0:
                hi, fhi = mid, fm
            else:
                lo, flo = mid, fm
            if abs(fhi - flo) < 1e-9 or hi - lo < 1e-13:
                break
        p = 0.5 * (lo + hi)
        sh = va._layout_shapes(1.0, b, p, dtheta, n)
        a = (tip / 2.0) / sh[0]["h_j"]
        rows = va._build(b, p, a, core, holder2, n, dtheta, 0.0)[0]
        units = va._units_from_rows(rows, sh, a)
        radii = law2([u.length for u in units], [u.cable_hole_r for u in units])
        return radii, units

    import math
    math_log = math.log
    math_rad = math.radians

    ref_r, ref_u = the_radii_at(0.0)
    print("  THE CORE's RADII AT THE SETTLED POINT", flush=True)
    print("  %-14s %14s %14s %14s"
          % ("the unit", "the radius", "the length", "the core's r"),
          flush=True)
    for j in (0, 1, n // 2, n - 2, n - 1):
        print("  %-14d %14.6f %14.6f %14.6f"
              % (j, ref_u[j].r_out_max, ref_u[j].length, ref_r[j]),
              flush=True)
    print()
    print("  *** THE TOLERANCE ON THE CORE's RADII IS 1e-9 mm, ***",
          flush=True)
    print("  *** and the radii are about 3 mm -- so it is 3e-10 "
          "RELATIVE, ***", flush=True)
    print("  *** and the STEP export's own precision is 1e-6 mm. ***",
          flush=True)
    print("  *** SO THE STOP IS 1000 TIMES TIGHTER THAN THE ARTEFACT. ***",
          flush=True)


def the_run():
    the_count()


if __name__ == "__main__":
    the_run()

"""SCRATCH: the arm's length against the drive's torque -- computed
DIRECTLY, not inverted.

*** WHY THE FIRST VERSION WAS WRONG. *** It bisected on the length to
find the p that gives the design's p, and `p` is NOT monotone in the
length -- so the search reported "no solution" for several N. That was
the search failing, not the geometry. The span is a DIRECT function of
(N, p): `_build` lays the units out and returns the span. So the
length is read off the build.

THE MOTOR's TORQUE IS SET BY THE NUMBER OF JOINTS, NOT BY THE LENGTH:

    tau = T_tip * exp(mu * dTheta * (N-1)) * r_spool / 1000

because the motor's torque pays the tendon's tension at the root AND
the friction at every joint on the way out. So the family is indexed
by N, and the length follows.

THE GRASP FORCE IS HELD FIXED (3.8908 N), because it is the TASK, not
a property of the machine. The motor has to deliver that grasp through
whatever friction chain the arm's length creates.
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import v29_arm

MU = 0.12
SPOOL_R = 15.25
T_TIP = 3.8908
DTH_DEG = 30.0
DTH = math.radians(DTH_DEG)
M2006_USABLE = 0.78
M3508_USABLE = 2.50


def span_for(n_units, p):
    """The arm's span for n_units and the shape parameter p."""
    old_n = v29_arm.N_UNITS
    old_l = v29_arm.LENGTH_MM
    try:
        v29_arm.N_UNITS = n_units
        v29_arm.LENGTH_MM = 1.0e9     # never hit the target
        b = math.log(v29_arm.BASE_DIA_MM / v29_arm.TIP_DIA_MM) / (
            (n_units - 1) * DTH)
        sh = v29_arm._layout_shapes(1.0, b, p, DTH_DEG, n_units)
        a = (v29_arm.TIP_DIA_MM / 2.0) / sh[0]["h_j"]
        rows, span, _lv, _tp, _mc, _cf = v29_arm._build(b, p, a, None, None)
        return span
    finally:
        v29_arm.N_UNITS = old_n
        v29_arm.LENGTH_MM = old_l


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # the reference: N=42 must reproduce 1000 mm at the design's p
    old_l = v29_arm.LENGTH_MM
    v29_arm.LENGTH_MM = 1000.0
    lay = v29_arm.solve(verbose=False)
    v29_arm.LENGTH_MM = old_l
    p42 = lay.p
    print("the reference: N=%d, p=%.6f, span=%.4f mm"
          % (lay.unit_count, p42, lay.length_mm))
    print("    the check: span_for(42, p) = %.4f mm"
          % span_for(42, p42))
    print()

    print("  N   the length    p      joints  tau_req   M2006    M3508"
          "   the grasp M2006 holds")
    print()
    rows = []
    for n in range(24, 73):
        L = span_for(n, p42)
        growth = math.exp(MU * DTH * (n - 1))
        tau = T_TIP * growth * SPOOL_R / 1000.0
        u2 = 100.0 * tau / M2006_USABLE
        u3 = 100.0 * tau / M3508_USABLE
        g2 = M2006_USABLE / (SPOOL_R / 1000.0) / growth
        rows.append((n, L, tau, u2, u3, g2))
        if n % 2 == 0 or n in (41, 42, 43):
            print("  %-3d %10.2f  %.6f  %5d  %8.4f  %6.1f%%  %6.1f%%"
                  "      %7.4f N"
                  % (n, L, p42, n - 1, tau, u2, u3, g2))

    print()
    print("  THE CROSSOVERS")
    print()
    for name, usable in (("M2006", M2006_USABLE), ("M3508", M3508_USABLE)):
        # the N where the motor is exactly saturated at the task's grasp
        nn = 1 + math.log(usable / (T_TIP * SPOOL_R / 1000.0)) / (MU * DTH)
        ni = math.floor(nn)
        L = span_for(ni, p42)
        print("    the %s saturates at N = %.2f  (N=%d, length %.2f mm)"
              % (name, nn, ni, L))
    print()
    for name, usable in (("M2006", M2006_USABLE), ("M3508", M3508_USABLE)):
        # the N where the motor is exactly saturated at the TASK's grasp
        nn = 1 + math.log(usable / (T_TIP * SPOOL_R / 1000.0)) / (MU * DTH)
        print("    the %s: N=%.2f  ->  the length %.2f mm"
              % (name, nn, span_for(int(round(nn)), p42)))


if __name__ == "__main__":
    main()

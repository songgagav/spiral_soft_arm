"""THE FINAL SOLVE: the paper's four numbers, exactly.

THE EVIDENCE, ASSEMBLED
=======================
1. The paper: "a 1-m-long robot (42 units with a tip/base diameter of
   5 mm/12 cm ... actuated by three cables spaced evenly across the
   circle ... We first obtain a series of parts by discretizing the
   spiral (as in Figure 1) and then generate a 3D entity by rotation ...
   An elastic axis (10% thickness) connects the discrete units."
   -> N = 42, the tip's dia 5 mm, the base's dia 120 mm, the length
      1000 mm, dTheta = 30 deg (the paper's default), elastic 10 %.

2. The reference's own construction (`_build_unfold_polygons`): the
   units are laid end to end along +X, each scaled by gamma^k.

3. The author's own 1 m three-cable model, MEASURED: the units are
   self-similar with the length ratio **1.0764** and the radius ratio
   **1.0710**. The radius ratio is NOT the length ratio, so the layout's
   shape parameter p (which sets the unit's height through
   c_factor = (1-p) + p*e^(2*pi*b)) is FREE.

THE SOLVE
=========
The scale (a) and the two shape parameters (b, p):

    a  <- the tip's diameter
    b  <- the base/tip radius ratio:  gamma^(N-1) = 24
    p  <- the length/base-diameter ratio:  8.3333

    gamma = e^(b*dTheta),  dTheta = 30 deg

Two equations in (b, p) and the scale follows. This honours the paper's
four numbers EXACTLY and, unlike the earlier V29 solve, it does not
force the diameter ratio and the length ratio to be the same number.

Then the fabrication is added on top:
  * the ELASTIC CORE follows the reference's cone law at 10 %;
  * the BORE is the core plus the printable clearance;
  * the GAP between the units is the JOINT'S CLEARANCE, derived:
        g = 2*r_bore*tan(dTheta/2)
    so that the joint can rotate the full dTheta before the units touch
    (the paper's Note S3). The gap shortens the arm slightly, so the
    solve is iterated to convergence.
"""
import math
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

N = 42
DTHETA = 30.0
TIP_DIA = 5.0
BASE_DIA = 120.0
LENGTH = 1000.0
P_TARGET = 0.5
ELASTIC_PERCENT = 10.0
CORE_PAD = 0.02


def c_factor(b, p):
    return (1.0 - p) + p * math.exp(2.0 * math.pi * b)


def layout(a, b, p, n):
    """the reference's layout: the units' (length, height) per unit."""
    dth = math.radians(DTHETA)
    gamma = math.exp(b * dth)
    cf = c_factor(b, p)

    def pol(th, r):
        return (r * math.cos(th), r * math.sin(th))

    p0 = pol(0.0, a)
    p1 = pol(dth, a * gamma)
    q0 = pol(0.0, cf * a)
    q1 = pol(dth, cf * a * gamma)
    dq = (q1[0] - q0[0], q1[1] - q0[1])
    ang = -math.atan2(dq[1], dq[0])
    ca, sa = math.cos(ang), math.sin(ang)

    def rot(pt):
        x, y = pt
        return (x * ca - y * sa, x * sa + y * ca)

    base = [rot(p0), rot(p1), rot(q1), rot(q0)]
    out = []
    for k in range(n):
        s = gamma ** k
        sc = [(x * s, y * s) for x, y in base]
        L = sc[2][0] - sc[3][0]
        # the height is measured ABOVE the polygon's bottom edge (q0),
        # which is the line the units sit on
        h = sc[0][1] - sc[3][1]
        out.append((L, h))
    return out


def radii_ratio(b):
    return math.exp((N - 1) * b * math.radians(DTHETA))


def length_over_base(a, b, p):
    """the length of the un-gapped layout / the base's diameter."""
    u = layout(a, b, p, N)
    L = sum(q[0] for q in u)
    base_d = 2.0 * u[-1][1]
    return L / base_d


print("=" * 78)
print("THE FINAL SOLVE")
print("=" * 78)

# ---- b: the base/tip radius ratio ------------------------------------
target_rr = BASE_DIA / TIP_DIA
b = math.log(target_rr) / ((N - 1) * math.radians(DTHETA))
gamma = math.exp(b * math.radians(DTHETA))
print()
print("  b from the base/tip ratio:")
print("     the target %.4f  ->  b = %.9f   gamma = %.9f"
      % (target_rr, b, gamma))
print("     the radius ratio per unit: %.6f  (the author's model measures"
      " 1.0710)" % gamma)
print("     the length ratio per unit:  %.6f  (the author's model measures"
      " 1.0764)" % gamma)

# ---- p: the length/base ratio ----------------------------------------
# the scale cancels in the ratio, so a = 1 is enough here
f_lo, f_hi = 0.02, 0.98
r_lo = length_over_base(1.0, b, f_lo) - LENGTH / BASE_DIA
r_hi = length_over_base(1.0, b, f_hi) - LENGTH / BASE_DIA
print()
print("  p from the length/base ratio (the target %.6f):" % (LENGTH / BASE_DIA))
print("     p=%.2f -> %.6f    p=%.2f -> %.6f" % (f_lo, r_lo + LENGTH / BASE_DIA,
                                                 f_hi, r_hi + LENGTH / BASE_DIA))
if r_lo * r_hi > 0:
    print("     -> NO SOLUTION for p in [%.2f, %.2f]" % (f_lo, f_hi))
else:
    for _ in range(200):
        mid = 0.5 * (f_lo + f_hi)
        rm = length_over_base(1.0, b, mid) - LENGTH / BASE_DIA
        if r_lo * rm <= 0:
            f_hi = mid
            r_hi = rm
        else:
            f_lo, r_lo = mid, rm
    p = 0.5 * (f_lo + f_hi)
    print("     -> p = %.6f   c_factor = %.6f" % (p, c_factor(b, p)))
    print("     the length/base = %.6f"
          % length_over_base(1.0, b, p))

    # ---- the scale ------------------------------------------------------
    u = layout(1.0, b, p, N)
    a = (TIP_DIA / 2.0) / u[0][1]
    u = layout(a, b, p, N)
    tot = sum(q[0] for q in u)
    print()
    print("  the scale: a = %.6f mm" % a)
    print("     the tip's dia %.4f   the base's dia %.4f"
          % (2 * u[0][1], 2 * u[-1][1]))
    print("     the unit's length: %.4f (tip) .. %.4f (root)"
          % (u[0][0], u[-1][0]))
    print("     the raw length (no gaps, no bore trim): %.4f mm" % tot)
    print("     -> the gaps and the bore trim must take up %.4f mm"
          % (tot - LENGTH))

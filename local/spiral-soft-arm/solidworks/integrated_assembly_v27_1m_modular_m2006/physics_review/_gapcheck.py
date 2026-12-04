import math, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
from v29_arm import layout_fractional, solve, c_factor, N_UNITS

lay = solve(verbose=False)
dth = math.radians(lay.dtheta_deg)

# the exact interference bound: two flat faces, pivot at the gap's midpoint
s = math.sin(dth); c = math.cos(dth); ch = math.cos(dth/2)
bound_exact = s/ch                    # g >= r_face * sin(dth)/cos(dth/2)
bound_classic = 2*math.tan(dth/2)     # the conservative classic form

print("dTheta %.6f deg" % math.degrees(dth))
print("bound_exact  = %.6f * r_face" % bound_exact)
print("bound_classic= %.6f * r_face" % bound_classic)
print()
print(" j   gap      r_face_j  r_face_j+1  max   gap/max   exact   classic")
worst_e = 9e9; worst_c = 9e9
for j in range(lay.unit_count-1):
    u = lay.unit(j); n = lay.unit(j+1)
    g = n.gap_before
    mx = max(u.r_face, n.r_face)
    ratio = g/mx
    worst_e = min(worst_e, ratio-bound_exact)
    worst_c = min(worst_c, ratio-bound_classic)
    if j in (0,1,2,5,10,20,30,35,38,39,40):
        print("%3d %8.4f %9.4f %9.4f %8.4f %8.4f %7.4f %7.4f" %
              (j, g, u.r_face, n.r_face, mx, ratio, ratio-bound_exact, ratio-bound_classic))
print()
print("the worst margin, the exact bound:   %+.5f" % worst_e)
print("the worst margin, the classic bound: %+.5f" % worst_c)

# the layout's shape: is the gap even feasible?  gap_j = trim(root of j) + trim(tip of j+1)
prim = layout_fractional(lay.a, lay.b, lay.dtheta_deg, N_UNITS)
print()
print("the layout's shape parameters (constant for every unit):")
for j in (0, 20, 41):
    p0,p1,q1,q0 = prim[j]
    a = p0[0]-q0[0]; b = p1[0]-q0[0]; c_ = q1[0]-q0[0]; h = p0[1]
    print("  unit %2d: a/h = %.6f  (c-b)/h = %.6f   (scale %0.4f)" % (j, a/h, (c_-b)/h, lay.gamma**j))

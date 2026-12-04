import math, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
from v29_arm import layout_fractional, c_factor

# MEASURED from the author's own 3-cable STL:
#   the unit's shape: a/c = 0.0960, b/c = 0.6667 (the plateau's end)
#   gamma (the length ratio) = 1.0764 ; (the radius ratio) = 1.0753
GAMMA_M = 1.0758
AC_M, BC_M = 0.0960, 0.6667

def ratios(bpar, dth, p=0.5):
    """the layout's unit shape ratios and gamma"""
    gamma = math.exp(bpar*math.radians(dth))
    prim = layout_fractional(1.0, bpar, dth, 3)
    P0,P1,Q1,Q0 = prim[0]
    xo = Q0[0]
    a = P0[0]-xo; b_ = P1[0]-xo; c = Q1[0]-xo
    return gamma, a/c, b_/c

# search: dtheta in [20,45], bpar in [0.05,0.25]
best=[]
for dth in [x*0.25 for x in range(80,181)]:
    for bpar in [0.05+x*0.0005 for x in range(0,401)]:
        g = math.exp(bpar*math.radians(dth))
        if abs(g-GAMMA_M) > 0.004: continue
        prim = layout_fractional(1.0, bpar, dth, 3)
        P0,P1,Q1,Q0 = prim[0]; xo=Q0[0]
        a=(P0[0]-xo)/(Q1[0]-xo); bc=(P1[0]-xo)/(Q1[0]-xo)
        err = (a-AC_M)**2 + (bc-BC_M)**2
        best.append((err, dth, bpar, g, a, bc))
best.sort()
print("the best fits (dTheta, b) to the author's MEASURED 3-cable unit:")
for e,dth,bp,g,a,bc in best[:12]:
    print("  err=%.5f  dTheta=%6.3f  b=%.6f  gamma=%.6f  a/c=%.4f (meas %.4f)  b/c=%.4f (meas %.4f)"
          % (e,dth,bp,g,a,AC_M,bc,BC_M))

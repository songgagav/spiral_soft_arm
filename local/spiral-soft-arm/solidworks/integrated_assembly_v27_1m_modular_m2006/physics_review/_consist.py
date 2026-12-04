import math, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
from v29_arm import layout_fractional, c_factor

# MEASURED from the author's own 3-cable STL
GAMMA   = 1.0758      # the unit-to-unit ratio (lengths 1.0764, radii 1.0753)
AC      = 0.0960      # a_j / c_j
BC      = 0.6667      # b_j / c_j
TIP_R   = 4.064       # the tip unit's max radius  -> the tip's dia 8.128
CORE_M  = 0.0057964   # the core's cone slope (measured)
CORE_OFF= 466.8185    # the core's cone intercept (measured, in the STL's frame)
ARM_TIP_X = -390.227  # the STL's tip-most x
GAP_K   = 0.528       # the measured gap = K * the core's radius

DTH = 30.0
b = math.log(GAMMA)/math.radians(DTH)
prim = layout_fractional(1.0, b, DTH, 3)
P0,P1,Q1,Q0 = prim[0]; xo=Q0[0]
a_j=P0[0]-xo; b_j=P1[0]-xo; c_j=Q1[0]-xo; h_j=P0[1]
print("the layout at dTheta=30, b=%.6f (from the measured gamma):" % b)
print("   a/c = %.4f   (measured %.4f)" % (a_j/c_j, AC))
print("   b/c = %.4f   (measured %.4f)" % (b_j/c_j, BC))
print("   h/a = %.4f   -> the scale so that h_0 = %.4f:  a = %.4f mm"
      % (h_j/a_j, TIP_R, TIP_R*a_j/h_j))
a_val = TIP_R*a_j/h_j
cf = c_factor(b); eb=math.exp(2*math.pi*b)
taper = 2*math.atan(b*(eb-1)/(math.sqrt(1+b*b)*(eb+1)))
l_vtip_ref = cf*a_val*math.sqrt(1+b*b)/b
m_ref = math.tan(0.10*taper/2)
print()
print("   the taper = %.4f deg   the core's m (10%%) = %.7f   (measured %.7f, ratio %.4f)"
      % (math.degrees(taper), m_ref, CORE_M, CORE_M/m_ref))
print("   the reference's l_vtip = %.4f mm" % l_vtip_ref)
print("   the measured core's apex offset from the arm's tip = %.4f mm"
      % (CORE_OFF + ARM_TIP_X))
print()
# the length of the 20-unit STL from the layout
for N in (20,):
    pr = layout_fractional(a_val, b, DTH, N)
    print("   the layout's %d units: the length = %.4f mm (the STL's = 231.290)"
          % (N, max(x for x,_ in pr[-1])))
    print("   the base's dia = %.4f  (the STL's = %.4f)"
          % (2*max(y for x,y in pr[-1]), 2*TIP_R*GAMMA**(N-1)))

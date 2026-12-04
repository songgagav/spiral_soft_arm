import math, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
from v29_arm import layout_fractional, c_factor

GAMMA=1.0758; DTH=30.0
b=math.log(GAMMA)/math.radians(DTH)
prim=layout_fractional(1.0,b,DTH,3)
P0,P1,Q1,Q0=prim[0]; xo=Q0[0]
a_j=P0[0]-xo; b_j=P1[0]-xo; c_j=Q1[0]-xo; h_j=P0[1]
TIP_R=4.064
scale = TIP_R/h_j          # so that the tip unit's max radius is TIP_R
a_val = 1.0*scale
print("the scale so that the tip's max radius = %.3f: a = %.6f mm" % (TIP_R, a_val))
print("   the unit's c_0 = %.4f mm (measured 5.065)" % (c_j*scale))
print("   the unit's ratio a/c = %.4f (meas 0.0960), b/c = %.4f (meas 0.6667)" % (a_j/c_j, b_j/c_j))
print()
N=20
pr=layout_fractional(a_val,b,DTH,N)
L=max(x for x,_ in pr[-1])
base=2*max(y for x,y in pr[-1])
print("the layout's %d units: the length = %.4f mm  (the STL's = 231.290)" % (N,L))
print("   the base's dia = %.4f  (the STL's = %.4f)" % (base, 2*TIP_R*GAMMA**(N-1)))
print()
# the gaps: the measured gap = 0.528 * the core's radius
# and the core's radius = the cone law m*(x+l_vtip)
cf=c_factor(b); eb=math.exp(2*math.pi*b)
taper=2*math.atan(b*(eb-1)/(math.sqrt(1+b*b)*(eb+1)))
l_vtip=cf*a_val*math.sqrt(1+b*b)/b
m=math.tan(0.10*taper/2)
print("   the taper = %.4f deg  l_vtip = %.4f  m = %.7f" % (math.degrees(taper), l_vtip, m))
print("   the core's radius at the STL's tip (x=0): %.4f (measured 0.4856)" % (m*l_vtip))
print("   the core's radius at the STL's root (x=231.29): %.4f (measured 1.7798)" % (m*(231.29+l_vtip)))

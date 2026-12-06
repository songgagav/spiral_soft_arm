import math, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
from v29_arm import layout_fractional, c_factor

def unit_count_from_turns(turns, dtheta_deg):
    """the reference's own rule: the units stop at rc_end = 2*pi*turns - 2*pi"""
    limit = 360.0*(turns-1.0)
    n=0
    while (n+1)*dtheta_deg <= limit + 1e-12: n+=1
    return n

def robot(a, b, dtheta_deg, p, turns):
    """the reference's own numbers"""
    N = unit_count_from_turns(turns, dtheta_deg)
    prim = layout_fractional(a, b, dtheta_deg, N)
    tip  = 2.0*max(y for x,y in prim[0])
    base = 2.0*max(y for x,y in prim[-1])
    length = max(x for x,_ in prim[-1])
    return N, tip, base, length

print("the unit count from the reference's own rule:")
for turns in (4.5, 4.545693, 4.55, 4.58, 4.5833):
    print("   turns=%.6f -> %d units (dTheta=30)" % (turns, unit_count_from_turns(turns,30)))
print()

# THE TEST: dTheta=30, 42 units, tip dia 5, base dia 120
DTH=30.0
N=42
gamma=(120.0/5.0)**(1.0/(N-1))
b=math.log(gamma)/math.radians(DTH)
print("dTheta=30 deg, 42 units, the tip/base = 5/120:")
print("   gamma = %.9f   b = %.9f" % (gamma, b))
# the scale so that the tip's dia is 5
for turns in (4.5, 4.545693, 4.55, 4.5833):
    Nn,tip,base,L = robot(1.0, b, DTH, 0.5, turns)
    s = 5.0/tip
    print("   turns=%.6f -> N=%2d  the length=%9.4f mm  (the base's dia %9.4f)"
          % (turns, Nn, L*s, base*s))
print()
# and the turns that makes the length exactly 1000
lo,hi=4.4,4.7
for _ in range(200):
    mid=0.5*(lo+hi)
    Nn,tip,base,L = robot(1.0,b,DTH,0.5,mid)
    s=5.0/tip
    if L*s < 1000.0: lo=mid
    else: hi=mid
turns=0.5*(lo+hi)
Nn,tip,base,L=robot(1.0,b,DTH,0.5,turns); s=5.0/tip
print("the turns that gives EXACTLY 1000.0000 mm: %.9f  -> N=%d" % (turns, Nn))
print("   the length = %.4f  the tip = %.4f  the base = %.4f" % (L*s, tip*s, base*s))
print()
eb=math.exp(2*math.pi*b); cf=c_factor(b)
taper=2*math.atan(b*(eb-1)/(math.sqrt(1+b*b)*(eb+1)))
a_val = 5.0/tip
l_vtip = cf*a_val*math.sqrt(1+b*b)/b
print("   a = %.6f mm   c_factor = %.7f   the taper = %.4f deg   l_vtip = %.4f mm"
      % (a_val, cf, math.degrees(taper), l_vtip))
print("   the core's m = tan(0.10*taper/2) = %.7f" % math.tan(0.10*taper/2))
print("   the core's radius at the tip = %.4f mm, at the root = %.4f mm"
      % (math.tan(0.10*taper/2)*l_vtip, math.tan(0.10*taper/2)*(1000+l_vtip)))

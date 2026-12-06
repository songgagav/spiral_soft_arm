import math, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
from v29_arm import layout_fractional, c_factor

print("=== WHAT THE AUTHOR'S OWN 1 m THREE-CABLE MODEL PROVES ===")
print()
print("1. THE MECHANISM (measured, not inferred):")
print("   - 21 separate solids: 20 discrete UNITS + 1 continuous ELASTIC AXIS")
print("   - the units are WEDGE-LOBES: a steep cone, a plateau, a steep cone,")
print("     with a bore that follows the core")
print("   - the units' cross-section is a HEXAGON, flattened on 3 sides")
print("     (the flats' mid-angle at 60/180/300 deg), vertices at 0/120/240")
print("   - NO cable holes in this model (the section is solid)")
print("   - the core is a CONE: r = m*(x + l_vtip), m=0.0057964, l_vtip=466.82")
print("     (rms fit error 0.0004 mm over 231 mm)")
print("   - the gaps between the units: 0.275..0.930 mm, growing towards the base")
print("   - the gap / the core's radius = 0.528 (constant!)")
print()
print("2. THE UNIT-TO-UNIT RATIO: gamma = 1.0758 (measured 1.0764 / 1.0753)")
print("   -> NOT 1.080596829 = 24^(1/41)")
print("   -> the paper's DEFAULT dTheta = 30 deg reproduces the measured")
print("      unit shape (a/c = 0.0958 vs 0.0960 measured)")
print()
GAMMA=1.0758; DTH=30.0
b=math.log(GAMMA)/math.radians(DTH)
prim=layout_fractional(1.0,b,DTH,3)
P0,P1,Q1,Q0=prim[0]; xo=Q0[0]
a_j=P0[0]-xo; b_j=P1[0]-xo; c_j=Q1[0]-xo; h_j=P0[1]
print("3. THE 1 m ARM, scaled from the measured model:")
print("   the measured STL = the arm's tip quarter: 20 units, the tip's dia 8.128")
print("   the 1 m arm has 42 units -> the tip's dia = 8.128 / gamma^22 = %.4f"
      % (8.128/GAMMA**22))
print()
for N,label in ((42,"42 units (the paper's 1 m robot)"),):
    scale = (120.0/ (2*max(y for x,y in layout_fractional(1.0,b,DTH,N)[-1])))
    pr=layout_fractional(scale,b,DTH,N)
    L=max(x for x,_ in pr[-1])
    tip=2*max(y for x,y in pr[0]); base=2*max(y for x,y in pr[-1])
    print("   %s:" % label)
    print("      the tip's dia = %.4f   the base's dia = %.4f   the length = %.4f"
          % (tip, base, L))
    cf=c_factor(b); eb=math.exp(2*math.pi*b)
    taper=2*math.atan(b*(eb-1)/(math.sqrt(1+b*b)*(eb+1)))
    a_val=scale
    l_vtip=cf*a_val*math.sqrt(1+b*b)/b
    m=math.tan(0.10*taper/2)
    print("      a = %.6f mm   b = %.9f   the taper = %.4f deg" % (a_val,b,math.degrees(taper)))
    print("      the core: m = %.7f  l_vtip = %.4f -> the radius %.4f (tip) .. %.4f (root)"
          % (m, l_vtip, m*l_vtip, m*(L+l_vtip)))
    print("      the gap = 0.528 * the core's radius: %.4f (tip) .. %.4f (root)"
          % (0.528*m*l_vtip, 0.528*m*(L+l_vtip)))

import math, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
from v29_arm import layout_fractional, c_factor, N_UNITS

N=42; TIP_R=2.5; BASE_R=60.0
gamma=(BASE_R/TIP_R)**(1.0/(N-1))
print("gamma = %.9f" % gamma)

def build(dtheta_deg):
    b=math.log(gamma)/math.radians(dtheta_deg)
    prim=layout_fractional(1.0,b,dtheta_deg,N)
    p0=prim[0]; h0=max(y for x,y in p0)
    scale=TIP_R/h0
    # per-unit ratios
    a_over_h=[]; cb_over_h=[]; c_over_h=[]
    for poly in prim:
        P0,P1,Q1,Q0=poly; xo=Q0[0]
        a_over_h.append((P0[0]-xo)/P0[1]); cb_over_h.append((P1[0]-xo-(Q1[0]-xo))/P0[1])
        c_over_h.append((Q1[0]-xo)/P0[1])
    a_over_h=sum(a_over_h)/N; cb_over_h=sum(cb_over_h)/N; c_over_h=sum(c_over_h)/N
    return b,h0,scale,a_over_h,cb_over_h,c_over_h

for d in (30.0, 30.391651):
    b,h0,scale,ao,cb,co=build(d)
    # layout tiled length (unit scale 1) * scale
    c0=co*h0  # unit 0 length in the scaled frame
    L_layout=c0*(gamma**N-1)/(gamma-1)
    print()
    print("dTheta = %.6f deg  b=%.9f  h0=%.6f  scale=%.6f" % (d,b,h0,scale))
    print("  a/h=%.6f  (c-b)/h=%.6f  c/h=%.6f" % (ao,cb,co))
    print("  the layout's tiled length = %.4f mm" % L_layout)
    eb=math.exp(2*math.pi*b); cf=c_factor(b)
    l_vtip=cf*(TIP_R/cf*0+1)*0  # placeholder
    a_val=TIP_R/h0
    l_vtip=cf*a_val*math.sqrt(1+b*b)/b
    taper=2*math.atan(b*(eb-1)/(math.sqrt(1+b*b)*(eb+1)))
    m=math.tan(0.10*taper/2)
    print("  taper=%.4f deg  l_vtip=%.4f  m=%.7f" % (math.degrees(taper),l_vtip,m))
    print("  the core's radius: tip %.4f -> root %.4f" % (m*l_vtip, m*(L_layout+l_vtip)))

"""Which does the solver pick, and why? Sweep N explicitly."""
import math, sys, io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
from v28_design import build_layout

def layout_for(n, ratio=24.0, dt=30, p=0.5, ep=1.0):
    dth = math.radians(dt)
    b = math.log(ratio)/((n-1)*dth)
    probe = build_layout(a=1.0,b=b,dtheta_deg=dt,p=p,elastic_percent=ep,unit_count=n)
    a = 2.5/probe.tip_drum_radius_mm
    return build_layout(a=a,b=b,dtheta_deg=dt,p=p,elastic_percent=ep,unit_count=n)

print("  N   length(mm)  err      taper(deg)  gamma   tipR    rootR")
for n in range(38, 48):
    l = layout_for(n)
    print("  %2d  %9.2f  %+7.2f   %7.4f  %.6f  %6.3f %7.3f"
          % (n, l.length_mm, l.length_mm-1000.0, math.degrees(2*math.atan(l.b)),
             math.exp(l.b*math.radians(30)), l.tip_drum_radius_mm, l.root_drum_radius_mm))

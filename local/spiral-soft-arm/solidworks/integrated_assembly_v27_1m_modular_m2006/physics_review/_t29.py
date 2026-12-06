import io, math, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
from v29_arm import solve_layout29, taper_angle_deg
lay = solve_layout29()
print("a = %.6f  b = %.8f  dTheta = %.6f  gamma = %.6f" % (lay.a, lay.b, lay.dtheta_deg, lay.gamma))
print("the length: %.4f  (the paper: 1000)" % lay.length_mm)
print("the taper: %.4f deg" % lay.taper_deg if hasattr(lay,'taper_deg') else "")
print("the tip envelope: %.4f (target 2.5)" % lay.tip_envelope_radius)
print("the root envelope: %.4f (target 60)" % lay.root_envelope_radius)
print()
print("  j   x_start    x_end      L     bore0    bore1     out0     out1")
for j in (0,1,5,20,40,41):
    u = lay.units[j]
    print("  %2d %9.4f %9.4f %8.4f  %7.4f %7.4f %8.4f %8.4f" % (j,u.x_start,u.x_end,u.length,u.r_bore_start,u.r_bore_end,u.r_out_start,u.r_out_end))
print()
print("the tip bore/envelope ratio: %.4f (the author's: 0.3736)" % (lay.units[0].r_bore_start/lay.units[0].r_out_start))
print("the gaps between the units:", set(round(lay.units[j+1].x_start - lay.units[j].x_end, 6) for j in range(41)))
print()
print("the elastic axis's radius (the reference's law, 10%):")
for x in (0.0, 100.0, 500.0, 900.0, 1000.0):
    print("   x %8.2f  r %8.4f" % (x, lay.elastic_axis_radius(x)))
print()
print("the bore vs the axis:")
for j in (0, 10, 20, 30, 41):
    u = lay.units[j]
    xm = 0.5*(u.x_start+u.x_end)
    print("   unit %2d: the bore %7.4f  the axis %7.4f  the clearance %8.4f" % (j, u.r_bore_at(xm), lay.elastic_axis_radius(xm), u.r_bore_at(xm)-lay.elastic_axis_radius(xm)))

import math, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
from v29_reference_geometry import _build_unfold_polygons

def report(a, b, dtheta, p, turns, N):
    prim, mir = _build_unfold_polygons(a, b, dtheta, p, turns, N)
    print("--- a=%.6f b=%.6f dtheta=%d turns=%.4f N=%d" % (a,b,dtheta,turns,N))
    tip = 2*max(y for x,y in prim[0]); base = 2*max(y for x,y in prim[-1])
    length = max(x for x,_y in prim[-1])
    print("  the reference's tip_size=%.4f base_size=%.4f robot_length=%.4f" % (tip, base, length))
    for k in (0, 1, N-1):
        poly = prim[k]
        print("  unit %2d: %s" % (k, " ".join("(%.4f,%.4f)"%(x,y) for x,y in poly)))
        ys = [y for x,y in poly]
        print("       y range %.5f .. %.5f   x range %.4f .. %.4f" % (min(ys), max(ys), min(x for x,_ in poly), max(x for x,_ in poly)))
    # do consecutive units touch?
    for k in range(min(3, N-1)):
        a1 = prim[k]; a2 = prim[k+1]
        print("  joint %d: unit %d ends at x=%.5f ; unit %d starts at x=%.5f" %
              (k, k, max(x for x,_ in a1), k+1, min(x for x,_ in a2)))
        print("      the end vertices of %d: %s" % (k, " ".join("(%.4f,%.4f)"%(x,y) for x,y in a1)))
        print("      the start vertices of %d: %s" % (k+1, " ".join("(%.4f,%.4f)"%(x,y) for x,y in a2)))
    return tip, base, length

# the author's own 45 cm example: a=4.95 b=0.1764 dtheta=30 p=0.5
report(4.95, 0.1764, 30, 0.5, 3.0, 24)

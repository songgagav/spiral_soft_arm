"""What the reference's layout polygon ACTUALLY is, and what the author's
unit ACTUALLY is - side by side.

The measurements of the author's STL say each unit is:
    a cone rising from the bore, a long plateau, then a sharp drop to
    the bore at the root end - and the bore hugs the core exactly.

This script prints the reference's own polygon for the tip unit so the
two can be compared directly, and measures the author's unit's outer
radius at 20 stations along its length.
"""
import struct
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

from v29_reference_geometry import _build_unfold_polygons, _build_polar_units


def show(a, b, dtheta, p, label):
    turns = 1.0
    _tv, _rv, _rcv, _up, _um, uc = _build_polar_units(a, b, dtheta, turns, p)
    ref, _m = _build_unfold_polygons(a, b, dtheta, p, turns, uc)
    print()
    print("%s: a=%.4f b=%.4f dTheta=%d p=%.2f  the units %d" % (label, a, b,
                                                               dtheta, p, uc))
    for k in range(min(3, len(ref))):
        poly = ref[k]
        print("  the unit %d's polygon (x, y):" % k)
        for i, (x, y) in enumerate(poly):
            print("     %d:  x=%10.5f   y=%10.5f" % (i, x, y))
        xs = [q[0] for q in poly]
        ys = [q[1] for q in poly]
        print("     the x range %.5f..%.5f   the y range %.5f..%.5f"
              % (min(xs), max(xs), min(ys), max(ys)))


show(4.95, 0.1764, 30, 0.5, "the reference's OWN parameters")


# ---------------------------------------------------------------------
# the author's unit, measured at 20 stations
# ---------------------------------------------------------------------
P = (r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/"
     r"打印模型/三缆软体臂_拓展模型.STL")


def read_stl(path):
    with open(path, "rb") as f:
        data = f.read()
    n = struct.unpack("<I", data[80:84])[0]
    out = np.empty((n, 3, 3))
    off = 84
    for i in range(n):
        v = struct.unpack("<12f", data[off:off + 48])
        off += 50
        out[i] = ((v[3], v[4], v[5]), (v[6], v[7], v[8]), (v[9], v[10], v[11]))
    return out


T = read_stl(P)
V = T.reshape(-1, 3)
N = len(V)
tree = cKDTree(V)
pairs = tree.query_pairs(r=1e-4, output_type="ndarray")
parent = np.arange(N)


def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra


for i, j in pairs:
    union(i, j)
vid = {}
for idx, p in enumerate(V):
    vid[(round(p[0], 6), round(p[1], 6), round(p[2], 6))] = idx
TRI = np.array([[vid[(round(q[0], 6), round(q[1], 6), round(q[2], 6))]
                 for q in t] for t in T])
for t in TRI:
    union(find(t[0]), find(t[1]))
    union(find(t[1]), find(t[2]))
roots = sorted(set(find(i) for i in range(N)))

AY, BY = -80.35451, -0.000162
AZ, BZ = 963.66966, 0.000123


def section(tris, x0):
    out = []
    for t in tris:
        xs = t[:, 0]
        for i in range(3):
            j = (i + 1) % 3
            if (xs[i] - x0) * (xs[j] - x0) < 0:
                f = (x0 - xs[i]) / (xs[j] - xs[i])
                p = t[i] + f * (t[j] - t[i])
                out.append((p[1] - (AY + BY * x0), p[2] - (AZ + BZ * x0)))
            elif abs(xs[i] - x0) < 1e-9:
                p = t[i]
                out.append((p[1] - (AY + BY * x0), p[2] - (AZ + BZ * x0)))
    if not out:
        return np.array([])
    a = np.array(out)
    return np.hypot(a[:, 0], a[:, 1])


comp_tris = []
for r in roots:
    tmask = np.array([find(int(i)) == r for i in TRI[:, 0]])
    tr = T[tmask]
    vx = tr.reshape(-1, 3)[:, 0]
    comp_tris.append((np.percentile(vx, 0.5), np.percentile(vx, 99.5), tr))
comp_tris.sort(key=lambda z: z[0])

print()
print("=" * 78)
print("THE AUTHOR'S UNIT, measured")
print("=" * 78)
for k in (1, 10, 19):
    lo, hi, tr = comp_tris[k]
    print()
    print("  the unit %d: x %.3f..%.3f  (%.3f mm)" % (k, lo, hi, hi - lo))
    print("      f      x          r_bore     r_outer    the ratio")
    for i in range(21):
        f = i / 20.0
        xx = lo + f * (hi - lo)
        rr = section(tr, xx)
        if not len(rr):
            continue
        rs = np.sort(rr)
        gaps = np.diff(rs)
        gi = int(np.argmax(gaps))
        if gaps[gi] > 0.02:
            bore = rs[:gi + 1].max()
            outer = rs[gi + 1:].min()
        else:
            bore, outer = rs[0], rs[-1]
        print("    %.2f %9.3f %11.4f %11.4f %11.3f"
              % (f, xx, bore, outer, outer / bore))

print()
print("  the CORE (the component 0):")
lo, hi, tr = comp_tris[0]
print("      f      x          r_core")
for i in range(11):
    f = i / 10.0
    xx = lo + f * (hi - lo)
    rr = section(tr, xx)
    if len(rr):
        print("    %.2f %9.3f %11.4f" % (f, xx, rr.max()))
xs, rs = [], []
for i in range(200):
    f = 0.002 + 0.996 * i / 199.0
    xx = lo + f * (hi - lo)
    rr = section(tr, xx)
    if len(rr):
        xs.append(xx)
        rs.append(rr.max())
xs = np.array(xs)
rs = np.array(rs)
A = np.vstack([xs, np.ones_like(xs)]).T
(m, c), *_ = np.linalg.lstsq(A, rs, rcond=None)
print("    the fit: r = %.7f * x + %.6f   (rms %.6f)"
      % (m, c, np.sqrt(np.mean((A @ np.array([m, c]) - rs) ** 2))))
print("    -> the radius at the STL's x=0: %.4f" % c)
print("    -> the radius at x=1000: %.4f" % (m * 1000 + c))
print("    -> l_vtip = %.2f mm (if r = m*(x + l_vtip))" % (c / m))

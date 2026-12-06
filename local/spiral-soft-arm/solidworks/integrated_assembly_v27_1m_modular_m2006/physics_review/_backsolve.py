"""Back-solve the author's ACTUAL spiral parameters from the measured units.

The author's unit does NOT match the reference's layout polygon:
  * the reference's polygon is a flat-topped trapezoid whose lower edge
    lies ON the axis (y=0);
  * the author's unit is a barrel with a BORE, whose lower end cuts
    sharply back to the bore radius.

So the author's model was NOT made with the reference's own parameters
(a=4.95, b=0.1764, p=0.5). This script back-solves a, b, p from the
measured units, by matching the measured unit lengths and the measured
outer radii to the reference's construction.

THE MATCHING
============
The reference's unit k, from `_build_unfold_polygons`, is the polygon
    p0 = (a*g^k, 0)  rotated        (the inner tip, on the axis)
    p1 = (a*g^(k+1) cos dth, ...)    (the outer tip, on the axis)
    q1 = (c*a*g^(k+1) ...)          (the outer root, at radius c*a*g^k)
    q0 = (c*a*g^k, 0)               (the inner root, on the axis)
laid end to end. So the unit's LENGTH in the layout is
    L_k = |q1 - q0|  along the layout's x, and its HEIGHT is c*a*g^k.

The measured units give: the length 5.065..19.051 and the outer radius
1.978..6.990. The ratio of consecutive lengths and radii gives gamma;
the ratio of the lengths to the radii gives p and b.

This script tests the hypothesis that the author's units ARE the
reference's polygons, by solving for (a, b, p) that reproduce all the
measured numbers at once, and reports the residuals.
"""
import struct
import sys
import math

import numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import least_squares

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

from v29_reference_geometry import _build_unfold_polygons, _build_polar_units

P = (r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/"
     r"打印模型/三缆软体臂_拓展模型.STL")


# ---------------------------------------------------------------------
# the measurement
# ---------------------------------------------------------------------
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


comp = []
for r in roots:
    tmask = np.array([find(int(i)) == r for i in TRI[:, 0]])
    tr = T[tmask]
    vx = tr.reshape(-1, 3)[:, 0]
    comp.append((np.percentile(vx, 0.5), np.percentile(vx, 99.5), tr))
comp.sort(key=lambda z: z[0])

units = []
for k in range(1, len(comp) - 0):
    lo, hi, tr = comp[k]
    if hi - lo > 25.0:
        break
    # the outer radius at the middle, the bore at the middle
    rr = section(tr, 0.5 * (lo + hi))
    rs = np.sort(rr)
    gaps = np.diff(rs)
    gi = int(np.argmax(gaps))
    bore = rs[:gi + 1].max()
    outer = rs[gi + 1:].min()
    units.append({"k": k, "L": hi - lo, "r_out": outer, "r_bore": bore,
                  "x": 0.5 * (lo + hi)})

print("the measured units:")
for u in units:
    print("  k=%2d  L=%8.4f  r_out=%8.4f  r_bore=%8.4f" % (u["k"], u["L"],
                                                          u["r_out"],
                                                          u["r_bore"]))
Ls = np.array([u["L"] for u in units])
Rs = np.array([u["r_out"] for u in units])
Bs = np.array([u["r_bore"] for u in units])
print()
print("  the ratio of consecutive lengths: %.6f .. %.6f"
      % (np.min(Ls[1:] / Ls[:-1]), np.max(Ls[1:] / Ls[:-1])))
print("  the ratio of consecutive radii:  %.6f .. %.6f"
      % (np.min(Rs[1:] / Rs[:-1]), np.max(Rs[1:] / Rs[:-1])))
print("  r_bore / r_out: %.4f .. %.4f" % (np.min(Bs / Rs), np.max(Bs / Rs)))
print("  L / r_out: %.4f .. %.4f" % (np.min(Ls / Rs), np.max(Ls / Rs)))

# ---------------------------------------------------------------------
# the model
# ---------------------------------------------------------------------
def model(params, n):
    """the reference's units' (L_k, r_out_k) for the given (a, b, p)."""
    a, b, p = params
    dtheta = math.radians(30)
    gamma = math.exp(b * dtheta)
    eb = math.exp(2 * math.pi * b)
    cf = (1 - p) + p * eb

    def pol(th, r):
        return (r * math.cos(th), r * math.sin(th))

    p0 = pol(0.0, a)
    p1 = pol(dtheta, a * gamma)
    q0 = pol(0.0, cf * a)
    q1 = pol(dtheta, cf * a * gamma)
    dq = (q1[0] - q0[0], q1[1] - q0[1])
    ang = -math.atan2(dq[1], dq[0])
    ca, sa = math.cos(ang), math.sin(ang)

    def rot(pt):
        x, y = pt
        return (x * ca - y * sa, x * sa + y * ca)

    base = [rot(p0), rot(p1), rot(q1), rot(q0)]
    Ls, Rs = [], []
    cx = 0.0
    for k in range(n):
        s = gamma ** k
        sc = [(x * s, y * s) for x, y in base]
        q0s, q1s = sc[3], sc[2]
        dx = cx - q0s[0]
        Ls.append(q1s[0] - q0s[0])   # the layout's x length
        Rs.append(sc[0][1])           # the height = the unit's max radius
        cx = dx + q1s[0]
    return np.array(Ls), np.array(Rs)


n = len(units)


def resid(params):
    L, R = model(params, n)
    return np.concatenate([(L - Ls) / Ls, (R - Rs) / Rs])


for guess in ((4.0, 0.17, 0.5), (2.0, 0.15, 0.5), (6.0, 0.18, 0.6),
              (3.0, 0.2, 0.4)):
    try:
        sol = least_squares(resid, guess, bounds=([0.5, 0.05, 0.05],
                                                   [30.0, 0.30, 0.95]))
        L, R = model(sol.x, n)
        print()
        print("  the fit from %s:" % (guess,))
        print("     a = %.6f   b = %.6f   p = %.6f" % tuple(sol.x))
        print("     gamma = %.6f" % math.exp(sol.x[1] * math.radians(30)))
        print("     the max residual: %.4f %%" % (100 * np.max(np.abs(resid(sol.x)))))
        print("     the lengths:", ["%.3f" % v for v in L[:6]])
        print("     the measured:", ["%.3f" % v for v in Ls[:6]])
        print("     the radii: ", ["%.3f" % v for v in R[:6]])
        print("     the measured:", ["%.3f" % v for v in Rs[:6]])
    except Exception as e:
        print("  the fit from %s failed: %s" % (guess, e))

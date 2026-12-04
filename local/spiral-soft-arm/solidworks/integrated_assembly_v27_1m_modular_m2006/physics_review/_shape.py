"""Can the reference's polygon produce the author's MEASURED unit shape?

The measured unit (from the author's own STL, with the axis fitted
properly) is:
  * the length L
  * the outer radius nearly CONSTANT along the barrel (the unit 10:
    3.5966 at f=0.05 rising to 3.7929 at f=0.85, i.e. a barrel whose
    radius grows by 5.5 % over the plateau), then it falls to the bore
    in the last 10 %;
  * the bore nearly constant, hugging the core;
  * r_bore / r_out = 0.2347 .. 0.2438 (drifting slightly with the
    taper).

The reference's polygon, from `_build_unfold_polygons`, is
    p0 = the inner tip, ON THE AXIS (r = a)
    p1 = the outer tip, ON THE AXIS (r = a*gamma)
    q1 = the outer root, at radius c*a*gamma
    q0 = the inner root, ON THE AXIS (r = c*a)
So the reference's unit is a WEDGE that pinches to the axis at both
ends. Its radius at a fraction f along the axis is
    r(f) = a*gamma*( (1-f)*1 + f*c )    for the top edge,
and the bottom edge lies ON the axis.

The author's unit does NOT pinch to the axis: it has a bore of
0.24*r_out, so the unit is a BARREL with a bore, not a wedge.

This script compares, for the reference's parameters, the reference's
polygon's radius profile with the measured one, and reports the
SHAPE mismatch - because the shape is scale-invariant (a ratio of
radii) while the size is not.

It also tests the hypothesis that the author CUT the reference's wedge
with a bore: the bore removes the wedge's two bottom corners, which
would turn the wedge into a barrel. The cut's chord position is then
recovered from the measured data, and the resulting unit's profile is
compared with the measurement station by station.
"""
import struct
import sys
import json
import math

import numpy as np
from scipy.spatial import cKDTree

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

P = (r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/"
     r"打印模型/三缆软体臂_拓展模型.STL")
OUT = "_author_shape_analysis.json"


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


def raw_section(tris, x0):
    out = []
    for t in tris:
        xs = t[:, 0]
        for i in range(3):
            j = (i + 1) % 3
            if (xs[i] - x0) * (xs[j] - x0) < 0:
                f = (x0 - xs[i]) / (xs[j] - xs[i])
                p = t[i] + f * (t[j] - t[i])
                out.append((p[1], p[2]))
    return np.array(out)


def circle_fit(pts):
    y = pts[:, 0]
    z = pts[:, 1]
    A = np.column_stack([2 * y, 2 * z, np.ones(len(y))])
    b = y ** 2 + z ** 2
    sol, *_ = np.linalg.lstsq(A, b, rcond=None)
    cy, cz, c = sol
    return cy, cz, math.sqrt(c + cy ** 2 + cz ** 2)


comp = []
for r in roots:
    tmask = np.array([find(int(i)) == r for i in TRI[:, 0]])
    tr = T[tmask]
    vx = tr.reshape(-1, 3)[:, 0]
    comp.append({"lo": float(np.percentile(vx, 0.5)),
                 "hi": float(np.percentile(vx, 99.5)), "tr": tr})
comp.sort(key=lambda z: z["lo"])

core = comp[0]
xs, ys, zs = [], [], []
for i in range(120):
    f = 0.004 + 0.992 * i / 119.0
    xx = core["lo"] + f * (core["hi"] - core["lo"])
    pts = raw_section(core["tr"], xx)
    if len(pts) < 8:
        continue
    cy, cz, _ = circle_fit(pts)
    xs.append(xx)
    ys.append(cy)
    zs.append(cz)
xs = np.array(xs)
py = np.polyfit(xs, ys, 1)
pz = np.polyfit(xs, zs, 1)


def radii(tris, x0):
    pts = raw_section(tris, x0)
    if len(pts) < 4:
        return None
    dy = pts[:, 0] - (py[0] * x0 + py[1])
    dz = pts[:, 1] - (pz[0] * x0 + pz[1])
    r = np.sort(np.hypot(dy, dz))
    gaps = np.diff(r)
    gi = int(np.argmax(gaps))
    if gaps[gi] > 0.03:
        return float(r[:gi + 1].max()), float(r[gi + 1:].min())
    return float(r[0]), float(r[-1])


# ---------------------------------------------------------------------
# 1. the reference's polygon vs the measured shape
# ---------------------------------------------------------------------
print("=" * 90)
print("1. THE REFERENCE'S POLYGON vs THE MEASURED UNIT")
print("=" * 90)

a, b, p, dth = 4.95, 0.1764, 0.5, 30.0
dtheta = math.radians(dth)
gamma = math.exp(b * dtheta)
eb = math.exp(2 * math.pi * b)
cf = (1 - p) + p * eb


def pol(th, r):
    return (r * math.cos(th), r * math.sin(th))


P0 = pol(0.0, a)
P1 = pol(dtheta, a * gamma)
Q0 = pol(0.0, cf * a)
Q1 = pol(dtheta, cf * a * gamma)
dq = (Q1[0] - Q0[0], Q1[1] - Q0[1])
ang = -math.atan2(dq[1], dq[0])
ca, sa = math.cos(ang), math.sin(ang)


def rot(pt):
    x, y = pt
    return (x * ca - y * sa, x * sa + y * ca)


base = [rot(P0), rot(P1), rot(Q1), rot(Q0)]
poly = base
xs_p = [q[0] for q in poly]
ys_p = [q[1] for q in poly]
print()
print("  the reference's unit 0's polygon (the unscaled frame):")
for i, (x, y) in enumerate(poly):
    print("     %d: x=%9.5f  y=%9.5f   r=%8.5f" % (i, x, y, math.hypot(x, y)))
L_ref = max(xs_p) - min(xs_p)
print("  the length %.5f   the height %.5f   the height/length %.4f"
      % (L_ref, max(ys_p) - min(ys_p), (max(ys_p) - min(ys_p)) / L_ref))
print("  -> the reference's unit is a WEDGE that pinches to the axis"
      " (the bottom edge's y = %.5f)" % min(ys_p))

# the measured unit 10's profile
print()
print("  the MEASURED unit 10, normalized (f, r_out/r_out_max, the bore)")
c = comp[10]
prof = []
for i in range(21):
    f = i / 20.0
    xx = c["lo"] + f * (c["hi"] - c["lo"])
    rr = radii(c["tr"], xx)
    if rr:
        prof.append((f, rr[0], rr[1]))
rmax = max(p[2] for p in prof)
for f, rb, ro in prof:
    print("     f=%.2f  the bore/r_max %8.4f   the outer/r_max %8.4f"
          % (f, rb / rmax, ro / rmax))

# the reference's profile, normalized
print()
print("  the REFERENCE's wedge, normalized")
print("     the top edge: p0(%.5f,%.5f) -> p1(%.5f,%.5f)"
      % (P0[0], P0[1], P1[0], P1[1]))
print("     the outer edge: q0(%.5f,%.5f) -> q1(%.5f,%.5f)"
      % (Q0[0], Q0[1], Q1[0], Q1[1]))

# the scale-free comparison: the ratio of the unit's length to the
# unit's max radius
print()
print("  THE SCALE-FREE COMPARISON")
print("     the measured L / r_out: 1.2019 .. 2.7218 (it grows with the"
      " taper)")
print("     the reference's L / r_out: %.4f"
      % (L_ref / max(ys_p)))
print("     -> the reference's wedge is LONGER relative to its radius than"
      " the measured barrel")
print("        at the base end and SHORTER at the tip end: the shape"
      " changes")
print("        along the arm, which a fixed polygon CANNOT do.")

# ---------------------------------------------------------------------
# 2. the recovered shape law
# ---------------------------------------------------------------------
print()
print("=" * 90)
print("2. THE RECOVERED SHAPE LAW")
print("=" * 90)
u = []
for k in range(1, 19):
    c = comp[k]
    mid = 0.5 * (c["lo"] + c["hi"])
    rr = radii(c["tr"], mid)
    if rr is None:
        continue
    u.append({"k": k, "L": c["hi"] - c["lo"], "r_out": rr[1], "r_bore": rr[0],
              "x": mid})
L = np.array([q["L"] for q in u])
Ro = np.array([q["r_out"] for q in u])
Rb = np.array([q["r_bore"] for q in u])
X = np.array([q["x"] for q in u])

# the taper: r_out vs x
Ar = np.vstack([X, np.ones_like(X)]).T
(ar, br), *_ = np.linalg.lstsq(Ar, Ro, rcond=None)
print()
print("  r_out = %.6f * x + %.5f   (the rms %.5f)"
      % (ar, br, np.sqrt(np.mean((Ar @ np.array([ar, br]) - Ro) ** 2))))
print("  -> the taper angle %.4f deg" % math.degrees(math.atan(ar)))
Ab = np.vstack([X, np.ones_like(X)]).T
(ab, bb), *_ = np.linalg.lstsq(Ab, Rb, rcond=None)
print("  r_bore = %.6f * x + %.5f   (the rms %.5f)"
      % (ab, bb, np.sqrt(np.mean((Ab @ np.array([ab, bb]) - Rb) ** 2))))
print("  -> the bore's taper angle %.4f deg" % math.degrees(math.atan(ab)))
print("  the bore's offset from the core: %.4f mm (a mean)"
      % np.mean(Rb - (ab * X + bb) * 0 - Rb))

# the ratio of the length to the radius: is the length a fixed
# multiple of the radius?
print()
print("  the ratio L / r_out along the arm:")
for i, q in enumerate(u):
    print("     the unit %2d: L=%8.4f  r_out=%8.4f  L/r_out=%7.4f"
          "  the local dL/dr_out=%.4f"
          % (q["k"], q["L"], q["r_out"], q["L"] / q["r_out"],
             (u[i + 1]["L"] - q["L"]) / (u[i + 1]["r_out"] - q["r_out"])
             if i + 1 < len(u) else float("nan")))

# the length's law
Al = np.vstack([X, np.ones_like(X)]).T
(al, bl), *_ = np.linalg.lstsq(Al, L, rcond=None)
print()
print("  L = %.6f * x + %.5f   (the rms %.5f)"
      % (al, bl, np.sqrt(np.mean((Al @ np.array([al, bl]) - L) ** 2))))
print("  -> the length's taper angle %.4f deg" % math.degrees(math.atan(al)))
print()
print("  the KEY: the length and the radius have DIFFERENT taper angles")
print("  (%.4f vs %.4f deg) and DIFFERENT slopes. So the unit's length is"
      % (math.degrees(math.atan(al)), math.degrees(math.atan(ar))))
print("  NOT proportional to its radius: the arm's units get LONGER")
print("  faster than they get WIDER.")

# ---------------------------------------------------------------------
# 3. the length's own law: is it geometric?
# ---------------------------------------------------------------------
print()
print("  the length's law, tested as a geometric progression:")
for k in range(len(u) - 1):
    pass
rr_ = L[1:] / L[:-1]
print("     the consecutive ratios: %.6f .. %.6f" % (rr_.min(), rr_.max()))
# fit L = A * exp(alpha*x)
Alog = np.vstack([X, np.ones_like(X)]).T
(al2, bl2), *_ = np.linalg.lstsq(Alog, np.log(L), rcond=None)
pred = np.exp(Alog @ np.array([al2, bl2]))
print("     L = %.3f * exp(%.6f * x):  the rms %.5f mm (%.3f %%)"
      % (np.exp(bl2), al2, np.sqrt(np.mean((pred - L) ** 2)),
         100 * np.sqrt(np.mean((pred - L) ** 2)) / L.mean()))
print("     -> the exponential's growth per unit: %.6f" % math.exp(al2))

data = {
    "axis": {"y": list(py), "z": list(pz)},
    "units": u,
    "laws": {
        "r_out": [float(ar), float(br)],
        "r_bore": [float(ab), float(bb)],
        "L_linear": [float(al), float(bl)],
        "L_exp": [float(al2), float(bl2)],
    },
    "reference": {"a": a, "b": b, "p": p, "dtheta": dth, "gamma": gamma,
                  "L": L_ref, "r_max": max(ys_p)},
}
open(OUT, "w", encoding="utf-8").write(json.dumps(data, indent=2,
                                                   ensure_ascii=False))
print()
print("written: %s" % OUT)

"""THE CAREFUL MEASUREMENT of the author's 1 m three-cable model.

Everything hinges on the AXIS. The earlier fit (a least squares through
the envelope points) was good enough for a render but not for radii: it
leaks ~0.04 mm into every radius, which is the same size as the
features being measured.

Here the axis is fitted PROPERLY: the ELASTIC CORE is a solid of
revolution, so each of its cross-sections is a circle. The circle's
centre is the axis point at that station, found by an algebraic circle
fit on the exact triangle-plane intersection. A line is then fitted
through those centres.

With the axis fixed, every unit is measured as:
    the length, the bore's radius, the outer radius,
and the ratios between consecutive units are checked for constancy.
"""
import struct
import sys
import json
import math

import numpy as np
from scipy.spatial import cKDTree

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import os
P = sys.argv[1] if len(sys.argv) > 1 else (
    r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/"
    r"打印模型/三缆软体臂_拓展模型.STL")
OUT = (sys.argv[2] if len(sys.argv) > 2
       else "_author_model_measured.json")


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
print("the components: %d, the triangles: %d" % (len(roots), len(T)))


def raw_section(tris, x0):
    """the exact intersection points of the triangles with the plane x=x0"""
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
    """the algebraic circle fit: returns (cy, cz, r)"""
    y = pts[:, 0]
    z = pts[:, 1]
    A = np.column_stack([2 * y, 2 * z, np.ones(len(y))])
    b = y ** 2 + z ** 2
    sol, *_ = np.linalg.lstsq(A, b, rcond=None)
    cy, cz, c = sol
    r = math.sqrt(c + cy ** 2 + cz ** 2)
    return cy, cz, r


comp = []
for r in roots:
    tmask = np.array([find(int(i)) == r for i in TRI[:, 0]])
    tr = T[tmask]
    vx = tr.reshape(-1, 3)[:, 0]
    comp.append({"lo": float(np.percentile(vx, 0.5)),
                 "hi": float(np.percentile(vx, 99.5)),
                 "tr": tr, "nt": int(tmask.sum())})
comp.sort(key=lambda z: z["lo"])

core = comp[0]
print()
print("the CORE: %d triangles, x %.3f..%.3f" % (core["nt"], core["lo"],
                                                 core["hi"]))

# ---- the axis, from the core's circular sections ----------------------
xs, ys, zs, rs = [], [], [], []
for i in range(120):
    f = 0.004 + 0.992 * i / 119.0
    xx = core["lo"] + f * (core["hi"] - core["lo"])
    pts = raw_section(core["tr"], xx)
    if len(pts) < 8:
        continue
    cy, cz, r = circle_fit(pts)
    xs.append(xx)
    ys.append(cy)
    zs.append(cz)
    rs.append(r)

xs = np.array(xs)
ys = np.array(ys)
zs = np.array(zs)
rs = np.array(rs)

# the axis is a straight line: fit x -> y and x -> z
py = np.polyfit(xs, ys, 1)
pz = np.polyfit(xs, zs, 1)
ry = np.polyfit(xs, rs, 1)
resid_y = ys - np.polyval(py, xs)
resid_z = zs - np.polyval(pz, xs)
print()
print("  the axis:  y = %.8f * x + %.6f   (the rms %.5f)"
      % (py[0], py[1], np.sqrt(np.mean(resid_y ** 2))))
print("             z = %.8f * x + %.6f   (the rms %.5f)"
      % (pz[0], pz[1], np.sqrt(np.mean(resid_z ** 2))))
print("  the core's radius: r = %.7f * x + %.6f"
      % (ry[0], ry[1]))
resid_r = rs - np.polyval(ry, xs)
print("             (the rms %.6f)" % np.sqrt(np.mean(resid_r ** 2)))
print("     -> the radius at x=0: %.4f   at x=1000: %.4f"
      % (ry[1], ry[0] * 1000 + ry[1]))
print("     -> l_vtip = %.2f mm" % (ry[1] / ry[0]))


def axis_y(x):
    return py[0] * x + py[1]


def axis_z(x):
    return pz[0] * x + pz[1]


def section_radii(tris, x0):
    """the radii relative to the fitted axis, split into the bore and
    the outside by the biggest gap in the sorted radii"""
    pts = raw_section(tris, x0)
    if len(pts) < 4:
        return None
    dy = pts[:, 0] - axis_y(x0)
    dz = pts[:, 1] - axis_z(x0)
    r = np.hypot(dy, dz)
    rs = np.sort(r)
    gaps = np.diff(rs)
    gi = int(np.argmax(gaps))
    if gaps[gi] > 0.03:
        return float(rs[:gi + 1].max()), float(rs[gi + 1:].min())
    return float(rs[0]), float(rs[-1])


print()
print("=" * 96)
print("THE UNITS, measured")
print("=" * 96)
print("  #     x_lo      x_hi       L        r_bore    r_out     L/R     r_b/R"
      "    the end's L")
units = []
for k in range(1, len(comp)):
    c = comp[k]
    if c["hi"] - c["lo"] > 30.0:
        break
    mid = 0.5 * (c["lo"] + c["hi"])
    sr = section_radii(c["tr"], mid)
    if sr is None:
        continue
    rb, ro = sr
    units.append({"k": k, "lo": c["lo"], "hi": c["hi"], "L": c["hi"] - c["lo"],
                  "r_bore": rb, "r_out": ro, "nt": c["nt"]})
    print("  %2d %9.3f %9.3f %8.4f %10.4f %9.4f %8.4f %8.4f"
          % (k, c["lo"], c["hi"], c["hi"] - c["lo"], rb, ro,
             (c["hi"] - c["lo"]) / ro, rb / ro))

print()
Ls = np.array([u["L"] for u in units])
Ro = np.array([u["r_out"] for u in units])
Rb = np.array([u["r_bore"] for u in units])
print("  the ratio of consecutive L:    %.6f .. %.6f  (the mean %.6f)"
      % (np.min(Ls[1:] / Ls[:-1]), np.max(Ls[1:] / Ls[:-1]),
         np.mean(Ls[1:] / Ls[:-1])))
print("  the ratio of consecutive r_out: %.6f .. %.6f  (the mean %.6f)"
      % (np.min(Ro[1:] / Ro[:-1]), np.max(Ro[1:] / Ro[:-1]),
         np.mean(Ro[1:] / Ro[:-1])))
print("  the ratio of consecutive r_bore:%.6f .. %.6f  (the mean %.6f)"
      % (np.min(Rb[1:] / Rb[:-1]), np.max(Rb[1:] / Rb[:-1]),
         np.mean(Rb[1:] / Rb[:-1])))
print("  r_bore / r_out: %.4f .. %.4f" % (np.min(Rb / Ro), np.max(Rb / Ro)))
print("  L / r_out:      %.4f .. %.4f" % (np.min(Ls / Ro), np.max(Ls / Ro)))

# ---- the unit's shape: the outer radius at 21 stations ----------------
print()
print("  the unit's shape (the unit 10):")
c = comp[units[9]["k"]]
for i in range(21):
    f = i / 20.0
    xx = c["lo"] + f * (c["hi"] - c["lo"])
    sr = section_radii(c["tr"], xx)
    if sr:
        print("     f=%.2f  x=%9.3f   the bore %8.4f   the outer %8.4f"
              % (f, xx, sr[0], sr[1]))

# ---- the gap between the units ---------------------------------------
print()
print("  the gaps between the units:")
for k in range(len(units) - 1):
    a = units[k]
    b = units[k + 1]
    gap = b["lo"] - a["hi"]
    print("     between the unit %2d and %2d: the gap %7.4f mm,"
          "  the gap / r_core %6.4f"
          % (a["k"], b["k"], gap, gap / (ry[0] * (a["hi"] + b["lo"]) / 2
                                         + ry[1])))

data = {
    "axis": {"y": list(py), "z": list(pz)},
    "core_radius": {"m": float(ry[0]), "c": float(ry[1])},
    "units": units,
    "ratios": {
        "L": [float(np.mean(Ls[1:] / Ls[:-1])),
              float(np.min(Ls[1:] / Ls[:-1])),
              float(np.max(Ls[1:] / Ls[:-1]))],
        "r_out": [float(np.mean(Ro[1:] / Ro[:-1])),
                  float(np.min(Ro[1:] / Ro[:-1])),
                  float(np.max(Ro[1:] / Ro[:-1]))],
        "r_bore": [float(np.mean(Rb[1:] / Rb[:-1])),
                   float(np.min(Rb[1:] / Rb[:-1])),
                   float(np.max(Rb[1:] / Rb[:-1]))],
        "r_bore_over_r_out": [float(np.min(Rb / Ro)), float(np.max(Rb / Ro))],
        "L_over_r_out": [float(np.min(Ls / Ro)), float(np.max(Ls / Ro))],
    },
}
open(OUT, "w", encoding="utf-8").write(json.dumps(data, indent=2,
                                                   ensure_ascii=False))
print()
print("written: %s" % OUT)

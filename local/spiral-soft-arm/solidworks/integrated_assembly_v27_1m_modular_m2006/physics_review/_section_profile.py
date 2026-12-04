"""The author's MEASURED cross-section, rebuilt from the outer boundary.

The earlier profile mixed the bore's points into the radius list, which
put spurious minima (r = 0.109) into the outer boundary. The outer
boundary is the MAXIMUM radius in each angular bin.

This script takes the author's 1 m three-cable model, cuts it at a
station in the middle of a large unit, and for each of 360 angular bins
takes the maximum radius about the fitted axis. The result is the
author's actual outer profile, which is then normalised by the max
radius and written to `_v29_section_profile.json`.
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
OUT = "_v29_section_profile.json"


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
print("the axis: y = %.8f*x + %.6f ; z = %.8f*x + %.6f"
      % (py[0], py[1], pz[0], pz[1]))

# the big unit: the one at f = 0.5 of the unit list (the 10th unit)
unit = comp[10]
x0 = 0.5 * (unit["lo"] + unit["hi"])
pts = raw_section(unit["tr"], x0)
dy = pts[:, 0] - (py[0] * x0 + py[1])
dz = pts[:, 1] - (pz[0] * x0 + pz[1])
r = np.hypot(dy, dz)
th = (np.degrees(np.arctan2(dz, dy)) + 360.0) % 360.0
print("the station x = %.3f, %d points, the radii %.4f..%.4f"
      % (x0, len(pts), r.min(), r.max()))

# The section has two closed curves: the BORE and the OUTER boundary.
# Separate them by the biggest gap in the sorted radii, then take the
# outer boundary's max radius in each 1-degree bin.
rs = np.sort(r)
gaps = np.diff(rs)
gi = int(np.argmax(gaps))
bore_r = rs[gi]
outer_cut = 0.5 * (rs[gi] + rs[gi + 1])
print("the bore's radius %.4f, the outer boundary starts at %.4f"
      % (bore_r, outer_cut))

NB = 360
outer = np.full(NB, -1.0)
for i in range(len(r)):
    if r[i] < outer_cut:
        continue
    b = int(th[i]) % NB
    if r[i] > outer[b]:
        outer[b] = r[i]
missing = np.where(outer < 0)[0]
print("the empty bins:", len(missing))
if len(missing):
    # fill them by interpolation
    good = np.where(outer >= 0)[0]
    outer = np.interp(np.arange(NB), good, outer[good])

rmax = outer.max()
print("the max radius %.4f" % rmax)
print()
print("  the outer boundary, every 10 degrees:")
for t in range(0, 360, 10):
    print("    %3d deg: r/rmax %8.4f" % (t, outer[t] / rmax))

# the hexagon: the vertices and the flats
print()
print("  the peaks (the local maxima):")
for i in range(NB):
    a, b, c = outer[(i - 1) % NB], outer[i], outer[(i + 1) % NB]
    if b >= a and b >= c and b > 0.9 * rmax:
        print("    %3d deg: %.4f" % (i, b / rmax))
print("  the minima:")
for i in range(NB):
    a, b, c = outer[(i - 1) % NB], outer[i], outer[(i + 1) % NB]
    if b <= a and b <= c and b < 0.7 * rmax:
        print("    %3d deg: %.4f" % (i, b / rmax))

data = {"theta_deg": list(range(NB)),
        "r_over_rmax": [float(v) for v in (outer / rmax)],
        "source": "the author's 三缆软体臂_拓展模型.STL, the unit 10's mid"
                  " station, the outer boundary",
        "rmax_mm": float(rmax)}
open(OUT, "w", encoding="utf-8").write(json.dumps(data, indent=2,
                                                  ensure_ascii=False))
print()
print("written: %s (%d points)" % (OUT, NB))

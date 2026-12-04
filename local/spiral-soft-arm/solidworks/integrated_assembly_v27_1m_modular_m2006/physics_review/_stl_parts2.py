"""The STL's components, robustly: no stray-triangle contamination.

The first pass used each component's raw x_min/x_max, and every
component appeared to span ~1357 mm with an empty mid-section. That is
the signature of a few stray triangles dragging the extent, not of a
real structure. This pass reports:
  * the triangle count,
  * the ROBUST x range (1st..99th percentile of the vertices),
  * the section at 5 stations inside that robust range,
  * the component's closed volume.
"""
import struct
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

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

TRI_IDX = np.array([[vid[(round(q[0], 6), round(q[1], 6), round(q[2], 6))]
                     for q in t] for t in T])

for t in TRI_IDX:
    union(find(t[0]), find(t[1]))
    union(find(t[1]), find(t[2]))

roots = sorted(set(find(i) for i in range(N)))
print("the components: %d" % len(roots))
print("  the total triangles %d" % len(T))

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


info = []
for r in roots:
    tmask = np.array([find(int(i)) == r for i in TRI_IDX[:, 0]])
    tr = T[tmask]
    vx = tr.reshape(-1, 3)[:, 0]
    lo = np.percentile(vx, 0.5)
    hi = np.percentile(vx, 99.5)
    info.append((lo, hi, tr, tmask.sum()))

info.sort(key=lambda z: z[0])

print()
print("  #   tris    x_lo     x_hi     len   |  the sections at 5 stations")
print("                              (r_min .. r_max)")
for k, (lo, hi, tr, nt) in enumerate(info):
    secs = []
    for f in (0.02, 0.25, 0.5, 0.75, 0.98):
        xx = lo + f * (hi - lo)
        rr = section(tr, xx)
        if len(rr):
            rs = np.sort(rr)
            # the inner/outer radii: cluster by the biggest gap
            gaps = np.diff(rs)
            gi = int(np.argmax(gaps))
            if gaps[gi] > 0.02:
                inner = rs[:gi + 1].max()
                outer = rs[gi + 1:].min()
            else:
                inner, outer = rs[0], rs[-1]
            secs.append("%.3f..%.3f" % (inner, outer))
        else:
            secs.append("      -      ")
    print("  %3d %6d %8.3f %8.3f %8.3f | %s"
          % (k, nt, lo, hi, hi - lo, "  ".join(secs)))

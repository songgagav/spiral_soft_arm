"""Re-measure the author's 3-cable STL, part by part, with exact sections.

The question: the ELASTIC AXIS's radius at the tip. Two earlier
measurements disagree:

  * the units' BOREs measure 0.448 (tip) .. 1.689 mm;
  * the CORE's cone law r = m*(x + l_vtip), m = 0.0057964, l_vtip = 466.82,
    gives r = 2.706 mm at the STL's x = 0.

Those cannot both be true of the same part. This script settles it by
listing every connected component with its x-range and its EXACT
cross-section radii (triangle-plane intersection, not vertex binning),
so that a solid can be told from a tube and a tube's bore can be read
off directly.
"""
import struct
import sys
import math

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

tree = cKDTree(V)
pairs = tree.query_pairs(r=1e-4, output_type="ndarray")
N = len(V)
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

for t in T:
    a, b, c = (vid[(round(q[0], 6), round(q[1], 6), round(q[2], 6))] for q in t)
    union(find(a), find(b))
    union(find(b), find(c))

roots = sorted(set(find(i) for i in range(N)))
parts = {}
for r in roots:
    idxs = [i for i in range(N) if find(i) == r]
    parts[r] = np.array(idxs)

# the axis, fitted by least squares on the outer envelope
AY, BY = -80.35451, -0.000162
AZ, BZ = 963.66966, 0.000123


def tris_of(comp):
    mask = np.zeros(N, dtype=bool)
    mask[comp] = True
    out = []
    for t in T:
        ii = [vid[(round(q[0], 6), round(q[1], 6), round(q[2], 6))] for q in t]
        if all(mask[i] for i in ii):
            out.append(t)
    return np.array(out)


def section(tris, x0):
    """the exact cross-section's (r, phi) at x0"""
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
    tr = tris_of(parts[r])
    x0 = tr[:, 0].min()
    x1 = tr[:, 0].max()
    info.append((x0, x1, tr, parts[r]))

info.sort(key=lambda z: z[0])

print("the parts, ordered along x:")
print("   #   x_min     x_max     len    r_max@start  r_min@start"
      "  r_max@mid  r_min@mid  r_max@end  r_min@end")
for k, (x0, x1, tr, comp) in enumerate(info):
    row = []
    for xx in (x0 + 1e-6, 0.5 * (x0 + x1), x1 - 1e-6):
        rr = section(tr, xx)
        if len(rr):
            row.append((rr.max(), rr.min()))
        else:
            row.append((float("nan"), float("nan")))
    print("  %3d %9.3f %9.3f %8.3f   %8.4f %9.4f   %8.4f %8.4f   %8.4f %8.4f"
          % (k, x0, x1, x1 - x0, row[0][0], row[0][1], row[1][0], row[1][1],
             row[2][0], row[2][1]))

# the core = the part that spans the whole length
core = max(info, key=lambda z: z[1] - z[0])
print()
print("the CORE: x %.3f .. %.3f" % (core[0], core[1]))
tr = core[2]
print("  its exact sections:")
for f in (0.001, 0.02, 0.1, 0.25, 0.5, 0.75, 0.9, 0.98, 0.999):
    xx = core[0] + f * (core[1] - core[0])
    rr = section(tr, xx)
    if len(rr):
        rs = np.sort(rr)
        print("    x=%9.3f  r_max=%8.4f  r_min=%8.4f  r_med=%8.4f  n=%d"
              % (xx, rs[-1], rs[0], np.median(rs), len(rs)))

# fit the core's radius
xs, rs = [], []
for f in np.linspace(0.005, 0.995, 60):
    xx = core[0] + f * (core[1] - core[0])
    rr = section(tr, xx)
    if len(rr):
        xs.append(xx)
        rs.append(rr.max())
xs = np.array(xs)
rs = np.array(rs)
A = np.vstack([xs, np.ones_like(xs)]).T
(m, c), *_ = np.linalg.lstsq(A, rs, rcond=None)
print()
print("  the core's outer radius: r = %.7f*x + %.6f" % (m, c))
print("    -> the radius at the STL's x=0: %.4f" % (m * 0 + c))
print("    -> the radius at the STL's x=231: %.4f" % (m * 231.29 + c))
print("    -> the rms residual: %.6f mm"
      % np.sqrt(np.mean((A @ np.array([m, c]) - rs) ** 2)))

# now the UNITS' bores: the hole in each unit, measured as the inner
# boundary of the unit's end face
print()
print("the units' BORES, measured from their end faces:")
for k in range(1, len(info)):
    x0, x1, tr, comp = info[k]
    # the unit's tip end face: just inside x0
    rr = section(tr, x0 + 1e-4)
    rs = np.sort(rr)
    # the end face is an annulus: the radii cluster
    if len(rs) < 4:
        continue
    # find the gap in the sorted radii -> the bore
    gaps = np.diff(rs)
    gi = int(np.argmax(gaps))
    bore = (rs[gi] + rs[gi + 1]) / 2.0 if gaps[gi] > 0.05 else float("nan")
    print("  unit %2d: x %8.3f..%8.3f  r_max %8.4f  the end face's radii"
          " %8.4f..%8.4f  the BORE %8.4f"
          % (k, x0, x1, rs[-1], rs[0], bore))

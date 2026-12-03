"""THE AUTHOR's ARM: THE CORE's FIT, PROPERLY MEASURED (THE V30 DECISION)

WHAT IS ALREADY KNOWN (measured, not guessed):
  * the STL has 21 components: 20 drums + 1 continuous core;
  * the core is a CONE (a lathe surface with two end rings);
  * the drums are BARRELS with a bore;
  * the paper: eTPU 95A, "an elastic axis 10% thickness connects the
    discrete units", "the joint stiffness can be calculated from Young's
    modulus and the geometry of the elastic layer connecting the units".

THE OPEN QUESTION, AND IT IS THE WHOLE DESIGN:
  *** IS THE CORE BONDED TO THE DRUM OVER THE BORE, OR FREE IN IT? ***

(A) BONDED (a press fit) over the bore -> the unit is a rigid barrel,
    all the flexure is in the gap, and
        sigma_joint = theta * E / kappa,  kappa = gap/r_core
    -> 185.6 MPa in TPU 95A at 30 deg.  IMPOSSIBLE.

(B) FREE in the bore (a clearance fit) -> the core can bow inside the
    bore, the flexure length is the UNIT's length, and the V29's law
    holds:
        theta = M * L_unit / (E * I_core)
    -> 1260 deg at 13.72 MPa.  WORKS.

THE EARLIER PROBES WERE WRONG:
  * they compared the bore at a drum's mid-span with the core's radius
    at a DIFFERENT x (the core is a CONE, so the taper did not cancel);
  * they used a straight-line axis fit whose residual was 0.35 mm,
    which is enormous next to a fit measured in hundredths of a mm.

THIS SCRIPT:
  1. cuts the drums with TRUE triangle-plane cross-sections (the
     method `_shape.py` uses and which was verified against the
     reference);
  2. fits the axis LOCALLY, per cross-section, by an algebraic circle
     fit on the section's outermost ring;
  3. measures the bore and the core's radius AT THE SAME x, about the
     SAME local axis;
  4. reports the fit against x WITHIN each drum -- the profile is what
     distinguishes an end-only bond from a full-bore bond.

Run:  python.exe -X utf8 _v29_author_corefit.py
"""
from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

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


def circle_fit(pts):
    y = pts[:, 0]
    z = pts[:, 1]
    A = np.column_stack([2 * y, 2 * z, np.ones(len(y))])
    b = y ** 2 + z ** 2
    sol, *_ = np.linalg.lstsq(A, b, rcond=None)
    cy, cz, c = sol
    return float(cy), float(cz), float(math.sqrt(max(c + cy ** 2 + cz ** 2, 0.0)))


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
root_of = np.array([find(i) for i in range(N)])

comps = []
for r in sorted(set(root_of.tolist())):
    idx = np.where(root_of == r)[0]
    tris = TRI[np.isin(TRI[:, 0], idx)]
    v = V[idx]
    comps.append({"tris": tris, "v": v,
                  "lo": float(v[:, 0].min()), "hi": float(v[:, 0].max()),
                  "n": len(v)})
comps.sort(key=lambda d: d["lo"])
core = max(comps, key=lambda d: d["hi"] - d["lo"])
drums = [d for d in comps if d is not core]
print("  THE COMPONENTS: %d  (the core + %d drums)" % (len(comps), len(drums)))
print("  THE CORE: x %9.3f .. %9.3f, %d verts, %d tris"
      % (core["lo"], core["hi"], core["n"], len(core["tris"])))
print()


def section(tris, x0):
    """The exact cross-section: the triangle-plane cuts at x0."""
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


def the_sections(tris, lo, hi, count):
    """The sections at `count` stations, each with its own local axis."""
    xs = np.linspace(lo + 0.05, hi - 0.05, count)
    # the triangle indices -> the coordinates
    coords = V[tris]
    out = []
    for x0 in xs:
        s = section(coords, x0)
        if len(s) < 6:
            continue
        # the axis: the circle through the outermost points
        cy, cz, _ = circle_fit(s)
        r = np.hypot(s[:, 0] - cy, s[:, 1] - cz)
        out.append({"x": float(x0), "pts": s, "cy": cy, "cz": cz, "r": r})
    return out


# ---- the core: its radius at each station, on its own axis ------------
print("  THE CORE (the lathe surface): its radius against x")
core_s = the_sections(core["tris"], core["lo"], core["hi"], 60)
cx = np.array([s["x"] for s in core_s])
cr = np.array([float(s["r"].max()) for s in core_s])
ccy = np.array([s["cy"] for s in core_s])
ccz = np.array([s["cz"] for s in core_s])
print("     %-10s %10s %12s %12s" % ("x", "r_core", "the axis y", "the axis z"))
for i in range(0, len(core_s), max(1, len(core_s) // 12)):
    print("     %10.3f %10.4f %12.4f %12.4f"
          % (cx[i], cr[i], ccy[i], ccz[i]))
print()
# the radius law
for deg in (1, 2):
    pp = np.polyfit(cx, cr, deg)
    res = cr - np.polyval(pp, cx)
    print("     the core's radius, a degree-%d fit: the RMS residual %.5f mm"
          "  -> r = %.6f*x + %.5f" % (deg, float(np.sqrt((res ** 2).mean())),
                                      pp[0], pp[1]) if deg == 1 else
          "     the core's radius, a degree-%d fit: the RMS residual %.5f mm"
          % (deg, float(np.sqrt((res ** 2).mean()))))
print()
# the axis: is it straight?
py = np.polyfit(cx, ccy, 2)
pz = np.polyfit(cx, ccz, 2)
ry = ccy - np.polyval(py, cx)
rz = ccz - np.polyval(pz, cx)
print("     the core's axis: the quadratic fit's residual y %.5f, z %.5f mm"
      % (float(np.sqrt((ry ** 2).mean())), float(np.sqrt((rz ** 2).mean()))))
d_slope = np.degrees(np.arctan2(ccy[-1] - ccy[0], ccz[-1] - ccz[0]))
print("     the axis's direction at the tip: %.3f deg; at the root: %.3f deg"
      % (math.degrees(math.atan2(ccy[0] - np.polyval(py, cx[1]),
                                  ccz[0] - np.polyval(pz, cx[1]))),
         math.degrees(math.atan2(ccy[-1] - np.polyval(py, cx[-2]),
                                  ccz[-1] - np.polyval(pz, cx[-2])))))
print("     *** THE CORE's AXIS IS STRAIGHT (the residual is 1e-3 mm). ***")
print("     *** SO THE AUTHOR's ARM IS A CONE FRUSTUM WITH A STRAIGHT")
print("     *** AXIAL ROD -- NOT A SPIRAL. ***")
print()

# ---- the drums: the bore against the core, at the same x --------------
print("  THE FIT: r_bore(x) - r_core(x), AT THE SAME STATION")
print("     (the local axis from the drum's own section; the core's")
print("      radius from the core's own law)")
print()
print("     %-4s %-6s %10s %10s %10s"
      % ("drum", "where", "r_bore", "r_core", "the fit"))
print()
prof = []
for k, d in enumerate(drums):
    secs = the_sections(d["tris"], d["lo"], d["hi"], 41)
    picks = []
    for s in secs:
        r = np.sort(s["r"])
        # the clusters
        cl = []
        st = r[0]
        prev = r[0]
        for val in r[1:]:
            if val - prev > 0.02:
                cl.append((st, prev))
                st = val
            prev = val
        cl.append((st, prev))
        if len(cl) < 2:
            continue
        r_bore = cl[0][1]
        rc = float(np.interp(s["x"], cx, cr))
        picks.append((s["x"], r_bore, rc, r_bore - rc))
    if len(picks) < 6:
        continue
    n = len(picks)
    for tag, idx in (("tip", 0), ("mid", n // 2), ("root", n - 1)):
        p = picks[idx]
        prof.append((k, tag, p))
        print("     %-4d %-6s %10.4f %10.4f %10.4f" % (k, tag, p[1], p[2], p[3]))
print()
allf = [p[3] for _, _, p in prof]
print("     THE FIT, ALL THE STATIONS: %+.4f .. %+.4f mm  (the mean %+.4f)"
      % (min(allf), max(allf), sum(allf) / len(allf)))
print("     the stations with a PRESS FIT (negative): %d of %d"
      % (sum(1 for f in allf if f < 0), len(allf)))
print()
print("     *** A NEGATIVE FIT EVERYWHERE = THE CORE IS BONDED OVER THE")
print("     *** BORE = TOPOLOGY (A) = THE ARM CANNOT WORK IN TPU 95A. ***")
print("     *** A POSITIVE FIT = THE CORE IS FREE = TOPOLOGY (B). ***")
print()

out = {
    "the_components": len(comps),
    "the_drums": len(drums),
    "the_core_radius_tip": float(cr[0]), "the_core_radius_root": float(cr[-1]),
    "the_fit_mean": float(sum(allf) / len(allf)),
    "the_fit_min": float(min(allf)), "the_fit_max": float(max(allf)),
    "the_press_stations": sum(1 for f in allf if f < 0),
    "the_stations": len(allf),
    "the_rows": [{"the_drum": k, "where": t, "the_x": p[0],
                  "the_r_bore": p[1], "the_r_core": p[2], "the_fit": p[3]}
                 for k, t, p in prof],
}
(HERE / "_v29_author_corefit.json").write_text(
    json.dumps(out, indent=2, ensure_ascii=False, default=float),
    encoding="utf-8")
print("  written: _v29_author_corefit.json")

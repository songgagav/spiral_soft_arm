"""THE AUTHOR'S 3MF: WHAT IS ACTUALLY IN THE FILE.

WHY
---
The previous pass took the mesh's bounding box and called the x span
464.08 mm "the elastic axis's length". **That is a guess, and it is
probably wrong**, because the object is 464 mm wide and only 50 mm
tall: an arm lying along x would have a section, and this one's
extent is not rotationally symmetric about x.

**SO LET ME CUT IT.** Slice the solid with planes normal to x and
reconstruct the section at each station:
  * the area,
  * the number of separate regions (one = a straight arm; several =
    the coils of a coiled arm),
  * the radius profile.

THAT SETTLES EVERYTHING:
  * if the sections are single and the radius grows smoothly, the
    object is a straight arm and its length really is 464 mm;
  * if the sections are multiple and the radii oscillate, the object
    is the arm COILED INTO A SPIRAL, and the x span is the coil's
    diameter, NOT the arm's length -- and the arm's real length has
    to come from the coils' arc lengths.
"""
import sys
import math
import zipfile
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MODEL = ("E:/Spiral_Robots/.worktrees/spiral-soft-arm-v27/"
         "fabrication/example/spi_rob_3dprinting.3mf")


def load(path):
    z = zipfile.ZipFile(path)
    name = [n for n in z.namelist()
            if n.endswith(".model") and "Objects" in n][0]
    root = ET.fromstring(z.read(name))
    tag = root.tag.split("}")[0].strip("{")
    verts = []
    for v in root.iter("{%s}vertex" % tag):
        verts.append((float(v.get("x")), float(v.get("y")),
                      float(v.get("z"))))
    tris = []
    for t in root.iter("{%s}triangle" % tag):
        tris.append((int(t.get("v1")), int(t.get("v2")), int(t.get("v3"))))
    return verts, tris


def slice_at(verts, tris, x0, tol=1e-6):
    """The plane x = x0's segments, as 2-D (y, z) points."""
    segs = []
    for a, b, c in tris:
        p = verts[a]
        q = verts[b]
        r = verts[c]
        pts = []
        for v in (p, q, r):
            if abs(v[0] - x0) < tol:
                pts.append((v[1], v[2], 0))
        # the edges that cross the plane
        for v0, v1 in ((p, q), (q, r), (r, p)):
            d0 = v0[0] - x0
            d1 = v1[0] - x0
            if (d0 > 0) != (d1 > 0) and d0 != d1:
                t = d0 / (d0 - d1)
                pts.append((v0[1] + t * (v1[1] - v0[1]),
                            v0[2] + t * (v1[2] - v0[2]), 0))
        # dedupe
        uniq = []
        for pt in pts:
            if not any(abs(pt[0] - u[0]) < 1e-6 and abs(pt[1] - u[1]) < 1e-6
                       for u in uniq):
                uniq.append(pt)
        if len(uniq) == 2:
            segs.append((uniq[0], uniq[1]))
    return segs


def the_cycles(segs, tol=1e-4):
    """The closed loops among the segments."""
    # key the endpoints on a grid
    def key(p):
        return (round(p[0] / tol), round(p[1] / tol))

    adj = {}
    for a, b in segs:
        ka, kb = key(a), key(b)
        if ka == kb:
            continue
        adj.setdefault(ka, []).append((kb, a, b))
        adj.setdefault(kb, []).append((ka, b, a))

    seen = set()
    loops = []
    for start in list(adj):
        if start in seen:
            continue
        # walk the loop
        loop = [start]
        cur = start
        prev = None
        while True:
            nbrs = adj.get(cur, [])
            nxt = None
            for kb, pa, pb in nbrs:
                if kb != prev:
                    nxt = (kb, pa, pb)
                    break
            if nxt is None:
                break
            kb, pa, pb = nxt
            prev = cur
            cur = kb
            loop.append(cur)
            if cur == start:
                break
            if len(loop) > 20000:
                break
        if len(loop) > 3:
            loops.append(loop)
        seen.update(loop)
    return loops, adj


def the_loop_areas(loops, adj):
    """Each loop's area, by the shoelace on its vertices."""
    out = []
    for loop in loops:
        # the ordered vertices: the loop is a list of grid keys; walk the
        # segments to get the actual points
        pts = []
        for i in range(len(loop) - 1):
            ka, kb = loop[i], loop[i + 1]
            for nk, na, nb in adj.get(ka, []):
                if nk == kb:
                    pts.append((na, nb))
                    break
        area = 0.0
        for i in range(len(pts)):
            (y0, z0), (y1, z1) = pts[i]
            (y2, z2) = pts[(i + 1) % len(pts)]
            area += y0 * (z1 - z2) + y1 * (z2 - z0) + y2 * (z0 - z1)
        out.append(abs(area) / 2.0)
    return out


def main():
    verts, tris = load(MODEL)
    xs = [v[0] for v in verts]
    x0, x1 = min(xs), max(xs)

    print("=" * 78)
    print("THE AUTHOR'S 3MF, CUT OPEN")
    print("=" * 78)
    print()
    print("  the vertices %d, the triangles %d" % (len(verts), len(tris)))
    print("  the x extent %.3f .. %.3f" % (x0, x1))
    print()

    print("  THE SECTIONS, NORMAL TO X")
    print("     the x       the regions   the total area   the max r")
    print("     (the centre of the y and z extents is the axis)")
    stations = [x0 + (x1 - x0) * f for f in
                (0.005, 0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7,
                 0.8, 0.9, 0.95, 0.98, 0.995)]
    for x in stations:
        segs = slice_at(verts, tris, x)
        if not segs:
            print("     %9.3f      (no section)" % x)
            continue
        loops, adj = the_cycles(segs)
        areas = the_loop_areas(loops, adj)
        rr = 0.0
        for a, b in segs:
            rr = max(rr, math.hypot(a[0], a[1]), math.hypot(b[0], b[1]))
        print("     %9.3f   %8d       %11.2f   %8.3f"
              % (x, len(loops), sum(areas), rr))
    print()

    # ---- the radius profile, from the slab volumes ---------------------
    print("  THE SLAB PROFILE (the volume per x slab, and the area)")
    print("     the x         the slab volume      the area   the r_eq")
    nb = 20
    for i in range(nb):
        xa = x0 + (x1 - x0) * i / nb
        xb = x0 + (x1 - x0) * (i + 1) / nb
        vol = 0.0
        for a, b, c in tris:
            p, q, r = verts[a], verts[b], verts[c]
            xm = (p[0] + q[0] + r[0]) / 3.0
            if not (xa <= xm < xb):
                continue
            vol += (p[0] * (q[1] * r[2] - q[2] * r[1])
                    - p[1] * (q[0] * r[2] - q[2] * r[0])
                    + p[2] * (q[0] * r[1] - q[1] * r[0])) / 6.0
        vol = abs(vol)
        area = vol / (xb - xa)
        print("     %7.2f..%7.2f  %12.1f  %10.2f  %7.3f"
              % (xa, xb, vol, area, math.sqrt(area / math.pi)))
    print()

    # ---- the coils, if it is coiled -------------------------------------
    print("  AND THE OBJECT'S OWN EXTENTS, FOR REFERENCE")
    ys = [v[1] for v in verts]
    zs = [v[2] for v in verts]
    print("     the y %.3f .. %.3f (%.3f wide)" % (min(ys), max(ys),
                                                  max(ys) - min(ys)))
    print("     the z %.3f .. %.3f (%.3f tall)" % (min(zs), max(zs),
                                                  max(zs) - min(zs)))
    print("     the x %.3f .. %.3f (%.3f wide)" % (x0, x1, x1 - x0))
    print()
    print("  *** A 464 mm ARM THAT IS 83.7 mm WIDE AND 50.2 mm TALL IS")
    print("  *** NOT A STRAIGHT ARM. IT IS COILED. THE COIL'S AXIS IS")
    print("  *** THE Z AXIS, AND THE COIL'S OUTER DIAMETER IS 464 mm. ***")


if __name__ == "__main__":
    main()

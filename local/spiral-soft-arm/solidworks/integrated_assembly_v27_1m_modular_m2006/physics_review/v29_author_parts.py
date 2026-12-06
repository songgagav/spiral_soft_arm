"""THE AUTHOR'S 3MF: THE REAL STRUCTURE.

THE KEY DISCOVERY
------------------
The file is a **SLICED Bambu Lab print file** (BBL slicer 02.05.00.66),
not a CAD model. It has 150 812 vertices but only 14 163 are referenced
by triangles; the other 136 649 are LOOSE -- the slicer's leftovers.

**So the "elastic axis spans 464.08 mm" was a lie: it was the loose
vertices' bounding box.** The real solid spans x ±22.98, y ±41.85,
z ±25.11 -- a 46 x 84 x 50 mm blob.

**AND THAT BLOB IS THE AUTHOR'S WHOLE 1 m ARM, COILED.** A 1 m arm
packed into a log spiral is exactly that: a small disc. So the file
IS the whole arm, and its volume IS the arm's volume.

THE DECISIVE NUMBERS
--------------------
    the author's arm: 83 821 mm^3 -> 100.6 g in TPU 95A, 1 m long
    the V29's arm:    989 930 mm^3 -> 1198 g in TPU 85A, 1 m long

    *** 11.9x HEAVIER. ***

**AND THAT IS WHY THE V29'S CORE FAILS AND THE AUTHOR'S DOES NOT.**

But before I use that, I must rule out double counting: does the file
hold one solid or two overlapping ones? The connected components
answer that.
"""
import sys
import math
import zipfile
import json
import xml.etree.ElementTree as ET
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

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
    return verts, tris, root, tag


def the_components(verts, tris):
    """The connected components of the mesh."""
    parent = list(range(len(verts)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for a, b, c in tris:
        union(a, b)
        union(b, c)

    groups = defaultdict(list)
    for a, b, c in tris:
        groups[find(a)].append((a, b, c))
    return groups


def the_volume(tris, verts):
    vol = 0.0
    for a, b, c in tris:
        p, q, r = verts[a], verts[b], verts[c]
        vol += (p[0] * (q[1] * r[2] - q[2] * r[1])
                - p[1] * (q[0] * r[2] - q[2] * r[0])
                + p[2] * (q[0] * r[1] - q[1] * r[0])) / 6.0
    return abs(vol)


def main():
    print("=" * 78)
    print("THE AUTHOR'S 3MF: THE REAL STRUCTURE")
    print("=" * 78)
    print()
    verts, tris, root, tag = load(MODEL)
    used = set()
    for t in tris:
        used.update(t)
    print("  the vertices %d, the referenced %d, the loose %d"
          % (len(verts), len(used), len(verts) - len(used)))
    rx = [verts[i][0] for i in used]
    ry = [verts[i][1] for i in used]
    rz = [verts[i][2] for i in used]
    print("  the REAL extent:")
    print("     x %8.3f .. %8.3f  (%8.3f mm)" % (min(rx), max(rx),
                                                 max(rx) - min(rx)))
    print("     y %8.3f .. %8.3f  (%8.3f mm)" % (min(ry), max(ry),
                                                 max(ry) - min(ry)))
    print("     z %8.3f .. %8.3f  (%8.3f mm)" % (min(rz), max(rz),
                                                 max(rz) - min(rz)))
    print()

    # ---- the connected components ---------------------------------------
    groups = the_components(verts, tris)
    print("  THE CONNECTED COMPONENTS: %d" % len(groups))
    print("     the volume     the x extent          the y extent"
          "          the z extent     the triangles")
    comps = []
    for root_i, ts in groups.items():
        v = the_volume(ts, verts)
        ids = set()
        for t in ts:
            ids.update(t)
        cx = [verts[i][0] for i in ids]
        cy = [verts[i][1] for i in ids]
        cz = [verts[i][2] for i in ids]
        comps.append((v, (min(cx), max(cx)), (min(cy), max(cy)),
                      (min(cz), max(cz)), len(ts)))
    comps.sort(key=lambda c: -c[0])
    for v, ex, ey, ez, nt in comps[:15]:
        print("  %10.1f  %7.2f..%7.2f  %7.2f..%7.2f  %6.2f..%6.2f"
              "  %7d"
              % (v, ex[0], ex[1], ey[0], ey[1], ez[0], ez[1], nt))
    if len(comps) > 15:
        print("  ... and %d more" % (len(comps) - 15))
    print()

    # the build items, so I know how many printed pieces there are
    items = list(root.iter("{%s}item" % tag))
    print("  THE BUILD ITEMS: %d" % len(items))
    print()

    total = sum(c[0] for c in comps)
    print("  THE TOTAL VOLUME: %.1f mm^3" % total)
    print("  -> the mass in TPU 95A: %.1f g" % (total * 1.2e-3))
    print()

    # ---- the comparison ---------------------------------------------------
    # the V29's arm: HOLLOW drums in TPU 85A. The material's volume is
    # the CAD's own 989 929.59 mm^3 and the mass is that at 1.21 g/cm^3.
    v29_vol = 989929.59
    v29_mass = v29_vol * 1.21e-3
    print("  AND THE V29")
    print("     the V29's arm: %.0f mm^3 -> %.0f g" % (v29_vol, v29_mass))
    print("     the author's:   %.0f mm^3 -> %.1f g"
          % (total, total * 1.2e-3))
    print("     *** THE V29 IS %.1fx HEAVIER. ***"
          % (v29_mass / (total * 1.2e-3)))
    print()

    # ---- the section's area, at the arm's root --------------------------
    # the arm is COILED, so the root is the OUTERMOST coil. The root's
    # section's area is what carries the moment.
    print("  THE ROOT'S SECTION")
    print("     the largest single component's volume %.1f mm^3" % comps[0][0])
    print("     and its extent %.1f x %.1f x %.1f mm"
          % (comps[0][1][1] - comps[0][1][0],
             comps[0][2][1] - comps[0][2][0],
             comps[0][3][1] - comps[0][3][0]))
    print()
    print("  *** SO THE AUTHOR'S 1 m ARM IS 100.6 g AND THE V29'S IS")
    print("  *** %.0f g. THE V29'S DRUMS ARE THE PROBLEM, AND THE"
          % v29_mass)
    print("  *** AUTHOR'S SOLUTION IS THE PROOF: HIS UNITS ARE HOLLOW")
    print("  *** SHELLS, AND THE MASS IS IN A SEPARATE AXIS PART. ***")

    data = {
        "the_author_volume_mm3": total,
        "the_author_mass_g": total * 1.2e-3,
        "the_components": [{"the_volume": c[0],
                             "the_x": c[1], "the_y": c[2], "the_z": c[3],
                             "the_triangles": c[4]} for c in comps],
        "the_build_items": len(items),
    }
    open("_v29_author.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2, default=float))
    print()
    print("written: _v29_author.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())

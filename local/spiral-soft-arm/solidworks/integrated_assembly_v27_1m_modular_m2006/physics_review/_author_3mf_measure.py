"""MEASURE THE AUTHOR'S OWN 3MF, GROUND TRUTH.

This is the most important measurement in the whole review, because it
decides what the arm's units ACTUALLY are.

WHY THIS MATTERS
----------------
The reference's `DesignTool._build_unfold_polygons` lays the log-spiral
BAND out along +X as a trapezoid, and the band is then revolved about
the arm's axis. A revolved trapezoid whose inner edge lies ON the axis
gives a BICONE: the radius is 0 at both end planes and peaks on the
barrel.

That is what the current V28 build produces, and it is almost
certainly NOT what the author printed: the paper says the robot is
"four parts assembled using dovetail connectors with a cylindric
central axis serving as the elastic layer", and the author's own 3MF
contains a SEPARATE elastic axis part alongside the drums.

So the real geometry is:
    - each unit is a discrete drum with a real gap to its neighbour;
    - the units are threaded onto ONE continuous elastic axis;
    - the tendon passes through a straight hole in each drum.

This script measures the 3MF's actual meshes and reports, per part:
the axial extent, the radius profile, the number of vertices per
station, and whether the radius ever reaches zero.

The verdict decides whether the V28 arm must be rebuilt again as
discrete drums on a continuous core.
"""
from __future__ import annotations

import io
import math
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
HERE = Path(__file__).resolve().parent
THREE_MF = None
for base in (HERE, HERE.parent.parent.parent, HERE.parent.parent.parent.parent):
    cand = base / "fabrication" / "example" / "spi_rob_3dprinting.3mf"
    if cand.exists():
        THREE_MF = cand
        break
if THREE_MF is None:
    for base in HERE.parents:
        cand = base / "fabrication" / "example" / "spi_rob_3dprinting.3mf"
        if cand.exists():
            THREE_MF = cand
            break


def parse_object_model(data: bytes):
    """Parse one 3MF Objects/*.model into (verts, tris)."""
    root = ET.fromstring(data)
    verts = []
    tris = []
    for v in root.iter():
        tag = v.tag.split("}")[-1]
        if tag == "vertex":
            verts.append((float(v.get("x")), float(v.get("y")),
                          float(v.get("z"))))
        elif tag == "triangle":
            tris.append((int(v.get("v1")), int(v.get("v2")), int(v.get("v3"))))
    return verts, tris


def analyse(oid, verts, tris):
    if not verts:
        return None
    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    zs = [v[2] for v in verts]
    # the part's own frame: the longest axis is the arm's axis
    axes = (xs, ys, zs)
    ai = max(range(3), key=lambda i: max(axes[i]) - min(axes[i]))
    o1 = (ai + 1) % 3
    o2 = (ai + 2) % 3
    ax = axes[ai]
    axmin, axmax = min(ax), max(ax)
    alen = axmax - axmin

    rs = [math.hypot(v[o1], v[o2]) for v in verts]
    rmin, rmax = min(rs), max(rs)

    # the radius profile: bucket the vertices by axial station
    nb = 10
    buckets = [[] for _ in range(nb)]
    for v, r in zip(verts, rs):
        f = (v[ai] - axmin) / alen if alen > 0 else 0.0
        buckets[min(nb - 1, int(f * nb))].append(r)

    # the vertices AT the two end planes (exactly), and the ones near
    def n_at(val, tol=1e-6):
        return sum(1 for v in verts if abs(v[ai] - val) < tol)

    # is there an inner hole? i.e. does every cross-section contain an
    # annulus (vertices at a small radius AND at a large one)?
    # measure the minimum radius over the MIDDLE of the part only
    mid = [r for v, r in zip(verts, rs)
           if axmin + 0.45 * alen < v[ai] < axmin + 0.55 * alen]
    mid_min = min(mid) if mid else 0.0

    prof = []
    for b in buckets:
        if b:
            prof.append("%6.2f" % (sum(b) / len(b)))
        else:
            prof.append("  ----")
    print("  obj %-3s  len %8.3f  r %7.3f..%7.3f  mid_r_min %7.3f"
          "  verts %6d  tris %6d"
          % (oid, alen, rmin, rmax, mid_min, len(verts), len(tris)))
    print("          the mean radius by station: %s" % " ".join(prof))
    print("          the vertices at the end planes: %d and %d   "
          "(a wedge's end plane is a POINT, a drum's is a full face)"
          % (n_at(axmin), n_at(axmax)))
    return {
        "len": alen, "rmin": rmin, "rmax": rmax, "mid_r_min": mid_min,
        "n_end_min": n_at(axmin), "n_end_max": n_at(axmax),
        "nverts": len(verts),
    }


def main():
    if THREE_MF is None:
        print("the author's 3MF was not found")
        return 1
    print("the author's 3MF: %s" % THREE_MF)
    with zipfile.ZipFile(THREE_MF) as z:
        obj_names = sorted(
            (n for n in z.namelist() if n.startswith("3D/Objects/")),
            key=lambda s: int("".join(c for c in s if c.isdigit()) or 0))
        print("the object parts: %d" % len(obj_names))
        print()
        info = []
        for n in obj_names:
            oid = "".join(c for c in Path(n).stem if c.isdigit())
            verts, tris = parse_object_model(z.read(n))
            r = analyse(oid, verts, tris)
            if r:
                r["oid"] = oid
                info.append(r)

    print()
    print("=== the summary ===")
    print("  the parts, sorted by length:")
    for r in sorted(info, key=lambda r: r["len"]):
        print("    obj %-3s len %8.3f  r_max %7.3f  the end-plane vertices"
              " %4d/%4d" % (r["oid"], r["len"], r["rmax"],
                            r["n_end_min"], r["n_end_max"]))

    print()
    print("THE VERDICT IS READ FROM THE NUMBERS ABOVE:")
    print("  - if the drums' radius reaches 0 at their end planes and")
    print("    their end planes have few vertices, they are WEDGES that")
    print("    come to a point on the axis, i.e. the reference's revolved")
    print("    band, NOT discrete drums with a through-going core;")
    print("  - if the drums are annular (a non-zero inner radius at")
    print("    every station) then they are real drums to be threaded")
    print("    onto the separate elastic axis part.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

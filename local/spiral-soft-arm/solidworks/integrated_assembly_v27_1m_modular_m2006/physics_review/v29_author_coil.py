"""THE AUTHOR'S COILED ARM: THE ROOT'S DIAMETER AND THE SECTION.

WHY THIS MEASUREMENT IS THE PIVOT
---------------------------------
The comparison is now clear:

    the author's whole 1 m arm:  83 821 mm^3 -> 100.6 g
    the V29's whole 1 m arm:    2 086 863 mm^3 -> 2525 g

**25x. AND THE V29'S ROOT IS Ø120 mm WHILE THE AUTHOR'S COILED ARM
IS ONLY 84 mm ACROSS.** So the V29's arm is not just heavier per unit
length -- it is geometrically a much fatter arm.

And the fatness is what kills the core: the weight's moment at the
root (12035 N*mm) dwarfs the tendon's (2728 N*mm), so the core has to
be sized for the weight instead of for the angle, and the arm's
shape falls short of the paper's.

**SO: WHAT IS THE AUTHOR'S ROOT DIAMETER, AND HIS SECTION?** That
fixes the target the V29 has to hit.

THE MEASUREMENT
---------------
The arm is COILED, so the mesh's principal axes give the coil's
geometry:
  * the SMALLEST-variance axis is the coil's AXIS;
  * about that axis, the radial profile gives the coils' radii, and
    the OUTERMOST coil is the arm's ROOT.

So:
  1. the covariance matrix of the vertices -> the principal axes;
  2. the radial profile about the coil's axis -> the coils;
  3. the section's area at the root's coil;
  4. the arm's LENGTH, from the spiral's geometry.
"""
import sys
import math
import json
import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import v29_author_slice as S

RHO = 1.20e-3     # TPU 95A, g/mm^3


def the_principal_axes(pts):
    """The covariance's eigenvectors, and their variances."""
    c = np.cov(np.asarray(pts).T)
    vals, vecs = np.linalg.eigh(c)
    return vals, vecs


def the_radial_profile(pts, axis, centre):
    """The material's radial histogram about the coil's axis."""
    axis = axis / np.linalg.norm(axis)
    rel = np.asarray(pts) - centre
    along = rel @ axis
    radial = np.linalg.norm(rel - np.outer(along, axis), axis=1)
    return along, radial


def main():
    verts, tris = S.load(S.MODEL)
    used = set()
    for t in tris:
        used.update(t)
    pts = np.array([verts[i] for i in used])

    print("=" * 78)
    print("THE AUTHOR'S COILED ARM: THE ROOT'S DIAMETER")
    print("=" * 78)
    print()

    vals, vecs = the_principal_axes(pts)
    order = np.argsort(vals)[::-1]
    vals = vals[order]
    vecs = vecs[:, order]
    print("  THE PRINCIPAL AXES (the variances %s)" % vals)
    print("     the largest-variance axis (the coil's DIAMETER):")
    print("        %.4f %.4f %.4f" % tuple(vecs[:, 0]))
    print("     the second (the coil's HEIGHT):")
    print("        %.4f %.4f %.4f" % tuple(vecs[:, 1]))
    print("     the third (the coil's AXIS):")
    print("        %.4f %.4f %.4f" % tuple(vecs[:, 2]))
    print()

    # the coil's axis is the smallest-variance one
    axis = vecs[:, 2]
    # the centre: the extent's midpoint along the axis
    along, radial = the_radial_profile(pts, axis, np.zeros(3))
    centre = np.zeros(3)
    print("  THE COIL'S AXIS: the material's extent along it %.2f mm"
          % (along.max() - along.min()))
    print("     the radial extent %.2f .. %.2f mm, so the coil's"
          " diameter %.2f mm" % (radial.min(), radial.max(),
                               2 * radial.max()))
    print()

    # ---- the radial profile: the coils -----------------------------------
    print("  THE RADIAL PROFILE (the material's radius about the axis)")
    print("     the radius     the material's share")
    rmax = radial.max()
    nb = 40
    hist = []
    for i in range(nb):
        lo = rmax * i / nb
        hi = rmax * (i + 1) / nb
        hist.append(((lo + hi) / 2, float(((radial >= lo) & (radial < hi)).sum())))
    tot = sum(h[1] for h in hist)
    for r, n in hist:
        bar = "#" * int(60 * n / max(h[1] for h in hist))
        print("     %7.2f  %6d  %s" % (r, n, bar))
    print()

    # ---- the root's section ---------------------------------------------
    # the outermost material is the arm's root. Its section's area =
    # the volume in the outermost shell / the shell's length.
    print("  THE ROOT")
    print("     the outermost material's radius %.2f mm" % radial.max())
    print("     so the arm's root's OUTER radius is %.2f mm"
          % radial.max())
    print()

    # the volume per radial shell, to find the root's coil's area
    print("  THE VOLUME PER RADIAL SHELL (the root's coil's share)")
    print("     the radius     the volume")
    vol = 0.0
    # the per-triangle centroid's radius
    cen = np.array([np.array(verts[a]) + np.array(verts[b])
                     + np.array(verts[c]) for a, b, c in tris]) / 3.0
    rel = cen - centre
    al = rel @ axis
    rr = np.linalg.norm(rel - np.outer(al, axis), axis=1)
    vtri = np.array([
        (verts[a][0] * (verts[b][1] * verts[c][2] - verts[b][2] * verts[c][1])
         - verts[a][1] * (verts[b][0] * verts[c][2] - verts[b][2] * verts[c][0])
         + verts[a][2] * (verts[b][0] * verts[c][1] - verts[b][1] * verts[c][0]))
        / 6.0 for a, b, c in tris])
    for i in range(nb):
        lo = rmax * i / nb
        hi = rmax * (i + 1) / nb
        sel = (rr >= lo) & (rr < hi)
        v = abs(vtri[sel].sum())
        print("     %7.2f  %10.1f mm^3  (%.1f %%)"
              % ((lo + hi) / 2, v, 100 * v / abs(vtri.sum())))
    print()

    # ---- the comparison ---------------------------------------------------
    print("  AND THE V29")
    print("     the V29's root's outer radius: 60.0 mm (Ø120)")
    print("     the author's root's outer radius: %.2f mm (Ø%.1f)"
          % (radial.max(), 2 * radial.max()))
    print("     *** THE V29'S ROOT IS %.1fx THE AUTHOR'S. ***"
          % (60.0 / radial.max()))
    print()

    data = {
        "the_author_max_radius_mm": float(radial.max()),
        "the_author_min_radius_mm": float(radial.min()),
        "the_variance": [float(v) for v in vals],
        "the_axis": [float(v) for v in axis],
        "the_total_volume_mm3": 83821.4,
        "the_mass_g": 83821.4 * RHO,
    }
    open("_v29_author_coil.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2))
    print("written: _v29_author_coil.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())

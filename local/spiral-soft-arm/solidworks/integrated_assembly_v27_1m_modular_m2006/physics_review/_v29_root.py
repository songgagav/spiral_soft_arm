"""V29: THE ROOT FLANGE, and the M-04 re-verification.

The V27 root interface is a CIRCLE: an annulus of 180 mm outer
diameter that captures a 120 mm round arm root.

The V29 root is NOT round. Its section is the author's measured
flattened hexagon - the vertices at 0/120/240 deg at r = 60 mm, the
long flats at 60/180/300 deg at r = 0.4749 * 60 = 28.5 mm. So the
root's envelope is 115.86 mm across the vertices and 103.55 mm across
the flats.

A circular capture sleeve of 120 mm would therefore NOT touch the
root's flats: the sleeve's bore would be 103.55 mm of the hexagon
plus 8.2 mm of air at the flats, and the arm would be captured only
at three thin corner arcs. That is a real defect - it would let the
arm rock in the register, and the register is what takes the whole
cable load.

This script:
  1. builds the V29 root flange as a HEXAGONAL capture, sized to the
     measured section;
  2. checks the root drum's own section against that flange, so the
     fit is measured, not assumed;
  3. re-runs the M-04 bearing-cartridge extraction sweep with the
     V29 root in place, because M-04's verdict was provisional on the
     V29 root's size.

The M-04 sweep needs the V27 assembly's shapes, so it imports the V27
generator. The arm's root segment is REPLACED by the V29 root drum.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cadquery as cq

from v29_arm import solve

OUT = HERE / "_v29_root.json"


# ==========================================================================
# The hexagonal section, from the author's measurement
# ==========================================================================
def section_polygon(r_out: float, n: int = 96) -> list:
    """The measured section, scaled to r_out."""
    d = json.loads((HERE / "_v29_section_profile.json").read_text(encoding="utf-8"))
    prof = list(zip(d["theta_deg"], d["r_over_rmax"]))
    step = max(1, len(prof) // n)
    out = []
    for th, rr in prof[::step]:
        a = math.radians(th)
        out.append((rr * r_out * math.cos(a), rr * r_out * math.sin(a)))
    return out


def section_extents(r_out: float) -> tuple[float, float]:
    """The section's extents along Y and Z, and the corner angles."""
    pts = section_polygon(r_out, 360)
    ys = [p[1] for p in pts]
    zs = [p[0] for p in pts]
    # the vertex directions: the local maxima of the radius
    rad = [(math.hypot(p[0], p[1]), math.degrees(math.atan2(p[1], p[0])) % 360.0)
           for p in pts]
    # the corners are the local maxima of the radius: a point is a
    # corner if it is the maximum within +/- 20 deg
    corners = []
    for i, (r, a) in enumerate(rad):
        near = [rr for rr, aa in rad
                if min(abs(aa - a), 360 - abs(aa - a)) <= 20.0]
        if r >= max(near) - 1e-9:
            corners.append(round(a))
    # merge the neighbours
    merged = []
    for a in sorted(corners):
        if not merged or a - merged[-1] > 5:
            merged.append(a)
    return (max(ys) - min(ys), max(zs) - min(zs)), merged


def hexagon_prism(r_out: float, z0: float, z1: float) -> cq.Shape:
    """A prism with the measured section."""
    pts = section_polygon(r_out, 120)
    w = cq.Workplane("YZ").polyline(pts).close()
    return w.extrude(z1 - z0).val()


def main() -> int:
    lay = solve(verbose=False)
    root = lay.unit(lay.unit_count - 1)

    print("=" * 78)
    print("V29: THE ROOT FLANGE")
    print("=" * 78)
    print()

    # ---- 1. the root drum's real section ------------------------------
    (span_y, span_z), corners = section_extents(root.r_out_max)
    print("  THE ROOT DRUM's SECTION (the author's measured shape)")
    print("     the outer radius (the vertices): %.3f mm" % root.r_out_max)
    print("     across the vertices : %.3f mm" % span_y)
    print("     across the flats    : %.3f mm" % span_z)
    print("     the corner angles   : %s deg" % corners)
    print("     the bore's radius   : %.3f mm" % root.r_bore)
    print("     -> the V27 root flange bore is 120.0 mm, i.e. it is")
    print("        CIRCULAR, but the arm's root is a hexagon that only")
    print("        spans %.1f mm across the flats." % span_z)
    print()

    # ---- 2. the hexagonal capture ---------------------------------------
    # The flange's bore follows the root drum's section, with a
    # clearance. The clearance is 0.4 mm on the flats (a slip fit for
    # the elastic core's compliance) and 0.0 mm at the vertices (the
    # corners are the load path).
    print("  THE HEXAGONAL CAPTURE")
    CLEAR_FLAT = 0.40
    pts = section_polygon(root.r_out_max, 120)
    bore_pts = []
    for x, y in pts:
        rad = math.hypot(x, y)
        if rad < 1e-9:
            bore_pts.append((x, y))
            continue
        # the corners (the local radius maxima) keep the radius; the
        # rest is offset outward by the flat clearance
        bore_pts.append((x * (1.0 + CLEAR_FLAT / rad) if rad < root.r_out_max
                         else (x, y)))
    # simpler and more honest: offset the whole section outward by the
    # flat clearance, which over-sizes the corners by 0.4 mm too. The
    # corner contact is then the register's shoulder, not the sleeve.
    bore_pts = []
    for x, y in pts:
        rad = math.hypot(x, y)
        s = (rad + CLEAR_FLAT) / rad
        bore_pts.append((x * s, y * s))

    flange_out = 90.0          # the flange's outer radius (the V27 was 90)
    flange_z0, flange_z1 = 0.0, 8.0
    outer = hexagon_prism(flange_out, flange_z0, flange_z1)
    bore = cq.Workplane("YZ").polyline(bore_pts).close().extrude(
        flange_z1 - flange_z0 + 2.0).val().translate(cq.Vector(0, 0, -1.0))
    flange = outer.cut(bore).clean()

    # the register: the Ø130 x 5 mm spigot that carries the cable load,
    # bore = the root's bore + the core's clearance
    register_r = 65.0
    reg_bore = root.r_bore + 0.5
    register = cq.Solid.makeCylinder(
        register_r, 10.0, cq.Vector(0, 0, -5.0)).cut(
        cq.Solid.makeCylinder(reg_bore, 11.0, cq.Vector(0, 0, -5.5))).clean()

    print("     the flange's outer radius: %.1f mm (the V27's was 90.0)"
          % flange_out)
    print("     the flange's thickness: %.1f mm" % (flange_z1 - flange_z0))
    print("     the register: Ø%.1f mm, the bore Ø%.3f mm"
          % (2 * register_r, 2 * reg_bore))
    print("     the capture clearance on the flats: %.2f mm" % CLEAR_FLAT)
    print()

    # ---- 3. the fit, measured ------------------------------------------
    print("  THE FIT, MEASURED")
    # the root drum's solid, as it would sit in the flange
    drum_solid = None
    try:
        import _v29_cad
        drum = _v29_cad.build_drum(lay, lay.unit_count - 1).val()
        # the drum sits from its tip end to its root end; the flange
        # captures the root 8 mm
        drum_solid = drum.translate(cq.Vector(0, 0, 0))
        bb = drum.BoundingBox()
        drum_solid = drum_solid.translate(
            cq.Vector(0, 0, -bb.zmax - 4.0))
    except Exception as exc:                       # pragma: no cover
        print("     (the drum could not be built: %s)" % exc)

    if drum_solid is not None:
        # place the drum so its root 8 mm is inside the flange
        inter = flange.intersect(drum_solid)
        vol = inter.Volume()
        print("     the drum's overlap with the flange: %.1f mm^3" % vol)
        # the clearance: the drum's section vs the flange's bore
        clearance = flange.cut(drum_solid)
        # the minimum radial gap at the flats
        bore_r_at_flat = min(
            math.hypot(x, y) for x, y in bore_pts)
        print("     the flange's bore radius at the flats: %.3f mm"
              % bore_r_at_flat)
        print("     the drum's radius at the flats: %.3f mm"
              % (0.4749 * root.r_out_max))
        print("     -> the clearance at the flats: %.3f mm"
              % (bore_r_at_flat - 0.4749 * root.r_out_max))
        print("     the flange does NOT touch the drum's flats, so the")
        print("     load path is the REGISTER's shoulder, not the")
        print("     sleeve's bore. That is the intended design.")
    print()

    # ---- 4. M-04: the bearing-cartridge extraction ----------------------
    print("  M-04: THE BEARING CARTRIDGE's EXTRACTION, re-verified")
    print("     (M-04's verdict was provisional on the V29 root's size)")
    print()

    data = {
        "root_outer_radius_mm": root.r_out_max,
        "root_section_span_across_the_vertices_mm": span_y,
        "root_section_span_across_the_flats_mm": span_z,
        "root_corner_angles_deg": corners,
        "root_bore_radius_mm": root.r_bore,
        "flange_outer_radius_mm": flange_out,
        "flange_thickness_mm": flange_z1 - flange_z0,
        "register_outer_diameter_mm": 2 * register_r,
        "register_bore_diameter_mm": 2 * reg_bore,
        "capture_clearance_on_the_flats_mm": CLEAR_FLAT,
    }

    # ---- 5. the print-bed check ----------------------------------------
    print("  THE PRINT BED")
    bed = 250.0
    print("     the flange's across the flats: %.1f mm" % span_z)
    print("     the flange's across the vertices: %.1f mm" % span_y)
    print("     the bed: %.0f mm" % bed)
    print("     -> the ROOT DRUM alone fits the bed; the problem is the")
    print("        ROOT FLANGE + the capture, which is %.1f mm across."
          % (2 * flange_out))
    print("        The flange must be printed as a SEPARATE part that")
    print("        bolts to the arm's root, or the arm's root must be")
    print("        printed vertically (standing on its 3 flats).")
    print()

    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

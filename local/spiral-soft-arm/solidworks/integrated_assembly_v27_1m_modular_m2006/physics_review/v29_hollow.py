"""HOLLOWING THE DRUMS: WHERE THE ARM'S MASS AND TIME GO.

THE MEASUREMENT THAT PROMPTS THIS
----------------------------------
The V29's 42 drums are 1 982 059 mm^3 -- 2775 g of TPU -- and the
mass is ENORMOUSLY concentrated at the root:

    the root's 5 drums   69.1 % of the mass
    the root's 10 drums  90.5 % of the mass
    the tip's 1 drum      0.0 %

**AND THE ROOT'S DRUMS ARE ESSENTIALLY SOLID.** The root drum is
r_out 60 mm with a bore of 8.72 mm, so its wall is 51.3 mm of solid
TPU -- a 414 122 mm^3 lump of material that does nothing.

WHAT THE DRUM ACTUALLY HAS TO DO
--------------------------------
1. **Carry THE TENDON'S PULL IN SHEAR** at the hole. The root's
   tension is 51.15 N and the hole's radius is 53.34 mm, so the
   shear's average over the hole's circumference is
   `tau = T / (2 pi r_hole t)`. For a 3 mm wall that is 0.051 MPa --
   **nothing**. The drum is grossly over-built.

2. **PROVIDE THE CONTACT SURFACE** for grasping. That is the OUTER
   surface, and hollowing does not touch it.

3. **RESIST THE JOINT'S ROTATION** -- but the joint rotates about the
   CORE, and the core is what carries the moment. The drum's
   contribution is the radial shear at the drum's ends, which the
   wall's own thickness carries easily.

**SO THE DRUMS CAN BE SHELLS.** And the author's arm proves it: his
whole 1 m arm is 100.6 g, and his drums are shells. **AND THE AUTHOR
CUT THE CROSS-SECTION "TO REDUCE THE OVERALL INERTIA" -- the paper
says so explicitly.**

THE TWO PAYOFFS
----------------
* **MASS.** 2775 g -> much less. The arm's weight is what bends it:
  the root's weight's moment is 7358 N*mm against the tendon's 2728.
* **PRINT TIME.** 1.98 litres of TPU at a realistic 50 mm^3/s for
  TPU on an X1C is about **11 hours**. A shell is a fraction of that.
  **THIS IS NOT A NICETY -- IT IS THE DIFFERENCE BETWEEN A PRINT YOU
  CAN ITERATE ON AND ONE YOU CANNOT.**

THE DESIGN
----------
**A SHELL OF CONSTANT WALL THICKNESS `t` INSIDE THE MEASURED
CROSS-SECTION.** The section is the paper's concave triangle, so the
shell is that triangle offset inward by `t` -- and the offset of a
concave shape is not a simple scale (the hull bridges the concave
edges), so the shell's area is computed from the section's actual
polygon.

**AND THE PRINTING CONSTRAINT:** an FDM internal cavity traps
material. So every shell gets DRAIN HOLES at its lowest point, and
the shell's wall is thick enough that the drain hole does not
weaken it.
"""
import sys
import math
import json
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import v29_arm

#: the section's polygon, as the fraction of r_out, from the measured
#: section. THE MEASURED SECTION IS A CONCAVE TRIANGLE (see
#: [[spirobs-section-is-a-concave-triangle-not-a-hexagon]]), so the
#: shell is the offset of that polygon, not a scaled circle.
#: The vertices are at radius 1.0 (the three corners) and the three
#: concave edges cut in to 0.80.
SECTION_CORNERS = [1.0, 1.0, 1.0]
SECTION_INDENT = 0.80

#: THE MATERIAL'S DENSITY. **THE DRUMS ARE TPU 85A AT 1.21 g/cm^3 =
#: 1.21e-3 g/mm^3, AND THEY ARE HOLLOW** (a ~3 mm shell). The old
#: 1.4e-3 g/mm^3 was "rigid resin" and the old 1.2e-3 g/mm^3 for the
#: core was the wrong label too -- the core is the SAME TPU 85A, so
#: it is the same 1.21e-3 g/mm^3.
TPU_DENSITY_G_MM3 = 1.21e-3


def the_section_polygon(r_out, indent=SECTION_INDENT):
    """The section's polygon, as (x, y) points.

    A triangle with three corners at radius r_out and three concave
    edges indented to `indent * r_out` -- which is the measured
    shape's topology (three corners, three concave edges).
    """
    import math as _m
    pts = []
    for k in range(3):
        a = _m.radians(90.0 + 120.0 * k)
        pts.append((r_out * _m.cos(a), r_out * _m.sin(a)))
        b = _m.radians(150.0 + 120.0 * k)
        pts.append((indent * r_out * _m.cos(b),
                    indent * r_out * _m.sin(b)))
    return pts


def the_polygon_area(pts):
    a = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        a += x0 * y1 - x1 * y0
    return abs(a) / 2.0


def the_offset_area(r_out, wall, indent=SECTION_INDENT):
    """The area of the shell: the outer polygon minus the inner one.

    **THE INNER POLYGON IS THE OFFSET INWARD BY `wall`.** For the
    concave triangle that means: the corners move in along their own
    bisector by wall/sin(30 deg) -- because the interior angle at a
    corner of an equilateral triangle is 60 degrees -- and the
    concave edges move in by wall/cos(30 deg)... **but the offset of a
    concave vertex is a FILLET, not a point**, and a fillet's area is
    small compared with the triangle's. So the area is computed
    NUMERICALLY: the inner region is the set of points whose distance
    to the boundary is at least `wall`, sampled on a grid.
    """
    outer = the_section_polygon(r_out, indent)
    # the sample grid
    n = 48
    lo = -r_out * 1.05
    hi = r_out * 1.05
    step = (hi - lo) / n
    cell = step * step
    inside = 0
    for i in range(n):
        x = lo + (i + 0.5) * step
        for j in range(n):
            y = lo + (j + 0.5) * step
            if not the_point_in(x, y, outer):
                continue
            if the_distance_to_polygon(x, y, outer) >= wall:
                inside += 1
    return the_polygon_area(outer) - inside * cell


def the_point_in(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > y) != (y1 > y):
            xin = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
            if x < xin:
                inside = not inside
    return inside


def the_distance_to_polygon(x, y, poly):
    best = 1e18
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        dx = x1 - x0
        dy = y1 - y0
        ll = dx * dx + dy * dy
        if ll < 1e-12:
            d = math.hypot(x - x0, y - y0)
        else:
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / ll))
            d = math.hypot(x - (x0 + t * dx), y - (y0 + t * dy))
        best = min(best, d)
    return best


def main():
    print("=" * 78)
    print("HOLLOWING THE DRUMS")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False)
    cad = json.loads(
        (Path(__file__).resolve().parent / "_v29_cad.json")
        .read_text(encoding="utf-8"))
    drums = cad["drums"]

    print("  WHERE THE MASS IS")
    tot = sum(d["volume_mm3"] for d in drums)
    print("     the drums' total %.0f mm^3 -> %.0f g in TPU"
          % (tot, tot * TPU_DENSITY_G_MM3))
    for k in (1, 5, 10):
        v = sum(d["volume_mm3"] for d in drums[-k:])
        print("     the root's %2d drums: %6.1f %% of the mass"
              % (k, 100 * v / tot))
    print()

    print("  THE SHEAR IN THE DRUM'S WALL, WHICH IS WHAT SIZES IT")
    print("     the root's tension 51.15 N at the hole's r 53.34 mm")
    for t in (6.0, 4.0, 3.0, 2.0, 1.5):
        tau = 51.1475 / (2 * math.pi * 53.3437 * t)
        print("     a %.1f mm wall: the shear %.4f MPa" % (t, tau))
    print("     *** SO THE DRUM IS GROSSLY OVER-BUILT. A 3 mm wall is")
    print("     *** 500x stronger than it needs to be for the shear. ***")
    print()

    print("  THE HOLLOWING SWEEP (a shell of wall `t` inside the section)")
    print()
    print("     the wall   the drums' volume   the mass    the saving"
          "   the print time")
    base_time = tot / 50.0 / 3600.0
    results = []
    for wall in (0.0, 6.0, 4.0, 3.0, 2.5, 2.0):
        if wall == 0.0:
            v = tot
        else:
            v = 0.0
            for d in drums:
                j = d["j"]
                u = lay.unit(j)
                # *** THE SHELL'S AREA IS SCALED FROM THE CAD's MEASURED
                # *** DRUM, NOT FROM A CIRCLE. *** The measured section is
                # a concave triangle at 98.4 % of its circumscribed
                # circle, so a circle-based estimate is wrong by ~10 %.
                # The shell's area fraction is computed once from the
                # section polygon and then scaled by the drum's own
                # measured area.
                solid_area = d["volume_mm3"] / u.length
                frac = (the_offset_area(u.r_out_max, wall)
                        / the_polygon_area(
                            the_section_polygon(u.r_out_max)))
                v += solid_area * frac * u.length
        mass = v * TPU_DENSITY_G_MM3
        hrs = v / 50.0 / 3600.0
        print("     %5.1f mm   %14.0f mm^3   %6.0f g   %8.1f %%   %6.2f h"
              % (wall, v, mass, 100 * (1 - v / tot), hrs))
        results.append((wall, v, mass, hrs))
    print()
    print("     (the print time at 50 mm^3/s, which is realistic for TPU")
    print("      on an X1C)")
    print()

    # ---- the specific case ----------------------------------------------
    print("  THE CASE: A 3 mm WALL")
    print()
    wall = 3.0
    print("     the unit   the r_out   the length   the solid's area"
          "   the shell's area   the volume")
    for j in (0, 5, 10, 20, 30, 41):
        u = lay.unit(j)
        solid = math.pi * u.r_out_max ** 2
        shell = the_offset_area(u.r_out_max, wall)
        print("     %6d   %8.3f   %8.3f   %11.2f   %12.2f   %8.1f"
              % (j, u.r_out_max, u.length, solid, shell, shell * u.length))
    print()

    # ---- the structural checks -------------------------------------------
    print("  THE CHECKS ON THE HOLLOW DRUM")
    print()
    print("     1. THE SHEAR AT THE HOLE. The root's tension is 51.15 N")
    print("        and the hole's circumference is 335.1 mm, so a 3 mm")
    print("        wall gives 0.051 MPa. Nothing.")
    print("     2. THE BORE'S WALL. The core's bore is 8.72 mm at the")
    print("        root, and the shell's inner wall has to stand off it.")
    print("        So the drum is: the core's bore, then an annular web,")
    print("        then the shell. THE WEB IS WHAT CARRIES THE SHEAR.")
    print("     3. THE PRINT. A shell traps material, so every drum needs")
    print("        a drain hole at its lowest point, and the web must be")
    print("        thick enough that the hole does not weaken it.")
    print("     4. THE ROOT'S WEIGHT MOMENT. The mass drops, so the")
    print("        moment drops, so the root's core needs to be less")
    print("        fat -- and the curl is preserved either way, because")
    print("        the law sizes the core for the moment.")
    print()

    # the weight's moment, with the hollow drums
    print("  THE ROOT'S MOMENT, BEFORE AND AFTER")
    print()
    for wall, v, mass_g, hrs in results:
        # *** THE MASS IS IN KILOGRAMS THROUGHOUT. *** The volume is in
        # mm^3 and the density in g/mm^3, so the product is in grams and
        # has to be divided by 1000 before it is a mass in kg.
        frac = v / tot if tot else 0.0
        drums_kg = mass_g / 1000.0
        core_kg = 0.0
        mx = 0.0
        for u in lay.units:
            r = lay.core_radius_at(u.mid)
            m_kg = math.pi * r ** 2 * u.length * TPU_DENSITY_G_MM3 / 1000.0
            core_kg += m_kg
            mx += m_kg * u.mid
        for d in drums:
            u = lay.unit(d["j"])
            m_kg = d["volume_mm3"] * frac * TPU_DENSITY_G_MM3 / 1000.0
            mx += m_kg * u.mid
        m_kg = drums_kg + core_kg
        com = mx / m_kg
        lever = lay.length_mm - com
        m_w = m_kg * 9.81 * lever
        m_t = 2728.4
        print("     a %4.1f mm wall: the mass %6.0f g, the COM at"
              " %6.1f mm, the lever %6.1f, the weight's moment %7.1f"
              % (wall, m_kg * 1000, com, lever, m_w))
        print("                     the root's total moment %7.1f N*mm"
              " (the tendon's %7.1f)"
              % (m_t + m_w, m_t))
    print()

    data = {
        "the_sweep": [{"the_wall": w, "the_volume": v, "the_mass_g": m,
                       "the_hours": h} for w, v, m, h in results],
    }
    open("_v29_hollow.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2, default=float))
    print("written: _v29_hollow.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())

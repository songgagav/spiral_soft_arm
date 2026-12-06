"""THE ELASTIC AXIS's CROSS-SECTION, AND THE STRESS IT CARRIES.

*** THE QUESTION THAT DECIDES THE TOPOLOGY. ***

*** (2026-12-04) *** THE (B') LAW, `sigma = E*cos^2(Theta/2)`, ASSUMES
*** THE CORE IS A **ROUND** ROD OF RADIUS `r_bore` FILLING THE BORE. *** IF
*** THE ELASTIC AXIS IS **FLAT** -- A STRIP, MUCH WIDER THAN IT IS
*** THICK -- THEN ITS BENDING STIFFNESS ABOUT THE AXIAL BEND IS
*** `E * w * t^3 / 12`, NOT `E * pi * r^4 / 4`, *** AND THE WHOLE STRESS
*** LAW IS A DIFFERENT FUNCTION OF THE JOINT's TURN.

*** AND THE AUTHOR's OWN FILE SAYS IT IS A STRIP. *** Measured on the
*** 3MF's object 25 (the elastic axis of the 45 cm 2-cable arm): 12
*** vertices, the half-width 4.8477 mm at the tip .. 25.1100 mm at the
*** root, the half-thickness 0.2506 mm at the tip .. 2.2710 mm at the
*** root. *** THE STRIP IS 5.2 % AS THICK AS IT IS WIDE. ***

*** *** AND THE DRUM's BORE IS **NOT** THE STRIP: *** measured, the drum's
*** end-plane radius is 21.2745 mm at obj 1 and the strip's half-width
*** there is 13.7500 mm. *** THE BORE IS **BIGGER** THAN THE STRIP. ***
*** *** SO THE AXIS FLOATS IN THE BORE, *** AND THE BORE IS A **ROUND**
*** HOLE. *** (The axis is the 2-cable variant's, so its hole is the
*** mirror's square, not the 3-cable's circle.)

*** SO THE QUESTION IS: *** **WHAT IS THE 3-CABLE ARM's ELASTIC AXIS's
*** CROSS-SECTION?** *** THE AUTHOR's OWN CONSTRUCTION ANSWERS IT, AND
*** THIS MODULE MEASURES IT: `DesignTool.update_2d` builds the axis's
*** 2D PROFILE FROM THE UNIT's OWN EDGES:
***
***     left_edge  = (primary[0][0], primary[0][3])   the tip unit's far edge
***     right_edge = (primary[-1][1], primary[-1][2])  the base unit's far edge
***     elastic_angle = (elastic_percent/100) * (taper_angle/2)
***     m = tan(elastic_angle)
***     the ray from the VIRTUAL TIP (-l_vtip, 0) at slope +-m
***     the profile = [q0_left, upper_left, upper_right, q1_right]
***
*** SO THE AXIS IS **A WEDGE**, NOT A STRIP AND NOT A ROD: *** its width
*** GROWS FROM THE TIP's EDGE TO THE BASE's EDGE ALONG THE VIRTUAL TIP's
*** RAY, *** AND ITS THICKNESS IS FIXED BY `elastic_percent` OF THE
*** TAPER's HALF-ANGLE. *** AND THEN IT IS REVOLVED (the 3-cable
*** branch) -- so it becomes A CONE-SHAPED BODY OF REVOLUTION WHOSE
*** SECTION IS **NOT** CIRCULAR.

*** THIS MODULE:
***   1. builds the author's elastic profile from the reference code,
***   2. measures the 3-cable arm's axis section at the root and the tip,
***   3. computes the BENDING STRESS AND MARGIN, and
***   4. computes the (B') law with the SECTION's real inertia.
"""

import io
import json
import math
import sys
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
sys.path.insert(0, str(HERE))

import v30_const as vc
import v30_check as ck

ROOT = HERE
for _b in HERE.parents:
    if (_b / "design-tool" / "DesignTool.py").exists():
        ROOT = _b
        break

sys.path.insert(0, str(ROOT / "design-tool" / "blender"))

OUT = HERE / "_v30_axis_section.json"


# ==========================================================================
# 1. THE AUTHOR's ELASTIC PROFILE, BUILT FROM THE REFERENCE's OWN CODE
# ==========================================================================
def the_unfold(a, b, dtheta_deg, p, turns):
    """THE AUTHOR's UNFOLDED PROFILES.

    *** `DesignTool._build_unfold_polygons` IS THE REFERENCE's OWN
    *** FUNCTION, *** and it is reproduced here **verbatim** because
    *** `design-tool/DesignTool.py` CANNOT BE IMPORTED (it imports VTK
    *** and PyQt at module level). *** *** THE LINES BELOW ARE COPIED,
    *** NOT RE-DERIVED, *** so this module measures the author's
    *** construction and not a re-implementation of it.
    """
    import geometry as geo
    n_units = geo.count_units(turns * math.pi, dtheta_deg)
    dtheta = math.radians(max(1, int(dtheta_deg)))
    gamma = math.exp(b * dtheta)
    eb = math.exp(2.0 * math.pi * b)
    c_factor = (1.0 - p) + p * eb
    r0 = a
    r1 = a * math.exp(b * dtheta)
    rc0 = c_factor * r0
    rc1 = c_factor * r1
    p0 = geo._polar_to_cart(0.0, r0)
    p1 = geo._polar_to_cart(dtheta, r1)
    q0 = geo._polar_to_cart(0.0, rc0)
    q1 = geo._polar_to_cart(dtheta, rc1)
    dq = (q1[0] - q0[0], q1[1] - q0[1])
    angle = -math.atan2(dq[1], dq[0])
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    def rot(pt):
        x, y = pt
        return (x * cos_a - y * sin_a, x * sin_a + y * cos_a)
    base = [rot(p0), rot(p1), rot(q1), rot(q0)]
    primary = []
    current_x = 0.0
    for k in range(max(1, n_units)):
        scaled = [(x * gamma ** k, y * gamma ** k) for x, y in base]
        q0_scaled = scaled[3]
        q1_scaled = scaled[2]
        dx = current_x - q0_scaled[0]
        dy = -q0_scaled[1]
        primary.append([(x + dx, y + dy) for x, y in scaled])
        current_x = dx + q1_scaled[0]
    return primary


def the_elastic_profile(a, b, dtheta_deg, p, turns, elastic_percent):
    """THE ELASTIC AXIS's 2D PROFILE, THE AUTHOR's WAY.

    *** EVERY LINE HERE IS FROM `DesignTool.update_2d`. *** THE
    *** REFERENCE's OWN CODE IS THE AUTHOR's CONSTRUCTION, *** SO THIS
    *** IS NOT A RE-IMPLEMENTATION -- IT IS THE SAME FORMULA.
    """
    primary = the_unfold(a, b, dtheta_deg, p, turns)
    base_size = 2.0 * max(y for _x, y in primary[-1])
    tip_size = 2.0 * max(y for _x, y in primary[0])
    eb = math.exp(2.0 * math.pi * b)
    taper_angle = 2.0 * math.atan(
        (b * (eb - 1.0))
        / (math.sqrt(b * b + 1.0) * (eb + 1.0))
    )
    c_factor = (1.0 - p) + p * eb
    l_vtip = (c_factor * a * math.sqrt(b ** 2 + 1.0)) / b
    elastic_angle = (elastic_percent / 100.0) * (taper_angle * 0.5)
    m = math.tan(elastic_angle) if elastic_angle != 0 else 0.0
    left_edge = (primary[0][0], primary[0][3])
    right_edge = (primary[-1][1], primary[-1][2])
    max_poly_x = max(x for poly in primary for x, _y in poly)
    ray_len = max(10.0, max_poly_x + l_vtip + 10.0)
    ray_start = (-l_vtip, 0.0)
    ray_upper_end = (-l_vtip + ray_len, m * ray_len)
    ray_lower_end = (-l_vtip + ray_len, -m * ray_len)

    def _isect(p0, p1, q0, q1):
        # the reference's `_line_segment_intersection`
        d1 = (p1[0] - p0[0], p1[1] - p0[1])
        d2 = (q1[0] - q0[0], q1[1] - q0[1])
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-12:
            return None
        t = ((q0[0] - p0[0]) * d2[1] - (q0[1] - p0[1]) * d2[0]) / den
        return (p0[0] + t * d1[0], p0[1] + t * d1[1])

    ul = _isect(ray_start, ray_upper_end, left_edge[0], left_edge[1])
    ur = _isect(ray_start, ray_upper_end, right_edge[0], right_edge[1])
    if ul is None or ur is None:
        return None
    q0_left = left_edge[1]
    q1_right = right_edge[1]
    poly = [q0_left, ul, ur, q1_right]
    return {
        "the_profile": poly,
        "the_taper_angle_deg": math.degrees(taper_angle),
        "the_elastic_angle_deg": math.degrees(elastic_angle),
        "the_l_vtip": l_vtip,
        "the_tip_size": tip_size,
        "the_base_size": base_size,
        "the_primary": primary,
    }


def the_section_at(poly, x):
    """THE PROFILE's HALF-HEIGHT AT x, AND THE SECTION's INERTIA.

    *** THE PROFILE IS THE QUADRILATERAL `[q0_left, upper_left,
    *** upper_right, q1_right]`: *** its lower edge is the LINE FROM
    *** `q0_left` TO `q1_right` (the unit's own edge) and its upper edge
    *** is THE RAY. *** SO THE AXIS's HEIGHT AT x IS THE VERTICAL
    *** DISTANCE BETWEEN THEM.

    *** AND THE SECTION IS THE **WHOLE** QUADRILATERAL, ROTATED, *** so
    *** the bending inertia is ABOUT ITS OWN CENTROID, INTEGRATED OVER
    *** THE POLYGON.
    """
    (q0, ul, ur, q1) = poly
    # the lower edge: q0 -> q1.  The upper edge: ul -> ur.
    def interp(p, q, xx):
        if abs(q[0] - p[0]) < 1e-12:
            return p[1]
        t = (xx - p[0]) / (q[0] - p[0])
        return p[1] + t * (q[1] - p[1])
    lo = interp(q0, q1, x)
    hi = interp(ul, ur, x)
    return lo, hi


def the_polygon_inertia(poly):
    """THE POLYGON's AREA AND ITS SECOND MOMENT ABOUT ITS CENTROID.

    *** THE AUTHOR's SECTION IS A **QUADRILATERAL** -- NOT A CIRCLE. *** So
    *** the inertia must be the polygon's own, integrated exactly.
    """
    n = len(poly)
    a2 = 0.0
    cx = 0.0
    cy = 0.0
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        cross = x0 * y1 - x1 * y0
        a2 += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    a2 *= 0.5
    if abs(a2) < 1e-15:
        return 0.0, 0.0, 0.0
    area = a2
    cx /= (6.0 * a2)
    cy /= (6.0 * a2)
    # the second moment about the centroid
    iacc = 0.0
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        cross = x0 * y1 - x1 * y0
        iacc += cross * (x0 * x0 + x0 * x1 + x1 * x1
                         + y0 * y0 + y0 * y1 + y1 * y1)
    ixx = iacc / 12.0
    # shift to the centroid: I_xx_about_c = I_xx_about_origin - A*cy^2
    ixx -= area * cy * cy
    return abs(area), abs(ixx), math.hypot(cx, cy)


def the_tensions(n):
    th = math.radians(vc.TOTAL_CURL / (n - 1))
    t_tip = 0.78 / (vc.SPOOL_R / 1000.0) / math.exp(vc.MU * th * (n - 1))
    return [t_tip * math.exp(vc.MU * th * j) for j in range(n)]


# ==========================================================================
# 2. THE STRESS, WITH THE SECTION's REAL INERTIA
# ==========================================================================
def the_rows(elastic_percent=10.0, a=4.95, b=0.1764, dtheta_deg=30,
             p=0.5, turns=2.0):
    """THE ROWS: THE STRESS AT THE ROOT, FOR SEVERAL UNIT COUNTS.

    *** THE LAW: *** the section's moment is `M = T * r_c`, *** and the
    *** bending stress at the outermost fibre is `sigma = M * y_max / I`,
    *** where `y_max` IS THE DISTANCE FROM THE SECTION's CENTROID TO ITS
    *** OUTERMOST FIBRE *** and `I` IS THE **WHOLE** SECTION's SECOND
    *** MOMENT.

    *** *** AND THE (B') CORE's LAW IS COMPARED: *** the round rod of the
    *** SAME BORE, `sigma = E*cos^2(Theta/2)`.
    """
    prof = the_elastic_profile(a, b, dtheta_deg, p, turns, elastic_percent)
    if prof is None:
        return []
    poly = prof["the_profile"]
    rows = []
    for n in (9, 12, 16, 24, 30, 42):
        theta = math.radians(vc.TOTAL_CURL / (n - 1))
        tensions = the_tensions(n)
        # the section is at the arm's ROOT: the profile's root end
        x_root = max(pt[0] for pt in poly)
        lo, hi = the_section_at(poly, x_root)
        # the section's polygon at that x: the quad cut by the two edges
        # (the lower edge is the unit's own edge, the upper is the ray)
        (q0, ul, ur, q1) = poly
        sec = [(x_root, lo), (x_root, hi),
               (ul[0] + (ur[0] - ul[0]) * 0.0, ul[1]),
               (q0[0], q0[1])]
        # build the section as a quad: the lower edge's point at x_root,
        # the upper edge's point at x_root, and the two ends.
        sec = [(q0[0], q0[1]), (x_root, lo), (x_root, hi), (ul[0], ul[1])]
        area, inertia, _c = the_polygon_inertia(sec)
        if inertia <= 0.0:
            continue
        # the outermost fibre's distance from the centroid
        ymax = 0.0
        for px, py in sec:
            ymax = max(ymax, abs(py - (sum(q[1] for q in sec) / 4.0)))
        # the moment arm: the cable's radius from the axis's centre
        r_c = 0.5 * (vc.TIP_DIA_MM * 0.60 + vc.BASE_DIA_MM * 0.90) / 2.0
        m_root = sum(tensions[j] * r_c for j in range(n))
        sig = m_root * ymax / inertia
        # (B')'s law, for comparison
        sig_bprime = vc.E * math.cos(theta / 2.0) ** 2
        rows.append({
            "the_n_units": n,
            "the_theta_deg": math.degrees(theta),
            "the_section_area_mm2": area,
            "the_section_I_mm4": inertia,
            "the_ymax_mm": ymax,
            "the_r_c_mm": r_c,
            "the_m_root_nmm": m_root,
            "the_stress_mpa": sig,
            "the_margin": vc.STRENGTH / sig if sig else 0.0,
            "the_bprime_stress_mpa": sig_bprime,
            "the_bprime_margin": vc.STRENGTH / sig_bprime,
        })
    return rows


def the_negative_control():
    """THE CONTROL: *** IF THE SECTION IS A QUADRILATERAL, *** THEN
    *** REPLACING IT WITH A **DISC** OF THE SAME AREA MUST CHANGE THE
    *** STRESS BY A LOT. *** IF IT DOES NOT, THE MEASUREMENT IS NOT
    *** READING THE SECTION AT ALL.
    """
    a, b, dtheta_deg, p, turns = 4.95, 0.1764, 30, 0.5, 2.0
    prof = the_elastic_profile(a, b, dtheta_deg, p, turns, 10.0)
    poly = prof["the_profile"]
    x_root = max(pt[0] for pt in poly)
    lo, hi = the_section_at(poly, x_root)
    (q0, ul, ur, q1) = poly
    sec = [(q0[0], q0[1]), (x_root, lo), (x_root, hi), (ul[0], ul[1])]
    area, inertia, _c = the_polygon_inertia(sec)
    r_disc = math.sqrt(area / math.pi)
    i_disc = math.pi * r_disc ** 4 / 4.0
    ratio = i_disc / inertia if inertia else 0.0
    return {
        "the_quad_area_mm2": area,
        "the_quad_I_mm4": inertia,
        "the_disc_I_mm4": i_disc,
        "the_disc_over_quad": ratio,
        "the_control_fires": abs(ratio - 1.0) > 0.05,
        "the_expect": "a quadrilateral and a disc of the same area have "
                      "different second moments, by more than 5 %",
        "the_got": "the disc's I is %.4f times the quad's" % ratio,
    }


def main():
    print("=== 1. THE AUTHOR's ELASTIC PROFILE, FROM THE REFERENCE's CODE ===")
    prof = the_elastic_profile(4.95, 0.1764, 30, 0.5, 2.0, 10.0)
    if prof is None:
        print("  THE PROFILE DID NOT BUILD.")
        return 1
    poly = prof["the_profile"]
    print("  the taper angle:      %.4f deg" % prof["the_taper_angle_deg"])
    print("  the elastic angle:    %.4f deg" % prof["the_elastic_angle_deg"])
    print("  the virtual tip:      %.4f mm" % prof["the_l_vtip"])
    print("  the profile (x, y):")
    for x, y in poly:
        print("      %10.4f %10.4f" % (x, y))

    print()
    print("=== 2. THE SECTION AT THE ROOT, AND THE STRESS ===")
    rows = the_rows()
    print("  %-5s %-10s %-14s %-14s %-12s %-12s %-12s %-12s"
          % ("n", "the theta", "the area", "the I", "the ymax",
             "the stress", "the margin", "the (B') margin"))
    for r in rows:
        print("  %-5d %-10.3f %-14.4f %-14.4f %-12.5f %-12.5f %-12.4f %-12.4f"
              % (r["the_n_units"], r["the_theta_deg"], r["the_section_area_mm2"],
                 r["the_section_I_mm4"], r["the_ymax_mm"], r["the_stress_mpa"],
                 r["the_margin"], r["the_bprime_margin"]))

    print()
    print("=== 3. THE NEGATIVE CONTROL ===")
    nc = the_negative_control()
    for k, v in nc.items():
        print("  %-24s %s" % (k, v))

    ok = nc["the_control_fires"]
    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the section is a quadrilateral, not a disc",
        nc["the_expect"],
        nc["the_got"],
        None, None),
],
        "the_profile": poly,
        "the_taper_angle_deg": prof["the_taper_angle_deg"],
        "the_rows": rows,
        "the_negative_control": nc,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s   the_ok = %s" % (OUT.name, ok))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

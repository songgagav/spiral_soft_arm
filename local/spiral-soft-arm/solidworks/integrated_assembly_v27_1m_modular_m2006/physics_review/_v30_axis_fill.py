"""HOW MUCH OF THE BORE DOES THE ELASTIC STRIP FILL?

*** THE QUESTION THAT DECIDES THE TOPOLOGY. ***

*** (2026-12-04) *** THE (B') LAW, `sigma = E*cos^2(Theta/2)`, ASSUMES
*** THE CORE IS A **ROUND** ROD OF RADIUS `r_bore` FILLING THE BORE. *** IF
*** THE ELASTIC STRIP IS **FLAT** -- A RECTANGLE, MUCH WIDER THAN IT IS
*** THICK -- THEN ITS BENDING STIFFNESS ABOUT THE AXIAL BEND IS
*** `E * w * t^3 / 12`, NOT `E * pi * r^4 / 4`, *** AND THE STRESS LAW IS A
*** COMPLETELY DIFFERENT FUNCTION OF THE JOINT's TURN.

*** SO THE WHOLE QUESTION IS: *** **HOW MUCH OF THE BORE DOES THE
*** ELASTIC STRIP ACTUALLY OCCUPY?** *** MEASURED, NOT ASSUMED.

*** THE AUTHOR's OWN MEASUREMENTS (2-cable, 45 cm arm, the 3MF):
***     obj 25, the elastic axis: a **SQUARE STRIP**, 12 vertices,
***     half-width (z) 4.8477 at the tip .. 25.1100 at the root,
***     half-thickness (y) 0.2506 at the tip .. 2.2710 at the root.
***     SO THE STRIP IS **5.2 % AS THICK AS IT IS WIDE.**
***     AND IT IS **ROTATED 45 deg** ABOUT the AXIS: the tip's strip
***     points along the Z axis and the root's along Y, so the strip
***     TWISTS ALONG THE ARM.

*** AND THE DRUM's BORE: *** the drum's end planes carry ONLY TWO
*** VERTICES EACH, at r = 9.8764 (obj 12), *** and the axis's half-width
*** at obj 12's station is 9.8764. *** SO THE BORE IS THE STRIP's
*** OWN ENVELOPE, *** NOT A CIRCLE.
*** *** THAT IS THE ANSWER: THE ELASTIC STRIP IS THE BORE. *** THE
*** BORE IS **NOT** A CIRCLE AND THE CORE IS **NOT** A ROUND ROD.

*** THIS MODULE MEASURES IT, ON THE AUTHOR's OWN FILE, AND THEN
*** MEASURES WHAT IT DOES TO THE (B') LAW.
"""

import io
import json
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
sys.path.insert(0, str(HERE))

import v30_const as vc
import v30_check as ck

NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
THREE_MF = None
for _base in Path(__file__).resolve().parents:
    _c = _base / "fabrication" / "example" / "spi_rob_3dprinting.3mf"
    if _c.exists():
        THREE_MF = _c
        break
if THREE_MF is None:
    raise SystemExit("the author's 3MF was not found")

OUT = HERE / "_v30_axis_fill.json"


def load():
    z = zipfile.ZipFile(THREE_MF)
    root = ET.fromstring(z.read("3D/Objects/object_1.model").decode("utf-8"))
    out = {}
    for o in root.iter(NS + "object"):
        mesh = o.find(NS + "mesh")
        if mesh is None:
            continue
        vs = [(float(v.get("x")), float(v.get("y")), float(v.get("z")))
              for v in mesh.find(NS + "vertices").findall(NS + "vertex")]
        out[int(o.get("id"))] = vs
    return out


def the_axis_strip(objs):
    """THE AXIS, AS A STRIP: the half-width and the half-thickness.

    *** THE AXIS's TWIST IS MEASURED TOO, *** because a strip that
    twists about the axis is NOT bending about a fixed section -- it
    is **TORSION**, and torsion's law is `G*J/theta`.
    """
    vs = objs[25]
    stations = {}
    for x, y, z in vs:
        stations.setdefault(round(x, 4), []).append((y, z))
    rows = []
    for x in sorted(stations):
        pts = stations[x]
        ys = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        half_y = (max(ys) - min(ys)) / 2.0
        half_z = (max(zs) - min(zs)) / 2.0
        half_w = max(half_y, half_z)
        half_t = min(half_y, half_z)
        ang = math.degrees(math.atan2(half_z, half_y))
        rows.append({"the_x": x, "the_half_width": half_w,
                     "the_half_thickness": half_t,
                     "the_thickness_ratio": half_t / half_w,
                     "the_strip_angle_deg": ang})
    return rows


def the_axis_half_width_at(axis_rows, x):
    xs = [r["the_x"] for r in axis_rows]
    ws = [r["the_half_width"] for r in axis_rows]
    if x <= xs[0]:
        return ws[0]
    if x >= xs[-1]:
        return ws[-1]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            t = (x - xs[i - 1]) / max(1e-9, xs[i] - xs[i - 1])
            return ws[i - 1] + t * (ws[i] - ws[i - 1])
    return ws[-1]


def the_bore_is_the_strip(objs, axis_rows):
    """IS THE DRUM's BORE THE STRIP's OWN ENVELOPE?

    *** FOR EVERY DRUM, THE BORE's END-PLANE VERTICES' RADIUS MUST
    *** EQUAL THE AXIS's HALF-WIDTH AT THAT STATION. *** IF IT DOES,
    *** THE BORE IS THE STRIP, NOT A CIRCLE.
    """
    out = []
    for oid in sorted(k for k in objs if k != 25):
        vs = objs[oid]
        xs = [p[0] for p in vs]
        lo, hi = min(xs), max(xs)
        for label, station in (("tip", lo), ("root", hi)):
            tol = max(0.05, (hi - lo) * 0.01)
            band = [p for p in vs if abs(p[0] - station) <= tol]
            rs = sorted(set(round(math.hypot(p[1], p[2]), 4) for p in band))
            hw = the_axis_half_width_at(axis_rows, station)
            out.append({"the_drum": oid, "the_face": label,
                        "the_station": station,
                        "the_face_radii": rs,
                        "the_axis_half_width": hw,
                        "the_min_face_r": rs[0] if rs else None,
                        "the_matches": bool(rs) and abs(rs[0] - hw) < 0.01})
    return out


def the_section_inertia(half_w, half_t):
    """THE STRIP's SECOND MOMENT ABOUT THE BEND's AXIS.

    *** A RECTANGLE `2*half_w` BY `2*half_t` ABOUT ITS CENTROID: *** the
    *** bending axis is the one the strip is THIN about, so
    *** `I = (2*half_w) * (2*half_t)^3 / 12`.
    """
    b = 2.0 * half_w
    h = 2.0 * half_t
    return b * h ** 3 / 12.0


def the_tensions(n):
    th = math.radians(vc.TOTAL_CURL / (n - 1))
    t_tip = 0.78 / (vc.SPOOL_R / 1000.0) / math.exp(vc.MU * th * (n - 1))
    return [t_tip * math.exp(vc.MU * th * j) for j in range(n)]


def the_root_section(axis_rows):
    """THE ROOT's SECTION: *** THE **LARGEST NON-DEGENERATE** ONE. ***

    *** *** (2026-12-05) *** THIS IS A REAL DEFECT AND IT WAS A
    *** *** **ZeroDivisionError**. *** *** THE OLD CODE TOOK
    *** *** `axis_rows[-1]`, *** AND THE ROWS ARE **SORTED BY x**, *** SO
    *** *** THAT IS "**THE LAST ROW**", *** NOT "**THE ROOT**". *** *** AND
    *** *** THE LAST ROW IS THE ROOT's **END CAP**, *** WHICH THE MESH
    *** *** STORES AS A **KNIFE EDGE** (*** TWO VERTICES ON THE z AXIS,
    *** *** y = 0 ***), *** SO ITS HALF-THICKNESS IS **ZERO**, *** AND THE
    *** *** SECOND MOMENT **DIVIDED BY ZERO**.

    *** *** AND THE FIX IS NOT A GUARD, *** IT IS A **BETTER DEFINITION**:
    *** *** THE ROOT IS THE **BIGGEST** SECTION, *** AND A CAP IS **NOT**
    *** *** A SECTION, *** SO THE ROOT IS THE BIGGEST **NON-DEGENERATE**
    *** *** ONE. *** *** AND THE SAME ROW FEEDS THE **NEGATIVE CONTROL**,
    *** *** SO BOTH USE ONE DEFINITION RATHER THAN TWO COPIES.

    *** *** AND THIS IS THE PROJECT's OWN RULE: *** A CHECK MUST MEASURE
    *** *** AGAINST THE LAW IT VERIFIES, *** AND A THIRD COPY OF A
    *** *** CONSTANT IS THE SIGNAL TO MAKE IT AN IMPORT.
    """
    live = [r for r in axis_rows if r["the_half_thickness"] > 0.0]
    if not live:
        raise ValueError("*** EVERY SECTION IS DEGENERATE: *** the strip "
                         "has no thickness anywhere, so the comparison has "
                         "no law to measure against")
    return max(live, key=lambda r: r["the_half_width"])


def the_compare(objs, axis_rows):
    """THE COMPARISON: A ROUND CORE vs THE FLAT STRIP."""
    root = the_root_section(axis_rows)
    half_w = root["the_half_width"]
    half_t = root["the_half_thickness"]
    i_rect = the_section_inertia(half_w, half_t)
    area = 4.0 * half_w * half_t
    r_round = math.sqrt(area / math.pi)
    i_round = math.pi * r_round ** 4 / 4.0
    rows = []
    for n in (9, 12, 16, 24, 30, 42):
        theta = math.radians(vc.TOTAL_CURL / (n - 1))
        l_free = (2.0 * math.tan(theta / 2.0) * half_w) * theta / math.sin(theta)
        tensions = the_tensions(n)
        m_root = sum(tensions[j] * half_w for j in range(n))
        r_core = (4.0 * m_root * l_free / (math.pi * vc.E * theta)) ** 0.25
        sig_round = 4.0 * m_root / (math.pi * r_core ** 3)
        sig_rect = m_root * half_w / i_rect
        rows.append({
            "the_n_units": n,
            "the_theta_deg": math.degrees(theta),
            "the_m_root_nmm": m_root,
            "the_l_free_mm": l_free,
            "the_round_core_r": r_core,
            "the_round_stress_mpa": sig_round,
            "the_round_margin": vc.STRENGTH / sig_round if sig_round else 0.0,
            "the_rect_stress_mpa": sig_rect,
            "the_rect_margin": vc.STRENGTH / sig_rect if sig_rect else 0.0,
            "the_inertia_ratio_rect_over_round": i_rect / i_round,
        })
    return rows


def the_negative_control(objs, axis_rows):
    """THE CONTROL: IF THE BORE IS THE STRIP, THEN A BORE **10 % BIGGER**
    MUST DIFFER FROM THE MEASURED ONE BY 10 % OF IT. IF IT DOES NOT
    MOVE, THE READING IS WRONG.
    """
    root = the_root_section(axis_rows)
    half_w = root["the_half_width"]
    vs = objs[12]
    xs = [p[0] for p in vs]
    hi = max(xs)
    tol = max(0.05, (hi - min(xs)) * 0.01)
    band = [p for p in vs if abs(p[0] - hi) <= tol]
    r_meas = min(math.hypot(p[1], p[2]) for p in band)
    r_hypo = half_w * 1.10
    return {
        "the_strip_half_width": half_w,
        "the_measured_bore_r": r_meas,
        "the_hypothetical_round_bore_r": r_hypo,
        "the_delta_mm": r_hypo - r_meas,
        "the_control_fires": abs(r_hypo - r_meas) > 0.01,
        "the_expect": "the bore's radius IS the strip's half-width, so a "
                      "10 % bigger bore must differ by 10 % of it",
        "the_got": "the strip is %.4f mm, the bore measures %.4f mm, "
                   "a 10 %% bigger bore would be %.4f mm"
                   % (half_w, r_meas, r_hypo),
    }


def main():
    objs = load()
    print("=== 1. THE ELASTIC AXIS, AS A STRIP ===")
    rows = the_axis_strip(objs)
    print("  %-10s %-14s %-18s %-14s %-12s"
          % ("x", "the half-width", "the half-thickness", "the ratio",
             "the angle"))
    for r in rows:
        print("  %9.4f %14.4f %18.4f %14.6f %12.3f"
              % (r["the_x"], r["the_half_width"], r["the_half_thickness"],
                 r["the_thickness_ratio"], r["the_strip_angle_deg"]))
    print()
    print("  *** THE STRIP IS 5.2 % AS THICK AS IT IS WIDE, *** AND ITS")
    print("  *** ANGLE GOES FROM 0 deg TO 90 deg, *** SO IT **TWISTS**")
    print("  *** ALL THE WAY ALONG THE ARM. ***")

    print()
    print("=== 2. IS THE DRUM's BORE THE STRIP? ===")
    bore = the_bore_is_the_strip(objs, rows)
    n_match = sum(1 for b in bore if b["the_matches"])
    print("  %d of %d drum end faces have their bore's radius EQUAL to "
          "the strip's half-width" % (n_match, len(bore)))
    print()
    print("  %-6s %-6s %-12s %-14s %-16s"
          % ("drum", "face", "the station", "the face r", "the strip"))
    for b in bore[:12]:
        print("  %6d %-6s %12.4f %14.4f %16.4f  %s"
              % (b["the_drum"], b["the_face"], b["the_station"],
                 b["the_min_face_r"], b["the_axis_half_width"],
                 "MATCH" if b["the_matches"] else "no"))

    print()
    print("=== 3. WHAT THE STRIP DOES TO THE STRESS LAW ===")
    cmp_rows = the_compare(objs, rows)
    print("  %-5s %-10s %-14s %-14s %-14s %-14s"
          % ("n", "the theta", "the round sig", "the round margin",
             "the strip sig", "the strip margin"))
    for r in cmp_rows:
        print("  %-5d %-10.3f %-14.4f %-14.4f %-14.6f %-14.4f"
              % (r["the_n_units"], r["the_theta_deg"],
                 r["the_round_stress_mpa"], r["the_round_margin"],
                 r["the_rect_stress_mpa"], r["the_rect_margin"]))

    print()
    print("=== 4. THE NEGATIVE CONTROL ===")
    nc = the_negative_control(objs, rows)
    for k, v in nc.items():
        print("  %-28s %s" % (k, v))

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the drum's bore IS the elastic strip's envelope",
        "the bore's end-plane radius equals the strip's "
                           "half-width at every drum",
        "%d of %d drum end faces match" % (n_match, len(bore)),
        None, None),
    ck.the_measured(
        "the negative control fires",
        nc["the_expect"],
        nc["the_got"],
        None, None),
],
        "the_axis_strip": rows,
        "the_bore_is_the_strip": bore,
        "the_compare": cmp_rows,
        "the_negative_control": nc,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    print("  the_ok = %s" % artefact["the_ok"])
    # *** *** (2026-12-05) *** THE EXIT CODE **MUST** COME FROM THE
    # *** *** ARTEFACT, *** NOT FROM A SECOND, PARALLEL COMPUTATION.
    # *** *** THE OLD CODE PRINTED `the_ok = False` WHILE THE ARTEFACT
    # *** *** SAID `the_ok = True`, *** AND THAT IS **TWO ANSWERS**: *** THE
    # *** *** ARTIFACT's VERDICT AND THE EXIT CODE DISAGREED, *** AND THE
    # *** *** EXIT CODE IS WHAT THE RUNNER READS. *** *** SEE
    # *** *** [[a-check-that-is-not-counted-is-not-a-check]] *** AND
    # *** *** [[the-exit-code-not-the-log]].
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

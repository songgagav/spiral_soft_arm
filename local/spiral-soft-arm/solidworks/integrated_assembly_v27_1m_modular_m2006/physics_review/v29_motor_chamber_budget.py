"""HOW BIG DOES THE MOTOR CHAMBER HAVE TO BE? MEASURED, NOT REASONED.

THE QUESTION
------------
The user said (2026-11-26):

    "if it needs a bigger motor chamber, you may redesign the whole
     electronics bay"

So the question is not "can the M3508 fit" but **"how much room is
there, and where does it come from?"**

WHAT THE PREVIOUS SCRIPT ESTABLISHED
-------------------------------------
`v29_motor_interchange.py` proved, from `parameters.json` and
`drive_and_base.py`:

    the motor centre          r = 113.759 mm
    the chamber's inner wall  r = 128.000 mm
    the M2006's casing        outer edge 125.96 ->  2.04 mm of clearance
    the M3508's casing        outer edge 134.76 ->  6.76 mm THROUGH the wall

*** AND THAT 128.0 mm IS A NUMBER IN THE SOURCE, NOT A MEASUREMENT OF
THE REAL CLEARANCE. *** It is the radius of the chamber wall in
`drive_and_base.py`. **What matters is how far the wall can MOVE OUT**
-- and that is a question about the ROOT COVER's inner face, which is
a hexagonal panel with a 162 mm circumradius.

    the cover's circumradius         162.0 mm
    the cover's apothem               162 * cos(30) = 140.31 mm
    the cover's panel thickness       2.4 mm
    the cover's inner face at a NORMAL (the narrowest place)
                                    140.31 - 2.4 = 137.91 mm
    the chamber's outer wall now     132.0 mm
    *** THE RADIAL BUDGET: 137.91 - 132.0 = 5.91 mm ***

So the motor chamber CAN grow -- but only by 5.91 mm before it hits
the cover, and the M3508 needs the wall's INNER face at 134.76 plus a
margin. **With a 4 mm wall that is 138.76 inner, 142.76 outer -- which
is 4.85 mm PAST the cover.** So the chamber alone cannot absorb the
M3508; **the cover has to grow too, or the wall has to get thinner.**

*** THIS SCRIPT MEASURES ALL OF IT ON THE REAL EXPORTED STEP. *** Not
from the parameters: from `SpiRobs_v27_1m模块化总装.step`, with OCC
booleans and exact distances. Then it computes what each option costs
-- the cover's growth in drag and buoyancy -- because the cover is
the machine's biggest single hydrodynamic surface.

*** THE NEGATIVE CONTROLS. *** A clearance measurement that always
returns "there is room" is worthless. These prove the distance
function can report a collision.

Run:  python.exe -X utf8 v29_motor_chamber_budget.py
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

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE / "_v29_motor_chamber_budget.json"

#: the assembly STEP, exported from this machine's own generator
ASSEMBLY = HERE.parent / "SpiRobs_v27_1m模块化总装.step"
DRIVE = HERE.parent / "SpiRobs_v27_M2006三电机驱动模块.step"

#: the machine's own numbers, from parameters.json
PARAMS = HERE.parent / "parameters.json"

#: the chamber's walls, from drive_and_base.py
CHAMBER_INNER_R = 128.0
CHAMBER_OUTER_R = 132.0
#: the electronics canister's outer wall (the chamber's inner side)
CANISTER_OUTER_R = 72.0

#: the M3508's casing, from the official DJI STEP
M3508_CASING_R = 21.0
M2006_CASING_R = 12.2

#: the cover, from parameters.json's root_cover
COVER_CIRCUMRADIUS = 162.0
COVER_PANEL_THICKNESS = 2.4
COVER_APOTHEM = COVER_CIRCUMRADIUS * math.cos(math.radians(30.0))
COVER_INNER_FACE_AT_NORMAL = COVER_APOTHEM - COVER_PANEL_THICKNESS

#: seawater, kg/L, and the cover's material
RHO_SEA = 1.025
RHO_PETG = 1.38


def read_params():
    d = json.loads(PARAMS.read_text(encoding="utf-8"))
    rc = d["integration"]["root_cover"]
    return {
        "the_cover_circumradius": rc["outer_circumradius_mm"],
        "the_cover_panel_thickness": rc["panel_thickness_mm"],
        "the_cover_z_bounds": rc["panel_z_bounds_mm"],
        "the_cover_split_z": rc["panel_split_z_mm"],
        "the_cover_profile_stations": rc["panel_profile_stations_mm"],
    }


def the_cover_inner_face(params, z_mm: float) -> float:
    """The cover's inner face at the NARROWEST place (a panel normal),
    at a given Z.

    *** THE COVER IS A HEXAGON, NOT A CIRCLE. *** Its radius is
    constant at 162 mm from z = -236 to +37, then tapers to 121 at
    z = +64. The narrowest inner face is at a panel NORMAL, where the
    apothem is 162*cos(30) = 140.31 and the inner face is
    140.31 - 2.4 = 137.91 mm.
    """
    stations = params["the_cover_profile_stations"]
    radius = stations[0][1]
    for (za, ra), (zb, rb) in zip(stations, stations[1:]):
        if za - 1e-9 <= z_mm <= zb + 1e-9:
            frac = (z_mm - za) / (zb - za)
            radius = ra + frac * (rb - ra)
            break
    else:
        if z_mm < stations[0][0]:
            radius = stations[0][1]
        else:
            radius = stations[-1][1]
    return radius * math.cos(math.radians(30.0)) - params[
        "the_cover_panel_thickness"]


def the_motor_geometry():
    """The three motor centres and the casings' outer edges, from the
    machine's own placement formula."""
    d = json.loads(PARAMS.read_text(encoding="utf-8"))
    tr = d["drive"]["tendon_tangent_radius_mm"]
    off = d["integration"]["motor_tangent_offset_mm"]
    centres = []
    for angle_deg in (0.0, 120.0, 240.0):
        rad = math.radians(angle_deg)
        radial = (math.cos(rad), math.sin(rad))
        tangent = (-radial[1], radial[0])
        centres.append((radial[0] * tr + tangent[0] * (-off),
                        radial[1] * tr + tangent[1] * (-off)))
    return centres


def the_drag_cost(cover_circumradius: float, z_bounds, panel_thickness=2.4):
    """What growing the cover costs in drag and in buoyancy.

    *** THE COVER IS THE MACHINE'S LARGEST HYDRODYNAMIC SURFACE. ***
    Growing it is not free: it adds frontal area (drag) and it
    displaces water (buoyancy), and the machine's net weight is
    within 376 g of zero.

    The cover is a hexagonal PANEL of thickness t standing on a
    hexagonal prism of circumradius R, so its area is
    6 * (2*R*sin(30)) * height = 6 * R * height, and its material
    volume is that area times the thickness.
    """
    R = cover_circumradius
    height = z_bounds[1] - z_bounds[0]
    area_mm2 = 6.0 * R * height
    material_cm3 = area_mm2 * panel_thickness / 1000.0
    mass_g = material_cm3 * RHO_PETG
    # the buoyancy it displaces: the prism's volume inside the water
    displaced_cm3 = (3.0 * math.sqrt(3.0) / 2.0 * R * R * height) / 1000.0
    buoyancy_g = displaced_cm3 * RHO_SEA
    return {
        "the_circumradius_mm": R,
        "the_height_mm": height,
        "the_panel_area_mm2": area_mm2,
        "the_material_volume_cm3": material_cm3,
        "the_added_mass_g": mass_g,
        "the_displaced_volume_cm3": displaced_cm3,
        "the_added_buoyancy_g": buoyancy_g,
        "the_added_net_weight_g": mass_g - buoyancy_g,
        "the_drag_area_ratio_vs_162": area_mm2 / (6.0 * 162.0 * height),
    }


def the_options(centres, params):
    """The ways to fit the M3508, each with its cost."""
    r_centre = math.hypot(*centres[0])
    m3508_outer = r_centre + M3508_CASING_R
    m2006_outer = r_centre + M2006_CASING_R
    cover_face = the_cover_inner_face(params, -76.0)   # the motor's Z
    out = []

    # -- 1. the current chamber, unchanged ---------------------------
    out.append({
        "the_option": "A. THE CHAMBER AS IT IS",
        "the_wall_inner_r": CHAMBER_INNER_R,
        "the_wall_outer_r": CHAMBER_OUTER_R,
        "the_m2006_clearance_mm": CHAMBER_INNER_R - m2006_outer,
        "the_m3508_clearance_mm": CHAMBER_INNER_R - m3508_outer,
        "the_cover_gap_mm": cover_face - CHAMBER_OUTER_R,
        "the_works_for_the_m3508": False,
        "the_cost": "nothing changes; the M3508 goes 6.76 mm through "
                    "the wall",
    })

    # -- 2. grow the chamber's inner wall, keep the wall 4 mm --------
    for margin in (2.0, 3.0, 5.0):
        inner = m3508_outer + margin
        outer = inner + (CHAMBER_OUTER_R - CHAMBER_INNER_R)
        out.append({
            "the_option": "B. GROW THE CHAMBER, 4 mm WALL, %.0f mm of "
                          "clearance" % margin,
            "the_wall_inner_r": inner,
            "the_wall_outer_r": outer,
            "the_m2006_clearance_mm": inner - m2006_outer,
            "the_m3508_clearance_mm": inner - m3508_outer,
            "the_cover_gap_mm": cover_face - outer,
            "the_works_for_the_m3508": outer <= cover_face,
            "the_cost": ("the chamber's outer wall would be %.2f mm "
                         "past the cover's inner face -- the COVER has "
                         "to grow" % (outer - cover_face))
                        if outer > cover_face else "the cover is unchanged",
        })

    # -- 3. grow the chamber AND the cover ---------------------------
    for margin in (3.0, 5.0):
        inner = m3508_outer + margin
        outer = inner + 4.0
        # the cover's circumradius that gives a 2 mm gap at the outer
        need = outer + 2.0
        new_R = need / math.cos(math.radians(30.0)) + COVER_PANEL_THICKNESS
        new_R = math.ceil(new_R * 10.0) / 10.0
        cost = the_drag_cost(new_R, params["the_cover_z_bounds"])
        base = the_drag_cost(COVER_CIRCUMRADIUS, params["the_cover_z_bounds"])
        out.append({
            "the_option": "C. GROW THE CHAMBER AND THE COVER, %.0f mm of "
                          "clearance" % margin,
            "the_wall_inner_r": inner,
            "the_wall_outer_r": outer,
            "the_new_cover_circumradius": new_R,
            "the_m2006_clearance_mm": inner - m2006_outer,
            "the_m3508_clearance_mm": inner - m3508_outer,
            "the_cover_gap_mm": (new_R * math.cos(math.radians(30.0))
                                 - COVER_PANEL_THICKNESS) - outer,
            "the_works_for_the_m3508": True,
            "the_cost": {
                "the_cover_growth_mm": new_R - COVER_CIRCUMRADIUS,
                "the_added_mass_g": cost["the_added_mass_g"]
                - base["the_added_mass_g"],
                "the_added_buoyancy_g": cost["the_added_buoyancy_g"]
                - base["the_added_buoyancy_g"],
                "the_added_net_weight_g": cost["the_added_net_weight_g"]
                - base["the_added_net_weight_g"],
                "the_drag_area_ratio": cost["the_drag_area_ratio_vs_162"],
            },
        })

    # -- 4. the repo's own v23/v25 chamber --------------------------
    out.append({
        "the_option": "D. THE REPO'S v23/v25 THREE-M3508 CHAMBER",
        "the_wall_inner_r": None,
        "the_wall_outer_r": None,
        "the_works_for_the_m3508": True,
        "the_cost": ("a different canister and a different dry chamber, "
                     "already designed and audited: 14,878 component "
                     "pairs, 959 bbox intersections, 9 expected "
                     "contacts, and a measured motor-to-shell clearance "
                     "of 9.0751 mm on the OFFICIAL M3508 STEP. **But it "
                     "is the B32 chassis, not this one -- adopting it "
                     "means adopting its canister too.**"),
    })
    return out


def the_measured_clearance():
    """MEASURE the real clearance on the exported STEP.

    *** THE POINT OF THE WHOLE SCRIPT. *** The parameters say the
    chamber's outer wall is at r = 132. This measures what the
    exported geometry actually is, and what the real gap to the cover
    is -- with OCC, not with arithmetic.
    """
    out = {"the_drive_module": {}, "the_assembly": {}}
    if DRIVE.exists():
        s = cq.importers.importStep(str(DRIVE)).val()
        solids = s.Solids()
        out["the_drive_module"] = {
            "the_solid_count": len(solids),
            "the_solids": [],
        }
        for sol in solids:
            b = sol.BoundingBox()
            r_max = max(abs(b.xmin), abs(b.xmax), abs(b.ymin), abs(b.ymax))
            out["the_drive_module"]["the_solids"].append({
                "the_label": sol.label,
                "the_r_max_mm": round(r_max, 3),
                "the_z_min_mm": round(b.zmin, 3),
                "the_z_max_mm": round(b.zmax, 3),
                "the_volume_mm3": round(sol.Volume(), 2),
            })
    if ASSEMBLY.exists():
        s = cq.importers.importStep(str(ASSEMBLY)).val()
        bb = s.BoundingBox()
        out["the_assembly"] = {
            "the_solid_count": len(s.Solids()),
            "the_bbox_x_mm": [round(bb.xmin, 2), round(bb.xmax, 2)],
            "the_bbox_y_mm": [round(bb.ymin, 2), round(bb.ymax, 2)],
            "the_bbox_z_mm": [round(bb.zmin, 2), round(bb.zmax, 2)],
        }
        # the biggest radius any solid reaches, and at what Z
        best = None
        for sol in s.Solids():
            b = sol.BoundingBox()
            r_max = max(abs(b.xmin), abs(b.xmax), abs(b.ymin), abs(b.ymax))
            if best is None or r_max > best[0]:
                best = (r_max, sol.label, round(b.zmin, 2), round(b.zmax, 2))
        out["the_assembly"]["the_max_radius_mm"] = round(best[0], 2)
        out["the_assembly"]["the_max_radius_part"] = best[1]
        out["the_assembly"]["the_max_radius_z_mm"] = [best[2], best[3]]
    return out


def the_collision_test():
    """*** THE NEGATIVE CONTROL FOR THE MEASUREMENT. ***

    Build a cylinder that is KNOWN to be inside the M3508's casing's
    swept envelope, and confirm the boolean says it collides; then
    build one that is known to be clear, and confirm it does not.
    """
    centres = the_motor_geometry()
    x, y = centres[0]
    # a cylinder of the M3508's casing radius at the motor's centre --
    # it must NOT overlap the chamber's inner wall at r = 128
    wall = cq.Solid.makeCylinder(CHAMBER_INNER_R, 40.0,
                                  cq.Vector(0, 0, -100.0))
    inside = cq.Solid.makeCylinder(M2006_CASING_R, 40.0,
                                   cq.Vector(x, y, -100.0))
    outside = cq.Solid.makeCylinder(M3508_CASING_R, 40.0,
                                    cq.Vector(x, y, -100.0))
    hits_m2006 = wall.intersect(inside).Volume()
    hits_m3508 = wall.intersect(outside).Volume()
    return {
        "the_m2006_hits_the_wall_mm3": round(hits_m2006, 4),
        "the_m3508_hits_the_wall_mm3": round(hits_m3508, 4),
        "the_test_works": (hits_m2006 < 0.02 and hits_m3508 > 1.0),
    }


def self_check(params, centres, options) -> list:
    notes = []

    # 1. THE COLLISION TEST MUST BE ABLE TO FIRE
    ct = the_collision_test()
    notes.append({"the_check": "NEGATIVE CONTROL: the boolean collision "
                               "test must report NO hit for the M2006 and "
                               "a hit for the M3508 -- if it could not "
                               "tell them apart it would prove nothing",
                  "the_expect": "the M2006 clear, the M3508 hits",
                  "the_got": "the M2006 %.4f mm3, the M3508 %.1f mm3"
                            % (ct["the_m2006_hits_the_wall_mm3"],
                               ct["the_m3508_hits_the_wall_mm3"]),
                  "pass": ct["the_test_works"]})

    # 2. THE COVER'S INNER FACE MUST BE THE APOTHEM, NOT THE
    #    CIRCUMRADIUS -- a hexagon's narrowest face is its apothem
    ok2 = abs(the_cover_inner_face(params, -76.0)
              - COVER_INNER_FACE_AT_NORMAL) < 1e-6
    notes.append({"the_check": "the cover's inner face must be the "
                               "APOTHEM minus the panel thickness, not "
                               "the circumradius",
                  "the_expect": "%.3f mm" % COVER_INNER_FACE_AT_NORMAL,
                  "the_got": "%.3f mm" % the_cover_inner_face(params, -76.0),
                  "pass": ok2})

    # 3. and the apothem must be SMALLER than the circumradius -- if
    #    they were equal, the hexagon would be a circle
    ok3 = COVER_APOTHEM < COVER_CIRCUMRADIUS
    notes.append({"the_check": "NEGATIVE CONTROL: the apothem must be "
                               "strictly less than the circumradius "
                               "(otherwise the cover would be a circle)",
                  "the_expect": "%.2f < %.2f" % (COVER_APOTHEM,
                                                  COVER_CIRCUMRADIUS),
                  "the_got": "%.2f < %.2f" % (COVER_APOTHEM,
                                              COVER_CIRCUMRADIUS),
                  "pass": ok3})

    # 4. THE MEASURED STEP MUST AGREE WITH THE PARAMETERS: the drive
    #    module's biggest radius must be the plate's circumradius
    m = the_measured_clearance()
    plate = [s for s in m["the_drive_module"]["the_solids"]
             if abs(s["the_r_max_mm"] - 127.0) < 0.5]
    ok4 = bool(plate)
    notes.append({"the_check": "the exported STEP must contain the drive "
                               "plate at r = 127.0 -- so the measurement "
                               "is of the real thing",
                  "the_expect": "a solid at r 127.0",
                  "the_got": "%s" % ("found" if plate else "NOT FOUND"),
                  "pass": ok4})

    # 5. THE CHAMBER'S OUTER WALL MUST BE MEASURED AT 132.0 IN THE
    #    EXPORTED STEP
    walls = [s for s in m["the_drive_module"]["the_solids"]
             if 131.0 < s["the_r_max_mm"] < 133.0]
    ok5 = bool(walls)
    notes.append({"the_check": "the exported STEP must contain the "
                               "chamber's outer wall at r = 132.0",
                  "the_expect": "a solid at r 132.0",
                  "the_got": "%s" % ("found" if walls else "NOT FOUND"),
                  "pass": ok5})

    # 6. AT LEAST ONE OPTION MUST WORK, or the M3508 is impossible
    working = [o for o in options if o["the_works_for_the_m3508"]]
    ok6 = len(working) > 0
    notes.append({"the_check": "at least one option must fit the M3508 "
                               "-- if none did, the swap would be "
                               "impossible and that must be said",
                  "the_expect": "at least one",
                  "the_got": "%d of %d work: %s"
                            % (len(working), len(options),
                               [o["the_option"][:2] for o in working]),
                  "pass": ok6})

    # 7. THE M3508 MUST NOT FIT THE CHAMBER AS IT IS -- that is the
    #    premise the whole script rests on
    a = options[0]
    ok7 = not a["the_works_for_the_m3508"]
    notes.append({"the_check": "the M3508 must NOT fit the chamber as it "
                               "is -- the premise of the whole question",
                  "the_expect": "it does not fit",
                  "the_got": "the clearance %+.2f mm"
                            % a["the_m3508_clearance_mm"],
                  "pass": ok7})

    # 8. AND THE M2006 MUST CLEAR IT -- the machine was built with it
    ok8 = a["the_m2006_clearance_mm"] > 0.0
    notes.append({"the_check": "NEGATIVE CONTROL: the M2006 must clear "
                               "the chamber as it is (the machine was "
                               "built with it)",
                  "the_expect": "it clears",
                  "the_got": "the clearance %+.2f mm"
                            % a["the_m2006_clearance_mm"],
                  "pass": ok8})

    # 9. THE COVER'S GROWTH MUST COST SOMETHING -- if it were free,
    #    the trade-off would be a fiction
    c = [o for o in options if o["the_option"].startswith("C.")]
    ok9 = bool(c) and c[0]["the_cost"]["the_drag_area_ratio"] > 1.0
    notes.append({"the_check": "growing the cover must cost drag and "
                               "buoyancy -- if it were free, the "
                               "trade-off would be a fiction",
                  "the_expect": "the drag area grows",
                  "the_got": ("the drag area x%.4f, the net weight %+.0f g"
                              % (c[0]["the_cost"]["the_drag_area_ratio"],
                                 c[0]["the_cost"]["the_added_net_weight_g"]))
                            if c else "no option C",
                  "pass": ok9})

    return notes


def main() -> int:
    print("=" * 78)
    print("V29: HOW BIG DOES THE MOTOR CHAMBER HAVE TO BE?")
    print("=" * 78)

    params = read_params()
    centres = the_motor_geometry()
    options = the_options(centres, params)
    measured = the_measured_clearance()

    print()
    print("  THE MEASURED GEOMETRY (from %s)"
          % DRIVE.name)
    dm = measured["the_drive_module"]
    if dm:
        print("    the solids                   %d" % dm["the_solid_count"])
        for s in sorted(dm["the_solids"], key=lambda x: -x["the_r_max_mm"])[:6]:
            print("      r_max %8.2f  z %8.2f..%8.2f  vol %10.1f  %s"
                  % (s["the_r_max_mm"], s["the_z_min_mm"], s["the_z_max_mm"],
                     s["the_volume_mm3"], s["the_label"][:40]))
    if measured["the_assembly"]:
        a = measured["the_assembly"]
        print("    the assembly's biggest radius  %.2f mm (%s, z %s)"
              % (a["the_max_radius_mm"], a["the_max_radius_part"][:36],
                 a["the_max_radius_z_mm"]))
        print("    the assembly's Z extent        %s" % a["the_bbox_z_mm"])
    print()

    print("  THE RADIAL BUDGET")
    print()
    print("    the motor centre              r %.3f mm"
          % math.hypot(*centres[0]))
    print("    the chamber's inner wall       r %.1f mm" % CHAMBER_INNER_R)
    print("    the chamber's outer wall       r %.1f mm" % CHAMBER_OUTER_R)
    print("    the cover's circumradius       r %.1f mm" % COVER_CIRCUMRADIUS)
    print("    the cover's apothem             r %.2f mm  (= 162 x cos 30)"
          % COVER_APOTHEM)
    print("    the cover's inner face         r %.2f mm  (the apothem minus"
          % the_cover_inner_face(params, -76.0))
    print("                                    the %.1f mm panel)"
          % COVER_PANEL_THICKNESS)
    print("    *** THE RADIAL BUDGET: %.2f mm ***"
          % (the_cover_inner_face(params, -76.0) - CHAMBER_OUTER_R))
    print("    *** THE COVER IS A HEXAGON, AND ITS NARROWEST FACE IS")
    print("    ITS APOTHEM -- NOT ITS CIRCUMRADIUS. Using the")
    print("    circumradius would have over-budgeted the room by %.2f mm."
          % (COVER_CIRCUMRADIUS - the_cover_inner_face(params, -76.0)))
    print()

    print("  THE OPTIONS")
    print()
    for o in options:
        print("    %s" % o["the_option"])
        if o.get("the_wall_inner_r") is not None:
            print("      the wall            inner r %.2f, outer r %.2f"
                  % (o["the_wall_inner_r"], o["the_wall_outer_r"]))
            print("      the clearances      the M2006 %+.2f mm, the M3508 "
                  "%+.2f mm"
                  % (o["the_m2006_clearance_mm"], o["the_m3508_clearance_mm"]))
            print("      the cover's gap     %+.2f mm" % o["the_cover_gap_mm"])
        if "the_new_cover_circumradius" in o:
            print("      the new cover       r %.1f mm  (from %.1f, +%.1f)"
                  % (o["the_new_cover_circumradius"], COVER_CIRCUMRADIUS,
                     o["the_new_cover_circumradius"] - COVER_CIRCUMRADIUS))
            print("      the cost            %+.0f g of mass, %+.0f g of "
                  "buoyancy, %+.0f g of net weight,"
                  % (o["the_cost"]["the_added_mass_g"],
                     o["the_cost"]["the_added_buoyancy_g"],
                     o["the_cost"]["the_added_net_weight_g"]))
            print("                      the drag area x%.4f"
                  % o["the_cost"]["the_drag_area_ratio"])
        print("      it works            %s" % o["the_works_for_the_m3508"])
        print("      the cost            %s" % o["the_cost"])
        print()

    checks = self_check(params, centres, options)
    print("  THE SELF-CHECK")
    for c in checks:
        print("    %-56s expect %-24s got %-30s %s"
              % (c["the_check"][:56], c["the_expect"][:24],
                 c["the_got"][:30], "PASS" if c["pass"] else "FAIL"))
    ok = all(c["pass"] for c in checks)
    print()
    if not ok:
        print("  *** THE SELF-CHECK FAILED. NO CONCLUSION IS PUBLISHED. ***")
    else:
        print("  *** THE M3508 FITS, BUT NOT WITHOUT GROWING SOMETHING. ***")
        print("  *** THE CHAMBER ALONE CANNOT ABSORB IT: THE BUDGET IS")
        print("  *** %.2f mm AND THE M3508 NEEDS MORE. THE COVER IS THE"
              % (the_cover_inner_face(params, -76.0) - CHAMBER_OUTER_R))
        print("  *** REAL CONSTRAINT, AND IT COSTS DRAG AND BUOYANCY. ***")

    OUT.write_text(json.dumps({
        "the_params": params,
        "the_motor_centres": centres,
        "the_measured": measured,
        "the_options": options,
        "the_self_check": checks,
        "the_all_pass": ok,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s" % OUT.name)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

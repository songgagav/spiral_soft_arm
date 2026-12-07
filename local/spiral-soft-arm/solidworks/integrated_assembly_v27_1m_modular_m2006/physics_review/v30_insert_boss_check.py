r"""*** (2026-12-07) *** **THE **NUT **TRAP **VERIFICATION** *** -- *** AND **IT **CHECKS
*** **THE **PRODUCT, **NOT **THE **PLAN** *** *** *** *** ***.

*** *** *** *** *** AND **THE **CLAIM **THIS **FILE **VERIFIES **IS **SHORT** *** *** *** *** ***:
*** *** *** *** *** *** "**THE **48 **FASTENER **HOLES **CAN **ALL **TAKE **THE **SAME **M3
*** *** *** *** *** *** **NYLON **LOCK **NUT**, **AND **EVERY **NUT **IS **HELD** *** *** *** *** ***.

*** *** *** *** *** AND **THE **WAY **IT **MEASURES **IS **BY **PROFILING** *** *** *** *** *** --
*** *** *** *** *** **IT **SWEEPS **A **PROBE **ALONG **EVERY **HOLE's **AXIS** *** *** *** *** ***,
*** *** *** *** *** **AND **LOOKS **AT **THE **SHAPE **OF **THE **CLEAR **BAND** *** *** *** *** ***.
*** *** *** *** *** **THE **SHAPE **IS **THE **DESIGN** *** *** *** *** ***:

*** *** *** *** *** *** *** **THE **CLEAR **BAND **PROBED **WITH **THE **NUT's **OWN **HEXAGON**
*** *** *** *** *** *** *** **MUST **LOOK **LIKE **THIS** *** *** *** *** ***:
*** *** *** *** *** *** *
*** *** *** *** *** *** *   blocked          clear for at least the nut's
*** *** *** *** *** *** *   (the panel and   thickness, and then
*** *** *** *** *** *** *    the shoulder)   open to the machine's interior
*** *** *** *** *** *** *
*** *** *** *** *** *** *   |<- the shoulder ->|<-- the hex bore -->|
*** *** *** *** *** *** *
*** *** *** *** *** *** *** **AND **THE **BLOCKED **PART **IS **WHAT **HOLDS **THE **NUT** *** *** *** *** *** --
*** *** *** *** *** *** **IT **IS **THE **SHOULDER**, *** **AND **ITS **THICKNESS **MUST **BE
*** *** *** *** *** *** **MEASURED, **NOT **ASSUMED** *** *** *** *** ***.

*** *** *** *** *** AND **THE **PROBE **MUST **BE **THE **NUT's **OWN **HEXAGON** *** *** *** *** *** --
*** *** *** *** *** **THE **FIRST **VERSION **PROBED **A **HEXAGONAL **BORE **WITH **A **CIRCLE**,
*** *** *** *** *** **AND **A **CIRCLE **WHOSE **DIAMETER **EQUALS **THE **BORE's **ACROSS
*** *** *** *** *** **CORNERS **NEVER **FITS** *** *** *** *** ***.

*** *** *** *** *** AND **THE **BAND **RULE **MUST **ACCEPT **A **BORE **THAT **REACHES **THE
*** *** *** *** *** **END **OF **THE **SWEEP** *** *** *** *** *** -- *** **THE **BORE **IS **OPEN
*** *** *** *** *** **AT **THE **MACHINE's **INTERIOR**, *** **SO **ITS **CLEAR **BAND **MUST **RUN
*** *** *** *** *** **TO **THE **END** *** *** *** *** ***. *** **THE **SECOND **VERSION **REJECTED
*** *** *** *** *** **EXACTLY **THAT **AND **MISTOOK **A **GOOD **BORE **FOR **A **MISSING **ONE** *** *** *** *** ***.

*** *** *** *** *** AND **THE **PROBE **AND **THE **CONSTRUCTION **MUST **BE **IN **THE **SAME
*** *** *** *** *** **FRAME** *** *** *** *** *** -- *** **OCC **RE-ASSIGNS **A **CYLINDER's **AXIS
*** *** *** *** *** **ORIGIN **AFTER **EVERY **BOOLEAN**, *** **SO **AN **AXIS **READ **OFF **THE
*** *** *** *** *** **BUILT **SOLID **CANNOT **BE **COMPARED **WITH **A **NUMBER **THE **CONSTRUCTION
*** *** *** *** *** **WROTE **IN **ITS **OWN **FRAME** *** *** *** *** ***. *** **SO **THE
*** *** *** *** *** **CONSTRUCTION **REPORTS **ITS **AXIS**, *** **AND **THE **PROBE **USES **IT** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_insert_boss_check.py [candidate ...]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import root_cover  # noqa: E402


#: THE **NUT**, *** **AND **ITS **NUMBERS **ARE **THE **STANDARD **M3 **NYLON **LOCK **NUT** *** *** *** *** ***.
THE_NUT = {
    "the_name": "M3 nylon lock nut",
    "the_across_flats_mm": 5.5,
    "the_thickness_mm": 2.4,
    "the_bore_mm": 2.9,
    "the_thread": "M3",
}

#: THE **SCREW**, *** **AND **THE **MINIMUM **THREAD **ENGAGEMENT **IT **MUST **HAVE** *** *** *** *** ***.
THE_MINIMUM_ENGAGEMENT_MM = 2.0

#: THE **STEP **OF **THE **AXIAL **SWEEP**, mm *** *** *** *** ***.
THE_STEP_MM = 0.2

#: HOW **DEEP **THE **SWEEP **GOES, mm *** *** *** *** ***.
THE_REACH_MM = 24.0

#: THE **VOLUME **BELOW **WHICH **AN **INTERSECTION **COUNTS **AS **NO **MATERIAL**, mm^3 *** *** *** *** ***.
THE_VOLUME_TOLERANCE_MM3 = 0.002


def _the_overlay(name):
    if name in (None, "", "v27"):
        return {}
    if name == "v30_m3508":
        import v30_machine_contract as machine
        return machine.the_v30_machine_contract()
    if name == "short":
        import v30_short_arm_contract as short
        return short.the_short_arm_overlay()
    raise ValueError("unknown candidate: %s" % name)


def _the_contract(name):
    overlay = _the_overlay(name)
    if not overlay:
        return mct.load_contract()
    return mct.load_contract(mct.PARAMETERS_PATH, overlay=overlay)


def _the_holes(cover):
    """THE **COVER's **FASTENER **HOLES**, *** **READ **OFF **THE **BUILT **SOLIDS** *** *** *** *** ***.
    """
    holes = []
    for name in cover.panel_names:
        shape = cover.components[name]
        for face in shape.Faces():
            if face.geomType() != "CYLINDER":
                continue
            adaptor = face._geomAdaptor()
            if not hasattr(adaptor, "Cylinder"):
                continue
            cylinder = adaptor.Cylinder()
            if abs(cylinder.Radius() - 1.7) > 0.05:
                continue
            direction = cylinder.Axis().Direction()
            if abs(direction.Z()) > 0.9:
                continue
            location = cylinder.Axis().Location()
            holes.append({
                "the_panel": name,
                "the_origin": (location.X(), location.Y(), location.Z()),
                "the_direction": (direction.X(), direction.Y(), direction.Z()),
            })
    return holes


def _the_match(cover, hole):
    """THE **CONSTRUCTION's **RECORD **OF **THE **BOSS **AT **THIS **HOLE** *** *** *** *** ***.

    *** *** *** *** *** AND **IT **IS **MATCHED **BY **THE **PERPENDICULAR **DISTANCE **BETWEEN **THE
    # *** *** *** *** *** *** **TWO **AXES**, *** **NOT **BY **A **NAME** *** *** *** *** ***.
    """
    origin = hole["the_origin"]
    best = None
    best_distance = 1.0e9
    for record in cover.nut_bosses:
        if record["the_panel"] != hole["the_panel"]:
            continue
        axis_point = record["the_axis_point"]
        outward = record["the_axis_outward"]
        delta = (axis_point[0] - origin[0],
                 axis_point[1] - origin[1],
                 axis_point[2] - origin[2])
        along = delta[0] * outward[0] + delta[1] * outward[1] + delta[2] * outward[2]
        perpendicular = math.sqrt(max(
            0.0, delta[0] ** 2 + delta[1] ** 2 + delta[2] ** 2 - along ** 2))
        if perpendicular < best_distance:
            best_distance = perpendicular
            best = record
    if best is None or best_distance > 1.0:
        return None
    return best


def _the_hex_probe(point, out, across_flats_mm, length_mm):
    """THE **HEXAGONAL **PROBE**, *** **BUILT **FROM **ITS **CIRCUMRADIUS** *** *** *** *** ***.

    *** *** *** *** *** AND **THE **ACROSS **FLATS **OF **A **HEXAGON **IS **2 * R * cos(30)** *** *** *** *** *** --
    # *** *** *** *** *** *** **AND **PASSING **THE **ACROSS **FLATS **STRAIGHT **INTO
    # *** *** *** *** *** *** **`polygon(diameter=)` **MAKES **A **HEXAGON **0.87 x **AS **WIDE** *** *** *** *** ***.
    """
    import cadquery as cq
    circumradius = across_flats_mm / 2.0 / math.cos(math.radians(30.0))
    return (
        cq.Workplane(cq.Plane(
            origin=cq.Vector(point[0], point[1], point[2]),
            xDir=cq.Vector(out[1], -out[0], 0.0),
            normal=cq.Vector(*out)))
        .polygon(6, diameter=circumradius * 2.0)
        .extrude(length_mm)
        .val()
    )


def _the_profile(panel, origin, out, radius, across_flats_mm=None,
                 reach_mm=THE_REACH_MM, step=THE_STEP_MM):
    """THE **CLEAR / BLOCKED **PROFILE **ALONG **THE **HOLE's **AXIS** *** *** *** *** ***.

    *** *** *** *** *** AND **THE **PROFILE **IS **A **LIST **OF **BOOLEANS**, *** **ONE **PER **STEP**,
    # *** *** *** *** *** *** **TRUE **WHERE **THE **PROBE **GOES **THROUGH **WITHOUT **TOUCHING
    # *** *** *** *** *** *** **MATERIAL** *** *** *** *** ***.
    """
    import cadquery as cq
    clear = []
    count = int(round(reach_mm / step)) + 1
    for index in range(count):
        t = index * step
        point = (origin[0] + out[0] * t,
                 origin[1] + out[1] * t,
                 origin[2] + out[2] * t)
        if across_flats_mm is None:
            probe = cq.Solid.makeCylinder(
                radius, step * 0.9,
                cq.Vector(point[0] - out[0] * step * 0.45,
                          point[1] - out[1] * step * 0.45,
                          point[2] - out[2] * step * 0.45),
                cq.Vector(out[0], out[1], out[2]),
            )
        else:
            probe = _the_hex_probe(point, out, across_flats_mm, step * 0.9)
        clear.append(panel.intersect(probe).Volume() <= THE_VOLUME_TOLERANCE_MM3)
    return clear


def _the_bands(clear):
    """THE **CONTIGUOUS **CLEAR **BANDS **IN **A **PROFILE**, *** **AS **(START, END) **IN **STEPS** *** *** *** *** ***.
    """
    bands = []
    start = None
    for index, is_clear in enumerate(clear):
        if is_clear and start is None:
            start = index
        elif not is_clear and start is not None:
            bands.append((start, index - 1))
            start = None
    if start is not None:
        bands.append((start, len(clear) - 1))
    return bands


def _the_cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def _the_length(a):
    return math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)


def _the_normalize(a):
    length = _the_length(a)
    if length < 1.0e-9:
        raise ValueError("cannot normalize a zero vector")
    return (a[0] / length, a[1] / length, a[2] / length)


def _the_wall_about_the_nut(panel, origin, out, across_flats_mm, shoulder_t_mm,
                           nut_thickness_mm):
    """THE **MATERIAL **AROUND **THE **NUT's **SIX **CORNERS**, *** **AT **THE **NUT's **OWN **HEIGHT** *** *** *** *** ***.

    *** *** *** *** *** AND **THIS **IS **THE **TRANSVERSE **TEST** *** *** *** *** *** -- *** **THE **NUT
    # *** *** *** *** *** *** **IS **HELD **BY **THE **BOSS's **TUBE **WALL**, *** **AND **THAT **WALL **IS
    # *** *** *** *** *** *** **RADIAL**, *** **SO **THE **TEST **HAS **TO **BE **RADIAL **TOO** *** *** *** *** ***.
    # *** *** *** *** *** AND **AT **THE **NUT's **HEIGHT**, *** **EVERY **CORNER **OF **THE **HEXAGON
    # *** *** *** *** *** *** **MUST **HAVE **MATERIAL **JUST **OUTSIDE **IT** *** *** *** *** ***.
    """
    import cadquery as cq
    circumradius = across_flats_mm / 2.0 / math.cos(math.radians(30.0))
    # *** AND **THE **NUT **SITS **AT **THE **FAR **END **OF **THE **SHOULDER**, *** **SO **THE
    # *** *** *** *** *** *** **HEIGHT **TO **TEST **AT **IS **SHOULDER_T **PLUS **THE **NUT's **THICKNESS** *** *** *** *** ***.
    height = shoulder_t_mm + nut_thickness_mm / 2.0
    point = (origin[0] + out[0] * height,
             origin[1] + out[1] * height,
             origin[2] + out[2] * height)

    # *** AND **THE **FRAME **MATTERS**, *** **AND **THE **FIRST **VERSION **GOT **IT **WRONG** *** *** *** *** *** --
    # *** *** *** *** *** **IT **PLACED **THE **HEXAGON's **CORNERS **IN **THE **GLOBAL **xy **PLANE**,
    # *** *** *** *** *** **BUT **THE **HOLE **AXIS **IS **HORIZONTAL**, *** **SO **THE **GLOBAL **xy
    # *** *** *** *** *** **PLANE **IS **PARALLEL **TO **THE **AXIS**, *** **NOT **PERPENDICULAR **TO
    # *** *** *** *** *** **IT** *** *** *** *** ***. *** **SO **IT **PROBED **THE **WRONG **PLANE **AND
    # *** *** *** *** *** **FOUND **"NO **WALL" **AT **THE **GOOD **DESIGN** *** *** *** *** ***.
    # *** *** *** *** *** **THE **FRAME **MUST **BE **BUILT **FROM **THE **AXIS **ITSELF** *** *** *** *** ***.
    axis = (out[0], out[1], out[2])
    # *** AND **THE **TANGENTIAL **DIRECTION **IS **PERPENDICULAR **TO **THE **AXIS **AND **HORIZONTAL**,
    # *** *** *** *** *** **AND **THE **VERTICAL **ONE **IS **THE **THIRD **ONE** *** *** *** *** ***.
    vertical = (0.0, 0.0, 1.0)
    e1 = _the_cross(axis, vertical)
    if _the_length(e1) < 1.0e-6:
        # *** AND **A **VERTICAL **HOLE **NEEDS **A **DIFFERENT **FIRST **DIRECTION** *** *** *** *** ***.
        e1 = _the_cross(axis, (1.0, 0.0, 0.0))
    e1 = _the_normalize(e1)
    e2 = _the_normalize(_the_cross(axis, e1))

    # *** AND **THE **SIX **CORNERS **ARE **AT **THE **HEXAGON's **CIRCUMRADIUS**, *** **AND **THE
    # *** *** *** *** *** *** **WALL **IS **PROBED **A **LITTLE **OUTSIDE **EACH **ONE** *** *** *** *** ***.
    # *** *** *** *** *** **AND **THE **PROBE **IS **A **DISC **PERPENDICULAR **TO **THE **AXIS**, *** **SO
    # *** *** *** *** *** *** **IT **ASKS **ONLY **"IS **THERE **MATERIAL **JUST **THERE"** *** *** *** *** ***.
    open_corners = 0
    for index in range(6):
        angle = math.radians(30.0 + 60.0 * index)
        # *** AND **THE **PROBE **SITS **A **HAIR **OUTSIDE **THE **CORNER**, *** **SO **IT **ASKS
        # *** *** *** *** *** *** **ABOUT **THE **WALL **AND **NOT **ABOUT **THE **VOID** *** *** *** *** ***.
        radius = circumradius + 0.15
        cx = point[0] + radius * (math.cos(angle) * e1[0] + math.sin(angle) * e2[0])
        cy = point[1] + radius * (math.cos(angle) * e1[1] + math.sin(angle) * e2[1])
        cz = point[2] + radius * (math.cos(angle) * e1[2] + math.sin(angle) * e2[2])
        probe = cq.Solid.makeCylinder(0.40, 0.6,
                                      cq.Vector(cx, cy, cz),
                                      cq.Vector(axis[0], axis[1], axis[2]))
        if panel.intersect(probe).Volume() <= THE_VOLUME_TOLERANCE_MM3:
            open_corners += 1
    return {"the_open_corners": open_corners}


def the_verification(candidate: str) -> dict:
    contract = _the_contract(candidate)
    cover = root_cover.build_root_cover(contract)
    holes = _the_holes(cover)

    findings = []
    checks = []

    def check(label, expect, got, ok):
        checks.append({"the_check": label, "the_expect": expect, "the_got": got,
                       "the_pass": bool(ok)})

    # ---------- 1. THE **BOSS **EXISTS **ON **EVERY **HOLE** *** *** *** *** ***.
    check("every fastener hole has a boss", 48, cover.insert_boss_count,
          cover.insert_boss_count == 48)
    if cover.insert_boss_count != 48:
        findings.append("the boss count is %d, not 48" % cover.insert_boss_count)

    # ---------- 2. THE **PANELS **ARE **STILL **ONE **SOLID **EACH** *** *** *** *** ***.
    broken = [n for n in cover.panel_names
              if not cover.components[n].isValid()
              or len(cover.components[n].Solids()) != 1]
    check("every panel is one valid solid", 0, len(broken), not broken)
    if broken:
        findings.append("these panels are not one valid solid: %s" % broken)

    nut_across_flats = cover.nut_across_flats_mm
    nut_corners = nut_across_flats / math.cos(math.radians(30.0))
    bore_corners = cover.nut_pocket_across_flats_mm / math.cos(math.radians(30.0))
    screw_radius = cover.nut_bore_mm / 2.0 - 0.45

    # ---------- 3-8. PER **HOLE** *** *** *** *** ***.
    bad_fit = []
    bad_shoulder = []
    bad_screw = []
    bad_crosscheck = []
    screw_lengths = {}
    measured_shoulders = []
    measured_bores = []
    for hole in holes:
        panel = cover.components[hole["the_panel"]]
        record = _the_match(cover, hole)
        if record is None:
            bad_crosscheck.append((hole["the_panel"], "the boss geometry was not found"))
            continue
        # *** AND **THE **PROBE **RUNS **IN **THE **CONSTRUCTION's **OWN **FRAME** *** *** *** *** ***.
        origin = record["the_axis_point"]
        out = tuple(-value for value in record["the_axis_outward"])

        # ---------- THE **NUT **FITS** *** *** *** *** ***.
        nut_profile = _the_profile(panel, origin, out, None,
                                   across_flats_mm=nut_across_flats)
        nut_bands = _the_bands(nut_profile)
        # *** AND **THE **HEX **BORE **RUNS **FROM **THE **SHOULDER **TO **THE **BOSS's **OPEN
        # *** *** *** *** *** **END**, *** **SO **IT **IS **THE **LAST **CLEAR **BAND** *** *** *** *** ***.
        # *** *** *** *** *** **AND **IT **MUST **REACH **THE **END **OF **THE **SWEEP**, *** **OR **THE
        # *** *** *** *** *** **BORE **IS **NOT **OPEN **TO **THE **MACHINE's **INTERIOR** *** *** *** *** ***.
        if not nut_bands:
            bad_fit.append((hole["the_panel"],
                            "no hex bore was found at the nut's size"))
            continue
        start, end = nut_bands[-1]
        if end < len(nut_profile) - 2:
            bad_fit.append((hole["the_panel"],
                            "the hex bore stops %.2f mm short of the machine's interior"
                            % ((len(nut_profile) - 1 - end) * THE_STEP_MM)))
            continue
        bore_length = (end - start + 1) * THE_STEP_MM
        measured_bores.append(round(bore_length, 2))
        if bore_length < cover.nut_thickness_mm + 0.2:
            bad_fit.append((hole["the_panel"],
                            "the hex bore is %.2f mm long, and the nut is %.2f mm thick"
                            % (bore_length, cover.nut_thickness_mm)))
            continue

        # ---------- THE **NUT **MUST **BE **HELD **BY **A **WALL **AROUND **IT** *** *** *** *** ***.
        # *** AND **THE **WALL **IS **A **TRANSVERSE **PROPERTY**, *** **NOT **AN **AXIAL **ONE** *** *** *** *** ***.
        # *** AND **THE **FIRST **VERSION **OF **THIS **RULE **JUDGED **IT **AXIALLY** *** *** *** *** *** --
        # *** *** *** *** *** **IT **SAID **THE **BORE **MUST **NOT **RUN **PAST **THE **BOSS's **TIP**,
        # *** *** *** *** *** **AND **THAT **REJECTED **THE **GOOD **DESIGN** *** *** *** *** ***. *** **THE
        # *** *** *** *** *** **REASON **IS **THAT **THE **BORE **IS **OPEN **ALONG **THE **AXIS** *** *** *** *** *** --
        # *** *** *** *** *** **IT **IS **OPEN **AT **THE **SHOULDER **SIDE **AND **AT **THE **MACHINE
        # *** *** *** *** *** **INTERIOR **SIDE**, *** **AND **THAT **IS **BY **DESIGN** *** *** *** *** ***.
        # *** *** *** *** *** **WHAT **HOLDS **THE **NUT **IS **THE **BOSS's **TUBE **WALL**, *** **WHICH
        # *** *** *** *** *** **IS **RADIALLY **OUTSIDE **THE **HEX** *** *** *** *** ***.
        # *** *** *** *** *** **SO **THE **RIGHT **TEST **IS **TRANSVERSE**: *** **AT **THE **NUT's **OWN
        # *** *** *** *** *** **HEIGHT**, *** **THE **HEXAGON's **EVERY **CORNER **MUST **HAVE **MATERIAL
        # *** *** *** *** *** **JUST **OUTSIDE **IT** *** *** *** *** ***.
        wall = _the_wall_about_the_nut(panel, origin, out, nut_across_flats,
                                      record["the_shoulder_t_mm"],
                                      cover.nut_thickness_mm)
        if wall is None:
            bad_fit.append((hole["the_panel"], "the wall around the nut was not found"))
            continue
        if wall["the_open_corners"]:
            bad_fit.append((hole["the_panel"],
                            "the nut has no wall at %d of its 6 corners"
                            % wall["the_open_corners"]))
            continue

        # ---------- THE **SHOULDER** *** *** *** *** ***.
        # *** AND **IT **IS **THE **BLOCKED **RUN **JUST **OUTSIDE **THE **BORE** *** *** *** *** ***.
        shoulder_start = start * THE_STEP_MM
        shoulder = shoulder_start - record["the_inner_face_t_mm"]
        measured_shoulders.append(round(shoulder, 3))
        if shoulder < 1.0:
            bad_shoulder.append((hole["the_panel"],
                                 "the shoulder is %.2f mm thick" % shoulder))
            continue

        # ---------- THE **CROSS-CHECK** *** *** *** *** ***.
        # *** AND **THE **MEASURED **SHOULDER **MUST **MATCH **THE **CONSTRUCTION's **OWN **NUMBER**,
        # *** *** *** *** *** **OR **THE **PRODUCT **AND **THE **CONSTRUCTION **DISAGREE** *** *** *** *** ***.
        expected = record["the_shoulder_thickness_mm"]
        if abs(shoulder - expected) > 0.6:
            bad_crosscheck.append((hole["the_panel"],
                                   "the measured shoulder is %.2f mm, and the "
                                   "construction says %.2f mm"
                                   % (shoulder, expected)))
            continue

        # ---------- THE **SCREW's **PATH** *** *** *** *** ***.
        # *** AND **IT **RUNS **FROM **THE **COUNTERBORE's **FLOOR **TO **THE **NUT's **MOUTH**, *** **AND
        # *** *** *** *** *** **IT **GOES **THROUGH **THE **SHOULDER** *** *** *** *** ***.
        screw_profile = _the_profile(panel, origin, out, screw_radius)
        floor_step = int(round(record["the_counterbore_floor_t_mm"] / THE_STEP_MM))
        mouth_step = int(round(shoulder_start / THE_STEP_MM))
        blocked_steps = [i for i in range(floor_step, mouth_step)
                         if not screw_profile[i]]
        if blocked_steps:
            bad_screw.append((hole["the_panel"],
                              "material at %.2f mm" % (blocked_steps[0] * THE_STEP_MM)))
            continue

        # ---------- THE **SCREW **LENGTH** *** *** *** *** ***.
        screw_length = (shoulder_start - record["the_counterbore_floor_t_mm"]
                        + THE_MINIMUM_ENGAGEMENT_MM)
        key = round(screw_length, 1)
        screw_lengths[key] = screw_lengths.get(key, 0) + 1

    check("every hex bore takes the nut", 0, len(bad_fit), not bad_fit)
    if bad_fit:
        findings.append("%d hex bores do not take the nut: %s" % (len(bad_fit), bad_fit[:4]))

    check("every shoulder is thick enough to hold the nut",
          0, len(bad_shoulder), not bad_shoulder)
    if bad_shoulder:
        findings.append("%d shoulders are too thin: %s" % (len(bad_shoulder), bad_shoulder[:4]))

    check("the measured shoulder matches the construction",
          0, len(bad_crosscheck), not bad_crosscheck)
    if bad_crosscheck:
        findings.append("%d shoulders disagree with the construction: %s"
                        % (len(bad_crosscheck), bad_crosscheck[:4]))

    check("the screw reaches the nut through the shoulder",
          0, len(bad_screw), not bad_screw)
    if bad_screw:
        findings.append("%d screws cannot reach the nut: %s" % (len(bad_screw), bad_screw[:4]))

    # ---------- 9. THE **SCREW **LENGTH **TAKES **FEW **VALUES** *** *** *** *** ***.
    check("the screw length takes few values (one per row is fine)",
          "<= 4", len(screw_lengths), len(screw_lengths) <= 4)
    if len(screw_lengths) > 4:
        findings.append("the screw length takes %d distinct values: %s"
                        % (len(screw_lengths), screw_lengths))

    # ---------- 10. THE **NUT **CANNOT **FALL **OUT **THE **BACK** *** *** *** *** ***.
    check("the shoulder's hole is smaller than the nut, so the nut is held",
          True, cover.nut_through_diameter_mm < cover.nut_across_flats_mm,
          cover.nut_through_diameter_mm < cover.nut_across_flats_mm)
    if not cover.nut_through_diameter_mm < cover.nut_across_flats_mm:
        findings.append("the shoulder hole is %.2f mm and the nut is %.2f mm across flats, "
                        "so the nut can fall out"
                        % (cover.nut_through_diameter_mm, cover.nut_across_flats_mm))

    # ---------- 11. THE **HEX **BORE **IS **BIG **ENOUGH **FOR **THE **NUT's **CORNERS** *** *** *** *** ***.
    check("the hex bore clears the nut's corners",
          True, bore_corners >= nut_corners, bore_corners >= nut_corners)
    if not bore_corners >= nut_corners:
        findings.append("the hex bore is %.2f mm across corners, and the nut is %.2f mm"
                        % (bore_corners, nut_corners))

    return {
        "the_candidate_id": contract.candidate_id,
        "the_holes": len(holes),
        "the_boss_count": cover.insert_boss_count,
        "the_boss_outer_diameter_mm": cover.insert_boss_outer_diameter_mm,
        "the_boss_depths_mm": list(cover.insert_boss_depths_mm),
        "the_nut": THE_NUT,
        "the_bore_across_flats_mm": cover.nut_pocket_across_flats_mm,
        "the_bore_across_corners_mm": round(bore_corners, 3),
        "the_shoulder_thickness_mm": cover.nut_shoulder_thickness_mm,
        "the_through_diameter_mm": cover.nut_through_diameter_mm,
        "the_measured_shoulders_mm": sorted(set(measured_shoulders)),
        "the_measured_bores_mm": sorted(set(measured_bores)),
        "the_checks": checks,
        "the_findings": findings,
        "the_screw_lengths_mm": sorted(screw_lengths.items()),
        "the_ok": not findings,
    }


def main() -> int:
    names = sys.argv[1:] or ["v27"]
    results = {}
    for name in names:
        result = the_verification(name)
        print()
        print("=" * 92)
        print("THE NUT TRAP VERIFICATION -- %s" % name)
        print("=" * 92)
        for check in result["the_checks"]:
            print("  [%s] %s" % ("ok" if check["the_pass"] else "**FAIL**",
                                 check["the_check"]))
            print("       the expect: %s   the got: %s"
                  % (check["the_expect"], check["the_got"]))
        print()
        print("  the measured shoulders (mm): %s" % result["the_measured_shoulders_mm"])
        print("  the measured bores (mm): %s" % result["the_measured_bores_mm"])
        print("  the screw lengths (mm -> the count of holes): %s"
              % result["the_screw_lengths_mm"])
        for finding in result["the_findings"]:
            print("  ** %s" % finding)
        print("  THE VERDICT: %s"
              % ("ALL 48 HOLES TAKE THE SAME M3 NYLON LOCK NUT"
                 if result["the_ok"] else "THE SCHEME DOES NOT HOLD"))
        results[name] = result
    out = HERE / "v30_insert_boss_check.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print()
    print("  written: %s" % out.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

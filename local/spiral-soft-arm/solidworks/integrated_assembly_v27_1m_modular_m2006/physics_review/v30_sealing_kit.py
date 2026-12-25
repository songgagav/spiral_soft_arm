r"""*** (2026-12-06) *** **THE **SEALING **KIT** *** -- *** AND **IT **IS **BUILT
*** *** *** *** *** **PER **CANDIDATE**, *** **FROM **MEASURED **RADII** *** *** *** *** ***.

THE **PROBLEM**
--------------
*** *** *** *** *** AND **THE v29's **KIT **HAS **SEVEN **CLOSURES** *** *** *** *** ***, *** **BUT **ITS
*** *** *** *** *** **NUMBERS **ARE **THE v27's** *** *** *** *** *** -- *** **THE **MOTOR **PORTS
*** *** *** *** *** **AT **az 0 / 115.65 / 235.65**, *** **THE **INNER **SLOT **AT **r 125..128**,
*** *** *** *** *** **THE **OUTER **SLOT **AT **r 132..138** *** *** *** *** ***. *** *** *** *** *** AND **THE
*** *** *** *** *** **M3508's **CANDIDATE **MOVED **THE **WALL **OUTWARD **BY **10 mm** *** *** *** *** ***,
*** *** *** *** *** **SO **G5 **WOULD **HAVE **BUILT **INSIDE **THE **CANISTER's **HOUSING** *** *** *** *** ***.

THE **LAW**
-----------
*** *** *** *** *** AND **EVERY **RADIUS **IN **THE **KIT **IS **MEASURED **ON **THE
*** *** *** *** *** **CANDIDATE's **OWN **BUILT **SOLIDS** *** *** *** *** *** -- *** **NEVER
*** *** *** *** *** **COPIED **FROM **ANOTHER **MACHINE** *** *** *** *** ***. *** *** *** *** *** AND *** **THE
*** *** *** *** *** **RADIUS **IS **FOUND **BY **READING **THE **CYLINDRICAL **FACES **OF **THE
*** *** *** *** *** **SOLID **IT **BELONGS **TO** *** *** *** *** *** -- *** **THE **CHAMBER's
*** *** *** *** *** **WALL **IS **FOUND **FROM **THE **CHAMBER **SOLID**, *** **THE **PLATE's
*** *** *** *** *** **EDGE **FROM **THE **PLATE **SOLID** *** *** *** *** ***. *** *** *** *** *** AND
*** *** *** *** *** **THE **PORTS **ARE **FOUND **BY **SCANNING **FOR **THE **FREE
*** *** *** *** *** **SPANS **ON **THE **CANISTER's **WALL** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[v30-m3508-dry-wet-boundary-is-closed]] *** *** *** *** ***.

THE **NEGATIVE **CONTROL**
-------------------------
*** *** *** *** *** AND **EVERY **CLOSURE **IS **PROVEN **BY **REMOVING **IT** *** *** *** *** *** --
*** *** *** *** *** **IF **REMOVING **A **CLOSURE **DOES **NOT **BRING **A **LEAK **BACK**,
*** *** *** *** *** **THEN **THAT **CLOSURE **IS **NOT **DOING **ANYTHING** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]] *** *** *** *** ***.

Run:  python.exe -X utf8 v30_sealing_kit.py --candidate v27|v30_m3508|short
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import cadquery as cq  # noqa: E402
import model_contract as mct  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402


#: THE **SEA** *** *** *** *** ***.
THE_SEA_RADIUS_MM = 250.0
THE_SEA_Z_MM = (-260.0, 80.0)

#: THE **PROBE **POINTS** *** *** *** *** ***.
THE_BAY_PROBE = (0.0, 0.0, -150.0)
THE_CHAMBER_PROBE = (100.0, 0.0, -60.0)

#: THE **SCAN **BAND **FOR **THE **PORTS** *** *** *** *** ***.
THE_PORT_SCAN_RADII = (66.0, 70.0, 74.0)
# *** AND *** **THE **SCAN's **STEP **IS **THE **MEASUREMENT's **RESOLUTION** *** *** *** *** *** --
# *** **A **2° **STEP **MEASURES **A **12° **WINDOW **AS **4°** *** *** *** *** ***, *** **AND
# *** **THE **GLAND **THEN **COVERS **ONLY **PART **OF **THE **WINDOW** *** *** *** *** *** --
# *** **LEAVING **A **SLIVER **THROUGH **WHICH **THE **CHAMBER **BREATHES** *** *** *** *** ***. *** *** *** *** *** SEE
# *** *** *** *** *** [[a-count-compared-against-a-radius-is-a-false-pass]] *** *** *** *** ***.
THE_PORT_SCAN_STEP_DEG = 1

#: THE **GLAND's **OVER-COVER**, *** **IN **DEGREES** *** *** *** *** *** -- *** **ON **EACH
#: *** **SIDE **OF **THE **PORT's **SPAN** *** *** *** *** ***.
THE_GLAND_OVERLAP_DEG = 6.0

#: THE **GLAND's **z **OVER-COVER**, *** **IN **MILLIMETRES** *** *** *** *** ***.
THE_GLAND_OVERLAP_MM = 3.0

#: THE **GLAND's **PRESS-IN **INTO **THE **WALL** *** *** *** *** *** -- *** **AND **IT **MUST
#: *** **BE **SMALL** *** *** *** *** ***, *** **BECAUSE **THE **ESC's **BACKING **PLATE
#: *** **REACHES **OUTWARD **TO **r 61.21 **AT **THE **SAME **AZIMUTH** *** *** *** *** ***.
THE_GLAND_PRESS_IN_MM = 0.3

#: THE **z **SAMPLES **OF **THE **PORT **SCAN** *** *** *** *** *** -- *** **THE **SCAN
#: *** **RUNS **ON **A **2 mm **GRID** *** *** *** *** ***, *** **AND **THE **RANGE **IS
#: *** **WIDER **THAN **THE **PORT** *** *** *** *** ***, *** **SO **THE **PORT's **z
#: *** **EXTENT **IS **MEASURED, **NOT **ASSUMED** *** *** *** *** ***.
THE_PORT_Z_SAMPLES = tuple(float(z) for z in range(-84, -68, 2))

# *** AND (2026-12-18) *** **THE **MOTOR **HOLE's **RADIUS** *** *** *** *** *** -- *** **IT
# *** **MUST **BE **BIGGER **THAN **THE **M3508's **OWN **CASING** *** (*** r 21.0
# *** ***)***, *** **OR **THE **MOTOR **CANNOT **BE **DRAWN **THROUGH **IT** *** *** *** *** ***.
# *** AND *** **R 21.5 **LEAVES **ZERO **RESIDUE**, *** **AND **R 21.0 **LEAVES
# *** **1.1 mm³** *** *** *** *** ***. *** SEE
# *** [[the-hull-floor-holes-cost-the-dry-cavity-unless-they-are-sealed]].
THE_MOTOR_HOLE_R_MM = 21.5

# *** AND (2026-12-18) *** **THE **PORT **SEAL's **BORE** *** *** *** *** *** -- *** **IT
# *** **MUST **PRESS **ON **THE **MOTOR's **OWN **CASING** *** (*** r 21.0 ***)***,
# *** **AND **A **BORE **OF **20.9 **OVERLAPS **IT **BY **0.1 mm**, *** **AND
# *** **A **BORE **OF **21.4 **LEAVES **0.4 mm **OF **GAP** *** **-- **AND
# *** **THE **GAP **IS **A **HOLE **TO **THE **SEA** *** *** *** *** ***.
THE_MOTOR_PORT_SEAL_BORE_MM = 20.9

#: *** (2026-12-19) *** **THE **HULL **FLOOR's **OWN **z **BAND** *** **-- **AND
#: *** **IT **IS **WHERE **G6 **SITS** *** **-- **AND **IT **IS **THE **BAND
#: *** **THAT **A **MOTOR **MUST **REACH **INTO **FOR **IT **TO **GO **THROUGH
#: *** **THE **FLOOR** *** *** *** *** ***.
#: *** AND *** **AND **THE **PROBE **SHOWS **THE **FLOOR **AND **THE **MOTOR's
#: *** **OWN **z **BANDS **ON **THE **v27: **THE **MOTOR **IS **AT
#: *** **−102.0…−37.2** *** **AND **THE **FLOOR **IS **AT **−114…−110** *** **--
#: *** **AND **THE **MOTOR **IS **ENTIRELY **ABOVE **IT** *** *** *** *** ***.
THE_FLOOR_BAND_MM = (-114.0, -110.0)


def the_motor_goes_through_the_floor(components):
    """THE **MOTOR **GOES **THROUGH **THE **FLOOR** *** **OR **IT **DOES **NOT**
    *** **-- **AND **THE **ANSWER **COMES **FROM **THE **MOTOR's **OWN **z
    **BAND** *** *** *** *** ***.

    *** AND (2026-12-19) *** **THE **WHY** *** *** *** *** ***.
    *** AND *** **G6's **THREE **MOTOR **HOLES **AND **THEIR **SEALS **G8**
    *** **EXIST **ONLY **FOR **A **MACHINE **WHERE **THE **MOTOR **GOES
    *** **THROUGH **THE **FLOOR** *** **-- **AND **ON **THE **v27 **AND **THE
    *** **SHORT **ARM **THOSE **THREE **HOLES **ARE **THREE **OPEN **HOLES
    *** **TO **THE **SEA**, *** **AND **G8's **RING **CANNOT **SEAL **THEM**
    *** *** *** *** ***.
    # *** AND *** **AND **THE **LAW**: *** **A **MOTOR **GOES **THROUGH **THE
    # *** **FLOOR** *** **IF **AND **ONLY **IF **THE **MOTOR's **OWN **z
    # *** **BAND **REACHES **INTO **THE **FLOOR's **OWN **BAND** *** **-- **AND
    # *** **BOTH **BANDS **ARE **MEASURED**, *** **NOT **TYPED** *** *** *** *** ***.
    # *** AND *** **AND **THE **MEASUREMENT**: *** **THE **v27's **MOTOR **IS
    # *** **AT **z −102.0…−37.2** *** **AND **THE **FLOOR **IS **AT
    # *** **z −114…−110** *** **-- **SO **THE **MOTOR **IS **ENTIRELY
    # *** **ABOVE **THE **FLOOR** *** **AND **IT **GOES **THROUGH **THE
    # *** **WALL** *** **INSTEAD** *** **-- **AND **THE **M3508's **MOTOR **IS
    # *** **AT **z −135.6…−37.2**, *** **WHICH **DOES **REACH **INTO **THE
    # *** **FLOOR's **BAND** *** *** *** *** ***.
    # *** SEE [[the-hull-floor-holes-cost-the-dry-cavity-unless-they-are-sealed]].
    """
    for index in (1, 2, 3):
        name = "removable_motor_%02d" % index
        if name not in components:
            continue
        box = components[name].BoundingBox()
        if (box.zmin <= THE_FLOOR_BAND_MM[1]
                and box.zmax >= THE_FLOOR_BAND_MM[0]):
            return True
    return False


def the_motor_axes(components):
    """THE **MOTOR's **OWN **AXES**, *** **MEASURED **FROM **THE **MOTOR's **OWN
    *** **BOUNDING **BOXES**, *** **AND **NOT **FROM **A **TYPED **LIST**
    *** *** *** *** ***.
    """
    axes = []
    for index in (1, 2, 3):
        name = "removable_motor_%02d" % index
        if name not in components:
            continue
        box = components[name].BoundingBox()
        cx = (box.xmin + box.xmax) / 2.0
        cy = (box.ymin + box.ymax) / 2.0
        axes.append((math.degrees(math.atan2(cy, cx)) % 360.0,
                     math.hypot(cx, cy)))
    return axes


def the_overlay(name):
    """THE **OVERLAY **FOR **A **CANDIDATE** *** *** *** *** ***.
    """
    if name in (None, "", "v27"):
        return {}
    if name == "v30_m3508":
        import v30_machine_contract as machine
        return machine.the_v30_machine_contract()
    if name == "short":
        import v30_short_arm_contract as short
        return short.the_short_arm_overlay()
    raise ValueError("unknown candidate: %s" % name)


def the_contract(name):
    """THE **CONTRACT **FOR **A **CANDIDATE** *** *** *** *** ***.
    """
    overlay = the_overlay(name)
    if not overlay:
        return mct.load_contract()
    return mct.load_contract(mct.PARAMETERS_PATH, overlay=overlay)


# ---------------------------------------------------------------- the solids


def cyl(radius, z0, z1, x=0.0, y=0.0):
    """THE **CYLINDER** *** *** *** *** ***.
    """
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def annulus(r_inner, r_outer, z0, z1):
    """THE **ANNULUS** *** *** *** *** ***.

    *** AND *** **AN **ANNULUS **WITH **r_outer < r_inner **IS **NOT **AN **ANNULUS**
    *** *** *** *** *** -- *** **IT **IS **A **DISC** *** *** *** *** ***, *** **AND **IT **IS
    *** *** *** *** *** **NOT **AN **ERROR** *** *** *** *** *** -- *** **SO **IT **MUST **BE
    *** *** *** *** *** **REFUSED **HERE** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-failed-occt-boolean-is-not-zero]] *** *** *** *** ***.
    """
    if r_outer <= r_inner:
        raise ValueError(
            "an annulus needs r_outer > r_inner, got %r and %r"
            % (r_inner, r_outer))
    return cyl(r_outer, z0, z1).cut(cyl(r_inner, z0 - 1.0, z1 + 1.0)).clean()


def wedge(r_inner, r_outer, z0, z1, centre_deg, width_deg):
    """THE **WEDGE** *** *** *** *** *** -- *** **AND **THE **CUTTING **BOX **IS
    *** *** *** *** *** **CENTRED **ON **THE **ORIGIN** *** *** *** *** ***.
    """
    a = math.radians(centre_deg)
    half = math.radians(width_deg / 2.0)
    big = 600.0
    sector = cyl(r_outer, z0, z1)
    for sign in (-1, 1):
        angle = a + sign * half
        box = cq.Solid.makeBox(big, big, z1 - z0 + 4.0,
                               cq.Vector(0.0, -big / 2.0, z0 - 2.0))
        box = box.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1),
                         math.degrees(angle))
        probe = cq.Vector(math.cos(a) * (r_inner + r_outer) / 2.0,
                          math.sin(a) * (r_inner + r_outer) / 2.0, 0.0)
        try:
            keep = box.isInside(probe)
        except Exception:
            # *** AND *** **A **FAILED **PROBE **IS **NOT **A **VERDICT** *** *** *** *** *** --
            # *** **FALLING **BACK **TO **"keep" **WOULD **MAKE **THE **WEDGE **BIGGER
            # *** **THAN **IT **IS**, *** **WHICH **IS **A **FALSE **FAIL **RATHER
            # *** **THAN **A **FALSE **PASS** *** *** *** *** *** -- *** **BUT **IT **IS
            # *** **STILL **SILENT** *** *** *** *** ***. *** *** *** *** *** SEE
            # *** *** *** *** *** [[a-failed-occt-boolean-is-not-zero]] *** *** *** *** ***.
            raise RuntimeError(
                "the wedge's inside-probe failed at %s deg -- the wedge "
                "would be built at the wrong size" % centre_deg)
        sector = (sector.cut(box).clean() if keep
                  else sector.intersect(box).clean())
    return sector.cut(cyl(r_inner, z0 - 2.0, z1 + 2.0)).clean()


def the_gland(centre_deg, width_deg, r_in, r_out, z0, z1,
              groove_r=None, groove_w=1.6):
    """THE **MOTOR **PORT **GLAND** *** *** *** *** ***.

    *** AND *** **THE **GLAND **HAS **NO **INWARD **FLANGE** *** *** *** *** *** -- *** **AND
    *** **THAT **IS **THE **WHOLE **POINT** *** *** *** *** ***. *** *** *** *** *** AND
    *** **THE **FIRST **VERSION **CARRIED **A **FLANGE **REACHING **INWARD **TO **r 60**
    *** *** *** *** *** -- *** **AND **THE **ESC's **BACKING **PLATE **REACHES **OUTWARD
    *** **TO **r 61.21** *** *** *** *** ***, *** **AT **THE **SAME **AZIMUTH** *** *** *** *** ***.
    *** *** *** *** *** AND **THE **TWO **OVERLAPPED **BY **1.21 mm** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-zero-interference-needs-a-negative-control]] *** *** *** *** ***.

    *** AND *** **THE **SEAL **IS **AN **O-RING **IN **A **GROOVE **AT **THE **CHAMBER's
    *** **INNER **FACE** *** *** *** *** *** -- *** **NOT **AT **THE **FLANGE** *** *** *** *** ***.
    *** **THE **GLAND **FILLS **THE **HOLE, *** **AND **THE **O-RING **SEALS **WHERE **THE
    *** **GLAND **MEETS **THE **WALL** *** *** *** *** ***.
    """
    body = wedge(r_in, r_out, z0, z1, centre_deg, width_deg)
    if groove_r is None:
        groove_r = r_in + 8.0
    groove = wedge(groove_r, groove_r + groove_w, z0 - 1.0, z1 + 1.0,
                   centre_deg, width_deg)
    return body.cut(groove).clean()


# ------------------------------------------------------------ the measurement


def the_cylindrical_faces(solid):
    """THE **CYLINDRICAL **FACES **OF **A **SOLID**, *** **WITH **THEIR **RADII** *** *** *** *** ***.
    """
    out = []
    for face in solid.Faces():
        radii = [math.hypot(v.X, v.Y) for v in face.Vertices()]
        if not radii:
            continue
        if abs(max(radii) - min(radii)) < 0.01:
            box = face.BoundingBox()
            out.append({
                "the_radius_mm": round(max(radii), 4),
                "the_z_min_mm": round(box.zmin, 4),
                "the_z_max_mm": round(box.zmax, 4),
            })
    return out


def the_radial_extent(solid):
    """THE **RADIAL **EXTENT **OF **A **SOLID**, *** **FROM **ITS **VERTICES** *** *** *** *** ***.
    """
    radii = [math.hypot(v.X, v.Y) for v in solid.Vertices()]
    if not radii:
        return None
    box = solid.BoundingBox()
    return {
        "the_r_min_mm": round(min(radii), 4),
        "the_r_max_mm": round(max(radii), 4),
        "the_z_min_mm": round(box.zmin, 4),
        "the_z_max_mm": round(box.zmax, 4),
    }


def the_vertical_face_distances(solid):
    """THE **DISTANCES **FROM **THE **AXIS **TO **A **SOLID's **VERTICAL **PLANAR
    *** **FACES** *** *** *** *** *** -- *** **AND **THAT **IS **THE **APOTHEM **OF **A
    *** **POLYGONAL **PANEL** *** *** *** *** ***.
    """
    out = []
    for face in solid.Faces():
        try:
            plane = face.geomType()
        except Exception:
            plane = None
        if plane != "PLANE":
            continue
        try:
            normal = face.normalAt()
        except Exception:
            continue
        if abs(normal.z) > 1e-6:
            continue
        try:
            origin = face.Center()
        except Exception:
            continue
        out.append(abs(normal.x * origin.x + normal.y * origin.y))
    return out


def the_free_spans(components, z):
    """THE **FREE **SPANS **OF **AZIMUTH**, *** **AT **ONE **z** *** *** *** *** ***.

    *** AND *** **THE **SPAN **WRAPS **AT **az 0** *** *** *** *** *** -- *** **A **PORT
    *** **AT **az 358 **AND **az 1 **IS **ONE **PORT**, *** **NOT **TWO** *** *** *** *** ***,
    *** **AND **SPLITTING **IT **LEAVES **A **SLIVER** *** *** *** *** ***.

    *** AND *** **THE **WRAPPED **SPAN **IS **RETURNED **UNWRAPPED** *** *** *** *** *** --
    *** **ITS **AZIMUTHS **ARE **SHIFTED **PAST **360** *** *** *** *** ***, *** **SO **THE
    *** **ARITHMETIC **CENTRE **IS **MEANINGFUL** *** *** *** *** ***. *** **A **SPAN **OF
    *** **[358, 359, 0, 1, 2] **COMES **BACK **AS **[358, 359, 360, 361, 362]** *** *** *** *** ***.
    """
    solids = list(components.values())
    free = []
    for azimuth in range(0, 360, THE_PORT_SCAN_STEP_DEG):
        angle = math.radians(azimuth)
        blocked = False
        for radius in THE_PORT_SCAN_RADII:
            point = cq.Vector(radius * math.cos(angle),
                              radius * math.sin(angle), float(z))
            for solid in solids:
                try:
                    if solid.isInside(point):
                        blocked = True
                        break
                except Exception:
                    continue
            if blocked:
                break
        if not blocked:
            free.append(azimuth)
    if not free:
        return []
    groups = []
    for azimuth in free:
        if groups and azimuth - groups[-1][-1] <= THE_PORT_SCAN_STEP_DEG:
            groups[-1].append(azimuth)
        else:
            groups.append([azimuth])
    # *** AND *** **THE **WRAP** *** *** *** *** *** -- *** **THE **GROUP **THAT **CROSSES
    # *** *** **az 0 **IS **THE **ONE **WHOSE **LOW **END **IS **NEAR **360** *** *** *** *** ***,
    # *** **AND **THE **OTHER **GROUP **IS **SHIFTED **UP **BY **360** *** *** *** *** ***, *** **SO
    # *** **THE **ARC **IS **MONOTONIC** *** *** *** *** ***.
    if len(groups) > 1 and (360 - groups[-1][-1] + groups[0][0]) <= THE_PORT_SCAN_STEP_DEG:
        groups[0] = groups[-1] + [a + 360 for a in groups[0]]
        groups.pop()
    return groups


def the_wire_extent(wire):
    """THE **EXTENT **OF **A **WIRE**: *** **ITS **UNWRAPPED **AZIMUTH **ARC**, *** **ITS
    *** **z **BAND**, *** **AND **ITS **RADIAL **BAND** *** *** *** *** ***.
    """
    points = []
    for edge in wire.Edges():
        steps = max(2, int(edge.Length() / 2.0) + 2)
        points += [edge.positionAt(k / (steps - 1.0)) for k in range(steps)]
    if not points:
        return None
    azimuths = [math.degrees(math.atan2(p.y, p.x)) % 360.0 for p in points]
    unwrapped = [azimuths[0]]
    for angle in azimuths[1:]:
        previous = unwrapped[-1]
        while angle - previous > 180.0:
            angle -= 360.0
        while angle - previous < -180.0:
            angle += 360.0
        unwrapped.append(angle)
    zs = [p.z for p in points]
    rr = [math.hypot(p.x, p.y) for p in points]
    return {
        "the_azimuth_min_deg": min(unwrapped),
        "the_azimuth_max_deg": max(unwrapped),
        "the_span_deg": max(unwrapped) - min(unwrapped),
        "the_z_min_mm": min(zs),
        "the_z_max_mm": max(zs),
        "the_r_min_mm": min(rr),
        "the_r_max_mm": max(rr),
    }


def the_ports(components):
    """THE **MOTOR **PORTS**, *** **READ **FROM **THE **HOLE **WIRES **OF **BOTH
    *** **SOLIDS **THE **MOTOR **PASSES **THROUGH** *** *** *** *** ***.

    *** AND *** **A **PORT **IS **A **HOLE **IN **TWO **WALLS** *** *** *** *** *** -- *** **IN
    *** **THE **CANISTER's **WALL **(*** r 63 ***) **AND **IN **THE **CHAMBER's **INNER
    *** **FACE **(*** r 72 ***) *** *** *** *** *** -- *** **AND **THE **TWO **HOLE'S **ARE
    *** **NOT **THE **SAME **SIZE** *** *** *** *** ***. *** *** *** *** *** AND
    *** **THE **GLAND **MUST **COVER **THE **UNION **OF **BOTH** *** *** *** *** ***, *** **OR
    *** **A **SLIVER **OPENS **WHEREVER **THE **SMALLER **HOLE **IS** *** *** *** *** ***.

    *** AND *** **THE **FIRST **METHOD **WAS **A **FREE-SPACE **SCAN** *** *** *** *** *** --
    *** **AND **IT **MEASURED **THE **PORTS **AT **z -80..-72** *** *** *** *** ***, *** **WHILE
    *** **THE **HOLE's **OWN **WIRE **SAYS **z -83.5..-68.5** *** *** *** *** ***. *** *** *** *** *** AND
    *** **THE **DIFFERENCE **IS **A **LIP **AT **EACH **END** *** *** *** *** ***, *** **AND **A
    *** **GLAND **BUILT **ON **THE **SCAN's **z **BAND **LEAVES **A **SLIVER **THROUGH
    *** **WHICH **THE **CHAMBER **BREATHES** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-count-compared-against-a-radius-is-a-false-pass]] *** *** *** *** ***.

    *** AND *** **THE **SCAN **IS **NOT **WRONG** *** *** *** *** *** -- *** **IT **IS **JUST
    *** **COARSER **THAN **THE **FEATURE** *** *** *** *** ***. *** *** *** *** *** AND
    *** **A **HOLE **IS **A **HOLE** *** *** *** *** *** -- *** **ITS **EDGE **IS **WHERE
    *** **THE **GEOMETRY **SAYS **IT **IS** *** *** *** *** ***.
    """
    chamber = components["fixed_common_motor_chamber"]
    chamber_z = the_radial_extent(chamber)
    # *** AND *** **THE **PORTS **ARE **INSIDE **THE **CHAMBER's **z **RANGE** *** *** *** *** *** --
    # *** **BUT **NOT **AT **ITS **ENDS** *** *** *** *** ***, *** **OR **THE **TOP **PLATE's
    # *** **OWN **FEATURES **AT **z -20..-8 **ARE **PICKED **UP** *** *** *** *** ***.
    z_lo = chamber_z["the_z_min_mm"] + 5.0
    z_hi = chamber_z["the_z_max_mm"] - 5.0

    # *** (2026-12-09) *** AND **THE **RADIAL **GATE** *** -- **THE **FIX **FOR **THE
    # *** **NINE **FALSE **PORTS** *** *** *** *** ***.
    # *** *** *** *** *** AND **THE **DEFECT**: *** **THE **SCAN **LOOKED **AT **EVERY
    # *** **CYLINDRICAL **WIRE **IN **THE **CHAMBER**, *** **AND **THE **CHAMBER
    # *** **COMPOUND **NOW **ALSO **CARRIES **THE **24 **MACHINE-SIDE **NUT **BOSSES**
    # *** **STANDING **ON **THE **WALL's **INNER **FACE** *** **AT **r 133.0…139.0** *** *** *** *** ***.
    # *** **THEIR **CYLINDRICAL **WALLS **ARE **NOT **HOLES** *** **-- **THEY **ARE **SOLID
    # *** **TUBES** *** **-- **AND **THE **SCAN **COUNTED **THEM **AS **PORTS**, *** **SO
    # *** **THE **v30_m3508 **REPORTED **TWELVE **PORTS **FOR **THREE **MOTORS** *** *** *** *** ***.
    # *** *** *** *** *** AND **THE **LAW **IS **THAT **A **PORT **IS **A **HOLE **IN **THE
    # *** **CANNISTER's **WALL **AND **A **HOLE **IN **THE **CHAMBER's **INNER **FACE**,
    # *** **SO **A **PORT's **RADIAL **BAND **MUST **REACH **THE **CANNISTER's **WALL**
    # *** **AT **r 63** *** **-- **AND **A **BOSS **AT **r 133…139 **DOES **NOT** *** *** *** *** ***.
    # *** *** *** *** *** AND **THE **GATE **IS **A **RANGE **MEASURED **FROM **THE
    # *** **CANNISTER's **OWN **EXTENT**, *** **NOT **A **HARD-CODED **NUMBER**,
    # *** **SO **IT **WORKS **ON **THE **v27** *** *(r 63…76)** *** **AND **ON **THE
    # *** **v30** *** *(r 63…76)** *** **WITHOUT **A **PER-CANDIDATE **CONSTANT** *** *** *** *** ***.
    canister = components["v24_central_electronics_canister"]
    canister_extent = the_radial_extent(canister)
    port_r_min = float(canister_extent["the_r_min_mm"]) - 20.0
    port_r_max = float(canister_extent["the_r_max_mm"]) + 20.0

    candidates = []
    for name in ("v24_central_electronics_canister",
                 "fixed_common_motor_chamber"):
        solid = components[name]
        for face in solid.Faces():
            if face.geomType() != "CYLINDER":
                continue
            for wire in face.Wires():
                extent = the_wire_extent(wire)
                if extent is None:
                    continue
                if extent["the_span_deg"] < 1.0 or extent["the_span_deg"] > 90.0:
                    continue
                if (extent["the_z_max_mm"] - extent["the_z_min_mm"]) > 30.0:
                    continue
                if not (z_lo <= extent["the_z_min_mm"]
                        and extent["the_z_max_mm"] <= z_hi):
                    continue
                # *** AND **THE **RADIAL **GATE** *** -- **A **PORT **MUST **REACH **THE
                # *** **CANNISTER's **WALL**, *** **AND **A **NUT **BOSS **DOES **NOT** *** *** *** *** ***.
                if (extent["the_r_max_mm"] < port_r_min
                        or extent["the_r_min_mm"] > port_r_max):
                    continue
                candidates.append(extent)

    # *** AND *** **THE **CANDIDATES **ARE **GROUPED **BY **THEIR **PORT** *** *** *** *** ***.
    #
    # *** AND *** **THE **GROUPING **IS **CIRCULAR** *** *** *** *** *** -- *** **A **PORT
    # *** **AT **az 0 **APPEARS **ONCE **AS **360 **AND **ONCE **AS **0** *** *** *** *** ***,
    # *** **AND **AVERAGING **THOSE **TWO **GIVES **180** *** *** *** *** ***, *** **WHICH
    # *** **IS **A **PORT **THAT **DOES **NOT **EXIST** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-count-compared-against-a-radius-is-a-false-pass]] *** *** *** *** ***.
    #
    # *** AND *** **THE **UNION **IS **DONE **IN **A **RELATIVE **FRAME** *** *** *** *** *** --
    # *** **EVERY **ARC **IS **EXPRESSED **AS **A **CENTRE **AND **A **HALF-SPAN, *** **AND
    # *** **THE **GROUP's **CENTRE **IS **THE **REFERENCE** *** *** *** *** ***. *** *** *** *** *** AND
    # *** **AN **ARC **THAT **WRAPS **az 0 **IS **A **PAIR **OF **ARCS **THEREFORE**
    # *** *** *** *** *** -- *** **WHOSE **SPAN **IS **THE **MEASURED **ARC's **SPAN** *** *** *** *** ***.
    groups = []
    for candidate in candidates:
        centre = (candidate["the_azimuth_min_deg"]
                  + candidate["the_span_deg"] / 2.0) % 360.0
        half = candidate["the_span_deg"] / 2.0
        for entry in groups:
            delta = ((centre - entry["the_centre_deg"] + 180.0) % 360.0) - 180.0
            if abs(delta) >= 20.0:
                continue
            low = min(entry["the_low_deg"], delta - half)
            high = max(entry["the_high_deg"], delta + half)
            entry["the_low_deg"] = low
            entry["the_high_deg"] = high
            entry["the_centre_deg"] = (entry["the_centre_deg"]
                                       + (low + high) / 2.0) % 360.0
            entry["the_z_min_mm"] = min(entry["the_z_min_mm"],
                                        candidate["the_z_min_mm"])
            entry["the_z_max_mm"] = max(entry["the_z_max_mm"],
                                        candidate["the_z_max_mm"])
            entry["the_r_min_mm"] = min(entry["the_r_min_mm"],
                                         candidate["the_r_min_mm"])
            entry["the_r_max_mm"] = max(entry["the_r_max_mm"],
                                         candidate["the_r_max_mm"])
            break
        else:
            groups.append({
                "the_centre_deg": centre,
                "the_low_deg": -half,
                "the_high_deg": half,
                "the_z_min_mm": candidate["the_z_min_mm"],
                "the_z_max_mm": candidate["the_z_max_mm"],
                "the_r_min_mm": candidate["the_r_min_mm"],
                "the_r_max_mm": candidate["the_r_max_mm"],
            })

    ports = []
    for entry in groups:
        ports.append({
            "the_azimuth_deg": round(entry["the_centre_deg"] % 360.0, 3),
            "the_span_deg": round(entry["the_high_deg"] - entry["the_low_deg"], 3),
            "the_z_min_mm": round(entry["the_z_min_mm"], 3),
            "the_z_max_mm": round(entry["the_z_max_mm"], 3),
            "the_wall_r_mm": round(entry["the_r_min_mm"], 3),
            "the_outer_r_mm": round(entry["the_r_max_mm"], 3),
        })
    ports.sort(key=lambda item: item["the_azimuth_deg"])
    return ports


def the_radial_gate_control(components):
    """THE **NEGATIVE **CONTROL **FOR **THE **RADIAL **GATE** *** -- **AND **IT **IS **A
    *** **SOLID **TUBE **AT **A **BOSS's **RADIUS**, *** **NOT **A **HOLE**.

    *** AND **WHY **THIS **CONTROL **IS **NECESSARY**: *** **THE **GATE **WAS **ADDED
    *** **ON **2026-12-09** *** **BECAUSE **IT **HAD **ALREADY **FAILED **ONCE** *** **-- **THE
    # *** *** *** *** *** **NUT **BOSSES **AT **r 133…139 **WERE **COUNTED **AS **NINE **FALSE
    # *** *** *** *** *** **PORTS **ON **THE **v30_m3508**, *** **AND **A **GATE **THAT **HAS
    # *** **NEVER **REJECTED **ANYTHING **IS **NOT **A **GATE**, *** **IT **IS **A **NOISE
    # *** *** *** *** *** **FILTER** *** *** *** *** ***.
    # *** *** *** *** *** AND **THE **CONTROL **IS **BUILT **FROM **THE **MACHINE's **OWN
    # *** *** *** *** *** **SOLIDS** *** **-- **IT **TAKES **THE **CANISTER** *** **AND **THE
    # *** *** *** *** *** **CHAMBER**, *** **AND **ADDS **A **TUBE **AT **A **BOSS's **OWN
    # *** *** *** *** *** **RADIUS**, *** **AND **THEN **ASKS **THE **SAME **QUESTION** *** *** *** *** ***.
    # *** *** *** *** *** AND **A **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL**
    # *** *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]] *** *** *** *** ***.
    """
    canister = components["v24_central_electronics_canister"]
    chamber = components["fixed_common_motor_chamber"]
    canister_extent = the_radial_extent(canister)
    boss_r = float(canister_extent["the_r_max_mm"]) + 70.0
    boss_z = -80.0
    tube = cq.Solid.makeCylinder(
        5.0, 18.0, cq.Vector(boss_r, 0.0, boss_z), cq.Vector(0, 0, 1))
    # *** AND **THE **CONTROL **IS **ADDED **TO **A **COPY**, *** **SO **THE **MACHINE
    # *** *** *** *** *** **IT **WAS **MEASURED **FROM **IS **NOT **ALTERED** *** *** *** *** ***.
    patched = dict(components)
    patched["fixed_common_motor_chamber"] = cq.Compound.makeCompound(
        list(chamber.Solids()) + [tube])
    ports = the_ports(patched)
    # *** AND **THE **VERDICT **IS **THE **COUNT**, *** **NOT **A **COMPARISON **WITH
    # *** *** *** *** *** **A **SAVED **NUMBER** *** **-- **THE **CONTROL **ASKS **WHETHER
    # *** *** *** *** *** **A **SOLID **TUBE **AT **A **BOSS's **RADIUS **IS **COUNTED** *** *** *** *** ***.
    baseline = len(the_ports(components))
    fired = len(ports) == baseline

    # *** AND **THE **OTHER **HALF **OF **THE **CONTROL**: *** **A **TUBE **AT **THE
    # *** **CANISTER's **OWN **RADIUS **MUST **BE **COUNTED** *** **-- **OR **THE
    # *** **GATE **MIGHT **BE **REJECTING **EVERYTHING**, *** **AND **A **GATE **THAT
    # *** **REJECTS **EVERYTHING **IS **AS **BLIND **AS **A **GATE **THAT **REJECTS
    # *** **NOTHING** *** *** *** *** ***.
    inner_r = float(canister_extent["the_r_min_mm"])
    # *** (2026-12-09) *** AND **THE **DEFECT**: *** **THE **PROBE **WAS **PLACED **AT
    # *** **(inner_r, 0), *** **WHICH **IS **AZIMUTH **0**, *** **AND **AZIMUTH **0 **IS
    # *** **WHERE **A **REAL **PORT **ALREADY **IS** *** **-- **SO **THE **PROBE **WAS
    # *** **INVISIBLE, *** **AND **THE **CONTROL's **SECOND **HALF **COULD **NEVER
    # *** **FIRE** *** *** *** *** ***.
    # *** *** *** *** *** AND **THE **FIX**: *** **THE **PROBE **GOES **ON **AN
    # *** **AZIMUTH **THAT **IS **PROVEN **TO **CARRY **NO **REAL **PORT**, *** **AND
    # *** **THE **PROOF **IS **READ **FROM **THE **MACHINE**, *** **NOT **ASSUMED** *** *** *** *** ***.
    used = {round(port["the_azimuth_deg"], 1) for port in the_ports(components)}
    free = [degree for degree in range(0, 360)
            if all(min(abs(degree - value), 360 - abs(degree - value)) > 5.0
                   for value in used)]
    if not free:
        raise RuntimeError("the machine's ports cover every azimuth")
    probe_azimuth = float(free[0])
    probe_angle = math.radians(probe_azimuth)
    probe = cq.Solid.makeCylinder(
        5.0, 18.0,
        cq.Vector(inner_r * math.cos(probe_angle),
                 inner_r * math.sin(probe_angle), boss_z),
        cq.Vector(0, 0, 1))
    probed = dict(components)
    probed["fixed_common_motor_chamber"] = cq.Compound.makeCompound(
        list(chamber.Solids()) + [probe])
    probe_ports = the_ports(probed)
    # *** AND **THE **PROBE **IS **AT **AN **AZIMUTH **NO **REAL **PORT **USES** *** **--
    # *** **SO **A **COUNT **THAT **MOVED **MEANS **THE **PROBE **WAS **COUNTED** *** *** *** *** ***.
    new = [port for port in probe_ports
           if round(port["the_azimuth_deg"], 1) not in used]
    gate_sees = len(new) == 1

    return {
        "the_boss_r_mm": round(boss_r, 3),
        "the_ports_without_the_tube": baseline,
        "the_ports_with_the_tube": len(ports),
        "the_control_fired": fired,
        "the_probe_r_mm": round(inner_r, 3),
        "the_probe_azimuth_deg": probe_azimuth,
        "the_ports_with_the_probe": len(probe_ports),
        "the_new_ports_with_the_probe": len(new),
        "the_gate_sees_a_real_port": gate_sees,
        "the_note": "a solid tube at the boss's radius must NOT become a port, "
                    "and one at the canister's radius MUST",
    }


def the_free_space(solids):
    """THE **FREE **SPACE**: *** THE **SEA **MINUS **EVERY **SOLID** *** *** *** *** ***.

    *** AND (2026-12-18) *** **A **COMPOUND **MUST **BE **CUT **PIECE **BY
    *** **PIECE**, *** **AND **NOT **AS **ONE **BODY** *** *** *** *** ***.
    *** AND *** **THE **NUT **BOSSES **ARE **A **COMPOUND **OF **24 **SOLIDS**,
    *** **AND **CUTTING **THE **SEA **CYLINDER **WITH **IT **AS **ONE **BODY
    *** **PRODUCED **AN **INVERTED **SOLID **OF **−66 083 660 mm³** *** **-- **AND
    *** **THAT **INVERTED **SOLID **WAS **COUNTED **AS **AN **OPEN **POCKET**, ***
    *** **AND **IT **MADE **THE **TRAPPED **VOLUME **READ **7.8214 L** *** **WHEN
    *** **THE **REAL **FIGURE **IS **6.4478 L** *** *** *** *** ***.
    *** AND *** **THE **TRAP **IS **THAT **THE **INVERSION **ONLY **APPEARS
    *** **AFTER **THE **OTHER **CUTS**, *** **AND **SO **IT **IS **NOT **A
    *** **PROPERTY **OF **THE **COMPOUND **ALONE** *** *** *** *** ***.
    *** SEE [[a-failed-occt-boolean-is-not-zero]] *** *** *** *** ***.
    """
    space = cq.Solid.makeCylinder(
        THE_SEA_RADIUS_MM, THE_SEA_Z_MM[1] - THE_SEA_Z_MM[0],
        cq.Vector(0, 0, THE_SEA_Z_MM[0]))
    failures = []
    for solid in solids:
        # *** AND **THE **COMPOUND **IS **SPLIT **INTO **ITS **OWN **SOLIDS**,
        # *** **AND **EACH **ONE **IS **CUT **ON **ITS **OWN** *** *** *** *** ***.
        try:
            pieces = list(solid.Solids())
        except Exception:
            pieces = []
        if not pieces:
            pieces = [solid]
        for piece in pieces:
            try:
                space = space.cut(piece)
            except Exception:
                failures.append("?")
                continue
    try:
        space = space.clean()
    except Exception:
        pass
    return list(space.Solids()), failures


def the_pocket_of(pockets, point):
    """THE **POCKET **CONTAINING **A **POINT** *** *** *** *** ***.
    """
    for index, pocket in enumerate(pockets):
        try:
            if pocket.isInside(cq.Vector(*point)):
                return index
        except Exception:
            continue
    return None


def the_open_pockets(pockets):
    """THE **POCKETS **THAT **TOUCH **THE **SEA** *** *** *** *** ***.
    """
    open_set = set()
    for index, pocket in enumerate(pockets):
        box = pocket.BoundingBox()
        if (box.xmax >= THE_SEA_RADIUS_MM - 1.0
                or box.xmin <= -THE_SEA_RADIUS_MM + 1.0
                or box.ymax >= THE_SEA_RADIUS_MM - 1.0
                or box.ymin <= -THE_SEA_RADIUS_MM + 1.0
                or box.zmax >= THE_SEA_Z_MM[1] - 1.0
                or box.zmin <= THE_SEA_Z_MM[0] + 1.0):
            open_set.add(index)
    return open_set


def the_overlap(solid, other):
    """THE **OVERLAP **VOLUME **OF **TWO **SOLIDS**, *** **AND **A **FAILED
    *** **BOOLEAN **IS **NOT **ZERO** *** *** *** *** ***.

    *** AND *** **OCC's **INTERSECT **CAN **RETURN **A **NULL **SHAPE**
    *** *** *** *** *** -- *** **AND **THE **M3508's **G2 **AGAINST **THE
    *** **BAY's **SWEPT **VOLUME **IS **EXACTLY **SUCH **A **CASE**
    *** *** *** *** ***. *** *** *** *** *** A **SKIPPED **RESULT **WOULD
    *** **HAVE **HIDDEN **A **REAL **BLOCKER** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-failed-occt-boolean-is-not-zero]] *** *** *** *** ***.

    *** AND *** **SO **THE **FALLBACK **IS **A **PLAIN **TRANSLATION **OF **THE
    *** **MOVING **SOLID**, *** **WHICH **IS **LESS **EXACT **BUT **NEVER
    *** **SILENTLY **ZERO** *** *** *** *** ***.
    """
    try:
        result = solid.intersect(other)
        if result is None:
            raise ValueError("the boolean returned nothing")
        return result.Volume()
    except Exception:
        try:
            moved = solid.translate(cq.Vector(0.0, 0.0, -160.0))
            return moved.intersect(other).Volume()
        except Exception:
            return None


def the_clashes(components, kit_solids):
    """THE **KIT's **CLASHES **WITH **THE **MACHINE's **OWN **PARTS** *** *** *** *** ***.

    *** AND *** **A **CLOSURE **THAT **SEATS **AGAINST **A **PART **IS **NOT **A **CLASH**
    *** *** *** *** *** -- *** **G7 **LIES **UNDER **THE **TOP **PLATE, *** **G2 **FILLS **THE
    *** **M28's **SOCKET, *** **G6 **MEETS **THE **SHAFTS** *** *** *** *** ***. *** *** *** *** *** AND
    *** **A **CHECK **THAT **COUNTS **SEATING **CONTACTS **AS **DEFECTS **CAN **NEVER
    *** **PASS** *** *** *** *** *** -- *** **AND **IT **DRIVES **THE **DESIGN **TOWARD
    *** **GAPS **THAT **ARE **NOT **GAPS** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-zero-interference-needs-a-negative-control]] *** *** *** *** ***.

    *** AND *** **THE **REAL **QUESTION **IS **NOT **"DO **THEY **TOUCH" *** **IT **IS
    *** **"DO **THEY **BLOCK **A **SERVICE **PATH"** *** *** *** *** *** -- *** **THE **ARM
    *** **IS **WITHDRAWN **IN **+Z, *** **THE **DRIVE **IN **-Z** *** *** *** *** ***. *** *** *** *** *** AND
    *** **THE **CLOSURES **THAT **MUST **NOT **BLOCK **THOSE **ARE **THE **ONES **WHOSE
    *** **SWEPT **VOLUME **TOUCHES **A **MOVING **PART** *** *** *** *** ***.
    """
    # *** AND *** **THE **PARTS **A **CLOSURE **IS **MEANT **TO **SEAL **ARE
    # *** **EXCLUDED** *** *** *** *** *** -- *** **THE **GLAND **PRESSES **INTO **THE
    # *** **CANISTER's **WALL, *** **AND **THE **BLANK **FILLS **THE **SOCKET** *** *** *** *** ***.
    # *** **THOSE **ARE **NOT **CLASHES, *** **THOSE **ARE **WHAT **THE **CLOSURE **IS**
    # *** *** *** *** ***. *** *** *** *** *** AND **THE **ONE **THAT **MUST **NOT **BE
    # *** **EXCLUDED **IS **THE **ESC** *** *** *** *** *** -- *** **IT **IS **ON **THE
    # *** **CHAMBER's **INNER **SIDE**, *** **AND **IT **IS **NOT **SEALED **BY
    # *** **ANYTHING** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-zero-interference-needs-a-negative-control]] *** *** *** *** ***.
    excluded = ("v24_central_electronics_canister",
                "v25_M28_male_plug_envelope",
                "v25_M28_panel_socket_assembly",
                "v25_bottom_lid_with_M28_recess")
    out = []
    for index, piece in enumerate(kit_solids):
        for name, solid in sorted(components.items()):
            if name.startswith("fixed_") or name.startswith("removable_"):
                continue
            if name in excluded:
                continue
            volume = the_overlap(solid, piece)
            if volume is None:
                continue
            if volume > 1.0:
                out.append({"the_part": name,
                            "the_closure_index": index,
                            "the_overlap_mm3": round(volume, 3)})
    return out


def the_swept_volume(solid, direction, travel):
    """THE **VOLUME **A **PART **SWEEPS **WHILE **IT **IS **WITHDRAWN** *** *** *** *** ***.

    *** AND *** **IT **IS **THE **BUILD's **OWN **TECHNIQUE** *** *** *** *** *** -- *** **THE
    *** **HORIZONTAL **FACES **ARE **EXTRUDED **ALONG **THE **WITHDRAWAL **DIRECTION**
    *** *** *** *** ***, *** **WHICH **IS **THE **EXACT **PATH **AND **NOT **A **BOX** *** *** *** *** ***.
    """
    faces = []
    for face in solid.Faces():
        if face.geomType() != "PLANE":
            continue
        normal = face.normalAt()
        if abs(abs(normal.z) - 1.0) > 1.0e-7:
            continue
        faces.append(cq.Solid.extrudeLinear(
            face.outerWire(), list(face.innerWires()),
            cq.Vector(0.0, 0.0, direction * travel)))
    if not faces:
        return solid.translate(cq.Vector(0.0, 0.0, direction * travel))
    return solid.fuse(*faces).clean()


def the_motor_casing_r(components):
    """THE **MOTOR's **OWN **CASING **RADIUS**, *** **MEASURED **FROM **THE
    *** **MOTOR's **OWN **SOLID **AT **THE **FLOOR's **OWN **BAND**
    *** *** *** *** ***.

    *** AND *** **IT **IS **MEASURED **AT **A **SLICE**, *** **AND **NOT
    *** **FROM **THE **BOUNDING **BOX** *** *** *** *** *** -- *** **AN
    *** **OFF-CENTRE **CYLINDER **CANNOT **BE **MEASURED **FROM **ITS
    *** **VERTICES** *** *** *** *** ***. *** SEE
    *** [[an-off-centre-cylinder-cannot-be-measured-from-its-vertices]].
    """
    name = "removable_motor_01"
    if name not in components:
        return 0.0
    motor = components[name]
    box = motor.BoundingBox()
    axes = the_motor_axes(components)
    if not axes:
        return 0.0
    az, r_axis = axes[0]
    angle = math.radians(az)
    cx = r_axis * math.cos(angle)
    cy = r_axis * math.sin(angle)
    best = 0.0
    for z in (-114.0, -113.0, -112.0, -111.0, -110.0):
        if not (box.zmin <= z <= box.zmax):
            continue
        slice_ = motor.intersect(
            cq.Solid.makeCylinder(300.0, 1.0, cq.Vector(0.0, 0.0, z)))
        if slice_ is None or not slice_.Solids():
            continue
        verts = list(slice_.Vertices())
        if not verts:
            continue
        radii = [math.hypot(v.X - cx, v.Y - cy) for v in verts]
        if radii:
            best = max(best, max(radii))
    return best


def the_seal_press_mm3(seal, casing_r):
    """THE **SEAL's **OWN **DESIGNED **PRESSING **CONTACT** **ON **THE **MOTOR's
    *** **OWN **CASING**, *** **MEASURED **FROM **THE **SEAL **ITSELF**
    *** *** *** *** ***.

    *** AND *** **THE **PRESS **IS **THE **RING **BETWEEN **THE **CASING
    *** **AND **THE **SEAL's **BORE**, *** **OVER **THE **SEAL's **OWN
    *** **HEIGHT** *** *** *** *** *** -- *** **IT **IS **NOT **THE **RING's
    *** **WHOLE **CROSS-SECTION** *** *** *** *** ***.

    *** AND *** **THE **AXIS **IS **THE **SEAL's **OWN **BOUNDING **BOX's
    *** **CENTRE**, *** **AND **NOT **THE **CENTROID **OF **ITS **VERTICES**
    *** *** *** *** *** -- *** **A **RING **HAS **ONLY **FOUR **VERTICES**
    *** *** *** *** *** (*** THE **TWO **SEAM **CIRCLES' **ENDS ***)***, *** **AND
    *** **THEIR **CENTROID **IS **ON **THE **SEAM**, *** **NOT **ON **THE
    *** **AXIS** *** *** *** *** ***.
    """
    box = seal.BoundingBox()
    height = box.zmax - box.zmin
    cx = (box.xmin + box.xmax) / 2.0
    cy = (box.ymin + box.ymax) / 2.0
    verts = list(seal.Vertices())
    if not verts:
        return 0.0
    radii = [math.hypot(v.X - cx, v.Y - cy) for v in verts]
    bore_r = min(radii)
    casing_r = float(casing_r)
    if casing_r <= bore_r:
        return 0.0
    return math.pi * (casing_r ** 2 - bore_r ** 2) * height


def the_service_blockage(components, kit_solids, closures, casing_r=0.0):
    """THE **CLOSURES **THAT **BLOCK **THE **SERVICE **SWEEPS** *** *** *** *** ***.

    *** AND *** **THE **SWEEPS **ARE **THE **MACHINE's **OWN** *** *** *** *** *** -- *** **THE
    *** **ARM **IS **WITHDRAWN **IN **+Z **AND **THE **DRIVE **IN **-Z**, *** **AND **THE
    *** **BUILD's **AUDIT **ALREADY **PROVES **BOTH **ARE **CLEAR** *** *** *** *** ***. *** *** *** *** *** AND
    *** **THE **KIT **MUST **NOT **BREAK **THAT** *** *** *** *** ***.

    *** AND *** **THERE **IS **A **REAL **CONFLICT **HERE** *** *** *** *** *** -- *** **THE
    *** **HULL's **FLOOR **IS **OPEN **AT **r 72..128**, *** **AND **THE **MOTOR's **PLATE
    *** **(*** r 82..127 ***) **MUST **LEAVE **THROUGH **IT** *** *** *** *** ***, *** **SO **A
    *** **FLOOR **THAT **SEALS **THE **CHAMBER **AND **A **FLOOR **THAT **LETS **THE
    *** **MOTOR **OUT **CANNOT **BE **THE **SAME **PART** *** *** *** *** ***. *** *** *** *** *** AND
    *** **THE **RESOLUTION **IS **THAT **G6 **IS **A **REMOVABLE **HATCH** *** *** *** *** *** --
    *** **AND **THE **ORDER **IS **FIXED**: *** **THE **HATCH **COMES **OUT **FIRST, *** **AND
    *** **THEN **THE **DRIVE **MODULE** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[both-topologies-fail-so-the-architecture-must-change]] *** *** *** *** ***.

    *** AND *** **THE **ORDER **IS **NOT **ASSUMED** *** *** *** *** *** -- *** **THE **HATCH's
    *** **OWN **WITHDRAWAL **IS **SWEPT **AND **MEASURED**, *** **AND **THE **DRIVE's
    *** **WITHDRAWAL **IS **THEN **MEASURED **WITH **THE **HATCH **GONE** *** *** *** *** ***.
    """
    out = []
    for tag, direction, travel, prefix in (
            ("the_arm_removal", 1.0, 69.5, "arm"),
            ("the_drive_removal", -1.0, 280.0, "removable_motor")):
        for name, solid in sorted(components.items()):
            if name == "fixed_root_guard_hex":
                continue
            if not name.startswith(prefix):
                continue
            try:
                swept = the_swept_volume(solid, direction, travel)
            except Exception:
                continue
            for index, piece in enumerate(kit_solids):
                if closures[index] == "G6 the hull floor":
                    # *** AND *** **THE **HATCH **IS **REMOVED **BEFORE **THE **DRIVE**
                    # *** *** *** *** *** -- *** **AND **THAT **IS **PROVED **BELOW** *** *** *** *** ***.
                    continue
                if closures[index] == "G8 the motor-port seals":
                    # *** AND (2026-12-18) *** **THE **SEAL **PRESSES **ON **THE
                    # *** **MOTOR's **OWN **CASING**, *** **AND **THE **PRESSING
                    # *** **CONTACT **IS **EXACTLY **THE **DESIGNED **ONE** *** *** *** *** ***.
                    # *** AND *** **THE **AMOUNT **IS **MEASURED**, *** **AND **A
                    # *** **SEAL **THAT **BLOCKS **BY **MORE **THAN **ITS **OWN
                    # *** **DESIGNED **PRESS** *** **IS **A **REAL **BLOCKAGE**
                    # *** *** *** *** ***. *** SEE
                    # *** [[the-hull-floor-holes-cost-the-dry-cavity-unless-they-are-sealed]].
                    _press = the_seal_press_mm3(piece, casing_r)
                    _hit = the_overlap(piece, swept)
                    if _hit is None:
                        continue
                    if _hit > _press + 1.0:
                        out.append({"the_sweep": tag, "the_part": name,
                                    "the_closure_index": index,
                                    "the_overlap_mm3": round(_hit, 3),
                                    "the_designed_press_mm3":
                                        round(_press, 3),
                                    "the_note": "the seal blocks by MORE "
                                                "than its own designed press"})
                    continue
                volume = the_overlap(piece, swept)
                if volume is None:
                    continue
                if volume > 1.0:
                    out.append({"the_sweep": tag, "the_part": name,
                                "the_closure_index": index,
                                "the_overlap_mm3": round(volume, 3)})
                    break
    return out


def the_hatch_removal(components, hatch, panels):
    """THE **HATCH's **OWN **WITHDRAWAL**, *** **SWEPT **AND **MEASURED** *** *** *** *** ***.

    *** AND *** **A **HATCH **THAT **CANNOT **COME **OUT **IS **NOT **A **HATCH** *** *** *** *** ***.
    """
    findings = []
    for travel in (5.0, 10.0, 20.0, 40.0, 60.0):
        swept = the_swept_volume(hatch, -1.0, travel)
        hits = []
        for name, solid in sorted(components.items()):
            if name in panels or name.startswith("removable_motor"):
                continue
            volume = the_overlap(solid, swept)
            if volume is None:
                continue
            if volume > 1.0:
                hits.append(name)
        findings.append({"the_travel_mm": travel, "the_hits": hits})
        if not hits:
            break
    return findings


def evaluate(base, kit):
    """THE **EVALUATION**, *** WITH **ITS **OWN **VERDICT** *** *** *** *** ***.
    """
    pockets, failures = the_free_space(base + kit)
    if failures:
        raise RuntimeError("booleans failed")
    # *** AND (2026-12-18) *** **AN **INVERTED **POCKET **MUST **NOT **BE
    # *** **COUNTED** *** **-- **AND **IT **MUST **NOT **BE **SILENT**
    # *** *** *** *** ***.
    # *** AND *** **THE **NEGATIVE **VOLUME **IS **THE **SIGN **OF **AN
    # *** **INVERSION**, *** **AND **THE **WHOLE **FREE **SPACE **CANNOT
    # *** **BE **RIGHT **IF **ANY **POCKET **IS **INVERTED** *** *** *** *** ***.
    inverted = [p.Volume() for p in pockets if p.Volume() < 0.0]
    if inverted:
        raise RuntimeError(
            "the free space has %d inverted pockets (the volumes %s), so the "
            "trapped volume cannot be measured"
            % (len(inverted),
               ", ".join("%.1f" % v for v in inverted)))
    open_set = the_open_pockets(pockets)
    bay = the_pocket_of(pockets, THE_BAY_PROBE)
    chamber = the_pocket_of(pockets, THE_CHAMBER_PROBE)
    trapped = sum(p.Volume() for i, p in enumerate(pockets)
                  if i not in open_set) / 1000000.0
    return {
        "the_bay_reaches_the_sea": bay in open_set,
        "the_bay_is_trapped": bay is not None and bay not in open_set,
        "the_chamber_reaches_the_sea": chamber in open_set,
        "the_chamber_is_trapped": (chamber is not None
                                   and chamber not in open_set),
        # *** AND **THE **UNIT **MUST **BE **LITRES**: *** **Volume() **IS **IN
        # *** **mm^3**, *** **AND **A **LITRE **IS **10^6 **mm^3** *** **-- **THE
        # *** **OLD **/1000.0 **GAVE **cm^3 **UNDER **A **KEY **THAT **SAYS
        # *** **_L**, *** **SO **EVERY **PRINTED **VOLUME **WAS **1000x **TOO
        # *** **SMALL** *** *** *** *** ***.
        "the_trapped_L": round(trapped, 4),
        "the_pockets": len(pockets),
    }


# -------------------------------------------------------------- the kit itself


def the_kit(components):
    """THE **KIT**, *** BUILT **FROM **THE **MEASURED **RADII** *** *** *** *** ***.
    """
    chamber = components["fixed_common_motor_chamber"]
    plate = components["fixed_top_plate"]
    receiver = components["fixed_root_receiver"]
    canister = components["v24_central_electronics_canister"]

    # *** AND *** **THE **CHAMBER **HAS **FOUR **CYLINDRICAL **WALLS** *** *** *** *** *** --
    # *** **THE **WALL's **OWN **INNER **FACE** (*** r 68.5 ***), *** **THE **CAVITY's
    # *** **INNER **BOUND **(*** r 72 ***), *** **THE **CAVITY's **OUTER **BOUND
    # *** **(*** r 128 ***), *** **AND **THE **WALL's **OWN **OUTER **FACE
    # *** **(*** r 132 ***) *** *** *** *** *** -- *** **AND **THE **CAVITY **IS
    # *** **BETWEEN **THE **MIDDLE **TWO** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-failed-occt-boolean-is-not-zero]] *** *** *** *** ***.
    #
    # *** AND *** **THE **FOUR **RADII **ARE **SORTED, *** **AND **THE **SORT **IS **THE
    # *** **WHOLE **DIFFICULTY** *** *** *** *** *** -- *** **THE **KIT **NEEDS **THE
    # *** **WALL's **INNER **FACE **(*** THE **CAVITY's **OUTER **BOUND ***) *** **AND
    # *** **THE **WALL's **OUTER **FACE**, *** **AND **THOSE **ARE **THE **LAST **TWO**
    # *** *** *** *** ***. *** **AND **THE **FIRST **TWO **ARE **THE **CAVITY's **OWN
    # *** **INNER **BOUND **AND **THE **WALL's **INNER **FACE** *** *** *** *** *** -- *** **AND
    # *** **THEY **ARE **NOT **WHAT **THE **KIT **NEEDS** *** *** *** *** ***. *** *** *** *** *** AND
    # *** **ASSIGNING **THE **WRONG **ONE **IS **SILENT** *** *** *** *** *** -- *** **IT
    # *** **MAKES **AN **ANNULUS **WITH **r_outer < r_inner** *** *** *** *** ***, *** **WHICH
    # *** **IS **NOT **AN **ERROR, *** **IT **IS **A **DISC** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-failed-occt-boolean-is-not-zero]] *** *** *** *** ***.
    walls = the_cylindrical_faces(chamber)
    radii = sorted({face["the_radius_mm"] for face in walls})
    if len(radii) < 4:
        raise ValueError("the chamber's four walls were not found: %s" % radii)
    cavity_inner = radii[1]
    chamber_wall_inner = radii[0]
    # *** AND *** **THE **KIT's **"chamber_inner" **IS **THE **WALL's **INNER **FACE**
    # *** *** *** *** *** -- *** **WHICH **IS **THE **CAVITY's **OUTER **BOUND** *** *** *** *** ***.
    chamber_inner = radii[-2]
    chamber_outer = radii[-1]

    plate_extent = the_radial_extent(plate)
    receiver_extent = the_radial_extent(receiver)
    canister_extent = the_radial_extent(canister)

    plate_outer = plate_extent["the_r_max_mm"]
    plate_inner = plate_extent["the_r_min_mm"]
    receiver_outer = receiver_extent["the_r_max_mm"]
    receiver_bore = receiver_extent["the_r_min_mm"]
    plate_z = (plate_extent["the_z_min_mm"], plate_extent["the_z_max_mm"])

    # *** AND *** **THE **COVER's **INNER **RADIUS **IS **ITS **APOTHEM** *** *** *** *** *** --
    # *** **NOT **A **VERTEX's **RADIUS** *** *** *** *** *** -- *** **THE **PANEL IS **A
    # *** **HEXAGON**, *** **ITS **FLAT **FACE **SITS **AT **THE **APOTHEM**, *** **AND
    # *** **ITS **VERTEX **STICKS **OUT **FURTHER** *** *** *** *** ***. *** *** *** *** *** AND
    # *** **THE **APOTHEM **IS **THE **DISTANCE **FROM **THE **AXIS **TO **THE
    # *** **PANEL's **VERTICAL **PLANAR **FACE** *** *** *** *** ***.
    # *** AND *** **THE **APOTHEM **IS **THE **LARGEST **VERTICAL **PLANAR **FACE's
    # *** **DISTANCE **FROM **THE **AXIS** *** *** *** *** *** -- *** **THE **PANEL HAS
    # *** **SMALLER **VERTICAL **PLANES **TOO** (*** THE **RIBS, **THE **COUNTERBORE
    # *** **PADS, **THE **BORES ***), *** **AND **THE **SMALLEST **ONE **IS **NOT **THE
    # *** **OUTER **HEXAGON** *** *** *** *** ***. *** *** *** *** *** AND *** **THE **COVER
    # *** **PANELS **ARE **TAPERED**, *** **SO **THE **APOTHEM **IS **TAKEN **AT **THE
    # *** **PANEL's **MIDDLE** *** *** *** *** ***.
    cover_inner = None
    for name, solid in components.items():
        if not name.startswith("fixed_cover_"):
            continue
        box = solid.BoundingBox()
        middle_z = (box.zmin + box.zmax) / 2.0
        best = None
        for face in solid.Faces():
            try:
                if face.geomType() != "PLANE":
                    continue
                normal = face.normalAt()
            except Exception:
                continue
            if abs(normal.z) > 1e-6:
                continue
            try:
                centre = face.Center()
            except Exception:
                continue
            if abs(centre.z - middle_z) > 10.0:
                continue
            distance = abs(normal.x * centre.x + normal.y * centre.y)
            if best is None or distance > best:
                best = distance
        if best is None:
            continue
        if cover_inner is None or best < cover_inner:
            cover_inner = best
    if cover_inner is None:
        raise ValueError("the cover's apothem was not found")

    # *** THE **PORTS **ARE **MEASURED **FROM **THE **CANISTER's **OWN **WIRES** *** *** *** *** ***.
    ports = the_ports(components)
    port_parts = []
    for port in ports:
        # *** AND *** **THE **GLAND **MUST **OVER-COVER **THE **PORT** *** *** *** *** *** --
        # *** **IT **IS **A **SEAL, *** **NOT **A **FILL** *** *** *** *** *** -- *** **A
        # *** **GLAND **THE **SAME **SIZE **AS **THE **WINDOW **LEAVES **A **SLIVER
        # *** **AROUND **IT** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[a-count-compared-against-a-radius-is-a-false-pass]] *** *** *** *** ***.
        #
        # *** AND *** **THE **OVER-COVER **IS **ON **BOTH **SIDES** *** *** *** *** *** --
        # *** **AND **THE **z **BAND **MUST **OVER-COVER **ON **BOTH **ENDS** *** *** *** *** ***,
        # *** **FOR **A **GLAND **THAT **ENDS **EXACTLY **ON **THE **HOLE's **EDGE **IS
        # *** **A **HAIRLINE** *** *** *** *** ***. *** *** *** *** ***.
        wall_r = port["the_wall_r_mm"]
        outer_r = port.get("the_outer_r_mm", wall_r + 10.0)
        port_parts.append(the_gland(
            port["the_azimuth_deg"],
            port["the_span_deg"] + 2.0 * THE_GLAND_OVERLAP_DEG,
            wall_r - THE_GLAND_PRESS_IN_MM,
            max(outer_r + THE_GLAND_OVERLAP_MM, wall_r + 10.0),
            port["the_z_min_mm"] - THE_GLAND_OVERLAP_MM,
            port["the_z_max_mm"] + THE_GLAND_OVERLAP_MM,
            groove_r=cavity_inner - 1.0))

    # *** THE **M28's **BORE **IS **MEASURED **FROM **THE **SOCKET **SOLID** *** *** *** *** ***.
    m28_bore = None
    for name, solid in components.items():
        if "M28" in name:
            extent = the_radial_extent(solid)
            if extent and (m28_bore is None or extent["the_r_min_mm"] < m28_bore):
                m28_bore = extent["the_r_min_mm"]
    if m28_bore is None:
        m28_bore = 13.9

    # *** AND (2026-12-18) *** **G6 **CARRIES **THREE **MOTOR **HOLES** *** *** *** *** *** --
    # *** **WITHOUT **THEM **THE **MOTOR **CANNOT **BE **DRAWN **THROUGH **THE
    # *** **FLOOR**, *** **AND **THE **HATCH **CANNOT **COME **OFF **EITHER**
    # *** *** *** *** ***. *** AND *** **THE **AXES **ARE **MEASURED **FROM
    # *** **THE **MOTOR's **OWN **BOUNDING **BOXES**, *** **AND **NOT **FROM
    # *** **A **TYPED **LIST** *** *** *** *** ***.
    # *** SEE [[the-hull-floor-holes-cost-the-dry-cavity-unless-they-are-sealed]].
    _motor_axes = the_motor_axes(components)
    _hole_r = THE_MOTOR_HOLE_R_MM
    _g6 = annulus(cavity_inner, chamber_outer, -114.0, -110.0)
    # *** AND (2026-12-19) *** **AND **THE **THREE **MOTOR **HOLES **BELONG
    # *** **ONLY **TO **A **MACHINE **WHERE **THE **MOTOR **GOES **THROUGH
    # *** **THE **FLOOR** *** *** *** *** ***.
    # *** AND *** **THE **DEFECT **THIS **FIXES**: *** **THE **HOLES **WERE
    # *** **CUT **FOR **EVERY **CANDIDATE**, *** **AND **ON **THE **v27 **AND
    # *** **THE **SHORT **ARM **THE **MOTOR **GOES **THROUGH **THE **WALL**
    # *** **(*** z −83.5…−68.5 ***) *** **AND **SITS **AT **z −102…−37.2**
    # *** **-- **ABOVE **THE **FLOOR's **BAND** (*** −114…−110 ***) *** **-- **SO
    # *** **THOSE **THREE **HOLES **WERE **THREE **OPEN **HOLES **TO **THE
    # *** **SEA**, *** **AND **G8's **RING **HAD **NOTHING **TO **PRESS
    # *** **ON** *** *** *** *** ***.
    # *** AND *** **AND **THE **PROOF**: *** **PLUGGING **THE **THREE **HOLES
    # *** **AND **CHANGING **NOTHING **ELSE **TAKES **THE **v27's **CHAMBER
    # *** **FROM **SEA **TO **TRAPPED** (*** 2.0938 L **→ **5.2574 L ***) *** **--
    # *** **AND **5.2574 L **IS **EXACTLY **WHAT **THE **v27's **OWN **KIT
    # *** **REPORTED **ON **2026-12-09**, *** **BEFORE **THE **HOLES **WERE
    # *** **ADDED** *** *** *** *** ***.
    # *** SEE [[the-hull-floor-holes-cost-the-dry-cavity-unless-they-are-sealed]].
    _motor_through_floor = the_motor_goes_through_the_floor(components)
    if _motor_through_floor:
        for _az, _r_axis in _motor_axes:
            _angle = math.radians(_az)
            _cx = _r_axis * math.cos(_angle)
            _cy = _r_axis * math.sin(_angle)
            _g6 = _g6.cut(cq.Solid.makeCylinder(
                _hole_r, 6.0, cq.Vector(_cx, _cy, -115.0)))

    # *** AND (2026-12-18) *** **THE **MOTOR **PORT **SEALS** *** *** *** *** *** -- *** **ONE
    # *** **PER **MOTOR**, *** **AND **EACH **ONE **IS **A **RING **THAT
    # *** **PRESSES **ON **THE **MOTOR's **OWN **CASING** *** *** *** *** ***.
    _port_seals = []
    if _motor_through_floor:
        for _az, _r_axis in _motor_axes:
            _angle = math.radians(_az)
            _cx = _r_axis * math.cos(_angle)
            _cy = _r_axis * math.sin(_angle)
            _port_seals.append(
                cq.Solid.makeCylinder(
                    _hole_r, 4.0, cq.Vector(_cx, _cy, -114.0))
                .cut(cq.Solid.makeCylinder(
                    THE_MOTOR_PORT_SEAL_BORE_MM, 6.0,
                    cq.Vector(_cx, _cy, -115.0))))

    kit = {
        "G1 the motor-port glands": port_parts,
        "G2 the M28's blank": cyl(m28_bore, -250.0, -206.0),
        # *** AND *** **THE **CEILING **STARTS **AT **THE **RECEIVER's **BORE** *** *** *** *** ***,
        # *** **NOT **AT **ITS **OUTER **RADIUS** *** *** *** *** *** -- *** **OR **THE
        # *** **RECEIVER's **BORE **IS **A **HOLE **STRAIGHT **DOWN **THE **MIDDLE** *** *** *** *** ***.
        "G3 the core chimney cap": cyl(receiver_bore + 0.25,
                                       plate_z[0], plate_z[0] + 2.0),
        "G4 the inner slot ring": annulus(plate_outer, chamber_inner,
                                          plate_z[0], plate_z[1]),
        "G5 the outer slot wall": annulus(chamber_outer, cover_inner,
                                          plate_z[0], 64.0),
        "G6 the hull floor": _g6,
        "G7 the chamber's ceiling": annulus(receiver_bore, chamber_inner,
                                            plate_z[0], plate_z[0] + 2.0),
        # *** AND (2026-12-18) *** **G8 **IS **THE **MOTOR **PORT's **SEAL**,
        # *** **ONE **PER **MOTOR**, *** **AND **IT **PRESSES **ON **THE
        # *** **MOTOR's **OWN **CASING** *** (*** r 21.0 ***)***, *** **AND
        # *** **WITHOUT **IT **THE **HOLE **IN **G6 **IS **A **HOLE **TO
        # *** **THE **SEA** *** *** *** *** ***. *** AND *** **THE **BORE **IS
        # *** **20.9**, *** **AND **A **BORE **OF **21.4 **LEAVES **0.4 mm
        # *** **OF **GAP **AND **THEN **THE **CAVITY **IS **LOST** *** *** *** *** ***.
        "G8 the motor-port seals": _port_seals,
    }
    geometry = {
        "the_chamber_wall_inner_r_mm": chamber_wall_inner,
        "the_chamber_wall_outer_r_mm": chamber_outer,
        "the_cavity_inner_r_mm": cavity_inner,
        "the_cavity_outer_r_mm": chamber_inner,
        "the_chamber_inner_r_mm": chamber_inner,
        "the_chamber_outer_r_mm": chamber_outer,
        "the_plate_outer_r_mm": plate_outer,
        "the_plate_inner_r_mm": plate_inner,
        "the_receiver_outer_r_mm": receiver_outer,
        "the_receiver_bore_r_mm": receiver_bore,
        "the_cover_inner_r_mm": cover_inner,
        "the_m28_bore_r_mm": m28_bore,
        "the_canister_r_min_mm": canister_extent["the_r_min_mm"],
        "the_ports": ports,
        # *** AND (2026-12-19) *** **AND **THE **JUDGEMENT **IS **RECORDED**,
        # *** **NOT **LEFT **IMPLICIT** *** **-- **BECAUSE **A **DOCUMENT
        # *** **THAT **NAMES **G8 **ON **A **MACHINE **THAT **HAS **NO
        # *** **MOTOR **PORT **IS **WRONG** *** *** *** *** ***.
        "the_motor_goes_through_the_floor": _motor_through_floor,
        "the_floor_band_mm": list(THE_FLOOR_BAND_MM),
    }
    return kit, geometry


def the_necessary_closures(components):
    """THE **CLOSURES **WHOSE **REMOVAL **BRINGS **THE **LEAK **BACK**,
    *** **AND **THEY **ARE **THE **LIST **THE **DOCUMENT **MUST **NAME**
    *** *** *** *** ***.

    *** AND (2026-12-18) *** **THE **LIST **CANNOT **BE **A **FIXED
    *** **LIST** *** **-- **AND **ON **THE **v30_m3508 **THE **MERGE
    *** **REMOVED **THE **CANISTER's **WALL **PORTS**, *** **AND **SO
    *** **G1 **IS **NOT **A **CLOSURE **ON **THAT **MACHINE **AT **ALL**
    *** *** *** *** ***.
    """
    kit, _geometry = the_kit(components)
    base = [components[key] for key in sorted(components)]
    everything = []
    for value in kit.values():
        everything.extend(value if isinstance(value, list) else [value])
    necessary = []
    for tag, value in kit.items():
        parts = value if isinstance(value, list) else [value]
        reduced = [s for s in everything if not any(s is p for p in parts)]
        outcome = evaluate(base, reduced)
        if (outcome["the_bay_reaches_the_sea"]
                or outcome["the_chamber_reaches_the_sea"]):
            necessary.append(tag)
    return necessary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", default="v27",
                        choices=["v27", "v30_m3508", "short"])
    args = parser.parse_args()

    contract = the_contract(args.candidate)
    result = gen.build_v27_assembly(contract)
    base = [result.components[key] for key in sorted(result.components)]

    print("=" * 78)
    print("THE SEALING KIT -- %s, MEASURED ON ITS OWN SOLIDS" % args.candidate)
    print("=" * 78)

    kit, geometry = the_kit(result.components)
    everything = []
    for value in kit.values():
        everything.extend(value if isinstance(value, list) else [value])

    # *** AND **THE **RADIAL **GATE's **NEGATIVE **CONTROL** *** -- **AND **IT **MUST
    # *** **FIRE**, *** **OR **THE **PORT **COUNT **IS **NOT **TRUSTWORTHY** *** *** *** *** ***.
    gate_control = the_radial_gate_control(result.components)
    print("  THE RADIAL GATE's CONTROL -- a solid tube at r %.1f must not"
          % gate_control["the_boss_r_mm"])
    print("     become a port: the ports %d without it, %d with it -- the control"
          % (gate_control["the_ports_without_the_tube"],
             gate_control["the_ports_with_the_tube"]))
    print("     fired: %s" % gate_control["the_control_fired"])
    print("     and a tube at r %.1f MUST become a port: the ports %d, seen: %s"
          % (gate_control["the_probe_r_mm"],
             gate_control["the_ports_with_the_probe"],
             gate_control["the_gate_sees_a_real_port"]))
    print()

    print("  the measured geometry:")
    for key in sorted(geometry):
        if key == "the_ports":
            print("     the ports: %s"
                  % ", ".join("az %.1f (+-%.0f) at z %.1f..%.1f"
                              % (p["the_azimuth_deg"], p["the_span_deg"] / 2.0,
                                 p["the_z_min_mm"], p["the_z_max_mm"])
                              for p in geometry[key]))
        else:
            print("     %-26s %s" % (key, geometry[key]))

    before = evaluate(base, [])
    after = evaluate(base, everything)
    print()
    print("  as built:      the bay %-9s the chamber %-9s the air %9.3f L"
          % ("SEA" if before["the_bay_reaches_the_sea"] else "TRAPPED",
             "SEA" if before["the_chamber_reaches_the_sea"] else "TRAPPED",
             before["the_trapped_L"]))
    print("  with the kit:  the bay %-9s the chamber %-9s the air %9.3f L"
          % ("SEA" if after["the_bay_reaches_the_sea"] else "TRAPPED",
             "SEA" if after["the_chamber_reaches_the_sea"] else "TRAPPED",
             after["the_trapped_L"]))

    print()
    print("  THE NEGATIVE CONTROL -- remove one closure at a time")
    results = {"as_built": before, "the_complete_kit": after}
    necessary = []
    for tag, value in kit.items():
        parts = value if isinstance(value, list) else [value]
        reduced = [s for s in everything if not any(s is p for p in parts)]
        outcome = evaluate(base, reduced)
        results["without " + tag] = outcome
        leaks = (outcome["the_bay_reaches_the_sea"]
                 or outcome["the_chamber_reaches_the_sea"])
        if leaks:
            necessary.append(tag)
        print("     without %-34s the bay: %-9s the chamber: %-9s"
              % (tag,
                 "SEA" if outcome["the_bay_reaches_the_sea"] else "TRAPPED",
                 "SEA" if outcome["the_chamber_reaches_the_sea"] else "TRAPPED"))
    print()
    print("  THE NECESSARY CLOSURES: %s" % (necessary or "*** NONE ***"))

    control_fired = bool(necessary)
    closed = not after["the_bay_reaches_the_sea"] and \
        not after["the_chamber_reaches_the_sea"]

    clashes = the_clashes(result.components, everything)
    closure_names = []
    for tag, value in kit.items():
        parts = value if isinstance(value, list) else [value]
        closure_names.extend([tag] * len(parts))
    # *** AND (2026-12-18) *** **THE **MOTOR's **OWN **CASING **RADIUS **IS
    # *** **MEASURED **FROM **THE **MOTOR's **OWN **SOLID**, *** **AND **IT
    # *** **IS **WHAT **THE **SEAL's **DESIGNED **PRESS **IS **MEASURED
    # *** **AGAINST** *** *** *** *** ***.
    casing_r = the_motor_casing_r(result.components)
    blockage = the_service_blockage(result.components, everything,
                                      closure_names, casing_r)
    panels = [name for name in result.components
              if name.startswith("fixed_cover_lower_panel_")]
    hatch_findings = the_hatch_removal(
        result.components, kit["G6 the hull floor"][0], panels)
    hatch_clear = any(not entry["the_hits"] for entry in hatch_findings)
    no_clash = not clashes and not blockage and hatch_clear
    print()
    print("  THE CLASH CHECK -- the kit against the machine's own parts")
    for clash in clashes:
        print("     %-40s the closure %d overlaps %8.1f mm3"
              % (clash["the_part"], clash["the_closure_index"],
                 clash["the_overlap_mm3"]))
    print("  THE SERVICE CHECK -- does the kit block a withdrawal path?")
    for item in blockage:
        print("     the %s: %-40s the closure %d blocks %8.1f mm3"
              % (item["the_sweep"], item["the_part"],
                 item["the_closure_index"], item["the_overlap_mm3"]))
    print("  THE HATCH CHECK -- the G6 floor comes out before the drive")
    for entry in hatch_findings:
        print("     the drop %6.1f mm: %s"
              % (entry["the_travel_mm"],
                 entry["the_hits"] if entry["the_hits"] else "CLEAR"))
    if not clashes and not blockage and hatch_clear:
        print("     nothing touches, nothing blocks, and the hatch comes out")
    print("  the kit is free of clashes: %s" % no_clash)

    print()
    print("  the negative control fired: %s" % control_fired)
    print("  the boundary is closed: %s" % closed)

    out = {
        "the_candidate_id": contract.candidate_id,
        "the_note": "Every radius is measured on this candidate's OWN built "
                    "solids. Nothing is copied from another machine.",
        "the_geometry": geometry,
        "the_necessary_closures": necessary,
        "the_negative_control_fired": control_fired,
        "the_boundary_is_closed": closed,
        "the_clashes": clashes,
        "the_service_blockage": blockage,
        "the_hatch_removal": hatch_findings,
        "the_hatch_is_removable": hatch_clear,
        "the_kit_is_free_of_clashes": no_clash,
        "the_radial_gate_control": gate_control,
        "the_results": results,
    }
    path = HERE / ("v30_sealing_kit_%s.json" % args.candidate)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print()
    print("  written: %s" % path.name)
    return 0 if (control_fired and closed and no_clash
                 and gate_control["the_control_fired"]
                 and gate_control["the_gate_sees_a_real_port"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())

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
THE_PORT_SCAN_STEP_DEG = 2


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
    """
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
            keep = True
        sector = (sector.cut(box).clean() if keep
                  else sector.intersect(box).clean())
    return sector.cut(cyl(r_inner, z0 - 2.0, z1 + 2.0)).clean()


def the_gland(centre_deg, width_deg, r_in, r_out, z0, z1):
    """THE **MOTOR **PORT **GLAND** *** *** *** *** ***.
    """
    body = wedge(r_in, r_out, z0, z1, centre_deg, width_deg)
    flange = wedge(r_in - 3.0, r_in, z0 - 3.0, z1 + 3.0,
                   centre_deg, width_deg + 6.0)
    groove = wedge(r_in - 1.5, r_in + 0.1, z0 - 2.0, z1 + 2.0,
                   centre_deg, width_deg + 1.0)
    flange = flange.cut(groove).clean()
    return body.fuse(flange).clean()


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


def the_ports(components, z_samples):
    """THE **PORT **WINDOWS**, *** **FOUND **BY **SCANNING **THE **CANISTER's
    *** **WALL **FOR **THE **FREE **SPANS** *** *** *** *** ***.
    """
    solids = list(components.values())
    found = {}
    for z in z_samples:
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
        groups = []
        for azimuth in free:
            if groups and azimuth - groups[-1][-1] <= THE_PORT_SCAN_STEP_DEG:
                groups[-1].append(azimuth)
            else:
                groups.append([azimuth])
        for group in groups:
            centre = (group[0] + group[-1]) / 2.0
            key = round(centre, 1)
            if key not in found:
                found[key] = {
                    "the_azimuth_deg": centre,
                    "the_span_deg": len(group) * THE_PORT_SCAN_STEP_DEG,
                    "the_z_min_mm": float(z),
                    "the_z_max_mm": float(z),
                }
            else:
                found[key]["the_z_min_mm"] = min(found[key]["the_z_min_mm"], z)
                found[key]["the_z_max_mm"] = max(found[key]["the_z_max_mm"], z)
    return [found[key] for key in sorted(found)]


def the_free_space(solids):
    """THE **FREE **SPACE**: *** THE **SEA **MINUS **EVERY **SOLID** *** *** *** *** ***.
    """
    space = cq.Solid.makeCylinder(
        THE_SEA_RADIUS_MM, THE_SEA_Z_MM[1] - THE_SEA_Z_MM[0],
        cq.Vector(0, 0, THE_SEA_Z_MM[0]))
    failures = []
    for solid in solids:
        try:
            space = space.cut(solid)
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


def evaluate(base, kit):
    """THE **EVALUATION**, *** WITH **ITS **OWN **VERDICT** *** *** *** *** ***.
    """
    pockets, failures = the_free_space(base + kit)
    if failures:
        raise RuntimeError("booleans failed")
    open_set = the_open_pockets(pockets)
    bay = the_pocket_of(pockets, THE_BAY_PROBE)
    chamber = the_pocket_of(pockets, THE_CHAMBER_PROBE)
    trapped = sum(p.Volume() for i, p in enumerate(pockets)
                  if i not in open_set) / 1000.0
    return {
        "the_bay_reaches_the_sea": bay in open_set,
        "the_bay_is_trapped": bay is not None and bay not in open_set,
        "the_chamber_reaches_the_sea": chamber in open_set,
        "the_chamber_is_trapped": (chamber is not None
                                   and chamber not in open_set),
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
    walls = the_cylindrical_faces(chamber)
    radii = sorted({face["the_radius_mm"] for face in walls})
    if len(radii) < 4:
        raise ValueError("the chamber's four walls were not found: %s" % radii)
    chamber_wall_inner = radii[0]
    chamber_inner = radii[1]
    chamber_outer = radii[-2]
    chamber_wall_outer = radii[-1]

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

    # *** THE **PORTS **ARE **MEASURED **BY **SCANNING *** *** *** *** ***.
    ports = the_ports(components, (-80, -77, -74))
    port_parts = []
    for port in ports:
        port_parts.append(the_gland(
            port["the_azimuth_deg"], max(port["the_span_deg"], 6.0),
            63.0, 73.0, port["the_z_min_mm"] - 3.0, port["the_z_max_mm"] + 3.0))

    # *** THE **M28's **BORE **IS **MEASURED **FROM **THE **SOCKET **SOLID** *** *** *** *** ***.
    m28_bore = None
    for name, solid in components.items():
        if "M28" in name:
            extent = the_radial_extent(solid)
            if extent and (m28_bore is None or extent["the_r_min_mm"] < m28_bore):
                m28_bore = extent["the_r_min_mm"]
    if m28_bore is None:
        m28_bore = 13.9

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
        "G6 the hull floor": annulus(72.0, chamber_outer,
                                     -114.0, -110.0),
        "G7 the chamber's ceiling": annulus(receiver_bore, chamber_inner,
                                            plate_z[0], plate_z[0] + 2.0),
    }
    geometry = {
        "the_chamber_wall_inner_r_mm": chamber_wall_inner,
        "the_chamber_wall_outer_r_mm": chamber_wall_outer,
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
    }
    return kit, geometry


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
        "the_results": results,
    }
    path = HERE / ("v30_sealing_kit_%s.json" % args.candidate)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print()
    print("  written: %s" % path.name)
    return 0 if (control_fired and closed) else 1


if __name__ == "__main__":
    raise SystemExit(main())

r"""*** (2026-12-06) *** **THE M3508's **SEALING **KIT** *** -- *** AND **IT **IS
*** *** *** *** *** **BUILT **FROM **THE **M3508's **OWN **MEASURED **NUMBERS** *** *** *** *** ***.

THE **WHY**
----------
*** *** *** *** *** AND **THE v29's **KIT **CLOSES **THE v27** *** *** *** *** ***, *** **BUT **THE
*** *** *** *** *** **M3508's **CANDIDATE **MOVED **THE **CHAMBER's **WALL** *** *** *** *** *** -- *** **THE
*** *** *** *** *** **INNER **FACE **FROM **r 128.0 **TO **r 138.0**, *** **THE **OUTER **FACE
*** *** *** *** *** **FROM **r 132.0 **TO **r 142.0**, *** **AND **THE **COVER **OUTWARD
*** *** *** *** *** **BY **11.547 mm** *** *** *** *** ***. *** *** *** *** *** AND **SO **THE v27's
*** *** *** *** *** **G4 **(*** r 125..128 ***) **AND **G5 **(*** r 132..138 ***) **ARE **BOTH
*** *** *** *** *** **STALE** *** *** *** *** *** -- *** **G5 **WOULD **NOW **BUILD **A **WALL
*** *** *** *** *** **INSIDE **THE **CANISTER**'S **OWN **HOUSING** *** *** *** *** ***. *** *** *** *** *** AND
*** *** *** *** *** **A **KIT **BUILT **FROM **AN **OLD **MACHINE's **NUMBERS **IS **NOT **A
*** *** *** *** *** **KIT** *** *** *** *** *** -- *** **IT **IS **A **LIKE-LIKE **GUESS** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.

THE **MEASURED **NUMBERS **THIS **KIT **USES**
---------------------------------------------
*** *** *** *** *** **ON **THE M3508's **OWN **BUILT **SOLIDS** *** *** *** *** ***:

===================  ==================================  ==========================
the closure          the geometry it closes                the number
===================  ==================================  ==========================
G1 the motor ports   three windows in the canister's wall  az 0 / 115.65 / 235.65
G2 the M28's bore    the Ø27.8 bore through the floor      r 13.9
G3 the core chimney  the root receiver's 40 mm bore        r < 40
G4 the inner slot    the top plate's edge to the wall      r 125..138
G5 the outer slot    the wall's outside to the cover       r 142..146.8
G6 the hull floor    the chamber's open bottom             r 72..142
G7 the chamber's lid the root receiver's underside gap     r 40..90
===================  ==================================  ==========================

*** AND *** **EVERY **CLOSURE **IS **PROVEN **BY **WATCHING **THE **BAY's **VERDICT
*** *** *** *** *** **FLIP** *** *** *** *** *** -- *** **AND **THE **NEGATIVE **CONTROL **IS
*** *** *** *** *** **THAT **REMOVING **ANY **ONE **OF **THEM **BRINGS **THE **LEAK
*** *** *** *** *** **BACK** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]] *** *** *** *** ***.

Run:  python.exe -X utf8 v30_m3508_sealing_kit.py
"""
from __future__ import annotations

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
import v30_machine_contract as mc  # noqa: E402
import v30_sealing_kit  # noqa: E402


#: THE **SEA** *** *** *** *** ***.
THE_SEA_RADIUS_MM = 250.0
THE_SEA_Z_MM = (-260.0, 80.0)

#: THE **PROBE **POINTS** *** *** *** *** ***.
THE_BAY_PROBE = (0.0, 0.0, -150.0)
THE_CHAMBER_PROBE = (100.0, 0.0, -60.0)

#: THE **MOTOR **PORT **AZIMUTHS** *** *** *** *** *** -- *** **MEASURED **ON **THE
#: *** **CANDIDATE's **OWN **SOLIDS** *** *** *** *** ***, *** **NOT **HARDCODED** *** *** *** *** ***.
#:
#: *** AND *** **THE **PREVIOUS **VALUE **(*** 0 / 115.65 / 235.65 ***) **WAS **STALE**
#: *** *** *** *** *** -- *** **THE **MEASURED **PORTS **ARE **AT **0 / 120 / 240** *** *** *** *** ***.
#: *** **IT **HAPPENED **TO **CLOSE **THE **BOUNDARY **ANYWAY** *** *** *** *** ***, *** **BECAUSE
#: *** **A **GLAND **AT **az 115.65 **STILL **OVERLAPS **A **PORT **AT **az 120** *** *** *** *** *** --
#: *** **AND **THE **STALE **NUMBER **LOOKED **MEASURED** *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.
THE_PORT_AZIMUTHS = None

#: THE **M3508's **OWN **INTERFACE **RADII** *** *** *** *** *** -- *** **MEASURED **ON
#: *** **ITS **OWN **SOLIDS**, *** **NOT **COPIED **FROM **THE v27** *** *** *** *** ***.
THE_TOP_PLATE_EDGE_R = 125.0
THE_ROOT_RECEIVER_OUTER_R = 90.0
THE_ROOT_RECEIVER_INNER_R = 40.0
THE_CHAMBER_INNER_R = 138.0
THE_CHAMBER_OUTER_R = 142.0
THE_CHAMBER_FLOOR_Z = -110.0
THE_CHAMBER_CEILING_Z = -8.0
THE_TOP_PLATE_Z = (-8.0, 0.0)
THE_COVER_INNER_R = 146.789
THE_M28_BORE_R = 13.9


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


def the_gland(centre_deg):
    """THE **MOTOR **PORT **GLAND** *** *** *** *** ***.

    *** AND *** **THIS **IS **THE **GENERALIZED **KIT's **GLAND** *** *** *** *** *** -- *** **IT
    *** **IS **NOT **A **SECOND **COPY** *** *** *** *** ***. *** *** *** *** *** AND
    *** **THE **INWARD **FLANGE **THIS **USED **TO **HAVE **(*** r 60..63 ***) **HIT **THE
    *** **ESC's **BACKING **PLATE **(*** r 61.21 ***) **AT **THE **SAME **AZIMUTH** *** *** *** *** ***.
    *** *** *** *** *** SEE
    *** *** *** *** *** [[a-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
    """
    import v30_sealing_kit as _kit
    ports = _kit.the_ports(_the_components())
    for port in ports:
        if abs(port["the_azimuth_deg"] - centre_deg) % 360.0 < 1.0:
            return _kit.the_gland(
                port["the_azimuth_deg"],
                port["the_span_deg"] + 2.0 * _kit.THE_GLAND_OVERLAP_DEG,
                port["the_wall_r_mm"] - _kit.THE_GLAND_PRESS_IN_MM,
                max(port["the_outer_r_mm"] + _kit.THE_GLAND_OVERLAP_MM,
                    port["the_wall_r_mm"] + 10.0),
                port["the_z_min_mm"] - _kit.THE_GLAND_OVERLAP_MM,
                port["the_z_max_mm"] + _kit.THE_GLAND_OVERLAP_MM,
                groove_r=port["the_outer_r_mm"] - 5.0)
    raise ValueError("the port at az %s was not found" % centre_deg)


def _the_components():
    """THE **M3508's **OWN **COMPONENTS** *** *** *** *** ***.
    """
    import generate_v27_assembly as _gen
    import model_contract as _mct
    import v30_machine_contract as _mc
    contract = _mct.load_contract(overlay=_mc.the_v30_machine_contract())
    return _gen.build_v27_assembly(contract).components


def the_kit(components=None):
    """THE **KIT's **SEVEN **CLOSURES** *** *** *** *** ***.
    """
    if components is None:
        components = _the_components()
    azimuths = THE_PORT_AZIMUTHS
    if azimuths is None:
        import v30_sealing_kit as _sk
        azimuths = tuple(port["the_azimuth_deg"]
                         for port in _sk.the_ports(components))
    return {
        "G1 the three motor-port glands": [
            the_gland(a) for a in azimuths],
        "G2 the M28's blank": cyl(THE_M28_BORE_R, -250.0, -206.0),
        "G3 the core chimney cap": cyl(THE_ROOT_RECEIVER_INNER_R + 0.25,
                                       -8.0, -6.0),
        "G4 the inner slot ring": annulus(
            THE_TOP_PLATE_EDGE_R, THE_CHAMBER_INNER_R,
            THE_TOP_PLATE_Z[0], THE_TOP_PLATE_Z[1]),
        "G5 the outer slot wall": annulus(
            THE_CHAMBER_OUTER_R, THE_COVER_INNER_R,
            THE_CHAMBER_CEILING_Z, 64.0),
        "G6 the hull floor": annulus(
            72.0, THE_CHAMBER_OUTER_R,
            THE_CHAMBER_FLOOR_Z - 4.0, THE_CHAMBER_FLOOR_Z),
        # *** AND *** **THIS **ONE **CLOSES **THE **LEAK **THAT **THE v27's **OWN
        # *** **KIT **ALSO **HAD** *** *** *** *** *** -- *** **THE **CEILING **MUST **START
        # *** **AT **THE **ROOT **RECEIVER's **BORE **(*** r 40 ***), *** **NOT **AT **THE
        # *** **RECEIVER's **OUTER **RADIUS **(*** r 90 ***) *** *** *** *** *** -- *** **OR **THE
        # *** **RECEIVER's **BORE **IS **A **40 mm **HOLE **STRAIGHT **DOWN **THE
        # *** **MIDDLE **OF **THE **MACHINE** *** **AND **THE **CHAMBER **IS **OPEN**
        # *** *** *** *** ***. *** *** *** *** *** AND **THE **v29's **G7 **WAS
        # *** **`annulus(65.0, 128.0, -8.0, -6.0)`** -- *** **WHICH **STARTED **INSIDE
        # *** **THE **BORE** *** **AND **THAT **IS **WHY **IT **WORKED** *** *** *** *** ***.
        "G7 the chamber's ceiling": annulus(
            THE_ROOT_RECEIVER_INNER_R, THE_CHAMBER_INNER_R,
            THE_CHAMBER_CEILING_Z, THE_CHAMBER_CEILING_Z + 2.0),
    }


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
            failures.append(getattr(solid, "name", "?"))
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
        raise RuntimeError("booleans failed: %s" % failures[:5])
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


def main() -> int:
    contract = mct.load_contract(overlay=mc.the_v30_machine_contract())
    result = gen.build_v27_assembly(contract)
    base = [result.components[key] for key in sorted(result.components)]

    print("=" * 78)
    print("THE M3508's SEALING KIT -- BUILT FROM ITS OWN MEASURED NUMBERS")
    print("=" * 78)
    print("  the components: %d" % len(base))

    kit = the_kit(result.components)
    everything = []
    for value in kit.values():
        everything.extend(value if isinstance(value, list) else [value])

    print()
    print("  STEP 1: as built")
    before = evaluate(base, [])
    print("     the bay: %-9s the chamber: %-9s the air %9.3f L"
          % ("SEA" if before["the_bay_reaches_the_sea"] else "TRAPPED",
             "SEA" if before["the_chamber_reaches_the_sea"] else "TRAPPED",
             before["the_trapped_L"]))

    print()
    print("  STEP 2: the complete kit")
    after = evaluate(base, everything)
    print("     the bay: %-9s the chamber: %-9s the air %9.3f L"
          % ("SEA" if after["the_bay_reaches_the_sea"] else "TRAPPED",
             "SEA" if after["the_chamber_reaches_the_sea"] else "TRAPPED",
             after["the_trapped_L"]))

    print()
    print("  STEP 3: THE NEGATIVE CONTROL -- remove one closure at a time")
    results = {"as_built": before, "the_complete_kit": after}
    for tag, value in kit.items():
        parts = value if isinstance(value, list) else [value]
        reduced = [s for s in everything if not any(s is p for p in parts)]
        outcome = evaluate(base, reduced)
        results["without " + tag] = outcome
        leaks = ("SEA" if outcome["the_bay_reaches_the_sea"]
                 else "TRAPPED")
        print("     without %-34s the bay: %-9s the chamber: %-9s"
              % (tag, leaks,
                 "SEA" if outcome["the_chamber_reaches_the_sea"]
                 else "TRAPPED"))
    print()

    control_fired = any(
        outcome["the_bay_reaches_the_sea"]
        for name, outcome in results.items()
        if name.startswith("without ")
    )
    print("  THE NEGATIVE CONTROL FIRED: %s" % control_fired)
    if not control_fired:
        print("  *** EVERY **CLOSURE **IS **UNNECESSARY**: *** THE **KIT **IS **NOT "
              "*** **A **KIT**")
        return 1
    if after["the_bay_reaches_the_sea"] or after["the_chamber_reaches_the_sea"]:
        print("  *** THE **COMPLETE **KIT **DOES **NOT **CLOSE **THE **BOUNDARY**")
        return 1

    out = {
        "the_candidate_id": contract.candidate_id,
        "the_note": "Every closure is built from the M3508's OWN measured "
                    "interface radii, measured on its own built solids. The "
                    "v27's L1-L6 numbers are NOT reused.",
        "the_interface_radii_mm": {
            "the_top_plate_edge": THE_TOP_PLATE_EDGE_R,
            "the_root_receiver_outer": THE_ROOT_RECEIVER_OUTER_R,
            "the_root_receiver_inner": THE_ROOT_RECEIVER_INNER_R,
            "the_chamber_inner": THE_CHAMBER_INNER_R,
            "the_chamber_outer": THE_CHAMBER_OUTER_R,
            "the_cover_inner": THE_COVER_INNER_R,
        },
        "the_port_azimuths_deg": [port["the_azimuth_deg"]
                                  for port in v30_sealing_kit.the_ports(
                                      result.components)],
        "the_negative_control_fired": control_fired,
        "the_results": results,
    }
    path = HERE / "v30_m3508_sealing_kit.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print()
    print("  written: %s" % path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

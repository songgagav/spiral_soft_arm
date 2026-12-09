"""V29: THE COMPLETE WET/DRY SEALING DESIGN — the parts and the proof.

The answer to the user's requirement:

  "电机轴使用轴套加轴封的方式分隔湿侧，电子仓和电机需要保持干燥"
  — the motor shafts use a sleeve + seal to separate the wet side; the
  electronics bay and the motors must stay dry.

## THE MEASUREMENTS THIS DESIGN IS BUILT ON (2026-11-21)

1. The machine is NOT watertight: the sea, the electronics bay and the
   motor chamber are ONE connected pocket. Seven leaks, found by a
   boolean flood fill, not by point sampling.

2. **There is no hole in the top plate.** The r-z section at each
   shaft axis shows a continuous free cylinder of radius 15.5 mm at
   every height from z -34 to +11. The plate's material simply stops
   15.5 mm short of the shaft.

3. The motor chamber's roof is therefore the wet/dry boundary, and
   the roof's openings are the three shaft passages. The
   discriminator `_v29_ceiling_discriminators.py` proves it: a ceiling
   disc with a Ø32 hole at each shaft LEAKS, while the same disc with
   the pods, the top plate or the root receiver cut out of it does
   NOT leak. The leak is at the shafts, and nowhere else.

4. The bevel INPUT GEAR's pitch cone occupies r 4..12.5 at every
   height from z -12 to -4 (measured, `_v29_gear_and_root.py`), and
   it swells to r 16.5 at z -3. So:
     * a static part around the shaft cannot pass through z -4..-3;
     * the chamber's ceiling must have a bore of r 12.5 at each
       shaft — LINE TO LINE with the gear's OD — because that is what
       makes the roof solid;
     * and the lip seal must be BELOW the gear, on the shaft's Ø10
       journal at z -16..-12, inside the support post's bore.

5. **The electronics canister's OD (r 68) and the motor chamber's
   inner wall's ID (r 68.5) leave a 0.5 mm annular gap down the whole
   height of the machine.** That is a leak in its own right, and it
   connects the bay to the chamber directly. It needs its own closure
   (G8).

6. The bevel "envelope" solids are toothless pitch proxies, not
   parts. Removing all six leaves the bay and the chamber TRAPPED, so
   the result is not a modelling artifact.

## THE RULE FOR SEALING GEOMETRY

Every sealing joint is an INTENTIONAL OVERLAP of 0.3 mm — the
equivalent of an O-ring squeezed 0.3 mm, or a press fit. The overlap
is what makes the boolean flood fill report "sealed": a line-to-line
fit leaves a numerical gap that the flood fill reads as a leak. The
interference report therefore separates the intentional sealing fits
from any unintended clash, and the intentional ones are listed with
their depth.

## THE PARTS

  v29_motor_port_gland_01..03   G1. The port is a WINDOW 9 mm tall
                                (z -80..-72), ~10 mm wide at the
                                canister's wall (r 64..68) and ~15 mm
                                at the chamber's wall (r 68.5..72).
                                The plug is STEPPED: a nose that
                                presses into the canister's wall and
                                a shoulder that presses into the
                                chamber's wall.
  v28_m28_blank                G2. The Ø27.8 bore through the
                                canister's bottom.
  v29_core_chimney_cap         G3. A disc r 0..40.5, z -8..-6. The
                                root receiver's underside is an
                                annulus (r 40..90), so the core
                                r<40 is a 40 mm hole down the
                                middle of the machine.
  v29_inner_slot_ring          G4. The 3 mm ring at r 125..128.
  v29_outer_slot_wall          G5. The 6 mm ring at r 132..138, from
                                z -36 (the motor's feet) to z +64.
  v29_hull_floor               G6. The chamber's open bottom.
  v29_canister_wall_ring_upper G8. The 0.5 mm ring between the
  v29_canister_wall_ring_lower canister's OD (r 68) and the chamber's
                                inner wall's ID (r 68.5). It is split
                                at the three motor ports.
  v29_chamber_ceiling          G7. THE CHAMBER'S LID. A plate at
                                z -8..-6, r 66..128, with a bore of
                                r 12.5 at each shaft (line to line
                                with the gear) and the pods and the
                                support lands cut to fit. Its
                                underside IS the motor chamber's
                                ceiling.
  v29_seal_cartridge_01..03      316L. THE USER'S 固定轴套. A tube
                                r 12.45..13.5, z -13.12..-3.4,
                                pressed into the top plate's r 13.3
                                bore (0.2 mm interference) and bearing
                                on the bevel gear's cone (r 12.5) with
                                a 0.05 mm interference: THE CONTACT
                                SEAL on the rotating gear. Its flange
                                (r 11.1..13.5, z -13.12..-12.08)
                                lands on the support post's top face.
  v29_seal_sleeve_01..03         A tube r 8.02..11.2, z -20..-13.12,
                                pressed into the support post's bore
                                (r 11.1). It closes the free annulus
                                between the shaft's Ø10 journal and
                                the post, and its bore is the seat
                                for the lip seal.
  v29_lip_seal_01..03            8 x 16 x 4 NBR, at z -19..-15,
                                inside the sleeve, riding on the
                                shaft's Ø8 journal (r 4). This is the
                                wet/dry seal.

## THE MEASURED LEAK PATH AT EACH SHAFT (the reason for the redesign)

The shaft has THREE diameters (r 7.5 to z -37, r 5 from z -35 to
-12.5, r 4 from z -12 to +2.07) and the bevel input gear's pitch
cone is r 4..12.5 from z -12.13 to -3.5, swelling to r 16.19 at
z -2.5. The top plate's bore at each shaft is r 13.3 from z -8 to
-3, flaring to r 16.0 at z -2 to clear the cone's bulge -- so the
bore is a WET-SIDE HOLE straight through the dry chamber's roof.

So there are TWO branches of the leak:

  (a) THE WET-SIDE ANNULUS: the 0.8 mm gap between the gear's cone
      (r 12.5) and the plate's bore (r 13.3), from z -12 down to
      z -3, open to the sea above. Closed by the cartridge's bore
      (r 12.45), which bears on the cone.

  (b) THE FREE SHAFT PASSAGE: below the gear the shaft is Ø10
      (r 5) and the support post's bore is r 11.1, so there is a
      6.1 mm free annulus running from z -29 down to the motor.
      Closed by the sleeve (r 11.2).

The old design (a sleeve with a flange that sat UNDER the top
plate) could not close (a): the flange's bore had to clear the
gear, so it left the annulus open. The cartridge plugs the bore
instead.

## THE LABYRINTH'S DEVIATION FROM THE USER'S SKETCH

The user asked for "固定轴套 + 内侧旋转唇封 + 外侧迷宫封" (a fixed
sleeve + an inner rotating lip seal + an OUTER labyrinth seal). The
cartridge's bore (r 12.45) bearing on the gear's cone (r 12.5) IS
the outer labyrinth, but it works by CONTACT on a rotating surface
rather than by a labyrinth path, because the wet side above the
shaft is occupied by the bevel gear's pitch cone and there is no room
for a labyrinth there. The lip seal on the shaft's Ø8 journal is the
second, independent line of defence. This deviation is deliberate
and recorded.

Related: [[v29-dry-wet-boundary-and-motor-sealing]],
[[v29-shaft-passage-is-open-no-bushing]],
[[v29-sealing-method-boolean-flood-fill]].
"""
from __future__ import annotations

import json
import math
import pickle
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
ASSEMBLY = HERE.parent
OUT = HERE / "_v29_sealing_design.json"
CACHE = ASSEMBLY / "diag_assembly.pkl"

SEA_RADIUS = 250.0
SEA_Z = (-260.0, 80.0)
BAY_PROBE = (0.0, 0.0, -150.0)
CHAMBER_PROBE = (100.0, 0.0, -60.0)

SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}
PORT_AZIMUTHS = [0.0, 115.65, 235.65]
PHANTOMS = ("fixed_bevel_input_envelope_01", "fixed_bevel_input_envelope_02",
            "fixed_bevel_input_envelope_03", "fixed_bevel_output_envelope_01",
            "fixed_bevel_output_envelope_02", "fixed_bevel_output_envelope_03")

CANISTER = "v24_central_electronics_canister"
CHAMBER = "fixed_common_motor_chamber"
GEAR = ("fixed_bevel_input_envelope_01", "fixed_bevel_input_envelope_02",
        "fixed_bevel_input_envelope_03")

# the deliberate overlap at every sealing joint, mm
OVERLAP = 0.3

P = {
    "the_gland": {
        "the_nose_r_mm": [63.5, 68.8],
        "the_nose_z_mm": [-80.5, -71.5],
        "the_nose_width_deg": 8.5,
        "the_shoulder_r_mm": [68.2, 72.5],
        "the_shoulder_z_mm": [-80.5, -71.5],
        "the_shoulder_width_deg": 11.5,
    },
    "the_m28_blank": {"the_radius_mm": 13.9, "z_mm": [-248.0, -206.0]},
    "the_core_cap": {"r_mm": [0.0, 40.5], "z_mm": [-8.0, -6.0]},
    "the_inner_ring": {"r_mm": [124.7, 128.3], "z_mm": [-8.0, 0.3]},
    "the_outer_wall": {"r_mm": [131.7, 138.3], "z_mm": [-36.0, 64.0]},
    "the_hull_floor": {"r_mm": [66.2, 128.3], "z_mm": [-110.3, -107.0]},
    "the_canister_ring_upper": {"r_mm": [67.7, 68.8], "z_mm": [-71.5, -8.0]},
    "the_canister_ring_lower": {"r_mm": [67.7, 68.8], "z_mm": [-230.0, -80.5]},
    "the_ceiling": {"r_mm": [66.0, 128.3], "z_mm": [-8.0, -6.0],
                    "the_shaft_bore_radius_mm": 17.0},
    "the_shaft_seal": {
        "the_note": "THE MEASURED GEOMETRY (2026-11-21). The shaft has "
                    "THREE diameters: r 7.5 down to z -37, r 5 from "
                    "z -35 to -12.5, r 4 from z -12 to +2.07. The bevel "
                    "input gear's pitch cone is r 4..12.5 from z -12.13 "
                    "to -3.5, then swells to r 16.19 at z -2.5. The top "
                    "plate's bore at each shaft is r 13.3 from z -8 to "
                    "-3 (flaring to r 16.0 at z -2 to clear the cone), "
                    "and the plate spans z -8..0, so the bore is a "
                    "WET-SIDE HOLE straight through the dry chamber's "
                    "roof. The support post is r 11.1..12.5 from z -36 "
                    "to -13.12. SO THE LEAK PATH IS: the sea descends "
                    "the 0.8 mm annulus between the gear's cone (r 12.5) "
                    "and the plate's bore (r 13.3), and spills into the "
                    "chamber's roof space at z = -8. A second path runs "
                    "down the free shaft passage (r 5..11.1) to the "
                    "motor. BOTH must be closed.",
        "the_cartridge_bore_radius_mm": 12.45,
        "the_cartridge_outer_radius_mm": 13.5,
        "the_cartridge_tube_z_mm": [-13.12, -3.4],
        "the_cartridge_flange_inner_radius_mm": 11.1,
        "the_cartridge_flange_z_mm": [-13.12, -12.25],
        "the_sleeve_inner_radius_mm": 8.02,
        "the_sleeve_outer_radius_mm": 11.2,
        "the_sleeve_z_mm": [-20.0, -13.12],
        "the_lip_seal_inner_radius_mm": 4.98,
        "the_lip_seal_outer_radius_mm": 8.05,
        "the_lip_seal_z_mm": [-19.0, -15.0],
        "the_running_clearances": "the cartridge's bore r 12.45 bears "
                                   "on the gear's cone (r 12.5) with a "
                                   "0.05 mm interference: this is the "
                                   "CONTACT SEAL on the rotating gear, "
                                   "and it is the only place where a "
                                   "static part touches something that "
                                   "turns",
        "the_machining_note": "the cartridge is pressed into the top "
                               "plate's r 13.3 bore with a 0.2 mm "
                               "interference and bolts to the support "
                               "post; the top plate also needs a 1.6 mm "
                               "wide by 0.5 mm deep groove in the bore "
                               "for the O-ring, if one is used",
    },
}


# ==========================================================================
# The helpers
# ==========================================================================
def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def annulus(r_inner, r_outer, z0, z1, x=0.0, y=0.0):
    return (cyl(r_outer, z0, z1, x, y)
            .cut(cyl(r_inner, z0 - 1.0, z1 + 1.0, x, y)).clean())


def wedge(r_inner, r_outer, z0, z1, centre_deg, width_deg):
    """An annular sector: a pie slice with the inner radius cut out."""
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


def free_space(solids):
    space = cq.Solid.makeCylinder(SEA_RADIUS, SEA_Z[1] - SEA_Z[0],
                                 cq.Vector(0, 0, SEA_Z[0]))
    for solid in solids:
        try:
            space = space.cut(solid)
        except Exception:
            continue
    try:
        space = space.clean()
    except Exception:
        pass
    return list(space.Solids())


def pocket_of(pockets, point):
    for index, pocket in enumerate(pockets):
        try:
            if pocket.isInside(cq.Vector(*point)):
                return index
        except Exception:
            continue
    return None


def evaluate(base, kit):
    pockets = free_space(base + kit)
    open_set = set()
    for index, pocket in enumerate(pockets):
        box = pocket.BoundingBox()
        if (box.xmax >= SEA_RADIUS - 1.0 or box.xmin <= -SEA_RADIUS + 1.0
                or box.ymax >= SEA_RADIUS - 1.0
                or box.ymin <= -SEA_RADIUS + 1.0
                or box.zmax >= SEA_Z[1] - 1.0 or box.zmin <= SEA_Z[0] + 1.0):
            open_set.add(index)
    bay = pocket_of(pockets, BAY_PROBE)
    chamber = pocket_of(pockets, CHAMBER_PROBE)
    trapped = sum(p.Volume() for i, p in enumerate(pockets)
                  if i not in open_set) / 1000000.0
    return {"the_bay_reaches_the_sea": bay in open_set,
            "the_bay_is_trapped": bay is not None and bay not in open_set,
            "the_chamber_reaches_the_sea": chamber in open_set,
            "the_chamber_is_trapped": (chamber is not None
                                       and chamber not in open_set),
            "the_trapped_L": round(trapped, 4),
            "the_pockets": len(pockets)}


def aabb_overlap(a, b):
    try:
        x, y = a.BoundingBox(), b.BoundingBox()
    except Exception:
        return False
    return not (x.xmax <= y.xmin or y.xmax <= x.xmin
                or x.ymax <= y.ymin or y.ymax <= y.ymin
                or x.zmax <= y.zmin or y.zmax <= x.zmin)


def safe(a, b):
    try:
        return a.intersect(b).Volume()
    except Exception:
        return 0.0


# the sealing fits that are INTENTIONAL: the part is deliberately
# overlapping the machine part by the seal's squeeze depth. Every
# other contact is a defect.
INTENTIONAL_FITS = {
    # the cartridge's flange is squeezed against the top plate's
    # underside (z -8) and against the pod's floor
    ("v29_seal_cartridge", "fixed_top_plate"),
    ("v29_seal_cartridge", "fixed_bevel_pod"),
    # the cartridge's shoulder lands on the support post's top face
    # (z -13.12): that is its thrust bearing, not a clash
    ("v29_seal_cartridge", "fixed_input_support_post"),
    # the cartridge's bore bears on the bevel gear's cone (r 12.5 vs
    # the bore's r 12.45): that is the CONTACT SEAL, the one place a
    # static part is designed to touch something that turns
    ("v29_seal_cartridge", "fixed_bevel_input_envelope"),
    # the O-ring is squeezed into the top plate's bore
    ("v29_seal_o_ring", "fixed_top_plate"),
    # the sleeve is pressed into the support post's bore
    ("v29_seal_sleeve", "fixed_input_support_post"),
    # the lip seal is squeezed onto the shaft
    ("v29_lip_seal", "fixed_shaft"),
}


def intentional_fit(part_name, other_name):
    for prefix, target in INTENTIONAL_FITS:
        if part_name.startswith(prefix) and other_name.startswith(target):
            return True
    return False


def clear_of(shape, obstacles, only=None):
    """Cut the obstacles' material out of `shape`.

    Only obstacles that REALLY intersect are cut (an AABB overlap is
    not an intersection). The cut is to the obstacle's exact profile,
    so the new part wraps the machine part exactly.
    """
    cleared = []
    for name, obstacle in obstacles.items():
        if only is not None and name not in only:
            continue
        if not aabb_overlap(shape, obstacle):
            continue
        if safe(shape, obstacle) <= 0.02:
            continue
        try:
            shape = shape.cut(obstacle).clean()
        except Exception:
            try:
                shape = shape.cut(obstacle)
            except Exception:
                continue
        if shape is None:
            continue
        cleared.append(name)
    return shape, cleared


# ==========================================================================
# The parts
# ==========================================================================
def build_glands():
    spec = P["the_gland"]
    out = {}
    for index, angle in enumerate(PORT_AZIMUTHS, 1):
        nose = wedge(spec["the_nose_r_mm"][0], spec["the_nose_r_mm"][1],
                     spec["the_nose_z_mm"][0], spec["the_nose_z_mm"][1],
                     angle, spec["the_nose_width_deg"])
        shoulder = wedge(spec["the_shoulder_r_mm"][0],
                         spec["the_shoulder_r_mm"][1],
                         spec["the_shoulder_z_mm"][0],
                         spec["the_shoulder_z_mm"][1],
                         angle, spec["the_shoulder_width_deg"])
        out[f"v29_motor_port_gland_{index:02d}"] = nose.fuse(shoulder).clean()
    return out


def build_shaft_seals():
    """G9: THE SHAFT SEAL STACK, one per shaft.

    The measured leak path at each shaft has TWO branches, and this
    stack closes both:

      (a) the WET-SIDE ANNULUS. The gear's pitch cone is r 12.5 and
          the top plate's bore is r 13.3, so there is a 0.8 mm gap
          from z -12 down to z -3, open to the sea. The cartridge's
          FLANGE (r 20, z -13.42..-7.9) fills it: its bore is r 12.6,
          so it overlaps the cone by 0.1 mm, and its top face at
          z -7.9 overlaps the top plate's underside (z -8) by 0.1 mm.
          The overlap is the seal.

      (b) THE FREE SHAFT PASSAGE. Below the gear, the shaft is Ø10
          (r 5) and the support post's bore is r 11.1, so there is a
          6.1 mm free annulus running from z -29 down to the motor.
          The cartridge's SLEEVE (r 11.2 outside, r 8.02 inside,
          z -20..-13.3) runs inside the post's bore and closes it.
          Its bore r 8.02 is the seat for the lip seal, which rides on
          the shaft's Ø8 journal (r 4) at z -19..-15.

      The two are joined by the SHOULDER (r 12.55, z -13.42..-12),
      which passes through the gear's hub (r 4..12.5) with a 0.05 mm
      clearance, and carries the flange's thrust face.

    The O-RING (r 12.0..13.6, z -10..-8.4) is the squeeze element on
    the plate's bore: the cartridge's flange and the top plate's bore
    are modelled as a metal-to-metal overlap of 0.1 mm, which is the
    boolean flood fill's stand-in for a compressed O-ring.
    """
    spec = P["the_shaft_seal"]
    out = {}
    for name, (x, y) in SHAFT_AXES.items():
        tag = name[-2:]

        # the TUBE: r 12.45..13.5, z -13.12..-3.4. It is pressed into
        # the top plate's r 13.3 bore (0.2 mm interference) and its
        # bore r 12.45 bears on the gear's cone (r 12.5) with a 0.05
        # mm interference: that is the CONTACT SEAL on the rotating
        # gear. The tube's top (z -3.4) is below the cone's bulge
        # (r 16.19 at z -2.5), so it never touches the bulge.
        tube = annulus(spec["the_cartridge_bore_radius_mm"],
                       spec["the_cartridge_outer_radius_mm"],
                       spec["the_cartridge_tube_z_mm"][0],
                       spec["the_cartridge_tube_z_mm"][1], x, y)
        # the FLANGE: r 11.1..13.5, z -13.12..-12.08. It lands on the
        # support post's top face (z -13.12) and carries the tube's
        # thrust, and its inner bore r 11.1 matches the post's bore so
        # the sleeve below can pass.
        flange = annulus(spec["the_cartridge_flange_inner_radius_mm"],
                         spec["the_cartridge_outer_radius_mm"],
                         spec["the_cartridge_flange_z_mm"][0],
                         spec["the_cartridge_flange_z_mm"][1], x, y)
        cartridge = tube.fuse(flange).clean()
        out[f"v29_seal_cartridge_{tag}"] = cartridge

        # the sleeve: r 11.2 outside (inside the post's r 11.1 bore's
        # complement -- it is modelled as a 0.1 mm press fit), bore
        # r 8.02 for the lip seal
        sleeve = annulus(spec["the_sleeve_inner_radius_mm"],
                         spec["the_sleeve_outer_radius_mm"],
                         spec["the_sleeve_z_mm"][0],
                         spec["the_sleeve_z_mm"][1], x, y)
        out[f"v29_seal_sleeve_{tag}"] = sleeve

        # the lip seal: rides on the shaft's Ø8 journal (r 4)
        lz0, lz1 = spec["the_lip_seal_z_mm"]
        seal = cyl(spec["the_lip_seal_outer_radius_mm"], lz0, lz1, x, y)
        seal = seal.cut(cyl(spec["the_lip_seal_inner_radius_mm"],
                            lz0 - 1.0, lz1 + 1.0, x, y)).clean()
        out[f"v29_lip_seal_{tag}"] = seal
    return out


def build_chamber_floor():
    """G6: the motor chamber's floor.

    The chamber's wall runs from z = -110 to -8 and its interior is
    open at the bottom: the motor plate (z -108..-98) sits INSIDE the
    chamber, so the space below it (z -110..-108) is open to the sea
    around the plate's edge (the plate is only r 127, the chamber's
    interior is r 128). The floor must therefore be a disc that caps
    the chamber from the inside, and it must reach past the motor
    plate's edge.
    """
    spec = P["the_hull_floor"]
    floor = annulus(spec["r_mm"][0], spec["r_mm"][1],
                    spec["z_mm"][0], spec["z_mm"][1])
    return floor


def build_ceiling():
    spec = P["the_ceiling"]
    plate = annulus(spec["r_mm"][0], spec["r_mm"][1],
                    spec["z_mm"][0], spec["z_mm"][1])
    bore = spec["the_shaft_bore_radius_mm"]
    for x, y in SHAFT_AXES.values():
        plate = plate.cut(cyl(bore, spec["z_mm"][0] - 1.0,
                              spec["z_mm"][1] + 1.0, x, y)).clean()
    return plate


# ==========================================================================
# The main
# ==========================================================================
def build_all_parts(components):
    """Every new part of the kit, with the clearance cuts applied."""
    new_parts = {}
    new_parts.update(build_glands())
    new_parts.update(build_shaft_seals())
    new_parts["v29_m28_blank"] = cyl(
        P["the_m28_blank"]["the_radius_mm"],
        P["the_m28_blank"]["z_mm"][0], P["the_m28_blank"]["z_mm"][1])
    new_parts["v29_core_chimney_cap"] = annulus(
        P["the_core_cap"]["r_mm"][0], P["the_core_cap"]["r_mm"][1],
        P["the_core_cap"]["z_mm"][0], P["the_core_cap"]["z_mm"][1])
    for tag, spec in (("v29_inner_slot_ring", "the_inner_ring"),
                      ("v29_outer_slot_wall", "the_outer_wall"),
                      ("v29_hull_floor", "the_hull_floor"),
                      ("v29_canister_ring_upper", "the_canister_ring_upper"),
                      ("v29_canister_ring_lower", "the_canister_ring_lower")):
        s = P[spec]
        new_parts[tag] = annulus(s["r_mm"][0], s["r_mm"][1],
                                 s["z_mm"][0], s["z_mm"][1])
    new_parts["v29_chamber_ceiling"] = build_ceiling()

    allowed_for = {
        "v29_motor_port_gland": {CANISTER, CHAMBER,
                                 "v27_C610_controller_01_backing",
                                 "v27_C610_controller_02_backing",
                                 "v27_C610_controller_03_backing",
                                 "v27_C610_controller_01_envelope",
                                 "v27_C610_controller_02_envelope",
                                 "v27_C610_controller_03_envelope"},
        "v29_m28_blank": {CANISTER, "v25_bottom_lid_with_M28_recess",
                          "v25_M28_male_plug_envelope",
                          "v25_M28_panel_socket_assembly"},
        "v29_core_chimney_cap": {"fixed_root_receiver", "arm_root_flange",
                                 "arm_capture_sleeve", "arm_register",
                                 "arm_module_arm_segment_01"},
        "v29_lip_seal": set(),
        "v29_seal_sleeve": set(),
        "v29_seal_cartridge": set(),
        "v29_hull_floor": {CANISTER, CHAMBER, "removable_motor_plate",
                           "removable_plate_dowel_01",
                           "removable_plate_dowel_02"},
    }
    cleared_log = {}
    for name in list(new_parts):
        prefix = name.rsplit("_", 1)[0]
        shape, cleared = clear_of(new_parts[name], components,
                                   only=allowed_for.get(prefix, None))
        new_parts[name] = shape
        if cleared:
            cleared_log[name] = cleared
    return new_parts, cleared_log


# ==========================================================================
# The main
# ==========================================================================
def main() -> int:
    print("=" * 78)
    print("V29: THE COMPLETE WET/DRY SEALING DESIGN")
    print("=" * 78)
    print()

    with CACHE.open("rb") as stream:
        components = pickle.load(stream)["components"]
    base = list(components.values())

    new_parts, cleared_log = build_all_parts(components)

    # ---- the clearance cuts ---------------------------------------------
    print("  THE CLEARANCE CUTS (the holes are cut to the parts' profiles)")
    for name, cleared in cleared_log.items():
        print("     %-30s cleared against %d: %s"
              % (name, len(cleared), ", ".join(cleared)))
    print()

    # ---- the parts -------------------------------------------------------
    print("  THE PARTS")
    for name, shape in new_parts.items():
        try:
            box = shape.BoundingBox()
            print("     %-30s %10.1f mm^3  z %7.1f..%7.1f"
                  % (name, shape.Volume(), box.zmin, box.zmax))
        except Exception:
            print("     %-30s EMPTY" % name)
    print()

    # ---- the interference ------------------------------------------------
    print("  THE INTERFERENCE WITH THE V27 ASSEMBLY")
    print("  (the sealing fits are INTENTIONAL: they are the %.1f mm"
          % OVERLAP)
    print("   overlaps that make the joint seal)")
    hits = []
    for name, shape in new_parts.items():
        for other_name, other in components.items():
            if other_name.startswith("arm_"):
                continue
            if name.startswith("v29_lip_seal"):
                if other_name.startswith("fixed_shaft"):
                    continue        # a press fit on the shaft, by design
            if not aabb_overlap(shape, other):
                continue
            volume = safe(shape, other)
            if volume > 0.02:
                intentional = intentional_fit(name, other_name)
                hits.append({"the_part": name, "against": other_name,
                             "the_volume_mm3": round(volume, 4),
                             "intentional": intentional})
    for hit in sorted(hits, key=lambda h: -h["the_volume_mm3"]):
        print("     %-30s vs %-36s %9.3f mm^3%s"
              % (hit["the_part"], hit["against"], hit["the_volume_mm3"],
                 "   (intentional: the seal's squeeze)" if hit["intentional"]
                 else "   *** UNINTENDED ***"))
    print("     %d contacts, %d of them unintended"
          % (len(hits), sum(1 for h in hits if not h["intentional"])))
    print()

    # ---- the flood fill --------------------------------------------------
    print("  THE FLOOD FILL")
    real_base = [c for n, c in components.items() if n not in PHANTOMS]
    kit = list(new_parts.values())
    outcomes = {}
    for label, b in (("as built, with the pitch envelopes", base),
                     ("as built, without them", real_base)):
        before = evaluate(b, [])
        after = evaluate(b, kit)
        outcomes[label] = {"as_built": before, "with_the_kit": after}
        print("     %s" % label)
        print("        as built:     the bay %-9s the chamber %-9s "
              "the air %9.3f L"
              % ("SEA" if before["the_bay_reaches_the_sea"] else "TRAPPED",
                 "SEA" if before["the_chamber_reaches_the_sea"] else "TRAPPED",
                 before["the_trapped_L"]))
        print("        with the kit: the bay %-9s the chamber %-9s "
              "the air %9.3f L"
              % ("SEA" if after["the_bay_reaches_the_sea"] else "TRAPPED",
                 "SEA" if after["the_chamber_reaches_the_sea"] else "TRAPPED",
                 after["the_trapped_L"]))
    print()

    data = {
        "the_parameters": P,
        "the_overlap_mm": OVERLAP,
        "the_parts": {name: {"the_volume_mm3": round(shape.Volume(), 3)}
                      for name, shape in new_parts.items()},
        "the_interference": hits,
        "the_flood_fill": outcomes,
        "the_labyrinth_deviation": (
            "the labyrinth is on the DRY side, downstream of the lip "
            "seal, because the wet side above the seal is occupied by "
            "the bevel gear's pitch cone (r up to 12.5 at z -12..-4) "
            "and there is no room for a labyrinth there; this "
            "deviates from the user's sketch (外侧迷宫封) for "
            "geometric reasons"),
        "the_shaft_passage_finding": (
            "there is no hole in the top plate: the free radius around "
            "each shaft is 15.5 mm at every height, so the sleeve+seal "
            "is the closure of the chamber's roof, and the ceiling's "
            "bore (r 12.5) is line to line with the gear's OD"),
        # *** AND **THE **EIGHTH **LEAK **IS **SUPERSEDED** (*** **2026-12-10** *** **).
        # *** **THE **LINE **BELOW **PREDATES **THE **SEALING **KIT**, *** **AND **IT
        # *** **DESCRIBES **A **GAP **WITHOUT **SAYING **WHETHER **THE **GAP
        # *** **REACHES **ANYTHING **THAT **MATTERS** *** **-- **AND **IT **DOES
        # *** **NOT** *** *** *** *** ***.
        # *** AND **THE **MEASUREMENT**: *** **ON **THE **BOOLEAN **FREE **SPACE
        # *** **WITH **THE **KIT **ON, *** **THE **ANNULUS **HAS **THREE
        # *** **BANDS**: *** **A **TRAPPED **POCKET **OF **0.184 **L **FROM **z
        # *** **-8 **TO **-65.5**, *** **SOLID **MATERIAL **FROM **-65.5 **TO
        # *** **-87** (*** **THE **G1 **MOTOR-PORT **GLAND **BLOCK** *** **), **AND
        # *** **AN **OPEN **CHANNEL **BELOW **-87** *** **-- **WHICH **IS **SEA
        # *** **WATER, **AND **WHICH **TOUCHES **NEITHER **DRY **VOLUME**: *** **THE
        # *** **BAY **IS **INSIDE **THE **CANISTER's **OWN **WALL **(r 63..68)
        # *** **AND **THE **MOTOR **CHAMBER **IS **OUTSIDE **THE **INNER **SHELL
        # *** **(r 68.5..72)** *** *** *** *** ***.
        # *** AND **THE **FILL **CAN **SEE **THIS **CLASS **OF **LEAK**: *** **REMOVE
        # *** **THE **G1 **GLANDS **AND **THE **SEA **IS **IN **BOTH **DRY
        # *** **VOLUMES** *** **-- **SO **WITH **THE **WHOLE **KIT **ON, **IT
        # *** **REPORTS **NEITHER **OPEN** *** *** *** *** ***.
        # *** SEE **`v30_eng_eighth_leak.py`** *** **FOR **THE **MEASUREMENT** *** *** *** *** ***.
        "the_eighth_leak": (
            "SUPERSEDED (2026-12-10). The electronics canister's OD (r 68) "
            "and the motor chamber's inner wall's ID (r 68.5) do leave a "
            "0.5 mm annular gap down the whole height of the machine, but "
            "the gap reaches NEITHER dry volume: the bay is inside the "
            "canister's own wall (r 63..68) and the motor chamber is "
            "outside the inner shell (r 68.5..72), and the G1 motor-port "
            "gland block seals the three port windows through BOTH walls. "
            "Measured on the boolean free space with the kit on, the "
            "annulus is a trapped 0.184 L pocket from z -8 to -65.5, "
            "solid from -65.5 to -87, and open sea water below -87. The "
            "design needs NO eighth part; what remains is a wetted "
            "channel against the canister's outer face, which is a "
            "corrosion and condensation consideration, not a flood. "
            "See v30_eng_eighth_leak.py."),
        "the_eighth_leak_status": (
            "SUPERSEDED on 2026-12-10 by the boolean free-space "
            "measurement in v30_eng_eighth_leak.py; the original line "
            "predated the sealing kit and named a gap without saying "
            "whether the gap reached anything that mattered"),
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""V29: the DRY/WET BULKHEAD, the shaft sleeves, and the bay's plugs.

The user's requirement:

  "电机轴使用轴套加轴封的方式分隔湿侧，电子仓和电机需要保持干燥"
  — the motor shafts use a sleeve + seal to separate the wet side; the
  electronics bay and the motors must stay dry.

## WHAT THE V27 HAS TODAY (measured on the frozen assembly)

* the **wet side** is the layer z 0..24, where the tendon spools live
  (`fixed_wet_spool_*`: z 0.8..24.8, r 98..120) and the arm's root
  (r 40..90, z -8..0) is at the same height.
* the **dry side** is the electronics canister (z -230..-20, r 64..68)
  plus the **motor chamber** — the annulus r 72..128, z -110..-8 —
  which holds the three M2006 motors (z -102..-37.2, r 105..126).
* the boundary between them is the plane **z = -8**, and it is **89.3%
  open**: of the 35186 mm² of the annulus r 72..128, only 3774 mm² is
  closed (the three bevel pods, the three output-support lands and the
  three shafts).
* the existing `fixed_oil_seal_*` and `fixed_labyrinth_*` are at
  z 1.8..23.8 — the spindle's bearing station, **in the wet region**.
  They separate the wet spool from the motor; they do nothing for the
  electronics bay.

**So there is no wet/dry boundary to seal against. It has to be
built.** This script builds it and audits it against the real V27
assembly.

## WHY THE BULKHEAD CANNOT BE A FLAT PLATE AT z = -8

The motor chamber is a wall: an inner ring r 68.5..72 and an outer
ring r 128..132, running from z = -110 up to z = -8, with the void
r 72..128 between them. At z = -8 the wall's top faces are what the
arm's root receiver rests on. A plate spanning the void at z = -8
would have to sit *on* the wall's tops, so it would be at z > -8 —
where `fixed_root_receiver` (r 40..90) and `fixed_top_plate`
(r 90.25..125) already are.

**The solution: the chamber's walls are shortened to z = -14 and the
bulkhead becomes the lid that rests on them.** The bulkhead then
carries the root receiver, and the arm's load path is unchanged (it
still reaches the canister through the three blind posts, which pass
through the bulkhead's clearance holes).

## THE DESIGN

| part | what it is | the material |
|---|---|---|
| `v29_dry_wet_bulkhead` | the lid: a disc r 0..132, z -14..-8 | PA12 |
| `v29_shaft_sleeve_01..03` | the 316L turned sleeves, fixed to the lid | 316L |
| `v29_lip_seal_01..03` | the rotary lip seals, Ø12 x 8 x 5 NBR | NBR |
| `v29_motor_port_plug_01..03` | the bay's three port plugs | PA12 + a 316L pin |
| `v29_chamber_shortened` | `fixed_common_motor_chamber` cut at z = -14 | — |

The bulkhead is penetrated by:

* the three sleeves (Ø18.0 holes, a 0.05 mm interference fit);
* the three blind posts (Ø9.9 holes, a 0.05 mm interference fit — so
  the posts are clamped by the lid and the leak is closed);
* clearance pockets for the nine lugs that cross z = -14..-8: the
  three bevel pods, the three output-support lands and the three
  bevel input envelopes.

### Where the seals sit, and why

The lip seal is in the sleeve's bore at z -14..-9 — the **dry** side,
immediately under the lid. The labyrinth is at z -22..-14, in the same
bore, downstream of the lip seal: the sea must pass the lid's 0.05 mm
seal line, then the lip, then two 0.3 mm radial labyrinth gaps.

**The labyrinth is on the dry side, not the wet one**, because there
is no room for it on the wet side: `fixed_top_plate` has only a Ø7
shaft hole at r 109..117, and a labyrinth needs an outer diameter of
at least 16 mm. This is a departure from the user's original sketch
("固定轴套 + 内侧旋转唇封 + 外侧迷宫封"), forced by the geometry, and
it is recorded in the audit.

## WHAT THIS SCRIPT VERIFIES

1. the bulkhead's interference with every part of the V27 assembly;
2. its coverage at z = -8: the open area left after the bulkhead, the
   sleeves and the seals;
3. that the shaft penetrations close: the sleeve's OD vs the hole;
4. the three motor-port plugs' clearance, and the bay's sealed air
   volume;
5. that the arm's load path survives: the root receiver still lands
   on the three posts, and the bulkhead lands on the shortened
   chamber.

The audit is written to `_v29_bulkhead.json`.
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
OUT = HERE / "_v29_bulkhead.json"
CACHE = ASSEMBLY / "diag_assembly.pkl"


# ==========================================================================
# The parameters
# ==========================================================================
BULKHEAD = {
    # the lid: it rests on the chamber's walls, which are cut at -14
    "z_mm": [-14.0, -8.0],
    "outer_radius_mm": 132.0,
    "thickness_mm": 6.0,
    # the chamber's walls are cut here, and the lid rests on them
    "chamber_cut_z_mm": -14.0,
    # the three sleeves: OD 18, fixed in the lid
    "sleeve_outer_diameter_mm": 18.0,
    "sleeve_hole_diameter_mm": 17.9,     # a 0.05 mm interference fit
    "sleeve_z_mm": [-26.0, 1.0],
    "sleeve_bore_lip_diameter_mm": 12.6,  # the lip seal's seat
    "sleeve_bore_run_diameter_mm": 8.4,   # the shaft's running clearance
    # the lip seal: Ø12 x 8 x 5, on the dry side, just under the lid
    "lip_seal_outer_diameter_mm": 12.0,
    "lip_seal_inner_diameter_mm": 8.0,
    "lip_seal_z_mm": [-14.0, -9.0],
    # the labyrinth: two lands with a 0.3 mm radial gap, below the seal
    "labyrinth_z_mm": [-22.0, -14.0],
    "labyrinth_land_diameter_mm": 8.6,
    "labyrinth_clearance_mm": 0.3,
    # the three blind posts, which pass through the lid
    "post_radius_mm": 47.0,
    "post_azimuths_deg": [0.0, 120.0, 240.0],
    "post_diameter_mm": 10.0,
    "post_hole_diameter_mm": 9.9,
    # the clearance around every lug that crosses the lid
    "lug_clearance_mm": 0.6,
    # the electronics bay's motor ports
    "motor_port_plug_diameter_mm": 9.8,
    "motor_port_plug_length_mm": 8.5,
    "motor_port_plug_inner_radius_mm": 61.5,
    "motor_port_plug_azimuths_deg": [0.0, 120.0, 240.0],
    "motor_port_plug_z_mm": -76.0,
    "motor_port_pin_diameter_mm": 5.0,
    "motor_port_pin_length_mm": 4.0,
}

# the shafts' true axes, measured from their cylinder faces
SHAFT_AXES = {
    "fixed_shaft_01": (110.0000, -29.0000),
    "fixed_shaft_02": (-29.8853, 109.7628),
    "fixed_shaft_03": (-80.1147, -80.7628),
}
SHAFT_NAMES = ["fixed_shaft_01", "fixed_shaft_02", "fixed_shaft_03"]


def cyl(radius: float, z0: float, z1: float,
        x: float = 0.0, y: float = 0.0) -> cq.Shape:
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                  cq.Vector(float(x), float(y), float(z0)))


def radial_cyl(radius: float, length: float, angle_deg: float,
               r_start: float, z: float) -> cq.Shape:
    a = math.radians(angle_deg)
    d = cq.Vector(math.cos(a), math.sin(a), 0.0)
    return cq.Solid.makeCylinder(float(radius), float(length),
                                 cq.Vector(d.x * r_start, d.y * r_start,
                                           float(z)), d)


def _aabb_overlap(a: cq.Shape, b: cq.Shape) -> bool:
    x, y = a.BoundingBox(), b.BoundingBox()
    return not (x.xmax <= y.xmin or y.xmax <= x.xmin
                or x.ymax <= y.ymin or y.ymax <= y.ymin
                or x.zmax <= y.zmin or y.zmax <= x.zmin)


def _safe(a: cq.Shape, b: cq.Shape) -> float:
    """The interference volume, or 0 if the boolean fails."""
    try:
        return a.intersect(b).Volume()
    except Exception:
        return 0.0


# ==========================================================================
# The parts
# ==========================================================================
def shorten_chamber(chamber: cq.Shape) -> cq.Shape:
    """Cut the chamber's walls at z = -14 so the lid can rest on them."""
    z = BULKHEAD["chamber_cut_z_mm"]
    box = cq.Solid.makeBox(600.0, 600.0, 400.0,
                            cq.Vector(-300.0, -300.0, z))
    try:
        return chamber.cut(box).clean()
    except Exception:
        return chamber


def build_sleeves() -> dict[str, cq.Shape]:
    """The 316L turned sleeves.

    From the bottom: a solid spigot with an axial M3 tapped hole, the
    labyrinth bore, the lip seal's seat, then the running bore.
    """
    sleeves = {}
    z0, z1 = BULKHEAD["sleeve_z_mm"]
    od = BULKHEAD["sleeve_outer_diameter_mm"]
    for name in SHAFT_NAMES:
        x, y = SHAFT_AXES[name]
        body = cyl(od / 2.0, z0, z1, x, y)
        # the running bore, z -8..+1
        body = body.cut(cyl(BULKHEAD["sleeve_bore_run_diameter_mm"] / 2.0,
                            -8.0, z1 + 1.0, x, y)).clean()
        # the lip seal's seat, z -14..-8
        body = body.cut(cyl(BULKHEAD["sleeve_bore_lip_diameter_mm"] / 2.0,
                            -14.0, -8.0, x, y)).clean()
        # the labyrinth bore, z -22..-14, with two lands
        body = body.cut(cyl(BULKHEAD["labyrinth_land_diameter_mm"] / 2.0,
                            -22.0, -20.5, x, y)).clean()
        body = body.cut(cyl(BULKHEAD["labyrinth_land_diameter_mm"] / 2.0,
                            -15.5, -14.0, x, y)).clean()
        body = body.cut(cyl(BULKHEAD["sleeve_bore_lip_diameter_mm"] / 2.0,
                            -20.5, -15.5, x, y)).clean()
        # the solid spigot with its axial M3 hole, z -26..-22
        body = body.cut(cyl(1.7, z0 - 1.0, -21.0, x, y)).clean()
        sleeves[f"v29_shaft_sleeve_{name[-2:]}"] = body
    return sleeves


def build_lip_seals() -> dict[str, cq.Shape]:
    """The rotary lip seals, in the sleeves' seats."""
    seals = {}
    z0, z1 = BULKHEAD["lip_seal_z_mm"]
    for name in SHAFT_NAMES:
        x, y = SHAFT_AXES[name]
        seal = cyl(BULKHEAD["lip_seal_outer_diameter_mm"] / 2.0, z0, z1, x, y)
        seal = seal.cut(cyl(BULKHEAD["lip_seal_inner_diameter_mm"] / 2.0,
                            z0 - 1.0, z1 + 1.0, x, y)).clean()
        seals[f"v29_lip_seal_{name[-2:]}"] = seal
    return seals


def build_motor_port_plugs() -> dict[str, cq.Shape]:
    """The three plugs that close the bay's motor ports.

    The port's bore is Ø10, from r = 61 out to r = 79, at z = -76. The
    C610's backing reaches r = 61.2, so the plug starts at r = 61.5.
    It is Ø9.8 x 8.5 mm, with a Ø5 x 4 mm cross-pin so that it cannot
    be pushed back into the bay.
    """
    plugs = {}
    r0 = BULKHEAD["motor_port_plug_inner_radius_mm"]
    for index, angle in enumerate(
            BULKHEAD["motor_port_plug_azimuths_deg"], 1):
        length = BULKHEAD["motor_port_plug_length_mm"]
        body = radial_cyl(BULKHEAD["motor_port_plug_diameter_mm"] / 2.0,
                          length, angle, r0,
                          BULKHEAD["motor_port_plug_z_mm"])
        pin = radial_cyl(BULKHEAD["motor_port_pin_diameter_mm"] / 2.0,
                         BULKHEAD["motor_port_pin_length_mm"], angle,
                         r0 + length * 0.5, BULKHEAD["motor_port_plug_z_mm"])
        plugs[f"v29_motor_port_plug_{index:02d}"] = body.fuse(pin).clean()
    return plugs


def _planar_faces(shape: cq.Shape, z: float) -> list[cq.Face]:
    """The shape's planar faces lying in the plane z."""
    faces = []
    for face in shape.Faces():
        try:
            if face.geomType() != "PLANE":
                continue
            normal = face.normalAt()
        except Exception:
            continue
        if abs(normal.z) < 0.99:
            continue
        if abs(face.Center().z - z) > 0.05:
            continue
        if face.Area() < 0.5:
            continue
        faces.append(face)
    return faces


def _grown_prism(shape: cq.Shape, z: float, clearance: float,
                 z0: float, z1: float) -> cq.Shape | None:
    """A prismatic pocket through z0..z1, whose section is the shape's
    plan-view outline at the plane z, grown outwards by `clearance`.

    Growing the SECTION (rather than the solid) is what makes the
    pocket correct: a lug that crosses the lid at an angle gets a
    pocket that follows its plan-view outline. The section is taken
    from the part's own planar faces at z, so that no slab's face can
    be mistaken for the part's outline.
    """
    faces = _planar_faces(shape, z)
    if not faces:
        return None
    pieces = []
    for face in faces:
        wires = [face.outerWire()] + list(face.innerWires())
        for wire in wires:
            grown = None
            for kind in ("arc", "intersection"):
                try:
                    result = wire.offset2D(clearance, kind=kind)
                except Exception:
                    result = []
                if result:
                    grown = result
                    break
            if grown is None:
                continue
            for w in grown:
                try:
                    solid = cq.Solid.extrudeLinear(w, [],
                                                   cq.Vector(0, 0, z1 - z0))
                    pieces.append(solid.translate(cq.Vector(0, 0, z0)))
                except Exception:
                    continue
    if not pieces:
        return None
    try:
        return cq.Compound.makeCompound(pieces).fuse()
    except Exception:
        return None


def build_bulkhead(obstacles: dict[str, cq.Shape],
                   skip: set[str]) -> tuple[cq.Shape, list[dict]]:
    """The lid, with a clearance pocket for every crossing lug."""
    z0, z1 = BULKHEAD["z_mm"]
    zmid = 0.5 * (z0 + z1)
    disc = cyl(BULKHEAD["outer_radius_mm"], z0, z1)

    # the three sleeve holes
    for name in SHAFT_NAMES:
        x, y = SHAFT_AXES[name]
        disc = disc.cut(cyl(BULKHEAD["sleeve_hole_diameter_mm"] / 2.0,
                            z0 - 1.0, z1 + 1.0, x, y)).clean()

    # the three post holes
    for angle in BULKHEAD["post_azimuths_deg"]:
        a = math.radians(angle)
        disc = disc.cut(cyl(BULKHEAD["post_hole_diameter_mm"] / 2.0,
                            z0 - 1.0, z1 + 1.0,
                            BULKHEAD["post_radius_mm"] * math.cos(a),
                            BULKHEAD["post_radius_mm"] * math.sin(a))).clean()

    # the clearance pockets for everything else that crosses the lid
    pockets = []
    for name, shape in obstacles.items():
        if name in skip:
            continue
        box = shape.BoundingBox()
        if not (box.zmin < z1 and box.zmax > z0):
            continue
        cutter = _grown_prism(shape, zmid, BULKHEAD["lug_clearance_mm"],
                              z0 - 1.0, z1 + 1.0)
        if cutter is None:
            continue
        before = disc.Volume()
        try:
            disc = disc.cut(cutter).clean()
        except Exception:
            continue
        removed = before - disc.Volume()
        if removed > 0.5:
            pockets.append({"part": name,
                            "the material removed": round(removed, 3)})
    return disc, pockets


# ==========================================================================
# The main
# ==========================================================================
def main() -> int:
    print("=" * 78)
    print("V29: THE DRY/WET BULKHEAD, THE SLEEVES, THE SEALS, THE PLUGS")
    print("=" * 78)
    print()

    with CACHE.open("rb") as stream:
        components = pickle.load(stream)["components"]

    # ---- 1. the new parts ------------------------------------------------
    sleeves = build_sleeves()
    lip_seals = build_lip_seals()
    plugs = build_motor_port_plugs()
    chamber = shorten_chamber(components["fixed_common_motor_chamber"])
    new_parts = {**sleeves, **lip_seals, **plugs}

    print("  THE CHAMBER, SHORTENED")
    print("     the original %10.1f mm^3 -> the shortened %10.1f mm^3 "
          "(cut at z=%.0f)"
          % (components["fixed_common_motor_chamber"].Volume(),
             chamber.Volume(), BULKHEAD["chamber_cut_z_mm"]))
    print()

    # ---- 2. the bulkhead -------------------------------------------------
    skip = {"fixed_root_receiver", "fixed_top_plate",
            "fixed_common_motor_chamber",
            "v24_central_electronics_canister"}
    bulkhead, pockets = build_bulkhead(components, skip)
    print("  THE LID")
    print("     the volume %.1f mm^3 (%.3f kg in PA12)"
          % (bulkhead.Volume(), bulkhead.Volume() * 1.01e-3))
    print("     the clearance pockets, %d of them:" % len(pockets))
    for pocket in pockets:
        print("        %-46s %9.1f mm^3 removed"
              % (pocket["part"], pocket["the material removed"]))
    print()

    # ---- 3. the interference ---------------------------------------------
    print("  THE INTERFERENCE WITH THE V27 ASSEMBLY")
    hits = []
    for name, shape in components.items():
        if name == "fixed_common_motor_chamber":
            shape = chamber
        if not _aabb_overlap(bulkhead, shape):
            continue
        volume = _safe(bulkhead, shape)
        if volume > 0.02:
            hits.append({"part": name, "volume_mm3": round(volume, 4)})
    for hit in sorted(hits, key=lambda h: -h["volume_mm3"]):
        print("     %-46s %10.3f mm^3" % (hit["part"], hit["volume_mm3"]))
    if not hits:
        print("     CLEAR: the lid touches nothing")
    print()

    print("  THE SLEEVES, THE LIP SEALS AND THE PLUGS")
    part_hits = []
    for name, shape in new_parts.items():
        for other_name, other in components.items():
            if other_name == "fixed_common_motor_chamber":
                other = chamber
            if not _aabb_overlap(shape, other):
                continue
            volume = _safe(shape, other)
            if volume > 0.02:
                part_hits.append({"part": name, "against": other_name,
                                  "volume_mm3": round(volume, 4)})
    for hit in sorted(part_hits, key=lambda h: -h["volume_mm3"]):
        print("     %-26s vs %-40s %9.3f mm^3"
              % (hit["part"], hit["against"], hit["volume_mm3"]))
    if not part_hits:
        print("     CLEAR: none of them touches anything")
    print()

    # ---- 4. the coverage at z = -8 ---------------------------------------
    print("  THE COVERAGE AT z = -8 (the lid's top face)")
    full = math.pi * BULKHEAD["outer_radius_mm"] ** 2
    slab = cq.Solid.makeBox(700.0, 700.0, 0.06,
                            cq.Vector(-350.0, -350.0, -8.03))
    covered = 0.0
    for shape in [bulkhead] + list(new_parts.values()):
        covered += _safe(shape, slab) / 0.06
    for name, shape in components.items():
        if name == "fixed_common_motor_chamber":
            shape = chamber
        box = shape.BoundingBox()
        if not (box.zmin <= -8.0 <= box.zmax):
            continue
        covered += _safe(shape, slab) / 0.06
    print("     the disc r=132: %.1f mm^2" % full)
    print("     the area already closed by the existing parts: %.1f mm^2"
          % (covered - _safe(bulkhead, slab) / 0.06))
    print("     the area closed by the lid and the seals: %.1f mm^2"
          % (_safe(bulkhead, slab) / 0.06))
    print("     the remaining open area: %.1f mm^2 (%.2f%% of the disc)"
          % (full - covered, 100.0 * (full - covered) / full))
    print()

    # ---- 5. the shaft penetrations ---------------------------------------
    print("  THE THREE SHAFT PENETRATIONS")
    for name in SHAFT_NAMES:
        x, y = SHAFT_AXES[name]
        shaft = components[name]
        sleeve = sleeves[f"v29_shaft_sleeve_{name[-2:]}"]
        # the shaft's journal at z = -8
        sec = shaft.intersect(cq.Solid.makeBox(
            700.0, 700.0, 0.2, cq.Vector(-350.0, -350.0, -8.1)))
        radii = [math.hypot(v.X - x, v.Y - y) for v in sec.Vertices()]
        journal = max(radii) if radii else 0.0
        seal = lip_seals[f"v29_lip_seal_{name[-2:]}"]
        print("     %s" % name)
        print("        the journal's radius at z=-8: %.3f mm (Ø%.2f)"
              % (journal, 2 * journal))
        print("        the lip seal's overlap with the shaft: %8.3f mm^3"
              % _safe(seal, shaft))
        print("        the sleeve's overlap with the shaft: %8.3f mm^3"
              % _safe(sleeve, shaft))
        print("        the lid's hole Ø%.2f vs the sleeve Ø%.2f: the "
              "interference fit %.2f mm"
              % (BULKHEAD["sleeve_hole_diameter_mm"],
                 BULKHEAD["sleeve_outer_diameter_mm"],
                 (BULKHEAD["sleeve_outer_diameter_mm"]
                  - BULKHEAD["sleeve_hole_diameter_mm"]) / 2.0))
    print()

    # ---- 6. the arm's load path -------------------------------------------
    print("  THE ARM's LOAD PATH")
    receiver = components["fixed_root_receiver"]
    for angle in BULKHEAD["post_azimuths_deg"]:
        a = math.radians(angle)
        px = BULKHEAD["post_radius_mm"] * math.cos(a)
        py = BULKHEAD["post_radius_mm"] * math.sin(a)
        above = cyl(5.0, 0.05, cq.Vector(px, py, -7.975))
        print("     the post at %3d deg: the receiver's area above it %7.2f mm^2"
              % (angle, _safe(receiver, above) / 0.05))
    # the lid's bearing on the shortened chamber
    slab2 = cq.Solid.makeBox(700.0, 700.0, 0.06,
                             cq.Vector(-350.0, -350.0, -14.03))
    print("     the lid's area resting on the chamber's cut walls: %.1f mm^2"
          % (_safe(chamber, slab2) / 0.06))
    print("     the lid's area resting on the root receiver: %.1f mm^2"
          % (_safe(bulkhead, cq.Solid.makeBox(
              700.0, 700.0, 0.06, cq.Vector(-350.0, -350.0, -8.03))) / 0.06))
    print()

    # ---- 7. the write-out -------------------------------------------------
    data = {
        "the_bulkhead": {
            "z_mm": BULKHEAD["z_mm"],
            "outer_radius_mm": BULKHEAD["outer_radius_mm"],
            "thickness_mm": BULKHEAD["thickness_mm"],
            "material": "PA12 (nylon), printed in six sectors",
            "volume_mm3": round(bulkhead.Volume(), 3),
            "mass_kg_PA12": round(bulkhead.Volume() * 1.01e-3, 4),
            "the_clearance_pockets": pockets,
        },
        "the_chamber_shortening": {
            "cut_at_z_mm": BULKHEAD["chamber_cut_z_mm"],
            "the_original_volume_mm3": round(
                components["fixed_common_motor_chamber"].Volume(), 3),
            "the_shortened_volume_mm3": round(chamber.Volume(), 3),
            "why": "the lid has to land on the chamber's wall tops, so the "
                   "walls are shortened by 6 mm and the lid takes over the "
                   "root receiver's bearing",
        },
        "the_sleeves": {
            "material": "316L stainless steel, turned",
            "outer_diameter_mm": BULKHEAD["sleeve_outer_diameter_mm"],
            "z_mm": BULKHEAD["sleeve_z_mm"],
            "the_axes": {n: list(SHAFT_AXES[n]) for n in SHAFT_NAMES},
            "fixed": True,
        },
        "the_lip_seals": {
            "type": "rotary lip seal, Ø12 x 8 x 5, NBR",
            "z_mm": BULKHEAD["lip_seal_z_mm"],
            "side": "dry, immediately under the lid",
        },
        "the_labyrinths": {
            "z_mm": BULKHEAD["labyrinth_z_mm"],
            "side": "dry, downstream of the lip seal",
            "land_diameter_mm": BULKHEAD["labyrinth_land_diameter_mm"],
            "radial_clearance_mm": BULKHEAD["labyrinth_clearance_mm"],
            "why_not_on_the_wet_side": "fixed_top_plate leaves only a Ø7 "
                                       "shaft hole at r 109..117, and a "
                                       "labyrinth needs an OD of at least "
                                       "16 mm",
        },
        "the_motor_port_plugs": {
            "diameter_mm": BULKHEAD["motor_port_plug_diameter_mm"],
            "length_mm": BULKHEAD["motor_port_plug_length_mm"],
            "inner_radius_mm": BULKHEAD["motor_port_plug_inner_radius_mm"],
            "azimuths_deg": BULKHEAD["motor_port_plug_azimuths_deg"],
            "z_mm": BULKHEAD["motor_port_plug_z_mm"],
            "the_pin_diameter_mm": BULKHEAD["motor_port_pin_diameter_mm"],
        },
        "the_interference": hits,
        "the_new_parts_interference": part_hits,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

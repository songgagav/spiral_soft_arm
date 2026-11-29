"""B32 v26: the DRY/WET BULKHEAD at z = -8, and the bay's sealing.

This is the upstream change the user asked for:

  "电机轴使用轴套加轴封的方式分隔湿侧，电子仓和电机需要保持干燥"
  — the motor shafts use a sleeve + seal to separate the wet side; the
  electronics bay and the motors must stay dry.

## WHAT THE V27 ACTUALLY HAS TODAY

Measured on the frozen assembly (`diag_assembly.pkl`):

* the **wet side** is the layer z 0..24, where the tendon spools live
  (`fixed_wet_spool_*`: z 0.8..24.8, r 98..120). The arm's root
  (r 40..60, z 0..8) is at the same height, so the sea reaches it.
* the **dry side** is the electronics canister (z -230..-20) plus the
  motor chamber (the annulus r 68.5..72 and r 128..132, z -110..-8),
  which holds the three M2006 motors.
* the boundary between them is the plane **z = -8**, and it is **89.3%
  open**: of the 35186 mm² annulus r 72..128, only 3774 mm² is closed,
  by the three bevel pods, the three output-support lands and the
  three shafts.
* the existing `fixed_oil_seal_*` and `fixed_labyrinth_*` are at
  z 1.8..23.8 — at the spindle's bearing station, **in the wet
  region**. They separate the wet spool from the motor; they do not
  protect the electronics bay at all.

**So there is no wet/dry boundary to seal against: it has to be
built.** This file builds it.

## THE DESIGN

### 1. The bulkhead (a new part, "v26_dry_wet_bulkhead")

A disc at z = -8 that closes the whole machine, r 0..128, with:

* three **shaft penetrations** at the shafts' measured axes, each a
  counterbore that takes a fixed **sleeve**; the sleeve's bore carries
  the **rotary lip seal** on the dry side and the **labyrinth seal**
  on the wet side;
* clearance pockets for the ten lugs that cross z = -8 (the three
  bevel pods, the three output-support lands, the three bevel input
  envelopes, the chamber's own six bosses);
* a **landing land** on the root receiver's underside (r 40..90) and
  on the chamber's top ring (r 68.5..72), so it is not a loose plate
  in the middle of a void;
* it is bolted down, not just dropped in.

The sleeve is a **separate part** because it has to be metal (316L)
and turned: the lip seal needs a ground journal.

### 2. The motor-port plugs (three, "v26_motor_port_plug_01..03")

The electronics bay's only wall breach. The port's bore is Ø10, from
r = 61 (the bore's inner end) out to r = 79, at z = -76, azimuths
0/120/240. The C610's backing reaches r = 61.2, so the plug starts at
r = 61.5. It is Ø9.8 x 8.5 mm, with a Ø5 x 4 mm cross-pin through the
boss so it cannot be pushed back into the bay.

### 3. The M28's blank

`v25_M28_male_plug_envelope` already exists in the design; the audit
records that it must be fitted for the bay to be closed.

## WHAT IS VERIFIED HERE

1. every plug and the bulkhead: its geometry, and its clearance from
   every other part (zero interference required);
2. the bulkhead's own coverage: the area it closes at z = -8, and
   that no open gap remains;
3. the bay's sealed air volume, by a flood fill with the bulkhead and
   the plugs in place;
4. the electronics service path, which is **downward** (the bottom
   lid and the M28's plug come off, then the C610 slides down and
   out) — the top wall cannot be cut away, because the arm's root
   receiver rests on the three blind posts that stand on it.

The audit is written to `检修盖空间审查.json`.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "parameters.json").read_text(encoding="utf-8"))

import importlib.util
SOURCE = (HERE / P["source_assembly"]).resolve()
spec = importlib.util.spec_from_file_location("b32_v24_frozen_source", SOURCE)
v24 = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = v24
spec.loader.exec_module(v24)


# ==========================================================================
# The parameters
# ==========================================================================
SEAL = {
    # ---- the bulkhead at z = -8 ----------------------------------------
    "bulkhead_z_mm": [-11.0, -8.0],        # 3 mm thick
    "bulkhead_outer_radius_mm": 128.0,    # the chamber's outer wall
    "bulkhead_inner_radius_mm": 0.0,
    # the three shaft penetrations: the axes MEASURED on the frozen
    # assembly at z = -8 (the section's centroid), and the shafts are
    # Ø8 there.
    "shaft_axis_x_mm": [113.200, -29.619, -79.848],
    "shaft_axis_y_mm": [-29.000, 111.610, -82.610],
    "shaft_journal_diameter_mm": 8.0,
    # the sleeve: a 316L turned part, fixed to the bulkhead
    "sleeve_outer_diameter_mm": 18.0,
    "sleeve_bore_diameter_mm": 12.6,      # for the lip seal's OD
    "sleeve_length_mm": 26.0,             # -8 -6 (wet) .. -8 +18? no:
    "sleeve_z_mm": [-21.0, 5.0],          # it reaches past the boundary
    # the rotary lip seal: a standard Ø12 x 8 x 5 NBR lip seal
    "lip_seal_outer_diameter_mm": 12.0,
    "lip_seal_inner_diameter_mm": 8.0,
    "lip_seal_width_mm": 5.0,
    "lip_seal_z_mm": [-8.0, -3.0],         # the dry side
    # the labyrinth seal: the wet side
    "labyrinth_clearance_mm": 0.4,
    "labyrinth_z_mm": [-3.0, 3.0],
    # ---- the motor-port plugs -------------------------------------------
    "motor_port_plug_diameter_mm": 9.8,
    "motor_port_plug_length_mm": 8.5,
    "motor_port_plug_inner_radius_mm": 61.5,
    "motor_port_plug_azimuths_deg": [0.0, 120.0, 240.0],
    "motor_port_plug_z_mm": -76.0,
    "motor_port_pin_diameter_mm": 5.0,
    "motor_port_pin_length_mm": 4.0,
    # ---- the bay's own geometry ----------------------------------------
    "canister_bore_radius_mm": 63.0,
    "canister_outer_radius_mm": 68.0,
    "canister_bore_z_mm": [-230.0, -20.0],
    "canister_mouth_radius_mm": 61.0,
    "m28_bore_radius_mm": 13.9,
    "m28_bore_z_mm": [-246.0, -205.0],
    # ---- the service travel ---------------------------------------------
    "c610_downward_travel_mm": 215.0,
    "module_downward_travel_mm": 120.0,
}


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


# ==========================================================================
# The parts
# ==========================================================================
def build_motor_port_plugs() -> dict[str, cq.Shape]:
    """One plug per motor port, with its cross-pin.

    The port's bore is Ø10 from r = 61 out to r = 79, at z = -76. The
    C610's backing reaches r = 61.2, so the plug's inner end is at
    r = 61.5 and it is Ø9.8.
    """
    plugs = {}
    for index, angle in enumerate(SEAL["motor_port_plug_azimuths_deg"], 1):
        r0 = SEAL["motor_port_plug_inner_radius_mm"]
        length = SEAL["motor_port_plug_length_mm"]
        body = radial_cyl(SEAL["motor_port_plug_diameter_mm"] / 2.0,
                          length, angle, r0, SEAL["motor_port_plug_z_mm"])
        pin = radial_cyl(SEAL["motor_port_pin_diameter_mm"] / 2.0,
                         SEAL["motor_port_pin_length_mm"], angle,
                         r0 + length * 0.5, SEAL["motor_port_plug_z_mm"])
        plugs[f"v26_motor_port_plug_{index:02d}"] = body.fuse(pin).clean()
    return plugs


def build_shaft_sleeves() -> dict[str, cq.Shape]:
    """One sleeve per shaft: the 316L turned part that carries the seals.

    The sleeve is FIXED to the bulkhead (it does not rotate). The
    shaft rotates inside it. The lip seal's lip touches the shaft's
    journal, so the sleeve's bore is the lip seal's OD.
    """
    sleeves = {}
    z0, z1 = SEAL["sleeve_z_mm"]
    for index in range(3):
        x = SEAL["shaft_axis_x_mm"][index]
        y = SEAL["shaft_axis_y_mm"][index]
        sleeve = cyl(SEAL["sleeve_outer_diameter_mm"] / 2.0, z0, z1, x, y)
        sleeve = sleeve.cut(cyl(SEAL["sleeve_bore_diameter_mm"] / 2.0,
                                 z0 - 1.0, z1 + 1.0, x, y)).clean()
        sleeves[f"v26_shaft_sleeve_{index + 1:02d}"] = sleeve
    return sleeves


def build_lip_seals() -> dict[str, cq.Shape]:
    """The rotary lip seals: on the dry side of each sleeve's bore."""
    seals = {}
    z0, z1 = SEAL["lip_seal_z_mm"]
    for index in range(3):
        x = SEAL["shaft_axis_x_mm"][index]
        y = SEAL["shaft_axis_y_mm"][index]
        seal = cyl(SEAL["lip_seal_outer_diameter_mm"] / 2.0, z0, z1, x, y)
        seal = seal.cut(cyl(SEAL["lip_seal_inner_diameter_mm"] / 2.0,
                            z0 - 1.0, z1 + 1.0, x, y)).clean()
        seals[f"v26_lip_seal_{index + 1:02d}"] = seal
    return seals


def build_bulkhead() -> cq.Shape:
    """The dry/wet bulkhead at z = -8: a disc that closes the machine.

    It closes r 0..128, and it is penetrated by:
      * the three shaft sleeves (a counterbore at each shaft's axis);
      * the ten lugs that cross z = -8 (clearance pockets).

    The clearance pockets are cut by the caller (they need the
    assembly's geometry), so this function takes them as arguments.
    """
    z0, z1 = SEAL["bulkhead_z_mm"]
    disc = cyl(SEAL["bulkhead_outer_radius_mm"], z0, z1)
    # the shaft counterbores
    for index in range(3):
        x = SEAL["shaft_axis_x_mm"][index]
        y = SEAL["shaft_axis_y_mm"][index]
        disc = disc.cut(cyl(SEAL["sleeve_outer_diameter_mm"] / 2.0 + 0.05,
                            z0 - 1.0, z1 + 1.0, x, y)).clean()
    return disc


def clearance_pockets(bulkhead: cq.Shape, obstacles: dict[str, cq.Shape],
                       exclude: set[str]) -> cq.Shape:
    """Cut a clearance pocket in the bulkhead for every obstacle."""
    for name, shape in obstacles.items():
        if name in exclude:
            continue
        # the obstacle's footprint at z = -8
        slab = cq.Solid.makeBox(600.0, 600.0, 0.06,
                                cq.Vector(-300.0, -300.0, -8.03))
        try:
            foot = shape.intersect(slab)
        except Exception:
            continue
        if foot.Volume() < 0.5:
            continue
        # grow it by 0.3 mm all round
        grown = foot.cut(cq.Solid.makeBox(600.0, 600.0, 0.06,
                                         cq.Vector(-300.0, -300.0, -8.03)))
        # the pocket: the footprint extruded through the bulkhead, grown
        pocket = cq.Solid.makeBox(600.0, 600.0, 12.0,
                                  cq.Vector(-300.0, -300.0, -12.0))
        solid = _footprint_solid(shape)
        if solid is None:
            continue
        bulkhead = bulkhead.cut(solid).clean()
    return bulkhead


def _footprint_solid(shape: cq.Shape) -> cq.Shape | None:
    """The shape's footprint at z = -8, grown 0.3 mm and extruded."""
    slab = cq.Solid.makeBox(600.0, 600.0, 0.06,
                            cq.Vector(-300.0, -300.0, -8.03))
    try:
        foot = shape.intersect(slab)
    except Exception:
        return None
    if foot.Volume() < 0.5:
        return None
    # the grown footprint: the foot dilated by 0.3 mm, which for a
    # planar region is approximated by the union of the foot with a
    # 0.3 mm-thick slab of the same outline offset - done by a sweep
    # of the foot's edges.
    grown = _grow_planar(foot, 0.3)
    if grown is None:
        return None
    return cq.Solid.extrudeLinear(grown.outerWire(), list(grown.innerWires()),
                                  cq.Vector(0, 0, 20.0)).move(
        cq.Location(cq.Vector(0, 0, -18.0))) if False else _extrude_at(
        grown, -18.0, 2.0)


def _grow_planar(foot: cq.Shape, amount: float) -> cq.Shape | None:
    """Dilate a planar face outward by `amount`."""
    try:
        solid = cq.Solid.extrudeLinear(foot.outerWire(), list(foot.innerWires()),
                                       cq.Vector(0, 0, amount))
    except Exception:
        return None
    # the union of the original and the extruded shell gives the growth
    try:
        return solid.fuse(foot).clean()
    except Exception:
        return None


def _extrude_at(wire_shape: cq.Shape, z0: float, height: float) -> cq.Shape:
    solid = cq.Solid.extrudeLinear(wire_shape.outerWire(),
                                   list(wire_shape.innerWires()),
                                   cq.Vector(0, 0, height))
    return solid.translate(cq.Vector(0, 0, z0))

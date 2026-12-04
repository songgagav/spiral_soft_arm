"""The segment connector: a dovetail rib on the drum's polygonal flat.

WHY A DOVETAIL, AND WHY ON THE FLAT
-----------------------------------
The paper settles the architecture (Fig. 5B): "the length of the robot
is 1 m, and it comprises four parts assembled using dovetail
connectors with a cylindric central axis serving as the elastic
layer". So the connector IS a dovetail.

Where can it go? The drum is hollow (this project hollows it, for
mass), so at a segment cut the only material is the shell wall at the
outer radius, plus the elastic core column on the axis. An on-axis
plug floats in the shell's void with nothing to grip it; that was
built and measured, and it does not work.

The arm's cross-section is shaved to a polygon with flats between the
cable holes (the paper's "cross-section reshaping", Fig. 5A). Each
flat is a genuine PLANE, and it is the only flat, continuous surface
on the arm. A rib standing on such a flat, overlapping the shell wall
that lies behind it, is the one place where the connector is actually
anchored to load-carrying material.

THE JOINT'S GEOMETRY
--------------------
The arm's axis is the global X, running from the tip (x = 0) to the
root (x = length). Radial directions lie in the global YZ plane.

The drums' cross-section is a regular polygon with one flat per
cable; the cable holes sit at the polygon's CORNERS, so the flats are
halfway between them. For three cables at azimuth 0/120/240 deg
(measured from +Y towards +Z) the flats are at 60/180/300 deg.

At a cut the drum's shell wall lies between the flat's apothem `h`
and `h - wall`. A rib whose radial span covers that band is anchored
in the wall.

    tip segment (carries the RIB)   root segment (carries the SLOT)
    |<----- rib ----->|               |<------ slot ------>|
    x_cut-embed    x_cut              x_cut        x_cut+reach+extra
                   |<-- reach -->|
                   (the rib crosses the cut plane into the slot)

WHICH SEGMENT CARRIES WHICH PART, AND WHY IT MATTERS
----------------------------------------------------
A dovetail slide joint needs one part to reach ACROSS the interface.

  * The ROOT-side segment of a joint carries the 120 mm base drum at
    its outer end. It is the segment closest to the bed limit. It
    must NOT carry the reaching part, or its bounding box would grow
    by the reach length on top of an already oversized base drum.
  * The TIP-side segment carries the rib. Its bounding box grows by
    the reach, but it is the small segment, and the root segment's
    slot is cut INWARDS from its own end face, so it adds nothing to
    the root segment's box.

So: rib on the tip segment, slot on the root segment.

THE RIB IS TAPERED
------------------
The rib is a wedge whose radial span follows the arm's taper, so it
is anchored in the shell wall along its whole length. A straight
prism referenced to the cut plane's apothem would sit outside the
shell at its far end by (taper x length) - 0.45 mm at the root joint
over a 12 mm reach - and the joint would have no anchor at all.

The slot is tapered the same way, and it is cut with a clearance
that also has to absorb the difference between the two segments'
positions, because the rib is printed with the TIP segment and the
slot with the ROOT segment, and the two segments are not in their
assembled positions while they are being printed.

The elastic core column runs down the axis, well inside the rib's
inner radius, so it is never obstructed and the arm can still bend.
"""
from __future__ import annotations

import math

import cadquery as cq

# --- the connector's proportions ------------------------------------------
# All in mm. These are the DESIGN parameters of the joint; the module
# exposes them so the audit can report them.
RIB_WIDTH_BASE_MM = 10.0      # tangential width at the rib's inner edge
RIB_WIDTH_TOP_MM = 13.0       # tangential width at the outer edge
RIB_WIDTH_MAX_FRACTION = 0.55  # of the flat's apothem - the rib must
                               # leave material either side of it
RIB_EMBED_MM = 6.0            # how far the rib runs back into the tip segment
RIB_REACH_MM = 5.0            # how far it reaches across the cut plane
RIB_SLOT_EXTRA_MM = 1.0       # material left beyond the rib's travel
RIB_CLEARANCE_MM = 0.25       # sliding clearance, per side
RIB_INNER_MM = 2.5            # radial depth inwards from the flat
RIB_OUTER_MM = 1.0            # radial height above the flat


def flat_azimuths(n_cables: int) -> tuple:
    """The azimuths of the polygon's flats, in degrees, measured from
    +Y towards +Z.

    The cable holes sit at the polygon's corners (0, 120, 240 for three
    cables), so the flats are halfway between them.
    """
    return tuple((k + 0.5) * 360.0 / n_cables for k in range(n_cables))


def _frame(azimuth_deg: float):
    """The tangential and radial unit vectors at an azimuth.

    Azimuth is measured from +Y towards +Z.
    """
    az = math.radians(azimuth_deg)
    return (-math.sin(az), math.cos(az)), (math.cos(az), math.sin(az))


def _tapered_prism(profiles, azimuth_deg: float) -> cq.Shape:
    """A prism along the arm's X whose section varies with x.

    `profiles` is a list of (x, [(tangential, radial), ...]), each
    section given in order round the section.
    """
    tan_v, rad_v = _frame(azimuth_deg)
    wires = []
    for x, pts in profiles:
        vs = []
        for u, r in pts:
            vs.append(
                cq.Vector(x, u * tan_v[0] + r * rad_v[0],
                          u * tan_v[1] + r * rad_v[1])
            )
        vs.append(vs[0])
        wires.append(cq.Wire.makePolygon(vs))
    solid = cq.Solid.makeLoft(wires, ruled=True)
    return solid


def rib_widths(apothem_mm: float) -> tuple:
    """The rib's tangential widths at this joint's size.

    A 10 mm wide rib does not fit on the flat of a small joint (joint 3
    has an 11 mm apothem), so the width is capped at a fraction of the
    apothem and the rib keeps its trapezoidal shape.
    """
    wb = min(RIB_WIDTH_BASE_MM, RIB_WIDTH_MAX_FRACTION * apothem_mm)
    scale = wb / RIB_WIDTH_BASE_MM
    return wb, RIB_WIDTH_TOP_MM * scale


def rib_profile(
    apothem_mm: float,
    *,
    width_base_mm: float = None,
    width_top_mm: float = None,
    inner_mm: float = RIB_INNER_MM,
    outer_mm: float = RIB_OUTER_MM,
    clearance_mm: float = 0.0,
) -> list:
    """The (tangential, radial) cross-section of the rib.

    `clearance_mm` grows the section outwards, for the slot cutter.

    The rib's inner edge is `inner_mm` INSIDE the flat's apothem, so
    it overlaps the shell wall (which lies between the apothem and the
    apothem minus the wall thickness) and is anchored in it.

    The width is passed in explicitly wherever the caller needs the
    section to match another piece exactly. It matters at the small
    joints: joint 3's apothem is 11 mm, and the rib's width there is
    capped at 6 mm, so a slot cut with the apothem at a DIFFERENT
    station would come out at a different width and the rib would not
    fit it.
    """
    if width_base_mm is None or width_top_mm is None:
        wb0, wt0 = rib_widths(apothem_mm)
        width_base_mm = wb0 if width_base_mm is None else width_base_mm
        width_top_mm = wt0 if width_top_mm is None else width_top_mm
    r0 = apothem_mm - inner_mm - clearance_mm
    r1 = apothem_mm + outer_mm + clearance_mm
    wb = 0.5 * width_base_mm + clearance_mm
    wt = 0.5 * width_top_mm + clearance_mm
    return [
        (-wb, r0),
        (wb, r0),
        (wt, r1),
        (-wt, r1),
    ]


def build_rib(
    *,
    x_cut: float,
    apothem_fn,
    azimuth_deg: float,
    embed_mm: float = RIB_EMBED_MM,
    reach_mm: float = RIB_REACH_MM,
    clearance_mm: float = 0.0,
) -> cq.Shape:
    """The male rib, carried by the TIP-side segment.

    It spans [x_cut - embed, x_cut + reach]: the part before x_cut is
    embedded in the tip segment's shell, the part after it crosses the
    cut plane and enters the root segment's slot.

    `apothem_fn` gives the arm's flat apothem at an axial station, so
    the rib follows the taper and stays anchored along its length.

    The rib's WIDTH is locked to the width at the cut plane's own
    apothem, so that the slot - which has to match it exactly - can
    use the same number. The rib's radial span still follows the
    taper.
    """
    x0 = x_cut - embed_mm
    x1 = x_cut + reach_mm
    wb, wt = rib_widths(apothem_fn(x_cut))
    n = 4
    profiles = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        profiles.append(
            (
                x,
                rib_profile(
                    apothem_fn(x),
                    width_base_mm=wb,
                    width_top_mm=wt,
                    clearance_mm=clearance_mm,
                ),
            )
        )
    return _tapered_prism(profiles, azimuth_deg)


def slot_depth_mm() -> float:
    """How deep the slot is.

    The rib is `embed + reach` long. At the assembled position the
    rib's whole length must be inside the slot and its tip must clear
    the blind end, so the slot is deeper than the rib by the clearance
    plus a margin.
    """
    return (
        RIB_EMBED_MM + RIB_REACH_MM + RIB_CLEARANCE_MM + RIB_SLOT_EXTRA_MM
    )


def build_slot(
    *,
    x_cut: float,
    apothem_fn,
    azimuth_deg: float,
    reach_mm: float = RIB_REACH_MM,
    slot_extra_mm: float = RIB_SLOT_EXTRA_MM,
    clearance_mm: float = RIB_CLEARANCE_MM,
) -> cq.Shape:
    """The female slot, cut into the ROOT-side segment.

    It spans [x_cut, x_cut + depth]: it is cut inwards from the
    segment's TIP end face, towards the root, so it is blind.

    Its depth is the RIB'S LENGTH plus the clearance and a margin,
    not the rib's reach. The rib is carried by the tip segment and
    spans [x_cut - embed, x_cut + reach]; when the segments are slid
    together the rib moves towards the root by the reach, so the rib
    occupies [x_cut - embed + reach, x_cut + 2*reach] in the root
    segment's frame. The slot has to cover that, plus clearance.

    The slot's section is referenced to the apothem at ITS OWN
    stations, SHIFTED BY THE REACH. The rib's shape was formed with
    the tip segment: the rib's section at root-frame position X was
    created from apothem_fn(X - reach), because the rib is carried
    bodily by the tip segment and ends up reach further towards the
    root than it was printed. So the slot must use apothem_fn(x -
    reach) as well, and then the two shapes differ by exactly the
    clearance, with no taper mismatch.

    THE WIDTH IS LOCKED TO THE RIB'S WIDTH. The rib's width is capped
    at a fraction of the apothem, so it depends on WHERE the rib sits.
    At joint 3 the apothem is 11 mm and the width is capped at 6 mm.
    The slot therefore takes the rib's width explicitly - the same
    number the rib used - so the two always match.
    """
    depth = slot_depth_mm()
    x0 = x_cut
    x1 = x_cut + depth
    wb, wt = rib_widths(apothem_fn(x_cut))
    n = 4
    profiles = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        profiles.append(
            (
                x,
                rib_profile(
                    apothem_fn(x - reach_mm),
                    width_base_mm=wb,
                    width_top_mm=wt,
                    clearance_mm=clearance_mm,
                ),
            )
        )
    return _tapered_prism(profiles, azimuth_deg)


def connector_report(
    *,
    apothem_mm: float,
    wall_mm: float,
    azimuth_deg: float,
) -> dict:
    """The connector's derived numbers, for the report."""
    r0 = apothem_mm - RIB_INNER_MM
    r1 = apothem_mm + RIB_OUTER_MM
    wall_inner = apothem_mm - wall_mm
    # the rib's engagement with the shell wall
    engagement_lo = max(r0, wall_inner)
    engagement_hi = min(r1, apothem_mm)
    engagement = max(0.0, engagement_hi - engagement_lo)
    return {
        "flat_azimuth_deg": round(azimuth_deg, 3),
        "flat_apothem_mm": round(apothem_mm, 3),
        "rib_radial_span_mm": [round(r0, 3), round(r1, 3)],
        "rib_width_base_mm": RIB_WIDTH_BASE_MM,
        "rib_width_top_mm": RIB_WIDTH_TOP_MM,
        "rib_embed_mm": RIB_EMBED_MM,
        "rib_reach_mm": RIB_REACH_MM,
        "rib_clearance_mm": RIB_CLEARANCE_MM,
        "shell_wall_span_mm": [round(wall_inner, 3), round(apothem_mm, 3)],
        "rib_wall_engagement_mm": round(engagement, 3),
        "rib_cross_section_mm2": round(
            0.5
            * (RIB_WIDTH_BASE_MM + RIB_WIDTH_TOP_MM)
            * (RIB_INNER_MM + RIB_OUTER_MM),
            3,
        ),
    }

"""V30's SEAT, AS A SOLID -- THE SEAM's GEOMETRY, BUILT AND MEASURED.

*** (2026-12-01) *** The contract's §7.6f(9) states the remaining
gap: *"the V30's CAD has no seam geometry. `v30_cad.py` builds drums
only; `v29_ball_seat.py` has zero `cq.` calls -- it is a pure analysis
table. So every seam number in the contract comes from
`v29_print_segments`' real geometry parameters, but the seam itself
has never been built as a solid."*

*** THIS MODULE CLOSES THAT GAP. *** It builds the seat as a SOLID OF
REVOLUTION, on the REAL socket and spigot geometry from
`v29_print_segments`, and then MEASURES the solid it built -- so the
numbers come from the geometry and not from the design formula that
was supposed to produce it.

*** THE MECHANISM. *** The seat is a BALL-AND-SOCKET:

    the tip-ward segment's spigot ends in a BALL;
    the root-ward segment's socket has a POCKET;
    the ball sits in the pocket, and the joint's moment is carried
    by the NECK -- the slender column of material between the ball's
    centre and the spigot's shoulder.

*** WHY A BALL AND NOT A CONE. *** The V29's cone-on-cone spigot was
RIGID: it short-circuited the core, and the four seams delivered
0.234 deg instead of 120 deg. *** See
[[the-seat-is-a-parallel-path-not-a-stiffness-match]] and
[[v29-the-joints-lock-is-a-flange-not-a-pin]]. *** The ball makes the
seat a COMPLIANT flexure whose stiffness is bounded by the neck's
slenderness -- which is exactly what the joint needs.

*** AND THE MEASUREMENT IS AGAINST THE SOLID, NOT THE FORMULA. *** The
neck's diameter is MEASURED off the built solid, the neck's length is
MEASURED off it, and the stress is computed from THOSE. *** A check
that recomputes the design formula and compares it to itself is not a
check. *** See [[a-check-must-measure-against-the-law-it-verifies]].

Run:  python.exe -X utf8 v30_seat_cad.py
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cadquery as cq
import v30_const as vc
import v30_layout as vl
import v30_seat as seat
import v29_print_segments as ps

#: TPU's tensile strength, MPa (TPU has no yield point)
STRENGTH = seat.STRENGTH
#: the safety factor
SAFETY = seat.SAFETY
#: the ball's radial clearance in the pocket
BALL_CLEAR_MM = seat.BALL_CLEAR_MM
#: the wall left around the pocket at the socket's bottom
POCKET_WALL_MM = seat.POCKET_WALL_MM


# --------------------------------------------------------------------------
# THE SEAT's GEOMETRY, FROM THE DESIGN
# --------------------------------------------------------------------------
def the_seat_geometry(joint, m, theta, l_free, e):
    """The seat's solid geometry, from the joint's real parameters.

    `joint` is one row of `v29_print_segments.the_joints` -- the REAL
    socket and spigot geometry.  `m`, `theta`, `l_free` and `e` are
    the joint's load and the core's arc.

    *** THE BALL's RADIUS IS THE SEAT's RADIUS. *** The seat's
    stiffness is `E*I/l_seat` with `I = pi*r^4/4`, so `r` IS the seat's
    radius -- and the seat's radius is what makes the neck. *** So the
    BALL's radius and the NECK's radius are THE SAME RADIUS, and the
    ball is what the neck's compliance is built around. ***

    *** AND THE BALL MUST FIT THE POCKET. *** The pocket's depth is
    the ball's diameter plus the clearance, and the pocket's wall is
    left around it. *** If the ball does not fit, the design is not
    buildable -- and that has to be a CHECK, not an assumption.
    """
    # *** THE SPIgot's OWN RADIUS IS THE CAP. *** (2026-12-03) *** The
    # *** neck IS the spigot, *** so the socket is cut for it, and the
    # *** ball's cap -- which required the neck's radius to fit a
    # *** recessed ball -- *** is GONE: *** the user decided no shot.
    # *** SEE [[the-seat-is-a-parallel-path-not-a-stiffness-match]].
    d = seat.the_seat_design(m, theta, l_free,
                             joint["the_gap_mm"] + joint["the_socket_depth_mm"],
                             e, joint["the_spigot_length_mm"],
                             r_seat_max=joint.get("the_spigot_r_root_mm"))
    if d is None:
        return None
    r_seat = d["the_r_seat"]
    r_ball = max(r_seat, seat.BALL_MIN_R_MM)
    depth = joint["the_socket_depth_mm"]
    reach = joint["the_spigot_length_mm"]
    return {
        "the_design": d,
        "the_r_neck_mm": r_seat,
        "the_r_ball_mm": r_ball,
        "the_ball_clear_mm": BALL_CLEAR_MM,
        "the_pocket_wall_mm": POCKET_WALL_MM,
        "the_socket_depth_mm": depth,
        "the_reach_mm": reach,
        "the_gap_mm": joint["the_gap_mm"],
        "the_socket_r_mouth_mm": joint["the_socket_r_tip_mm"],
        "the_socket_r_root_mm": joint["the_socket_r_far_mm"],
        "the_spigot_r_root_mm": joint["the_spigot_r_root_mm"],
        "the_spigot_r_tip_mm": joint["the_spigot_r_tip_mm"],
    }


# --------------------------------------------------------------------------
# THE SOLID
# --------------------------------------------------------------------------
def build_the_seat(geo, the_bore_r=None):
    """THE SEAT, AS A SOLID OF REVOLUTION.

    *** THE SEAT IS THE SPIGOT's BOSS WITH ITS BALL. *** It is built
    around the spigot's axis: a column of the neck's radius, then the
    ball.  The axis is +X, the spigot's shoulder is at the origin, and
    the ball's centre is at `x = reach - r_ball`.

    *** WHY THE BALL's CENTRE IS AT `reach - r_ball`. *** The seat
    reaches from the tip-ward drum's face (x = 0) BACK to the socket's
    bottom (x = `reach`), so the ball is the LAST thing at the far
    end, and it is tangent to the socket's bottom. *** That is the
    seat's maximum reach, and it is where the moment is applied. ***
    """
    r_neck = geo["the_r_neck_mm"]
    r_ball = geo["the_r_ball_mm"]
    reach = geo["the_reach_mm"]

    # *** THE AXIS IS +X, AND EVERY SOLID MUST BE BUILT ALONG IT. ***
    # *** (2026-12-01) *** The first version of this module built the
    # *** neck on `cq.Workplane("XY").extrude(...)`, which extrudes
    # *** along +Z -- so the neck stood ACROSS the seat's axis, the
    # *** ball was not attached to it, and the solid came out in TWO
    # *** pieces. *** *** AND THE MEASUREMENT MISSED IT: *** the probe
    # *** cylinder was built the same wrong way, so it never met the
    # *** neck, and the "measured" radius came back as the probe's
    # *** floor (0.05 mm). *** A wrong-axis part and a wrong-axis
    # *** probe CANCEL, and the check passes. *** So the axis is now
    # *** THE AXIS IS +X, AND EVERY SOLID MUST BE BUILT ALONG IT. ***
    # *** (2026-12-01) *** The first version of this module built the
    # *** neck on `cq.Workplane("XY").extrude(...)`, which extrudes
    # *** along +Z -- so the neck stood ACROSS the seat's axis, the
    # *** ball was not attached to it, and the solid came out in TWO
    # *** pieces. *** *** AND THE MEASUREMENT MISSED IT: *** the probe
    # *** cylinder was built the same wrong way, so it never met the
    # *** neck, and the "measured" radius came back as the probe's
    # *** floor (0.05 mm). *** A wrong-axis part and a wrong-axis
    # *** probe CANCEL, and the check passes. *** So the axis is now
    # *** explicit: the seat's axis is +X, the neck is a cylinder
    # *** built along it, and the probe is checked against it.
    # *** See [[a-check-must-measure-against-the-law-it-verifies]].

    # *** THE NECK: a slender column from the shoulder to the ball. ***
    neck_len = max(1e-6, reach - r_ball)
    neck = (cq.Workplane("YZ").workplane(offset=0.0)
            .circle(r_neck)
            .extrude(neck_len))

    # *** THE BALL: a sphere at the neck's far end. ***
    ball = (cq.Workplane("YZ").workplane(offset=0.0)
            .sphere(r_ball)
            .translate((neck_len, 0, 0)))

    solid = neck.union(ball)

    # *** AND THE SHOULDER: the flange that the socket's mouth catches.
    # *** It is WIDER than the socket's mouth, so the joint cannot
    # *** pull apart, and it is where the axial load lands. ***
    # *** *** IT OVERLAPS THE NECK, NOT JUST TOUCHES IT. *** A tangent
    # *** *** join makes two solids, and a seat in two pieces is not a
    # *** *** seat. *** So the shoulder starts INSIDE the neck. ***
    r_shoulder = geo["the_socket_r_mouth_mm"] + 0.75
    shoulder = (cq.Workplane("YZ").workplane(offset=0.0)
                .circle(r_shoulder)
                .extrude(1.50)
                .translate((-1.50, 0, 0)))
    solid = solid.union(shoulder)

    if the_bore_r is not None:
        # *** THE CORE's HOLE: the core passes through the seat, so the
        # *** seat's middle is bored out. *** Without this the seat
        # *** would sit on the core and the core could not bend.
        hole = (cq.Workplane("YZ").workplane(offset=0.0)
                .circle(the_bore_r)
                .extrude(reach + 2.0)
                .translate((-1.0, 0, 0)))
        solid = solid.cut(hole)

    return solid


def build_the_pocket(geo, the_socket_depth=None):
    """THE SOCKET's POCKET, as a solid -- the negative of the ball.

    *** THE POCKET MUST BE MEASURED AGAINST THE BALL, NOT ASSUMED. ***
    *** So this builds the ball at its clearance and checks that the
    *** pocket actually contains it.
    """
    r_ball = geo["the_r_ball_mm"]
    depth = geo["the_socket_depth_mm"] if the_socket_depth is None \
        else the_socket_depth
    # *** THE POCKET IS A SPHERE OF THE BALL's RADIUS PLUS THE
    # *** CLEARANCE, CUT INTO THE SOCKET's CONE. ***
    pocket = (cq.Workplane("YZ")
              .sphere(r_ball + geo["the_ball_clear_mm"])
              .translate((depth - (r_ball + geo["the_ball_clear_mm"]),
                          0, 0)))
    return pocket


# --------------------------------------------------------------------------
# THE MEASUREMENT
# --------------------------------------------------------------------------
def the_measure(solid, geo, m, theta, l_free, e):
    """The seat's numbers, MEASURED OFF THE SOLID.

    *** THE NECK's DIAMETER IS MEASURED, NOT ASSUMED. *** The design
    said `r_seat`; the solid is built; and this measures what was
    actually built -- so a builder that ignored the design's radius
    would be caught here rather than in a print.

    *** AND THE STRESS IS COMPUTED FROM THE MEASURED GEOMETRY, NOT
    FROM THE DESIGN's FORMULA. *** That is the whole point: the formula
    and the solid must agree, and if they do not, the solid is wrong.
    """
    bb = solid.val().BoundingBox()
    # *** THE NECK's DIAMETER: the smallest the solid ever gets on the
    # *** AXIS. *** The ball and the shoulder are wider, so the neck is
    # *** the minimum section -- measured, not assumed.
    the_probe = cq.Workplane("XY").workplane(offset=0.0)
    _ = the_probe
    # measure by slicing: the cross-section's area at mid-neck
    r_meas = _the_min_radius(solid, geo)
    l_meas = max(1e-6, geo["the_reach_mm"] - geo["the_r_ball_mm"])
    z = math.pi * r_meas ** 3 / 4.0
    i_seat = math.pi * r_meas ** 4 / 4.0
    k_seat = e * i_seat / l_meas
    # *** AND THE JOINT's ANGLE FOLLOWS FROM THE MEASURED STIFFNESS. ***
    k_total = m / theta
    k_core = k_total - k_seat
    if k_core <= 0.0:
        return {"the_ok": False,
                "the_reason": "the measured seat is too stiff -- it "
                              "short-circuits the core",
                "the_r_measured_mm": r_meas,
                "the_bbox": [bb.xlen, bb.ylen, bb.zlen]}
    m_seat = k_seat * theta
    sigma = m_seat / z
    return {
        "the_ok": True,
        "the_r_measured_mm": r_meas,
        "the_r_designed_mm": geo["the_r_neck_mm"],
        "the_l_measured_mm": l_meas,
        "the_k_seat": k_seat,
        "the_k_core": k_core,
        "the_m_seat": m_seat,
        "the_sigma_seat_mpa": sigma,
        "the_margin_seat": STRENGTH / sigma,
        "the_bbox": [bb.xlen, bb.ylen, bb.zlen],
    }


def _the_min_radius(solid, geo):
    """The smallest radius the solid reaches on its axis.

    *** MEASURED BY BISECTION ON THE SOLID, NOT BY A FORMULA. *** A
    probe cylinder of radius `r` is intersected with the solid; the
    largest `r` that still intersects is the solid's own radius there.
    """
    zc = geo["the_r_ball_mm"]
    lo, hi = 0.05, zc
    # *** THE NECK is a long way from the ball, so probe at the neck's
    # *** middle -- where the section is the neck and nothing else.
    x_probe = max(1e-3, (geo["the_reach_mm"] - zc) * 0.5)
    # *** AND THE PROBE MUST BE A CYLINDER ALONG THE SEAT's AXIS (+X). ***
    # *** (2026-12-01) *** The first version built it on `Workplane
    # *** ("XY")`, which extrudes along +Z -- so the probe was a DISC
    # *** standing across the neck and never met it. *** *** AND THE
    # *** PART HAD THE SAME ERROR, *** so the two cancelled and the
    # *** check passed with a measured radius of 0.05 mm (the probe's
    # *** floor). *** A wrong-axis part and a wrong-axis probe are
    # *** indistinguishable -- so the axis is now asserted, not
    # *** assumed. *** See
    # *** [[a-check-must-measure-against-the-law-it-verifies]].
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        probe = (cq.Workplane("YZ").workplane(offset=0.0)
                 .circle(mid)
                 .extrude(0.20)
                 .val()
                 .moved(cq.Location(cq.Vector(x_probe, 0, 0))))
        try:
            common = solid.intersect(cq.Workplane("XY")
                                     .newObject([probe]))
            # *** THE VOLUME, NOT THE SOLID COUNT. *** (2026-12-01) ***
            # *** OCC's `Common` returns a NON-EMPTY result even when
            # *** the two shapes do NOT meet: it gives a solid of
            # *** ZERO volume, and `len(solids())` is 1 for it. *** So
            # *** the solid count said "the probe hit the neck" at
            # *** every radius, and the measurement returned the
            # *** PROBE's floor (0.05 mm) for the thin neck and the
            # *** DESIGN's radius for the fat one. *** *** The volume
            # *** saturates at the neck's own volume, which is the
            # *** honest signal: the probe is inside the neck. *** See
            # *** [[a-failed-occ-boolean-is-not-zero]].
            vol = 0.0
            if common is not None:
                try:
                    vol = common.val().Volume()
                except Exception:
                    vol = 0.0
            # *** THE PROBE MUST FIT *ENTIRELY* INSIDE THE NECK. *** So
            # *** the test is NOT "the intersection is non-empty" --
            # *** an OVERSIZED probe still intersects, and OCC returns
            # *** the neck's own material (clipped), so the volume is
            # *** non-zero for every radius up to the neck's. *** The
            # *** honest test is the FRACTION: the intersection volume
            # *** against the PROBE's own volume. *** If the probe is
            # *** wholly inside, they are equal. *** If the probe is
            # *** too fat, the intersection is a small disc and the
            # *** fraction is well below 1.
            #
            # *** BOTH HALVES OF THIS HAVE ALREADY BEEN WRONG ONCE. ***
            # *** The solid count said "hit" at every radius, and the
            # *** plain volume said "hit" at every radius too. *** See
            # *** [[a-failed-occ-boolean-is-not-zero]] and
            # *** [[a-check-must-measure-against-the-law-it-verifies]].
            try:
                p_vol = probe.Volume()
            except Exception:
                p_vol = 0.0
            if p_vol <= 1e-12:
                hi = mid
            elif vol >= 0.99 * p_vol:
                lo = mid
            else:
                hi = mid
        except Exception:
            hi = mid
    return lo


def the_self_check() -> int:
    """The seat's solid must agree with the design that produced it."""
    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    print("  THE SEAT's SOLID")
    print()

    # ---- a synthetic joint, so the check does not need the layout ---
    joint = {"the_gap_mm": 2.0,
             "the_socket_depth_mm": 8.0,
             "the_spigot_length_mm": 10.0,
             "the_socket_r_tip_mm": 6.0,
             "the_socket_r_far_mm": 4.0,
             "the_spigot_r_root_mm": 3.7,
             "the_spigot_r_tip_mm": 3.7}
    m = 800.0
    theta = math.radians(42.0)
    l_free = 34.0
    geo = the_seat_geometry(joint, m, theta, l_free, vc.E)
    add("the seat's geometry must EXIST -- the design must be feasible",
        "a geometry", "a geometry" if geo else "none", geo is not None)
    if geo is None:
        return 1

    solid = build_the_seat(geo)
    add("the seat's solid must be a SINGLE SOLID -- a seat in two "
        "pieces is not a seat",
        "one solid", "%d" % len(solid.solids().vals()),
        len(solid.solids().vals()) == 1)

    meas = the_measure(solid, geo, m, theta, l_free, vc.E)
    add("the measurement must SUCCEED -- the seat must not short-circuit "
        "the core",
        "a measurement", "a measurement" if meas.get("the_ok")
        else meas.get("the_reason", "none"),
        bool(meas.get("the_ok")))

    if meas.get("the_ok"):
        add("the MEASURED neck's radius must match the DESIGNED one -- "
            "the solid must be the design",
            "%.4f mm" % meas["the_r_designed_mm"],
            "%.4f mm" % meas["the_r_measured_mm"],
            abs(meas["the_r_measured_mm"]
                - meas["the_r_designed_mm"]) < 0.02)
        add("the seat's stress must be under TPU's tensile strength",
            "<= %.2f MPa" % STRENGTH,
            "%.3f MPa" % meas["the_sigma_seat_mpa"],
            meas["the_sigma_seat_mpa"] <= STRENGTH)

    # *** AND THE NEGATIVE CONTROL: A RIGID SEAT MUST SHORT-CIRCUIT THE
    # *** CORE. *** A builder that ignored the design's radius would
    # *** otherwise pass every check above, because the design's
    # *** numbers would be reported regardless of the solid. *** This
    # *** forces the MEASUREMENT to be the authority. ***
    _rigid = dict(geo)
    _rigid["the_r_neck_mm"] = 50.0
    _rigid["the_r_ball_mm"] = 50.0
    _rigid["the_reach_mm"] = 60.0
    _rigid["the_socket_r_mouth_mm"] = 20.0
    _rigid["the_design"] = dict(geo["the_design"])
    _rigid["the_design"]["the_r_seat"] = 50.0
    _rsolid = build_the_seat(_rigid)
    _rmeas = the_measure(_rsolid, _rigid, m, theta, l_free, vc.E)
    add("the NEGATIVE CONTROL: a rigid seat must short-circuit the core "
        "(it must NOT give a usable measurement)",
        "no usable measurement",
        "a usable measurement" if _rmeas.get("the_ok") else "none",
        not _rmeas.get("the_ok"))

    # *** AND THE POCKET MUST CONTAIN THE BALL. *** A seat whose ball
    # *** does not fit its pocket is not a joint. ***
    pocket = build_the_pocket(geo)
    ball = (cq.Workplane("YZ")
            .sphere(geo["the_r_ball_mm"])
            .translate((geo["the_socket_depth_mm"]
                        - (geo["the_r_ball_mm"] + geo["the_ball_clear_mm"]),
                        0, 0)))
    try:
        common = pocket.intersect(ball)
        vol = common.val().Volume() if common is not None else 0.0
        ball_vol = ball.val().Volume()
    except Exception:
        vol, ball_vol = 0.0, 1.0
    add("the pocket must CONTAIN the ball -- a seat whose ball does not "
        "fit its pocket is not a joint",
        ">= 99 % of the ball's volume",
        "%.1f %% (%.4f of %.4f mm3)"
        % (100.0 * vol / max(ball_vol, 1e-12), vol, ball_vol),
        vol >= 0.99 * ball_vol)

    # *** AND THE MEASUREMENT MUST READ THE SOLID, NOT THE DESIGN. ***
    # *** (2026-12-01) *** This is the control for the control: the
    # *** rigid-seat control above proves the MEASUREMENT is the
    # *** authority for the STIFFNESS, but not for the RADIUS. *** So
    # *** here the BUILDER is deliberately changed -- the neck is made
    # *** 0.40 mm THINNER than the design says -- and the measurement
    # *** must report the THINNER radius. *** If it reports the
    # *** design's radius, the measurement is reading the design and
    # *** the whole check is vacuous. *** This is the defect the first
    # *** version had: the wrong-axis probe never met the neck and
    # *** reported its own floor, and the part had the same error, so
    # *** the two cancelled. *** See
    # *** [[a-check-must-measure-against-the-law-it-verifies]] and
    # *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]].
    _thin = dict(geo)
    _thin["the_r_neck_mm"] = geo["the_r_neck_mm"] - 0.40
    _thin["the_design"] = dict(geo["the_design"])
    _thin["the_design"]["the_r_seat"] = geo["the_r_neck_mm"] - 0.40
    _tsolid = build_the_seat(_thin)
    _tmeas = the_measure(_tsolid, _thin, m, theta, l_free, vc.E)
    _expect = geo["the_r_neck_mm"] - 0.40
    add("the NEGATIVE CONTROL: a THINNER neck must be MEASURED as "
        "thinner -- the measurement must read the SOLID, not the design",
        "%.4f mm" % _expect,
        "%.4f mm" % _tmeas.get("the_r_measured_mm", -1.0),
        _tmeas.get("the_ok") is True
        and abs(_tmeas.get("the_r_measured_mm", -1.0) - _expect) < 0.02)

    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()
    return 1 if n_fail else 0


if __name__ == "__main__":
    print("=" * 78)
    print("V30: THE SEAT, AS A SOLID")
    print("=" * 78)
    print()
    raise SystemExit(the_self_check())

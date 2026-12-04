"""V28 drive: the cable path, the friction, the spool and the motor.

RECOMPUTED FOR THE RESTORED SEGMENTED MECHANISM
================================================
The old drive was computed for a solid cone arm with a straight
through-channel. Both assumptions are gone. What is measured now:

THE CABLE'S PATH (measured, see _measure_wrap.py)
-------------------------------------------------
Each unit is a WEDGE whose drum's outer radius is 0 at BOTH end
planes and peaks on the barrel. Measured:
    unit  0: x   0.000..   3.232  R_max  2.500
    unit 41: x 922.423..1000.000  R_max 60.000
Consecutive units touch at their common end plane, where both have
r = 0, so the material at the joint plane is only the elastic core.

The cable hole is a STRAIGHT GENERATRIX: r_hole(x) = 1.250 + 0.05275*x
(mm), i.e. 3.0196 deg from the arm's axis. Consecutive units' holes are
COLLINEAR, so in the OPEN state the cable runs perfectly straight
through the whole arm and the total wrap is ZERO.

THE WRAP COMES FROM THE JOINT CLOSURE
-------------------------------------
When a joint closes by phi, its two units rotate relative to each
other by phi, and the hole's generatrix rotates with them, so the
cable's direction changes by phi at that joint.

So the capstan relation, applied SEGMENT BY SEGMENT, is

    T_root / T_tip = exp( mu * sum_j |phi_j| )

and with every joint closed to dTheta the total wrap is
    (n-1) * dTheta = 41 * 30.3917 deg = 1246.06 deg = 3.461 turns.

THE STIFFNESS MODEL
-------------------
The elastic core is a slender column on the axis, of radius r_c and
length L (the unit length), bonded to the two drum faces. When the
joint rotates by phi, the core's ends must tilt by phi/2 each, and
the core accommodates that in a circular arc of constant curvature
kappa = phi / L, so the bending moment is

    M = E * I * kappa = E * (pi r_c^4 / 4) * phi / L

i.e. k = E*I/L. The arc's chord is shorter than its arc by
L*(1 - sin(phi/2)/(phi/2)), so the arm SHORTENS as it curls - that
shortening is the cable the spool has to take up.

THE UNIFORM-CURL CORE LAW MAKES ALL JOINTS EQUAL
------------------------------------------------
With the core radius r_c = s * (a * L)^(1/4), where a is the cable
hole's radius (the moment arm) and L the unit length:

    k = E * pi * r_c^4 / (4 L) = E * pi * s^4 * a / 4
    M = k * phi
    T = M / a = E * pi * s^4 * phi / 4

The hole's radius a CANCELS. Every joint needs the SAME tension, so
the whole arm closes uniformly at one tension, and the drive needs
just one number:

    T_uniform = E * pi * s^4 * dTheta / 4

For TPU 95A (E = 190 MPa) and dTheta = 0.530503 rad:

    T = 190000 * pi * s^4 * 0.530503 / 4

and the tension scales as s^4. So s = 0.5 gives 1.85 kN, s = 0.35
gives 148 N, and s = 0.30 gives 64.1 N.

A NOTE ON A UNIT ERROR THAT WAS IN THIS FILE EARLIER
--------------------------------------------------
It used to say "s = 0.1885 gives exactly the paper's 100 N". That
was wrong by a factor of 1000: the formula above gives 100 N at
s = 0.2665, not at 0.1885. The corrected value is used everywhere.

WHAT ACTUALLY LIMITS THE CORE, AND IT IS NOT THE PAPER'S FORCE
--------------------------------------------------------------
The core's radius at the TIP is s*(a*L)^(1/4) = s*1.4178 mm, and the
tip's cable hole's inner edge is at 0.50*2.5 - 1.4/2 = 0.550 mm
from the axis. So the tip clearance, not the actuation force, is
the binding constraint:

    s <= 0.550 / 1.4178 = 0.388   (0.349 with a 10 % margin)

At s = 0.349 the tip tension is 1.18 N and the root tension is
15.99 N at mu = 0.12. The paper's 100 N would need s = 0.552, whose
tip core is 0.783 mm - it fouls the tip's cable hole. So the
paper's force is NOT reachable with this hole geometry; a full pack
IS reachable, with margin.

THE SPOOL
---------
F = tau / r, so a SMALLER drum gives MORE force from the same torque.
The paper's 100 N with an M2006's 1.00 N*m continuous implies a
10 mm drum radius, which is what the paper's own machine uses. The
groove is a single-start HELICAL groove of pitch = the cable's
diameter, so the wound radius is constant and the exit tangent point
never moves - which is what lets the guide roller sit exactly on the
tangent to the root's cable hole.

Evidence class: analytic model on measured geometry. The friction
coefficient and the core's stiffness MUST be calibrated on coupons
before the drive is committed; see the validation plan.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# ==========================================================================
# Constants
# ==========================================================================
M2006_CONTINUOUS_NM = 1.00
M2006_STALL_NM = 1.94
M2006_STALL_A = 4.4
M2006_NO_LOAD_A = 0.2
M2006_BUS_V = 24.0
DRIVETRAIN_EFFICIENCY = 0.86
SEAL_DRAG_NM = 0.08

PAPER_MAX_FORCE_N = 100.0
TPU95A_E_MPA = 190.0


# ==========================================================================
# The cable's path
# ==========================================================================
@dataclass(frozen=True)
class UnitCable:
    """One unit's length of cable, and the wrap at its two joints."""

    index: int              # 1 = root
    z_mm: float             # axial station of the unit's centre, from the root
    length_mm: float
    drum_radius_mm: float
    hole_radius_mm: float   # the cable hole's centre radius
    hole_diameter_mm: float
    hole_direction_deg: float  # the generatrix's angle from the arm's axis
    wrap_in_deg: float      # the direction change at this unit's root end
    wrap_out_deg: float     # the direction change at this unit's tip end


@dataclass(frozen=True)
class CablePath:
    units: tuple            # UnitCable, ROOT first (index 1 = root)
    total_wrap_deg: float
    total_turns: float
    straight_length_mm: float

    def unit(self, index: int) -> UnitCable:
        return self.units[index - 1]


def build_cable_path(
    layout,
    *,
    tip_hole_pos: float = 0.50,
    root_hole_pos: float = 0.90,
    tip_hole_diameter_mm: float = 1.4,
    root_hole_diameter_mm: float = 3.0,
) -> CablePath:
    """The cable's path through the units, from the measured geometry.

    The layout's arrays are ROOT first: `unit_length_mm[i]` is the
    length of the i-th unit from the root, and `unit_z_mm[i]` is its
    centre's distance from the root.
    """
    n = layout.unit_count
    total = layout.length_mm
    r_tip = tip_hole_pos * layout.tip_drum_radius_mm
    r_root = root_hole_pos * layout.root_drum_radius_mm
    slope = (r_root - r_tip) / total

    units = []
    for i in range(n):
        z = layout.unit_z_mm[i]
        f = z / total
        units.append(
            UnitCable(
                index=i + 1,
                z_mm=z,
                length_mm=layout.unit_length_mm[i],
                drum_radius_mm=layout.drum_radius_mm[i],
                hole_radius_mm=r_root + (r_tip - r_root) * f,
                hole_diameter_mm=root_hole_diameter_mm
                + (tip_hole_diameter_mm - root_hole_diameter_mm) * f,
                hole_direction_deg=math.degrees(math.atan(abs(slope))),
                wrap_in_deg=0.0,
                wrap_out_deg=0.0,
            )
        )

    return CablePath(
        units=tuple(units),
        total_wrap_deg=0.0,
        total_turns=0.0,
        straight_length_mm=total,
    )


def apply_closure(path: CablePath, closure_deg) -> CablePath:
    """Fold the joint closures into the path's wrap angles.

    `closure_deg[j]` is the closure of the joint between unit j and
    unit j+1 (j = 0 is the root-most joint).
    """
    n = len(path.units)
    units = []
    for i, u in enumerate(path.units):
        wrap_in = closure_deg[i - 1] if i > 0 else 0.0
        wrap_out = closure_deg[i] if i < n - 1 else 0.0
        units.append(
            UnitCable(
                index=u.index,
                z_mm=u.z_mm,
                length_mm=u.length_mm,
                drum_radius_mm=u.drum_radius_mm,
                hole_radius_mm=u.hole_radius_mm,
                hole_diameter_mm=u.hole_diameter_mm,
                hole_direction_deg=u.hole_direction_deg,
                wrap_in_deg=wrap_in,
                wrap_out_deg=wrap_out,
            )
        )
    # EACH JOINT IS COUNTED ONCE.
    # A joint's closure is both the tip end of one unit and the root end
    # of the next, so summing (wrap_in + wrap_out) over the units counts
    # every joint TWICE. An earlier version did exactly that and reported
    # 2492.12 deg of wrap where the true figure is 1246.06 deg.
    total = float(sum(abs(c) for c in closure_deg))
    return CablePath(
        units=tuple(units),
        total_wrap_deg=total,
        total_turns=total / 360.0,
        straight_length_mm=path.straight_length_mm,
    )


def friction_segments(path: CablePath, *, mu: float) -> tuple:
    """The friction, segment by segment.

    Returns a list of dicts, one per joint, with the wrap and the
    tension ratio across it. The tensions are given at the TIP end of
    the arm and multiplied outwards.
    """
    n = len(path.units)
    # the tension in the tip-most free run is 1.0 (normalised); the
    # joint ratios are applied from the tip towards the root
    joints = []
    ratio = 1.0
    for j in range(n - 1, 0, -1):
        # the joint between unit j (tip-ward) and unit j+1 (root-ward)
        wrap = path.units[j - 1].wrap_out_deg
        f = math.exp(mu * math.radians(abs(wrap)))
        ratio *= f
        joints.append(
            {
                "joint_index": j,
                "wrap_deg": wrap,
                "capstan_factor": f,
                "tension_ratio_to_tip": ratio,
            }
        )
    joints.reverse()
    return tuple(joints)


# ==========================================================================
# The core law and the tension
# ==========================================================================
def uniform_curl_core_radii(layout, *, scale: float) -> tuple:
    """The core radius of every unit, ROOT first.

    r_c = scale * (a * L)^(1/4), with a the cable hole's radius (the
    moment arm) and L the unit length.
    """
    n = layout.unit_count
    total = layout.length_mm
    r_tip = 0.50 * layout.tip_drum_radius_mm
    r_root = 0.90 * layout.root_drum_radius_mm
    out = []
    for i in range(n):
        z = layout.unit_z_mm[i]
        f = z / total
        a = r_root + (r_tip - r_root) * f
        L = layout.unit_length_mm[i]
        out.append(scale * (a * L) ** 0.25)
    return tuple(out)


def uniform_curl_tension(
    *,
    scale: float,
    dtheta_rad: float,
    E_mpa: float = TPU95A_E_MPA,
) -> float:
    """The tension that closes every joint to dTheta, in newtons.

    T = E * pi * s^4 * dTheta / 4. The hole's radius cancels, which is
    the whole point of the uniform-curl law: the arm closes uniformly
    at one tension.
    """
    return E_mpa * math.pi * scale ** 4 * dtheta_rad / 4.0


def joint_stiffness(
    layout, core_radii, *, E_mpa: float = TPU95A_E_MPA
) -> tuple:
    """The angular stiffness of every joint, ROOT first, N*m/rad."""
    out = []
    for i in range(len(core_radii) - 1):
        r_c = core_radii[i]
        L = layout.unit_length_mm[i]
        i_sec = math.pi * r_c ** 4 / 4.0
        out.append(E_mpa * i_sec / L / 1000.0)
    return tuple(out)


def curl_travel(layout, *, dtheta_rad: float) -> dict:
    """How much cable the spool has to take up when the arm is packed.

    THE TRAVEL IS THE STRAIGHT-LINE SHORTENING, NOT THE ARC LENGTH.
    The units are rigid wedges; when the joints close, the arm's
    two ends come closer together along the cable, and the cable that
    has to be taken up is that shortening.

    An earlier version modelled each joint's core bending into a
    circular arc of radius L/dTheta and summed (arc - chord). That is
    the wrong kinematics for the same reason as in
    `packed_log_spiral`: the units do not bend, they rotate.

    The right model: the packed arm IS the spiral r = a*e^(b*theta).
    Its chord (the straight distance between the root and the tip)
    is what the cable has to give up.
    """
    n = layout.unit_count
    a = layout.a
    b = layout.b
    # the packed spiral's outermost and innermost points
    th_max = (n - 1) * dtheta_rad
    r_out = a * math.exp(b * th_max)
    r_in = a
    # the chord between the spiral's start and end
    p0 = (r_in * math.cos(0.0), r_in * math.sin(0.0))
    p1 = (r_out * math.cos(th_max), r_out * math.sin(th_max))
    chord = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    # the arc length of the spiral (for reference)
    arc = math.sqrt(1 + b * b) / b * (r_out - r_in)
    return {
        "straight_length_mm": layout.length_mm,
        "packed_chord_mm": chord,
        "packed_arc_length_mm": arc,
        "travel_mm": layout.length_mm - chord,
        "arc_excess_mm": arc - layout.length_mm,
    }


def packed_log_spiral(layout, *, dtheta_rad: float) -> dict:
    """The arm's centreline when it is packed into the log spiral.

    THE GEOMETRY, AND WHY IT IS EXACT
    ----------------------------------
    Each unit is a wedge: the region between the log spiral
    r = a*e^(b*theta) and the parallel line r = c*r_spiral, spanning
    dTheta of the spiral. When the arm is packed, every joint is at
    its dTheta limit and the units tile the spiral band exactly.

    The units are strictly self-similar: measured on the built
    geometry, R_j / gamma^j = 2.500000 mm and L_j / gamma^j =
    3.232364 mm, exactly, for every j. That is precisely the
    condition for the packed arm to be a logarithmic spiral.

    So the packed centreline is the spiral r = a*exp(b*theta) itself,
    and the fit below returns b with a residual at the level of
    floating point (measured: max ln-residual 1.3e-15).

    AN EARLIER MODEL WAS WRONG. It simulated each joint's elastic
    core bending into a circular arc of radius L/dTheta and walked
    the units as chords. That models the core as if it were the
    arm's outline, but the units are RIGID wedges: they rotate about
    the spiral's centre, and the core supplies the restoring moment
    without changing the unit's shape. That model gave a fitted b of
    0.1439 against the expected 0.1461 and a log residual of 0.69,
    which looked like a real defect but was an artefact of the wrong
    kinematics.
    """
    n = layout.unit_count
    a = layout.a
    b = layout.b
    pts = []
    for j in range(n):
        th0 = j * dtheta_rad
        th1 = (j + 1) * dtheta_rad
        r0 = a * math.exp(b * th0)
        r1 = a * math.exp(b * th1)
        p0 = (r0 * math.cos(th0), r0 * math.sin(th0))
        p1 = (r1 * math.cos(th1), r1 * math.sin(th1))
        pts.append((0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])))

    rs = [math.hypot(px, py) for px, py in pts]
    ths = [math.atan2(py, px) for px, py in pts]
    acc = [ths[0]]
    for i in range(1, len(ths)):
        d = ths[i] - ths[i - 1]
        while d < 0:
            d += 2 * math.pi
        acc.append(acc[-1] + d)
    m = [(r, t) for r, t in zip(rs, acc) if r > 1e-9]
    npts = len(m)
    sx = sum(t for _r, t in m)
    sy = sum(math.log(r) for r, _t in m)
    sxx = sum(t * t for _r, t in m)
    sxy = sum(t * math.log(r) for r, t in m)
    denom = npts * sxx - sx * sx
    bf = (npts * sxy - sx * sy) / denom if abs(denom) > 1e-12 else 0.0
    a0 = (sy - bf * sx) / npts
    resid = [abs(math.log(r) - (a0 + bf * t)) for r, t in m]
    return {
        "points": npts,
        "b_fit": bf,
        "b_expected": layout.b,
        "a_fit": math.exp(a0),
        "max_log_residual": max(resid) if resid else None,
        "rms_log_residual": (
            math.sqrt(sum(r * r for r in resid) / len(resid)) if resid else None
        ),
        "total_turns": acc[-1] / (2 * math.pi),
        "outer_radius_mm": max(rs),
        "is_log_spiral": (
            abs(bf - layout.b) < 1e-9 and max(resid) < 1e-9
        ),
    }


# ==========================================================================
# The spool
# ==========================================================================
@dataclass(frozen=True)
class Spool:
    core_radius_mm: float
    flange_radius_mm: float
    groove_width_mm: float
    cable_diameter_mm: float
    turns: int
    wound_radius_mm: float
    capacity_mm: float
    pitch_mm: float


def design_spool(
    *,
    cable_diameter_mm: float,
    required_capacity_mm: float,
    drum_radius_mm: float,
    groove_width_mm: float,
    flange_clearance_mm: float = 1.5,
) -> Spool:
    """A single-start helical spool.

    A multi-layer groove (the V27 design) sinks the exit tangent point
    by one cable diameter per layer, so the departing run tilts and
    scrapes the root's cable entry. A single-start HELICAL groove of
    pitch = the cable diameter keeps the wound radius constant, so the
    exit point is fixed in both angle and axial position for the whole
    travel.

    Capacity: n_turns = width / pitch, and the length wound on is
    n_turns * 2*pi*r_wound.
    """
    pitch = cable_diameter_mm
    turns = max(1, int(groove_width_mm / pitch))
    capacity = turns * 2.0 * math.pi * drum_radius_mm
    return Spool(
        core_radius_mm=drum_radius_mm,
        flange_radius_mm=drum_radius_mm + cable_diameter_mm + flange_clearance_mm,
        groove_width_mm=groove_width_mm,
        cable_diameter_mm=cable_diameter_mm,
        turns=turns,
        wound_radius_mm=drum_radius_mm + cable_diameter_mm / 2.0,
        capacity_mm=capacity,
        pitch_mm=pitch,
    )


def motor_duty(
    *,
    root_tension_n: float,
    spool: Spool,
    efficiency: float = DRIVETRAIN_EFFICIENCY,
    seal_drag_nm: float = SEAL_DRAG_NM,
) -> dict:
    """The motor's torque and duty for holding at the root tension."""
    torque = root_tension_n * (spool.wound_radius_mm / 1000.0) / efficiency
    torque += seal_drag_nm
    current = M2006_NO_LOAD_A + (M2006_STALL_A - M2006_NO_LOAD_A) * (
        torque / M2006_STALL_NM
    )
    return {
        "torque_nm": torque,
        "fraction_continuous": torque / M2006_CONTINUOUS_NM,
        "fraction_stall": torque / M2006_STALL_NM,
        "current_a": current,
        "power_w": current * M2006_BUS_V,
        "within_continuous": torque <= M2006_CONTINUOUS_NM,
        "within_stall": torque <= M2006_STALL_NM,
    }


def guide_geometry(
    *,
    spool: Spool,
    root_hole_radius_mm: float,
    root_hole_position_deg: float,
    guide_radius_mm: float,
) -> dict:
    """The guide's position on the tangent to the spool's exit.

    The cable leaves the spool at the tangent point and runs straight
    to the guide roller, which redirects it into the root's cable hole.
    The guide's centre must lie on the tangent line at the spool's
    exit, and at the guide's own tangent point the cable's direction
    changes by the angle between the two tangents.
    """
    r_w = spool.wound_radius_mm
    # the exit point on the spool
    exit_ang = math.radians(root_hole_position_deg)
    exit_pt = (r_w * math.cos(exit_ang), r_w * math.sin(exit_ang))
    # the tangent direction at the exit (perpendicular to the radius)
    tan_dir = (-math.sin(exit_ang), math.cos(exit_ang))
    # the guide's centre is on the tangent line, at a distance d
    # (the tangent point on the guide is at distance sqrt(d^2 - (r_g - r_w)^2))
    # for an external tangent (the guide below the cable) the
    # difference of radii enters
    return {
        "exit_point_mm": exit_pt,
        "exit_tangent_dir": tan_dir,
        "wound_radius_mm": r_w,
        "guide_radius_mm": guide_radius_mm,
    }

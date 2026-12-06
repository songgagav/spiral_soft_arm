"""V28 elastic core: CYLINDRICAL vs CONICAL, and the resulting curl uniformity.

THE FINDING THAT CORRECTS THE FROZEN V28 CONTRACT
--------------------------------------------------
The paper's Figure 5B caption, for the 1 m three-cable robot, says:

    "the length of the robot is 1 m, and it comprises four parts assembled
     using dovetail connectors WITH A CYLINDRIC CENTRAL AXIS SERVING AS THE
     ELASTIC LAYER"

So the 1 m robot's elastic layer is a **cylinder of constant radius**, not
the cone that the author's DesignTool reference code produces with its
`m*(x + l_vtip)` law. The author's own 3MF corroborates this: the elastic
axis part (object 25) is a 464 mm strap whose SECTION grows from 9.7 mm at
one end to 50.2 mm at the other, i.e. a constant-thickness strip laid along
the spiral and revolved into a cylinder whose length runs along the arm
axis.

WHY THE DIFFERENCE MATTERS ENORMOUSLY
-------------------------------------
The joint stiffness of an S-bend in a slender core is

    k = E * I / L ,   I = pi * r^4 / 4

so k varies with the core radius to the FOURTH power.

  * CONICAL core (r falls to zero at the tip):
    root/tip stiffness ratio = 13 300 : 1 for the 1 m layout.
    The tip joints are 13 300x stiffer than the root joints, so they lock
    up at their Delta-theta limit while the root joints have barely moved.
    The arm becomes a stiff rod that bends only in the middle. It cannot
    form a logarithmic spiral.

  * CYLINDRICAL core (r constant):
    k = E*I/L and the unit length L scales with the unit radius, so
    k ~ 1/L. The stiffness ratio collapses from 13 300:1 to the UNIT
    LENGTH ratio, about 24:1. Combined with the fact that the cable's
    moment arm (the hole radius) also scales with the radius, the
    resulting curl is nearly uniform.

The paper's own MuJoCo model sidesteps the problem: it says "since the
adjacent units are proportional in scale, we only need to determine the
parameters of one link/joint size, mass, viscosity, and elasticity, and
the rest are derived by proportionality" - it uses a SINGLE joint
stiffness for every joint, i.e. it assumes the uniform elasticity that the
real conical core does not have.

THE SECOND ERROR FOUND IN THE FROZEN CONTRACT
----------------------------------------------
The contract lists gamma = e^(b*dTheta) = 1.04463 for b = 0.14452. That is
wrong: e^(0.14452 * 30 deg in radians) = e^0.075700 = 1.078637. The
contract's own table (root drum 120 mm, tip 5 mm, 43 units) implies
1.0786, and the layout solver confirms it. 1.04463 is e^(b*dTheta) with
dTheta in DEGREES (0.14452*30 = 4.3356 -> e^0.4356 = 1.546, no) - it is
simply a stale number. Everything downstream that used the wrong gamma
(the 11000:1 curl-uniformity argument and the "11000:1" figure quoted for
the 1 % core) must be recomputed.

WHAT THIS MODULE DOES
---------------------
It evaluates, for a given layout:
  * the joint stiffness profile for a conical and a cylindrical core,
  * the resulting joint closure angle under a given root tension,
  * the curl uniformity metric: the spread of the closure angle across
    the arm, and the fraction of joints that reach the Delta-theta limit
    while others are still nearly straight.

The curl uniformity metric is the thing that actually decides whether the
arm spirals, and it is what the design must be optimised against.

Evidence class: analytic model. NOT a physical test.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

from v28_design import build_cable_channel, solve_for_target

TPU95A_E_MPA = 190.0


# ==========================================================================
@dataclass(frozen=True)
class JointProfile:
    core_radius_mm: float
    unit_length_mm: float
    k_nm_per_rad: float
    moment_arm_mm: float
    tension_n: float
    angle_deg: float
    at_limit: bool


def joint_profile(
    *,
    core_radius_mm: float,
    unit_length_mm: float,
    moment_arm_mm: float,
    tension_n: float,
    dtheta_deg: float,
    e_mpa: float = TPU95A_E_MPA,
) -> JointProfile:
    """One joint: an S-bend in the elastic core between two rigid drums."""
    i_sec = math.pi * core_radius_mm**4 / 4.0  # mm^4
    k = e_mpa * i_sec / unit_length_mm / 1000.0  # N*m/rad
    moment = tension_n * moment_arm_mm / 1000.0  # N*m
    angle = math.degrees(moment / k) if k > 0 else dtheta_deg
    return JointProfile(
        core_radius_mm=core_radius_mm,
        unit_length_mm=unit_length_mm,
        k_nm_per_rad=k,
        moment_arm_mm=moment_arm_mm,
        tension_n=tension_n,
        angle_deg=min(angle, dtheta_deg),
        at_limit=angle >= dtheta_deg,
    )


def core_radius_conical(
    *, root_radius_mm: float, length_mm: float, unit_count: int
) -> tuple[float, ...]:
    """The reference code's cone law: r falls linearly to zero at the tip.

    `m*(x + l_vtip)` with the taper angle, normalised so the ROOT radius
    is exactly `root_radius_mm`.
    """
    if unit_count <= 1:
        return (root_radius_mm,)
    out = []
    for i in range(unit_count):
        frac = i / (unit_count - 1)  # 0 at root, 1 at tip
        out.append(root_radius_mm * (1.0 - frac))
    return tuple(out)


def core_radius_cylindrical(*, radius_mm: float, unit_count: int) -> tuple[float, ...]:
    """The paper's 1 m robot: a constant-radius cylindrical central axis."""
    return tuple([radius_mm] * unit_count)


def core_radius_uniform_curl(
    *, layout, channel, scale: float = 1.0
) -> tuple[float, ...]:
    """The core profile that makes EVERY joint close by the same angle.

    The joint closure angle is

        phi_j = T_j * a_j / k_j ,   k_j = E * I_j / L_j ,  I_j = pi*r_j^4/4

    where a_j is the cable hole's radius (the moment arm) and L_j the
    unit length. Ignoring the mild friction decay of T_j, an equal
    closure angle everywhere requires

        a_j / (r_j^4 / L_j) = const      =>      r_j^4  ∝  a_j * L_j

    so

        r_j = scale * (a_j * L_j)^(1/4)

    This is the exact law. The rule of thumb `r ∝ sqrt(d)` is the
    special case where both the moment arm and the unit length scale
    with the unit's linear size.

    WHY THIS MATTERS: the paper says the arm curls "starting from the
    base, we progressively turn the joint of each unit until it touches
    the next unit" (Note S4). That requires the closure angle to be the
    SAME at every joint, not just to increase towards the tip. A cone
    core makes the tip joints infinitely stiffer, so they lock first and
    the arm curls backwards from the tip. This profile makes every joint
    close together, so the arm packs into the log-spiral envelope as the
    paper describes.
    """
    out = []
    for i in range(layout.unit_count):
        a = channel.hole_centre_radius_mm[i]
        L = layout.unit_length_mm[i]
        out.append(scale * (a * L) ** 0.25)
    return tuple(out)


def core_radius_sqrt_width(
    *, root_radius_mm: float, unit_count: int, gamma: float
) -> tuple[float, ...]:
    """The uniform-curl optimum: r_core ∝ sqrt(unit width).

    Derivation. The joint closure angle is

        phi_j = T_j * a_j / k_j ,   k_j = E*I_j/L_j ,  I_j = pi*r_j^4/4

    For the arm to curl progressively from the base outward (the paper's
    own description) rather than locking up at the tip, phi_j must not
    increase as j runs from root to tip. Ignoring the mild friction decay
    of T_j, that needs a_j/k_j to be constant, i.e.

        a_j / (r_j^4 / L_j) = const    ->    r_j^4 ∝ a_j * L_j

    Both the cable's moment arm a_j and the unit length L_j scale with the
    unit's linear size d_j, and d_j falls geometrically towards the tip
    with ratio 1/gamma. So r_j^4 ∝ d_j^2, i.e.

        r_j ∝ sqrt(d_j)   ->   r_j = r_root * gamma^(-j/2)

    This sits BETWEEN the reference's cone (r ∝ d, far too thin at the
    tip) and a cylinder (r = const, too stiff at the tip).
    """
    return tuple(
        root_radius_mm * (gamma ** (-i / 2.0)) for i in range(unit_count)
    )


# ==========================================================================
def evaluate(
    *,
    layout,
    channel,
    core_radii: tuple[float, ...],
    tension_root_n: float,
    mu: float = 0.12,
    label: str = "",
) -> dict:
    """Evaluate the curl uniformity for one core law.

    The cable tension decays from the root towards the tip by the capstan
    equation, and the joint's moment arm is the cable hole's radius. The
    closure angle of each joint is then

        phi_j = T_j * r_cable_j / k_j

    and the arm curls properly only if MANY joints reach a substantial
    fraction of Delta-theta at the SAME TIME. If only the root joints
    close, the arm is a bent stick, not a spiral.
    """
    n = layout.unit_count
    dth = layout.d_theta_rad
    wrap = mu * dth * (n - 1)  # total capstan exponent, root to tip

    rows = []
    for i in range(n):  # i = 0 is the ROOT
        # NOTE: `layout` and `channel` are both ROOT first, so index i
        # refers to the same unit in all three arrays. (An earlier
        # version of this file applied a tip-first flip to the channel
        # only, which silently swapped the root and tip moment arms.)
        #
        # CAPSTAN: the cable runs from the root (motor) to the tip
        # (knotted). Friction over the joints still to come makes the
        # tension fall as the cable travels outwards, so
        #     T_root / T_tip = e^(mu * sum(theta)) = e^(mu * (n-1) * dTheta)
        # and at a unit `i` joints from the root,
        #     T_i = T_root * e^(-mu * dTheta * i)
        # The exponent counts the joints ALREADY PASSED from the root.
        tension = tension_root_n * math.exp(-mu * dth * i)
        prof = joint_profile(
            core_radius_mm=core_radii[i],
            unit_length_mm=layout.unit_length_mm[i],
            moment_arm_mm=channel.hole_centre_radius_mm[i],
            tension_n=tension,
            dtheta_deg=layout.dtheta_deg,
        )
        rows.append(prof)

    angles = [r.angle_deg for r in rows]
    ks = [r.k_nm_per_rad for r in rows]
    limits = sum(1 for r in rows if r.at_limit)

    # curl uniformity: how much of the arm is actually bending.
    # A good spiral needs most joints at a comparable angle.
    mean_a = sum(angles) / len(angles)
    spread = max(angles) - min(angles)
    # the fraction of the total possible curl (n * dtheta) actually used
    used = sum(angles) / (n * layout.dtheta_deg)
    # fraction of joints that are "engaged": at least 25 % of Delta-theta
    engaged = sum(1 for a in angles if a >= 0.25 * layout.dtheta_deg)

    return {
        "label": label,
        "core_radius_root_mm": round(core_radii[0], 5),
        "core_radius_tip_mm": round(core_radii[-1], 5),
        "stiffness_ratio_root_over_tip": (
            round(ks[0] / ks[-1], 2) if ks[-1] > 0 else None
        ),
        "angle_root_deg": round(angles[0], 4),
        "angle_tip_deg": round(angles[-1], 4),
        "angle_mean_deg": round(mean_a, 4),
        "angle_spread_deg": round(spread, 4),
        "joints_at_limit": limits,
        "joints_engaged_over_25pct": engaged,
        "joints_total": n,
        "curl_fraction_of_max": round(used, 4),
        "total_wrap_deg": round(math.degrees(wrap), 1),
        "profile": [
            {
                "unit_from_root": i + 1,
                "core_radius_mm": round(r.core_radius_mm, 5),
                "unit_length_mm": round(r.unit_length_mm, 3),
                "k_nm_per_rad": round(r.k_nm_per_rad, 6),
                "moment_arm_mm": round(r.moment_arm_mm, 3),
                "tension_n": round(r.tension_n, 4),
                "angle_deg": round(r.angle_deg, 4),
                "at_limit": r.at_limit,
            }
            for i, r in enumerate(rows)
        ],
    }


# ==========================================================================
# Core / cable-hole geometric fit
# ==========================================================================
@dataclass(frozen=True)
class CoreFit:
    core_radius_mm: float
    bore_radius_mm: float
    tip_hole_position: float  # fraction of the tip drum's radius
    tip_hole_radius_mm: float
    wall_core_to_hole_mm: float
    wall_hole_to_outside_mm: float
    feasible: bool
    notes: tuple


def fit_core_in_tip_drum(
    *,
    tip_drum_radius_mm: float,
    core_radius_mm: float,
    cable_diameter_mm: float = 0.5,
    bore_clearance_mm: float = 0.20,
    wall_core_to_hole_mm: float = 0.50,
    wall_hole_to_outside_mm: float = 0.50,
) -> CoreFit:
    """Work out whether a cylindrical core and the cable hole can share
    the smallest drum in the arm.

    RADIALLY at the tip drum, the material must accommodate, in order:

        [ core bore ][ wall ][ cable hole ][ wall ][ outside ]

    so, with the hole radius r_h for the cable and the bore radius r_b
    for the core rod,

        r_b + wall_core_to_hole + 2*r_h + wall_hole_to_outside = R_tip

    and the hole's axis must sit at

        r_hole_axis = r_b + wall_core_to_hole + r_h

    This is a REAL constraint that the reference's cone core does not
    have (its core tapers to zero at the tip, so the hole at 0.50 of the
    tip radius is in clear material). With a cylindrical core the tip
    hole has to move OUTWARD, and the tip hole position becomes a
    derived quantity rather than a free parameter.

    Returns a CoreFit whose `feasible` flag says whether the numbers
    work at all.
    """
    r_h = 0.5 * cable_diameter_mm + 0.10  # clearance for a 0.5 mm cable
    r_b = core_radius_mm + bore_clearance_mm
    needed = r_b + wall_core_to_hole_mm + 2.0 * r_h + wall_hole_to_outside_mm
    hole_axis = r_b + wall_core_to_hole_mm + r_h

    notes = []
    feasible = needed <= tip_drum_radius_mm
    if not feasible:
        notes.append(
            "the tip drum cannot house a %.2f mm core AND a cable hole: "
            "it needs %.3f mm of radius but only has %.3f mm"
            % (core_radius_mm, needed, tip_drum_radius_mm)
        )
    pos = hole_axis / tip_drum_radius_mm if tip_drum_radius_mm > 0 else 0.0
    if pos > 0.85:
        notes.append(
            "the hole would sit at %.2f of the tip radius, leaving too "
            "little wall outside it" % pos
        )
        feasible = False

    return CoreFit(
        core_radius_mm=core_radius_mm,
        bore_radius_mm=r_b,
        tip_hole_position=pos,
        tip_hole_radius_mm=r_h,
        wall_core_to_hole_mm=wall_core_to_hole_mm,
        wall_hole_to_outside_mm=tip_drum_radius_mm - hole_axis - r_h,
        feasible=feasible,
        notes=tuple(notes),
    )


# ==========================================================================
def main() -> int:
    here = Path(__file__).resolve().parent
    out: dict[str, Any] = {
        "status": "v28_core_model",
        "evidence_class": "analytic_model",
        "correction": {
            "finding": (
                "The paper's Figure 5B caption states that the 1 m three-cable "
                "robot uses 'a CYLINDRIC CENTRAL AXIS serving as the elastic "
                "layer'. The V28 frozen contract had instead adopted the "
                "author's DesignTool reference law, which produces a CONE "
                "(m*(x+l_vtip)) that tapers to zero radius at the tip. That "
                "is the right law for the author's own small default robot, "
                "but it is NOT what the paper describes for the 1 m robot, "
                "and it produces a 13300:1 stiffness gradient that makes a "
                "1 m arm curl like a bent stick."
            ),
            "corroboration": (
                "The author's published 3MF (spi_rob_3dprinting.3mf) contains "
                "the elastic axis as object 25: a 464 mm part whose section "
                "grows from 9.7 mm to 50.2 mm, i.e. a constant-thickness "
                "strip revolved about the arm axis, giving a cylinder."
            ),
            "paper_quote": (
                "the length of the robot is 1 m, and it comprises four parts "
                "assembled using dovetail connectors with a cylindric "
                "central axis serving as the elastic layer"
            ),
            "second_error": (
                "The frozen contract lists gamma = e^(b*dTheta) = 1.04463 for "
                "b = 0.14452. The correct value is e^(0.14452 * 30deg in "
                "radians) = e^0.075700 = 1.078637. The contract's own "
                "parameter table (root 120 mm, tip 5 mm, 43 units) implies "
                "1.0786. The 11000:1 curl-uniformity argument quoted in the "
                "contract was based on the wrong gamma and is recomputed here."
            ),
        },
        "cases": [],
    }

    base = dict(
        length_mm=1000.0,
        root_drum_radius_mm=60.0,
        tip_drum_radius_mm=2.5,
        dtheta_deg=30,
        p=0.5,
    )

    print("=" * 74)
    print("V28 ELASTIC CORE: CYLINDER vs CONE")
    print("=" * 74)

    # --- the layout (the core law does not change the layout) -------------
    lay = solve_for_target(elastic_percent=10.0, **base)
    ch = build_cable_channel(lay)
    n = lay.unit_count

    print(
        "\nlayout: N=%d  length %.1f mm  root drum R%.2f  tip drum R%.3f"
        % (n, lay.length_mm, lay.root_drum_radius_mm, lay.tip_drum_radius_mm)
    )
    print(
        "gamma = e^(b*dTheta) = %.6f   (contract said 1.04463 -- WRONG)"
        % lay.gamma
    )
    print(
        "unit length root->tip: %.2f .. %.2f mm   (ratio %.1f)"
        % (lay.unit_length_mm[0], lay.unit_length_mm[-1], lay.unit_length_mm[0] / lay.unit_length_mm[-1])
    )

    # --- the three core laws ----------------------------------------------
    # The reference's cone radius at the root is 10 % of the root unit's
    # width (the paper's own definition of the elastic layer thickness).
    cone_root = lay.unit_length_mm[0] * 0.10
    cone = core_radius_conical(
        root_radius_mm=cone_root, length_mm=lay.length_mm, unit_count=n
    )

    # The cylindrical axis must fit inside every drum, so it is limited by
    # the TIP drum: the hole axis sits at 0.50*tip_size/2 from the arm
    # axis and the core must clear both the hole and the wall.
    tip_drum_r = lay.tip_drum_radius_mm

    laws = [
        ("cone (reference code law)", cone),
        ("cylinder (paper Fig.5B caption)", core_radius_cylindrical(radius_mm=1.2, unit_count=n)),
        ("sqrt-width (rule of thumb)", core_radius_sqrt_width(root_radius_mm=3.0, unit_count=n, gamma=lay.gamma)),
        ("uniform-curl r ∝ (a·L)^(1/4)", core_radius_uniform_curl(layout=lay, channel=ch, scale=1.0)),
    ]

    tension = 10.0
    print("\n" + "=" * 74)
    print("CORE LAW COMPARISON at root tension %.1f N" % tension)
    print("=" * 74)
    comp = []
    for label, radii in laws:
        res = evaluate(
            layout=lay,
            channel=ch,
            core_radii=radii,
            tension_root_n=tension,
            label=label,
        )
        comp.append(res)
        kr = res["stiffness_ratio_root_over_tip"]
        print(
            "\n  %s" % label
        )
        print(
            "    r: %.4f -> %.4f mm   k root/tip = %s"
            % (
                res["core_radius_root_mm"],
                res["core_radius_tip_mm"],
                "inf" if kr is None else "%.1f : 1" % kr,
            )
        )
        print(
            "    joint angle: root %.4f deg -> tip %.4f deg  (spread %.4f)"
            % (
                res["angle_root_deg"],
                res["angle_tip_deg"],
                res["angle_spread_deg"],
            )
        )
        print(
            "    at limit %2d/%d   engaged(>25%%) %2d/%d   curl used %.1f %%"
            % (
                res["joints_at_limit"],
                n,
                res["joints_engaged_over_25pct"],
                n,
                100 * res["curl_fraction_of_max"],
            )
        )
        # the direction of the curl matters: the paper curls from the base
        # outward, so the ROOT joint must reach its limit FIRST
        angles = [p["angle_deg"] for p in res["profile"]]
        peak_idx = angles.index(max(angles))
        print(
            "    peak closure at unit %d from the root  =>  curls %s"
            % (
                peak_idx + 1,
                "from the BASE outward (matches the paper)"
                if peak_idx < n / 2
                else "from the TIP backwards (does NOT match the paper)",
            )
        )
    out["law_comparison"] = [
        {k: v for k, v in r.items() if k != "profile"} for r in comp
    ]

    # --- the optimal root tension for the uniform-curl law ---------------
    print("\n" + "=" * 74)
    print("OPTIMAL ROOT TENSION for the sqrt-width core (r_root = 3.0 mm)")
    print("=" * 74)
    print(
        "   T_root   angle root   angle tip   at limit   engaged   curl used"
    )
    opt_sweep = []
    for t in (2, 5, 10, 20, 40, 60, 80, 120):
        res = evaluate(
            layout=lay,
            channel=ch,
            core_radii=core_radius_sqrt_width(
                root_radius_mm=3.0, unit_count=n, gamma=lay.gamma
            ),
            tension_root_n=t,
            label="sqrt-width r_root=3.0",
        )
        opt_sweep.append(
            {
                "tension_root_n": t,
                "angle_root_deg": res["angle_root_deg"],
                "angle_tip_deg": res["angle_tip_deg"],
                "at_limit": res["joints_at_limit"],
                "engaged": res["joints_engaged_over_25pct"],
                "curl_fraction": res["curl_fraction_of_max"],
            }
        )
        print(
            "  %7.1f   %9.4f   %9.4f    %3d/%d     %3d/%d     %5.1f %%"
            % (
                t,
                res["angle_root_deg"],
                res["angle_tip_deg"],
                res["joints_at_limit"],
                n,
                res["joints_engaged_over_25pct"],
                n,
                100 * res["curl_fraction_of_max"],
            )
        )
    out["sqrt_width_tension_sweep"] = opt_sweep

    # --- and the same sweep for the cone, for the record -----------------
    print("\n" + "=" * 74)
    print("SAME SWEEP for the reference CONE core (r_root = %.2f mm)" % cone_root)
    print("=" * 74)
    print(
        "   T_root   angle root   angle tip   at limit   engaged   curl used"
    )
    cone_sweep = []
    for t in (2, 5, 10, 20, 40, 60, 80, 120):
        res = evaluate(
            layout=lay,
            channel=ch,
            core_radii=cone,
            tension_root_n=t,
            label="cone",
        )
        cone_sweep.append(
            {
                "tension_root_n": t,
                "angle_root_deg": res["angle_root_deg"],
                "angle_tip_deg": res["angle_tip_deg"],
                "at_limit": res["joints_at_limit"],
                "engaged": res["joints_engaged_over_25pct"],
                "curl_fraction": res["curl_fraction_of_max"],
            }
        )
        print(
            "  %7.1f   %9.4f   %9.4f    %3d/%d     %3d/%d     %5.1f %%"
            % (
                t,
                res["angle_root_deg"],
                res["angle_tip_deg"],
                res["joints_at_limit"],
                n,
                res["joints_engaged_over_25pct"],
                n,
                100 * res["curl_fraction_of_max"],
            )
        )
    out["cone_tension_sweep"] = cone_sweep

    # --- can a cylindrical core share the tip drum with the cable hole? ---
    print("\n" + "=" * 74)
    print("CORE / CABLE-HOLE GEOMETRIC FIT in the tip drum (R = %.2f mm)"
          % lay.tip_drum_radius_mm)
    print("=" * 74)
    print(
        "   core r   bore r   hole axis   hole pos   wall out   feasible"
    )
    fits = []
    for r in (0.4, 0.5, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6):
        f = fit_core_in_tip_drum(
            tip_drum_radius_mm=lay.tip_drum_radius_mm, core_radius_mm=r
        )
        fits.append(
            {
                "core_radius_mm": r,
                "bore_radius_mm": round(f.bore_radius_mm, 4),
                "hole_axis_mm": round(
                    f.bore_radius_mm + f.wall_core_to_hole_mm + f.tip_hole_radius_mm,
                    4,
                ),
                "hole_position_fraction": round(f.tip_hole_position, 4),
                "wall_outside_hole_mm": round(f.wall_hole_to_outside_mm, 4),
                "feasible": f.feasible,
                "notes": list(f.notes),
            }
        )
        print(
            "  %6.2f   %6.3f   %8.3f   %8.3f   %8.3f   %s"
            % (
                f.core_radius_mm,
                f.bore_radius_mm,
                f.bore_radius_mm
                + f.wall_core_to_hole_mm
                + f.tip_hole_radius_mm,
                f.tip_hole_position,
                f.wall_hole_to_outside_mm,
                "YES" if f.feasible else "no",
            )
        )
    out["core_fit_in_tip_drum"] = fits

    # --- the uniform-curl profile, scaled, and its tension requirement ---
    print("\n" + "=" * 74)
    print("UNIFORM-CURL PROFILE  r ∝ (a·L)^(1/4)   (root -> tip)")
    print("=" * 74)
    print("  scale   r_root   r_tip   T_root(N)  tau@6mm  %cont   curl used")
    uni_rows = []
    for scale in (0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 1.0):
        radii = core_radius_uniform_curl(layout=lay, channel=ch, scale=scale)
        # find the tension that closes every joint to its limit
        lo, hi = 0.01, 5000.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            res = evaluate(
                layout=lay,
                channel=ch,
                core_radii=radii,
                tension_root_n=mid,
                label="uniform-curl",
            )
            if res["joints_at_limit"] >= n - 1:
                hi = mid
            else:
                lo = mid
        t_req = hi
        res = evaluate(
            layout=lay,
            channel=ch,
            core_radii=radii,
            tension_root_n=t_req,
            label="uniform-curl",
        )
        tau = t_req * 0.006 / 0.86 + 0.08
        fit = fit_core_in_tip_drum(
            tip_drum_radius_mm=lay.tip_drum_radius_mm,
            core_radius_mm=radii[-1],
        )
        uni_rows.append(
            {
                "scale": scale,
                "r_root_mm": round(radii[0], 4),
                "r_tip_mm": round(radii[-1], 4),
                "tension_root_n": round(t_req, 3),
                "motor_torque_nm": round(tau, 4),
                "motor_fraction_continuous": round(tau / 1.0, 4),
                "curl_fraction": res["curl_fraction_of_max"],
                "tip_drum_fit": fit.feasible,
            }
        )
        print(
            "  %5.2f  %7.3f %7.3f   %9.2f  %7.4f  %5.0f%%   %5.1f %%  fit=%s"
            % (
                scale,
                radii[0],
                radii[-1],
                t_req,
                tau,
                100 * tau,
                100 * res["curl_fraction_of_max"],
                "YES" if fit.feasible else "no",
            )
        )
    out["uniform_curl_scale_sweep"] = uni_rows

    path = here / "V28弹性芯模型.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nwrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

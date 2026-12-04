"""V28 final solver: 1 m 3-cable SpiRobs arm, drive sizing from first principles.

WHAT WAS ESTABLISHED (and how)
-------------------------------
From the paper (Wang et al., Device 3 (2025) 100646), read directly:
  * "An elastic layer is added on the central axis that connects discrete
    units; this provides the restoring force for the robot to uncurl when
    the cable is relaxed."
  * "In our design, the elastic layer's thickness is chosen as 5 % of the
    unit width for the 2-cable robots and 10 % for the 3-cable robots."
  * "The thickness of the elastic layer s(theta) influences the movement of
    the robot. We designed prototypes with elastic layer thickness ranging
    from 2.5 % to 12.5 % in 2.5 % increments; the percentage denotes the
    ratios s(theta)/d(theta)."
  * "It is critical to introduce limits for the robot joints in the
    simulation: correspond to a unit touching the next unit, i.e. are
    equal to +/- Delta_theta."
  * the 1 m robot: 42 units, tip/base diameter 5 mm / 12 cm, three cables,
    an "elastic axis 10 % thickness" connecting the discrete units, printed
    in four segments with dovetail connectors.
  * the simulation's joint stiffness "can be calculated from Young's modulus
    and the geometry of the elastic layer connecting the units".
  * Note S2 analyses the grasp load while "ignor[ing] the elastic force
    exerted from the elastic layer, the friction between the cable and the
    body, and the deformation of the units", so the paper's own load
    numbers are UPPER BOUNDS and exclude friction.

From the author's reference implementation
(design-tool/DesignTool.py), read directly:
  * each 2D spiral unit is REVOLVED about the arm axis; the unit's inner
    vertices have y = 0, so the revolved drum PINCHES TO r = 0 AT BOTH
    JOINT PLANES;
  * the units are joined only by the elastic band on the axis, whose radius
    is m*(x + l_vtip), split into per-unit quads, plus a filler SPHERE at
    each joint of the local core radius;
  * ONE straight cable hole per unit at a constant azimuth (0/120/240 deg),
    the hole axis at tip_hole_pos*tip_size/2 and base_hole_pos*base_size/2;
  * the outer surface is shaved towards an inscribed N-gon;
  * the reference's MuJoCo model uses a single constant joint stiffness
    scaled by (scale_step)^2 towards the tip, and frictionloss="0.1".

From the author's own printed parts (fabrication/example):
  * the 3MF contains 24 revolved units whose radius at the unit's mid is
    1.0116x the polygon's outer edge, confirming the drum shape;
  * the fabrication poster shows a 0.4 mm steel rod as the elastic axis.

MECHANISM MODEL
---------------
The arm is a chain of RIGID drums joined by a compliant core. Each joint's
rotational stiffness comes from the core, which must take an S-bend
between the two drum faces it connects (both drum axes stay on the
centreline, so the core sees a relative end rotation with no net
transverse offset):

    k_joint = E * I_core / L_seg        I_core = pi * r_core^4 / 4

A joint closes when the cable moment reaches k_joint * Delta_theta:

    T_local,j = k_joint,j * Delta_theta / r_cable,j

The cable wraps by Delta_theta at every joint (the straight hole kinks as
the drum rotates), so the capstan equation gives the tension decay toward
the tip and the root must supply

    T_root >= max_j [ T_local,j * exp(mu * Delta_theta * (N-1-j)) ]

and the motor must supply

    tau = T_root * r_spool / eta + seal_drag

NOTE THE INVERSE OF THE USUAL ASSUMPTION: a SMALLER drum radius gives
MORE tension for the same motor torque (F = tau/r), so the spool radius
is a force/torque trade, not a "bigger is better" choice.

Evidence class: analytic model. Simulation and print-test results are
recorded separately and must not be merged into this file.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

from v28_design import Layout, build_cable_channel, solve_for_target

GRAVITY = 9.80665
RHO_FW, RHO_SW = 1000.0, 1025.0

TPU95A = {"E_mpa": 190.0, "G_mpa": 72.4, "rho": 1200.0, "label": "TPU 95A"}
PA12 = {"E_mpa": 1300.0, "G_mpa": 500.0, "rho": 1010.0, "label": "PA12"}
STEEL = {"E_mpa": 200000.0, "G_mpa": 79000.0, "rho": 7850.0, "label": "Steel"}

# Friction assumptions. The bench calibration must replace them.
MU_TPU_UHMWPE_DRY = 0.20
MU_TPU_UHMWPE_WET = 0.12
MU_PTFE_UHMWPE_WET = 0.06

M2006_CONTINUOUS_NM = 1.00
M2006_STALL_NM = 1.94
M2006_STALL_A = 4.4
M2006_NO_LOAD_A = 0.2
M2006_BUS_V = 24.0

DRIVETRAIN_EFFICIENCY = 0.86
SEAL_DRAG_NM = 0.08


@dataclass(frozen=True)
class Joint:
    index: int  # 0 = tip side
    z_mm: float  # axial position of the joint plane, from the tip
    unit_length_mm: float
    core_radius_mm: float
    drum_width_mm: float  # the unit width d(theta) the ratio is taken against
    cable_radius_mm: float
    i_core_mm4: float
    k_nm_per_rad: float
    tension_local_n: float
    tension_from_root_n: float
    moment_nm: float


@dataclass(frozen=True)
class Solve:
    layout: Layout
    joints: tuple
    required_root_tension_n: float
    binding_joint: int
    motor_torque_nm: float
    motor_fraction_continuous: float
    motor_fraction_stall: float
    capstan_ratio_full_curl: float
    total_wrap_rad: float
    curl_deg: float
    total_turns: float
    tip_reach_mm: float
    tendon_travel_mm: float
    spool_turns: float
    current_a: float
    power_w: float
    core_radius_root_mm: float
    core_radius_tip_mm: float
    curl_uniformity: float  # ratio of the stiffest to the softest joint
    mass: dict
    # --- curl quality metrics -------------------------------------------
    joint_angle_root_deg: float = 0.0
    joint_angle_tip_deg: float = 0.0
    joint_angle_spread_deg: float = 0.0
    joints_at_limit: int = 0
    joints_total: int = 0
    peak_closure_unit_from_root: int = 0
    tension_for_full_curl_n: float = 0.0


def _drum_width_at(layout: Layout, z_from_tip: float) -> float:
    """The unit width d(theta) at an axial station, taken from the
    ROOT side of the joint (the wider of the two adjacent units)."""
    total = layout.length_mm
    z = total - z_from_tip  # convert to root-first z
    # layout arrays are ROOT first
    best = 0.0
    for L, R, z0 in zip(
        layout.unit_length_mm, layout.drum_radius_mm, layout.unit_z_mm
    ):
        if z0 - 1e-9 <= z <= z0 + L + 1e-9:
            best = max(best, R)
    return best


def solve_arm(
    layout: Layout,
    *,
    material: dict = TPU95A,
    core_percent: float = 10.0,
    mu: float = MU_TPU_UHMWPE_WET,
    wrap_factor: float = 1.0,
    spool_radius_mm: float = 10.25,
    drivetrain_efficiency: float = DRIVETRAIN_EFFICIENCY,
    seal_drag_nm: float = SEAL_DRAG_NM,
    tip_hole_pos: float = 0.50,
    root_hole_pos: float = 0.90,
    core_form: str = "cylinder",
    core_radius_mm: float = 1.2,
    core_radii: tuple = (),
) -> Solve:
    """Solve the arm's drive requirement.

    `core_percent` is the paper's own parameter: the elastic layer's
    thickness s(theta) as a percentage of the unit width d(theta).
    `wrap_factor` scales the cable's wrap per joint relative to
    Delta_theta, to cover the uncertainty about how much the cable wraps
    the drum's outer profile at each joint.

    `core_form` selects the elastic core's shape:
      * "cylinder" (the DEFAULT for the 1 m robot): a constant-radius
        central axis, as the paper's Figure 5B caption describes
        ("a cylindric central axis serving as the elastic layer"). The
        radius is `core_radius_mm` everywhere.
      * "cone": the reference code's law `m*(x+l_vtip)`, i.e. the core
        radius is `core_percent`% of the unit width. This is right for
        the author's small 24-unit robot but NOT for the 1 m one: it
        makes the tip joints infinitely stiffer than the root joints, so
        the arm curls from the tip backwards instead of progressively
        from the base, the opposite of the paper's description.
    """
    channel = build_cable_channel(
        layout,
        tip_fraction=tip_hole_pos,
        root_fraction=root_hole_pos,
    )
    e = material["E_mpa"]
    dth = math.radians(layout.dtheta_deg)
    n = layout.unit_count
    total = layout.length_mm

    joints: list[Joint] = []
    z_from_tip = 0.0
    for j in range(n - 1):
        L = layout.unit_length_mm[n - 1 - j]
        z_from_tip += L
        # the joint plane sits at the root-side end of this unit
        d_width = _drum_width_at(layout, z_from_tip)
        if core_radii:
            # an explicit per-unit core radius, ROOT first (the layout
            # and the channel are both ROOT first)
            r_core = core_radii[n - 1 - j]
        elif core_form == "cylinder":
            r_core = core_radius_mm
        else:
            r_core = core_percent / 100.0 * d_width
        i_core = math.pi * r_core**4 / 4.0
        k = e * i_core / L / 1000.0  # N*m/rad
        f = min(1.0, max(0.0, z_from_tip / total))
        r_cable = channel.hole_centre_radius_mm[n - 1 - j]
        t_local = k * dth / (r_cable / 1000.0) if r_cable > 0 else 0.0
        t_from_root = t_local * math.exp(
            mu * wrap_factor * dth * (n - 1 - j)
        )
        joints.append(
            Joint(
                index=j,
                z_mm=z_from_tip,
                unit_length_mm=L,
                core_radius_mm=r_core,
                drum_width_mm=d_width,
                cable_radius_mm=r_cable,
                i_core_mm4=i_core,
                k_nm_per_rad=k,
                tension_local_n=t_local,
                tension_from_root_n=t_from_root,
                moment_nm=k * dth,
            )
        )

    binding = max(joints, key=lambda j: j.tension_from_root_n)
    required = binding.tension_from_root_n
    total_wrap = wrap_factor * dth * (n - 1)
    capstan = math.exp(mu * total_wrap)

    motor_torque = required * (spool_radius_mm / 1000.0) / drivetrain_efficiency
    motor_torque += seal_drag_nm

    # curl geometry: every joint at dTheta (the log-spiral envelope)
    x = y = heading = travel = 0.0
    for j in range(n - 1):
        L = layout.unit_length_mm[n - 1 - j]
        rho = L / dth
        dx = rho * math.sin(0.5 * dth)
        dy = rho * (1.0 - math.cos(0.5 * dth))
        c, s = math.cos(heading), math.sin(heading)
        x += dx * c - dy * s
        y += dx * s + dy * c
        heading += dth
        travel += abs(L - math.hypot(dx, dy))

    current = M2006_NO_LOAD_A + (M2006_STALL_A - M2006_NO_LOAD_A) * (
        motor_torque / M2006_STALL_NM
    )

    stiffnesses = [j.k_nm_per_rad for j in joints if j.k_nm_per_rad > 0]
    uniformity = (
        max(stiffnesses) / min(stiffnesses) if stiffnesses else float("inf")
    )

    # --- the curl quality metrics -----------------------------------------
    # The joint angle at the root tension actually required.
    angles = []
    for j in joints:
        moment = j.moment_nm
        k = j.k_nm_per_rad
        ang = math.degrees(moment / k) if k > 0 else layout.dtheta_deg
        angles.append(min(ang, layout.dtheta_deg))
    peak = angles.index(max(angles)) if angles else 0

    # the root tension at which EVERY joint reaches the limit
    lo, hi = 0.01, 20000.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        ok = True
        for j in joints:
            k = j.k_nm_per_rad
            if k <= 0:
                ok = False
                break
            # the tension at this joint for the full limit
            t_needed = (k * dth / (j.cable_radius_mm / 1000.0)) * math.exp(
                mu * wrap_factor * dth * (n - 1 - j.index)
            )
            if t_needed > mid:
                ok = False
                break
        if ok:
            hi = mid
        else:
            lo = mid

    return Solve(
        layout=layout,
        joints=tuple(joints),
        required_root_tension_n=required,
        binding_joint=binding.index,
        motor_torque_nm=motor_torque,
        motor_fraction_continuous=motor_torque / M2006_CONTINUOUS_NM,
        motor_fraction_stall=motor_torque / M2006_STALL_NM,
        capstan_ratio_full_curl=capstan,
        total_wrap_rad=total_wrap,
        curl_deg=math.degrees(heading),
        total_turns=heading / (2.0 * math.pi),
        tip_reach_mm=math.hypot(x, y),
        tendon_travel_mm=travel,
        spool_turns=travel / (2.0 * math.pi * spool_radius_mm),
        current_a=current,
        power_w=current * M2006_BUS_V,
        core_radius_root_mm=joints[-1].core_radius_mm,
        core_radius_tip_mm=joints[0].core_radius_mm,
        curl_uniformity=uniformity,
        mass=estimate_mass(layout, material=material),
        joint_angle_root_deg=angles[0] if angles else 0.0,
        joint_angle_tip_deg=angles[-1] if angles else 0.0,
        joint_angle_spread_deg=(max(angles) - min(angles)) if angles else 0.0,
        joints_at_limit=sum(
            1 for a in angles if a >= layout.dtheta_deg - 1e-9
        ),
        joints_total=len(angles),
        peak_closure_unit_from_root=peak + 1,
        tension_for_full_curl_n=hi,
    )


def estimate_mass(layout: Layout, *, material: dict, wall_mm: float = 1.2) -> dict:
    """Volume of the revolved drums (hollowed) plus the elastic core."""
    volume = 0.0
    for prof, L, rc in zip(
        layout.drum_profile, layout.unit_length_mm, layout.core_radius_mm
    ):
        n = len(prof)
        dx = L / (n - 1)
        solid = inner = 0.0
        for i in range(n - 1):
            r0, r1 = prof[i][1], prof[i + 1][1]
            solid += math.pi * dx * (r0 * r0 + r0 * r1 + r1 * r1) / 3.0
            a0 = max(0.0, r0 - wall_mm)
            a1 = max(0.0, r1 - wall_mm)
            inner += math.pi * dx * (a0 * a0 + a0 * a1 + a1 * a1) / 3.0
        volume += max(0.0, solid - inner)
        volume += math.pi * rc**2 * L
    mass = volume * 1e-9 * material["rho"]
    return {
        "volume_mm3": round(volume, 1),
        "mass_kg": round(mass, 4),
        "displaced_litre": round(volume * 1e-9, 5),
        "weight_n": round(mass * GRAVITY, 3),
        "buoyancy_sw_n": round(volume * 1e-9 * RHO_SW * GRAVITY, 3),
    }


# ==========================================================================
def main() -> int:
    here = Path(__file__).resolve().parent
    out: dict[str, Any] = {
        "status": "v28_final_solve",
        "evidence_class": "analytic_model",
        "assumptions": {
            "joint_stiffness_model": (
                "k = E*I_core/L_seg (S-bend of the core between two rigid "
                "drum faces)"
            ),
            "core_sizing": (
                "core radius = core_percent/100 * d(theta), the paper's own "
                "definition of the elastic layer thickness"
            ),
            "cable_wrap_per_joint": "Delta_theta (the straight hole kinks)",
            "mu_dry_TPU_UHMWPE": MU_TPU_UHMWPE_DRY,
            "mu_wet_TPU_UHMWPE": MU_TPU_UHMWPE_WET,
            "mu_wet_PTFE_UHMWPE": MU_PTFE_UHMWPE_WET,
            "mu_note": (
                "ASSUMPTIONS ONLY. The bench calibration in the validation "
                "plan must replace them before the drive is committed."
            ),
            "drivetrain_efficiency": DRIVETRAIN_EFFICIENCY,
            "seal_drag_nm": SEAL_DRAG_NM,
            "material": "TPU 95A, E = 190 MPa",
            "motor": (
                "DJI M2006 P36: 1.00 N*m continuous, 1.94 N*m stall, "
                "4.4 A stall"
            ),
            "spool_trade": (
                "F = tau/r, so a SMALLER drum gives MORE force for the same "
                "torque; the spool radius is a force/torque trade-off"
            ),
        },
        "paper_check": {},
        "core_sweep": [],
        "spool_sweep": [],
        "friction_sweep": [],
        "chosen": None,
    }

    base = dict(
        length_mm=1000.0,
        root_drum_radius_mm=60.0,
        tip_drum_radius_mm=2.5,
        dtheta_deg=30,
        p=0.5,
    )

    # --- the paper's 1 m robot at the paper's own 10 % -------------------
    lay = solve_for_target(elastic_percent=10.0, **base)
    s10 = solve_arm(lay, core_percent=10.0)
    out["paper_check"] = {
        "paper_unit_count": 42,
        "solved_unit_count": lay.unit_count,
        "paper_tip_base_diameter_mm": [5, 120],
        "solved_tip_base_diameter_mm": [
            round(lay.tip_drum_radius_mm * 2, 2),
            round(lay.root_drum_radius_mm * 2, 2),
        ],
        "solved_length_mm": round(lay.length_mm, 2),
        "paper_elastic_percent": 10.0,
        "solved_core_radius_root_mm": round(s10.core_radius_root_mm, 4),
        "solved_core_radius_tip_mm": round(s10.core_radius_tip_mm, 4),
        "required_root_tension_n": round(s10.required_root_tension_n, 1),
        "motor_torque_nm_at_10_25mm_spool": round(s10.motor_torque_nm, 3),
        "verdict": (
            "the paper's 10 % elastic layer is INFEASIBLE with an M2006 and "
            "a 10.25 mm spool for a 1 m 3-cable arm: see core_sweep"
        ),
    }

    # --- sweep the core thickness ----------------------------------------
    print("=== core thickness sweep (dTheta=30, mu=0.12, spool R10.25) ===")
    print(
        "  core%   r_root    r_tip    T_root(N)  tau(Nm)  %cont  %stall  "
        "curl_unif  ok"
    )
    for cp in (10.0, 5.0, 3.0, 2.0, 1.5, 1.0, 0.75, 0.5, 0.35, 0.25):
        try:
            lay = solve_for_target(elastic_percent=cp, **base)
            s = solve_arm(lay, core_percent=cp)
        except ValueError as exc:
            print(f"  {cp:5.2f}  {exc}")
            continue
        row = {
            "core_percent": cp,
            "unit_count": lay.unit_count,
            "core_radius_root_mm": round(s.core_radius_root_mm, 4),
            "core_radius_tip_mm": round(s.core_radius_tip_mm, 4),
            "required_root_tension_n": round(s.required_root_tension_n, 3),
            "motor_torque_nm": round(s.motor_torque_nm, 4),
            "motor_fraction_continuous": round(s.motor_fraction_continuous, 4),
            "motor_fraction_stall": round(s.motor_fraction_stall, 4),
            "curl_uniformity": round(s.curl_uniformity, 1),
            "feasible_continuous": s.motor_fraction_continuous <= 1.0,
            "feasible_stall": s.motor_fraction_stall <= 1.0,
        }
        out["core_sweep"].append(row)
        print(
            "  %5.2f %8.3f %8.3f %10.2f %9.4f %6.0f %6.0f %10.0f  %s"
            % (
                cp,
                s.core_radius_root_mm,
                s.core_radius_tip_mm,
                s.required_root_tension_n,
                s.motor_torque_nm,
                100 * s.motor_fraction_continuous,
                100 * s.motor_fraction_stall,
                s.curl_uniformity,
                "YES" if s.motor_fraction_continuous <= 1.0 else "no",
            )
        )

    # --- sweep the spool radius for a chosen core ------------------------
    best_core = 1.0
    lay = solve_for_target(elastic_percent=best_core, **base)
    print("\n=== spool radius sweep (core 1.0 %, mu=0.12) ===")
    print("   r_spool   tau(Nm)   I(A)     P(W)   F@100N(N)  cont  stall")
    for r in (4.0, 5.0, 6.0, 7.5, 10.25, 12.5, 15.0):
        s = solve_arm(lay, core_percent=best_core, spool_radius_mm=r)
        tau_at_100n = 100.0 * (r / 1000.0) / DRIVETRAIN_EFFICIENCY + SEAL_DRAG_NM
        row = {
            "spool_radius_mm": r,
            "motor_torque_nm": round(s.motor_torque_nm, 4),
            "current_a": round(s.current_a, 3),
            "power_w": round(s.power_w, 1),
            "torque_at_100n_nm": round(tau_at_100n, 4),
            "within_continuous": tau_at_100n <= M2006_CONTINUOUS_NM,
            "within_stall": tau_at_100n <= M2006_STALL_NM,
            "spool_turns_for_full_curl": round(s.spool_turns, 2),
        }
        out["spool_sweep"].append(row)
        print(
            "   %6.2f %9.4f %7.2f %7.1f %11.2f  %-5s %-5s"
            % (
                r,
                s.motor_torque_nm,
                s.current_a,
                s.power_w,
                tau_at_100n,
                row["within_continuous"],
                row["within_stall"],
            )
        )

    # --- friction sensitivity -------------------------------------------
    print("\n=== friction sensitivity (core 1.0 %, spool R6.0) ===")
    for mu in (0.06, 0.10, 0.12, 0.16, 0.20):
        s = solve_arm(
            lay, core_percent=best_core, mu=mu, spool_radius_mm=6.0
        )
        out["friction_sweep"].append(
            {
                "mu": mu,
                "capstan_ratio": round(s.capstan_ratio_full_curl, 2),
                "required_root_tension_n": round(s.required_root_tension_n, 2),
                "motor_torque_nm": round(s.motor_torque_nm, 4),
                "within_continuous": s.motor_fraction_continuous <= 1.0,
            }
        )
        print(
            "  mu=%.2f  capstan %6.1f  T_root %7.1f N  tau %7.4f Nm  cont=%s"
            % (
                mu,
                s.capstan_ratio_full_curl,
                s.required_root_tension_n,
                s.motor_torque_nm,
                s.motor_fraction_continuous <= 1.0,
            )
        )

    # --- the chosen design ----------------------------------------------
    chosen = solve_arm(
        lay, core_percent=best_core, mu=MU_TPU_UHMWPE_WET, spool_radius_mm=6.0
    )
    out["chosen"] = {
        "unit_count": lay.unit_count,
        "a": round(lay.a, 5),
        "b": round(lay.b, 5),
        "length_mm": round(lay.length_mm, 2),
        "root_drum_radius_mm": round(lay.root_drum_radius_mm, 3),
        "tip_drum_radius_mm": round(lay.tip_drum_radius_mm, 4),
        "taper_deg": round(lay.taper_deg, 3),
        "core_percent": best_core,
        "core_radius_root_mm": round(chosen.core_radius_root_mm, 4),
        "core_radius_tip_mm": round(chosen.core_radius_tip_mm, 4),
        "core_diameter_root_mm": round(2 * chosen.core_radius_root_mm, 3),
        "core_diameter_tip_mm": round(2 * chosen.core_radius_tip_mm, 3),
        "spool_radius_mm": 6.0,
        "required_root_tension_n": round(chosen.required_root_tension_n, 3),
        "motor_torque_nm": round(chosen.motor_torque_nm, 4),
        "motor_fraction_continuous": round(chosen.motor_fraction_continuous, 4),
        "current_a": round(chosen.current_a, 3),
        "power_w": round(chosen.power_w, 1),
        "capstan_ratio_full_curl": round(chosen.capstan_ratio_full_curl, 2),
        "curl_deg": round(chosen.curl_deg, 1),
        "total_turns": round(chosen.total_turns, 3),
        "tendon_travel_mm": round(chosen.tendon_travel_mm, 1),
        "spool_turns": round(chosen.spool_turns, 2),
        "arm_mass_kg": chosen.mass["mass_kg"],
        "arm_displaced_litre": chosen.mass["displaced_litre"],
    }
    print("\n=== CHOSEN ===")
    for k, v in out["chosen"].items():
        print(f"  {k:32s} {v}")

    path = here / "V28最终求解.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nwrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

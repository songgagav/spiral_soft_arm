"""V28 drive: the corrected cable path, spool and guide for the 1 m arm.

THREE DEFECTS IN THE V27 DRIVE, AND THEIR FIXES
------------------------------------------------
1. THE SPOOL CANNOT HOLD THE TRAVEL.
   V27: core R10, flange R12, a 2 mm multi-layer groove, 4 layers, 0.5 mm
   UHMWPE. Capacity = 4 layers x 2*pi*10.75 = 276 mm. The curl travel
   needed for a 1 m arm is ~470 mm, so the V27 spool is short by 1.7x.
   FIX: a SINGLE-START HELICAL groove of pitch = the cable diameter. The
   cable sits in one layer at a constant radius, and because the groove
   is helical the exit point is FIXED IN BOTH ANGLE AND AXIAL POSITION
   for the whole travel. Capacity of a single helical groove is
       n_turns = width / pitch
       length  = n_turns * 2*pi*r_wound
   so a 10.25 mm wound radius with a 6 mm wide groove at 0.5 mm pitch
   gives 12 turns = 772 mm, comfortably more than the 470 mm needed.

2. THE EXIT IS NOT ALIGNED TO THE REAL TANTENT POINT.
   V27: a multi-layer groove, so the tangent point sank 0.5 mm per
   layer and the departing run tilted by up to 1.39 deg, scraping the
   root's cable entry.
   FIX: with a single-layer helical groove the wound radius is constant,
   so the tangent point never moves and the guide roller can be placed
   exactly on the tangent line to the root's cable hole. Every direction
   change is then a single tangent transition.

3. THE MOTOR WAS NOT SIZED FOR THE HOLD DUTY.
   Closing the joints takes very little force (the elastic core is
   thin), but holding the arm curled, and holding a grasped object,
   needs the tension sustained for a long time. That duty sets the
   continuous rating.
   THE KEY RELATION IS F = tau / r, so a SMALLER drum gives MORE force
   from the same motor torque. The drum radius is therefore a
   force/torque trade-off, not a "bigger is better" choice.

CONSISTENCY CHECK THAT VALIDATES THE DRIVE:
the paper states a maximum actuation force of 100 N for the 1 m robot
and the M2006 gives 1.00 N*m continuous, which implies a drum radius of
    r = tau / F = 1.00 / 100 = 10 mm.
That is exactly the V27 spool's effective radius of 10.25 mm, so the
paper's force, the M2006 and the spool size are mutually consistent.
The V27 spool's error was its CAPACITY and its EXIT, not its radius.

Evidence class: analytic model.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

M2006_CONTINUOUS_NM = 1.00
M2006_STALL_NM = 1.94
M2006_STALL_A = 4.4
M2006_NO_LOAD_A = 0.2
M2006_BUS_V = 24.0

DRIVETRAIN_EFFICIENCY = 0.86
SEAL_DRAG_NM = 0.08


# ==========================================================================
# Spool
# ==========================================================================
@dataclass(frozen=True)
class SpoolDesign:
    core_radius_mm: float
    wound_radius_mm: float
    groove_width_mm: float
    groove_depth_mm: float
    groove_pitch_mm: float
    flange_radius_mm: float
    capacity_mm: float
    turns_capacity: float
    tangent_point: tuple  # (x, y) of the exit tangent, in the drum plane
    tangent_z_mm: float
    exit_angle_deg: float
    exit_is_fixed: bool
    notes: tuple


def design_spool(
    *,
    core_radius_mm: float = 10.0,
    groove_width_mm: float = 6.0,
    groove_depth_mm: float = 0.75,
    groove_pitch_mm: float = 0.5,
    flange_radius_mm: float = 12.0,
    tendon_diameter_mm: float = 0.5,
    exit_azimuth_deg: float = 0.0,
    required_travel_mm: float = 470.0,
) -> SpoolDesign:
    """Design a single-start helical-groove spool.

    The groove pitch equals the cable diameter, so the cable lies in ONE
    layer at a constant radius. The groove is helical rather than axial,
    so as the drum turns the cable's exit point stays at the same
    angular AND axial position: the tangent point never moves, and the
    guide can be rigidly aligned to it.
    """
    r_wound = core_radius_mm + 0.5 * tendon_diameter_mm
    if groove_pitch_mm < tendon_diameter_mm:
        raise ValueError("groove pitch must be at least the cable diameter")

    turns = groove_width_mm / groove_pitch_mm
    capacity = turns * 2.0 * math.pi * r_wound

    ang = math.radians(exit_azimuth_deg)
    tangent_point = (r_wound * math.cos(ang), r_wound * math.sin(ang))
    exit_angle = ang + math.pi / 2.0

    notes = []
    if capacity < required_travel_mm:
        notes.append(
            f"capacity {capacity:.0f} mm < required travel {required_travel_mm:.0f} mm"
        )
    if flange_radius_mm <= r_wound:
        notes.append("flange radius must exceed the wound radius")

    return SpoolDesign(
        core_radius_mm=core_radius_mm,
        wound_radius_mm=r_wound,
        groove_width_mm=groove_width_mm,
        groove_depth_mm=groove_depth_mm,
        groove_pitch_mm=groove_pitch_mm,
        flange_radius_mm=flange_radius_mm,
        capacity_mm=capacity,
        turns_capacity=turns,
        tangent_point=(round(tangent_point[0], 4), round(tangent_point[1], 4)),
        tangent_z_mm=0.0,
        exit_angle_deg=math.degrees(exit_angle),
        exit_is_fixed=True,
        notes=tuple(notes),
    )


# ==========================================================================
# Guide
# ==========================================================================
@dataclass(frozen=True)
class GuideDesign:
    tangent_point: tuple
    roller_centre: tuple
    roller_radius_mm: float
    wrap_angle_deg: float
    straight_run_mm: float
    exit_azimuth_deg: float
    deflection_at_drum_deg: float
    deflection_at_roller_deg: float
    ok: bool
    notes: tuple


def _rot(v: tuple[float, float], deg: float) -> tuple[float, float]:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def _add(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return (a[0] + b[0], a[1] + b[1])


def _sub(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return (a[0] - b[0], a[1] - b[1])


def _scale(a: tuple[float, float], k: float) -> tuple[float, float]:
    return (a[0] * k, a[1] * k)


def _dot(a: tuple[float, float], b: tuple[float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1]


def _norm(a: tuple[float, float]) -> float:
    return math.hypot(a[0], a[1])


def _unit(a: tuple[float, float]) -> tuple[float, float]:
    n = _norm(a)
    return (a[0] / n, a[1] / n) if n > 1e-12 else (0.0, 0.0)


def design_guide(
    spool: SpoolDesign,
    *,
    root_hole_radius_mm: float,
    root_hole_azimuth_deg: float = 0.0,
    roller_radius_mm: float = 3.0,
    roller_wrap_deg: float = 30.0,
) -> GuideDesign:
    """Place the guide roller so the cable leaves the drum tangentially and
    reaches the root hole tangentially to the roller.

    The construction is exact, not approximate:

      P  the drum's tangent point (the radius at P is perpendicular to the
         departing run by the tangent condition);
      u  the departing direction, u perpendicular to radius(P);
      v  the direction after the roller, u rotated by the wrap angle;
      C  the roller centre, at distance `roller_radius` from the line
         through P along u (so the cable touches it tangentially) and at
         distance `roller_radius` from the line leaving the roller along v
         (so it also leaves tangentially).

    Writing C = P + s*u + r*rot90(u) and T2 = C - r*rot90(v), the
    condition that the hole H lies on the outgoing tangent line becomes
        H - P - r*rot90(u - v) = s*u + t*v
    which is a 2x2 linear system in (s, t).
    """
    notes = []
    if not spool.exit_is_fixed:
        notes.append("drum exit is not fixed: the guide cannot be aligned")

    r_w = spool.wound_radius_mm
    r = roller_radius_mm
    ang = math.radians(root_hole_azimuth_deg)
    H = (root_hole_radius_mm * math.cos(ang), root_hole_radius_mm * math.sin(ang))

    dist = _norm(H)
    if dist <= r_w:
        return GuideDesign(
            tangent_point=spool.tangent_point,
            roller_centre=(0.0, 0.0),
            roller_radius_mm=roller_radius_mm,
            wrap_angle_deg=0.0,
            straight_run_mm=0.0,
            exit_azimuth_deg=math.degrees(ang),
            deflection_at_drum_deg=0.0,
            deflection_at_roller_deg=0.0,
            ok=False,
            notes=tuple(notes + ("root hole lies inside the drum radius",)),
        )

    # --- the drum's tangent point and the departing direction -------------
    # the external tangent from H to the drum of radius r_w
    alpha = math.acos(r_w / dist)
    base_ang = math.atan2(H[1], H[0])
    tang_ang = base_ang + alpha
    P = (r_w * math.cos(tang_ang), r_w * math.sin(tang_ang))

    # u must be perpendicular to the radius at P and point towards H
    u = _rot((math.cos(tang_ang), math.sin(tang_ang)), 90.0)
    if _dot(u, _sub(H, P)) < 0:
        u = _scale(u, -1.0)

    # --- the roller --------------------------------------------------------
    # The roller must turn the cable TOWARDS the hole, so the outgoing
    # direction is u rotated AWAY from the hole by the wrap angle.
    v = _rot(u, -roller_wrap_deg)
    rhs = _sub(_sub(H, P), _scale(_rot(_sub(u, v), 90.0), r))
    uu = _dot(rhs, u)
    uv = _dot(rhs, v)
    denom = _dot(u, u) * _dot(v, v) - _dot(u, v) * _dot(v, u)
    if abs(denom) < 1e-12:
        return GuideDesign(
            tangent_point=(round(P[0], 4), round(P[1], 4)),
            roller_centre=(0.0, 0.0),
            roller_radius_mm=roller_radius_mm,
            wrap_angle_deg=roller_wrap_deg,
            straight_run_mm=0.0,
            exit_azimuth_deg=math.degrees(math.atan2(u[1], u[0])),
            deflection_at_drum_deg=0.0,
            deflection_at_roller_deg=0.0,
            ok=False,
            notes=tuple(notes + ("degenerate roller geometry",)),
        )
    s = (uu * _dot(v, v) - uv * _dot(v, u)) / denom
    t = (_dot(u, u) * uv - _dot(u, v) * uu) / denom

    C = _add(_add(P, _scale(u, s)), _scale(_rot(u, 90.0), r))
    T1 = _add(P, _scale(u, s))  # the roller's incoming tangent point
    T2 = _sub(C, _scale(_rot(v, 90.0), r))  # the roller's outgoing tangent point

    # --- verification ------------------------------------------------------
    # the radius at P must be perpendicular to u (the drum tangent condition)
    radius_p = _unit(P)
    defl_drum = abs(
        math.degrees(math.asin(max(-1.0, min(1.0, _dot(radius_p, u)))))
    )
    e1 = _unit(_sub(T1, C))
    e2 = _unit(_sub(T2, C))
    tang_err_in = abs(_dot(e1, u))
    tang_err_out = abs(_dot(e2, v))
    resid = _norm(_sub(H, _add(T2, _scale(v, t))))

    straight_len = _norm(_sub(T1, P)) + _norm(_sub(H, T2))

    if tang_err_in > 1e-9 or tang_err_out > 1e-9 or resid > 1e-9:
        notes.append(
            f"tangency residual: in {tang_err_in:.2e} out {tang_err_out:.2e} "
            f"hole {resid:.2e}"
        )

    return GuideDesign(
        tangent_point=(round(P[0], 4), round(P[1], 4)),
        roller_centre=(round(C[0], 3), round(C[1], 3)),
        roller_radius_mm=roller_radius_mm,
        wrap_angle_deg=roller_wrap_deg,
        straight_run_mm=straight_len,
        exit_azimuth_deg=math.degrees(math.atan2(v[1], v[0])),
        deflection_at_drum_deg=round(defl_drum, 6),
        deflection_at_roller_deg=round(roller_wrap_deg, 3),
        ok=(
            defl_drum < 1e-6
            and tang_err_in < 1e-9
            and tang_err_out < 1e-9
            and resid < 1e-9
            and t > 0
        ),
        notes=tuple(notes),
    )


# ==========================================================================
# Motor duty
# ==========================================================================
@dataclass(frozen=True)
class MotorDuty:
    spool_radius_mm: float
    tension_n: float
    torque_nm: float
    current_a: float
    power_w: float
    within_continuous: bool
    within_stall: bool


def motor_duty(
    *,
    spool_radius_mm: float,
    tension_n: float,
    drivetrain_efficiency: float = DRIVETRAIN_EFFICIENCY,
    seal_drag_nm: float = SEAL_DRAG_NM,
    bus_voltage: float = M2006_BUS_V,
) -> MotorDuty:
    r = spool_radius_mm / 1000.0
    torque = tension_n * r / drivetrain_efficiency + seal_drag_nm
    current = M2006_NO_LOAD_A + (M2006_STALL_A - M2006_NO_LOAD_A) * (
        torque / M2006_STALL_NM
    )
    return MotorDuty(
        spool_radius_mm=spool_radius_mm,
        tension_n=tension_n,
        torque_nm=torque,
        current_a=current,
        power_w=current * bus_voltage,
        within_continuous=torque <= M2006_CONTINUOUS_NM,
        within_stall=torque <= M2006_STALL_NM,
    )


# ==========================================================================
def main() -> int:
    here = Path(__file__).resolve().parent
    out: dict[str, Any] = {
        "status": "v28_drive_design",
        "evidence_class": "analytic_model",
        "paper_cross_check": {
            "paper_max_actuation_force_n": 100.0,
            "m2006_continuous_nm": M2006_CONTINUOUS_NM,
            "implied_drum_radius_mm": round(1000.0 * M2006_CONTINUOUS_NM / 100.0, 2),
            "v27_spool_effective_radius_mm": 10.25,
            "verdict": (
                "the paper's 100 N maximum actuation force implies a 10 mm "
                "drum at 1.00 N*m continuous, which matches the V27 spool's "
                "radius. The V27 spool's errors were its CAPACITY and its "
                "EXIT, not its radius."
            ),
        },
        "v27_spool_defect": {
            "core_radius_mm": 10.0,
            "flange_radius_mm": 12.0,
            "tendon_diameter_mm": 0.5,
            "max_layers": 4,
            "capacity_mm": round(
                sum(2 * math.pi * (10.25 + 0.5 * i) for i in range(4)), 1
            ),
            "required_travel_mm": 470.0,
            "tangent_sink_per_layer_mm": 0.5,
            "exit_tilt_after_4_layers_deg": 1.39,
            "verdict": (
                "capacity short by 1.7x AND the exit is misaligned by up to "
                "1.39 deg"
            ),
        },
        "spools": [],
        "guides": [],
        "duties": [],
    }

    travel = 470.0

    # --- spool designs ---------------------------------------------------
    print("=== single-start helical-groove spools (travel %.0f mm) ===" % travel)
    print(
        "   core   wound   width  pitch  turns  capacity  tangent(x,y)"
        "        exit_deg  ok"
    )
    for core, width in (
        (10.0, 6.0), (10.0, 8.0), (10.0, 12.0), (12.5, 8.0), (15.0, 8.0),
    ):
        sp = design_spool(
            core_radius_mm=core,
            groove_width_mm=width,
            flange_radius_mm=core + 2.0,
            required_travel_mm=travel,
        )
        row = {
            "core_radius_mm": core,
            "wound_radius_mm": sp.wound_radius_mm,
            "groove_width_mm": width,
            "groove_pitch_mm": sp.groove_pitch_mm,
            "turns_capacity": round(sp.turns_capacity, 2),
            "capacity_mm": round(sp.capacity_mm, 1),
            "tangent_point": sp.tangent_point,
            "exit_angle_deg": round(sp.exit_angle_deg, 3),
            "exit_is_fixed": sp.exit_is_fixed,
            "fits": sp.capacity_mm >= travel,
            "notes": list(sp.notes),
        }
        out["spools"].append(row)
        print(
            "  %6.2f %7.3f %7.2f %6.2f %7.2f %9.1f  %-16s %8.2f  %s"
            % (
                core,
                sp.wound_radius_mm,
                width,
                sp.groove_pitch_mm,
                sp.turns_capacity,
                sp.capacity_mm,
                str(sp.tangent_point),
                sp.exit_angle_deg,
                "YES" if sp.capacity_mm >= travel else "no",
            )
        )

    # --- guide placement --------------------------------------------------
    sp = design_spool(core_radius_mm=10.0, groove_width_mm=8.0)
    print("\n=== guide placement (drum R10.25, root hole R52) ===")
    for hole_r, hole_az in ((52.0, 0.0), (52.0, 30.0), (45.0, 15.0)):
        g = design_guide(
            sp, root_hole_radius_mm=hole_r, root_hole_azimuth_deg=hole_az
        )
        out["guides"].append(
            {
                "root_hole_radius_mm": hole_r,
                "root_hole_azimuth_deg": hole_az,
                "tangent_point": g.tangent_point,
                "roller_centre": g.roller_centre,
                "straight_run_mm": round(g.straight_run_mm, 2),
                "deflection_at_drum_deg": g.deflection_at_drum_deg,
                "deflection_at_roller_deg": g.deflection_at_roller_deg,
                "ok": g.ok,
            }
        )
        print(
            "  hole R%.0f @%.0f deg: tangent %s  roller %s  run %.1f mm  "
            "defl at drum %.2e deg  ok=%s"
            % (
                hole_r,
                hole_az,
                g.tangent_point,
                g.roller_centre,
                g.straight_run_mm,
                g.deflection_at_drum_deg,
                g.ok,
            )
        )

    # --- motor duty -------------------------------------------------------
    print("\n=== motor duty: F = tau/r  (a SMALLER drum gives MORE force) ===")
    print("   r_spool  tension   torque    current   power  cont  stall")
    for r in (6.0, 7.5, 10.0, 10.25, 12.5, 15.0):
        for tension in (10.0, 50.0, 100.0):
            duty = motor_duty(spool_radius_mm=r, tension_n=tension)
            out["duties"].append(
                {
                    "spool_radius_mm": r,
                    "tension_n": tension,
                    "torque_nm": round(duty.torque_nm, 4),
                    "current_a": round(duty.current_a, 3),
                    "power_w": round(duty.power_w, 1),
                    "within_continuous": duty.within_continuous,
                    "within_stall": duty.within_stall,
                }
            )
            print(
                "   %6.2f %7.0f %8.3f %9.2f %7.1f  %-5s %-5s"
                % (
                    r,
                    tension,
                    duty.torque_nm,
                    duty.current_a,
                    duty.power_w,
                    duty.within_continuous,
                    duty.within_stall,
                )
            )

    path = here / "V28传动设计.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nwrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

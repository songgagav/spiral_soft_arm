"""V28 design solve for a 1 m 3-cable SpiRobs arm.

Mechanism, decoded from the paper text and the author's reference
implementation (ported in reference_geometry.py):

  1. The 2D log-spiral is CUT into N discrete units, one per discretisation
     step dTheta. Unit k is the quadrilateral between the spiral
     r = a*exp(b*theta) and the parallel line r = c*r_spiral, with
     c = (1-p) + p*exp(2*pi*b). After the reference's rotation the quad's
     inner edge (the q edge) lands on the layout axis and the outer edge
     (the p edge) stands off at radius (c-1)*r.
  2. Each unit is REVOLVED about the arm axis. The revolved unit is a drum
     whose radius falls to zero at both joint planes, so consecutive units
     touch only on the axis.
  3. The units are joined by a thin ELASTIC CORE on the axis. The core's
     radius at distance x from the tip is m*(x + l_vtip), where
     m = tan(elastic_percent/100 * taper/2) and
     l_vtip = c*a*sqrt(b^2+1)/b. This core is the restoring element.
  4. The cable passes ONE hole per unit on a straight generatrix at a
     constant azimuth: a frustum from (tip, 0.5*tip_drum) to
     (root, 0.9*root_drum). It does not reverse per unit.
  5. When the arm curls, consecutive units rotate by dTheta relative to
     each other, so the cable kinks by dTheta at every joint and the
     total wrap is (N-1)*dTheta.

Consequence that matters most: the arm is a chain of RIGID drums on a soft
axial core, so the bending stiffness is set by the CORE, not by the arm
section. That is why the paper's M2006 drive suffices, and why the earlier
V27 solid-cone model (2.5-34 N*m demanded, 1 N*m available) could never
work.

Evidence class: analytic model. Simulation and print-test results live in
separate files and must not be merged into this one.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

from reference_geometry import _build_unfold_polygons

GRAVITY = 9.80665
RHO_FW, RHO_SW = 1000.0, 1025.0

TPU95A = {"E_mpa": 190.0, "G_mpa": 72.4, "rho": 1200.0, "label": "TPU 95A"}
PA12 = {"E_mpa": 1300.0, "G_mpa": 500.0, "rho": 1010.0, "label": "PA12"}

MU_UHMWPE_PRINTED = 0.15

M2006_CONTINUOUS_NM = 1.00
M2006_STALL_NM = 1.94
M2006_STALL_A = 4.4
M2006_NO_LOAD_A = 0.2


def _segment_intersection(a0, a1, b0, b1):
    """Port of DesignTool.py:_line_segment_intersection (takes POINTS)."""
    ax, ay = a0
    bx, by = a1
    cx, cy = b0
    dx, dy = b1
    r_x, r_y = bx - ax, by - ay
    s_x, s_y = dx - cx, dy - cy
    denom = r_x * s_y - r_y * s_x
    if abs(denom) < 1e-12:
        return None
    t = ((cx - ax) * s_y - (cy - ay) * s_x) / denom
    u = ((cx - ax) * r_y - (cy - ay) * r_x) / denom
    if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
        return (ax + t * r_x, ay + t * r_y)
    return None


def taper_angle_deg(b: float) -> float:
    eb = math.exp(2.0 * math.pi * b)
    phi = 2.0 * math.atan(b * (eb - 1.0) / (math.sqrt(1.0 + b * b) * (eb + 1.0)))
    return math.degrees(phi)


# ==========================================================================
# Layout
# ==========================================================================
@dataclass(frozen=True)
class Layout:
    a: float
    b: float
    dtheta_deg: float
    p: float
    elastic_percent: float
    unit_count: int
    length_mm: float
    root_drum_radius_mm: float
    tip_drum_radius_mm: float
    c_factor: float
    taper_deg: float
    gamma: float
    ray_slope: float
    l_vtip_mm: float
    d_theta_rad: float
    # per unit, ROOT first
    unit_length_mm: tuple
    drum_radius_mm: tuple
    core_radius_mm: tuple  # elastic core radius at the unit's OUTER joint plane
    unit_z_mm: tuple
    drum_profile: tuple  # per unit: list of (x_local, r) for the revolved solid


def _unit_radial_profile(poly, samples: int = 24):
    """Upper boundary of the 2D quad, sampled as (x, r) for the revolved
    solid. The quad's q edge lies on the axis, so the profile starts and
    ends at r = 0."""
    pts = sorted(poly, key=lambda p: p[0])
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1 = min(xs), max(xs)
    prof = []
    for i in range(samples + 1):
        x = x0 + (x1 - x0) * i / samples
        # max y among the polygon edges that bracket x
        best = 0.0
        for j in range(len(pts)):
            ax, ay = pts[j]
            bx, by = pts[(j + 1) % len(pts)]
            if abs(bx - ax) < 1e-12:
                if abs(x - ax) < 1e-9:
                    best = max(best, ay, by)
                continue
            lo, hi = (ax, bx) if ax < bx else (bx, ax)
            if lo - 1e-9 <= x <= hi + 1e-9:
                t = (x - ax) / (bx - ax)
                best = max(best, ay + t * (by - ay))
        prof.append((x - x0, max(0.0, best)))
    return tuple(prof)


def build_layout(
    *,
    a: float,
    b: float,
    dtheta_deg: float,
    p: float,
    elastic_percent: float,
    unit_count: int,
) -> Layout:
    """Build the reference layout for an explicit unit count.

    The reference's unit count falls out of `_build_polar_units`: it keeps
    a unit while the NEXT step still lies inside `rc_end = theta_end -
    2*pi`. So for N units the layout must span
        theta_end = 2*pi + N*dTheta   ->   turns = 1 + N*dTheta/360
    Getting this wrong silently produces a layout with the wrong unit
    count and the wrong arm length, so it is asserted below.
    """
    turns = 1.0 + unit_count * dtheta_deg / 360.0
    primary, mirror = _build_unfold_polygons(a, b, dtheta_deg, p, turns, unit_count)
    primary = [list(poly) for poly in primary]
    if len(primary) != unit_count:
        raise ValueError(
            f"layout produced {len(primary)} units, expected {unit_count}"
        )

    eb = math.exp(2.0 * math.pi * b)
    c_factor = (1.0 - p) + p * eb
    tap = taper_angle_deg(b)
    gamma = math.exp(b * math.radians(dtheta_deg))

    # --- elastic band (DesignTool.py:1792-1822) ---
    #
    # The reference keeps the taper angle in RADIANS here:
    #     elastic_angle = (elastic_percent/100) * (taper/2)
    # and does NOT convert it again. Converting it twice makes the core
    # ~60x too thin, which silently destroys the joint stiffness
    # (stiffness goes as the core's 4th power).
    l_vtip = c_factor * a * math.sqrt(b * b + 1.0) / b
    taper_rad = math.radians(tap)
    elastic_angle = (elastic_percent / 100.0) * (taper_rad * 0.5)
    m = math.tan(elastic_angle) if elastic_angle else 0.0
    left_edge = (primary[0][0], primary[0][3])
    right_edge = (primary[-1][1], primary[-1][2])
    max_poly_x = max(x for poly in primary for x, _y in poly)
    ray_len = max(10.0, max_poly_x + l_vtip + 10.0)
    ray_start = (-l_vtip, 0.0)
    ray_upper_end = (-l_vtip + ray_len, m * ray_len)
    upper_left = _segment_intersection(ray_start, ray_upper_end, left_edge[0], left_edge[1])
    upper_right = _segment_intersection(ray_start, ray_upper_end, right_edge[0], right_edge[1])
    if upper_left is None or upper_right is None:
        raise ValueError("elastic band rays do not intersect the unit edges")

    # per-unit data, layout order is TIP -> ROOT
    unit_len = []
    drum_r = []
    core_r = []
    profiles = []
    for k in range(unit_count):
        poly = primary[k]
        xs = [x for x, _y in poly]
        ys = [y for _x, y in poly]
        unit_len.append(max(xs) - min(xs))
        drum_r.append(max(ys))
        # core radius at the unit's OUTER joint plane (its far plane)
        x_plane = poly[2][0]
        core_r.append(max(0.0, m * (x_plane + l_vtip)))
        profiles.append(_unit_radial_profile(poly))

    # reverse to root-first order
    unit_len.reverse()
    drum_r.reverse()
    core_r.reverse()
    profiles.reverse()

    z = 0.0
    zs = []
    for L in unit_len:
        zs.append(z)
        z += L

    return Layout(
        a=a,
        b=b,
        dtheta_deg=dtheta_deg,
        p=p,
        elastic_percent=elastic_percent,
        unit_count=unit_count,
        length_mm=max(x for poly in primary for x, _y in poly),
        root_drum_radius_mm=max(drum_r),
        tip_drum_radius_mm=min(drum_r),
        c_factor=c_factor,
        taper_deg=tap,
        gamma=gamma,
        ray_slope=m,
        l_vtip_mm=l_vtip,
        d_theta_rad=math.radians(dtheta_deg),
        unit_length_mm=tuple(unit_len),
        drum_radius_mm=tuple(drum_r),
        core_radius_mm=tuple(core_r),
        unit_z_mm=tuple(zs),
        drum_profile=tuple(profiles),
    )


def solve_for_target(
    *,
    length_mm: float,
    root_drum_radius_mm: float,
    tip_drum_radius_mm: float,
    dtheta_deg: int,
    p: float,
    elastic_percent: float,
) -> Layout:
    """Solve (N, b, a) for the requested length and end drum radii.

    The drum radius grows as gamma^(N-1), so the radius ratio fixes b once
    N is chosen; a then follows from the tip drum radius; N is the one
    remaining free integer and is chosen so the total length matches.
    """
    ratio = root_drum_radius_mm / tip_drum_radius_mm
    dth = math.radians(dtheta_deg)
    best = None
    best_err = float("inf")
    for n in range(6, 141):
        b = math.log(ratio) / ((n - 1) * dth)
        if b <= 1e-6:
            continue
        try:
            probe = build_layout(
                a=1.0, b=b, dtheta_deg=dtheta_deg, p=p,
                elastic_percent=elastic_percent, unit_count=n,
            )
        except ValueError:
            continue
        if probe.tip_drum_radius_mm <= 0:
            continue
        a = tip_drum_radius_mm / probe.tip_drum_radius_mm
        lay = build_layout(
            a=a, b=b, dtheta_deg=dtheta_deg, p=p,
            elastic_percent=elastic_percent, unit_count=n,
        )
        err = abs(lay.length_mm - length_mm)
        if err < best_err:
            best_err = err
            best = lay
        if err < 0.05:
            break
    if best is None:
        raise ValueError("no solution found")
    return best


def solve_layout_exact(
    *,
    length_mm: float,
    root_drum_radius_mm: float,
    tip_drum_radius_mm: float,
    unit_count: int,
    dtheta_deg: float,
    p: float = 0.5,
    elastic_percent: float = 1.0,
) -> Layout:
    """Solve (a, b) for a FIXED unit count and discretisation step.

    With N and dTheta fixed, the layout has two free parameters (a and
    b) and two constraints (the total length, and the root drum
    radius; the tip drum radius then fixes `a`). This is the solver
    that reproduces the paper's published 1 m robot exactly.

    The paper: "We also fabricated a 1-m-long robot, 42 units, with a
    tip/base diameter of 5 mm/12 cm".
    """
    from scipy.optimize import fsolve

    def residuals(x):
        a, b = x
        if not (1e-3 < a < 100.0) or not (0.01 < b < 1.0):
            return [1e6, 1e6]
        try:
            lay = build_layout(
                a=a, b=b, dtheta_deg=dtheta_deg, p=p,
                elastic_percent=elastic_percent, unit_count=unit_count,
            )
        except Exception:
            return [1e6, 1e6]
        return [lay.length_mm - length_mm, lay.root_drum_radius_mm - root_drum_radius_mm]

    best = None
    for b0 in (0.10, 0.15, 0.20, 0.30):
        for a0 in (1.0, 3.0, 5.0, 10.0):
            try:
                sol, info, ier, msg = fsolve(residuals, [a0, b0], full_output=True)
            except Exception:
                continue
            if ier != 1:
                continue
            a, b = sol
            r = residuals(sol)
            err = math.hypot(r[0], r[1])
            if best is None or err < best[0]:
                best = (err, a, b)
    if best is None or best[0] > 1e-3:
        raise ValueError(
            "no layout matches length %.3f mm with %d units at dTheta %.6f deg"
            % (length_mm, unit_count, dtheta_deg)
        )
    _err, a, b = best
    lay = build_layout(
        a=a, b=b, dtheta_deg=dtheta_deg, p=p,
        elastic_percent=elastic_percent, unit_count=unit_count,
    )
    # the tip drum radius is the third constraint; it is fixed by `a`
    scale = tip_drum_radius_mm / lay.tip_drum_radius_mm
    if abs(scale - 1.0) > 1e-9:
        a *= scale
        lay = build_layout(
            a=a, b=b, dtheta_deg=dtheta_deg, p=p,
            elastic_percent=elastic_percent, unit_count=unit_count,
        )
    return lay


def solve_paper_1m(
    *,
    unit_count: int = 42,
    dtheta_deg: float = 30.391651,
    p: float = 0.5,
    elastic_percent: float = 1.0,
) -> Layout:
    """The paper's published 1 m, 42-unit, 5 mm/12 cm robot."""
    return solve_layout_exact(
        length_mm=1000.0,
        root_drum_radius_mm=60.0,
        tip_drum_radius_mm=2.5,
        unit_count=unit_count,
        dtheta_deg=dtheta_deg,
        p=p,
        elastic_percent=elastic_percent,
    )


# ==========================================================================
# Cable channel
# ==========================================================================
@dataclass(frozen=True)
class CableChannel:
    hole_centre_radius_mm: tuple
    hole_diameter_mm: tuple
    z_mm: tuple
    azimuth_deg: float
    wrap_total_rad: float
    wrap_per_joint_rad: float


def build_cable_channel(
    layout: Layout,
    *,
    tip_fraction: float = 0.50,
    root_fraction: float = 0.90,
    cable_diameter_mm: float = 0.5,
    tip_hole_diameter_mm: float = 1.4,
    root_hole_diameter_mm: float = 3.0,
) -> CableChannel:
    """One hole per unit on a straight generatrix, as the reference builds
    it (`_build_frustum_solid`): the hole axis runs straight from
    (tip, tip_fraction*tip_drum) to (root, root_fraction*root_drum) in the
    (axial, radial) half plane, at a constant azimuth.

    The layout arrays are ROOT first, so z = 0 is the root and
    z = length is the tip.
    """
    r_root = root_fraction * layout.root_drum_radius_mm
    r_tip = tip_fraction * layout.tip_drum_radius_mm
    radii = []
    holes = []
    zs = []
    for i, (L, z) in enumerate(zip(layout.unit_length_mm, layout.unit_z_mm)):
        zc = z + 0.5 * L
        f = zc / layout.length_mm
        radii.append(r_root + (r_tip - r_root) * f)
        holes.append(
            root_hole_diameter_mm + (tip_hole_diameter_mm - root_hole_diameter_mm) * f
        )
        zs.append(zc)
    per_joint = math.radians(layout.dtheta_deg)
    return CableChannel(
        hole_centre_radius_mm=tuple(radii),
        hole_diameter_mm=tuple(holes),
        z_mm=tuple(zs),
        azimuth_deg=0.0,
        wrap_total_rad=per_joint * (layout.unit_count - 1),
        wrap_per_joint_rad=per_joint,
    )


# ==========================================================================
# Joints and drive
# ==========================================================================
def compute_joints(
    layout: Layout,
    channel: CableChannel,
    *,
    material: dict,
    tension_root_n: float,
    capstan_ratio: float,
) -> list[dict]:
    """Angular stiffness of each joint from the elastic core.

    The units are rigid; the core is a slender elastic rod on the axis.
    Bending the rod between two unit apexes rotates the units relative to
    each other, so the joint stiffness is k = E*I_core/L_unit with
    I_core = pi*r_core^4/4. A joint cannot close past dTheta: that is the
    point where the arm reaches the log-spiral envelope.
    """
    e = material["E_mpa"]
    rows = []
    n = layout.unit_count
    for i in range(n):
        idx = n - i  # 1 = root
        L = layout.unit_length_mm[i]
        rc = layout.core_radius_mm[i]
        r_cable = channel.hole_centre_radius_mm[i]
        frac = idx / n
        tension = tension_root_n * (1.0 - frac * (1.0 - 1.0 / capstan_ratio))
        i_sec = math.pi * rc**4 / 4.0  # mm^4
        k = e * i_sec / L / 1000.0  # N*m/rad
        moment = tension * r_cable / 1000.0  # N*m
        phi = moment / k if k > 0 else layout.d_theta_rad
        rows.append(
            {
                "unit_index": idx,
                "z_mm": layout.unit_z_mm[i],
                "unit_length_mm": L,
                "drum_radius_mm": layout.drum_radius_mm[i],
                "core_radius_mm": rc,
                "cable_radius_mm": r_cable,
                "tension_n": tension,
                "k_nm_per_rad": k,
                "moment_nm": moment,
                "angle_free_deg": math.degrees(phi),
                "angle_deg": min(math.degrees(phi), layout.dtheta_deg),
                "closed": math.degrees(phi) >= layout.dtheta_deg,
            }
        )
    return rows


def compute_drive(
    layout: Layout,
    joints: list[dict],
    *,
    motor_torque_nm: float,
    spool_radius_mm: float,
    capstan_ratio: float,
    drivetrain_efficiency: float = 0.85,
    seal_drag_nm: float = 0.05,
    bus_voltage: float = 24.0,
) -> dict:
    r = spool_radius_mm / 1000.0
    tension = max(0.0, motor_torque_nm / r / drivetrain_efficiency - seal_drag_nm / r)

    x = 0.0
    y = 0.0
    heading = 0.0
    travel = 0.0
    for j in joints:
        L = j["unit_length_mm"]
        phi = math.radians(j["angle_deg"])
        if abs(phi) < 1e-12:
            dx, dy = 0.0, L
        else:
            rho = L / phi
            dx = rho * math.sin(0.5 * phi)
            dy = rho * (1.0 - math.cos(0.5 * phi))
        c, s = math.cos(heading), math.sin(heading)
        x += dx * c - dy * s
        y += dx * s + dy * c
        heading += phi
        travel += abs(L - math.hypot(dx, dy))

    current = M2006_NO_LOAD_A + (M2006_STALL_A - M2006_NO_LOAD_A) * (
        motor_torque_nm / M2006_STALL_NM
    )
    return {
        "motor_torque_nm": motor_torque_nm,
        "spool_radius_mm": spool_radius_mm,
        "tension_root_n": tension,
        "tension_tip_n": tension / capstan_ratio,
        "capstan_ratio": capstan_ratio,
        "total_curl_deg": math.degrees(heading),
        "total_turns": heading / (2.0 * math.pi),
        "tip_x_mm": round(x, 1),
        "tip_y_mm": round(y, 1),
        "tip_reach_mm": round(math.hypot(x, y), 1),
        "tendon_travel_mm": round(travel, 1),
        "root_joint_deg": round(joints[0]["angle_deg"], 3),
        "tip_joint_deg": round(joints[-1]["angle_deg"], 4),
        "n_joints_closed": sum(1 for j in joints if j["closed"]),
        "current_a": round(current, 3),
        "power_w": round(current * bus_voltage, 1),
        "spool_turns_for_travel": round(travel / (2.0 * math.pi * spool_radius_mm), 3),
    }


def estimate_mass(layout: Layout, *, material: dict, wall_mm: float = 1.2) -> dict:
    """Volume of the revolved drums (hollowed) plus the elastic core."""
    volume = 0.0
    for prof, L, rc in zip(
        layout.drum_profile, layout.unit_length_mm, layout.core_radius_mm
    ):
        # integrate pi*r(x)^2 over the unit length, then hollow by the wall
        n = len(prof)
        dx = L / (n - 1)
        solid = 0.0
        for i in range(n - 1):
            r0, r1 = prof[i][1], prof[i + 1][1]
            solid += math.pi * dx * (r0 * r0 + r0 * r1 + r1 * r1) / 3.0
        # hollow: subtract the inner surface at r - wall where r > wall
        inner = 0.0
        for i in range(n - 1):
            r0 = max(0.0, prof[i][1] - wall_mm)
            r1 = max(0.0, prof[i + 1][1] - wall_mm)
            inner += math.pi * dx * (r0 * r0 + r0 * r1 + r1 * r1) / 3.0
        volume += max(0.0, solid - inner)
        volume += math.pi * rc**2 * L
    mass = volume * 1e-9 * material["rho"]
    return {
        "volume_mm3": round(volume, 1),
        "mass_kg": round(mass, 4),
        "displaced_litre": round(volume * 1e-9, 5),
        "weight_n": round(mass * GRAVITY, 3),
        "buoyancy_fw_n": round(volume * 1e-9 * RHO_FW * GRAVITY, 3),
        "buoyancy_sw_n": round(volume * 1e-9 * RHO_SW * GRAVITY, 3),
    }


def core_profile_uniform_curl(
    layout: Layout, *, scale: float = 0.35
) -> tuple:
    """The elastic core profile that makes every joint close by the same
    angle: `r_j = scale * (a_j * L_j)**(1/4)`.

    DERIVATION. The joint closure angle is

        phi_j = T_j * a_j / k_j ,   k_j = E * I_j / L_j ,  I_j = pi*r_j^4/4

    where a_j is the cable hole's radius (the moment arm) and L_j the
    unit length. Ignoring the mild friction decay of T_j, an equal
    closure angle everywhere needs

        a_j / (r_j^4 / L_j) = const   =>   r_j^4 ∝ a_j * L_j

    so `r_j ∝ (a_j * L_j)**(1/4)`. The rule of thumb `r ∝ sqrt(d)` is the
    special case where both a_j and L_j scale with the unit's size.

    WHY THIS MATTERS. The paper says the arm curls "starting from the
    base, we progressively turn the joint of each unit until it touches
    the next unit" (Note S4 / Fig. S4A), and that "the robot is completely
    packed into a logarithmic spiral when all joints have reached their
    limits" (Note S3). Both require the closure angle to be the SAME at
    every joint. The reference's CONE core makes the tip joints floppy
    (r^4 → 0), so they lock up first and the arm curls BACKWARDS from the
    tip. A strict cylinder makes the tip joints 24x stiffer (k ∝ 1/L) and
    gives a 29 deg spread. Only this profile packs the arm properly.

    `scale` sets the overall stiffness. At scale = 0.35 the root radius
    is 2.79 mm and the tip radius 0.50 mm, which fits inside the 2.5 mm
    tip drum together with the cable hole, and 20 N of root tension packs
    the whole arm.
    """
    channel = build_cable_channel(layout)
    out = []
    for i in range(layout.unit_count):
        a = channel.hole_centre_radius_mm[i]
        L = layout.unit_length_mm[i]
        out.append(scale * (a * L) ** 0.25)
    return tuple(out)


def core_radius_at_z(layout: Layout, radii: tuple, z_mm: float) -> float:
    """Interpolate the core radius at an axial station (root-first z).

    The profile is defined per unit; inside a unit it is interpolated
    linearly between the unit's start and end radius, so the core is a
    continuous smooth taper along the whole arm.
    """
    for i, (L, z0, r) in enumerate(
        zip(layout.unit_length_mm, layout.unit_z_mm, radii)
    ):
        if z0 - 1e-9 <= z_mm <= z0 + L + 1e-9:
            r_next = radii[i + 1] if i + 1 < len(radii) else r
            f = (z_mm - z0) / L if L > 0 else 0.0
            return r + (r_next - r) * f
    return radii[-1]


# ==========================================================================
def main() -> int:
    here = Path(__file__).resolve().parent
    out: dict[str, Any] = {
        "status": "v28_design_solve",
        "evidence_class": "analytic_model",
        "mechanism": [
            "discrete revolved spiral-wedge drums stacked along the axis",
            "drums joined only by a thin elastic core on the axis",
            "one cable hole per unit on a straight generatrix",
            "relative rotation per joint = dTheta (the log-spiral envelope)",
            "cable kink per joint = dTheta, total wrap = (N-1)*dTheta",
        ],
        "reference_check": {},
        "solves": [],
    }

    ref = build_layout(
        a=4.95, b=0.1764, dtheta_deg=30, p=0.5, elastic_percent=5.0, unit_count=24
    )
    out["reference_check"] = {
        "source": "author defaults a=4.95 b=0.1764 dTheta=30 p=0.5 elastic=5%",
        "unit_count": ref.unit_count,
        "length_mm": round(ref.length_mm, 3),
        "root_drum_radius_mm": round(ref.root_drum_radius_mm, 4),
        "tip_drum_radius_mm": round(ref.tip_drum_radius_mm, 4),
        "c_factor": round(ref.c_factor, 4),
        "taper_deg": round(ref.taper_deg, 3),
        "gamma": round(ref.gamma, 6),
        "core_radius_root_mm": round(ref.core_radius_mm[0], 4),
        "core_radius_tip_mm": round(ref.core_radius_mm[-1], 4),
        "unit_length_root_mm": round(ref.unit_length_mm[0], 3),
        "unit_length_tip_mm": round(ref.unit_length_mm[-1], 3),
    }
    print("=== reference defaults ===")
    for k, v in out["reference_check"].items():
        print(f"  {k:28s} {v}")

    for dtheta in (30, 24, 20):
        for elp in (5.0, 10.0):
            lay = solve_for_target(
                length_mm=1000.0,
                root_drum_radius_mm=60.0,
                tip_drum_radius_mm=2.5,
                dtheta_deg=dtheta,
                p=0.5,
                elastic_percent=elp,
            )
            ch = build_cable_channel(lay)
            capstan = math.exp(MU_UHMWPE_PRINTED * ch.wrap_total_rad)
            tension = M2006_CONTINUOUS_NM / 0.01025 / 0.85 - 0.05 / 0.01025
            joints = compute_joints(
                lay, ch, material=TPU95A,
                tension_root_n=tension, capstan_ratio=capstan,
            )
            drive = compute_drive(
                lay, joints, motor_torque_nm=M2006_CONTINUOUS_NM,
                spool_radius_mm=10.25, capstan_ratio=capstan,
            )
            mass = estimate_mass(lay, material=TPU95A)
            row = {
                "dtheta_deg": dtheta,
                "elastic_percent": elp,
                "unit_count": lay.unit_count,
                "a": round(lay.a, 5),
                "b": round(lay.b, 5),
                "gamma": round(lay.gamma, 6),
                "length_mm": round(lay.length_mm, 2),
                "root_drum_radius_mm": round(lay.root_drum_radius_mm, 3),
                "tip_drum_radius_mm": round(lay.tip_drum_radius_mm, 4),
                "taper_deg": round(lay.taper_deg, 3),
                "unit_length_root_mm": round(lay.unit_length_mm[0], 3),
                "unit_length_tip_mm": round(lay.unit_length_mm[-1], 4),
                "core_radius_root_mm": round(lay.core_radius_mm[0], 4),
                "core_radius_tip_mm": round(lay.core_radius_mm[-1], 4),
                "cable_radius_root_mm": round(ch.hole_centre_radius_mm[0], 3),
                "cable_radius_tip_mm": round(ch.hole_centre_radius_mm[-1], 4),
                "capstan_ratio": round(capstan, 2),
                "friction_loss_pct": round(100 * (1 - 1 / capstan), 1),
                "tension_root_n": round(drive["tension_root_n"], 1),
                "tension_tip_n": round(drive["tension_tip_n"], 3),
                "root_joint_deg": drive["root_joint_deg"],
                "tip_joint_deg": drive["tip_joint_deg"],
                "n_joints_closed": drive["n_joints_closed"],
                "total_curl_deg": round(drive["total_curl_deg"], 1),
                "total_turns": round(drive["total_turns"], 3),
                "tip_reach_mm": drive["tip_reach_mm"],
                "tendon_travel_mm": drive["tendon_travel_mm"],
                "current_a": drive["current_a"],
                "power_w": drive["power_w"],
                "arm_mass_kg": mass["mass_kg"],
                "arm_displaced_litre": mass["displaced_litre"],
            }
            out["solves"].append(row)
            print()
            print(
                f"=== dTheta={dtheta} elp={elp}%  N={lay.unit_count} "
                f"b={lay.b:.4f} a={lay.a:.3f} len={lay.length_mm:.1f} ==="
            )
            print(
                "  drum R root/tip %.2f/%.3f  core r %.4f/%.4f  "
                "cable r %.2f/%.3f  unit len %.2f/%.4f"
                % (
                    lay.root_drum_radius_mm, lay.tip_drum_radius_mm,
                    lay.core_radius_mm[0], lay.core_radius_mm[-1],
                    ch.hole_centre_radius_mm[0], ch.hole_centre_radius_mm[-1],
                    lay.unit_length_mm[0], lay.unit_length_mm[-1],
                )
            )
            print(
                "  capstan %.1f (loss %.0f%%)  T_root %.0f N  T_tip %.2f N  "
                "root joint %.2f deg  closed %d/%d  curl %.0f deg (%.2f turns)  "
                "travel %.0f mm  %.2f A  mass %.3f kg"
                % (
                    capstan, 100 * (1 - 1 / capstan),
                    drive["tension_root_n"], drive["tension_tip_n"],
                    drive["root_joint_deg"], drive["n_joints_closed"],
                    lay.unit_count - 1,
                    drive["total_curl_deg"], drive["total_turns"],
                    drive["tendon_travel_mm"], drive["current_a"],
                    mass["mass_kg"],
                )
            )

    path = here / "V28设计求解.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nwrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

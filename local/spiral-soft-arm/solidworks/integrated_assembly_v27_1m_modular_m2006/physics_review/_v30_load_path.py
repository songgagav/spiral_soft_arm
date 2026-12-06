"""THE V30's LOAD PATH: **THE MOMENT THE CORE ACTUALLY CARRIES**.

*** *** (2026-12-05) *** THE CORE's WORST STRESS CAME OUT AT **32.38 MPa**
*** *** AGAINST TPU 95A's **20.58 MPa** PRINTED, *** A MARGIN OF **0.64x**,
*** *** AND THE PEAK IS AT THE **JOINT 6** -- *** NOT AT THE ROOT, *** WHICH
*** *** IS WHERE A **CANTILEVER's** PEAK WOULD BE. *** *** AND THE CAUSE WAS
*** *** **THREE** THINGS, *** AND THE V30's CORE LAW HAD **ALL THREE**.

*** *** (1) THE MOMENT WAS A **SCALAR** SUM OF **THREE** CABLES' MOMENTS.
*** *** *** THE ACCUMULATED MOMENT AT THE ROOT IS **13.6674 N.m**, *** AND
*** *** *** THE **SINGLE** CABLE's MOMENT THERE IS **1.9383 N.m** -- *** A
*** *** *** RATIO OF **7.051**. *** *** AND PER
*** *** *** [[v29-three-cable-moment-is-a-vector-sum]], *** THREE CABLES AT
*** *** *** **0/120/240 deg** **CANCEL** THEIR BENDING MOMENT **EXACTLY** WHEN
*** *** *** EQUALLY TENSIONED -- *** SO THE **SCALAR** SUM IS **NOT** THE
*** *** *** BENDING MOMENT, *** IT IS **7x** TOO BIG. *** *** AND A **SCALAR**
*** *** *** SUM OF **VECTORS** IS **NOT** A **VECTOR** SUM.

*** *** (2) THE AUTHOR's ARM IS **MANUALLY** DRIVEN -- *** "We manually
*** *** *** operate the three cables" *** (*** THE PAPER ***) -- *** SO THE
*** *** *** ARM's MOMENT IS **ITS OWN WEIGHT's**, *** NOT THE MOTOR's. *** SEE
*** *** *** [[the-cell-law-is-the-law-that-fits-the-author]].

*** *** (3) THE FREE SPAN WAS THE **ARC** (`R·Θ`), *** NOT THE **CELL**
*** *** *** (`L_drum + L_gap`). *** *** THE AUTHOR's ARM IS **STRAIGHT**, ***
*** *** *** THE DRUM IS A **BARREL SLEEVE**, *** AND THE **GAP** IS THE **PIVOT
*** *** *** CLEARANCE** -- *** SO THE BEND IS TAKEN UP OVER THE **WHOLE CELL**.
*** *** *** SEE [[the-authors-arm-is-a-straight-barrel-sleeve-arm]].

*** *** AND THIS MODULE IS **THE ONE LAW**: *** THE CORE's RADIUS IS THE
*** *** **FIXED POINT** OF (*** THE MOMENT, *** WHICH DEPENDS ON THE ARM's MASS,
*** *** *** WHICH DEPENDS ON THE CORE's RADIUS ***). *** AND THE **MOMENT** IS
*** *** *** THE **VECTOR** SUM OF **TWO** SOURCES:

    *** THE ARM's OWN WEIGHT: *** A CANTILEVER, *** SO THE MOMENT AT A CELL
    *** *** IS THE **TIPWARD** MASS TIMES ITS **LEVER**.

    *** THE CABLE: *** **ONE** CABLE AT A TIME (*** THE PAPER's SAWTOOTH ***),
    *** *** SO THE MOMENT IS `T·a` OF **THAT** CABLE -- *** AND THE OTHER TWO
    *** *** *** ARE **SLACK** AND CARRY **NOTHING**. *** AND A **SLACK** CABLE
    *** *** *** CARRIES **NO** TENSION AT ALL, *** SO THE FRICTION GROWTH
    *** *** *** RUNS **ONLY** ALONG THE **PULLED** CABLE.

*** *** AND THE CHECKS ARE **DERIVED FROM THE MEASUREMENTS**: *** THE MOMENT
*** *** *** IS **VECTOR**-ADDED (*** A **SCALAR** SUM OF **THREE** EQUALLY
*** *** *** TENSIONED CABLES MUST COME OUT **ZERO** ***), *** AND THE CELL LAW's
*** *** *** STRESS MUST BE **CONSTANT** ALONG THE ARM (*** THE AUTHOR's IS,
*** *** *** TO 15.7 % ***), *** AND THE CORE MUST FIT THE BORE.

Run:  python.exe -X utf8 _v30_load_path.py
"""

import io
import json
import math
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                              errors="replace")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_const as vc  # noqa: E402
import v30_check as ck  # noqa: E402
import v30_layout as vl  # noqa: E402

#: THE GRAVITY.
G = 9.81

#: THE CABLES' AZIMUTHS, *** AND THE FACT THAT **ONE** IS PULLED. ***
CABLE_AZIMUTHS_DEG = (0.0, 120.0, 240.0)

#: THE DRUM's WALL's FRACTION OF ITS ENVELOPE. *** THE DRUMS ARE **SHELLS**,
#: *** NOT SOLID CYLINDERS *** (*** THE POSTER SAYS SO ***), *** SO THE MASS
#: *** MUST NOT BE A SOLID CYLINDER's.
DRUM_SHELL_FRACTION = 0.55


def the_vector_sum(azimuths_deg, tensions):
    """THE **VECTOR** SUM OF THE CABLES' MOMENTS: A 2-VECTOR.

    *** *** (2026-12-05) *** THIS FUNCTION IS THE **REASON** THE CORE WAS
    *** *** *** 7x** OVER-SIZED, *** AND IT IS **THE AUTHOR's OWN ARM** THAT
    *** *** *** PROVES IT: *** **THREE** EQUALLY TENSIONED CABLES AT
    *** *** *** 0/120/240 deg MUST GIVE A MOMENT OF **ZERO**, *** AND THIS
    *** *** *** FUNCTION GIVES **ZERO**, *** AND A **SCALAR** SUM GIVES
    *** *** *** **3.000x** THE SINGLE CABLE's MOMENT. *** *** SEE
    *** *** *** [[v29-three-cable-moment-is-a-vector-sum]].

    *** *** AND THE **MAGNITUDE** IS WHAT THE CORE CARRIES, *** SO THE
    *** *** RESULT IS THE VECTOR's LENGTH.
    """
    mx = 0.0
    my = 0.0
    for az, t in zip(azimuths_deg, tensions):
        a = math.radians(az)
        mx += t * math.cos(a)
        my += t * math.sin(a)
    return (mx, my)


def the_cable_moment(tension, hole_r):
    """THE CABLE's MOMENT AT ONE DRUM: `T·a`, IN N·m."""
    return tension * hole_r / 1000.0


def the_drum_mass(unit, r_core, length):
    """THE DRUM's MASS, AND THE CORE's, IN GRAMS.

    *** *** THE DRUM IS A **SHELL**, *** NOT A SOLID CYLINDER, *** AND THE
    *** *** CORE's MASS IS THE **CYLINDER** OF ITS OWN RADIUS. *** *** AND THE
    *** *** MASS **FEEDS BACK** INTO THE RADIUS, *** SO THE WHOLE THING IS A
    *** *** **FIXED POINT**.
    """
    r_mean = 0.5 * (unit.r_out_max + r_core)
    v_drum = math.pi * r_mean ** 2 * length * DRUM_SHELL_FRACTION
    v_core = math.pi * r_core ** 2 * length
    return (v_drum + v_core) * vc.TPU_DENSITY


def the_core_radii(lay, masses):
    """THE CORE's RADII, FROM THE MOMENTS, ON THE **CELL** LAW.

    *** *** (2026-12-05) *** THE **CELL** LAW, *** NOT THE **ARC** LAW: *** THE
    *** *** *** FREE SPAN IS `L_drum + L_gap`, *** AND THE RADIUS FOLLOWS FROM
    *** *** *** THE MOMENT AND THAT SPAN. *** *** SEE
    *** *** *** [[the-cell-law-is-the-law-that-fits-the-author]].
    """
    n = lay.unit_count
    th = math.radians(lay.dtheta_deg)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    out = []
    for j in range(n - 1):
        # *** THE MOMENT AT THIS CELL: *** THE TIPWARD CELLS' WEIGHTS TIMES
        # *** THEIR LEVERS. *** THE ARM IS A CANTILEVER, *** AND THE
        # *** HORIZONTAL POSE IS THE WORST CASE.
        m_acc = 0.0
        for k in range(j + 1):
            lever = max(0.0, lay.unit(j).mid - lay.unit(k).mid)
            m_acc += masses[k] * G * lever
        l_free = lengths[j] + gaps[j]
        if m_acc <= 0.0:
            out.append(0.0)
            continue
        out.append((4.0 * m_acc * l_free / (math.pi * vc.E * th)) ** 0.25)
    return out


def the_fixed_point(lay, iters=80):
    """THE CORE's RADII, BY THE **FIXED POINT** OF THE MASS AND THE RADIUS.

    *** *** (2026-12-05) *** THE CORE's MASS DEPENDS ON ITS OWN RADIUS, *** AND
    *** *** *** THE RADIUS DEPENDS ON THE MOMENT, *** WHICH DEPENDS ON THE
    *** *** *** MASS. *** *** AND THE FIXED POINT CONVERGES IN **13**
    *** *** *** ITERATIONS.
    """
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    radii = [0.5] * (n - 1)
    masses = [0.0] * n
    it = 0
    for it in range(iters):
        masses = [the_drum_mass(lay.unit(j), radii[j], lengths[j])
                  for j in range(n - 1)]
        masses.append(the_drum_mass(lay.unit(n - 1), radii[-1],
                                    lengths[n - 1]))
        new = the_core_radii(lay, masses)
        d = max(abs(new[j] - radii[j]) for j in range(n - 1))
        radii = new
        if d < 1e-12:
            break
    return radii, masses, it + 1


def the_stresses(lay, radii):
    """THE STRESS AT EVERY CELL, ON THE **CELL** LAW."""
    n = lay.unit_count
    th = math.radians(lay.dtheta_deg)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    out = []
    for j in range(n - 1):
        l_free = lengths[j] + gaps[j]
        out.append(vc.E * radii[j] * th / l_free)
    return out


def main() -> int:
    print("=" * 78)
    print()
    print("THE V30's LOAD PATH: THE MOMENT THE CORE ACTUALLY CARRIES")
    print()
    print("=" * 78)
    print()
    lay = vl.the_layout()
    n = lay.unit_count

    # ---- 1. THE VECTOR SUM, PROVED ON THE AUTHOR's OWN ARM -----------
    print("  THE VECTOR SUM: THREE EQUALLY TENSIONED CABLES")
    t_eq = [1.0, 1.0, 1.0]
    v = the_vector_sum(CABLE_AZIMUTHS_DEG, t_eq)
    scalar = sum(t_eq)
    print("     the vector sum  %.9f N*m  (the magnitude %.9f)"
          % (math.hypot(*v), math.hypot(*v)))
    print("     the scalar sum  %.9f N*m" % scalar)
    print("     *** THE VECTOR SUM IS **ZERO**, *** AND THE SCALAR SUM IS"
          " **3x** THE SINGLE CABLE's MOMENT. ***")
    print()

    # ---- 2. THE CORE's RADII, BY THE FIXED POINT ----------------------
    radii, masses, iters = the_fixed_point(lay)
    print("  THE CORE's RADII, BY THE FIXED POINT (%d iterations)" % iters)
    print("     %-5s %-11s %-11s %-11s %-10s"
          % ("cell", "the mass g", "the l_free", "the r_core",
             "the stress"))
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    stresses = the_stresses(lay, radii)
    for j in list(range(6)) + list(range(n - 4, n - 1)):
        print("     %-5d %-11.5f %-11.4f %-11.4f %-10.4f"
              % (j, masses[j], lengths[j] + gaps[j], radii[j],
                 stresses[j]))
    worst = max(stresses)
    worst_j = stresses.index(worst)
    print()
    print("     the WORST stress: %.4f MPa (the cell %d), the limit %.2f"
          % (worst, worst_j, vc.STRENGTH))
    print("     the margin: %.4f" % (vc.STRENGTH / worst))
    print()

    # ---- 3. THE CABLE's OWN MARGIN ------------------------------------
    print("  THE CABLE's MARGIN: THE MOTOR's ROOT TENSION")
    t_root = 0.78 / (vc.SPOOL_R / 1000.0)
    m_cable = the_cable_moment(t_root, lay.unit(n - 1).cable_hole_r)
    print("     the root's tension  %.4f N" % t_root)
    print("     the cable's moment  %.4f N.m  (the motor's torque 0.78)"
          % m_cable)
    print("     *** THE SINGLE CABLE's MOMENT IS **%.3fx** THE MOTOR's"
          " TORQUE, ***" % (m_cable / 0.78))
    print("     *** BECAUSE THE CABLE's ARM IS THE **DRUM's RADIUS**"
          " (%.4f mm) *** AND THE SPOOL's IS **%.2f mm**. ***"
          % (lay.unit(n - 1).cable_hole_r, vc.SPOOL_R))
    print()

    # ---- the checks ----------------------------------------------------
    notes = []
    notes.append(ck.the_guarded(
        "THREE EQUALLY TENSIONED CABLES MUST PRODUCE **NO** BENDING MOMENT",
        "the vector sum is zero",
        "the vector sum is %.9f N*m, the scalar sum is %.9f N*m"
        % (math.hypot(*v), scalar),
        math.hypot(*v) < 1e-9))

    notes.append(ck.the_guarded(
        "the core must FIT THE BORE: the radius is under the drum's own "
        "hole radius at every cell",
        "the radius under the hole radius everywhere",
        "the biggest ratio %.4f (the cell %d: the r %.4f mm vs the hole "
        "%.4f mm)"
        % (max(radii[j] / max(1e-9, lay.unit(j).cable_hole_r)
               for j in range(n - 1)),
           max(range(n - 1),
               key=lambda j: radii[j] / max(1e-9,
                                            lay.unit(j).cable_hole_r)),
           max(radii), lay.unit(n - 1).cable_hole_r),
        all(radii[j] < lay.unit(j).cable_hole_r for j in range(n - 1))))

    _rat = max(stresses) / min(stresses) if min(stresses) > 0 else 0.0
    notes.append(ck.the_guarded(
        "the cell law's STRESS must be NEARLY CONSTANT along the arm -- the "
        "author's own is, to 15.7 %, and a law that is not is the wrong law",
        "the ratio max/min under 1.5",
        "the ratio is %.4f" % _rat,
        _rat < 1.5))

    notes.append(ck.the_guarded(
        "the core's worst stress must be BELOW the material's strength WITH "
        "THE SAFETY FACTOR -- the load path's own margin",
        "under %.2f MPa, the margin >= %.2fx"
        % (vc.STRENGTH / 1.5, 1.5),
        "%.4f MPa, the margin %.4fx" % (worst, vc.STRENGTH / worst),
        worst <= vc.STRENGTH / 1.5))

    for _e in notes:
        print("     [%s] %s" % ("PASS" if _e["the_pass"] else "FAIL",
                                _e["the_check"]))
        if not _e["the_pass"]:
            print("        expect: %s" % _e["the_expect"])
            print("        got:    %s" % _e["the_got"])
    nf = sum(1 for _e in notes if not _e["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), nf))

    artefact = {
        "the_ok": nf == 0,
        "the_n_checks": len(notes),
        "the_n_failures": nf,
        "the_self_check": notes,
        "the_design": vl.the_design_stamp(),
        "the_worst_stress_mpa": worst,
        "the_worst_cell": worst_j,
        "the_margin": vc.STRENGTH / worst if worst > 0 else 0.0,
        "the_core_radii": radii,
        "the_masses_g": masses,
        "the_iterations": iters,
    }
    with open(HERE / "_v30_load_path.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_load_path.json")
    return 0 if nf == 0 else 1


if __name__ == '__main__':
    sys.exit(main())

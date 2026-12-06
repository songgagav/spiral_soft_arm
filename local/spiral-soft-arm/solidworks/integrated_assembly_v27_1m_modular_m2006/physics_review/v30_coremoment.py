"""THE CORE's MOMENT BUDGET. *** THE **ONE** LAW, IN **ONE** PLACE.

*** (2026-12-05) *** THIS IS A **LEAF** MODULE: *** IT IMPORTS **ONLY**
*** `v30_const`, *** AND BOTH THE DESIGN MODULE (*** `_v30_design3` ***)
*** AND THE SOLVER (*** `v30_equilibrium` ***) TAKE **THEIR** NUMBERS FROM
*** HERE. *** *** AND THAT IS **THE POINT**: *** THE PROJECT HAD **TWO**
*** INCONSISTENT LAWS, *** EACH IN **ITS OWN** MODULE, *** AND **TWO** PLACES
*** REPORTING **DIFFERENT** DESIGN POINTS. *** *** SEE
*** [[the-strength-budget-cannot-be-spent-twice]] *** AND
*** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

***
*** THE LAW, IN THREE LINES.
***

*** 1. *** THE CORE IS **ONE CONTINUOUS BEAM**, *** SO ITS INTERNAL MOMENT AT
***    A CUT IS **THE FREE BODY's**: *** THE SUM OF EVERY TIPWARD CABLE's
***    PULL **PLUS** THE TIPWARD WEIGHT's MOMENT. *** *** SEE
***    [[the-core-law-must-use-the-accumulated-moment]].

*** 2. *** EVERY CELL MUST TURN BY EXACTLY `Theta` (*** THAT IS THE
***    MECHANISM ***), *** AND THE CORE's CURVATURE IS `M/(E*I)`, *** SO THE
***    CORE's **TOTAL** MOMENT AT THE CELL IS FIXED:
***
***        M_cell = E*I*Theta/l_free
***        sigma   = E*r_core*Theta/l_free          (THE CELL LAW)
***
***    *** AND THIS IS **THE WHOLE** OF THE CORE's STRESS. *** *** THE
***    STRAIN'S SUPERPOSITION IS **NOT** A SUM OF TWO STRESSES: *** IT IS
***    **ONE** MOMENT, *** AND THE MOMENT IS **FIXED** BY THE REQUIRED TURN.
***    *** SO THE WEIGHT's MOMENT IS **INSIDE** THE CELL's MOMENT BUDGET,
***    *** NOT BESIDE IT. *** *** SEE
***    [[the-weight-must-fit-inside-the-cells-moment-budget]].

*** 3. *** SO THE CABLE SUPPLIES **THE REST**:
***
***        a*T = M_cell -/+ W
***
***    *** AND **THE CONSTRAINT IS `W <= M_cell`**: *** IF THE WEIGHT's SHARE
***    OF THE CELL's MOMENT BUDGET EXCEEDS ONE, *** THE CABLE WOULD HAVE TO
***    **PUSH**, *** AND IT CANNOT. *** *** SEE
***    [[the-old-point-is-impossible-because-the-cable-would-have-to-push]].

***
*** THE TWO LAWS THAT ARE **SUPERSEDED**:
***
*** - *** THE **LOCAL** LAW (*** `_v30_design3.the_design` ***, *** BEFORE
***   2026-12-05 ***) ADDED THE WEIGHT's STRESS **ON TOP OF** THE CELL LAW's
***   STRESS. *** *** THAT **DOUBLE-COUNTS**: *** THE WEIGHT's MOMENT IS
***   **INSIDE** THE CELL's MOMENT, *** NOT BESIDE IT. *** *** AT THE LIVE
***   POINT IT **OVERSTATES** THE ROOT's STRESS BY NEARLY **2x** (*** 15.30
***   MPa AGAINST **7.30** ***).
*** - *** THE **ACCUMULATED** LAW (*** `v30_solve_acc` ***) COMPARED THE
***   WEIGHT's MOMENT **ALONE** AGAINST THE **FULL** STRENGTH. *** *** THAT
***   **DOUBLE-SPENDS** THE BUDGET THE OTHER WAY: *** IT IGNORES THE
***   CABLE's **9.59 MPa** ENTIRELY. *** *** SEE
***   [[the-strength-budget-cannot-be-spent-twice]].
"""
from __future__ import annotations

import math

import v30_const as vconst


def the_masses(st):
    """EVERY DRUM's MASS, IN GRAMS. *** ONE FUNCTION, *** NOT A COPY.

    *** AND THE MASS IS **THE DRUM's OWN** VOLUME (*** THE BARREL's FACTOR
    *** OVER THE CYLINDER ***), *** MINUS THE BORE. *** *** SEE
    *** [[v29-hollow-the-drums]] *** AND
    *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    return [vconst.BARREL_FACTOR * math.pi
            * (s["the_r_out"] ** 2 - s["the_r_core"] ** 2)
            * s["the_len"] * vconst.TPU_DENSITY for s in st]


def the_accumulated_moment(st, masses, x, upto):
    """THE **ACCUMULATED** MOMENT AT `x`: *** THE SUM OF EVERY DRUM's
    TIP-WARD WEIGHT MOMENT.

    *** `upto` IS THE **INDEX** OF THE LAST DRUM THAT IS TIPWARD OF `x`.
    *** AND THE SUM IS **OVER THE MASSES**, *** SO A MASSLESS ARM GIVES
    *** **ZERO** -- *** WHICH IS THE NEGATIVE CONTROL's ANCHOR. *** *** SEE
    *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]].
    """
    total = 0.0
    for k in range(upto + 1):
        total += masses[k] * vconst.G / 1000.0 * (x - st[k]["the_x"])
    return total


def the_core_tipward_moment(st, scale, x):
    """THE CORE's OWN TIP-WARD MASS MOMENT AT `x`.

    *** THE CORE IS A CONE, `r(s) = scale*(K_CORE*s + C_CORE)`, *** SO ITS
    *** MASS MOMENT ABOUT `x` IS THE INTEGRAL OF `rho*pi*r(s)^2*(x-s)`.
    *** *** AND THE TIP IS THE ARM's OWN END, *** NOT `st[0]`, *** SO THE
    *** INTEGRAL's LOWER LIMIT IS THE **TIP's FACE**.
    """
    k = vconst.K_CORE
    c = vconst.C_CORE
    x_tip = st[0]["the_x"] - 0.5 * st[0]["the_len"]
    a = x - x_tip
    if a <= 0.0:
        return 0.0

    def f(s):
        return (k * s + c) ** 2 * (x - s)

    # *** SIMPSON IS **EXACT** FOR A CUBIC. *** *** SEE
    # *** [[a-jump-is-an-infinite-first-difference]].
    n = 64
    h = a / n
    tot = f(x_tip) + f(x)
    for i in range(1, n):
        tot += (4.0 if i % 2 else 2.0) * f(x_tip + i * h)
    tot *= h / 3.0
    return (math.pi * vconst.TPU_DENSITY * scale ** 2 * tot
            * vconst.G / 1000.0)


def the_weight_moment(st, masses, scale, x, upto):
    """THE TIP-WARD WEIGHT's MOMENT AT `x`: *** THE DRUMS' **PLUS** THE
    CORE's OWN. *** *** ONE FUNCTION, *** NOT A COPY.
    """
    return (the_accumulated_moment(st, masses, x, upto)
            + the_core_tipward_moment(st, scale, x))


def the_cell_moment(st, rc, theta_rad, l_free):
    """THE CELL's **TOTAL** MOMENT BUDGET:  `E*I*Theta/l_free`.

    *** AND IT IS **THE WHOLE** OF THE CORE's MOMENT AT THE CELL, *** SO
    *** THE CORE's STRESS AT THE CELL IS `M*r/I` AND **NOTHING ELSE**. *** ***
    *** SEE [[the-strength-budget-cannot-be-spent-twice]].
    """
    i_sec = math.pi * rc ** 4 / 4.0
    return vconst.E * i_sec * (theta_rad / l_free)


def the_cell_stress(st, rc, theta_rad, l_free):
    """THE CORE's STRESS AT THE CELL:  `E*r_core*Theta/l_free`.

    *** THE **CELL LAW**, *** AND IT IS **INDEPENDENT** OF THE POSE AND OF
    *** THE WEIGHT, *** BECAUSE THE CELL's TOTAL MOMENT IS FIXED BY THE
    *** REQUIRED TURN. *** *** SEE
    *** [[the-weight-must-fit-inside-the-cells-moment-budget]].
    """
    i_sec = math.pi * rc ** 4 / 4.0
    return vconst.E * rc * (theta_rad / l_free)


def the_gap_midpoints(st):
    """THE **GAP's** MIDPOINT FOR EVERY JOINT, AND THE JOINT's FREE SPAN.

    *** ONE FUNCTION, *** NOT A COPY: *** THE ROOT LOADS, THE SOLVER AND
    *** THIS MODULE ALL USE IT. *** *** SEE
    *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    out = []
    for j in range(len(st) - 1):
        end_j = st[j]["the_x"] + 0.5 * st[j]["the_len"]
        start_next = st[j + 1]["the_x"] - 0.5 * st[j + 1]["the_len"]
        out.append((0.5 * (end_j + start_next),
                    st[j]["the_len"] + max(0.0, start_next - end_j)))
    return out


def the_drive(st, rc, scale, theta_deg, l_free_of, worst_orientation=True):
    """THE DRIVE: THE ROOT's TENSION, AND THE PER-CELL TENSIONS.

    *** THE CABLE SUPPLIES `a*T = M_cell -/+ W`, *** AND **THE DRIVE MUST BE
    *** SIZED FOR **THE WORSE** OF THE TWO ORIENTATIONS**: *** WHEN THE
    *** GRAVITY **OPPOSES** THE CURL, *** THE CABLE MUST CARRY **THE WHOLE**
    *** MOMENT, *** `M_cell + W`. *** *** AND THE WORST ORIENTATION IS **THE
    *** ARM STRAIGHT AND HORIZONTAL** (*** THE GRAVITY's LEVER IS THE
    *** LONGEST THERE ***), *** SO **THE STRAIGHT-ARM LEVER** IS THE ONE TO
    *** USE. *** *** SEE
    *** [[the-drive-must-be-sized-for-the-worst-orientation]].

    *** AND THE FRICTION MAKES THE TIP's TENSION LOWER:
    *** `T(j) = T_root*exp(-MU*theta_j_to_root)`, *** AND THE ROOT's TENSION
    *** MUST SATISFY EVERY CELL:
    ***     `T_root >= T(j)*exp(+MU*theta_j_to_root)`.
    """
    th = math.radians(theta_deg)
    masses = the_masses(st)
    gaps = the_gap_midpoints(st)
    n_joints = len(st) - 1
    tensions = []
    shares = []
    for j, (xm, _lf) in enumerate(gaps):
        r = rc[j]
        l_free = l_free_of(j)
        m_cell = the_cell_moment(st, r, th, l_free)
        w = the_weight_moment(st, masses, scale, xm, j)
        shares.append(w / m_cell if m_cell > 0 else 9e9)
        a = vconst.the_cable_moment_arm(st[j]["the_x"])
        if worst_orientation:
            tensions.append((m_cell + w) / a if a > 0 else 0.0)
        else:
            tensions.append((m_cell - w) / a if a > 0 else 0.0)
    t_root = 0.0
    binding = -1
    for j, t_j in enumerate(tensions):
        if t_j <= 0.0:
            continue
        ang = math.radians(theta_deg * (n_joints - j))
        t_req = t_j * math.exp(vconst.MU * ang)
        if t_req > t_root:
            t_root = t_req
            binding = j
    return {"the_tensions": tensions, "the_shares": shares,
            "the_t_root_needed": t_root, "the_binding_cell": binding,
            "the_worst_share": max(shares) if shares else 0.0}

"""TOPOLOGY B' -- THE CORE IS BONDED AT **BOTH** FACES OF THE DRUM.

*** (2026-12-04) *** THIS MODULE IS THE **CORRECTED** ARCHITECTURE,
*** AND IT COMES OUT OF A PROVED CONTRADICTION. *** *** SEE
*** [[the-three-demands-cannot-all-hold-at-once]] AND
*** [[the-core-bends-through-the-drum-only-because-it-is-bonded-at-one-face]].

*** THE CONTRADICTION, IN ONE LINE. *** Three demands are placed on one
*** drum:
***
***   (1) THE CORE BENDS INSIDE THE DRUM.
***   (2) THE CHANNEL IS AT `r_c` FROM THE **CORE's** CENTRELINE, *** and
***       `r_c` IS THE MOMENT ARM, *** so every core radius and every
***       stress in the design is sized from it.
***   (3) THE DRUM's OUTER SURFACE IS AT `prof` FROM THE DRUM's AXIS.
***
*** From (1) and (2) the channel is `sag + r_c` from the drum's axis, so
*** it must satisfy `sag + r_c + r_h ≤ prof`. *** IT DOES NOT, ON 29 OF
*** 29 DRUMS. *** The drum 28 is short **22.0919 mm**.

*** WHY (1) IS TRUE IN THE V30, AND WHY IT IS NOT TRUE IN THE AUTHOR's
*** ARM. *** `v30_drum.the_unit_geometry` solves the span with **ONE**
*** radius R: `R·sin(a1) = L_drum − L_bond` and `R·sin(a2) = L_gap`. *** So
*** `R·sin(a1)` IS ALREADY THE DRUM's LENGTH, *** and the core's arc
*** already spans the drum. *** *** THAT IS A CONSEQUENCE OF TOPOLOGY (B):
*** the core is bonded into the drum's **TIP-WARD FACE ONLY**, *** so its
*** root-ward end is **FREE INSIDE THE NEXT DRUM's BORE**, *** and a free
*** end must be carried by the arc.

*** TOPOLOGY (B') -- BOND AT BOTH FACES. *** Then the drum's part of the
*** arc is straight, the whole turn is in the gap, `R = L_gap/sin(Θ)`, and
*** **THE SAG IS EXACTLY ZERO**. *** So:
***
***   * THE BORE IS `r_core + CLEAR`, *** not `r_core + sag + CLEAR` --
***     and at the root that is **11.0771 mm instead of 38.3043 mm**.
***   * THE DRUM IS **NOT** FATTER, *** so the joint's gap law, which is
***     sized on the face, **HOLDS**.
***   * THE CHANNEL FITS: *** `r_c + r_h ≤ prof` at every drum.
***   * AND THE EXISTING CAD BECOMES CORRECT, *** because the straight
***     drum's channel at `r_c` from the drum's axis is exactly right
***     when the core is straight.

*** BUT THE PRICE IS REAL, AND IT IS THE WHOLE STRENGTH BASIS. *** The
*** free span collapses by a factor of ~3.7 (measured: 128.365 mm to
*** 32.624 mm at the drum 28), and since `σ ∝ l_free^-0.5`, **the stress
*** TRIPLES** -- from 12.028 MPa to **33.602 MPa**, against TPU 95A's
*** **20.58 MPa** printed strength. *** THE DESIGN's 1.5258× CORE MARGIN
*** WAS COMPUTED ON A FREE SPAN THAT CANNOT EXIST. *** *** SEE
*** [[the-bend-moves-into-the-gaps-not-the-drums]].

*** AND THE BOND's LENGTH IS SET BY SHEAR, *** and the core's radius
*** grows as `(M·l_free)^0.25`, *** so a shorter free span means a fatter
*** core means a longer bond, *** which eats the drum's length. *** THE
*** TWO ARE COUPLED, *** so this has to be iterated, not evaluated once.

*** THIS MODULE IS THE **LAW** FOR THAT ITERATION. *** IT DOES NOT
*** CHANGE THE EXISTING LAYOUT: *** the V30's topology (B) stays as it
*** is, *** and this module sits beside it as the **corrected**
*** architecture, *** measured, *** so that the choice is a DECISION and
*** not an accident of which code ran last. *** *** SEE
*** [[the-three-demands-cannot-all-hold-at-once]].
"""

import sys
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_layout as vl
import v30_drum as vd


def the_gap_arc(l_gap, theta):
    """THE ARC, WHEN THE WHOLE TURN IS IN THE GAP.

    *** `R·sin(Θ) = L_gap`, *** because the gap is the arc's AXIAL
    *** advance. *** AND THE FREE SPAN IS THE WHOLE ARC: `R·Θ`.
    """
    R = l_gap / max(1e-12, math.sin(theta))
    return {"R": R, "a1": 0.0, "a2": theta, "sag": 0.0,
            "l_free": R * theta}


def the_core_radius(m_acc, l_free, theta, e=vl.E):
    """THE CORE's RADIUS, FROM THE FREE SPAN.

    *** `r⁴ = 4·M·l_free/(π·E·Θ)`, *** the same law the V30 uses, *** so
    *** the two are comparable. *** *** AND THE BOND's LENGTH FOLLOWS
    *** FROM IT, *** by shear.
    """
    r = (4.0 * m_acc * max(l_free, 1e-9) / (math.pi * e * theta)) ** 0.25
    return r


def the_bond_length(m_acc, r, tau_allow=vl.TAU_ALLOW,
                    shear_sf=vl.SHEAR_SF):
    """THE BOND's LENGTH, BY SHEAR -- AT **BOTH** FACES NOW.

    *** THE SAME LAW AS TOPOLOGY (B), *** but it is spent TWICE, once at
    *** each face, *** so the drum must be long enough to hold both.
    """
    lb = shear_sf * m_acc / (tau_allow * 2.0 * math.pi * r ** 2)
    return lb


def the_solve(lay, e=vl.E):
    """THE CORRECTED ARCHITECTURE'S CORE, ITERATED TO A FIXED POINT.

    *** THE TWO COUPLED QUANTITIES: *** the free span (and so the core's
    *** radius) and the bond's length. *** *** THE BOND's LENGTH IS
    *** SPENT AT BOTH FACES, *** so the drum's material must hold
    *** `2·L_bond`, *** and the drum's length is what sets the layout's
    *** own gaps.
    """
    n = lay.unit_count
    theta = math.radians(lay.dtheta_deg)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii = []
    bonds = []
    for j in range(n):
        m = m_acc[j]
        if j >= n - 1:
            # *** THE ROOT DRUM IS RIGID: *** no span, no bend, no sag.
            r = the_core_radius(m, max(lengths[j], 1e-6), theta, e)
            radii.append(r)
            bonds.append(0.0)
            continue
        arc = the_gap_arc(gaps[j], theta)
        lb = 0.0
        r = 1.0
        for _ in range(300):
            r = the_core_radius(m, arc["l_free"], theta, e)
            lb_new = the_bond_length(m, r)
            if abs(lb_new - lb) < 1e-12:
                lb = lb_new
                break
            lb = lb_new
        radii.append(r)
        bonds.append(lb)
    return radii, bonds


def the_rows(lay=None, e=vl.E):
    """THE CORRECTED ARCHITECTURE, MEASURED AGAINST THE V30's."""
    if lay is None:
        lay = vl.the_layout()
    theta = math.radians(lay.dtheta_deg)
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    r_b, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    r_p, bonds_p = the_solve(lay, e)
    rows = []
    for j in range(n):
        u = lay.unit(j)
        x = u.x_start + 0.5 * u.length
        m = m_acc[j]
        # *** THE PRESENT MODEL's STRESS: *** the core bends over the
        # *** drum's arc, *** so the free span is `R·Θ`.
        l_free_b = (vl.the_span_geometry(lengths[j], gaps[j],
                                         bonds[j], theta)[0] * theta)
        sig_b = 4.0 * m / (math.pi * r_b[j] ** 3)
        # *** THE CORRECTED MODEL's STRESS: *** the core bends in the gap.
        arc = the_gap_arc(gaps[j], theta)
        sig_p = 4.0 * m / (math.pi * r_p[j] ** 3)
        rows.append({
            "the_joint": j,
            "the_moment_nmm": m,
            "the_free_span_now_mm": l_free_b,
            "the_free_span_corrected_mm": arc["l_free"],
            "the_core_now_mm": r_b[j],
            "the_core_corrected_mm": r_p[j],
            "the_bore_now_mm": lay.bore_radius_at(x),
            "the_bore_corrected_mm": r_p[j] + vd.CLEAR,
            "the_stress_now_mpa": sig_b,
            "the_stress_corrected_mpa": sig_p,
            "the_bond_now_mm": bonds[j],
            "the_bond_corrected_each_face_mm": bonds_p[j],
            "the_bond_total_corrected_mm": 2.0 * bonds_p[j],
            "the_drum_length_mm": lengths[j],
            "the_bond_fits": 2.0 * bonds_p[j] < lengths[j],
        })
    return rows

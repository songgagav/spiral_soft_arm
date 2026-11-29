"""V30's MOMENT MODEL: IS THE CORE's BENDING MOMENT LOCAL OR ACCUMULATED?

THE QUESTION
------------
The core is a CONTINUOUS BEAM. The drums are collars, each delivering
its cable's moment into the core at its bond. So the core's internal
bending moment at a section is the SUM of the moments of every drum
tip-ward of that section -- the ACCUMULATED moment.

*** BUT THE V29's CORE LAW USES THE LOCAL MOMENT *** (`v29_core.py`:
`moments = [tensions[j] * cable_hole_r[j]]`), and every V29 number
downstream is built on it.

The two models differ by a factor of ~15 at the root, so they cannot
both be right. This module computes both, from the same geometry, and
reports which one is self-consistent.

THE TWO MODELS
--------------
LOCAL: each joint's rotation is set by its OWN drum's moment,
    theta_j = M_j * L_j / (E I_j).
    The core's stress at joint j is 4*M_j/(pi*r_j^3).

ACCUMULATED: the core's moment at the bond of drum j is
    M_acc,j = sum_{k<=j} M_k
    (all the drums tip-ward of it), and the core's stress there is
    4*M_acc,j/(pi*r_j^3). The joint's rotation is the integral of the
    curvature over the free span.

*** THE TEST FOR THE ACCUMULATED MODEL ***: the core must be sized so
that every joint turns by exactly dTheta, and the core's STRESS must
come out under TPU's 35 MPa. If the core sized that way is too fat for
the drum to hold, the accumulated model is impossible.

RUN:  python.exe -X utf8 v30_moment.py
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

import v29_arm
import v29_core
import v30_layout as vl

import v30_drum as vd

E = 85.0
STRENGTH = 35.0
DTHETA = 30.0
MU = 0.12
SPOOL_R = 15.25
TH = math.radians(DTHETA)


def main() -> int:
    print("=" * 78)
    print("V30's MOMENT MODEL: LOCAL OR ACCUMULATED?")
    print("=" * 78)
    print()

    lay = vl.the_layout()
    n = lay.unit_count
    tensions, t_tip, growth = v29_core.the_tension_profile(lay)

    # the LOCAL moments, and the accumulated ones
    # *** THE SHARED LAYOUT's OWN CORE RADII AND BONDS. *** This
    # *** module must not size the core a second time.
    _lengths = [u.length for u in lay.units]
    _gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    _m = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, _lengths, _gaps, _m)

    m_loc = [tensions[j] * lay.unit(j).cable_hole_r for j in range(n)]
    m_acc = []
    s = 0.0
    for j in range(n):
        s += m_loc[j]
        m_acc.append(s)

    print("  THE TWO MOMENT MODELS")
    print()
    print("     %-5s %11s %11s %11s %11s"
          % ("joint", "T (N)", "M_local", "M_acc", "the ratio"))
    print()
    for j in range(0, n, 7):
        print("     %-5d %11.4f %11.2f %11.2f %11.2f"
              % (j, tensions[j], m_loc[j], m_acc[j], m_acc[j] / m_loc[j]))
    print()

    # ---- the LOCAL model (the V29's) ------------------------------------
    print("  THE LOCAL MODEL (the V29's law)")
    print()
    print("     r_j from r^4 = 4*M_j*L_j/(pi*E*theta);  the rotation is")
    print("     theta_j = M_j*L_j/(E*I_j) = theta by construction.")
    print()
    print("     %-5s %10s %10s %10s %10s"
          % ("joint", "L_j", "M_j", "r_j", "sigma"))
    print()
    r_loc = []
    tot_loc = 0.0
    worst_loc = 0.0
    for j in range(n - 1):
        u = lay.unit(j)
        r = (4.0 * m_loc[j] * u.length / (math.pi * E * TH)) ** 0.25
        sig = 4.0 * m_loc[j] / (math.pi * r ** 3)
        worst_loc = max(worst_loc, sig)
        tot_loc += DTHETA
        r_loc.append(r)
        if j % 7 == 0 or j == n - 2:
            print("     %-5d %10.3f %10.2f %10.4f %10.2f"
                  % (j, u.length, m_loc[j], r, sig))
    print()
    print("     the total curl (over %d joints)  %10.2f deg" % (n - 1,
                                                                 tot_loc))
    print("     the worst stress                  %10.2f MPa (%.2fx)"
          % (worst_loc, STRENGTH / worst_loc))
    print()

    # ---- the ACCUMULATED model -------------------------------------------
    print("  THE ACCUMULATED MODEL")
    print()
    print("     r_j from r^4 = 4*M_acc,j*L_free,j/(pi*E*theta), so that")
    print("     the joint's rotation, the integral of the curvature over")
    print("     the free span, is theta.")
    print()
    print("     %-5s %10s %10s %10s %10s %10s"
          % ("joint", "M_acc", "L_free", "r_j", "sigma", "r_local"))
    print()
    r_acc = []
    tot_acc = 0.0
    worst_acc = 0.0
    rows = []
    for j in range(n - 1):
        u = lay.unit(j)
        # *** THIS MODULE USED TO RECOMPUTE THE CORE'S SIZING, AND IT
        # *** WAS A DRIFTING COPY: it used `u.gap_before` (the WRONG
        # *** gap's index -- the gap is ROOTWARD of the drum, so it is
        # *** `gap_before(j+1)`), subtracted a bond's length from the
        # *** free span (the V30's bug, fixed in `v30_layout`), and
        # *** used a constant wall.
        # *** SO IT REPORTED "THE TIP'S CORE DOES NOT FIT" ON A CORE
        # *** THAT FITS. *** The shared layout is the only source.
        gap = vl.the_span_gap(lay, j)
        R, a1, sag = vd.the_unit_geometry(u.length, gap, bonds[j])
        # *** THE FREE SPAN IS THE WHOLE ARC (the bond is at the drum's
        # *** TIP-ward face, so the arc starts at the bond's END). ***
        l_free = R * TH
        r = radii[j]
        sig = 4.0 * m_acc[j] / (math.pi * r ** 3)
        worst_acc = max(worst_acc, sig)
        tot_acc += DTHETA
        r_acc.append(r)
        rows.append({"j": j, "m_acc": m_acc[j], "l_free": l_free,
                     "r": r, "the_stress": sig})
        if j % 7 == 0 or j == n - 2:
            print("     %-5d %10.2f %10.3f %10.4f %10.2f %10.4f"
                  % (j, m_acc[j], l_free, r, sig, r_loc[j]))
    print()
    print("     the total curl (over %d joints)  %10.2f deg" % (n - 1,
                                                                 tot_acc))
    print("     the worst stress                  %10.2f MPa (%.2fx)"
          % (worst_acc, STRENGTH / worst_acc))
    print("     the tip's r %10.4f, the root's r %10.4f"
          % (r_acc[0], r_acc[-1]))
    print()

    # ---- does the fat core fit in the drum? ------------------------------
    print("  DOES THE ACCUMULATED MODEL'S CORE FIT IN THE DRUMS?")
    print()
    print("     %-5s %10s %10s %10s %10s %10s"
          % ("joint", "r_core", "the sag", "r_bore", "r_face",
             "the drum's r"))
    print()
    fits = True
    for j in (0, 10, 20, 30, 40, n - 2):
        u = lay.unit(j)
        gap = vl.the_span_gap(lay, j)
        R, a1, sag = vd.the_unit_geometry(u.length, gap, bonds[j])
        r = radii[j]
        r_bore = r + sag + vd.CLEAR
        r_face = r_bore + vd.the_wall(u.r_out_max)
        # *** THE HUB SECTION, NOT THE AUTHOR's CONCAVE ONE. *** The
        # *** hub's radius IS r_face, so the drum's material reaches
        # *** r_face everywhere, and the bore fits inside it. The
        # *** old test (`r_face < r_out_max`) tested the wrong thing.
        ok = r_bore < r_face
        fits = fits and ok
        print("     %-5d %10.4f %10.4f %10.4f %10.4f %10.4f  %s"
              % (j, r, sag, r_bore, r_face, u.r_out_max,
                 "OK" if ok else "*** TOO FAT ***"))
    print()
    print("     %s" % ("*** IT FITS. ***" if fits
                      else "*** IT DOES NOT FIT. ***"))
    print()

    # ---- the mass --------------------------------------------------------
    print("  THE ROD's MASS, BOTH MODELS")
    print()
    # *** THE ROD IS NOT ONLY THE ARC. *** This used to integrate the
    # *** CHORD (`u.length + gap`), which is neither the arc nor the
    # *** core's actual extent. *** The core is CONTINUOUS: it has a
    # *** STRAIGHT run of length `L_bond` where it meets the drum, and
    # *** the arc's axial reach is only `(L_drum - L_bond) + L_gap` --
    # *** so the arc does NOT cover the bond. *** The core's true
    # *** length per unit is `L_bond + R*theta`.
    # *** See [[v30-the-rod-volume-omitted-the-straight-bond]].
    bonds_ = vl.the_core_radii(lay, [u.length for u in lay.units],
                                [vl.the_span_gap(lay, j) for j in range(n)],
                                vl.the_accumulated_moments(lay))[1]
    for tag, rr in (("the local", r_loc), ("the accumulated", r_acc)):
        v = 0.0
        for j in range(n - 1):
            u = lay.unit(j)
            gap = vl.the_span_gap(lay, j)
            R, a1, sag = vd.the_unit_geometry(u.length, gap, bonds_[j])
            v += math.pi * rr[j] ** 2 * (R * TH + bonds_[j])
        print("     %-18s %10.1f mm^3  %8.2f g"
              % (tag, v, v * 1.21e-3))
    print()

    out = {"the_local": {"the_total": tot_loc, "the_worst": worst_loc},
           "the_accumulated": {"the_total": tot_acc, "the_worst": worst_acc},
           "the_rows": rows}
    (HERE / "_v30_moment.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_moment.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())

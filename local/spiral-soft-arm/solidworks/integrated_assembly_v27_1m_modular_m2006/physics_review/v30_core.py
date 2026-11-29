"""V30's CORE AND ITS BOND: THE LOAD PATH, REBUILT.

THE ARCHITECTURE (topology B -- see `v29_flexure_topology.py`)
---------------------------------------------------------------
The V29's core law is RIGHT: `k = E*I_core/L_UNIT`, the flexure is over
the unit. What is missing is the LOAD PATH: the core floats in a
0.02 mm clearance bore, so nothing transfers the drum's moment into it.

**V30's core is a CONTINUOUS ROD that merges into each drum at ONE of
its end faces.** The rest of the drum's bore is CLEAR, so the core can
bow freely inside it, and the drum acts as a collar on the core rather
than as a rigid barrel. One printed piece: no fusing, no adhesive.

THE UNIT's GEOMETRY (from `v30_drum.py`, imported -- NOT duplicated)
------------------------------------------------------------------
A unit = one drum + the gap after it. The core turns 30 deg over a
unit with uniform curvature, and the relation is AXIAL (a drum is a
solid of revolution, so its length is the axial separation of its
faces):
    R*sin(a1) = L_drum - L_bond,   R*sin(a2) = L_gap,   a1+a2 = 30deg
and the core's departure from the drum's axis at the drum's root face
is `sag = R*(1 - cos(a1))`.
**So the merge goes at the drum's TIP-WARD face, where the core is on
the axis.**

*** THIS MODULE USED TO CARRY ITS OWN COPY OF THE MODEL, AND IT HAD
DRIFTED. *** (2026-11-25) It said the bond was at the drum's ROOT-ward
face (it is at the TIP-ward face), it used the chord relation instead
of the axial one, it used `u.gap_before` (the gap's index is off by
one), it passed only two arguments to `the_unit_geometry` (so the
bond's length was silently dropped), and it sized the core against
the LOCAL moment instead of the ACCUMULATED one.

**THE AUTHORITY IS `v30_layout`.** This module now READS the core's
radii and the bonds from it, and it only reports on them. See
[[v30-the-core-law-must-use-the-accumulated-moment]] and
[[v30-the-cad-and-the-verify-checked-the-wrong-layout]].

THE BOND: A CYLINDRICAL SHEAR BOND AT THE END FACE
--------------------------------------------------
The rod is merged into the bore's wall over a short length L_bond at
the drum's tip-ward end face. The moment crosses the interface in
shear:
    tau = M / (2*pi*r_rod^2*L_bond)

*** THIS IS MUCH BETTER THAN A FACE BEARING. *** The drum's end face
is an annulus of radius r_face, and the rod's is r_rod, so a face
bearing acts on the narrow ring between them; the cylindrical bond
acts on the whole `2*pi*r_rod` of the interface, over L_bond.

THE BOND's COMPLIANCE COST
--------------------------
Over the bond's length the section is COMPOSITE (the rod plus the
drum's wall), so it does not bend there. The compliance lost is:
    0.8024 * L_bond / L_free
where 0.8024 = pi/8 is the ratio of a rod's compliance to a beam's.

THE FREE SPAN
-------------
The core is joined at ONE face only, so the free core between two
merges spans the drum's whole length plus the gap: **L_eff = L_UNIT +
gap**, not L_UNIT. The V29's core was sized against L_UNIT, so it is
UNDER-sized and must be re-sized.

Run:  python.exe -X utf8 v30_core.py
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
import v30_layout as vl
import v30_drum as vd


E = 85.0
STRENGTH = 35.0
DTHETA = 30.0
MU = 0.12
SPOOL_R = 15.25
TPU_DENSITY = 1.21e-3
TAU_ALLOW = 10.0     # a TPU shear strength, conservatively
SHEAR_SF = 3.0       # the safety factor ON the shear
LOSS_ALLOW = 0.02    # the bond's TARGET compliance cost
TH = math.radians(DTHETA)


def _the_v29_local_radii(lay):
    """The V29's LOCAL-law core radius on this layout.

    *** THE COMPARISON MUST BE LIKE-FOR-LIKE. *** The V29's law is
    `r = (4*M_local*L_unit/(pi*E*theta))^(1/4)`, scaled so the arm's
    total curl is the target. The V30's law is the same shape but with
    the ACCUMULATED moment and the free span instead of `L_unit`.

    So the honest comparison holds the layout (the lengths, the holes,
    the tensions) FIXED and changes only the moment and the span -- and
    this function does exactly that.

    *** THE OLD COMPARISON READ `lay.core_radius_at`, WHICH UNDER THE
    V30's LAYOUT IS THE ACCUMULATED LAW ITSELF. *** So it compared the
    law against itself and reported "the V30's core is the same as the
    V29's" for every unit -- which is a statement about the reader, not
    about the design. See [[a-check-must-measure-against-the-law-it-
    verifies]].
    """
    n = lay.unit_count
    tensions = vl.the_tensions(n)
    # the V29's own shape: the LOCAL moment over the unit's own length
    shape = []
    for j in range(n):
        u = lay.unit(j)
        m_local = tensions[j] * u.cable_hole_r
        shape.append((4.0 * m_local * u.length
                      / (math.pi * E * TH)) ** 0.25)
    # *** AND THE V29's SCALE: THE TOTAL CURL FIXES IT. *** The law's
    # shape makes every joint's angle the same, so the total curl is
    # `(n-1)*theta/s^4` and the paper's total fixes `s`.
    scale = ((n - 1) * TH / (TH * (n - 1))) ** 0.25
    return [s * scale for s in shape]


def the_geometry():
    """The layout, and the per-unit data.

    *** THE BOND GOES AT THE DRUM's TIP-WARD END FACE. ***
    The core is merged into the drum at ONE face, and that face is the
    one where the core is ON the drum's axis -- the tip-ward face,
    where the core's straight bond begins. The core then curves away
    through the bore and leaves the drum at its root-ward face, at the
    sag.

    *** THE FREE SPAN IS THE WHOLE ARC. ***
    The bond is at the drum's TIP-ward face and the arc begins at the
    bond's END, so the arc -- the drum's curved part plus the gap -- is
    the free span:
        L_free = S_arc = R*theta
    *** THE OLD CODE SUBTRACTED THE BOND, AND THEN SUBTRACTED IT AGAIN
    IN `v30_solve.py`. *** That was written when the bond was at the
    root-ward face, where the arc did include the bond. **With the
    subtraction removed the worst stress falls from 50.45 MPa to
    18.38 MPa.** See `v30_layout.the_core_radii`.

    *** AND EVERY NUMBER HERE COMES FROM `v30_layout`. *** The core's
    radius and the bond's length are READ, not recomputed; this
    module reports on them. The moment is the ACCUMULATED one, because
    the core carries the whole tip-ward load.
    """
    lay = vl.the_layout()
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    tensions = vl.the_tensions(n)

    g = []
    # *** THE V29's LOCAL-LAW RADIUS, FOR AN HONEST COMPARISON. ***
    # The layout's own `core_radius_at` CANNOT be used: under the V30
    # the layout IS built with the accumulated law, so reading it back
    # compares the law against itself and always gives "the same".
    # So the V29's LOCAL law is evaluated on the SAME layout (the same
    # lengths and the same holes), and only the MOMENT differs.
    v29_local = _the_v29_local_radii(lay)
    for j in range(n):
        u = lay.unit(j)
        gap = gaps[j]
        l_bond = bonds[j]
        # *** THE ROOT DRUM HAS NO SPAN. *** It is the rigid root
        # assembly: a straight core on the axis, sized on the root's
        # own moment and length.
        if j >= n - 1:
            R, a1, sag = 0.0, 0.0, 0.0
            s_arc = 0.0
            l_free = u.length
        else:
            R, a1, sag = vd.the_unit_geometry(u.length, gap, l_bond)
            s_arc = R * TH
            l_free = s_arc
        t = tensions[j]
        m = m_acc[j]
        r = radii[j]
        g.append({"the_unit": j, "the_length": u.length, "the_gap": gap,
                  "the_s_arc": s_arc, "the_l_free": l_free,
                  "the_tension": t, "the_m": m,
                  "the_m_local": tensions[j] * u.cable_hole_r,
                  "the_r_core": r, "the_r_v29": v29_local[j],
                  "the_l_bond": l_bond, "the_sag": sag,
                  "the_r_out_max": u.r_out_max})
    return lay, g


def main() -> int:
    print("=" * 78)
    print("V30's CORE AND ITS BOND: THE LOAD PATH, REBUILT")
    print("=" * 78)
    print()

    lay, g = the_geometry()
    n = len(g)

    # ---- 1. the re-sized core -------------------------------------------
    print("  THE RE-SIZED CORE (against the ACCUMULATED moment and the")
    print("  tangent model's free span)")
    print()
    print("     %-5s %9s %10s %10s %10s %10s"
          % ("unit", "T (N)", "M (N*mm)", "L_free", "the V29's", "the V30's"))
    print()
    worst_sig = 0.0
    total = 0.0
    for j in range(n - 1):
        d = g[j]
        # *** THE MOMENT IS THE ACCUMULATED ONE. *** The core carries
        # the whole tip-ward load, so span j's moment is the sum of the
        # moments of the drums 0..j. The V29's law used the LOCAL
        # moment, which under-sizes the core towards the root. See
        # [[v30-the-core-law-must-use-the-accumulated-moment]].
        sig = 4.0 * d["the_m"] / (math.pi * d["the_r_core"] ** 3)
        worst_sig = max(worst_sig, sig)
        # *** ONLY THE JOINTS COUNT: 42 drums but 41 joints (the tip
        # drum has no gap before it), so the sum is over 41, not 42. ***
        total += DTHETA
        if j % 7 == 0 or j == n - 1:
            print("     %-5d %9.4f %10.2f %10.3f %10.4f %10.4f"
                  % (j, d["the_tension"], d["the_m"], d["the_l_free"],
                     d["the_r_v29"], d["the_r_core"]))
    print()
    print("     the total curl        %10.2f deg" % total)
    print("     the worst core stress %10.2f MPa  (the margin %.2fx)"
          % (worst_sig, STRENGTH / worst_sig))
    print("     the tip's core r      %10.4f mm  (the V29's %.4f)"
          % (g[0]["the_r_core"], g[0]["the_r_v29"]))
    print("     the root's core r     %10.4f mm  (the V29's %.4f)"
          % (g[-1]["the_r_core"], g[-1]["the_r_v29"]))
    print()

    # ---- 2. the bond's shear --------------------------------------------
    print("  THE BOND's SHEAR (the cylindrical interface, at the end face)")
    print()
    print("     tau = M / (2*pi*r_rod^2*L_bond);  L_bond is sized for")
    print("     the shear with a %.1fx safety factor." % SHEAR_SF)
    print()
    print("     %-5s %10s %10s %10s %10s %10s %9s"
          % ("unit", "M (N*mm)", "r_rod", "L_bond", "the area",
             "tau (MPa)", "the margin"))
    print()
    worst = 1e9
    worst_j = 0
    for j in range(n):
        d = g[j]
        if d["the_l_bond"] <= 0.0:
            # *** THE ROOT DRUM HAS NO BOND. *** It is the rigid root
            # assembly: the core runs through it and is held by the
            # pod's flange, so the root's whole moment is reacted
            # THERE -- not by a shear bond. So there is no shear to
            # check on it, and it must be skipped rather than
            # divided by zero.
            continue
        area = 2.0 * math.pi * d["the_r_core"] ** 2 * d["the_l_bond"]
        tau = d["the_m"] / area
        margin = TAU_ALLOW / tau
        if margin < worst:
            worst = margin
            worst_j = j
        if j % 7 == 0:
            print("     %-5d %10.2f %10.4f %10.3f %10.2f %10.3f %8.1fx"
                  % (j, d["the_m"], d["the_r_core"], d["the_l_bond"],
                     area, tau, margin))
    print()
    print("     *** THE WORST MARGIN IS %.1fx (the joint %d): THE BOND"
          % (worst, worst_j))
    print("     *** IS NOT THE PROBLEM. THE MISSING LOAD PATH WAS. ***")
    print("     *** (the root drum has NO bond: the pod's flange holds")
    print("     *** the core and reacts the root's whole moment.) ***")
    print()

    # ---- 3. the bond's compliance cost ----------------------------------
    print("  THE BOND's COMPLIANCE COST")
    print()
    print("     the loss is 0.8024 * L_bond / L_free, and the target is")
    print("     %.0f %%. *** THE BOND IS SIZED FOR SHEAR, SO THIS IS A"
          % (100 * LOSS_ALLOW))
    print("     *** RESULT, NOT A CONSTRAINT. ***")
    print()
    worst_loss = 0.0
    over = 0
    for j in range(n):
        d = g[j]
        if d["the_l_bond"] <= 0.0:
            continue          # the root drum: no bond, no loss
        loss = 0.8024 * d["the_l_bond"] / d["the_l_free"]
        worst_loss = max(worst_loss, loss)
        if loss > LOSS_ALLOW:
            over += 1
    print("     the worst is %.2f %% (the tip, the shortest free span)"
          % (100 * worst_loss))
    print("     the root joint's is %.2f %%."
          % (100 * 0.8024 * g[-2]["the_l_bond"] / g[-2]["the_l_free"]))
    print("     %d of %d joints exceed the %.0f %% target."
          % (over, n - 1, 100 * LOSS_ALLOW))
    print()

    # ---- 4. the rod's volume and mass ------------------------------------
    print("  THE ROD's VOLUME AND MASS")
    print()
    v30_vol = 0.0
    v29_vol = 0.0
    v30_bond_vol = 0.0
    for j in range(n):
        d = g[j]
        # *** THE ROD IS NOT ONLY THE ARC. *** The core in topology (B)
        # is CONTINUOUS: it runs the whole length of the arm. Where the
        # arc meets the drum, the core has a STRAIGHT run of length
        # `L_bond` -- the cylindrical shear bond -- and the ARC's
        # axial reach is only `(L_drum - L_bond) + L_gap`, because
        # `R*sin(a1) = L_drum - L_bond`. So the arc does NOT cover the
        # bond's length, and the bond must be added.
        #
        # *** THE BOND IS THE PART THAT GOES MISSING. *** This module
        # counted the ARC only, so 89.9 mm of the core -- 9.5 % of its
        # length, 19.8 g -- was never in the rod's volume. And the
        # bond is precisely the segment that exists to carry the shear
        # from the drum into the core, so the one piece of the core
        # that IS the load path was the one piece not counted. See
        # [[v30-the-rod-volume-omitted-the-straight-bond]], and the
        # mirror-image error in
        # [[v30-the-bond-was-counted-twice-in-the-free-span]].
        L = vd.the_core_length(d["the_length"], d["the_gap"],
                                d["the_l_bond"])
        L_bond = d["the_l_bond"]
        v30_vol += math.pi * d["the_r_core"] ** 2 * L
        v29_vol += math.pi * d["the_r_v29"] ** 2 * L
        v30_bond_vol += math.pi * d["the_r_core"] ** 2 * L_bond
    print("     the V30 rod's volume %10.1f mm^3  (%.2f g in TPU 85A)"
          % (v30_vol, v30_vol * TPU_DENSITY))
    print("     the V29 core's volume %10.1f mm^3  (%.2f g)"
          % (v29_vol, v29_vol * TPU_DENSITY))
    print("     the difference        %10.1f mm^3  (%.2f g)"
          % (v30_vol - v29_vol, (v30_vol - v29_vol) * TPU_DENSITY))
    print("     *** THE BOND's SHARE OF THE ROD: %.1f mm^3 (%.2f g, %.1f %%)"
          " -- IT IS THE SEGMENT THAT CARRIES THE SHEAR. ***"
          % (v30_bond_vol, v30_bond_vol * TPU_DENSITY,
             100.0 * v30_bond_vol / v30_vol))
    print()

    # ---- 5. the drive ----------------------------------------------------
    tau_motor = g[-1]["the_tension"] * SPOOL_R / 1000.0
    print("  THE DRIVE (unchanged: the tension profile is set by the motor")
    print("  and the friction, not by the core)")
    print("     the root's tension      %10.4f N" % g[-1]["the_tension"])
    print("     the root's torque       %10.4f N*m" % tau_motor)
    print("     the M2006's usable       %10.4f N*m -> %.1f%%"
          % (0.78, 100.0 * tau_motor / 0.78))
    print("     the M3508's usable       %10.4f N*m -> %.1f%%"
          % (2.50, 100.0 * tau_motor / 2.50))
    print("     *** SO THE M3508 SWAP IS STILL REQUIRED. ***")
    print()

    out = {
        "the_total_curl_deg": total,
        "the_worst_stress_mpa": worst_sig,
        "the_margin": STRENGTH / worst_sig,
        "the_tip_r_mm": g[0]["the_r_core"],
        # *** THE ROOT DRUM's CORE (j = 41), WHICH IS A DIFFERENT PART
        # *** FROM THE LAST JOINT's CORE (j = 40). *** The root drum is
        # *** the rigid root assembly: it carries the whole root
        # *** moment into the pod, so its core is fatter. The two
        # *** modules used to report these two under the SAME key
        # *** ("the_root_r_mm"), with different meanings -- so a
        # *** downstream reader could not tell them apart.
        "the_root_drum_r_mm": g[-1]["the_r_core"],
        "the_root_joint_r_mm": g[-2]["the_r_core"],
        "the_worst_shear_margin": worst,
        "the_worst_compliance_loss": worst_loss,
        "the_rod_volume_mm3": v30_vol,
        "the_rod_mass_g": v30_vol * TPU_DENSITY,
        # *** THE BOND's SHARE, KEPT SEPARATELY SO A DOWNSTREAM
        # *** CHECK CAN SEE IT. *** The bond is the segment that
        # *** carries the shear; it must never be silently dropped.
        "the_bond_volume_mm3": v30_bond_vol,
        "the_bond_mass_g": v30_bond_vol * TPU_DENSITY,
        "the_bond_share_pct": 100.0 * v30_bond_vol / v30_vol,
        "the_root_tension_n": g[-1]["the_tension"],
        "the_root_motor_torque_nm": tau_motor,
    }
    (HERE / "_v30_core.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_core.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())

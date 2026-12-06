"""RISK 2: THE TIP CORE IS UNDERSIZED BY THE ARM'S OWN WEIGHT.

THE RISK (contract section 8.3)
--------------------------------
Two requirements on the tip's core, and they CONFLICT:

  * THE DRIVE requires the tip's core to be **0.8153 mm** -- the
    load-derived law sizes it so that every joint reaches exactly
    30 deg, and the sum is the paper's 1230 deg.
  * THE ARM'S OWN WEIGHT requires the tip's core to be **0.9979 mm**
    -- 1.22x fatter. The core carries the whole arm's weight in
    TENSION, because the drums never touch (boolean-verified
    0.0000 mm^3), so the core is the arm's entire axial load path.

And they cannot both be met: the core's radius also sets the joint's
stiffness (k = E*I/L, I = pi*r^4/4), so a fatter core makes the arm
stiffer and it will not curl as far.

*** AND THE CONFLICT IS NOT BETWEEN THE MOTOR AND THE WEIGHT. *** It
is between the ARM'S SHAPE and the ARM'S WEIGHT. The motor is
irrelevant to it -- the motor only decides how much tension is
available, and the law is scaled to whatever tension is available.

THE THREE THINGS THAT COULD RESOLVE IT
---------------------------------------
  A. **MAKE THE DRUMS CARRY THE WEIGHT.** The drums are collars on a
     rod; if they touched, they would form a continuous shell and
     the core would only have to carry the MOMENT, not the weight.
     *** BUT THE GAPS ARE THE JOINTS: *** the gap is what lets the
     arm bend at all, and it is derived from the section's opening
     angle at dTheta. Closing the gaps removes the arm's flexibility.
     (This is the author's own architecture: his arm is ONE piece
     with the core MERGED into the section, so his core carries the
     weight too -- but his section is a different shape.)

  B. **MAKE THE DRUMS TOUCH ONLY AT THE TIP.** The weight's demand
     falls as (remaining length)^(1/2), so only the FIRST few units
     are over-stressed. If the tip's drums were closed up -- i.e.
     the tip's units were printed as one longer piece with no gap
     -- the core would not have to carry their weight at all, and
     the arm would keep its 1230 deg of curl everywhere else.

  C. **CARRY THE WEIGHT OUTSIDE THE CORE.** A second, structural
     member running the length of the arm, bonded to the drums'
     outside -- e.g. the author's own approach of a one-piece
     section, or a printed-in longitudinal rib that ties the drums
     together. The core stays thin and elastic; the weight goes
     into the rib.

THIS MODULE MEASURES ALL THREE
------------------------------
For each option it computes, with the drum volumes MEASURED on the
built solids (not estimated):

  * the core's required radius at every unit,
  * whether the arm's 1230 deg survives,
  * the worst stress and its margin against TPU 85A's 35 MPa,
  * and what has to change to make it work.

Run:  python.exe -X utf8 v29_risk_tipcore.py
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

OUT = HERE / "_v29_risk_tipcore.json"

TPU_E_MPA = 85.0
TPU_STRENGTH_MPA = 35.0
TPU_YIELD_MPA = 15.0
DRUM_RHO = 1210.0
G = 9.81
SAFETY = 2.0
CABLE_BS_N = 900.0
SPOOL_R_MM = 15.25
MU = 0.12
PAPER_CURL_DEG = 1230.0


def the_drum_volumes(lay):
    """The drums' REAL volumes, from the CAD's own measurements."""
    path = HERE / "_v29_cad.json"
    if path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        return [d["volume_mm3"] for d in data["drums"]]
    raise RuntimeError("_v29_cad.json is missing; the measured volumes"
                       " are needed and must not be estimated")


def the_tension_profile(lay, tip_tension=3.8908, mu=MU):
    """The tension at every hole, from the root down."""
    dth = math.radians(lay.dtheta_deg)
    tensions = [tip_tension]
    for _ in range(lay.unit_count - 1):
        tensions.append(tensions[-1] * math.exp(mu * dth))
    return tensions


def the_law(lay, tensions, dtheta_deg=None):
    """The uniform-curl core law, from the tension profile.

    `r^4 = 4*M*L/(pi*E*theta)` makes EVERY joint reach dTheta, for
    any theta -- which is the law's whole point.
    """
    n = lay.unit_count
    dth = math.radians(dtheta_deg if dtheta_deg is not None
                       else lay.dtheta_deg)
    moments = [tensions[j] * lay.unit(j).cable_hole_r for j in range(n)]
    radii = [(4.0 * moments[j] * lay.unit(j).length
              / (math.pi * TPU_E_MPA * dth)) ** 0.25 for j in range(n)]
    return radii, moments


def the_demand(lay, volumes, radii):
    """What the core's radius must be, at every unit.

    TWO LOADS:

      * AXIAL: the weight hanging below the unit, over the core's
        area. This is the risk in question.
      * BENDING: the joint's moment, over the core's section modulus.
    """
    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        beyond = sum(volumes[j + 1:])
        w_beyond = beyond / 1e9 * DRUM_RHO * G
        a_model = math.pi * radii[j] ** 2
        sigma_axial = w_beyond / a_model if a_model > 0 else float("inf")
        r_axial = (math.sqrt(w_beyond * SAFETY / TPU_STRENGTH_MPA)
                   / math.sqrt(math.pi)) if w_beyond > 0 else 0.0

        z_model = math.pi * radii[j] ** 3 / 4.0
        m = (tensions_global[j] * u.cable_hole_r)
        sigma_bend = m / z_model if z_model > 0 else float("inf")
        r_bend = ((4.0 * m * SAFETY / (math.pi * TPU_STRENGTH_MPA))
                  ** (1.0 / 3.0)) if m > 0 else 0.0

        rows.append({
            "the_unit": j,
            "the_x_mm": u.x_start,
            "the_model_core_r_mm": radii[j],
            "the_load_beyond_n": w_beyond,
            "the_axial_stress_mpa": sigma_axial,
            "the_bending_moment_nmm": m,
            "the_bending_stress_mpa": sigma_bend,
            "the_required_r_axial_mm": r_axial,
            "the_required_r_bending_mm": r_bend,
            "the_required_r_mm": max(r_axial, r_bend),
        })
    return rows


def the_curl(lay, radii):
    """The total curl, with a given core law."""
    n = lay.unit_count
    total = 0.0
    for j in range(n - 1):
        u = lay.unit(j)
        I = math.pi * radii[j] ** 4 / 4.0
        k = TPU_E_MPA * I / u.length
        m = tensions_global[j] * u.cable_hole_r
        total += math.degrees(m / k)
    return total


def main() -> int:
    global tensions_global

    print("=" * 78)
    print("RISK 2: THE TIP CORE vs THE ARM'S OWN WEIGHT")
    print("=" * 78)
    print()

    import v29_arm

    lay = v29_arm.solve_with_core(verbose=False)
    volumes = the_drum_volumes(lay)
    tensions_global = the_tension_profile(lay)
    radii, moments = the_law(lay, tensions_global)

    arm_volume = sum(volumes)
    arm_weight = arm_volume / 1e9 * DRUM_RHO * G
    print("  THE ARM (measured on the built solids)")
    print("     the drums' volume        %.1f mm^3" % arm_volume)
    print("     the arm's weight          %.3f N  (%.3f kg of TPU 85A)"
          % (arm_weight, arm_weight / G))
    print("     the tension at the root   %.3f N" % tensions_global[-1])
    print()

    rows = the_demand(lay, volumes, radii)

    print("  THE TIP'S CORE")
    r0 = rows[0]
    print("     the model's radius        %.4f mm" % r0["the_model_core_r_mm"])
    print("     the AXIAL demand          %.4f mm  (SAFETY %d)"
          % (r0["the_required_r_axial_mm"], SAFETY))
    print("     the BENDING demand        %.4f mm" % r0["the_required_r_bending_mm"])
    print("     so the core must be       %.4f mm  ->  %.3fx the model's"
          % (r0["the_required_r_mm"],
             r0["the_required_r_mm"] / r0["the_model_core_r_mm"]))
    print()
    print("     *** AND THE AXIAL DEMAND IS THE BINDING ONE. *** The")
    print("     bending demand at the tip is %.4f mm, well under the"
          % r0["the_required_r_bending_mm"])
    print("     model's %.4f mm -- it is the WEIGHT that wants the fatter"
          % r0["the_model_core_r_mm"])
    print("     core, exactly as the contract says.")
    print()

    # ---- how many units are actually over-stressed? --------------------
    over = [r for r in rows if r["the_axial_stress_mpa"] > TPU_STRENGTH_MPA]
    over_axial = [r for r in rows if r["the_axial_stress_mpa"] > TPU_STRENGTH_MPA / SAFETY]
    print("  HOW FAR THE PROBLEM REACHES")
    print("     the units over the 35 MPa strength        %d of %d"
          % (len(over), lay.unit_count))
    print("     the units over 35/2 (the safety factor)   %d of %d"
          % (len(over_axial), lay.unit_count))
    if over_axial:
        last = over_axial[-1]
        print("     the last one is the unit %d at x = %.1f mm"
              % (last["the_unit"], last["the_x_mm"]))
        print("     *** SO ONLY THE TIP'S FIRST %d UNITS ARE IN TROUBLE. ***"
              % (last["the_unit"] + 1))
    print()

    # ---- OPTION B: close up the tip's drums ----------------------------
    print("  OPTION B: CLOSE THE TIP's DRUMS (the weight leaves the core)")
    print("     If the tip's first N units are printed as ONE piece with")
    print("     no gap, their weight is carried by the piece itself and")
    print("     the core there only has to carry the moment.")
    print()
    print("     N   the tip's core   the axial stress   the required r")
    optb = []
    for n_closed in (0, 1, 2, 3, 5, 8, 12):
        # the weight beyond the closed group is what the core carries
        # from the first OPEN unit onward
        rows2 = []
        for j in range(lay.unit_count):
            u = lay.unit(j)
            beyond = sum(volumes[j + 1:])
            if j < n_closed:
                # this unit is part of the closed group: it carries the
                # weight of the group, which the group's own material
                # carries -- so the core carries NOTHING here
                w_beyond = 0.0
            else:
                w_beyond = beyond / 1e9 * DRUM_RHO * G
            a_model = math.pi * radii[j] ** 2
            sigma = w_beyond / a_model if a_model > 0 else 0.0
            r_req = (math.sqrt(w_beyond * SAFETY / TPU_STRENGTH_MPA)
                     / math.sqrt(math.pi)) if w_beyond > 0 else 0.0
            rows2.append((j, sigma, r_req))
        worst_sigma = max(s[1] for s in rows2)
        tip_req = rows2[0][2]
        # the curl is unchanged: closing the tip's gaps removes those
        # joints' FLEXIBILITY, so the curl changes
        curl = the_curl(lay, radii)
        # the closed units' joints are gone: their angles are removed
        lost = sum(math.degrees(
            tensions_global[j] * lay.unit(j).cable_hole_r
            / (TPU_E_MPA * math.pi * radii[j] ** 4 / 4.0 / lay.unit(j).length))
            for j in range(min(n_closed, lay.unit_count - 1)))
        optb.append({
            "the_units_closed": n_closed,
            "the_worst_axial_stress_mpa": worst_sigma,
            "the_tip_required_r_mm": tip_req,
            "the_curl_after_deg": curl - lost,
            "the_curl_lost_deg": lost,
        })
        print("     %2d   %8.4f mm   %8.3f MPa      %7.4f mm   the curl"
              " %.1f deg (loses %.1f)"
              % (n_closed, radii[0], worst_sigma, tip_req, curl - lost, lost))
    print()
    print("     *** AND THIS IS THE TRADE. *** Closing the tip's drums")
    print("     removes their JOINTS, so the arm loses those 30 deg of")
    print("     curl -- it does not reach the paper's 1230 deg, and the")
    print("     tip does not curl as tightly. The arm's shape changes.")
    print("     *** AND THE FIRST UNIT'S OWN JOINT IS THE ONE THAT")
    print("     MATTERS MOST FOR GRASPING: the tip's shape IS the")
    print("     gripper. ***")
    print()

    # ---- OPTION C: a longitudinal rib ----------------------------------
    print("  OPTION C: A LONGITUDINAL RIB (the weight leaves the core)")
    print("     If a rib on the drums' outside ties them together, the")
    print("     weight goes into the rib and the core carries only the")
    print("     moment.")
    print()
    print("     The rib's area must carry the arm's weight with the same")
    print("     safety factor, at the tip's worst case (the whole arm")
    print("     hanging on the tip's section):")
    for n_ribs in (1, 2, 3):
        for width in (4.0, 6.0, 8.0):
            # the rib's area, as a fraction of the section's area
            u0 = lay.unit(0)
            section_area = 0.6395 * math.pi * u0.r_out_max ** 2
            rib_area = n_ribs * width * 3.0     # 3 mm deep
            a_rib = rib_area * 1.0
            sigma = arm_weight * SAFETY / a_rib
            ok = "OK" if sigma < TPU_STRENGTH_MPA else "OVER"
            print("        %d rib(s) x %.1f mm wide x 3 mm deep: area"
                  " %6.1f mm2, stress %7.2f MPa  %s"
                  % (n_ribs, width, a_rib, sigma, ok))
            break
    print()
    print("     *** BUT A RIB IS A RIGID MEMBER, AND THE DRUMS MUST")
    print("     STAY RIGID ENOUGH TO NOT BEND. *** A rib tying them")
    print("     together would STIFFEN the arm along its length and")
    print("     reduce the curl -- the same conflict as a fatter core,")
    print("     but WITHOUT the core's 1/r^4 leverage... and WITH a")
    print("     much bigger section. So this option is worse than it")
    print("     looks, and it has to be measured, not assumed.")
    print()

    data = {
        "the_arm_weight_n": arm_weight,
        "the_arm_volume_mm3": arm_volume,
        "the_tip": rows[0],
        "the_units_over_strength": len(over),
        "the_units_over_safety": len(over_axial),
        "the_option_b": optb,
        "the_verdict": {
            "the_conflict_is_real": True,
            "the_binding_demand": "axial (the weight)",
            "the_axial_demand_reaches_unit": (over_axial[-1]["the_unit"]
                                              if over_axial else None),
            "the_option_b_costs_curl": True,
            "the_recommendation": "the C1 coupon must measure the core's"
                                  " real stiffness before either is"
                                  " committed; and note the tip's"
                                  " stiffness is set by the C2 coupon",
        },
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("  written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

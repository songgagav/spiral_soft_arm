"""M-01: THE BALLAST, recomputed with the V29 arm.

The M-01 agent's own note: "The arm volume dominates the buoyancy
budget. The 2.6585 L / 3.19 kg V27 solid cone used here must be
replaced by the V29 drum-and-axis volume and mass before the ballast
cartridge count is frozen."

This script does that replacement, using the V29 geometry:

  * the arm's material volume, from the CAD (`_v29_cad.json`);
  * the arm's displaced volume: the real envelope, which is NOT a
    cone - it is the union of the drums' hexagonal sections along the
    arm, so the displaced volume is computed from the measured section
    profile and the unit lengths;
  * the machine's dry weight, from the V27 assembly;
  * the machine's own buoyancy.

Then the ballast is sized: the number of 10-pod magazines, and the
trim resolution.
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

from v29_arm import solve

OUT = HERE / "_v29_ballast.json"

TPU_DENSITY = 1.21e-3      # g/mm^3
WATER_DENSITY = 1.0e-3     # g/mm^3
SEAWATER_DENSITY = 1.025e-3
RHO_SEA_KG_PER_L = 1.025    # seawater, kg per litre
RHO_FRESH_KG_PER_L = 1.000  # freshwater, kg per litre
STEEL_KG_PER_L = 7.850      # 316L steel

# The machine's own numbers, from the M-01 model's measured budget
# (M01_M04工程修复.json), with the ARM REMOVED so that the V29 arm can
# be substituted without double counting.
#
#   the dry mass, without the arm:  8.4857 - 3.1902 = 5.2955 kg
#
# NOTE: the M-01 model's own budget EXCLUDED the ten cartridges (both
# their 0.85 kg of mass and their 1.99 L of envelope). This model
# includes both, so it is 0.85 kg heavier than the M-01 model's
# case-A figure by construction. The REGRESSION check is therefore:
#   "with the old arm and the cartridges excluded, this model must
#    reproduce the M-01 model's +1.9782 kg (case A) and +1.4437 kg
#    (case B) exactly."
#   the displaced volume, without the arm:
#     case A (the electronics bay FLOODED, the as-built CAD):
#         6.3488 - 2.6585 = 3.6903 L
#     case B (the electronics bay SEALED and dry):
#         6.8703 - 2.6585 = 4.2118 L
MACHINE_DRY_G = 5295.5
MACHINE_DISPLACED_L_CASE_A = 3.6903   # the bay flooded (as built)
MACHINE_DISPLACED_L_CASE_B = 4.2118   # the bay sealed and dry
# The cartridges' own floodable volume, from the M-01 model.
#
# The M-01 model's displaced volume EXCLUDES the cartridges: they sit
# in the annulus that is already flooded, so their envelope is not
# additional displacement. Their PETG is, because the cartridge walls
# displace the water inside them.
POD_PRINTED_L = 10 * 0.05048052       # 10 cartridges x 50.48 cm^3 of PETG


def main() -> int:
    lay = solve(verbose=False)
    cad = json.loads((HERE / "_v29_cad.json").read_text(encoding="utf-8"))

    print("=" * 78)
    print("M-01: THE BALLAST, with the V29 arm")
    print("=" * 78)
    print()

    # ---- the arm's material --------------------------------------------
    if "material_volume_mm3" in cad:
        v_mat = cad["material_volume_mm3"]
        m_arm = cad["mass_g"]
        src = "the CAD"
    else:
        # estimate from the layout: the drum's section area x the length
        v_mat = 0.0
        for u in lay.units:
            v_mat += math.pi * (u.r_out_max ** 2 - u.r_bore ** 2) * u.length
        m_arm = v_mat * TPU_DENSITY
        src = "the layout (a circular approximation)"
    print("  THE ARM")
    print("     the material's volume: %.1f mm^3 = %.3f L   (%s)"
          % (v_mat, v_mat / 1e6, src))
    print("     the mass in TPU 95A: %.0f g" % m_arm)

    # ---- the arm's DISPLACED volume -----------------------------------
    # The envelope is the union of the units' hexagonal sections. The
    # measured section profile is normalised by r_max, so the section's
    # area factor is the mean of (r/r_max)^2 over the full circle,
    # weighted by the radius.
    prof = lay.section_profile()
    area_factor = sum(rr ** 2 for _th, rr in prof) / len(prof)
    # the mean over the circle of r^2 is  area_factor * r_max^2, so the
    # area = pi * area_factor * r_max^2
    v_disp = 0.0
    for u in lay.units:
        v_disp += math.pi * area_factor * u.r_out_max ** 2 * u.length
    # the core is inside the drums' envelope already
    print("     the section's area factor: %.4f (the circle would be 1.0)"
          % area_factor)
    print("     the DISPLACED volume: %.1f mm^3 = %.3f L"
          % (v_disp, v_disp / 1e6))
    buoy_arm = v_disp * WATER_DENSITY
    print("     the arm's own buoyancy: %.0f g" % buoy_arm)
    print("     -> the arm's net weight in water: %.0f g"
          % (m_arm - buoy_arm))
    print()

    # ---- the whole machine, in BOTH buoyancy cases -----------------------
    # The M-01 model found that the direction of the ballast depends on
    # whether the electronics bay is sealed:
    #   case A: the bay is FLOODED (the as-built CAD) - the machine sinks
    #   case B: the bay is SEALED and dry - the machine floats
    # So both cases are computed, and the cartridges must serve both.
    POD_CAP = 1.164          # kg of shot per magazine
    POD_TARE = 0.085         # kg, the magazine's own weight (PETG)
    POD_TARE_G = POD_TARE * 1000.0
    TRIM = 0.217             # kg, the trim resolution (the M-01 model)
    N_PODS = 10
    # As built, the bay is NOT sealed: the boolean flood fill on
    # 2026-11-21 found seven leaks, and the sea reaches the bay and
    # the motor chamber. Case B only becomes the as-built state once
    # the seven-closure sealing kit is fitted and pressure-tested
    # (physics_review/_v29_kit_final.py). Until then, case A is the
    # state of the machine as it exists.
    print("  THE WHOLE MACHINE, in both cases")
    print("     (as built the bay is NOT sealed — the flood fill found")
    print("      seven leaks — so case A is the real state; case B is")
    print("      the state after the sealing kit is fitted and tested)")
    print("     the machine's dry weight (without the arm): %.0f g"
          % MACHINE_DRY_G)
    print("     the arm's mass: %.0f g" % m_arm)
    dry = MACHINE_DRY_G + m_arm + N_PODS * POD_TARE_G
    print("     the total dry weight (with the empty cartridges): %.0f g"
          % dry)

    results = {}
    for case, m_disp_l, label in (
        ("A", MACHINE_DISPLACED_L_CASE_A,
         "the electronics bay FLOODED (the as-built CAD)"),
        ("B", MACHINE_DISPLACED_L_CASE_B,
         "the electronics bay SEALED and dry"),
    ):
        # the displaced volume: the machine + the arm + the cartridges'
        # own flooded envelope (the cartridges are flooded on purpose)
        # the arm replaces the old one; the cartridges' PETG displaces
        # the water inside the flooded cartridges
        disp_l = (m_disp_l + v_disp / 1e6 + POD_PRINTED_L)
        buoy = disp_l * RHO_SEA_KG_PER_L * 1000.0   # g
        net = dry - buoy
        results[case] = {"displaced_l": disp_l, "buoyancy_g": buoy,
                         "net_g": net, "label": label}
        print()
        print("     CASE %s: %s" % (case, label))
        print("        the total displaced volume: %.3f L" % disp_l)
        print("        the total buoyancy: %.0f g" % buoy)
        if net > 0:
            print("        -> it SINKS by %.0f g -> the ballast must ADD"
                  " %.3f kg of shot" % (net, net / 1000.0))
        else:
            print("        -> it FLOATS with %.0f g to spare -> the ballast"
                  " must REMOVE that much" % (-net))
            print("        -> the cartridges can carry ENOUGH shot to sink"
                  " it again (%.3f kg of capacity)"
                  % (N_PODS * POD_CAP))
    print()

    # ---- the ballast ---------------------------------------------------
    print("  THE BALLAST")
    print("     the design: %d flooded cartridges in the base ring's cavity,"
          % N_PODS)
    print("     each %0.3f kg of shot + %0.3f kg of PETG tare"
          % (POD_CAP, POD_TARE))
    cap = N_PODS * POD_CAP
    cap_total = N_PODS * (POD_CAP + POD_TARE)
    print("     the shot's capacity: %.3f kg" % cap)
    print("     the trim resolution: %.3f kg (the M-01 model, a 50 g scale)"
          % TRIM)

    # a flooded cartridge's net downforce per kg of shot: the shot's
    # mass minus the water it displaces
    # a flooded cartridge: adding 1 kg of shot to a water-filled cavity
    # replaces 1/STEEL litres of water, so the net added mass is
    # 1 - rho_water/STEEL
    net_per_kg = 1.0 - RHO_SEA_KG_PER_L / STEEL_KG_PER_L
    print("     a flooded cartridge's net downforce per kg of shot: %.4f kg"
          % net_per_kg)

    ok = True
    for case in ("A", "B"):
        r = results[case]
        need = r["net_g"] / 1000.0
        if need > 0:
            shot = need / net_per_kg
            fits = shot <= cap
            print("     CASE %s: it needs %.3f kg of shot (%.3f kg of"
                  " downforce) -> %s"
                  % (case, shot, need, "FITS" if fits else "DOES NOT FIT"))
        else:
            # it floats: the shot must be at LEAST this much to sink it
            shot = (-need) / net_per_kg
            fits = shot <= cap
            print("     CASE %s: it floats by %.3f kg; %.3f kg of shot would"
                  " sink it -> the cartridges must carry AT LEAST that,"
                  " and the trim range %s"
                  % (case, -need, shot, "COVERS IT" if fits
                     else "DOES NOT COVER IT"))
        ok = ok and fits
    print("     -> the cartridge range serves BOTH cases: %s"
          % ("YES" if ok else "NO"))
    print()

    # ---- the sensitivity ------------------------------------------------
    print("  THE SENSITIVITY")
    arm_tol = 0.1 * m_arm
    dens_tol = 0.02 * v_mat / 1e6 * 1000.0
    print("     a change in the arm's material of +/- 10 %% is %+.0f g"
          % arm_tol)
    print("     a change in TPU's density of +/- 0.02 g/cm3 is %+.0f g"
          % dens_tol)
    total_tol = arm_tol + dens_tol
    print("     -> the ballast must be adjustable over at least %.0f g"
          % total_tol)
    print("     the trim resolution %.3f kg is %+.0f %% of that range"
          % (TRIM, 100.0 * TRIM * 1000.0 / total_tol))
    print("     -> the trim resolution is TOO COARSE: the arm's own"
          " uncertainty dominates.")
    print("     -> RECOMMENDATION: keep the cartridges as the COARSE"
          " range (0.25 kg batches)")
    print("        and add a FINE trim: a sealed 0.05 kg lead-shot bag"
          " in the bay,")
    print("        or weigh the shot out of one cartridge on a bench"
          " scale.")
    print("     NOTE the DIRECTION: in case A the machine sinks and the"
          " cartridges add weight;")
    print("     in case B it floats and the cartridges must be able to"
          " sink it again.")
    print("     So the SAME cartridge set is the right hardware for both;"
          " what changes is")
    print("     how much shot is in them, which is set on the bench"
          " between dives.")
    print()

    data = {
        "arm_material_volume_mm3": v_mat, "arm_mass_g": m_arm,
        "arm_displaced_volume_mm3": v_disp, "arm_buoyancy_g": buoy_arm,
        "section_area_factor": area_factor,
        "machine_dry_g_without_arm_g": MACHINE_DRY_G,
        "total_dry_g": dry,
        "case_A_flooded_bay": results["A"],
        "case_B_sealed_bay": results["B"],
        "the_as_built_case": "A (the bay is not sealed as built; seven leaks were measured on 2026-11-21. Case B is the state after the seven-closure sealing kit is fitted and pressure-tested)",
        "the_pod_printed_litre": POD_PRINTED_L,
        "the_pod_printed_litre_each": 0.05048052,
        "pod_capacity_kg": POD_CAP, "pod_tare_kg": POD_TARE,
        "pods": N_PODS, "total_capacity_kg": cap_total,
        "net_downforce_per_kg_of_shot": net_per_kg,
        "trim_resolution_kg": TRIM,
        "adjustment_range_needed_g": total_tol,
        "serves_both_cases": bool(ok),
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

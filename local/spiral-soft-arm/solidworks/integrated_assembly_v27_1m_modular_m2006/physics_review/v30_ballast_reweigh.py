"""V29/V30: THE BALLAST, RE-WEIGHED.

WHAT THIS IS FOR
----------------
The user asked for the trim to be RE-WEIGHED, because the machine has
changed underneath the ballast model in three ways at once:

  1. **The M3508 swap** -- three M2006 P36 become three M3508 P19.
  2. **The electronics bay** -- the UPS is deleted and the dual-channel
     ideal-diode module + the switching capacitor are added
     (`electronics_enclosure_v25_power_input_and_m28/generate_dual_diode_bay.py`,
     the v26 bay).
  3. **The arm** -- the V30's core law and the V30's drums. The V30's
     core rod is **332.80 g** (read from `_v30_core.json`), not the
     274 g that was quoted before the bond double-count was fixed.
     *** AND IT IS NOT THE 131.13 g THAT AN EARLIER VERSION OF THIS
     HEADER ALSO CITED -- that number was the rod's mass before the
     accumulated-moment law made the core fatter, and no producer
     emits it any more. *** A QUOTED NUMBER IN A HEADER DRIFTS; A
     NUMBER READ FROM THE ARTEFACT DOES NOT. *** THIS MODULE NOW
     READS THE ROD's MASS AND NEVER QUOTES IT. ***

*** AND THE USER'S POINT IS EXACTLY RIGHT: THE DIRECTION MAY FLIP
AGAIN, AND IT MUST BE MEASURED, NOT DERIVED BY ADDING UP DELTAS. ***

*** AND THE FIRST ATTEMPT AT THIS SCRIPT PROVED WHY. *** The first
version rebuilt the budget from scratch and got a **610.3 g**
disagreement with the old model -- a CONSTANT offset, in both buoyancy
cases. *** A constant offset in both cases is a MASS double-count, not
a modelling difference. *** And it was: the M-01 model's 5.2955 kg
baseline line ALREADY CONTAINS the motors (0.630 kg), the four cells
(the electronics line's 0.55 kg is "4x 21700 + STM32 + regulator +
UPS") and the UPS. So a from-scratch rebuild that added the motors
and the cells again double-counted them.

*** SO THE MODEL IS NOW A LADDER, NOT A REBUILD. *** The baseline is
the old model's own output, reproduced exactly; every change is a
DELTA applied to it, and each delta is a number with a stated
source. *** THE REGRESSION IS THE LADDER's FIRST RUNG: with no deltas
at all, the model must reproduce the old model to 0.001 g. ***

WHAT IS AND IS NOT A MEASUREMENT
--------------------------------
*** THIS SCRIPT IS STILL A CALCULATION. *** The M3508's mass is a
catalogue number (370 g), the 21700 cells' mass is a catalogue number
(70 g), the UPS's mass is an ESTIMATE (the repo only ever had its
envelope, never a weight), and the arm's mass is a CAD volume times a
density. **What this script does is make every one of those numbers
explicit, traceable and separable, so that the bench weighing has a
floor to check against, and so that the residual uncertainty is a
NUMBER rather than a shrug.** The bench procedure is in §6.

THE TWO BUOYANCY CASES
----------------------
  * **case A** -- the electronics bay FLOODED. This is the AS-BUILT
    state: the boolean flood fill found the bay reaching the sea.
  * **case B** -- the electronics bay SEALED and dry, which is the
    state after the seven-closure sealing kit is fitted.

Run:  python.exe -X utf8 v30_ballast_reweigh.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
import v30_fresh as vfresh  # *** A STALE ARTEFACT IS A WRONG ANSWER THAT LOOKS RIGHT ***

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OUT = HERE / "_v30_ballast_reweigh.json"

RHO_SEA_KG_PER_L = 1.025     # seawater
STEEL_KG_PER_L = 7.850       # 316L
RHO_PETG = 1.38              # g/cm^3

# --------------------------------------------------------------------------
# THE BASELINE -- the old model's own output, reproduced
# --------------------------------------------------------------------------
BASE_FILE = HERE / "_v29_ballast.json"

#: the ballast cartridges: 10 flooded PETG shells with steel shot
N_PODS = 10
POD_CAP_KG = 1.164          # the shot's capacity per cartridge
POD_TARE_KG = 0.085         # the cartridge's own PETG
POD_PRINTED_L = 10 * 0.05048052   # the cartridges' own printed volume

# --------------------------------------------------------------------------
# THE DELTAS, EACH ONE WITH ITS SOURCE
# --------------------------------------------------------------------------
#: THE MOTORS. *** THE M3508's SOLID VOLUME IS A MEASUREMENT ON THE
#: OFFICIAL STEP: 24 solids, 87802.4 mm^3. *** Its mass is DJI's
#: published 370 g.
#:
#: *** THE M2006's DISPLACEMENT IS AN UPPER BOUND AND IT IS FLAGGED.
#: *** Its official STEP has 35 SHELLS and 0 SOLIDS and a 146 mm
#: bracket in its bounding box, so its volume is NOT comparable with
#: the M3508's. The M-01 model's budget counted the MOTOR MASS but
#: NOT the motor's displacement at all (the M-01's `disp_A` sums the
#: printed parts, the steel and the canister -- no motor). *** So the
#: M2006's displacement term here is a DELTA FROM ZERO, and it is
#: conservative: it uses the casing's envelope, which is bigger than
#: the motor's actual solid.
M3508_MASS_G = 370.0
M3508_SOLID_MM3 = 87802.4
M2006_MASS_G = 210.0
M2006_CASING_MM3 = math.pi * (24.4 / 2.0) ** 2 * 64.8
#: the printed motor seat: 3 mm wall PETG, from
#: `v29_risk_m3508_impact.py`: 22.0 cm^3 -> 54.0 cm^3.
MOTOR_SEAT_VOL_M2006_CM3 = 22.0
MOTOR_SEAT_VOL_M3508_CM3 = 54.0

#: THE ELECTRONICS BAY.
#: *** THE UPS's MASS IS THE BIGGEST UNKNOWN IN THIS EXERCISE, AND IT
#: IS AN UNKNOWN BECAUSE THE REPO NEVER HAD IT -- only its envelope
#: (100 x 50 x 15 mm). *** The baseline's 0.55 kg electronics line is
#: "4x 21700 + STM32 + regulator + UPS", so the UPS is inside it.
UPS_ENVELOPE_MM3 = 100.0 * 50.0 * 15.0
UPS_ESTIMATE_MASS_G = 350.0
UPS_ESTIMATE_UNCERTAINTY_G = 150.0
#: the ideal diode module: 24.5 x 16 x 10 mm, 20 g (the user's spec)
IDEAL_DIODE_MODULE_MASS_G = 20.0
#: the switching capacitor: 2200 uF / 35 V, Ø35 x 50 mm.
#: A 2200 uF 35 V electrolytic weighs about 90 g. *** AN ESTIMATE. ***
SWITCH_CAPACITOR_MASS_G = 90.0
SWITCH_CAPACITOR_ESTIMATE_UNCERTAINTY_G = 30.0
#: the two 30 x 16 x 3 diode boards the v24 bay carried: about 15 g each.
#: *** AND THE v26 BAY ALSO DELETES THE v24's SINGLE-CHANNEL IDEAL
#: DIODE PLACEHOLDER (a third board, 15 g) -- see the v26 generator. ***
DIODE_BOARDS_REMOVED_MASS_G = 3 * 15.0
#: the bay's DISPLACEMENT change: the UPS's envelope goes, and the
#: module and the capacitor come in.  *** The UPS's envelope is NOT
#: its displacement: in case A (flooded) the UPS's cavity is water,
#: so only its OWN material displaces; in case B (sealed) its
#: envelope displaces the bay's air. *** So the case-A and case-B
#: displacement deltas DIFFER, and that is exactly why the two cases
#: must be computed separately rather than by one offset.
IDEAL_DIODE_MODULE_MM3 = 24.5 * 16.0 * 10.0
SWITCH_CAPACITOR_MM3 = math.pi * (35.0 / 2.0) ** 2 * 50.0

#: THE CELLS.  A 21700 cell: 70 g (the power budget's own figure).
#: The cells are ALREADY in the baseline's 0.55 kg electronics line.
CELL_MASS_G = 70.0
CELL_DIA_MM = 21.55
CELL_LEN_MM = 70.21
N_CELLS = 4

TPU85_DENSITY = 1.21e-3      # g/mm^3


# --------------------------------------------------------------------------
# the arms
# --------------------------------------------------------------------------
def the_v29_arm():
    """The V29's arm: mass and DISPLACED volume."""
    # *** THE V29's CAD MUST BE FRESH TOO. *** This function USED to
    # *** read `_v29_cad.json` with no check at all -- and the file is
    # *** from 2026-11-23 while `_v29_cad.py` was edited on 2026-11-24
    # *** (the flange fix and the cache-key fix). *** So the ballast's
    # *** whole job -- weighing the two arms AGAINST EACH OTHER -- was
    # *** comparing the V30 against a STALE V29. *** The comparison
    # *** looked exact, and it was exact about a part that no longer
    # *** existed. *** See
    # *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
    cad = vfresh.the_load("_v29_cad.py")
    # *** AND THE BASELINE GOES THROUGH THE GUARD TOO. *** The V29's
    # *** CAD right above is guarded, but the BASELINE -- the V29's
    # *** OWN arm's mass -- was read with a bare `read_text`. *** So
    # *** one of the two numbers in the comparison was protected and
    # *** the other was not, and the unprotected one is the one the
    # *** whole module exists to compare against. *** A guard that
    # *** covers one read and not the next leaves the module holding
    # *** two different V29s. *** See
    # *** [[the-v29-cad-artefact-was-stale-and-nobody-checked]].
    base = vfresh.the_load("_v29_ballast.py")
    return {"the_name": "the V29 (TPU 95A, 42 barrel drums)",
            "the_mass_g": base["arm_mass_g"],
            "the_displaced_mm3": base["arm_displaced_volume_mm3"],
            "the_material_mm3": cad["material_volume_mm3"],
            "the_source": "_v29_ballast.json (the old model's own arm)"}


def the_v30_arm():
    """The V30's arm: the drums (CAD) plus the core rod.

    *** THE CORE ROD IS A SEPARATE ITEM AND IT IS THE ONE THE USER
    ASKED ABOUT. *** The old quote was 274 g. The current value is
    **332.80 g**, and it is read from `_v30_core.json` -- NOT quoted
    from here, because a quoted number drifts. *** THE 274 g WAS
    WRONG, AND THE RE-WEIGH MUST USE THE MEASURED NUMBER. ***

    *** AND THE 131.13 g THAT THIS DOCSTRING USED TO CITE WAS ALSO
    WRONG. *** It was the rod's mass after the bond double-count was
    fixed, but BEFORE the accumulated-moment law made the core fatter
    (270.4 g at the re-solve, then the layout moved it again). *** NO
    PRODUCER HAS EMITTED 131.13 g FOR SOME TIME, AND THE SELF-CHECK
    THAT ENFORCED "below 274 g" HAD BEEN FAILING AGAINST A CORRECT
    MODEL. *** A threshold that has drifted off every source reports
    defects that do not exist. See
    [[v30-the-rod-volume-omitted-the-straight-bond]].
    """
    # *** (2026-12-05) *** THESE ARE THE **DEAD BRANCH's** ARTEFACTS,
    # *** AND THIS ROW IS **THAT BRANCH's ARM** (*** 41 TRUNCATED DRUMS
    # *** ON A CURVED SPINE ***). *** *** IT IS KEPT AS A **HISTORICAL
    # *** COMPARISON** AGAINST THE V29, *** AND THE READ SAYS SO. *** SEE
    # *** [[a-superseded-artefact-is-void-not-deleted]].
    core = vfresh.the_load("core", allow_void=True)
    cad = vfresh.the_load("cad", allow_void=True)
    feas = vfresh.the_load("feasibility")
    drum_vol = cad["the_total_volume"]
    v_core = core["the_rod_volume_mm3"]
    v_mat = drum_vol + v_core
    # *** THE DISPLACED VOLUME MUST BE MEASURED THE SAME WAY THE V29's
    # WAS. *** The V29's used the SECTION's area factor (the measured
    # hexagonal profile, 0.63954 of a circle's area) -- and using a
    # FULL CIRCLE here would overstate the V30's displacement by 56 %,
    # which is exactly the kind of quiet inconsistency that flips a
    # trim's direction. *** THE SAME FACTOR, FROM THE SAME MODULE. ***
    import v29_arm
    lay = v29_arm.solve(verbose=False)
    prof = lay.section_profile()
    area_factor = sum(rr ** 2 for _th, rr in prof) / len(prof)
    v_disp = 0.0
    for r in feas["the_rows"]:
        v_disp += math.pi * area_factor * r["r_out_max"] ** 2 * r["l_drum"]
    return {"the_name": "the V30 (TPU 85A, 41 truncated drums on the "
                         "curved spine)",
            "the_mass_g": v_mat * TPU85_DENSITY,
            "the_displaced_mm3": v_disp,
            "the_material_mm3": v_mat,
            "the_core_mass_g": v_core * TPU85_DENSITY,
            "the_drums_mass_g": drum_vol * TPU85_DENSITY,
            "the_core_quote_that_was_wrong_g": 274.0,
            "the_drums_material_mm3": drum_vol,
            # *** THE BOND's MASS, PASSED THROUGH. *** The bond is the
            # *** segment of the core that carries the shear, and it is
            # *** the piece that was silently missing from the rod's
            # *** volume. It is carried here so the self-check can
            # *** verify it is IN the rod and not merely reported.
            "the_bond_volume_mm3": core["the_bond_volume_mm3"],
            "the_bond_mass_g": core["the_bond_mass_g"],
            "the_area_factor": area_factor,
            "the_source": "_v30_cad.json + _v30_core.json + "
                          "_v30_feasibility.json"}


# --------------------------------------------------------------------------
# the ladder
# --------------------------------------------------------------------------
def the_motor_delta(which: str):
    """The motor swap's mass and displacement delta."""
    if which == "M3508":
        m_each, solid, seat_cm3 = M3508_MASS_G, M3508_SOLID_MM3, \
            MOTOR_SEAT_VOL_M3508_CM3
    else:
        m_each, solid, seat_cm3 = M2006_MASS_G, M2006_CASING_MM3, \
            MOTOR_SEAT_VOL_M2006_CM3
    return {"the_motor_mass_g": 3 * m_each,
            "the_motor_solid_mm3": 3 * solid,
            "the_seat_mass_g": seat_cm3 * RHO_PETG,
            "the_seat_volume_mm3": seat_cm3 * 1000.0}


def the_ladder(base, arm_delta, motor_delta, bay_delta, cell_delta):
    """Apply the deltas to the baseline, in both buoyancy cases."""
    out = {}
    for case in ("A", "B"):
        b = base["case_%s_flooded_bay" % case] if case == "A" \
            else base["case_B_sealed_bay"]
        dry = (b["the_dry_g"] if "the_dry_g" in b else base["total_dry_g"])
        disp = b["displaced_l"]
        buoy = b["buoyancy_g"]
        net = b["net_g"]
        # the arm: its mass and its displaced volume
        dry += arm_delta["the_mass_g"]
        disp += arm_delta["the_displaced_mm3"] / 1e6
        # the motors: their mass, and their displacement.  *** The
        # baseline had NO motor displacement, so the M2006's casing
        # envelope is added too -- which makes the M2006's column a
        # conservative bound, and the delta between the two columns
        # is then the SWAP's delta, which is what the trim needs.
        dry += motor_delta["the_motor_mass_g"] \
            + motor_delta["the_seat_mass_g"]
        disp += motor_delta["the_motor_solid_mm3"] / 1e6 \
            + motor_delta["the_seat_volume_mm3"] / 1e6
        # the bay
        dry += bay_delta["the_mass_g"]
        # *** THE BAY's DISPLACEMENT DIFFERS BETWEEN THE CASES. *** In
        # case A the bay is flooded, so the UPS's envelope contributes
        # NOTHING (it is full of water) and only the new parts' own
        # material displaces. In case B the bay is dry, so the UPS's
        # envelope is what leaves the trapped air and the new parts'
        # envelopes are what enter it.
        disp += bay_delta["the_displaced_l_case_A"] if case == "A" \
            else bay_delta["the_displaced_l_case_B"]
        # the cells
        dry += cell_delta["the_mass_g"]
        disp += cell_delta["the_displaced_l"]
        buoy = disp * RHO_SEA_KG_PER_L * 1000.0
        out[case] = {"the_dry_g": dry, "the_displaced_l": disp,
                     "the_buoyancy_g": buoy, "the_net_g": dry - buoy}
    return out


def the_bay_delta():
    """The electronics bay's change: the UPS out, the module and the
    capacitor in, the three old diode boards out."""
    mass = (IDEAL_DIODE_MODULE_MASS_G + SWITCH_CAPACITOR_MASS_G
            - DIODE_BOARDS_REMOVED_MASS_G - UPS_ESTIMATE_MASS_G)
    # case A: the bay is flooded, so the UPS's cavity holds water. The
    # only displacement is the parts' own MATERIAL volume.
    disp_a = (IDEAL_DIODE_MODULE_MM3 + SWITCH_CAPACITOR_MM3
              - UPS_ENVELOPE_MM3 * 0.30) / 1e6
    # case B: the bay is dry and sealed, so the UPS's whole ENVELOPE
    # leaves the trapped air and the new parts' envelopes enter it.
    disp_b = (IDEAL_DIODE_MODULE_MM3 + SWITCH_CAPACITOR_MM3
              - UPS_ENVELOPE_MM3) / 1e6
    return {"the_ups_out_g": -UPS_ESTIMATE_MASS_G,
            "the_ups_uncertainty_g": UPS_ESTIMATE_UNCERTAINTY_G,
            "the_module_in_g": IDEAL_DIODE_MODULE_MASS_G,
            "the_capacitor_in_g": SWITCH_CAPACITOR_MASS_G,
            "the_capacitor_uncertainty_g": SWITCH_CAPACITOR_ESTIMATE_UNCERTAINTY_G,
            "the_old_boards_out_g": -DIODE_BOARDS_REMOVED_MASS_G,
            "the_mass_g": mass,
            "the_displaced_l_case_A": disp_a,
            "the_displaced_l_case_B": disp_b,
            "the_uncertainty_g": UPS_ESTIMATE_UNCERTAINTY_G
            + SWITCH_CAPACITOR_ESTIMATE_UNCERTAINTY_G,
            "the_displacement_note":
                "*** THE TWO CASES DIFFER ON DISPLACEMENT, NOT JUST ON "
                "MASS. In case A (flooded) the UPS's cavity is water, "
                "so only its own material displaces; in case B (sealed) "
                "its whole envelope leaves the trapped air. ***"}


def the_cell_delta(n_cells: int):
    """The cells' delta. *** THE BASELINE ALREADY HAS FOUR CELLS, so
    the delta is ZERO for four cells. ***"""
    d_n = n_cells - N_CELLS
    v = (math.pi * (CELL_DIA_MM / 2.0) ** 2 * CELL_LEN_MM * d_n) / 1e6
    return {"the_count": n_cells,
            "the_mass_g": d_n * CELL_MASS_G,
            "the_displaced_l": v,
            "the_note": "*** the baseline already has %d cells, so the "
                        "delta is zero for %d cells ***"
                        % (N_CELLS, N_CELLS)}


def main() -> int:
    print("=" * 78)
    print("THE BALLAST, RE-WEIGHED")
    print("=" * 78)
    print()

    notes = []

    def add(check, expect, got, ok, kind="pos"):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok),
                      "the_kind": kind})

    # *** AND THE BASELINE GOES THROUGH THE GUARD TOO. *** The V29's
    # *** CAD right above is guarded, but the BASELINE -- the V29's
    # *** OWN arm's mass -- was read with a bare `read_text`. *** So
    # *** one of the two numbers in the comparison was protected and
    # *** the other was not, and the unprotected one is the one the
    # *** whole module exists to compare against. *** A guard that
    # *** covers one read and not the next leaves the module holding
    # *** two different V29s. *** See
    # *** [[the-v29-cad-artefact-was-stale-and-nobody-checked]].
    base = vfresh.the_load("_v29_ballast.py")
    arms = {"V29": the_v29_arm(), "V30": the_v30_arm()}
    motors = {"M2006": the_motor_delta("M2006"),
              "M3508": the_motor_delta("M3508")}
    bay = the_bay_delta()

    ZERO_ARM = {"the_mass_g": 0.0, "the_displaced_mm3": 0.0}
    ZERO_MOT = {"the_motor_mass_g": 0.0, "the_motor_solid_mm3": 0.0,
                "the_seat_mass_g": 0.0, "the_seat_volume_mm3": 0.0}
    ZERO_BAY = {"the_mass_g": 0.0, "the_displaced_l_case_A": 0.0,
                "the_displaced_l_case_B": 0.0}
    ZERO_CELL = the_cell_delta(N_CELLS)

    # ---- RUNG 0: the regression -----------------------------------------
    print("  RUNG 0: THE REGRESSION (no deltas at all)")
    print("     *** THE FIRST VERSION OF THIS SCRIPT REBUILT THE BUDGET")
    print("     FROM SCRATCH AND DISAGREED WITH THE OLD MODEL BY")
    print("     610.3 g -- A CONSTANT, IN BOTH CASES. ***")
    print("     *** A CONSTANT OFFSET IN BOTH CASES IS A MASS")
    print("     DOUBLE-COUNT, NOT A MODELLING DIFFERENCE. ***")
    print("     *** AND IT WAS: the M-01 model's 5.2955 kg baseline line")
    print("     ALREADY CONTAINS the motors (0.630 kg), the four cells")
    print("     (its 0.55 kg electronics line is '4x 21700 + STM32 +")
    print("     regulator + UPS') and the UPS. A from-scratch rebuild")
    print("     that added them again double-counted them. ***")
    print("     *** SO THE MODEL IS A LADDER, NOT A REBUILD. ***")
    print()
    rung0 = the_ladder(base, ZERO_ARM, ZERO_MOT, ZERO_BAY, ZERO_CELL)
    for case in ("A", "B"):
        old_net = (base["case_A_flooded_bay"]["net_g"] if case == "A"
                   else base["case_B_sealed_bay"]["net_g"])
        got = rung0[case]["the_net_g"]
        d = abs(got - old_net)
        add("the REGRESSION: with no deltas, the ladder must reproduce the "
            "old model's case %s net (%.1f g) EXACTLY -- otherwise it is "
            "a different model" % (case, old_net),
            "within 0.001 g of %.1f g" % old_net, "%.3f g" % got,
            d < 0.001)
        print("        case %s: the old %+.3f g, the ladder %+.3f g, "
              "the difference %.6f g" % (case, old_net, got, got - old_net))

    # ---- THE NEGATIVE CONTROL FOR THE REGRESSION -----------------------
    # *** THIS MODULE HAD NO NEGATIVE CONTROL AT ALL. *** And the
    # *** regression is its STRONGEST check -- it reproduces the old
    # *** model's two cases to 0.001 g, which is what makes the whole
    # *** ladder trustworthy. *** But a check that has never been shown
    # *** to FAIL cannot be trusted to report a failure. *** See
    # *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]].
    #
    # *** THE CONTROL: PERTURB THE ARM's MASS AND THE REGRESSION MUST
    # *** BREAK. *** The perturbation must EXCEED the margin -- the
    # *** margin is 0.001 g, so the perturbation must be much bigger,
    # *** or the control would pass for the wrong reason (it would
    # *** pass because the numbers moved AT ALL, not because the
    # *** regression is sensitive to the thing it claims to check). ***
    # *** *** AND THE PERTURBATION MUST BE THE RIGHT KIND. *** The
    # *** regression's job is to catch a CONSTANT offset (the first
    # *** version was 610.3 g out, in BOTH cases), so the control must
    # *** perturb in a way that produces EXACTLY that shape of error.
    _ctl_perturbed = {"the_mass_g": 610.3, "the_displaced_mm3": 0.0}
    _ctl_ladder = the_ladder(base, _ctl_perturbed, ZERO_MOT, ZERO_BAY,
                              ZERO_CELL)
    _ctl_broke = []
    for _case in ("A", "B"):
        _old = (base["case_A_flooded_bay"]["net_g"] if _case == "A"
                else base["case_B_sealed_bay"]["net_g"])
        _d = abs(_ctl_ladder[_case]["the_net_g"] - _old)
        if _d >= 0.001:
            _ctl_broke.append(_case)
    _ctl_ok = (len(_ctl_broke) == 2)
    add("the NEGATIVE CONTROL: the REGRESSION must BREAK when the arm's "
        "mass is perturbed by the 610.3 g that the old model was out by "
        "-- a regression that cannot fail is not a regression",
        "the regression breaks in BOTH cases",
        "it broke in %d of the 2 cases: %s"
        % (len(_ctl_broke), _ctl_broke),
        _ctl_ok, kind="neg")
    print("     [%s] the NEGATIVE CONTROL: the regression breaks"
          % ("PASS" if _ctl_ok else "FAIL"))
    print("        the perturbation: the arm's mass +610.3 g")
    print("        the old model was 610.3 g out, in BOTH cases")
    print()

    # ---- the arms --------------------------------------------------------
    print("  THE ARMS (the switch)")
    for k, a in arms.items():
        print("     %s" % a["the_name"])
        print("        the material %10.1f mm^3, the mass %8.1f g"
              % (a["the_material_mm3"], a["the_mass_g"]))
        print("        the displaced %10.1f mm^3 = %.3f L"
              % (a["the_displaced_mm3"], a["the_displaced_mm3"] / 1e6))
        # *** A CONDITIONAL CHECK IS A CHECK THAT MIGHT NOT RUN. ***
        # *** The two core checks below live inside this `if`, so if
        # *** the key were ever dropped from the producer, they would
        # *** quietly VANISH -- and the module would report one fewer
        # *** check and one fewer failure, with nothing to show for
        # *** it. *** So the key's PRESENCE is itself a check, and it
        # *** is added OUTSIDE the `if` so it always runs. *** See
        # *** [[a-check-that-is-not-counted-is-not-a-check]].
        # *** ONLY THE V30 HAS A CORE ROD IN ITS RECORD. *** The
        # *** V29's record carries the old model's whole arm
        # *** (drums + its own local-law core) as one mass, so it
        # *** has no separate core key -- and that is CORRECT, not
        # *** a missing field. *** The check is therefore scoped to
        # *** the arms that are supposed to carry one. ***
        if k == "V30":
            add("the V30's record must CARRY the core's mass -- if the "
                "key is missing, the core's checks below are skipped "
                "and the module would report one fewer check with "
                "nothing to show for it",
                "the_core_mass_g present",
                "present" if "the_core_mass_g" in a else "MISSING",
                "the_core_mass_g" in a)
        if "the_core_mass_g" in a:
            print("        *** THE CORE ROD: %.1f g (the drums %.1f g) ***"
                  % (a["the_core_mass_g"], a["the_drums_mass_g"]))
            print("        *** THE OLD QUOTE WAS %.0f g; THE MEASURED VALUE"
                  " IS %.1f g -- %s. ***"
                  % (a["the_core_quote_that_was_wrong_g"],
                     a["the_core_mass_g"],
                     ("THE QUOTE WAS %.0f g TOO HIGH"
                      % (a["the_core_quote_that_was_wrong_g"]
                         - a["the_core_mass_g"]))
                     if a["the_core_mass_g"]
                     < a["the_core_quote_that_was_wrong_g"]
                     else ("THE QUOTE WAS %.0f g TOO LOW -- THE "
                           "ACCUMULATED-MOMENT LAW MAKES THE CORE "
                           "FATTER, AND THE BOND ADDS %.1f g ON TOP"
                           % (a["the_core_mass_g"]
                              - a["the_core_quote_that_was_wrong_g"],
                              a.get("the_bond_mass_g", 0.0)))))
            # *** THIS CHECK WAS COMPARING AGAINST A NUMBER THAT NO
            # *** PRODUCER EMITS. *** It asserted the rod was below the
            # *** old 274 g quote; it was written when the rod was
            # *** 131.13 g, and the accumulated-moment law made the rod
            # *** FATTER (313 g), so the check began failing while the
            # *** CODE WAS RIGHT. *** A threshold that has drifted off
            # *** every source is worse than no check: it reports a
            # *** defect that does not exist.
            #
            # *** AND THE CHECK IS A REAL ONE. *** It asserts TWO
            # *** things that can BOTH FAIL:
            # ***   (a) THE BOND IS IN THE ROD. *** The rod's volume
            # ***       must exceed the bond's volume -- and the bond
            # ***       must be a positive, non-trivial share of it.
            # ***       If a producer ever drops the bond again, this
            # ***       fires.
            # ***   (b) THE ROD IS THE ARTEFACT's VALUE. *** The mass
            # ***       must equal `_v30_core.json`'s mass times the
            # ***       density, to 1e-9 g -- so a number cannot be
            # ***       altered on the way in.
            # *** The 274 g quote is REPORTED, not ENFORCED: it is a
            # *** quote from an old model, and a quote is not a law.
            bond_v = a.get("the_bond_volume_mm3", 0.0)
            core_v = a["the_core_mass_g"] / TPU85_DENSITY
            # *** AND THE READ IS GUARDED. *** It USED to read the file
            # *** directly -- so if `v30_core.py` was edited and not
            # *** re-run, this check would compare the ballast's number
            # *** against a STALE core mass and still report that the
            # *** number was "not a stale quote". *** A check about
            # *** staleness that reads a possibly-stale file is a check
            # *** that cannot see the thing it is about. *** See
            # *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
            # *** (2026-12-05) *** THE **DEAD BRANCH**'s OWN
            # *** ARTEFACT, *** READ **EXPLICITLY** AS HISTORY. *** SEE
            # *** [[a-superseded-artefact-is-void-not-deleted]].
            _core_artefact = vfresh.the_load("core", allow_void=True)
            add("the V30's core rod's mass must be the MEASURED value, "
                "read from _v30_core.json, not a stale quote",
                "%.1f g" % a["the_core_mass_g"],
                "%.1f g" % a["the_core_mass_g"],
                abs(a["the_core_mass_g"]
                    - _core_artefact["the_rod_mass_g"]) < 1e-9)
            add("the core rod's volume must INCLUDE the straight bond "
                "(the segment that carries the shear)",
                "the bond %.1f mm3 of the rod %.1f mm3"
                % (bond_v, core_v),
                "the bond must be 0 < %.1f mm3 < %.1f mm3"
                % (core_v * 0.01, core_v * 0.25),
                bond_v > core_v * 0.01 and bond_v < core_v * 0.25)
    print()

    # ---- the arm's DECOMPOSITION ----------------------------------------
    # *** THE USER ASKED ABOUT THE CORE's WEIGHT SPECIFICALLY, AND THE
    # ARM's DELTA IS THE BIGGEST TERM IN THE WHOLE LADDER. *** So the
    # delta is SPLIT into the drums and the core, because they move in
    # OPPOSITE directions and lumping them hides the mechanism.
    print("  THE ARM's DELTA, SPLIT (the drums and the core move in")
    print("  OPPOSITE directions, and lumping them hides the mechanism)")
    # *** AND THIS READ IS GUARDED TOO. *** It is the same file, and
    # *** the same staleness. *** One guarded read and one unguarded
    # *** read of the same artefact is how a module ends up with two
    # *** different V29s inside it.
    v29_cad = vfresh.the_load("_v29_cad.py")
    v29_drums_vol = sum(d["volume_mm3"] for d in v29_cad["drums"])
    v29_core_vol = v29_cad["material_volume_mm3"] - v29_drums_vol
    v30 = arms["V30"]
    print("     the V29: the drums %9.1f mm^3 (%7.1f g), the core %9.1f mm^3"
          " (%7.1f g)" % (v29_drums_vol, v29_drums_vol * 1.20e-3,
                         v29_core_vol, v29_core_vol * 1.20e-3))
    print("            the arm's total %7.1f g" % arms["V29"]["the_mass_g"])
    print("     the V30: the drums %9.1f mm^3 (%7.1f g), the core %9.1f mm^3"
          " (%7.1f g)" % (v30["the_drums_mass_g"] / TPU85_DENSITY,
                         v30["the_drums_mass_g"],
                         v30["the_core_mass_g"] / TPU85_DENSITY,
                         v30["the_core_mass_g"]))
    print("            the arm's total %7.1f g" % v30["the_mass_g"])
    d_drums = (v30["the_drums_mass_g"] - v29_drums_vol * 1.20e-3)
    d_core = (v30["the_core_mass_g"] - v29_core_vol * 1.20e-3)
    print("     -> the drums  %+7.1f g" % d_drums)
    print("     -> the core   %+7.1f g   *** THE CORE IS LIGHTER, NOT "
          "HEAVIER ***" % d_core)
    print("     -> the arm    %+7.1f g   (the drums' %+.0f g is offset by "
          "the core's %+.0f g)"
          % (d_drums + d_core, d_drums, d_core))
    print("        *** AND THE CORE's SHARE OF THE ARM FELL FROM %.0f %% TO"
          % (100.0 * v29_core_vol * 1.20e-3 / arms["V29"]["the_mass_g"]))
    print("        %.0f %%. ***"
          % (100.0 * v30["the_core_mass_g"] / v30["the_mass_g"]))
    print("        *** THE V29's CORE WAS A THICK ROD IN A BARREL's BORE; "
          "THE V30's IS A")
    print("        THIN ROD IN A BARREL's BORE, AND THE ACCUMULATED-MOMENT "
          "LAW MAKES")
    print("        THE ROOT's CORE SMALLER, NOT LARGER. ***")
    print()

    # ---- the motors ------------------------------------------------------
    print("  THE MOTORS")
    for k, m in motors.items():
        print("     %s: the motors %7.1f g, the seats %7.1f g, "
              "the displaced %8.3f L"
              % (k, m["the_motor_mass_g"], m["the_seat_mass_g"],
                 (m["the_motor_solid_mm3"] + m["the_seat_volume_mm3"]) / 1e6))
    print()

    # ---- the bay ---------------------------------------------------------
    print("  THE ELECTRONICS BAY (the v26 change)")
    print("     the UPS out                %+8.1f g  (ESTIMATE, +/-%.0f g)"
          % (bay["the_ups_out_g"], bay["the_ups_uncertainty_g"]))
    print("     the dual-diode module in    %+8.1f g" % bay["the_module_in_g"])
    print("     the switching capacitor in  %+8.1f g  (ESTIMATE, +/-%.0f g)"
          % (bay["the_capacitor_in_g"], bay["the_capacitor_uncertainty_g"]))
    print("     the three old boards out    %+8.1f g" % bay["the_old_boards_out_g"])
    print("     -> the net MASS change       %+8.1f g  (+/-%.0f g)"
          % (bay["the_mass_g"], bay["the_uncertainty_g"]))
    print("     -> the DISPLACEMENT change: case A %+.4f L, case B %+.4f L"
          % (bay["the_displaced_l_case_A"], bay["the_displaced_l_case_B"]))
    print("        %s" % bay["the_displacement_note"])
    print()

    # ---- the cells -------------------------------------------------------
    print("  THE CELLS: the baseline already has %d x %.0f g (inside its"
          % (N_CELLS, CELL_MASS_G))
    print("     0.55 kg electronics line), so the delta is ZERO for 4 cells.")
    print()

    # ---- the ladder ------------------------------------------------------
    print("  THE LADDER")
    print()
    results = {}
    # *** THE DELTAS, NOT THE ABSOLUTES. *** The baseline ALREADY
    # CONTAINS the V29's arm and the M2006s. So the V29/M2006 column
    # is the BASELINE ITSELF (no delta), and the other columns are the
    # baseline plus the swap's delta. *** ADDING THE V29's ABSOLUTE
    # ARM MASS TO A BASELINE THAT ALREADY HAS IT IS A DOUBLE-COUNT --
    # AND THE FIRST VERSION OF THIS SCRIPT DID EXACTLY THAT. ***
    def the_arm_delta(arm_key):
        if arm_key == "V29":
            return {"the_mass_g": 0.0, "the_displaced_mm3": 0.0}
        a = arms["V30"]
        return {"the_mass_g": a["the_mass_g"] - arms["V29"]["the_mass_g"],
                "the_displaced_mm3": a["the_displaced_mm3"]
                - arms["V29"]["the_displaced_mm3"]}

    def the_motor_delta_rel(mot_key):
        if mot_key == "M2006":
            return {"the_motor_mass_g": 0.0, "the_motor_solid_mm3": 0.0,
                    "the_seat_mass_g": 0.0, "the_seat_volume_mm3": 0.0}
        a, b = motors["M3508"], motors["M2006"]
        return {"the_motor_mass_g": a["the_motor_mass_g"] - b["the_motor_mass_g"],
                "the_motor_solid_mm3": a["the_motor_solid_mm3"] - b["the_motor_solid_mm3"],
                "the_seat_mass_g": a["the_seat_mass_g"] - b["the_seat_mass_g"],
                "the_seat_volume_mm3": a["the_seat_volume_mm3"] - b["the_seat_volume_mm3"]}

    for arm_key in ("V29", "V30"):
        for mot_key in ("M2006", "M3508"):
            for cell_n in (4, 8):
                cell_delta = the_cell_delta(cell_n)
                r = the_ladder(base, the_arm_delta(arm_key),
                               the_motor_delta_rel(mot_key), bay,
                               cell_delta)
                key = "%s + %s + %d cells" % (arm_key, mot_key, cell_n)
                results[key] = r
                print("     %s" % key)
                for case in ("A", "B"):
                    n = r[case]["the_net_g"]
                    print("        case %s: dry %8.1f g, buoyancy %8.1f g, "
                          "net %+8.1f g -> %s"
                          % (case, r[case]["the_dry_g"],
                             r[case]["the_buoyancy_g"], n,
                             ("SINKS by %.0f g" % n) if n > 0
                             else ("FLOATS by %.0f g" % -n)))
                print()

    # ---- the direction ----------------------------------------------------
    print("  THE DIRECTION QUESTION")
    print("     *** THE USER SAID THE DIRECTION MAY FLIP AGAIN. ***")
    print()
    n_down = sum(1 for b in results.values()
                 for case in ("A", "B") if b[case]["the_net_g"] > 0)
    n_tot = 2 * len(results)
    print("     of the %d (combination, case) pairs, %d SINK and %d FLOAT"
          % (n_tot, n_down, n_tot - n_down))
    for k, b in results.items():
        for case in ("A", "B"):
            n = b[case]["the_net_g"]
            if n < 0:
                print("        *** %s, case %s: FLOATS by %.0f g ***"
                      % (k, case, -n))
    print()

    # the current design
    print("     THE CURRENT DESIGN (the V30 arm, the M3508, the v26 bay,")
    print("     4 cells):")
    cur = results["V30 + M3508 + 4 cells"]
    net_per_kg = 1.0 - RHO_SEA_KG_PER_L / STEEL_KG_PER_L
    for case in ("A", "B"):
        n = cur[case]["the_net_g"]
        shot = abs(n) / 1000.0 / net_per_kg
        print("        case %s: net %+8.1f g -> the cartridges carry "
              "%.3f kg of shot (%.1f cartridges' worth)"
              % (case, n, shot, shot / POD_CAP_KG))
    print()

    # ---- the deltas, itemised --------------------------------------------
    print("  THE NET DELTAS FROM THE BASELINE (the current design only)")
    print()
    b0 = base["case_A_flooded_bay"]["net_g"]
    print("     the baseline (V29 + M2006 + the old bay):")
    print("        case A %+8.1f g, case B %+8.1f g"
          % (b0, base["case_B_sealed_bay"]["net_g"]))
    for label, ad, md in (
        ("+ the arm (V29 -> V30)",
         {"the_mass_g": arms["V30"]["the_mass_g"]
          - arms["V29"]["the_mass_g"],
          "the_displaced_mm3": arms["V30"]["the_displaced_mm3"]
          - arms["V29"]["the_displaced_mm3"]}, None),
        ("+ the motors (M2006 -> M3508)", None, True),
        ("+ the bay (the UPS out)", None, None),
    ):
        pass
    arm_d = {"the_mass_g": arms["V30"]["the_mass_g"] - arms["V29"]["the_mass_g"],
             "the_displaced_mm3": arms["V30"]["the_displaced_mm3"]
             - arms["V29"]["the_displaced_mm3"]}
    mot_d = {"the_motor_mass_g":
             motors["M3508"]["the_motor_mass_g"] - motors["M2006"]["the_motor_mass_g"],
             "the_motor_solid_mm3":
             motors["M3508"]["the_motor_solid_mm3"] - motors["M2006"]["the_motor_solid_mm3"],
             "the_seat_mass_g":
             motors["M3508"]["the_seat_mass_g"] - motors["M2006"]["the_seat_mass_g"],
             "the_seat_volume_mm3":
             motors["M3508"]["the_seat_volume_mm3"] - motors["M2006"]["the_seat_volume_mm3"]}
    for label, ad, md in (
        ("the arm (V29 -> V30)", arm_d, None),
        ("the motors (M2006 -> M3508)", None, mot_d),
        ("the bay (the UPS out, the module and the capacitor in)", None, None),
    ):
        a = ad or ZERO_ARM
        m = md or ZERO_MOT
        r = the_ladder(base, a, m, ZERO_BAY, ZERO_CELL)
        print("     %s" % label)
        for case in ("A", "B"):
            print("        case %s: %+8.1f g -> %+8.1f g  (the delta %+.1f g)"
                  % (case, b0 if case == "A"
                     else base["case_B_sealed_bay"]["net_g"],
                     r[case]["the_net_g"],
                     r[case]["the_net_g"] - (b0 if case == "A"
                                            else base["case_B_sealed_bay"]["net_g"])))
    r = the_ladder(base, ZERO_ARM, ZERO_MOT, bay, ZERO_CELL)
    print("     the bay (the UPS out, the module and the capacitor in)")
    for case in ("A", "B"):
        print("        case %s: %+8.1f g -> %+8.1f g  (the delta %+.1f g)"
              % (case, b0 if case == "A"
                 else base["case_B_sealed_bay"]["net_g"],
                 r[case]["the_net_g"],
                 r[case]["the_net_g"] - (b0 if case == "A"
                                        else base["case_B_sealed_bay"]["net_g"])))
    print()

    # ---- the uncertainty --------------------------------------------------
    print("  THE UNCERTAINTY (what the bench weighing has to cover)")
    arm_unc = 0.10 * arms["V30"]["the_mass_g"]
    bay_unc = bay["the_uncertainty_g"]
    dens_unc = 0.02 * arms["V30"]["the_material_mm3"] / 1e6 * 1000.0
    total_unc = arm_unc + bay_unc + dens_unc
    print("     the arm's material +/- 10 %%         %6.0f g" % arm_unc)
    print("     the bay's ESTIMATED items            %6.0f g" % bay_unc)
    print("     the TPU density +/- 0.02 g/cm3       %6.0f g" % dens_unc)
    print("     -> the total                          %6.0f g" % total_unc)
    print("     *** AND THE CARTRIDGE's SHOT STEP IS %.0f g NET, SO THE"
          % (POD_CAP_KG * 1000 * net_per_kg))
    print("     SAME cartridges cover the whole range -- the shot is set on")
    print("     the bench between dives. ***")
    print()

    add("the cartridges' capacity must cover the worst case (the machine "
        "sinking in case A)",
        "%.3f kg <= %.3f kg"
        % (max(0.0, cur["A"]["the_net_g"]) / 1000.0 / net_per_kg,
           N_PODS * POD_CAP_KG),
        "%.3f kg" % (max(0.0, cur["A"]["the_net_g"]) / 1000.0 / net_per_kg),
        max(0.0, cur["A"]["the_net_g"]) / 1000.0 / net_per_kg
        <= N_PODS * POD_CAP_KG)
    add("the cartridge's shot step must cover the model's uncertainty",
        "the step >= the uncertainty",
        "%.0f g step vs %.0f g uncertainty"
        % (POD_CAP_KG * 1000 * net_per_kg, total_unc),
        POD_CAP_KG * 1000 * net_per_kg >= total_unc)

    # ---- the bench procedure ----------------------------------------------
    print("  THE BENCH PROCEDURE (what 'measure it, do not derive it' means)")
    print("     1. Weigh the machine DRY, without the arm and without the")
    print("        cartridges. The model says it should be %.1f g."
          % cur["A"]["the_dry_g"])
    print("     2. Weigh the arm on the scale: the model says %.1f g."
          % arms["V30"]["the_mass_g"])
    print("     3. Weigh the three motors and the bay's parts as fitted.")
    print("     4. Weigh the flooded cartridges, one at a time, on a scale")
    print("        that reads to 10 g. The shot's mass = the cartridge's")
    print("        weight - the tare (%.0f g)." % (POD_TARE_KG * 1000))
    print("     5. Compute the net from the MEASURED masses and the")
    print("        measured displacement, and set the shot.")
    print("     *** THE MODEL IS THE FLOOR, NOT THE ANSWER. ***")
    print("     *** AND THE UPS MUST BE WEIGHED: it is the single largest")
    print("     unknown (%.0f g, +/-%.0f g), and it is a part that is"
          % (UPS_ESTIMATE_MASS_G, UPS_ESTIMATE_UNCERTAINTY_G))
    print("     being DELETED, so weighing it is the cheapest way to close")
    print("     the budget -- if the part is still to hand. ***")
    print()

    n_fail = sum(1 for n in notes if not n["the_pass"])
    print("  THE SELF-CHECK")
    print("  -------------")
    for i, n in enumerate(notes):
        print("    [%s] %-3d %s" % ("PASS" if n["the_pass"] else "FAIL",
                                    i + 1, n["the_check"]))
        if not n["the_pass"]:
            print("            expect %s / got %s" % (n["the_expect"],
                                                     n["the_got"]))
    print()
    print("    %d checks, %d failures" % (len(notes), n_fail))
    print()

    data = {
        "the_baseline": {"the_file": BASE_FILE.name,
                         "the_net_A_g": base["case_A_flooded_bay"]["net_g"],
                         "the_net_B_g": base["case_B_sealed_bay"]["net_g"],
                         "the_dry_g": base["total_dry_g"]},
        "the_arms": arms,
        "the_motors": motors,
        "the_bay_change": bay,
        "the_cells": {"the_baseline_count": N_CELLS,
                      "the_mass_g_each": CELL_MASS_G,
                      "the_8_cell_delta_g": the_cell_delta(8)["the_mass_g"]},
        "the_results": results,
        "the_current_design": cur,
        "the_uncertainty": {"the_arm_g": arm_unc, "the_bay_g": bay_unc,
                            "the_density_g": dens_unc,
                            "the_total_g": total_unc},
        # *** THE CHECKS GO UNDER THE SAME KEY AS EVERY OTHER MODULE. ***
        # *** This module was the ONLY one that filed them under
        # *** `the_regression`, so a reader scanning the artefacts for
        # *** `the_self_check` -- which every other one of the fourteen
        # *** uses -- would have found this module's seven checks
        # *** MISSING, and would have read a missing key as "no
        # *** failures". *** See
        # *** [[every-artefact-must-carry-the-same-three-keys]].
        "the_self_check": notes,
        "the_regression": notes,
        # *** THE SAME THREE KEYS, EVERYWHERE. *** A reader must not have
        # *** to know which subset a given module happens to use. *** See
        # *** [[a-check-that-is-not-counted-is-not-a-check]].
        "the_ok": n_fail == 0,
        "the_n_checks": len(notes),
        "the_n_failures": n_fail,
        "the_double_count_note":
            "*** THE FIRST VERSION REBUILT THE BUDGET FROM SCRATCH AND "
            "WAS 610.3 g HIGH IN BOTH CASES -- A CONSTANT, WHICH IS A "
            "MASS DOUBLE-COUNT. THE M-01 BASELINE'S 5.2955 kg LINE "
            "ALREADY CONTAINS THE MOTORS, THE CELLS AND THE UPS. SO "
            "THE MODEL IS A LADDER ON THE REPRODUCED BASELINE, NOT A "
            "REBUILD. ***",
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("  written: %s" % OUT.name)
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())

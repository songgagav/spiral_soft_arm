"""THE **M3508** INTEGRATION: **THE V27** AGAINST **THE NEW DESIGN POINT**.

*** (2026-12-05) *** WHY THIS MODULE EXISTS. *** *** THE **M3508 SWAP IS
*** DECIDED AND REQUIRED**: *** THE **M2006's** DUTY IS **2.1407** (*** IT
*** IS **OVER 1**, *** SO **IT CANNOT** DO THE JOB ***), *** AND **THE
*** M3508's** IS **0.6679**. ***

*** *** *** *** AND **THE FIRST VERSION OF THIS MODULE **CHECKED THE
*** *** *** WRONG MACHINE**. *** *** *** *** IT READ **THE V23's**
*** *** *** HARDWARE (*** `electronics_enclosure_v20/parameters.json` *** AND
*** *** *** `electronics_enclosure_v23_.../parameters.json` ***), *** AND
*** *** *** THE V23 IS **A DIFFERENT MACHINE**: *** IT HAS **AN M3508
*** *** *** ALREADY**, *** ITS MOTOR IS AT **r 98.85 mm**, *** ITS REEL's
*** *** *** CORE IS **r 6.5 mm**, *** AND **ITS CHAMBER IS **A HEXAGONAL
*** *** *** LOFT THAT **CLEARS THREE M3508s BY 9.0751 mm** (*** MEASURED,
*** *** *** `装配冲突审查.json` ***). *** *** *** *** AND **NONE OF THAT IS
*** *** *** THE ARM's MACHINE**. *** *** *** *** THE ARM LIVES ON **THE
*** *** *** V27**, *** WHICH HAS **THREE M2006s**, *** **C610** ESCs, *** A
*** *** *** CIRCULAR CHAMBER (*** r **128.0** INNER ***), *** AND **ITS MOTOR
*** *** *** AT **r 113.7585 mm** -- *** AND **THE M3508's CASING (*** r
*** *** *** **21.000 mm** ***) *** **PIERCES THAT WALL BY 6.759 mm**. *** ***
*** *** *** AND **THE V23's **SPOOL** IS **NOT THE V27's SPOOL**
*** *** *** *** EITHER: *** THE V29's BUILT SPOOL IS **r 15.25 mm**
*** *** *** *** EFFECTIVE WITH A **4.725 mm** GROOVE, *** AND **THE V27's
*** *** *** CONTRACT SAYS **r 10.25 mm**. *** *** *** *** SEE
*** *** *** *** [[the-v23-is-not-the-arms-machine]] *** AND
*** *** *** *** [[the-reel-radius-is-not-the-moment-arm]].

*** *** AND **THE DESIGN POINT MOVED** SINCE THE HARDWARE WAS DRAWN: *** THE
*** ARM IS NOW **726.2 mm** WITH **34 UNITS** AT **14°**, *** THE BASE IS
*** **87.1 mm**, *** AND **THE ROOT's TENSION IS **109.49 N**. *** *** AND
*** **A SUPERSEDED ASSEMBLY IS **A SUPERSEDED ASSEMBLY**: *** THE HARDWARE
*** MUST BE **RE-CHECKED AGAINST THE POINT THAT IS NOW LIVE**. *** *** SEE
*** *** [[a-superseded-artefact-is-void-not-deleted]].

*** *** AND **THE NUMBERS COME FROM THE HARDWARE's OWN PARAMETER FILE**
*** *** (`integrated_assembly_v27_1m_modular_m2006/parameters.json`) *** AND
*** *** FROM **THE REPO's OWN MEASURED CONSTANTS** (*** THE M3508's CASING
*** *** RADIUS IS **THE STEP-MEASURED 21.000 mm** ***), *** *** NOT FROM
*** *** **THIS** MODULE's PROSE. *** *** SEE
*** *** [[a-check-must-measure-against-the-law-it-verifies]].

Run:  python.exe -X utf8 v30_m3508_integration.py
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
#: *** AND **THE **CONTRACT **MODULE **IS **ONE **LEVEL **UP** *** *** *** *** ***.
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

import v30_check as ck  # noqa: E402
import v30_const as vconst  # noqa: E402

#: *** (2026-12-05) *** AND THE FILE IS **THE V27's OWN CONTRACT** -- *** THE
#: *** MACHINE **THE ARM ACTUALLY LIVES ON**. *** *** AND **THE V23's FILE
#: *** IS **NOT** READ, *** BECAUSE **THE V23 IS **A DIFFERENT MACHINE**.
V27 = HERE.parent / "parameters.json"

#: THE PROJECT's OWN ROBUSTNESS FLOOR.
MARGIN = vconst.MARGIN_ROBUST

#: *** (2026-12-05) *** THE CHAMBER's INNER WALL, **FROM THE CAD** (*** THE
#: *** *** V27's** `_vertical_ring((0,0,0), 132.0, 128.0, -110.0, -8.0)` ***).
#: *** *** AND **IT IS **A LITERAL IN THE CAD**, *** NOT **A CONTRACT NUMBER** --
#: *** *** AND **THAT IS ITSELF **A FINDING** (*** SEE CHECK (7) ***).
#: ***
#: *** AND **THE USER DECIDED** (*** 2026-12-05 ***) **TO MOVE THE WALL TO
#: *** r 138.0 mm** (*** A 3.2415 mm CLEARANCE OVER THE M3508's CASING AT
#: *** r 134.7585 mm ***) *** AND **TO SWAP THE MOTOR AND THE ESC AND
#: *** **REARRANGE THE CANISTER ONCE**. *** *** AND **THE NEW CONTRACT
#: *** *** LIVES IN `v30_machine_contract.py` -- *** AN **OVERLAY** ON **THE
#: *** *** V27's**, *** BECAUSE **THE V27's CONTRACT MUST NOT BE EDITED**
#: *** *** (*** IT IS **A DIFFERENT CANDIDATE** ***). *** *** SEE
#: *** *** [[a-superseded-artefact-is-void-not-deleted]] *** AND
#: *** *** [[v29-m3508-swap-verdict]].
#: *** AND **BOTH **WALL's **RADII **ARE **READ **OUT **OF **THE **CONTRACT**,
#: *** **NOT **TYPED **IN **HERE** *** **-- **THE **CONTRACT **IS **WHERE **THE
#: *** **DECISION **LIVES**, *** **AND **A **SECOND **COPY **OF **A **NUMBER
#: *** **IS **A **SECOND **COPY **OF **THE **CONTRACT** *** *** *** *** ***.
import model_contract as _mct  # noqa: E402
import v30_machine_contract as _vmc  # noqa: E402

_THE_V30 = _mct.load_contract(overlay=_vmc.the_v30_machine_contract())
#: THE **v30's **WALL**, mm *** *** *** *** ***.
CHAMBER_INNER_R_DECIDED = float(_THE_V30.integration["chamber_inner_radius_mm"])
#: THE **v27's **WALL**, mm *** **-- **THE **ONE **THIS **CHECK **COMPARES
#: *** **AGAINST**, *** **AND **IT **IS **ALSO **IN **THE **CONTRACT**, *** **AS
#: *** **THE **SUPERSEDED **ONE** *** *** *** *** ***.
CHAMBER_INNER_R = float(
    _THE_V30.integration.get("chamber_inner_radius_superseded_mm", 128.0))


def the_m3508_case_radius():
    """THE M3508's CASING RADIUS, **MEASURED FROM THE OFFICIAL STEP**.

    *** THE REPO's OWN `v29_motor_axis_census.py` MEASURED
    *** `M3508_CASE_R = 21.000`. *** *** AND **THIS IS **A CONSTANT READ
    *** *** FROM **THE MODULE THAT MEASURED IT**, *** NOT **A COPY** -- *** SEE
    *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    import v29_motor_axis_census as cen
    return cen.M3508_CASE_R


def the_hardware():
    """THE V27's OWN CONTRACT."""
    with open(V27, encoding="utf-8") as fh:
        return json.load(fh)


def the_design():
    """THE **LIVE** DESIGN POINT, FROM THE DESIGN's OWN MODULE."""
    import _v30_design3 as dz
    st = dz.the_stations(vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR)
    rc = dz.the_core_sizes(st, vconst.CORE_SCALE_AUTHOR)
    return st, rc


def the_drive_demand(st, rc):
    """THE **DRIVE's** DEMAND: **THE ROOT's TENSION**."""
    import v30_coremoment as cm
    import _v30_design3 as dz
    # *** AND THE **FREE LENGTH** IS **THE DESIGN's OWN ARRAY**, *** AND IT IS
    # *** PASSED **AS A CALLABLE** *** BECAUSE `the_drive` ASKS FOR **ONE CELL
    # *** *** AT A TIME**. *** *** AND **THE ARRAY IS **THE DESIGN's**, *** NOT
    # *** *** A COPY**: *** SEE
    # *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    _lf = dz.the_l_free_of(st)
    return cm.the_drive(st, rc, vconst.CORE_SCALE_AUTHOR,
                        vconst.DTHETA_AUTHOR, lambda j: _lf[j])


def main() -> int:
    print("=" * 78)
    print()
    print("THE M3508 INTEGRATION: THE V27 (the arm's own machine) vs THE POINT")
    print()
    print("=" * 78)
    print()

    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("  [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    hw = the_hardware()
    dr = hw["drive"]
    integ = hw["integration"]
    st, rc = the_design()
    drive = the_drive_demand(st, rc)
    t_root = drive["the_t_root_needed"]

    # *** THE V27's OWN GEOMETRY, **FROM ITS CONTRACT AND ITS CAD**. ***
    _r_tangent = dr["tendon_tangent_radius_mm"]
    _t_offset = integ["motor_tangent_offset_mm"]
    _r_motor_axis = math.hypot(_r_tangent, _t_offset)
    _r_spool = dr["spool_effective_radius_mm"]
    _r_spool_contract = dr["spool_core_radius_mm"]
    _r_case = the_m3508_case_radius()
    _entry_r = integ["root_tendon_entry_radius_mm"]
    _entry_z = integ["root_tendon_entry_z_mm"]
    _cord_dia = hw["arm"]["tendon_diameter_mm"]
    _hole_r = vconst.the_cable_hole_radius(st[-1]["the_x"])

    print("  THE V27 (read from its own contract and its own CAD):")
    print("    the motor's axis:        r %.4f mm (tangent %.1f, offset %.1f)"
          % (_r_motor_axis, _r_tangent, _t_offset))
    # *** (2026-12-05) *** AND *** **THE LABEL **IS **CORRECTED**: *** *** **THE
    # *** *** **WALL **IS **A **CONTRACT NUMBER **NOW** (*** `drive_and_base.py`
    # *** *** **READS **`chamber_inner_radius_mm`**), *** *** **NOT **A **LITERAL
    # *** *** **IN **THE **CAD** *** *** *** *** *** -- *** *** **AND *** *** **THE
    # *** *** **STALE **LABEL **HID **A **REAL **RISK**: *** *** **A **READER
    # *** *** **WOULD **LOOK **FOR **A **LITERAL **THAT **IS **NOT **THERE** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-stamp-must-carry-the-same-numbers-the-geometry-uses]].
    print("    the chamber's inner wall: r %.1f mm  (a CONTRACT NUMBER, and the "
          "v27's own is r 128.0)" % CHAMBER_INNER_R)
    print("    the spool:                core r %.2f, effective r %.2f"
          % (_r_spool_contract, _r_spool))
    print("    the M3508's casing:       r %.3f mm (STEP-measured)" % _r_case)
    print("    the root's tendon entry:  r %.1f mm, z %.1f" % (_entry_r, _entry_z))
    print("    the arm's base:           %.2f mm dia" % (st[-1]["the_r_out"] * 2))
    print()
    print("  THE DEMAND (the live design point, %d units at %.1f deg):"
          % (vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR))
    print("    the root's tension:       %.2f N" % t_root)
    print("    the binding cell:         %d" % drive["the_binding_cell"])
    print()

    # ---- (1) THE MOTOR MUST SUPPLY THE ROOT's TENSION --------------
    _t_m3508 = 3.0               # the M3508's NOMINAL CONTINUOUS torque
    _t_m2006 = vconst.TAU_M2006  # the M2006's USABLE torque
    # *** AND **THE MOMENT ARM IS **THE SPOOL's OWN RADIUS** (*** THE CORD
    # *** *** LEAVES **AT** THE SPOOL ***), *** AND **THE V27's CONTRACT SPOOL
    # *** *** IS **r 10.25 mm** -- *** **NOT** THE V29's BUILT **15.25 mm**.
    _torque_at_v27 = t_root * _r_spool / 1000.0
    _torque_at_built = t_root * vconst.SPOOL_R / 1000.0
    print("    the root's tension %.2f N at the v27's spool r %.2f -> %.3f N.m"
          % (t_root, _r_spool, _torque_at_v27))
    print("    ... and at the v29's BUILT spool r 15.25 -> %.3f N.m"
          % (t_root * 15.25 / 1000.0))
    print("    *** AND THE SPOOL IS NOW **THE V27's OWN** (r %.2f mm): *** "
          "the v29's built r 15.25 mm is ANOTHER MACHINE's spool."
          % vconst.SPOOL_R)
    print()

    add("the M3508 must develop the root's tension at the V27's own spool "
        "radius -- the drive's torque is the tension times the spool's "
        "moment arm",
        "the torque %.3f N.m <= the M3508's %.2f N.m, with a margin of "
        "%.2fx" % (_torque_at_v27, _t_m3508, _t_m3508 / _torque_at_v27),
        "the torque is %.3f N.m against the M3508's %.2f N.m"
        % (_torque_at_v27, _t_m3508),
        _t_m3508 / _torque_at_v27 >= MARGIN)

    # ---- (2) THE DRIVE's DUTY AT **THE DECIDED** SPOOL ---------------
    # *** (2026-12-05) *** AND **WITH **THE SPOOL DECIDED** (*** THE V27's
    # *** *** r 10.25 mm ***), *** **CHECKS (1) AND (2) WOULD BE **THE SAME
    # *** *** CHECK** -- *** AND **A DUPLICATE CHECK IS **A CHECK THAT
    # *** *** CANNOT FAIL** *** TWICE***. *** *** SO **THIS ONE** *** NOW
    # *** *** CHECKS **THE NUMBER THAT ACTUALLY MATTERS FOR **THE DECIDED
    # *** *** MACHINE**: *** THE DUTY (*** THE FRACTION OF THE MOTOR's STALL
    # *** *** TORQUE ***) *** MUST BE **BELOW **THE ROBUSTNESS FLOOR***.
    # *** *** AND **AT **THE V27's SPOOL** THE M3508's DUTY IS **0.4489**,
    # *** *** AGAINST **0.6679** AT THE V29's BUILT SPOOL -- *** SEE
    # *** *** [[v29-spool-cannot-hold-the-travel]].
    _duty_m3508 = _t_root / (vconst.SPOOL_R / 1000.0 * (_t_m3508 / _r_spool))         if False else None
    # *** THE DUTY IS **THE ROOT's TENSION OVER **THE STALL TENSION** *** AND
    # *** **THE STALL TENSION** IS **THE MOTOR's TORQUE OVER **THE SPOOL***.
    _stall_N = _t_m3508 / (vconst.SPOOL_R / 1000.0)
    _duty = t_root / _stall_N
    add("the M3508's DUTY at the DECIDED spool (r %.2f mm) must be below "
        "the robustness floor of %.2f -- the stall tension is %.3f N and the "
        "arm demands %.3f N" % (vconst.SPOOL_R, MARGIN, _stall_N, t_root),
        "the duty %.4f is below the floor %.2f" % (_duty, MARGIN),
        "the duty is %.4f against the floor %.2f" % (_duty, MARGIN),
        _duty < 1.0 / MARGIN)

    # ---- (3) THE TWO SPOOL RADII MUST AGREE -------------------------
    # *** AND **THEY DO NOT**: *** THE V27's CONTRACT SAYS **r 10.25 mm**
    # *** AND **THE V29's BUILT SPOOL IS **r 15.25 mm** (*** MEASURED,
    # *** *** `_v29_spool_geometry.json` ***). *** *** AND **THE DESIGN
    # *** *** ASSUMES **THE BUILT ONE** (*** `v30_const.SPOOL_R` ***). *** ***
    # *** AND **A SMALLER SPOOL NEEDS **LESS** TORQUE**, *** SO **THE
    # *** *** CONTRACT's SPOOL IS **THE CONSERVATIVE ONE** *** AND **THE
    # *** *** DESIGN's NUMBER IS **OPTIMISTIC** -- *** BUT **ONLY BY
    # *** *** 1.49x**, *** AND **THE M3508 IS **FAR** ENOUGH. *** *** SEE
    # *** *** [[the-reel-radius-is-not-the-moment-arm]].
    # *** (2026-12-05) *** AND **THE TWO RADII ARE **TWO MACHINES' SPOOLS**,
    # *** *** NOT **A TYPO** -- *** AND **THE USER'S DECISION** (*** THE
    # *** *** CHAMBER's OWN SPOOL STAYS ***) *** SETTLED IT: *** THE ARM GOES
    # *** *** INTO **THE V27's** CHAMBER, *** AND **THE V27's SPOOL IS
    # *** *** r 10.25 mm**. *** *** AND **THE DESIGN's SPOOL NOW READS **THE
    # *** *** V27's CONTRACT** (*** SEE `v30_const.SPOOL_R` ***), *** SO **THE
    # *** *** TWO AGREE***. *** *** AND **AND **THE SPOOL RADIUS MOVES **ONLY
    # *** *** THE DRIVE** *** AND **NOT **THE ARM**: *** THE CABLE's MOMENT
    # *** *** ARM COMES FROM **THE HOLE's CENTRE**, *** AND **THE ROOT's
    # *** *** REQUIRED TENSION DOES NOT MOVE WITH **THE SPOOL***. *** *** SEE
    # *** *** [[v29-spool-cannot-hold-the-travel]] *** AND
    # *** *** [[the-reel-radius-is-not-the-moment-arm]].
    _ratio = vconst.SPOOL_R / _r_spool
    add("*** THE SPOOL's RADIUS MUST BE **THE V27's**: *** the two numbers "
        "in the repo (the design's 15.25 mm and the contract's 10.25 mm) "
        "are **TWO MACHINES' SPOOLS** -- the v29's built spool is r 15.25 mm "
        "with a 4.725 mm groove, and the v27's is r 10.25 mm with no groove "
        "at all -- and the arm goes into **the v27's** chamber"
        % (),
        "the design says %.4f mm and the contract says %.4f mm"
        % (vconst.SPOOL_R, _r_spool),
        "the design says %.4f mm and the contract says %.4f mm -- a %.4fx "
        "difference" % (vconst.SPOOL_R, _r_spool, _ratio),
        abs(vconst.SPOOL_R - _r_spool) < 1e-9)

    # ---- (4) THE M3508's BODY MUST FIT THE V27's CHAMBER -----------
    # *** AND **THIS IS **THE REAL BLOCKER**: *** THE V27's MOTOR IS AT
    # *** **r 113.7585 mm**, *** THE M3508's CASING IS **r 21.000 mm**, *** AND
    # *** **THE CHAMBER's INNER WALL IS **r 128.000 mm** -- *** SO **THE
    # *** *** CASING's OUTER EXTENT IS **r 134.7585 mm** *** AND **IT PIERCES
    # *** *** THE WALL BY 6.7585 mm**. *** *** AND **THE REPO's OWN
    # *** *** `v29_m3508_keep_feasible.md` SAYS **THE WALL MUST GO TO
    # *** *** r 134.760** -- *** WHICH IS **A CLEARANCE OF **0.0015 mm***, *** AND
    # *** *** **THAT IS NOT **A CLEARANCE**, *** THAT IS **A FIT**. *** *** SEE
    # *** *** [[the-m3508-pierces-the-v27s-chamber-wall]].
    # *** (2026-12-05) *** AND **THE USER DECIDED** (*** 2026-12-05 ***) **TO
    # *** *** MOVE THE WALL TO r 138.0 mm**, *** WHICH **LEAVES 3.2415 mm** OF
    # *** *** CLEARANCE -- *** AND **NOT **THE REPO's OWN PROPOSAL OF
    # *** *** r 134.760**, *** WHICH LEAVES 0.0015 mm (*** THAT IS **A FIT**,
    # *** *** NOT **A CLEARANCE** ***). *** *** AND **THE CHECK BELOW IS NOW
    # *** *** ABOUT **THE DECIDED WALL**, *** NOT **THE SUPERSEDED ONE**.
    _extent = _r_motor_axis + _r_case
    _pierce = _extent - CHAMBER_INNER_R_DECIDED
    _clearance = -_pierce
    add("*** THE M3508's BODY MUST FIT **THE DECIDED** CHAMBER: *** the "
        "motor's axis is at r %.4f mm and the casing is r %.3f mm, so the "
        "casing's outer extent is r %.4f mm, and the DECIDED wall (moved "
        "from r %.1f mm to r %.1f mm) must clear it"
        % (_r_motor_axis, _r_case, _extent, CHAMBER_INNER_R,
           CHAMBER_INNER_R_DECIDED),
        "the casing clears the decided wall by at least 1.0 mm",
        "the casing clears the decided wall by %.4f mm" % _clearance,
        _clearance >= 1.0)

    # ---- (4b) AND THE REPO's OWN BOOLEAN MUST AGREE -----------------
    # *** AND **THIS IS **THE CROSS-VALIDATION**: *** THE REPO's
    # *** `_v29_m3508_mounting.json` RAN **AN OCC BOOLEAN** AGAINST **THE
    # *** *** OFFICIAL M3508 STEP** AT **A RANGE OF WALL RADII**, *** AND **IT
    # *** *** MEASURED **A HIT OF 4810.64 mm³ AT r 128.0** *** AND **ZERO AT
    # *** *** r 134.76**. *** *** AND **THAT IS **AN INDEPENDENT CONFIRMATION
    # *** *** OF **THE ARITHMETIC ABOVE** -- *** **ONE IS A BOOLEAN AGAINST
    # *** *** **THE REAL SOLID**, *** THE OTHER IS **A SUM OF TWO RADII**. *** *
    # *** *** *** AND **A CHECK THAT STANDS ON **ONE** MEASUREMENT IS A CHECK
    # *** *** *** THAT BREAKS WHEN THE MEASUREMENT IS WRONG**. *** *** SEE
    # *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
    _mount_p = HERE / "_v29_m3508_mounting.json"
    _agree = None
    if _mount_p.exists():
        _rows = json.loads(_mount_p.read_text(encoding="utf-8"))["the_radial"]
        _at_128 = [r for r in _rows if abs(r["the_inner_r"] - 128.0) < 1e-9]
        _at_134 = [r for r in _rows if abs(r["the_inner_r"] - 134.76) < 1e-9]
        if _at_128 and _at_134:
            _agree = (_at_128[0]["the_hit_mm3"] > 0.0
                      and _at_134[0]["the_hit_mm3"] == 0.0)
    add("*** THE CROSS-VALIDATION: *** the repo's own OCC boolean against "
        "the OFFICIAL M3508 STEP must agree -- a hit at the r 128.0 wall "
        "and none at the r 134.76 wall",
        "the boolean hit at r 128.0 and cleared at r 134.76",
        "the boolean data is %s"
        % ("missing" if _agree is None
           else ("consistent" if _agree else "INCONSISTENT")),
        bool(_agree))

    # ---- (5) THE NEGATIVE CONTROL: THE M2006 ------------------------
    add("*** THE M2006 -- THE MOTOR THIS SWAP REPLACES -- must FAIL at the "
        "V27's own spool: the M2006's %.2f N.m cannot develop the %.3f N.m "
        "the spool needs, so the swap is REQUIRED and not merely convenient"
        % (_t_m2006, _torque_at_v27),
        "the M2006's %.2f N.m must be BELOW the required %.3f N.m"
        % (_t_m2006, _torque_at_v27),
        "the M2006's %.2f N.m against the required %.3f N.m"
        % (_t_m2006, _torque_at_v27),
        _t_m2006 < _torque_at_v27)

    # ---- (6) THE ESC MUST BE ABLE TO DRIVE THE MOTOR ----------------
    # *** AND **THE V27's ELECTRONICS USE THE **C610**, *** AND **A C610
    # *** *** CANNOT DRIVE AN M3508** (*** THE PROJECT's OWN
    # *** *** `V29电气架构.md`: *** "C610 只能连接 M2006，C620 只能连接 M3508"
    # *** *** ) -- *** AND **THAT IS **A THIRD BLOCKER**, *** AND **IT IS
    # *** *** NOT A MECHANICAL ONE**. *** *** SEE
    # *** *** [[the-c610-cannot-drive-an-m3508]].
    # *** (2026-12-05) *** AND **THE USER DECIDED** (*** 2026-12-05 ***) **TO
    # *** *** SWAP THE ESC TOO**, *** AND **THE V30's MACHINE CONTRACT CARRIES
    # *** *** IT** (*** SEE `v30_machine_contract.py` ***) -- *** AND **THE
    # *** *** C620 IS **1.83x** THE C610's VOLUME (*** 8 030 -> 14 657 mm³ ***),
    # *** *** **NOT **THE 5.2x** THAT **THE RISK DOCUMENT** CLAIMED (*** THAT
    # *** *** CAME FROM **A C610 ENVELOPE THIS ASSEMBLY DOES NOT USE** ***).
    import v30_machine_contract as mc
    _c = mc.the_v30_machine_contract()
    _esc = _c["drive"]["esc_model"]
    add("*** THE ESC MUST BE ABLE TO DRIVE THE MOTOR: *** the V27's "
        "electronics carry the C610, and a C610 cannot drive an M3508 -- so "
        "the swap needs the C620, and the DECIDED contract carries it"
        % (),
        "the ESC must be the C620",
        "the ESC is the %s" % _esc,
        "C620" in _esc)

    # ---- (7) THE CHAMBER's WALL MUST BE A CONTRACT NUMBER -----------
    # *** AND **IT IS NOT**: *** 128.0 IS **A LITERAL IN THE CAD**
    # *** (`drive_and_base.py`), *** AND **NOTHING IN `parameters.json`
    # *** *** SAYS SO**. *** *** AND **THE M3508 SWAP **CHANGES** THAT WALL
    # *** *** (*** TO r **134.760** ***), *** AND **A SWAP THAT MOVES **A
    # *** *** WALL** MUST **PUT THE WALL IN THE CONTRACT**, *** OR **THE
    # *** *** NEXT CHANGE MAKES **THE SAME MISTAKE AGAIN**. *** *** SEE
    # *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    # *** (2026-12-05) *** AND **THE USER DECIDED** (*** 2026-12-05 ***) **TO
    # *** *** MOVE THE WALL TO r 138.0 mm**, *** AND **THE V30's MACHINE
    # *** *** CONTRACT CARRIES IT** -- *** AND **IT IS **AN OVERLAY** ON **THE
    # *** *** V27's** (*** WHICH MUST NOT BE EDITED ***). *** *** AND **THE
    # *** *** V27's OWN CONTRACT STILL DOES NOT CARRY IT**, *** AND **THAT IS
    # *** *** CORRECT**: *** THE WALL IS **THE V27's**, *** AND **THE V30's
    # *** *** WALL IS **THE V30's**. *** *** SEE
    # *** *** [[a-superseded-artefact-is-void-not-deleted]].
    _wall_in_contract = None
    for _k in ("chamber_inner_radius_mm", "motor_chamber_inner_radius_mm",
               "motor_chamber_wall_inner_mm"):
        if _k in integ:
            _wall_in_contract = integ[_k]
    _wall_new = _c["integration"]["chamber_inner_radius_mm"]
    add("*** THE CHAMBER's INNER WALL MUST BE IN **THE V30's** CONTRACT: *** "
        "in the V27's it is a LITERAL in `drive_and_base.py`, and the M3508 "
        "swap moves it to r %.1f mm -- so it must be a CONTRACT NUMBER, or "
        "the next change makes the same mistake again" % CHAMBER_INNER_R_DECIDED,
        "the v30's contract carries the wall at r %.1f mm"
        % CHAMBER_INNER_R_DECIDED,
        "the v30's contract carries it at r %.1f mm" % _wall_new,
        abs(_wall_new - CHAMBER_INNER_R_DECIDED) < 1e-9)

    # ---- (8) THE CORD MUST REACH THE ARM's FIRST CABLE HOLE ---------
    # *** AND **THE V27's ROOT RECEIVER TAKES THE CORD AT r 55.0 mm** (*** IN
    # *** *** ITS CAPTURE BLOCKS' Ø0.80 BORES, FROM r 64 TO r 86 ***), *** AND
    # *** *** THE V30's ROOT DRUM's CABLE HOLE IS AT **r 1.6178 mm** -- *** SO
    # *** *** **53.4 mm** OF RADIUS **MUST BE CROSSED** *** INSIDE THE ROOT
    # *** *** RECEIVER**, *** AND **THE RECEIVER IS **A SEPARATE PART**. *** ***
    # *** *** SEE [[the-root-receiver-load-path-and-m03-deck-flaw]].
    _cross = _entry_r - _hole_r
    # *** AND **THE RECEIVER's OWN BORE** IS **Ø0.80** (*** `root_quick_change.py`
    # *** *** `_cylinder_between(route_radius, r 64, r 86)` ***), *** AND **THE
    # *** *** CORD IS **Ø0.5**, *** SO **THE BORE's RADIAL CLEARANCE IS
    # *** *** **0.15 mm** -- *** AND **THE CORD MUST ALSO PASS **THE ARM's
    # *** *** OWN HOLE** (*** r **1.6178 mm**, *** Ø **3.2357 mm** ***), *** AND
    # *** *** **THE TIGHTER OF THE TWO GOVERNS**.
    _bore_r = 0.40
    _bore_clear = _bore_r - _cord_dia / 2.0
    _arm_hole_clear = _hole_r - _cord_dia / 2.0
    _gov = min(_bore_clear, _arm_hole_clear)
    add("*** THE CORD's PATH MUST FIT ITS BORES: *** the receiver's capture "
        "bore is Ø%.2f (a clearance of %.3f mm) and the arm's root hole is "
        "Ø%.4f (a clearance of %.3f mm), and the tighter one governs"
        % (_bore_r * 2, _bore_clear, _hole_r * 2, _arm_hole_clear),
        "the governing clearance is >= 0",
        "the governing clearance is %.3f mm (the %s)"
        % (_gov, "receiver's bore" if _bore_clear < _arm_hole_clear
           else "arm's hole"),
        _gov >= 0.0)

    # ---- (9) AND THE CROSSING MUST RESPECT THE CORD's BEND RADIUS ----
    import v30_rope as rp
    _min_turn = _cross / 2.0
    add("*** THE ROOT's REDIRECTION MUST RESPECT THE CORD's BEND RADIUS: "
        "*** a turn that crosses d of radius has a minimum radius of d/2, "
        "which must be >= the %.1f mm cord's %.2f mm"
        % (_cord_dia, rp.the_min_bend_radius_mm()),
        "the turn's minimum radius %.2f mm >= the cord's %.2f mm"
        % (_min_turn, rp.the_min_bend_radius_mm()),
        "the turn's minimum radius is %.2f mm against the cord's %.2f mm"
        % (_min_turn, rp.the_min_bend_radius_mm()),
        _min_turn >= rp.the_min_bend_radius_mm())

    # ---- (10) THE SPOOL MUST HOLD THE CORD's TAKE-UP ----------------
    # *** AND **THE TAKE-UP IS **TINY**: *** A FULL CURL TAKES UP **ONLY
    # *** **1.671 mm** (*** THE CHORD's SHORTFALL ***), *** AND **THE V29's
    # *** *** BUILT SPOOL HOLDS **3** WHOLE WRAPS **OF 282.74 mm**. *** *** AND
    # *** *** **THE SPOOL IS NOT A CONSTRAINT AT ALL**. *** *** SEE
    # *** *** [[the-reel-radius-is-not-the-moment-arm]].
    import _v30_design3 as dz
    _lf = dz.the_l_free_of(st)
    _th = math.radians(vconst.DTHETA_AUTHOR)
    _arc = sum(_lf)
    _chord = sum(2.0 * (_lf[j] / _th) * math.sin(_th / 2.0)
                 for j in range(len(_lf)))
    _takeup = _arc - _chord
    _wraps = 3
    _capacity = 2.0 * math.pi * vconst.SPOOL_R * _wraps
    add("*** THE SPOOL MUST HOLD THE CORD's TAKE-UP: *** a full curl takes "
        "up %.3f mm, and the built spool holds %.1f mm of cord in %d whole "
        "wraps -- so the spool is not the constraint" % (_takeup, _capacity,
                                                         _wraps),
        "the spool holds %.1f mm of cord, which is >= the %.3f mm take-up"
        % (_capacity, _takeup),
        "the spool holds %.1f mm and the take-up is %.3f mm"
        % (_capacity, _takeup),
        _capacity >= _takeup)

    # ---- (11) THE NEGATIVE CONTROL, THE SECOND FORM ----------------
    # *** (2026-12-05) *** AND **THE FIRST VERSION OF THIS PROSE WAS
    # *** *** **STALE**: *** IT CARRIED **THE MARGIN 1.096**, *** WHICH WAS
    # *** *** **THE MARGIN AT THE **V23's** REEL** (*** r **6.5** ***), *** AND
    # *** *** **THE V27's SPOOL IS **r 10.25** ***, *** SO **THE MARGIN HERE
    # *** *** **IS 0.695** -- *** AND **THAT CHANGES THE CLAIM**: *** AT THE
    # *** *** V27's OWN SPOOL **THE M2006 FAILS EVEN **THE BARE TEST** (***
    # *** *** **0.695 < 1** ***), *** NOT **ONLY THE FLOOR**. *** *** AND
    # *** *** **THE "IT PASSES THE BARE TEST BUT FAILS THE FLOOR" CASE IS
    # *** *** **REAL, BUT IT IS **THE V23's** CASE**, *** NOT THE V27's**. ***
    # *** *** SEE [[a-negative-control-can-be-structurally-incapable-of-firing]].
    _ctrl_margin = _t_m2006 / _torque_at_v27
    add("*** THE NEGATIVE CONTROL, THE SECOND FORM: *** the M2006 at the "
        "V27's own spool has a margin of %.3f, so it fails EVEN THE BARE "
        "TEST (1.0), let alone the project's robustness floor of %.2f -- so "
        "the M3508 swap is REQUIRED at this spool" % (_ctrl_margin, MARGIN),
        "the M2006's margin %.3f at the V27's spool is BELOW 1.0"
        % _ctrl_margin,
        "the M2006's margin %.3f against 1.0 and the floor %.2f"
        % (_ctrl_margin, MARGIN),
        _ctrl_margin < 1.0)

    # ---- (12) THE NEGATIVE CONTROL, THE THIRD FORM ------------------
    # *** AND **THE PIERCE CHECK** MUST REJECT **A PIERCE**: *** IF THE
    # *** *** CHECK PASSED **THE CURRENT** CHAMBER, *** IT WOULD ACCEPT **A
    # *** *** MOTOR THAT DOES NOT FIT**. *** *** AND **THE CONTROL PULLS
    # *** *** THE WALL BACK TO **THE REPO's OWN PROPOSAL**, *** WHICH MUST BE
    # *** *** ACCEPTED. *** *** SEE
    # *** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
    _wall_at_134760 = 134.760
    _pierce_at_new = _extent - _wall_at_134760
    add("*** THE NEGATIVE CONTROL, THE THIRD FORM: *** the repo's own "
        "proposal (a wall at r %.3f) must be ACCEPTED by the pierce check "
        "-- otherwise the check rejects the fix and cannot guide it"
        % _wall_at_134760,
        "the casing clears the proposed wall by %.4f mm"
        % (-_pierce_at_new),
        "the casing clears it by %.4f mm" % (-_pierce_at_new),
        _pierce_at_new <= 0.0)

    artefact = ck.the_artefact(notes, **{
        "the_hardware_file": str(V27),
        "the_motor_axis_radius_mm": _r_motor_axis,
        "the_m3508_case_radius_mm": _r_case,
        "the_chamber_inner_radius_mm": CHAMBER_INNER_R,
        "the_casing_outer_extent_mm": _extent,
        "the_pierce_mm": _pierce,
        "the_spool_radius_v27_mm": _r_spool,
        "the_spool_radius_built_mm": vconst.SPOOL_R,
        "the_root_tension_N": t_root,
        "the_torque_at_the_v27_spool_Nm": _torque_at_v27,
        "the_takeup_mm": _takeup,
        "the_root_radial_crossing_mm": _cross,
        "the_ok": all(x["the_pass"] for x in notes),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_m3508_integration.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_m3508_integration.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

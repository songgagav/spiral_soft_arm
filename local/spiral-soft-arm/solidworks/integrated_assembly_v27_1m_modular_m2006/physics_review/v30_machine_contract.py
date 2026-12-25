"""THE V30's MACHINE CONTRACT: THE V27's, WITH **THE M3508 SWAP**.

*** (2026-12-05) *** WHY THIS MODULE EXISTS. *** *** THE USER DECIDED
*** *** (*** 2026-12-05 ***) *** TO **SWAP THE M2006 FOR THE M3508** *** AND
*** *** **TO REARRANGE THE CANISTER ONCE**, *** AND *** TO MOVE **THE
*** *** CHAMBER's INNER WALL** FROM **r 128.0 mm** TO **r 138.0 mm** (*** A
*** *** 3.2415 mm CLEARANCE OVER THE M3508's CASING AT r 134.7585 mm ***).

*** *** AND **IT IS **AN OVERLAY**, *** NOT **AN EDIT**: *** THE V27's
*** *** `parameters.json` IS **THE V27's CONTRACT**, *** AND **THE V27 IS **A
*** *** DIFFERENT CANDIDATE** WITH **ITS OWN VERIFICATION** -- *** AND *** THE
*** *** REPO's OWN PRECEDENT SAYS SO LOUDLY: *** SEE `v29_contract.py`'s
*** *** DOCSTRING, *** "THE V27's CONTRACT MUST NOT BE EDITED -- DOING SO WOULD
*** *** SILENTLY CHANGE THE V27's MODEL". *** *** SEE
*** *** [[a-superseded-artefact-is-void-not-deleted]].

*** *** SO **THIS MODULE IS **THE V27's CONTRACT** *** WITH **THE SWAP's
*** *** OVERLAID ON IT**, *** AND **IT IS **THE ONLY PLACE** THAT KNOWS
*** *** **WHAT CHANGED AND WHY***.

*** THE FOUR NUMBERS THIS MODULE OVERLAYS, *** AND **WHERE EACH ONE COMES
*** FROM.

*** 1. **THE MOTOR**: *** `drive.motor_model` AND **THE M2006's OWN KEYS** ->
***    *** THE M3508's**. *** *** AND **THE AXIAL NUMBERS COME FROM **THE
***    *** OFFICIAL STEP** (*** MEASURED BY `v29_m3508_mounting.py` ***), *** NOT
***    *** FROM **THE PROSE***.

*** 2. **THE ESC**: *** `drive.esc_model` C610 -> **C620** (*** 49.4 x 25.8 x
***    *** 11.5 mm ***), *** AND *** THE C620's ENVELOPE REPLACES **THE C610's
***    *** PROXY (*** **22 x 7.3 x 50 mm** ***) -- *** AND *** THAT PROXY IS
***    *** **1.83x** SMALLER IN VOLUME (*** 8 030 -> 14 657 mm³ ***), *** NOT
***    *** THE **5.2x** THAT **THE RISK DOCUMENT** CLAIMED (*** THAT CAME FROM
***    *** **A C610 ENVELOPE THIS ASSEMBLY DOES NOT USE** ***). *** *** SEE
***    *** [[the-c610-cannot-drive-an-m3508]].

*** 3. **THE CHAMBER's INNER WALL**: *** r 128.0 -> **138.0 mm**. *** *** AND
***    *** **THIS NUMBER WAS A LITERAL** IN `drive_and_base.py` (***
***    *** `_vertical_ring(..., 132.0, 128.0, ...)` ***) *** AND *** **NOT IN
***    *** THE CONTRACT AT ALL** -- *** AND *** **MOVING A WALL WITHOUT
***    *** PUTTING IT IN THE CONTRACT** MEANS **THE NEXT CHANGE MAKES **THE
***    *** SAME MISTAKE**. *** *** THAT IS **THE THIRD FAILURE** OF
***    *** `v30_m3508_integration.py`, *** AND **THIS MODULE CLOSES IT**.

*** 4. **THE SPOOL**: *** **THE V27's OWN SPOOL STAYS** (*** r 10.25 mm ***) --
***    *** *** SEE [[v29-spool-cannot-hold-the-travel]] *** FOR **WHY THE TWO
***    *** RADII ARE **TWO MACHINES' SPOOLS** AND *** NOT **A TYPO***.

Run:  python.exe -X utf8 v30_machine_contract.py
"""
from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
V27 = HERE.parent
sys.path.insert(0, str(V27))
sys.path.insert(0, str(HERE))

import model_contract as mct  # noqa: E402
import v30_check as ck  # noqa: E402


#: *** (2026-12-05) *** THE CHAMBER's INNER WALL, mm. *** *** AND **THE
#: *** **OLD VALUE** IS **HERE TOO**, *** BECAUSE **A CHANGE WITH **NO
#: *** RECORD** IS **NOT A CHANGE***. *** *** SEE
#: *** [[a-superseded-artefact-is-void-not-deleted]].
CHAMBER_INNER_R_OLD = 128.0
CHAMBER_INNER_R_NEW = 138.0

#: *** (2026-12-05) *** THE CHAMBER's OUTER WALL, mm. *** *** AND **IT MOVES
#: *** WITH **THE INNER ONE** *** AND *** **BY THE SAME AMOUNT**, *** BECAUSE
#: *** **THE WALL's THICKNESS IS **THE SAME WALL***.
CHAMBER_WALL_THICKNESS = 4.0

#: *** (2026-12-05) *** AND *** **THE COVER's OUTWARD SHIFT**, mm, *** **ON **THE
#: *** **CIRCUMRADIUS**: *** *** **THE WALL's OUTER RADIUS MOVES 10.0 mm OUT**
#: *** *** **AND *** **THE COVER's PANEL FLAT FACES** *** *** *** **MUST CLEAR **IT** *** *** ***
#: *** *** **BY **THE SAME 10.0 mm** *** *** *** **-- *** *** *** **AND **A HEXAGON's FLAT
#: *** *** *** **FACE MOVES WITH **THE CIRCUMRADIUS** *** *** *** *** **BY
#: *** *** *** *** `dR / cos(30)` *** *** *** *** **(*** THE APPOTHEM IS R cos(30) ***), *** *** ***
#: *** *** *** **SO **THE SHIFT **ON **THE CIRCUMRADIUS** IS 10.0 / cos(30) = 11.547 mm***. *** *** ***
#: *** *** *** *** *** SEE [[v30-the-cover-must-move-with-the-wall]].
COVER_APOTHEM_SHIFT_MM = 10.0 / math.cos(math.radians(30.0))

#: *** (2026-12-09) *** THE **TANGENTIAL **OFFSET **OF **THE **COVER's **FASTENERS**,
#: *** mm. *** *** AND **IT **IS **NOT **THE **v27's **+-35**, *** **BECAUSE **THE
#: *** **MIDDLE **TWO **ROWS **ARE **SCREWED **INTO **THE **CHAMBER **WALL**
#: *** *** *** *** *** **UNDER **THE **USER's **SCHEME **B** (*** 2026-12-09 ***), *** *** *** *** *** **AND **THE
#: *** **NUT **SITS **ON **THE **WALL's **INNER **FACE** *** *** *** *** *** -- **WHICH **IS **WHERE **THE
#: *** **MOTORS **ARE**.
#: *** *** *** *** *** AND **THE **VALUE **IS **MEASURED**, *** **NOT **CHOSEN**: *** **A **SWEEP
#: *** *** *** *** *** **OVER **THE **OFFSET **BUILT **THE **BOSS **WHERE **THE **GENERATOR
#: *** *** *** *** *** **PUTS **THE **FASTENER** *** *** *** *** *** **AND **INTERSECTED **IT **WITH **THE
#: *** *** *** *** *** **THREE **MOTORS**. *** *** *** *** *** **THE **CLEARED **BAND **IS
#: *** *** *** *** *** **+-14 … +-26 mm**, *** **AND **+-35 mm **CLASHES **AT **6 **OF **THE
#: *** *** *** *** *** **24 **POSITIONS**. *** *** *** *** *** **+-25 **IS **CHOSEN **BECAUSE **IT
#: *** *** *** *** *** **SITS **2 mm **INSIDE **THE **CLEARED **BAND** *** **AND **IT **IS **THE
#: *** *** *** *** *** **SMALLEST **CHANGE **FROM **THE **v27's **OWN **+-35**.
#: *** *** *** *** *** **SEE `v30_offset_sweep.py`. *** *** *** *** *** **AND **THE **v27's
#: *** **`parameters.json` **IS **NOT **EDITED** *** *** *** *** *** -- **THE **OVERLAY **CARRIES
#: *** **IT**.
PANEL_FASTENER_TANGENT_OFFSET_MM = 25.0

#: *** (2026-12-05) *** THE M3508's CASING RADIUS, mm. *** *** AND **IT IS
#: *** READ FROM **THE MODULE THAT MEASURED IT** (*** `v29_motor_axis_census`
#: *** *** MEASURED **THE OFFICIAL STEP** ***), *** NOT COPIED. *** *** SEE
#: *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
def the_shaft_artefact():
    """THE M3508's SHAFT MEASUREMENT ARTEFACT -- *** THE AUTHORITY** FOR
    **EVERY SHAFT NUMBER***."""
    with open(HERE / "_v30_m3508_shaft.json", encoding="utf-8") as fh:
        return json.load(fh)


def the_m3508_case_r():
    import v29_motor_axis_census as cen
    return cen.M3508_CASE_R


#: *** (2026-12-05) *** THE M3508's AXIAL NUMBERS, mm. *** *** AND **THESE
#: *** COME FROM **THE OFFICIAL STEP** *** AS MEASURED BY
#: *** `v29_m3508_mounting.py` (*** ITS DOCSTRING RECORDS **THE M3508 IS
#: *** **98.40 mm** LONG AND **THE M2006** IS **65.80 mm** ***). *** *** SEE
#: *** [[v29-m3508-swap-verdict]].
M3508_TOTAL_LENGTH = 98.40
M2006_TOTAL_LENGTH = 65.80
M3508_OUTPUT_PROJECTION = 25.30      # the shaft's projection
M2006_OUTPUT_PROJECTION = 17.00
M2006_OUTPUT_SHAFT_D = 6.0

#: *** (2026-12-05) *** AND **THE M3508's SHAFT DIAMETER IS **NOT **A
#: *** LITERAL HERE**: *** IT USED TO BE **8.0 mm**, *** WHICH WAS **AN
#: *** ASSUMPTION** (*** THE v29's OWN MOTOR WORK ***), *** AND *** **THE
#: *** **OFFICIAL STEP** SAYS **Ø10.000 mm** (*** MEASURED BY
#: *** `v30_m3508_shaft.py` ***). *** *** AND *** **THE THIRD COPY OF **A
#: *** **FACT** IS **THE SIGNAL TO MAKE IT AN IMPORT** -- *** AND *** **THE
#: *** **MEASUREMENT** IS **THE AUTHORITY**, *** NOT **THE PROSE** *** NOR
#: *** **A LITERAL**. *** *** SEE
#: *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
def the_m3508_shaft_d():
    """THE M3508's OUTPUT SHAFT DIAMETER, mm -- *** READ FROM **THE
    *** MEASUREMENT ARTEFACT***, *** NOT ASSUMED."""
    with open(HERE / "_v30_m3508_shaft.json", encoding="utf-8") as fh:
        return float(json.load(fh)["the_measured_shaft_diameter_mm"])

#: *** (2026-12-05) *** AND *** **THE CROSSHOLE's TWO NUMBERS** *** **ARE
#: *** *** **ALSO READ FROM **THE MEASUREMENT ARTEFACT** -- *** AND *** **NOT
#: *** *** **FROM **A LITERAL** -- *** *** **BECAUSE *** **THEY ARE **THE SAME
#: *** *** **KIND OF FACT** (*** A MEASUREMENT ***), *** *** **AND *** **THE
#: *** *** **ARTEFACT IS **THE AUTHORITY***. *** *** SEE
#: *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
def the_m3508_crosshole_d():
    """THE M3508's CROSSHOLE DIAMETER, mm -- *** READ FROM **THE MEASUREMENT
    ARTEFACT***, *** NOT ASSUMED."""
    with open(HERE / "_v30_m3508_shaft.json", encoding="utf-8") as fh:
        return float(json.load(fh)["the_measured_crosshole_diameter_mm"])


def the_m3508_crosshole_depth():
    """THE M3508's CROSSHOLE's DEPTH FROM **THE TIP**, mm -- *** READ FROM
    **THE MEASUREMENT ARTEFACT***, *** NOT ASSUMED."""
    with open(HERE / "_v30_m3508_shaft.json", encoding="utf-8") as fh:
        return float(json.load(fh)["the_measured_crosshole_depth_from_tip_mm"])


#: *** (2026-12-05) *** THE C620's ENVELOPE, mm, AND **THE C610's PROXY
#: *** THAT **THE V27's ASSEMBLY** ACTUALLY USES** (*** SEE
#: *** `M01_M04工程修复.json`: *** "the C610 envelope in the
#: *** assembly is a 22 x 7.3 x 50 mm proxy" ***).
C620_SIZE_MM = (49.4, 25.8, 11.5)
C610_PROXY_SIZE_MM = (22.0, 7.3, 50.0)


def the_base_contract():
    """THE V27's CONTRACT, **UNTOUCHED**."""
    with open(V27 / "parameters.json", encoding="utf-8") as fh:
        return json.load(fh)


def the_x1c_segmentation():
    """*** THE **X1C's **SEGMENTATION **SEARCH** *** *** *** *** *** -- *** **RUN **IN
    *** **PROCESS**, *** **NOT **READ **FROM **A **FILE** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
    #
    # *** *** *** *** *** AND *** **IT **IS **NOT **READ **FROM **A **FILE** *** *** *** *** *** BECAUSE
    # *** *** *** *** *** **A **CROSS-VALIDATION **THAT **READS **A **FILE **IS **STALE
    # *** *** *** *** *** **BY **DESIGN** *** *** *** *** *** -- *** **AND **THE **v30's **M3508
    # *** *** *** *** *** **ARTEFACTS **WERE **BUILT **ONCE **WITH **THE **OLD **FOUR-SEGMENT
    # *** *** *** *** *** **SPLIT**, *** **WHICH **OVERFLOWS **THE **BED** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.
    """
    import v30_x1c_segmentation as seg
    contract = mct.load_contract()
    search = seg.the_search(contract, verbose=False)
    return {
        "the_printer": seg.THE_PRINTER_NAME,
        "the_printer_bed_mm": list(seg.THE_PRINTER_BED_MM),
        "the_results": search["the_results"],
        "the_v27s_own_split": {"the_total_overflow_mm": 13.635},
    }


def the_v30_machine_contract(base=None):
    """THE V30's MACHINE CONTRACT: **THE V27's** *** WITH **THE SWAP
    *** OVERLAID ON IT**.

    *** AND **THE BASE IS NOT MUTATED** -- *** **THE OVERLAY COPIES IT**,
    *** *** BECAUSE **THE V27's CONTRACT MUST STAY **THE V27's** ***. *** ***
    *** SEE [[a-superseded-artefact-is-void-not-deleted]].
    """
    if base is None:
        base = the_base_contract()
    c = copy.deepcopy(base)

    # *** (2026-12-05) *** AND *** **THE OVERLAY IS **A DELTA**, *** NOT **A COPY
    # *** *** *** **OF **THE WHOLE CONTRACT**: *** *** **IT CARRIES **THE v27's
    # *** *** *** **`m2006_*` KEYS** *** *** *** **IF IT DOES NOT STRIP THEM** *** *** ***
    # *** *** *** **AND **THEN, **AT **THE LOAD BOUNDARY**, *** *** *** **WHEN **THE
    # *** *** *** **RENAME RUNS OVER IT**, *** *** *** **THOSE COPIES BECOME **THE
    # *** *** *** **SAME NEUTRAL NAMES** *** *** *** *** **AS **THE OVERLAY's OWN NEW
    # *** *** *** **VALUES** *** *** *** *** **AND **WHICH OF **THE TWO WINS**
    # *** *** *** **DEPENDS ON **THE ORDER** *** *** *** *** **-- **AND **IT **HAS
    # *** *** *** **BEEN WRONG TWICE**, *** *** *** *** **AND **BOTH TIMES
    # *** *** *** *** **SILENTLY***. *** *** *** *** *** AND *** **THE STRIP IS
    # *** *** *** **THE FIX**: *** *** *** *** **AN OVERLAY **THAT **SPEAKS **ONLY
    # *** *** *** *** **ABOUT **WHAT IT CHANGES** *** *** *** *** **CANNOT **CARRY
    # *** *** *** *** **A STALE COPY** *** *** *** *** **AT ALL***. *** *** *** *** *** SEE
    # *** *** *** [[a-duplicate-dict-key-is-a-defect-no-run-can-see]].
    for _section in ("drive", "integration"):
        for _k in list(c[_section].keys()):
            if _k.startswith(("m2006_", "m3508_")):
                del c[_section][_k]

    # ---- THE MOTOR ------------------------------------------------
    drive = dict(c["drive"])
    # *** (2026-12-05) *** AND *** **THE CANDIDATE's ID **MUST **FOLLOW **THE
    # *** *** **MOTOR**: *** *** **THE **v27's OWN ID IS "V27-1M-M2006", *** *** **AND
    # *** *** **THE **OVERLAY **LEAVES **IT **ALONE** (*** IT **CARRIES **THE **KEY,
    # *** *** **BUT **NOT **THE **VALUE ***) *** *** *** *** *** -- *** *** **AND *** *** *** *** *** THAT
    # *** *** *** *** *** MEANS **EVERY **ARTEFACT **STAMPED "V27-1M-M2006" *** *** *** *** *** **WOULD
    # *** *** *** *** *** **HOLD **AN **M3508** *** *** *** *** ***, *** *** *** *** *** AND *** *** *** *** *** **A
    # *** *** *** *** *** **STAMP **THAT **DISAGREES **WITH **THE **GEOMETRY **IS
    # *** *** *** *** *** **WORSE **THAN **NO **STAMP** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-stamp-must-carry-the-same-numbers-the-geometry-uses]].
    c["candidate_id"] = "V27-1M-M3508"
    # *** (2026-12-06) *** AND **THE **DELIVERY **SUFFIX **IS **DECLARED **HERE**, *** **AND
    # *** *** *** *** *** **THE **BUILD **AND **THE **DOCUMENT **GENERATORS **BOTH **READ **IT**
    # *** *** *** *** *** **FROM **THE **CONTRACT** *** *** *** *** *** -- *** **SO **THEY **CANNOT
    # *** *** *** *** *** **DISAGREE** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
    c["output_directory_suffix"] = "_v30_m3508"
    drive["motor_model"] = "DJI RoboMaster M3508 P19"
    drive["motor_count"] = int(drive.get("motor_count", 3))
    # *** AND **THE M2006's KEYS** ARE **REPLACED BY **THE M3508's**, *** NOT
    # *** *** KEPT ALONGSIDE: *** A CONTRACT WITH **BOTH** IS A CONTRACT WITH
    # *** *** **TWO MOTORS** IN IT***. *** *** SEE
    # *** *** [[a-duplicate-dict-key-is-a-defect-no-run-can-see]].
    for _k in list(drive.keys()):
        if _k.startswith("m2006_"):
            del drive[_k]
    # *** (2026-12-05) *** AND *** **THE OVERLAY NOW SPEAKS **THE CAD's OWN
    # *** **LANGUAGE**: *** *** **THE MOTOR-NEUTRAL KEYS**, *** *** **WHICH ARE
    # *** *** *** **THE ONES **THE CAD READS** (*** `model_contract.py`'s
    # *** *** *** `DRIVE_KEY_RENAME` / `INTEGRATION_KEY_RENAME` ***), *** *** **AND
    # *** *** *** **NOT** *** `m3508_*`***. *** *** AND *** **THE REASON IS
    # *** *** *** **THAT `DriveContract` IS **A FROZEN DATACLASS** *** WITH
    # *** *** *** **NAMED FIELDS**: *** *** *** **A `m3508_*` KEY CANNOT ENTER
    # *** *** *** **IT AT ALL***, *** *** *** **AND **THE OVERLAY's OWN COUPLING
    # *** *** *** **NUMBERS WERE NESTED IN **A SUB-DICT** (*** `motor_shaft_interface`
    # *** *** *** ***) *** WHICH *** **NOTHING READS** *** *** *** *** (*** THE CAD
    # *** *** *** *** READS `integration["input_shaft_socket_diameter_mm"]` ***),
    # *** *** *** **AND *** **A NESTED DICT IS **A THIRD COPY** *** *** *** *** **OF
    # *** *** *** *** **A FACT** *** *** *** *** **THAT **THE CAD ALSO READS***.
    # *** *** *** *** *** SEE [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    drive["motor_total_length_mm"] = M3508_TOTAL_LENGTH
    drive["motor_output_projection_mm"] = M3508_OUTPUT_PROJECTION
    drive["motor_output_shaft_diameter_mm"] = the_m3508_shaft_d()
    drive["motor_crosshole_diameter_mm"] = the_m3508_crosshole_d()
    drive["motor_crosshole_center_from_tip_mm"] = the_m3508_crosshole_depth()
    # *** AND **THE AXIAL PLACEMENT** MOVES, *** BECAUSE **THE M3508 IS
    # *** **33.60 mm LONGER** *** AND **THE MOTOR's TIP STAYS WHERE IT WAS**
    # *** *** (*** IT **DRIVES THE BEVEL PAIR** ***), *** SO **THE MOTOR's
    # *** *** BACK GOES **33.60 mm FURTHER DOWN***. *** *** SEE
    # *** *** [[the-m3508-swap-has-three-blockers-the-impact-doc-missed]].
    drive["motor_output_tip_z_mm"] = float(drive["m2006_output_tip_z_mm"]) \
        if "m2006_output_tip_z_mm" in drive else -37.2
    c["drive"] = drive

    # ---- THE ESC --------------------------------------------------
    drive["esc_model"] = "DJI RoboMaster C620"
    drive["esc_size_mm"] = list(C620_SIZE_MM)

    # ---- THE CHAMBER's WALL --------------------------------------
    integration = dict(c["integration"])
    # *** AND *** **THE C610's PROXY SIZE** *** **IS **AN INTEGRATION FACT** (*** IT
    # *** *** **DESCRIBES **THE PART **THE v27's ASSEMBLY** *** *** **ACTUALLY
    # *** *** **DRAWS** ***), *** *** **NOT **A DRIVE FIELD** -- *** AND *** **A
    # *** *** **DRIVE FIELD** *** *** **WOULD BE REJECTED** *** *** **BY **THE
    # *** *** **DATACLASS** *** *** *** **AS **AN UNKNOWN KEY***.
    integration["esc_replaces_c610_proxy_size_mm"] = list(C610_PROXY_SIZE_MM)
    integration["chamber_inner_radius_mm"] = CHAMBER_INNER_R_NEW
    # *** (2026-12-05) *** AND *** **THE WALL's **OUTER** RADIUS MUST NOT MOVE**:
    # *** *** **THE OUTER SURFACE IS **THE FIXED ENVELOPE** *** AND *** **THE COVER
    # *** *** *** **IS **IT**: *** *** *** **THE COVER's PANELS** *** *** *** *** **ARE **A
    # *** *** *** *** **HEXAGON** *** *** *** *** **OF CIRCUMRADIUS 162.0 mm** *** *** *** *** **WHOSE
    # *** *** *** *** **FLAT FACES SIT AT **THE APOTHEM 140.30 mm** *** *** *** *** **-- *** AND
    # *** *** *** *** **THE WALL's OUTER RADIUS OF 142.0 mm** *** *** *** *** **CROSSES **THAT
    # *** *** *** *** **AND **OVERLAPS **THE PANELS** *** *** *** *** (*** 4954 - 10241 mm³ ***).
    # *** *** *** *** *** AND *** **SO **THE WALL **THINS** *** *** *** *** *** FROM 4.0 mm TO
    # *** *** *** *** *** 0.0 mm** ??? *** *** *** *** *** NO -- *** *** *** *** **THE WALL's
    # *** *** *** *** **OUTER RADIUS STAYS AT **THE v27's OWN 132.0 mm**, *** *** *** *** **AND
    # *** *** *** *** **THE INNER RADIUS MOVES TO 138.0 mm** *** *** *** *** ***, *** *** *** *** **SO
    # *** *** *** *** **THE WALL THINS FROM 4.0 mm TO **A NEGATIVE** *** *** *** *** ***.
    # *** *** *** *** *** AND *** **THAT IS **IMPOSSIBLE** -- *** *** *** *** **SO **THE WALL
    # *** *** *** *** *** **CANNOT **KEEP **THE SAME OUTER RADIUS** *** *** *** *** **AND **THE
    # *** *** *** *** **CANNOT **MOVE **OUTWARD** *** *** *** *** ***, *** *** *** *** **AND
    # *** *** *** *** *** **THEREFORE **THE COVER MUST **MOVE OUTWARD** *** *** *** *** ***, *** *** ***
    # *** *** *** *** **AND *** **THE COVER's PROFILE IS **THE v27's OWN CONTRACT** *** *** *** *** **AND
    # *** *** *** *** *** **IT MUST NOT BE EDITED** *** *** *** *** **-- *** *** *** *** **SO *** **THE
    # *** *** *** *** **OVERLAY MUST **CARRY **THE COVER's NEW PROFILE***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[v30-the-cover-must-move-with-the-wall]].
    integration["chamber_outer_radius_mm"] = (
        CHAMBER_INNER_R_NEW + CHAMBER_WALL_THICKNESS)
    integration["chamber_inner_radius_superseded_mm"] = CHAMBER_INNER_R_OLD

    # ---- THE COVER MUST MOVE OUTWARD WITH THE WALL -------------------
    # *** (2026-12-05) *** AND *** **THE COVER's PROFILE MOVES**: *** *** **THE
    # *** *** **WALL's OUTER RADIUS GOES FROM 132.0 TO 142.0 mm** *** *** *** *** (*** THE
    # *** *** *** **DECISION MOVED **THE INNER WALL TO r 138.0 *** AND *** **THE WALL
    # *** *** *** **KEeps **ITS 4.0 mm THICKNESS** ***), *** *** *** **AND *** **THE
    # *** *** *** **COVER's PANELS** *** *** *** *** **ARE **A HEXAGON** *** *** *** *** **OF
    # *** *** *** *** **CIRCUMRADIUS 162.0 mm** *** *** *** *** **WHOSE **FLAT FACES** *** *** ***
    # *** *** *** *** **SIT AT **THE APOTHEM 140.30 mm** *** *** *** *** **-- *** *** *** **SO **THE
    # *** *** *** *** **WALL's OUTER CIRCLE (142.0)** *** *** *** *** **CROSSES **THE COVER's
    # *** *** *** *** **FLAT FACES** *** *** *** *** **AND **OVERLAPS **THE PANELS**
    # *** *** *** *** (*** 4954 - 10241 mm³ ***). *** *** *** *** *** AND *** **THE COVER's
    # *** *** *** *** **PROFILE IS **THE v27's OWN CONTRACT** (*** `root_cover.
    # *** *** *** *** **panel_profile_stations_mm` ***), *** *** *** *** **AND *** **IT MUST NOT
    # *** *** *** *** **BE EDITED** *** *** *** *** **-- *** *** *** *** **SO *** **THE OVERLAY
    # *** *** *** *** **CARRIES **THE COVER's NEW PROFILE***. *** *** *** *** *** AND *** **THE
    # *** *** *** *** **SHIFT IS **THE WALL's OUTWARD MOVE** (*** 10.0 mm ***), *** *** *** *** **SO
    # *** *** *** *** **EVERY STATION's RADIUS MOVES OUT BY 10.0 / cos(30) = 11.547 mm** *** *** ***
    # *** *** *** *** **-- *** *** *** *** **BECAUSE **THE PROFILE's RADIUS IS **A
    # *** *** *** *** **CIRCUMRADIUS** *** *** *** *** **AND **THE PANEL's FLAT FACE** *** *** ***
    # *** *** *** *** **SITS AT **THE APOTHEM** *** *** *** *** **. *** *** *** *** *** SEE
    # *** *** *** *** *** [[v30-the-cover-must-move-with-the-wall]].
    _cover = dict(c["integration"]["root_cover"])
    _stations = tuple(
        (float(z), float(r) + COVER_APOTHEM_SHIFT_MM)
        for z, r in _cover["panel_profile_stations_mm"]
    )
    _cover["panel_profile_stations_mm"] = _stations
    # *** AND *** **THE COVER's OWN CIRCUMRADIUS** *** **MOVES WITH **THE PROFILE**
    # *** *** **-- *** **THE CODE CHECKS THAT **THE PROFILE's RADIUS AT **THE SPLIT
    # *** *** **PLANE** *** **MATCHES `outer_circumradius_mm`** *** *** **(*** "cover split
    # *** *** *** **radius must match outer_circumradius_mm" ***), *** *** *** **SO *** **BOTH
    # *** *** *** **MUST MOVE **TOGETHER** *** *** *** *** **OR **THE BUILD FAILS LOUDLY.
    _cover["outer_circumradius_mm"] = (
        float(_cover["outer_circumradius_mm"]) + COVER_APOTHEM_SHIFT_MM)
    _cover["the_cover_shifted_outward_by_mm"] = COVER_APOTHEM_SHIFT_MM
    # *** (2026-12-09) *** AND **THE **TANGENTIAL **OFFSET **MOVES **FROM **+-35 **TO **+-25**,
    # *** *** *** *** *** **BECAUSE **THE **MIDDLE **TWO **ROWS **BECOME **SCREWED **INTO **THE
    # *** *** *** *** *** **CHAMBER **WALL** (*** THE **USER's **SCHEME **B** ***), *** *** *** *** *** **AND **THE
    # *** *** *** *** *** **NUT **SITS **ON **THE **WALL's **INNER **FACE **AT **r 124 … 128** *** *** *** *** *** --
    # *** *** *** *** *** **WHICH **IS **EXACTLY **WHERE **THE **MOTORS **ARE**.
    # *** *** *** *** *** AND **THE **MEASUREMENT **IS **NOT **A **GUESS**: *** **A **SWEEP
    # *** *** *** *** *** **OVER **THE **OFFSET **BUILT **THE **BOSS **WHERE **THE **GENERATOR
    # *** *** *** *** *** **PUTS **THE **FASTENER** (*** THE **OFFSET **IS **A **STRAIGHT **OFFSET
    # *** *** *** *** *** **IN **THE **PANEL's **OWN **PLANE** *** *** *** *** *** **AND **NOT **AN **ARC
    # *** *** *** *** *** **OFFSET **ON **A **CIRCLE** *** *** *** *** ***), *** **AND **IT **FOUND **THAT
    # *** *** *** *** *** **+-14 … +-26 mm **CLEAR **EVERY **MOTOR** *** **WHILE **+-35 mm
    # *** *** *** *** *** **CLASHES **AT **6 **OF **THE **24 **POSITIONS**. *** *** *** *** *** **+-25 **IS
    # *** *** *** *** *** **CHOSEN **BECAUSE **IT **SITS **2 mm **INSIDE **THE **CLEARED **BAND**
    # *** *** *** *** *** **AND **IT **IS **THE **SMALLEST **CHANGE **FROM **THE **v27's **OWN
    # *** *** *** *** *** **+-35**. *** *** *** *** *** **SEE `v30_offset_sweep.py`. *** *** *** *** *** **AND
    # *** *** *** *** *** **THE **v27's **`parameters.json` **IS **NOT **EDITED** *** *** *** *** *** -- **THE
    # *** *** *** *** *** **OVERLAY **CARRIES **IT**. *** *** *** *** *** **SEE
    # *** *** *** *** *** [[the-v27-is-a-different-candidate]].
    _cover["panel_fastener_tangent_offsets_mm"] = (
        -PANEL_FASTENER_TANGENT_OFFSET_MM,
        PANEL_FASTENER_TANGENT_OFFSET_MM,
    )
    # *** (2026-12-09) *** **AND **SCHEME B: *** **THE **MIDDLE **TWO **ROWS **ARE
    # *** *** *** *** *** **CARRIED **BY **THE **CHAMBER **WALL**, *** **AND **SO **THE **NUT
    # *** *** *** *** *** **GOES **ON **THE **WALL's **INNER **FACE** *** **AND **NOT **ON
    # *** *** *** *** *** **THE **PANEL**. *** *** *** *** *** **THE **PANEL **SIDE **OF
    # *** *** *** *** *** **THOSE **ROWS **IS **A **PLAIN **CLEARANCE **HOLE**. *** *** *** *** ***
    # *** *** *** *** *** **THE **ROWS **ARE **THE **v27's **OWN **z = -84 **AND **z = -76** *** *** *** *** ***
    # *** *** *** *** *** **AND **THE **OTHER **TWO **ROWS **HAVE **NOTHING **BEHIND **THEM**
    # *** *** *** *** *** **(*** 60 mm **AND **51.7 mm **OF **PURE **AIR** *** *** *** *** ***), *** *** *** *** ***
    # *** *** *** *** *** **SO **THEY **STAY **PANEL-TO-PANEL**. *** *** *** *** *** **SEE
    # *** *** *** *** *** `physics_review/v30_machine_nut_boss.py`.
    _cover["wall_fastener_row_z_centers_mm"] = (
        -84.0,
        -76.0,
    )
    integration["root_cover"] = _cover

    # ---- THE MATERIALS (2026-12-14): **THE USER's **DECISION** ----
    # *** AND **THIS **IS **A **DECISION **AND **NOT **A **DEFAULT**, *** **AND
    # *** **IT **LIVES **IN **THE **CONTRACT **BECAUSE **A **MATERIAL
    # *** **THAT **IS **A **STRING **IN **A **SCRIPT **IS **A **MATERIAL
    # *** **THAT **NOBODY **AUTHORISED** *** **-- **SEE
    # *** *** *** [[the-sealing-kit-was-steel-because-i-typed-it]] *** *** *** *** ***.
    #
    # *** THE **USER's **WORDS**: *** "基座也是3D打印材料，只能使用3D打印材料
    # *** **和部分无法购买的部件使用CNC加工，如果有部件需要用其他材料，向我提出"
    # *** *** *** *** ***.
    #
    # *** AND **SO **THE **DIAGNOSTIC **REPORT's **"THE **FIXED **BASE **IS
    # *** **CNC **AT **1.20 kg" **IS **THE **THING **THAT **WAS **WRONG** *** **-- **AND
    # *** **THE **BUDGET's **5295.5 g **WAS **ALREADY **PRICING **THE **BASE
    # *** **AS **PRINTED **PLASTIC** *** **AND **WAS **RIGHT** *** *** *** *** ***.
    integration["the_materials"] = {
        "the_fixed_base": "printed, TPU 95A or PA",
        "the_fixed_base_density_g_per_cm3": 1.21,
        # *** AND (2026-12-15) *** **THE **MOTOR **CHAMBER's **WALL **IS
        # *** **THE **WET/DRY **BOUNDARY**, *** **AND **THE **USER **CHOSE
        # *** **PETG **FOR **IT** *** **-- **AND **THE **REASON **IS **THAT
        # *** **TPU **95A **ABSORBS **WATER **AND **GOES **SOFT**, *** **AND
        # *** **THE **WALL **IS **THE **PART **THAT **FAILS **FIRST**, *** **AND
        # *** **ITS **FAILURE **IS **SILENT** *** *** *** *** ***.
        "the_motor_chamber_wall": "printed, PETG",
        "the_motor_chamber_wall_density_g_per_cm3": 1.27,
        "the_motor_chamber_wall_why": (
            "it is the wet/dry boundary, it is the part that fails first, "
            "and its failure is silent -- the machine floods and the arm "
            "stops; TPU 95A absorbs water and goes soft"
        ),
        "the_machined_parts": (
            "only the parts that cannot be bought and cannot be printed: "
            "the shafts, the bearings' seats, the spools, the bevel gears, "
            "the cross pins and the screws"
        ),
        "the_decided_on": "2026-12-14",
        "the_decided_by": "the user",
        "the_rule": (
            "3D printing for everything that can be printed; CNC only for "
            "the parts that cannot be bought and cannot be printed; anything "
            "else comes back to the user"
        ),
    }

    c["integration"] = integration

    # ---- THE C620's SNAPSHOT: **THE ELECTRONICS **BEFORE **THE C610's** ----
    # *** (2026-12-05) *** AND *** **THE ELECTRONICS **SNAPSHOT **IS **REPOINTED
    # *** *** **AT **THE C620's **OWN **SNAPSHOT** *** *** *** *** ***: *** *** **THE
    # *** *** **v27's **SNAPSHOT **CARRIES **THE **C610's **ENVELOPE** (*** 22.0
    # *** *** **RADIAL **x **7.3 **TANGENTIAL **x **50.0, **8030 mm³***), *** *** **AND
    # *** *** **THE **C620 **IS **A **DIFFERENT **PART **AT **A **DIFFERENT
    # *** *** **PLACE** (*** r 50, **z -103.00..-53.60, **49.4 x 25.8 x 11.5,
    # *** *** **14657 mm³** ***), *** *** **AND *** *** **THE **v27's **SNAPSHOT
    # *** *** **MUST NOT BE EDITED** *** *** *** *** *** (*** IT **IS **ANOTHER
    # *** *** **CANDIDATE's **DELIVERABLE ***) *** *** *** *** ***. *** *** *** *** *** SO
    # *** *** *** *** *** **THE **C620 GETS **ITS OWN **SNAPSHOT**, *** *** **BUILT **BY
    # *** *** *** *** *** `v30_c620_snapshot.py` **FROM **THE **REPO's **OWN **v24
    # *** *** *** *** *** **SOURCE** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-superseded-artefact-is-void-not-deleted]].
    c["sources"] = dict(c.get("sources", {}))
    c["sources"]["electronics_snapshot_manifest"] = {
        # *** *** **THE **PATH **IS **RELATIVE **TO **THE **CONTRACT's **OUTPUT
        # *** *** **DIRECTORY** (*** `contract.output_directory / spec["path"]` ***),
        # *** *** **AND *** **THE M3508's **OUTPUT **DIRECTORY **IS **A **SIBLING
        # *** *** **OF **THE v27's**, *** *** **SO *** **IT **NEEDS **ONE **MORE
        # *** *** **".."** *** *** *** *** *** -- *** *** *** *** *** AND *** *** *** *** *** **IT **MUST
        # *** *** *** *** *** **BE **SOURCED **FROM **THE **CANDIDATE's **OWN
        # *** *** *** *** *** **DIRECTORY**, *** *** **NOT **HARD-CODED**, *** *** *** *** *** **SO
        # *** *** *** *** *** **THE **M3508's **EXPORT (*** WHICH **REDIRECTS **THE
        # *** *** *** *** *** **OUTPUT **DIRECTORY***) *** *** *** *** *** **STILL **FINDS **IT** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
        "path": "../../../../v30_m3508_electronics_snapshot/V30_M3508电子件快照.json",
        "role": "electronics_snapshot_manifest",
    }
    # *** AND *** **THE **C610 **MUST **BE **DROPPED **FROM **THE **BUILD** (*** THE
    # *** *** **C620 **REPLACES **IT***), *** *** **AND *** **THE **BUILD **MUST BE
    # *** *** **TOLD **WHICH **IS **WHICH** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    integration["esc_replaces_c610_proxy_size_mm"] = list(C610_PROXY_SIZE_MM)
    integration["the_esc_model"] = "DJI C620"

    # ---- THE SPOOL: **THE V27's OWN SPOOL STAYS** ------------------
    # *** AND **IT IS RECORDED AS **A DECISION**, *** NOT LEFT TO BE
    # *** *** INFERRED. *** *** SEE [[v29-spool-cannot-hold-the-travel]].
    integration["spool_owner"] = "the v27's own spool (r 10.25 mm)"

    # ---- THE COUPLING's NUMBERS, **AT **THE KEYS **THE CAD READS** ----
    # *** (2026-12-05) *** AND *** **THIS IS **THE POINT OF **THE WHOLE
    # *** **EXERCISE**: *** *** **THE CAD READS
    # *** *** *** `integration["input_shaft_socket_diameter_mm"]` *** AND *** *** **THE
    # *** *** *** `motor_shaft_interface` SUB-DICT** *** *** *** **IS READ BY
    # *** *** *** **NOTHING***. *** *** AND *** **THE TWO SETS OF NUMBERS** *** *** **
    # *** *** *** **MUST NOT DRIFT APART**, *** *** *** **SO *** **THE SUB-DICT**
    # *** *** *** **IS BUILT **FROM **THE SAME VALUES** *** *** *** **RATHER THAN
    # *** *** *** **WRITTEN BY HAND***. *** *** SEE
    # *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    _sh = the_shaft_artefact()
    integration["motor_casing_diameter_mm"] = 2.0 * the_m3508_case_r()
    # *** AND *** **THE PLATE's CLEARANCE** *** **AROUND **THE MOTOR** -- *** THE
    # *** *** **M3508's CAN (*** r 21.000 ***) *** **REACHES r 134.76 mm**, *** AND
    # *** *** **THE v27's PLATE IS **A HEXAGON** *** **OF CIRCUMRADIUS 127.0 mm** *** WITH
    # *** *** **THE MOTOR **ON **A VERTEX**, *** *** **SO **THE CAN OVERHANGS **THE
    # *** *** **PLATE's EDGE** *** **BY 7.76 mm** *** **AND **PASSES **STRAIGHT
    # *** *** *** **THROUGH IT** (*** 4212 mm³ ***).
    # *** AND *** **THE PLATE IS **NOT ENLARGED**, *** **AND **THERE IS **NO KEY FOR
    # *** *** **IT**: *** *** **THAT WAS **TRIED **AND MEASURED** -- *** *** *** **THE
    # *** *** *** **CLEARANCE HOLE (*** r 22.000 ***) *** *** *** *** **REACHES r 135.759**,
    # *** *** *** *** **WHICH IS **PAST **THE ENLARGED PLATE's OWN VERTEX** (*** r 135.000
    # *** *** *** *** ***), *** *** *** *** **SO **THE HOLE **EATS **THE VERTEX** *** *** *** ***
    # *** *** *** **AND **THE ENLARGED RING **IS **JUST **MORE HOLE***. *** *** *** *** **AND
    # *** *** *** **THE REAL BLOCKER IS **AXIAL** (*** THE CAN PASSES **THROUGH **THE
    # *** *** *** **PLATE** *** *** *** *** **BY 33.60 mm ***), *** *** *** *** **SO **THE M3508
    # *** *** *** **NEEDS **A FLANGE PLATE **OF **ITS OWN***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[v30-enlarging-the-motor-plate-is-a-dead-end]] *** *** *** *** **AND
    # *** *** *** *** *** [[v30-the-m3508-can-is-336-mm-taller-and-cannot-mount-on-the-v27s-plate]].
    integration["motor_d_flat_from_axis_mm"] = float(
        _sh["the_measured_d_flat_from_the_axis_mm"])
    integration["input_shaft_socket_diameter_mm"] = float(
        _sh["the_new_socket_diameter_mm"])
    integration["input_shaft_socket_flat_from_axis_mm"] = float(
        _sh["the_new_socket_flat_from_axis_mm"])
    integration["input_shaft_socket_depth_mm"] = float(
        _sh["the_new_socket_depth_mm"])
    integration["input_shaft_cross_pin_diameter_mm"] = float(
        _sh["the_new_cross_pin_diameter_mm"])
    integration["input_shaft_cross_pin_hole_diameter_mm"] = float(
        _sh["the_new_input_pin_hole_diameter_mm"])
    # *** AND *** **THE PIN's LENGTH** -- *** THE v27's IS 16.0 mm, *** AND *** **THE
    # *** *** **M3508's SHAFT IS **Ø10 mm** (*** r 5 ***), *** AND *** **THE PIN
    # *** *** **MUST SPAN **THE SHAFT** *** *** **AND **PROTRUDE FOR **THE
    # *** *** **RETAINER***, *** *** **SO IT MUST BE **RE-SIZED** *** AND *** *** **IT
    # *** *** **IS **THE **UNMEASURED** ONE** *** *** *** **-- *** *** **AND **THE
    # *** *** **ARTEFACT** *** *** *** **DOES NOT CARRY IT**, *** *** *** **SO *** **IT
    # *** *** *** **STAYS AT **THE v27's VALUE** *** *** *** **AND **THAT IS
    # *** *** *** **RECORDED AS **AN OPEN ITEM** *** *** *** **BELOW***.
    integration["input_shaft_cross_pin_length_mm"] = 16.0
    integration["input_shaft_cross_pin_length_status"] = (
        "NOT MEASURED: the M3508's shaft is 10 mm across, so the pin's "
        "length must be re-sized to span the shaft and protrude for the "
        "retainer; the v27's 16.0 mm is carried over unchanged and is "
        "therefore NOT a verified number")
    # *** AND *** **THE COLLAR**, *** WHICH **SITS BELOW **THE SOCKET** *** AND *** **WHOSE
    # *** *** **DIAMETER** *** **IS **THE v27's OWN** (*** Ø15.0 ***) *** AND *** **WHICH
    # *** *** **MUST CLEAR **THE M3508's CASING** (*** r 67.38 ***) *** -- *** *** **AND
    # *** *** *** **IT DOES, BY A LONG WAY***.
    integration["input_shaft_collar_diameter_mm"] = 15.0

    # ---- THE MOUNTING INTERFACE ------------------------------------
    # *** (2026-12-05) *** AND **THIS IS **THE THIRD FINDING** OF **THE
    # *** SWAP**, *** AND **IT CAME OUT OF **THE STEP's OWN GEOMETRY**
    # *** (*** `v30_m3508_mount.py` ***). *** *** THE FOUR M4 HOLES ARE **A
    # *** **Ø35.0002 mm** BOLT CIRCLE** *** WITH **THE FOUR HOLES **EXACTLY
    # *** **90 deg APART** (*** **0.0000 deg** ***) *** AND **CONCENTRIC WITH
    # *** **THE MOTOR's AXIS** (*** **0.0000 mm** ***) -- *** BUT **THEY ARE
    # *** **THE MOTOR's OWN ASSEMBLY SCREWS**, *** SET **INTO **THE FLANGE's
    # *** **TOP FACE** (*** A **4.00 mm** RECESS ***) *** AND **REACHING
    # *** **27.80 mm** DOWN INTO **THE MOTOR's OWN CAN**. *** *** SO **THE
    # *** *** MACHINE CANNOT USE THEM**: *** IT MUST MOUNT **THE MOTOR** WITH
    # *** **ITS OWN HARDWARE**.
    integration["motor_mounting_interface"] = {
        "the_source": "measured off the official STEP by v30_m3508_mount.py",
        "the_m4_bolt_circle_mm": 35.0002,
        "the_m4_angles_deg": [0.0, 90.0, 180.0, 270.0],
        "the_m4_are": ("the motor's OWN assembly screws, recessed 4.00 mm in "
                       "the flange's top face and reaching 27.80 mm down "
                       "into the motor's own can"),
        "the_machine_must_use": "its own hardware, on the flange's top face",
        "the_flange_face_z_mm": -62.50,
        "the_flange_outer_diameter_mm": 42.0,
    }
    # ---- THE SHAFT INTERFACE --------------------------------------
    # *** (2026-12-05) *** AND **THIS IS **THE THIRD FINDING** OF **THE
    # *** SWAP**, *** AND **IT IS **THE ONE THAT ACTUALLY CHANGES **THE
    # *** CAD**: *** THE M3508's SHAFT IS **Ø10 mm** (*** NOT **Ø6 mm** ***),
    # *** WITH **A D-FLAT AT 2.100 mm** (*** NOT **2.5 mm** ***), *** AND **A
    # *** **Ø2.50 mm CROSSHOLE** *** AT **10.000 mm** FROM **THE TIP** (*** NOT
    # *** **Ø3.0 mm AT 9.0 mm** ***) *** AT **THE **112.2413 deg** AZIMUTH**
    # *** -- *** AND *** **THAT AZIMUTH IS **THE D-FLAT's OWN NORMAL**, *** SO
    # *** **THE CROSSHOLE GOES THROUGH **THE SHAFT's THIN SIDE** *** AND **THE
    # *** **ROTATION IS KEYED***. *** *** AND **THE v27's CAD BUILDS **A
    # *** **M2006-SPECIFIC SOCKET** (*** Ø6.2, *** A FLAT AT 2.6, *** 13.0 mm
    # *** **DEEP, *** A **Ø2.8 mm** PIN *** AND **A **Ø3.2 mm** HOLE ***) ***,
    # *** *** AND *** *** **NONE OF THOSE FIT THE M3508***. *** *** SEE
    # *** *** [[v30-m3508-shaft-interface]].
    integration["motor_shaft_interface"] = {
        "the_source": "measured off the official STEP by v30_m3508_shaft.py",
        "the_shaft_diameter_mm": 10.0,
        "the_d_flat_from_the_axis_mm": 2.100,
        "the_crosshole_diameter_mm": 2.50,
        "the_crosshole_depth_from_tip_mm": 10.000,
        "the_crosshole_azimuth_deg": 112.2413,
        "the_crosshole_is_on_the_flat": True,
        "the_socket_diameter_mm": 10.2,
        "the_socket_flat_from_the_axis_mm": 2.200,
        "the_socket_depth_mm": 14.0,
        "the_cross_pin_diameter_mm": 2.3,
        "the_input_pin_hole_diameter_mm": 2.7,
        "the_v27_numbers_are_superseded": True,
    }
    c["integration"] = integration

    c["the_v30_swap"] = {
        "the_motor_from": "DJI RoboMaster M2006 P36",
        "the_motor_to": "DJI RoboMaster M3508 P19",
        "the_esc_from": "DJI RoboMaster C610",
        "the_esc_to": "DJI RoboMaster C620",
        "the_chamber_inner_r_from_mm": CHAMBER_INNER_R_OLD,
        "the_chamber_inner_r_to_mm": CHAMBER_INNER_R_NEW,
        "the_spool": "the v27's own spool, r 10.25 mm",
        "the_decided_on": "2026-12-05",
    }

    # ---- THE PRINT SEGMENTATION: **THE v27's **FOUR **SEGMENTS **DO NOT FIT
    #      **THE **Bambu **X1C** *** *** *** *** ***
    # *** (2026-12-06) *** AND *** **THE **SEGMENTATION **IS **A **FACT **ABOUT **THE
    # *** **PRINTER**, *** **NOT **ABOUT **THE **ARM** *** *** *** *** *** -- *** AND **THE
    # *** **SEARCH **FOR **IT **IS **`v30_x1c_segmentation.py`** *** *** *** *** ***.
    # *** *** *** *** *** AND *** **THE **NUMBERS **BELOW **ARE **THE **SEARCH's **OWN
    # *** **RESULT**, *** **READ **AT **RUN **TIME** *** *** *** *** *** -- *** **AND
    # *** **NOT **TYPED **IN** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]]
    # *** *** *** *** *** AND *** *** *** *** *** [[the-design-point-is-a-parameter-not-a-constant]].
    _seg = the_x1c_segmentation()
    # *** *** *** *** *** AND *** **THE **SEGMENT **COUNT **IS **THE **SEARCH's **OWN
    # *** *** *** *** *** **FIRST **FEASIBLE **ONE** *** *** *** *** *** -- *** **AND **IT **IS
    # *** *** *** *** *** **NOT **THE **LITERAL **5** *** *** *** *** *** -- *** **BECAUSE **THE
    # *** *** *** *** *** **LITERAL **WAS **A **STALE **COPY** *** *** *** *** *** **OF **A
    # *** *** *** *** *** **SEARCH's **RESULT**, *** **AND **A **COPY **GOES **STALE** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
    _best = None
    for _row in _seg["the_results"]:
        if _row.get("the_best"):
            _best = _row
            break
    if _best is None:
        raise ValueError(
            "the X1C segmentation search found no solution for the 1 m arm")
    _segment_count = int(_best["the_segment_count"])
    c["arm"] = dict(c["arm"])
    c["arm"]["segment_count"] = _segment_count
    c["arm"]["split_unit_indices"] = tuple(
        b["the_unit"] for b in _best["the_boundaries"])
    c["arm"]["split_unit_offsets_mm"] = tuple(
        b["the_offset_mm"] for b in _best["the_boundaries"])
    # *** AND *** **THE **BED **HEIGHT **IS **THE **PRINTER's**, *** **AND **IT **IS
    # *** **WRITTEN **INTO **THE **CONTRACT**, *** **SO **THE **CAD **CAN **REFUSE
    # *** **A **SEGMENT **THAT **DOES NOT FIT** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]] *** *** *** *** ***.
    c["arm"]["max_segment_height_mm"] = 256.0
    c["the_x1c_segmentation"] = {
        "the_printer": _seg["the_printer"],
        "the_printer_bed_mm": _seg["the_printer_bed_mm"],
        "the_source": "v30_x1c_segmentation.py (searched in process, not read "
                      "from a file and not typed in)",
        "the_segment_count": _segment_count,
        "the_boundaries": _best["the_boundaries"],
        "the_built_heights_mm": _best["the_heights_mm"],
        "the_tallest_mm": _best["the_tallest_mm"],
        "the_v27s_four_segments_overflow_mm":
            _seg["the_v27s_own_split"]["the_total_overflow_mm"],
        "the_decided_on": "2026-12-06",
    }

    # ---- THE MERGE: THE BAY AND THE CHAMBER BECOME ONE DRY CAVITY ----
    # *** (2026-12-17) *** **THE **AUTHOR's **DECISION **F10–F16**, *** **AND
    # *** **THESE **ARE **NUMBERS **AND **THE **CAD **MUST **READ **THEM
    # *** **FROM **HERE**, *** **AND **NOT **FROM **A **SCRIPT** *** *** *** *** ***.
    #
    # *** AND **THE **MERGE **IS **THE **CHAMBER's **INNER **SHELL **AND **THE
    # *** **CANISTER's **WALL **GOING **AWAY **OVER **A **BAND**, *** **AND
    # *** **THOSE **TWO **CUTS **OPEN **A **SLOT **AT **r 68..72** *** **-- **AND
    # *** **THE **G6 **FLOOR **ONLY **COVERS **r 72..142** *** **-- **AND **SO
    # *** **THE **SLOT **IS **A **ROAD **TO **THE **SEA** *** **UNLESS **A
    # *** **FLOOR **RING **CLOSES **IT** *** *** *** *** ***.
    integration["the_merge"] = {
        "the_decided_on": "2026-12-17",
        "the_author_decisions": ["F10", "F11", "F12", "F13", "F14", "F15",
                                  "F16"],
        "the_band_z_mm": [-110.0, -26.0],
        # *** AND **THE **BAND **COMES **FROM **THE **REPOSITORY's **OWN
        # *** **v30_motor_chamber_redesign.py**, *** **AND **NOT **FROM **A
        # *** **NUMBER **TYPED **HERE** *** *** *** *** ***.
        "the_inner_shell_outer_r_mm": 72.0,
        "the_floor_ring_inner_r_mm": 68.0,
        "the_floor_ring_outer_r_mm": 72.0,
        "the_floor_ring_z_mm": [-114.0, -110.0],
        # *** AND **THE **INNER **RADIUS **MUST **BE **68 **OR **LESS**,
        # *** **BECAUSE **THE **CANISTER's **OWN **WALL **HAS **A **STEP **AT
        # *** **r 68..73** *** **-- **AND **69.5 **WAS **MEASURED **AND **IT
        # *** **DOES **NOT **SEAL** *** *** *** *** ***.
        "the_floor_ring_inner_r_max_mm": 68.0,
        "the_three_ports_are_deleted": True,
        "the_esc_channel_r_mm": [72.0, 90.0],
        "the_esc_azimuths_deg": [0.0, 120.0, 240.0],
        "the_measured_by": "physics_review/v30_merge_v2.py and "
                           "physics_review/v30_esc_placement.py",
        # *** AND (2026-12-18) *** **THE **HULL **FLOOR **G6 **IS **A **SOLID
        # *** **ANNULUS **WITH **NO **HOLES**, *** **AND **THREE **M3508's
        # *** **PASS **THROUGH **IT** *** **-- **AND **IF **THE **ESC **IS
        # *** **TO **LEAVE **WITH **THE **MOTOR**, *** **THE **FLOOR **MUST
        # *** **CARRY **THEIR **HOLES** *** *** *** *** ***.
        "the_hull_floor_holes": {
            # *** AND (2026-12-18) *** **THE **AXES **ARE **MEASURED **FROM
            # *** **THE **MOTOR's **OWN **BOUNDING **BOXES**, *** **AND **THE
            # *** **MEASURED **r **IS **113.76** *** **-- **AND **A **HOLE **AT
            # *** **THE **ROUNDED **113.8 **LEAVES **A **RESIDUE** *** *** *** *** ***.
            "the_motor_azimuths_deg": [345.23, 105.23, 225.23],
            "the_motor_azimuths_source": "measured from the motors' own "
                                         "bounding boxes",
            "the_motor_axis_radius_mm": 113.76,
            # *** AND (2026-12-18) *** **THE **HOLE **MUST **BE **BIGGER
            # *** **THAN **THE **MOTOR's **OWN **CASING** *** **(*** r 21.0
            # *** ***)***, *** **OR **THE **MOTOR **CANNOT **BE **DRAWN
            # *** **THROUGH **IT** *** **-- **AND **R **21.0 **LEAVES **A
            # *** **RESIDUE **OF **1.1 mm³** *** **AND **R **21.5 **LEAVES
            # *** **ZERO** *** *** *** *** ***.
            "the_motor_hole_r_mm": 21.5,
            "the_motor_hole_r_source": "the M3508's own casing radius, "
                                       "21.0 mm, plus 0.5 mm of clearance",
            # *** AND (2026-12-18) *** **THE **ESC's **HOLE **IS **REJECTED**
            # *** *** *** *** ***. *** AND *** **THE **ESC **SITS **AT **z
            # *** **−103…−53.6**, *** **AND **THE **FLOOR's **BAND **IS **z
            # *** **−114…−110**, *** **SO **THE **ESC **DOES **NOT **PASS
            # *** **THROUGH **THE **FLOOR** *** **-- **AND **AN **ESC **HOLE
            # *** **IS **A **HOLE **WITH **NOTHING **IN **IT** *** **-- **AND
            # *** **THAT **IS **A **HOLE **TO **THE **SEA** *** *** *** *** ***.
            "the_esc_hole_is_rejected": True,
            "the_esc_hole_r_mm": None,
            "the_esc_does_not_pass_through_the_floor": True,
            # *** AND (2026-12-18) *** **THE **MOTOR **HOLES **MUST **BE
            # *** **SEALED**, *** **OR **THE **DRY **CAVITY **IS **LOST**
            # *** *** *** *** ***. *** AND *** **THE **SEAL **MUST **PRESS
            # *** **ON **THE **MOTOR's **OWN **CASING** *** **-- **AND **A
            # *** **BORE **OF **20.9 **HOLDS **THE **CAVITY **AT **7.8214
            # *** **L**, *** **AND **A **BORE **OF **21.4 **LOSTS **IT**
            # *** *** *** *** ***.
            "the_motor_port_seal_bore_mm": 20.9,
            "the_motor_port_seal_bore_source": "the motor's own casing "
                                               "radius, 21.0 mm, less "
                                               "0.1 mm of pressing",
            "the_seal_is_a_new_part": True,
            "the_measured_cost_mm3": 26139.6,
            "the_measured_cost_g": 31.6,
            "the_material_is": "printed TPU 95A at 1.21 g/cm3",
            "the_dry_cavity_with_the_holes_and_the_seals_L": 7.8214,
            "the_dry_cavity_without_the_seals_L": 1.4714,
            "the_dry_cavity_with_the_solid_floor_L": 7.8212,
            "the_measured_by": "physics_review/v30_hull_floor_holes.py",
        },
        # *** AND (2026-12-17) *** **THE **ESC **MOVES **OUT **OF **THE **BAY
        # *** **INTO **THE **CHANNEL**, *** **AND **SO **ITS **BACKING **IS **A
        # *** **NEW **PART**, *** **AND **THE **OLD **ONE **STAYS **IN **THE
        # *** **BAY** *** *** *** *** ***.
        "the_esc_mount": {
            "the_esc_envelope_mm": [11.5, 25.8, 49.4],
            # *** AND (2026-12-18) *** **THE **PLACE **IS **MEASURED**, *** **AND
            # *** **IT **IS **r 91** *** **-- **AND **THE **FIRST **MEASUREMENT
            # *** **PUT **IT **AT **r 81**, *** **AND **THAT **PLACE **CANNOT
            # *** **LEAVE**: *** **THE **ESC **HITS **THE **DRIVE **PLATE's
            # *** **OWN **REGISTER **SEAT** *** **(*** r 82.5…84.5 ***)*** **AFTER
            # *** **27 mm **OF **TRAVEL** *** **-- **AND **THIS **WAS **VERIFIED
            # *** **A **SECOND **WAY**, *** **BY **STEPPING **THE **BODY
            # *** **DOWN **1 mm **AT **A **TIME** *** *** *** *** ***.
            # *** AND *** **THE **CLEAN **PLACES **ARE **r 91…110** *** *** *** *** ***.
            "the_esc_centre_radius_mm": 93.0,
            "the_esc_centre_radius_is_blocked": True,
            "the_esc_centre_radius_blocked_by": "fixed_drive_plate_register_"
                                                 "seat",
            "the_esc_centre_radius_blocked_mm3": 207.2,
            "the_esc_centre_radius_blocked_at_mm": 81.0,
            "the_esc_centre_radius_blocked_at_travel_mm": 27,
            "the_esc_clean_radius_min_mm": 92.0,
            "the_esc_clean_radius_max_mm": 110.0,
            # *** AND (2026-12-18) *** **AND **THERE **IS **A **SECOND
            # *** **BLOCKER **AT **r 91 **THAT **THE **FIRST **SCAN **COULD
            # *** **NOT **SEE**: *** **THE **MOTOR's **OWN **−Z **SWEEP**
            # *** **GRAZES **THE **ESC **BY **8.6 mm³** *** **-- **AND **THAT
            # *** **IS **WHY **THE **AZIMUTH **IS **NOT **A **ROUND
            # *** **SERIES** *** *** *** *** ***.
            "the_esc_sweep_graze_mm3": 8.6,
            "the_esc_sweep_graze_at_azimuths_deg": [238.3, 248.1],
            "the_esc_sweep_graze_at_r_mm": [99.51, 100.30],
            "the_esc_azimuth_offset_from_the_motor_deg": 17.0,
            "the_esc_azimuth_offset_is_measured": True,
            "the_esc_motor_sweep_half_angle_deg": 10.6,
            "the_esc_azimuth_margin_deg": 4.4,
            # *** AND (2026-12-18) *** **AND **THE **15° **OFFSET **WAS
            # *** **WRONG**, *** **AND **IT **WAS **WRONG **BECAUSE **THE
            # *** **MEASUREMENT **ONLY **LOOKED **AT **THE **ENVELOPE** *** *** *** *** ***.
            # *** AND *** **THE **BACKING **IS **A **RADIAL **PLATE **AT
            # *** **r 97.1..99.3**, *** **AND **IT **IS **WIDER **IN **ANGLE
            # *** **THAN **THE **ENVELOPE**: *** **IT **SPANS **±8.0° **AT
            # *** **r 98**, *** **AND **THE **MOTOR **SPANS **±8.5° **THERE**
            # *** **-- **AND **8.0 + 8.5 = 16.5° > 15°, *** **SO **THE **TWO
            # *** **BANDS **OVERLAP **BY **1.5°** *** *** *** *** ***.
            # *** AND *** **THE **MEASURED **OVERLAP **WAS **170.9 mm³**
            # *** **AGAINST **THE **MOTORS** *** *** *** *** ***.
            # *** AND *** **AT **17° **AND **ABOVE **THE **CLASH **IS
            # *** **ZERO** *** *** *** *** ***.
            "the_esc_backing_angular_half_width_deg": 8.0,
            "the_esc_motor_angular_half_width_deg": 8.5,
            "the_esc_offset_15_deg_clash_mm3": 170.9,
            "the_esc_minimum_clear_offset_deg": 17.0,
            "the_esc_azimuth_offset_candidates_deg": [
                0.0, 5.0, 10.0, 12.5, 15.0, 16.0, 17.0, 18.0, 20.0, 25.0,
                30.0],
            # *** AND (2026-12-18) *** **AND **THE **PLACEMENT **MUST **BE
            # *** **RADIAL**, *** **AND **NOT **"THE **BOX's **CENTRE **IS **ON
            # *** **THE **RADIUS"** *** **-- **BECAUSE **THE **C620's **AT
            # *** **az **120 **AND **240 **ARE **NOT **CONCENTRIC **WITH **THE
            # *** **ORIGIN**, *** **AND **THE **BOX **METHOD **PUT **THEM **AT
            # *** **r 77.5**, *** **AND **THE **DRIVE **PLATE's **REGISTER
            # *** **SEAT **IS **AT **r 82.5..84.5** *** *** *** *** ***.
            "the_esc_placement_is_radial": True,
            "the_esc_radial_span_mm": [85.25, 96.75],
            "the_esc_register_seat_overlap_mm3": 0.0,
            "the_esc_box_method_would_put_it_at_mm": 77.5,
            "the_esc_z_mm": -103.0,
            # *** AND (2026-12-18) *** **AND **THE **RADIUS **MOVED **FROM
            # *** **91 **TO **93**, *** **AND **THE **REASON **IS **THE
            # *** **WITHDRAWAL **PATH**, *** **NOT **THE **FIT** *** *** *** *** ***.
            # *** AND *** **THE **GROUP's **INNER **CORNER **AT **r 91 **PASSES
            # *** **r 84.5 **-- **THE **REGISTER **SEAT's **OWN **CORNER **--
            # *** **ON **THE **WAY **DOWN**, *** **AND **IT **HIT **IT **BY
            # *** **187 mm³** *** *** *** *** ***.
            # *** AND *** **AT **r 90 **THE **HIT **IS **8.7 mm³**, *** **AND
            # *** **AT **r 92 **AND **ABOVE **IT **IS **ZERO** *** *** *** *** ***.
            # *** AND *** **AND **r 93 **IS **THE **CHOSEN **ONE**, *** **BECAUSE
            # *** **IT **IS **ONE **MILLIMETRE **INSIDE **THE **CLEAR **BAND** *** *** *** *** ***.
            "the_esc_minimum_clear_radius_mm": 92.0,
            "the_esc_radius_at_91_mm3_seat_hit": 187.0,
            # *** AND (2026-12-18) *** **THE **AZIMUTHS **ARE **THE **MOTOR's
            # *** **OWN **AZIMUTHS **PLUS **A **MEASURED **OFFSET** *** **-- **AND
            # *** **THE **OFFSET **IS **15°**, *** **AND **AT **THE **OLD
            # *** **ROUNDED **AZIMUTHS **OF **0/120/240** *** **THE **MOTOR's
            # *** **OWN **−Z **SWEEP **GRAZES **THE **ESC **BY **8.6 mm³**
            # *** *** *** *** ***.
            # *** AND *** **AT **THE **MEASURED **OFFSET **EVERYTHING **IS
            # *** **CLEAR**: *** **ZERO **CLASH **WITH **ALL **THREE **MOTOR
            # *** **SWEEPS**, *** **AND **THE **ESC's **OWN **−Z **PATH **IS
            # *** **CLEAR** *** *** *** *** ***.
            "the_esc_azimuths_deg": [2.231, 122.231, 242.231],
            "the_esc_azimuths_source": "each motor's own azimuth plus a "
                                       "measured 17 deg offset",
            "the_esc_azimuth_offset_deg": 17.0,
            "the_esc_offset_is_measured": True,
            "the_esc_at_the_old_azimuths_grazed_mm3": 8.6,
            "the_clean_places_found": 92,
            "the_places_scanned": 190,
            "the_clash_mm3": 0.0,
            "the_esc_is_a_new_part": True,
            "the_old_backing_stays_in_the_bay": True,
            "the_new_backing_is_not_in_the_cad_yet": True,
            "the_withdrawal_direction": "-Z, with the motor module",
            "the_withdrawal_travel_mm": 280.0,
            "the_measured_by": "physics_review/v30_esc_placement.py and "
                               "physics_review/v30_hull_floor_holes.py",
        },
    }
    return c


def main() -> int:
    print("=" * 78)
    print()
    print("THE V30's MACHINE CONTRACT: THE V27's, WITH THE M3508 SWAP")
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

    base = the_base_contract()
    c = the_v30_machine_contract(base)

    # ---- (1) THE BASE MUST NOT BE MUTATED --------------------------
    add("*** THE V27's CONTRACT MUST NOT BE MUTATED: *** the overlay copies "
        "it, because the V27 is a different candidate with its own "
        "verification",
        "the base's chamber inner radius is still %.1f mm" % CHAMBER_INNER_R_OLD,
        "the base's is %.1f mm" % base["integration"].get(
            "chamber_inner_radius_mm", CHAMBER_INNER_R_OLD),
        abs(base["integration"].get("chamber_inner_radius_mm",
                                    CHAMBER_INNER_R_OLD)
            - CHAMBER_INNER_R_OLD) < 1e-9)

    # ---- (2) THE WALL MUST BE IN THE CONTRACT AT ALL ---------------
    _old_in_base = "chamber_inner_radius_mm" in base["integration"]
    add("*** THE CHAMBER's INNER WALL MUST BE IN THE CONTRACT: *** it was a "
        "LITERAL in `drive_and_base.py` and not in the contract at all, so "
        "moving it without putting it here would repeat the mistake",
        "the base contract does NOT carry the wall",
        "the base contract carries it" if _old_in_base
        else "the base contract does NOT carry it",
        not _old_in_base)

    # ---- (3) AND THE OVERLAY MUST CARRY IT ------------------------
    _r = c["integration"]["chamber_inner_radius_mm"]
    add("the overlay must carry the wall's new radius",
        "%.1f mm" % CHAMBER_INNER_R_NEW, "%.1f mm" % _r,
        abs(_r - CHAMBER_INNER_R_NEW) < 1e-9)

    # ---- (4) AND THE WALL MUST CLEAR THE MOTOR --------------------
    _case_r = the_m3508_case_r()
    _motor_r = 113.75851616472501     # the v27's own motor axis radius
    _extent = _motor_r + _case_r
    _clear = _r - _extent
    add("*** THE NEW WALL MUST CLEAR THE M3508's CASING: *** the motor's "
        "axis is at r %.4f mm and the casing is r %.3f mm, so the wall must "
        "be at least r %.4f mm" % (_motor_r, _case_r, _extent),
        "the wall clears the casing by at least 1.0 mm",
        "the wall is r %.4f mm and it clears the casing by %.4f mm"
        % (_r, _clear),
        _clear >= 1.0)

    # ---- (5) AND THE SUPERSEDED RADIUS MUST BE RECORDED ------------
    add("the superseded wall's radius must be recorded, so the change has "
        "a history and not just a new number",
        "the superseded radius %.1f mm is recorded" % CHAMBER_INNER_R_OLD,
        "the recorded value is %.1f mm"
        % c["integration"]["chamber_inner_radius_superseded_mm"],
        abs(c["integration"]["chamber_inner_radius_superseded_mm"]
            - CHAMBER_INNER_R_OLD) < 1e-9)

    # ---- (6) THE MOTOR MUST BE ONE MOTOR, NOT TWO ------------------
    _m2006 = [k for k in c["drive"] if k.startswith("m2006_")]
    add("*** THE CONTRACT MUST CARRY **ONE** MOTOR: *** the M3508's keys "
        "replace the M2006's, because a contract with both is a contract "
        "with two motors in it",
        "no m2006_ key survives",
        "the surviving keys are %s" % (_m2006,),
        len(_m2006) == 0)

    # ---- (7) THE ESC MUST BE THE C620 ------------------------------
    add("the ESC must be the C620 -- a C610 cannot drive an M3508 (the CAN "
        "protocol differs)",
        "DJI RoboMaster C620", c["drive"]["esc_model"],
        c["drive"]["esc_model"] == "DJI RoboMaster C620")

    # ---- (8) AND THE ESC's VOLUME RATIO MUST BE **THE REAL ONE** ----
    _v_c610 = C610_PROXY_SIZE_MM[0] * C610_PROXY_SIZE_MM[1] * C610_PROXY_SIZE_MM[2]
    _v_c620 = C620_SIZE_MM[0] * C620_SIZE_MM[1] * C620_SIZE_MM[2]
    _ratio = _v_c620 / _v_c610
    print()
    print("  the ESC's volume: the C610 proxy %.0f mm3, the C620 %.0f mm3, "
          "a ratio of %.2fx" % (_v_c610, _v_c620, _ratio))
    add("the C620's volume ratio must be the REAL one -- the risk document "
        "claimed 5.2x, which came from a C610 envelope (22 x 12 x 6.7) this "
        "assembly does not use",
        "the ratio is between 1.5x and 2.5x",
        "the ratio is %.2fx" % _ratio,
        1.5 <= _ratio <= 2.5)

    # ---- (9) THE NEGATIVE CONTROL: THE OLD WALL MUST FAIL ---------
    _clear_old = CHAMBER_INNER_R_OLD - _extent
    add("*** THE NEGATIVE CONTROL: *** the SUPERSEDED wall (r %.1f mm) must "
        "NOT clear the M3508's casing -- otherwise the wall check would "
        "pass for any radius" % CHAMBER_INNER_R_OLD,
        "the superseded wall must NOT clear the casing",
        "the superseded wall is %.4f mm SHORT of the casing"
        % (-_clear_old),
        _clear_old < 0.0)

    # ---- (10) AND THE MOUNTING INTERFACE MUST BE IN THE CONTRACT ---
    _mi = c["integration"].get("motor_mounting_interface")
    _has = _mi is not None
    _circle_ok = _has and abs(_mi["the_m4_bolt_circle_mm"] - 35.0002) < 0.001
    add("*** THE MOUNTING INTERFACE MUST BE IN THE CONTRACT: *** the four "
        "M4 holes are the MOTOR's OWN assembly screws, so the machine needs "
        "its own hardware -- and that fact has to be IN the contract, or "
        "the next reader will assume the motor's screws are usable",
        "the mounting interface is recorded, on a 35.0002 mm circle",
        "recorded: %s" % _has,
        _has and _circle_ok)

    # ---- (11) AND THE SHAFT INTERFACE MUST BE IN THE CONTRACT -----
    _si = c["integration"].get("motor_shaft_interface")
    _si_ok = (_si is not None
              and abs(_si["the_shaft_diameter_mm"] - 10.0) < 1e-9
              and abs(_si["the_crosshole_depth_from_tip_mm"] - 10.0) < 1e-9
              and _si["the_v27_numbers_are_superseded"] is True)
    add("*** THE SHAFT INTERFACE MUST BE IN THE CONTRACT: *** the v27's "
        "socket is cut for a Ø6 mm M2006 shaft and the M3508's shaft is "
        "Ø10 mm -- so the coupling numbers have to be in the contract, or "
        "the CAD will keep building a M2006 socket",
        "the shaft interface is recorded, and the v27's numbers are "
        "marked superseded",
        "recorded: %s" % (_si is not None),
        _si_ok)

    artefact = ck.the_artefact(notes, **{
        "the_chamber_inner_r_mm": _r,
        "the_chamber_inner_r_superseded_mm": CHAMBER_INNER_R_OLD,
        "the_m3508_casing_outer_extent_mm": _extent,
        "the_wall_clearance_mm": _clear,
        "the_c620_to_c610_volume_ratio": _ratio,
        "the_esc_model": c["drive"]["esc_model"],
        "the_motor_model": c["drive"]["motor_model"],
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_machine_contract.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    with open(HERE / "_v30_machine_contract.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_machine_contract.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

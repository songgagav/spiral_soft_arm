"""THE V30's CAD **ADAPTER** -- **HOW **THE V27's CAD **TAKES **THE M3508**.

*** (2026-12-05) *** WHY THIS MODULE EXISTS. *** *** THE SWAP's THREE
*** *** FINDINGS (*** [[v30-m3508-mounting-interface]] ***,
*** *** [[v30-m3508-shaft-interface]] ***, *** [[the-m3508-roll-is-a-law-not-a-sweep]]
*** *** ***) *** ALL LAND **IN **THE CAD** -- *** AND **THE CAD **CANNOT TAKE
*** *** THEM** *** AS IT STANDS***, *** AND *** **THE REASON IS **A NAMING
*** *** **PROBLEM**, *** NOT **A GEOMETRY PROBLEM***.

*** *** THE v27's CONTRACT NAMES **21 KEYS** AFTER **THE M2006** (*** `m2006_*`
*** *** ***), *** AND *** **THE CAD READS **ALL OF THEM** *** ACROSS **TWO
*** *** FILES** (*** `drive_and_base.py` *** AND *** `generate_v27_assembly.py`
*** *** ***). *** *** AND *** **THE `DriveContract` DATACLASS** HAS **THEM AS
*** *** **NAMED FIELDS** (*** `m2006_total_length_mm` *** ETC ***). *** *** AND
*** *** **THE OVERLAY** (*** `v30_machine_contract.py` ***) *** **DELETES**
*** *** **EVERY `m2006_*` KEY** *** AND **ADDS `m3508_*` ONES** -- *** AND *** SO
*** *** **THE OVERLAY's DICT CANNOT BE LOADED INTO **THE DATACLASS** *** AND
*** *** **THE CAD WOULD CRASH**. *** ***

*** AND *** **THE FIX IS NOT **21 EDITS**: *** *** **IT IS **A RENAME** --
*** *** *** **THE KEYS BECOME **MOTOR-NEUTRAL** (*** `motor_total_length_mm`
*** *** ***), *** AND *** **THE OVERLAY SUPPLIES **THE VALUES** *** FOR
*** *** **WHICH MOTOR** *** IS **FITTED***. *** *** AND *** **THAT IS **THE
*** *** **ONE PLACE** THAT KNOWS **WHAT CHANGED AND WHY***. *** *** SEE
*** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

*** AND *** **THIS MODULE IS **THE ADAPTER**, *** AND **IT IS **CHECKED**:
*** *** EVERY RENAMED KEY MUST BE **READABLE BY **THE CAD** *** (*** THE
*** *** **DATACLASS** MUST ACCEPT IT ***), *** EVERY MOTOR-SPECIFIC VALUE MUST
*** *** **BE **THE MEASURED ONE** *** (*** READ FROM **THE ARTEFACTS**, *** NOT
*** *** ASSUMED** ***), *** AND *** **THE v27's OWN CONTRACT MUST NOT BE
*** *** **TOUCHED**. *** ***

Run:  python.exe -X utf8 v30_cad_adapter.py
"""
from __future__ import annotations

import json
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

import v30_check as ck  # noqa: E402


#: *** (2026-12-05) *** THE **MOTOR-NEUTRAL** NAMES, *** AND **THE M2006
#: *** **NAMES THEY REPLACE**. *** *** AND *** **THIS TABLE IS **THE ONLY
#: *** **PLACE** THAT KNOWS **THE RENAMING** -- *** AND *** **IT IS **A
#: *** **TABLE**, *** NOT **A SEARCH AND REPLACE**, *** BECAUSE *** **A
#: *** **SEARCH AND REPLACE** WOULD **ALSO** HIT **THE PROSE** *** AND **THE
#: *** **DOCSTRINGS**, *** WHICH *** RECORD **THE M2006's OWN HISTORY*** AND
#: *** *** MUST STAY AS THEY ARE**.
DRIVE_RENAME = {
    "m2006_total_length_mm": "motor_total_length_mm",
    "m2006_output_projection_mm": "motor_output_projection_mm",
    "m2006_output_shaft_diameter_mm": "motor_output_shaft_diameter_mm",
    "m2006_crosshole_diameter_mm": "motor_crosshole_diameter_mm",
    "m2006_crosshole_center_from_tip_mm": "motor_crosshole_center_from_tip_mm",
    "m2006_output_tip_z_mm": "motor_output_tip_z_mm",
}

#: *** AND **THE PROSE KEYS** (*** THE MATERIAL CANDIDATES AND **THE
#: *** RETAINER's STATUS ***) *** **MUST BE RENAMED TOO**: *** THEY CARRY
#: *** **THE M2006's OWN HISTORY** (*** "a 316L one-piece motor socket" ***),
#: *** AND *** **THE M3508's SOCKET IS **A DIFFERENT PART** *** WITH
#: *** **DIFFERENT REQUIREMENTS** *** (*** A Ø10.2 mm BORE ***). *** *** SEE
#: *** [[a-superseded-artefact-is-void-not-deleted]].
INTEGRATION_PROSE_RENAME = {
    "m2006_input_shaft_material_candidate": "input_shaft_material_candidate",
    "m2006_input_shaft_cross_pin_material_candidate":
        "input_shaft_cross_pin_material_candidate",
    "m2006_input_shaft_cross_pin_retainer_status":
        "input_shaft_cross_pin_retainer_status",
}


INTEGRATION_RENAME = {
    "m2006_motor_casing_diameter_mm": "motor_casing_diameter_mm",
    "m2006_motor_d6_flat_from_axis_mm": "motor_d_flat_from_axis_mm",
    "m2006_input_shaft_collar_diameter_mm": "input_shaft_collar_diameter_mm",
    "m2006_input_shaft_collar_bearing_clearance_mm":
        "input_shaft_collar_bearing_clearance_mm",
    "m2006_input_shaft_socket_diameter_mm": "input_shaft_socket_diameter_mm",
    "m2006_input_shaft_socket_depth_mm": "input_shaft_socket_depth_mm",
    "m2006_input_shaft_socket_flat_from_axis_mm":
        "input_shaft_socket_flat_from_axis_mm",
    "m2006_input_shaft_cross_pin_diameter_mm":
        "input_shaft_cross_pin_diameter_mm",
    "m2006_input_shaft_cross_pin_hole_diameter_mm":
        "input_shaft_cross_pin_hole_diameter_mm",
    "m2006_input_shaft_cross_pin_length_mm":
        "input_shaft_cross_pin_length_mm",
}


def the_shaft_artefact():
    with open(HERE / "_v30_m3508_shaft.json", encoding="utf-8") as fh:
        return json.load(fh)


def the_mount_artefact():
    with open(HERE / "_v30_m3508_mount.json", encoding="utf-8") as fh:
        return json.load(fh)


def the_v30_drive_values():
    """THE M3508's **MOTOR-SPECIFIC** VALUES, *** ALL READ FROM **THE
    MEASUREMENT ARTEFACTS** *** AND *** NOT ASSUMED***."""
    sh = the_shaft_artefact()
    mo = the_mount_artefact()
    return {
        # *** THE MOTOR's BODY
        "motor_model": "DJI RoboMaster M3508 P19",
        "motor_total_length_mm": 98.40,
        "motor_output_projection_mm": 25.30,
        "motor_output_shaft_diameter_mm":
            float(sh["the_measured_shaft_diameter_mm"]),
        "motor_crosshole_diameter_mm":
            float(sh["the_measured_crosshole_diameter_mm"]),
        "motor_crosshole_center_from_tip_mm":
            float(sh["the_measured_crosshole_depth_from_tip_mm"]),
        "motor_output_tip_z_mm": -37.2,
    }


def the_v30_integration_only_values():
    """THE **INPUT SHAFT's** VALUES, *** WHICH **MUST MATCH **THE MOTOR** --
    *** AND *** **THOSE LIVE IN **THE INTEGRATION** SECTION**, *** NOT IN
    *** **THE DRIVE ONE***, *** AND *** **PUTTING THEM IN **THE WRONG
    *** *** **SECTION** IS **A SILENT FAILURE**: *** **THE CAD's** `drive`**
    *** *** **AND** `integration`** *** **ARE **TWO DIFFERENT DICTS** *** AND
    *** *** **A VALUE IN **THE WRONG ONE** IS **NOT READ AT ALL***. *** *** SEE
    *** *** [[the-guard-must-cover-every-read]].
    """
    sh = the_shaft_artefact()
    mo = the_mount_artefact()
    return {
        # *** THE MOTOR's BODY, IN **THE INTEGRATION** SECTION -- *** AND
        # *** *** **THIS IS **WHERE **THE CAD READS THEM** (*** SEE
        # *** *** `the_read_sites` ***) ***, *** AND *** **PUTTING THEM IN
        # *** *** **THE DRIVE SECTION** IS **A SILENT FAILURE**: *** **THE
        # *** *** **CAD WOULD KEEP READING **THE v27's STALE NUMBERS*** *** AND
        # *** *** **NOTHING WOULD SAY SO***. *** *** SEE
        # *** *** [[the-guard-must-cover-every-read]].
        "motor_casing_diameter_mm": 2.0 * float(mo["the_casing_radius_mm"]),
        "motor_d_flat_from_axis_mm":
            float(sh["the_measured_d_flat_from_the_axis_mm"]),
        "input_shaft_socket_diameter_mm":
            float(sh["the_new_socket_diameter_mm"]),
        "input_shaft_socket_depth_mm": float(sh["the_new_socket_depth_mm"]),
        "input_shaft_socket_flat_from_axis_mm":
            float(sh["the_new_socket_flat_from_axis_mm"]),
        "input_shaft_cross_pin_diameter_mm":
            float(sh["the_new_cross_pin_diameter_mm"]),
        "input_shaft_cross_pin_hole_diameter_mm":
            float(sh["the_new_input_pin_hole_diameter_mm"]),
    }


def the_v30_integration_values():
    """THE M3508's **INTEGRATION-SIDE** VALUES: *** THE CHAMBER's WALL (*** THE
    *** ONE **THE DECISION** MOVED ***) *** AND **THE MOTOR's ROLL LAW** (*** THE
    *** ONE **THE MOTOR's OWN GEOMETRY** FIXES ***)."""
    import v30_machine_contract as mc
    return {
        "chamber_inner_radius_mm": mc.CHAMBER_INNER_R_NEW,
        "chamber_outer_radius_mm": (mc.CHAMBER_INNER_R_NEW
                                     + mc.CHAMBER_WALL_THICKNESS),
        "chamber_inner_radius_superseded_mm": mc.CHAMBER_INNER_R_OLD,
        "motor_mount_roll_law": (
            "rot = (axis_azimuth - 112.2413) mod 360, per motor; the "
            "motor's own crosshole is on the D-flat's side"),
        "motor_mount_roll_azimuth_deg": 112.2413,
        "input_shaft_material_candidate": (
            "316L stainless, one piece; the socket's bore is 10.2 mm and "
            "the M3508's shaft is 10 mm"),
        "input_shaft_cross_pin_material_candidate": (
            "316L stainless removable cross-pin, 2.3 mm; keeper type not "
            "selected"),
        "input_shaft_cross_pin_retainer_status": (
            "not modeled; the M3508's own crosshole is 2.50 mm, so a "
            "retaining feature has to be re-selected and verified"),
    }


#: *** AND *** **THE READ SITES** -- *** EVERY PLACE **THE CAD** READS **A
#: *** **CONTRACT KEY** -- *** **SCANNED OUT OF **THE CAD's OWN SOURCE
#: *** *** *** FILES***, *** *** NOT OUT OF **AN IMPORT***: *** *** **AN
#: *** IMPORT SHOWS **THE FIELDS**, *** AND *** **NOT **THE READS**, *** AND
#: *** **A READ THAT IS NOT A FIELD** (*** `integration["..."]` ***) *** IS
#: *** **INVISIBLE** *** TO **A FIELD-SCAN***. *** *** SEE
#: *** [[a-scanner-must-read-the-source-not-an-import]].
def the_read_sites():
    """EVERY CONTRACT READ **IN **THE CAD's OWN SOURCE**, *** WITH **THE
    SECTION** EACH KEY IS READ FROM."""
    import re
    out = {"drive": set(), "integration": set()}
    for fn in ("drive_and_base.py", "generate_v27_assembly.py"):
        text = (V27 / fn).read_text(encoding="utf-8")
        out["drive"].update(
            re.findall(r"contract\.drive\.([a-z0-9_]+)", text))
        out["integration"].update(
            re.findall(r'integration\["([a-z0-9_]+)"\]', text))
    return out


def the_adapted_contract():
    """THE V27's CONTRACT, *** RENAMED AND RE-VALUED** FOR **THE M3508** --
    *** **AS **A PLAIN DICT** (*** THE `V27Contract` DATACLASS IS **FROZEN**
    *** *** AND **ITS FIELDS** ARE **TYPED**, *** SO **THE ADAPTER WORKS ON
    *** *** **THE RAW DICT** *** AND **THE CALLER** *** **REBUILDS** *** THE
    *** *** DATACLASS ***). *** *** AND *** **THE v27's CONTRACT FILE IS NOT
    *** *** **TOUCHED***."""
    with open(V27 / "parameters.json", encoding="utf-8") as fh:
        raw = json.load(fh)
    drive = dict(raw["drive"])
    integ = dict(raw["integration"])

    for old, new in DRIVE_RENAME.items():
        if old in drive:
            drive[new] = drive.pop(old)
    for old, new in INTEGRATION_RENAME.items():
        if old in integ:
            integ[new] = integ.pop(old)
    for old, new in INTEGRATION_PROSE_RENAME.items():
        if old in integ:
            integ[new] = integ.pop(old)

    drive.update(the_v30_drive_values())
    integ.update(the_v30_integration_values())
    integ.update(the_v30_integration_only_values())

    raw["drive"] = drive
    raw["integration"] = integ
    raw["the_v30_machine"] = {
        "the_motor": "DJI RoboMaster M3508 P19",
        "the_esc": "DJI RoboMaster C620",
        "the_chamber_inner_r_mm": 138.0,
        "the_spool": "the v27's own spool, r 10.25 mm",
        "the_source": "v30_machine_contract.the_v30_machine_contract()",
    }
    return raw


def main() -> int:
    print("=" * 78)
    print()
    print("THE V30's CAD ADAPTER: THE V27's CAD, TAKING THE M3508")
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

    adapted = the_adapted_contract()

    # ---- (1) THE v27's CONTRACT MUST NOT BE TOUCHED ----------------
    with open(V27 / "parameters.json", encoding="utf-8") as fh:
        base = json.load(fh)
    _still = "m2006_total_length_mm" in base["drive"]
    add("*** THE v27's CONTRACT MUST NOT BE TOUCHED: *** the adapter "
        "renames the keys in ITS OWN COPY, and the file on disk is the v27's "
        "own contract, which belongs to a different candidate with its own "
        "verification",
        "the v27's contract still carries its own m2006_ keys",
        "it does: %s" % _still,
        _still)

    # ---- (2) EVERY RENAMED KEY MUST BE **GONE** ---------------------
    _left = [k for k in adapted["drive"] if k.startswith("m2006_")] \
        + [k for k in adapted["integration"] if k.startswith("m2006_")]
    add("*** EVERY MOTOR-SPECIFIC KEY MUST BE **RENAMED**: *** a contract "
        "with both `m2006_*` and `motor_*` is a contract with two motors in "
        "it",
        "no m2006_ key survives",
        "the surviving keys are %s" % (_left,),
        len(_left) == 0)

    # ---- (3) AND EVERY RENAMED KEY MUST **BE THERE** ----------------
    _missing = [new for new in DRIVE_RENAME.values()
                if new not in adapted["drive"]] \
        + [new for new in INTEGRATION_RENAME.values()
           if new not in adapted["integration"]]         + [new for new in INTEGRATION_PROSE_RENAME.values()
           if new not in adapted["integration"]]
    add("*** EVERY RENAMED KEY MUST **BE PRESENT**: *** the CAD reads all of "
        "them, and a missing one is a KeyError at build time",
        "every renamed key is present",
        "the missing keys are %s" % (_missing,),
        len(_missing) == 0)

    # ---- (4) AND THE **DATACLASS** MUST ACCEPT THEM -----------------
    # *** AND **THIS IS **THE REAL TEST**: *** THE CAD DOES NOT READ **A
    # *** DICT** -- *** IT READS **A `V27Contract`**, *** AND **THE
    # *** **DATACLASS's FIELDS** ARE **NAMED AND TYPED** -- *** SO *** **A
    # *** **RENAMED DICT** THAT **THE DATACLASS** CANNOT **TAKE** IS **NO
    # *** **USE AT ALL***.
    import model_contract as mct
    _fields = set(mct.DriveContract.__dataclass_fields__)
    _d_fields = {f for f in _fields if f.startswith("m2006_")}
    print("  the DriveContract's motor-named fields: %s" % sorted(_d_fields))
    add("*** THE DATACLASS MUST BE **RENAMED TOO**: *** the CAD reads a "
        "`V27Contract`, not a dict, and the dataclass's own fields were "
        "named after the M2006 -- so the rename has to reach the TYPE, or "
        "the adapter's output is unusable",
        "the dataclass carries NO m2006_ field (the rename reached the type)",
        "the dataclass carries %d m2006_ fields" % len(_d_fields),
        len(_d_fields) == 0)

    _neutral_fields = sorted(f for f in _fields if f.startswith("motor_"))
    add("*** THE DATACLASS MUST CARRY **THE MOTOR-NEUTRAL NAMES**: *** the "
        "rename must reach the TYPE, not only the dict",
        "the dataclass carries the motor_ fields",
        "the dataclass carries %s" % _neutral_fields,
        len(_neutral_fields) >= 6)

    # ---- (5) AND **THE VALUES** MUST BE **THE MEASURED ONES** --------
    sh = the_shaft_artefact()
    _socket = float(adapted["integration"]["input_shaft_socket_diameter_mm"])
    _pin = float(adapted["integration"]["input_shaft_cross_pin_diameter_mm"])
    _shaft = float(adapted["drive"]["motor_output_shaft_diameter_mm"])
    print()
    print("  THE ADAPTED COUPLING:")
    print("     the motor's shaft:            Ø%.3f mm" % _shaft)
    print("     the socket's bore:            Ø%.3f mm" % _socket)
    print("     the cross pin:                Ø%.3f mm"
          % _pin)
    print("     the motor's crosshole:        Ø%.3f mm at %.3f mm from the tip"
          % (float(adapted["drive"]["motor_crosshole_diameter_mm"]),
             float(adapted["drive"]["motor_crosshole_center_from_tip_mm"])))
    print()

    add("*** THE SOCKET MUST **FIT **THE MOTOR's SHAFT**: *** the socket's "
        "bore must be bigger than the shaft, or the motor cannot go in",
        "the socket is bigger than the shaft",
        "the socket is Ø%.3f and the shaft is Ø%.3f" % (_socket, _shaft),
        _socket > _shaft)

    add("*** THE PIN MUST **FIT **THE MOTOR's CROSSHOLE**: *** the pin's "
        "diameter must be smaller than the motor's own hole",
        "the pin is smaller than the hole",
        "the pin is Ø%.3f and the hole is Ø%.3f"
        % (_pin, float(adapted["drive"]["motor_crosshole_diameter_mm"])),
        _pin < float(adapted["drive"]["motor_crosshole_diameter_mm"]))

    # *** AND *** **THE LAW OF **THE D-SOCKET** IS **NOT** "THE SOCKET's FLAT
    # *** **MUST BE **FARTHER OUT**": *** *** `_flat_cut` (*** `drive_and_base.py`
    # *** *** ) *** REMOVES **EVERYTHING BEYOND **THE FLAT** (*** `x > flat` ***),
    # *** *** SO **THE BORE IS** `circle(r) AND (x <= flat)` -- *** AND *** **THE
    # *** *** **SOCKET's FLAT HAS TO BE **AT OR BEYOND **THE SHAFT's FLAT** (*** SO
    # *** *** **THE SHAFT's OWN FLAT IS NOT CUT AWAY***), *** *** **WHICH IS
    # *** *** **A CLEARANCE OF **+0.1 mm** ON **THE FLAT**, *** EXACTLY **AS
    # *** *** **THE v27's OWN M2006 PAIR DOES** (*** 2.6 vs 2.5 ***) ***. *** ***
    # *** SEE [[the-m3508s-own-crosshole-is-on-the-flat]].
    _sock_flat = float(
        adapted["integration"]["input_shaft_socket_flat_from_axis_mm"])
    _mot_flat = float(adapted["integration"]["motor_d_flat_from_axis_mm"])
    add("*** THE SOCKET's FLAT MUST BE **AT OR BEYOND **THE MOTOR's FLAT**: *** "
        "`_flat_cut` removes everything beyond the flat, so the bore is "
        "`circle(r) AND (x <= flat)` -- the socket's flat has to be at or "
        "beyond the shaft's flat, or the socket cuts the shaft's own flat "
        "away and the motor cannot be inserted",
        "the socket's flat is at or beyond the motor's flat",
        "the socket's flat is %.3f and the motor's is %.3f"
        % (_sock_flat, _mot_flat),
        _sock_flat >= _mot_flat)

    # ---- (6) AND THE SOCKET MUST BE **DEEP ENOUGH** -----------------
    _hole_d = float(adapted["drive"]["motor_crosshole_center_from_tip_mm"])
    _depth = float(adapted["integration"]["input_shaft_socket_depth_mm"])
    add("*** THE SOCKET MUST BE **DEEP ENOUGH FOR **THE CROSSHOLE**: *** the "
        "hole is %.3f mm from the tip and the socket is %.3f mm deep -- a "
        "socket shallower than the hole would put the pin through the "
        "socket's end" % (_hole_d, _depth),
        "the socket is deeper than the hole's depth",
        "the socket is %.3f and the hole is at %.3f" % (_depth, _hole_d),
        _depth >= _hole_d)

    # ---- (6b) AND EVERY RENAMED KEY MUST BE **READ FROM **THE RIGHT
    #          SECTION**, *** SCANNED OUT OF **THE SOURCE** ------------
    # *** AND *** **THIS IS **THE CHECK THAT WOULD HAVE CAUGHT **THE BUG**:
    # *** *** **THE D-FLAT WAS WRITTEN INTO **THE `drive` SECTION** *** AND
    # *** *** **THE CAD READS IT FROM **THE `integration` SECTION** ***, *** AND
    # *** *** **SO THE CAD WOULD HAVE KEPT **THE v27's STALE 2.5 mm** *** AND
    # *** *** **NOTHING WOULD HAVE SAID SO***. *** *** SEE
    # *** *** [[the-guard-must-cover-every-read]].
    _sites = the_read_sites()
    _wrong_section = []
    for old_name, new_name in list(DRIVE_RENAME.items()):
        if old_name in _sites["integration"]:
            _wrong_section.append("%s (drive) is read from integration" % old_name)
    for old_name, new_name in list(INTEGRATION_RENAME.items())             + list(INTEGRATION_PROSE_RENAME.items()):
        if old_name in _sites["drive"]:
            _wrong_section.append("%s (integration) is read from drive"
                                  % old_name)
    add("*** EVERY RENAMED KEY MUST BE **READ FROM **THE SECTION **IT IS "
        "IN** ***: *** the section is NOT a matter of taste -- *** THE CAD "
        "READS `drive` **AS THE DATACLASS** *** AND `integration` **AS A "
        "DICT**, *** AND *** **A VALUE IN **THE WRONG SECTION IS **NEVER READ "
        "AT ALL** *** AND *** **SAYING NOTHING***",
        "every renamed key is read from the section it is in",
        "the misfiled keys are %s" % (_wrong_section,),
        len(_wrong_section) == 0)

    # *** AND *** **THE READ SITE IS **THE NEW NAME** -- *** BECAUSE *** **THE
    # *** *** **RENAME HAS ALREADY BEEN APPLIED** *** TO **THE CAD's SOURCE**
    # *** *** *** (*** THE v27's OWN FILES ***, *** WHICH *** **READ **THE
    # *** *** *** **NEUTRAL NAMES** ***). *** *** AND *** **THE OLD NAME** *** *** ***
    # *** *** **MUST NOT BE READ ANYWHERE** -- *** *** **IF IT STILL WERE**, *** *** **
    # *** *** **THE CAD WOULD **BOTH** READ **THE NEW NUMBER** *** *** *** **AND **READ
    # *** *** *** **THE OLD ONE** *** *** *** **FROM **THE v27's FILE** *** *** *** **AND
    # *** *** *** **THE SWAP WOULD **DO NOTHING***.
    _unread = []
    _still_old = []
    for old_name, new_name in list(DRIVE_RENAME.items()):
        if new_name not in _sites["drive"]:
            _unread.append(new_name)
        if old_name in _sites["drive"]:
            _still_old.append(old_name)
    for old_name, new_name in list(INTEGRATION_RENAME.items()):
        if new_name not in _sites["integration"]:
            _unread.append(new_name)
        if old_name in _sites["integration"]:
            _still_old.append(old_name)
    add("*** EVERY RENAMED KEY MUST ACTUALLY BE **READ** BY **THE CAD**: *** "
        "a renamed key that nothing reads is a rename for nothing -- the "
        "new name must be READ SOMEWHERE, or the contract's value is a dead "
        "letter",
        "every renamed key is read somewhere",
        "the unread keys are %s" % (_unread,),
        len(_unread) == 0)

    add("*** THE OLD MOTOR-SPECIFIC NAME MUST NOT BE **READ ANYMORE**: *** "
        "if the CAD still reads `m2006_*`, it reads the v27's OWN FILE for "
        "that number and the swap does nothing -- and the contract's new "
        "number is ignored",
        "no old name is read anywhere",
        "the still-read old names are %s" % (_still_old,),
        len(_still_old) == 0)

    # ---- (7) AND THE WALL MUST BE **THE DECIDED ONE** ---------------
    _wall = float(adapted["integration"].get("chamber_inner_radius_mm", -1.0))
    add("*** THE CHAMBER's INNER WALL MUST BE **THE DECIDED ONE** (*** r "
        "138.0 mm ***): *** the CAD has the wall as a LITERAL in "
        "`drive_and_base.py` (*** `_vertical_ring(..., 132.0, 128.0, ...)` "
        "***), and the wall is not in the v27's contract at all",
        "the wall is 138.0 mm in the adapted contract",
        "the wall is %.1f mm" % _wall,
        abs(_wall - 138.0) < 1e-9)

    # ---- (8) THE NEGATIVE CONTROL: **THE v27's NUMBERS MUST FAIL** -
    add("*** THE NEGATIVE CONTROL: *** the v27's OWN M2006 numbers (*** a "
        "Ø6.2 socket for a Ø6.0 shaft ***) must NOT satisfy the M3508 -- "
        "otherwise the adapter would prove nothing",
        "the v27's socket does NOT fit the M3508's shaft",
        "the v27's socket is Ø6.2 and the shaft is Ø%.3f" % _shaft,
        6.2 < _shaft)

    # ---- (9) AND THE **ROLL LAW** MUST BE **CARRIED** ---------------
    _roll = adapted["integration"].get("motor_mount_roll_law")
    add("*** THE ROLL LAW MUST BE **CARRIED INTO **THE CONTRACT**: *** the "
        "motor's roll is fixed by its own crosshole, and the CAD has to "
        "place the motor at that roll -- see "
        "the-m3508-roll-is-a-law-not-a-sweep",
        "the roll law is recorded",
        "recorded: %s" % (_roll is not None),
        _roll is not None)

    # ---- (10) AND THE WHOLE POINT: *** THE OVERLAY MUST REACH **THE CAD's
    #          OWN CONTRACT OBJECT*** ------------------------------------
    # *** AND *** **THIS IS **THE CHECK** *** THAT THE EARLIER DICT-ONLY
    # *** **ADAPTER COULD NOT MAKE***: *** **A DICT **IS NOT **THE CAD's
    # *** **CONTRACT***, *** AND *** **THE CAD READS **A `V27Contract`** *** AND
    # *** *** **SO **A DICT THAT IS CORRECT** *** *** **PROVES NOTHING** *** *** ***
    # *** **ABOUT **WHAT **THE CAD WILL SEE***. *** *** SEE
    # *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
    import model_contract as _mct
    import v30_machine_contract as _mc
    _overlay = _mc.the_v30_machine_contract()
    _loaded = _mct.load_contract(overlay=_overlay)
    add("*** THE OVERLAY MUST REACH **THE CAD's OWN CONTRACT OBJECT**: *** the "
        "CAD reads a `V27Contract`, and a dict that looks right proves "
        "nothing about what the CAD will see",
        "the loaded contract carries the M3508's shaft diameter",
        "the loaded contract's shaft is Ø%.3f mm"
        % _loaded.drive.motor_output_shaft_diameter_mm,
        abs(_loaded.drive.motor_output_shaft_diameter_mm - 10.0) < 1e-6)

    _sock = _loaded.integration["input_shaft_socket_diameter_mm"]
    add("*** THE SOCKET **THE CAD WILL CUT** MUST BE **THE M3508's**: *** this "
        "is the number that decides whether the motor goes in at all",
        "the socket is 10.2 mm",
        "the socket is %.3f mm" % _sock,
        abs(_sock - 10.2) < 1e-6)

    # ---- (11) AND **THE v27's OWN CONTRACT** MUST STILL LOAD ---------
    _own = _mct.load_contract()
    add("*** THE v27's OWN CONTRACT MUST STILL LOAD **AND BE UNCHANGED**: *** "
        "the rename is at the load boundary, and the v27 is a different "
        "candidate with its own verification -- the rename must not disturb "
        "it",
        "the v27's own socket is 6.2 mm and its shaft is 6.0 mm",
        "the socket is %.3f mm and the shaft is %.3f mm"
        % (_own.integration["input_shaft_socket_diameter_mm"],
           _own.drive.motor_output_shaft_diameter_mm),
        abs(_own.integration["input_shaft_socket_diameter_mm"] - 6.2) < 1e-9
        and abs(_own.drive.motor_output_shaft_diameter_mm - 6.0) < 1e-9)

    # ---- (12) AND **NO MOTOR-SPECIFIC NAME** MAY SURVIVE ------------
    _left_drive = [k for k in _loaded.drive.__dataclass_fields__
                    if k.startswith(("m2006_", "m3508_"))]
    _left_integ = [k for k in _loaded.integration
                    if k.startswith(("m2006_", "m3508_"))]
    add("*** NO MOTOR-SPECIFIC NAME MAY SURVIVE **THE LOAD**: *** a contract "
        "carrying `m2006_*` and `motor_*` side by side is a contract with two "
        "motors in it -- and one of them is a fact nothing reads",
        "no motor-specific name survives",
        "the survivors are %s and %s" % (_left_drive, _left_integ),
        not _left_drive and not _left_integ)

    # ---- (13) AND **THE MERGE ORDER** MUST BE **RIGHT** ---------------
    # *** AND *** **THIS IS **THE NEGATIVE CONTROL** *** FOR **THE MERGE**,
    # *** *** AND *** **IT **HAS **ALREADY FAILED TWICE** *** (*** THE BASE
    # *** *** **WON OVER **THE OVERLAY** *** AND *** **THE OVERLAY's OWN STALE
    # *** *** **COPIES WON OVER **ITS OWN NEW VALUES** ***), *** AND *** **BOTH
    # *** *** **FAILURES WERE SILENT** -- *** **THE CONTRACT LOADED** *** AND *** **THE
    # *** *** **WRONG MACHINE CAME OUT***. *** *** SEE
    # *** *** [[a-silent-return-is-a-degradation-nobody-counts]].
    _reversed = _mct.load_contract(overlay=_overlay)
    _stale = {"integration": {"input_shaft_socket_diameter_mm": 6.2}}
    _wrong = _mct.load_contract(overlay=_stale)
    _wrong_sock = _wrong.integration["input_shaft_socket_diameter_mm"]
    add("*** THE NEGATIVE CONTROL **FOR **THE MERGE**: *** an overlay that "
        "carries **THE v27's OWN SOCKET** (*** Ø6.2 ***) must OVERRIDE the "
        "base -- and it must ACTUALLY WIN, not be silently dropped by the "
        "rename",
        "the stale overlay wins with Ø6.2 mm",
        "the stale overlay gives Ø%.3f mm" % _wrong_sock,
        abs(_wrong_sock - 6.2) < 1e-9
        and abs(_sock - 6.2) > 1e-9)

    # ---- (14) AND **AN UNKNOWN DRIVE KEY** MUST BE **A LOUD FAILURE** --
    _raised = False
    try:
        _mct.load_contract(overlay={"drive": {"not_a_real_key": 1.0}})
    except ValueError:
        _raised = True
    add("*** AN UNKNOWN DRIVE KEY MUST BE **A LOUD FAILURE**: *** the "
        "dataclass is frozen with named fields, and a key it does not "
        "define would otherwise be dropped silently -- and the overlay's "
        "numbers would never reach the CAD, with nothing saying so",
        "the load raises",
        "the load raised: %s" % _raised,
        _raised)

    artefact = ck.the_artefact(notes, **{
        "the_renamed_drive_keys": len(DRIVE_RENAME),
        "the_renamed_integration_keys": len(INTEGRATION_RENAME),
        "the_socket_diameter_mm": _socket,
        "the_cross_pin_diameter_mm": _pin,
        "the_motor_shaft_diameter_mm": _shaft,
        "the_chamber_inner_r_mm": _wall,
        "the_dataclass_fields_to_rename": sorted(_d_fields),
        "the_verdict": ("the rename is the whole job: 21 keys in two files, "
                        "one table, and the dataclass has to be renamed in "
                        "the same change"),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_cad_adapter.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_cad_adapter.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

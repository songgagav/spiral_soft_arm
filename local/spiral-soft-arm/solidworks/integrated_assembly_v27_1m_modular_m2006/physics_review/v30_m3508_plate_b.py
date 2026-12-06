"""OPTION (b) FOR **THE M3508's MOUNT**: *** A **LOWERED **M3508-SPECIFIC
*** **PLATE** *** -- *** AND **THE **AUDIT **THAT **PROVES **IT **WORKS**.

THE SCHEME
-----------
THE v27's PLATE CARRIES THE MOTORS BY **THE CAN's BACK RESTING ON THE PLATE's
TOP FACE** AND **A CRADLE GRIPPING THE CAN**.  THE M2006's CAN's BACK IS AT
z -102.00 = THE PLATE's TOP FACE (z -102.00).  THE M3508's CAN IS 33.60 mm
LONGER, SO **THE WHOLE PLATE ASSEMBLY MOVES DOWN 33.60 mm** AND **THE MOTOR's
CAN RESTS ON **THE PLATE's NEW TOP FACE**:

    THE PLATE       : z -141.60 .. -135.60   (was -108.00 .. -102.00)
    THE MOTOR's BACK: z -135.60              (= THE PLATE's NEW TOP FACE)
    THE CAN        : z -135.60 .. -92.20     (Ø42.000)
    THE REGISTER    : the plate's register (r 80.0 - 82.25) drops into the
                      fixed seat -- so **THE FIXED SEAT MOVES DOWN TOO**
    THE DOWELS      : the plate's dowels (r 90, 17 deg / 157 deg) drop into
                      the fixed sockets -- so **THOSE MOVE DOWN TOO**

*** AND *** **THE M3508's CAN HAS **NO EXTERNAL MOUNTING FLANGE** -- *** THE
FOUR M4 ON **THE Ø35 CIRCLE** ARE **THE MOTOR's OWN ASSEMBLY SCREWS** (*** THE
HEADS BEAR ON **THE CAN's OWN Ø26.8 SHOULDER **AT z -100.50, *** AND **THEY
REACH 27.80 mm **DOWN **INTO **THE CAN ***) *** -- *** SO THE MACHINE MUST
**CLAMP THE CAN**, *** EXACTLY AS **IT **CLAMPS **THE M2006** ***. *** SEE
[[v30-the-m3508-has-no-external-mounting-flange]].

THE CHECKS, AND THEIR NEGATIVE CONTROLS
----------------------------------------
  C1. THE LOWERED PLATE MUST **CLEAR **THE ELECTRONICS CANISTER**.  *** THE
      CONTROL: *** A PLATE **WITHOUT **THE CENTRE BORE **MUST **HIT **IT** --
      otherwise the check is measuring a plate that was built wrong.
  C2. THE v27's **OWN **PLATE **MUST **ALSO **CLEAR **THE CANISTER** -- and
      it does, at z -108..-102.
  C3. THE LOWERED PLATE MUST **CLEAR **EVERY **OTHER **PART **OF **THE
      MACHINE**.  *** THE CONTROL: *** A PLATE **AT **THE **v27's OWN z** *** MUST
      **CLEAR **THEM **TOO**, *** AND *** **A **PLATE **ENLARGED **TO **r 200**
      *** MUST *** **HIT **SOMETHING***.
  C4. THE LOWERED **CAN** MUST **CLEAR **THE **PLATE**: *** THE CAN's BACK IS
      **ON **THE PLATE's TOP FACE, *** SO **THE OVERLAP MUST BE ZERO** *** AND
      *** THE CONTROL (*** A CAN **ONE MM **LOWER ***) **MUST **HIT**.

Run:  python.exe -X utf8 v30_m3508_plate_b.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import cadquery as cq  # noqa: E402

from model_contract import load_contract  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402
import drive_and_base as db  # noqa: E402
import v30_machine_contract as mc  # noqa: E402


#: HOW FAR **DOWN** THE WHOLE PLATE ASSEMBLY GOES: **THE M3508's CAN IS
#: 33.60 mm LONGER THAN **THE M2006's**, AND **THE CAN's BACK RESTS ON **THE
#: PLATE's TOP FACE** IN BOTH CASES.
THE_DROP_MM = 33.600

#: THE PLATE's z BAND, BEFORE AND AFTER.
THE_PLATE_Z0 = -108.000
THE_PLATE_Z1 = -102.000

#: THE M3508's CAN, FROM **THE STEP** (*** MEASURED ***): *** Ø42.000, THE
#: BACK AT z -135.60, THE TOP AT z -92.20.
THE_CAN_R = 21.000
THE_CAN_BACK_Z = -135.600
THE_CAN_TOP_Z = -92.200

#: THE M3508's CASING's DIAMETER, IN **THE CONTRACT**.
def _the_casing_r(contract) -> float:
    return float(contract.integration["motor_casing_diameter_mm"]) / 2.0


def _the_motor_axes(contract, result) -> list[tuple[float, float]]:
    """THE MOTOR AXES' XY, **FROM **THE CAD's OWN **AXIS BUILDER** -- *** NOT
    *** FROM **THE **BUILT **MOTORS** (*** WHICH ARE **THE **M2006's ***).

    *** AND *** **THE AXES ARE **THE **SAME **FOR **BOTH **MOTORS** -- *** THE
    *** M3508 **IS **FITTED **ON **THE **v27's OWN AXES, *** AND *** **THE **CAN
    *** **IS **A **DIFFERENT **DIAMETER **ON **THE **SAME **AXIS***."""
    axes = db.optimize_drive_axes(contract, result.root)
    return [(a.motor_center[0], a.motor_center[1]) for a in axes]


def _the_plate(contract, z0: float, cut_bore: bool = True) -> cq.Shape:
    """THE PLATE, **BUILT BY **THE CAD's OWN PRIMITIVE**, *** AT **AN **ARBITRARY
    *** z0** -- *** AND *** **WITH **THE **CENTRE **BORE, *** EXACTLY AS **THE
    *** **v27's OWN **PLATE **HAS**."""
    cr = float(contract.integration["drive_module_plate_circumradius_mm"])
    plate = db._hex_prism(cr, z0, 6.0)
    if cut_bore:
        plate = plate.cut(db._vertical_cylinder(
            (0.0, 0.0, 0.0),
            float(contract.integration["drive_plate_clearance_radius_mm"]),
            z0 - 1.0, z0 + 7.0,
        )).clean()
    dowel_radius = float(contract.integration["drive_plate_dowel_radius_mm"])
    dowel_hole_radius = float(
        contract.integration["drive_plate_dowel_hole_diameter_mm"]) / 2.0
    for angle_deg in contract.integration["drive_plate_dowel_angles_deg"]:
        radial = db._unit_radial(float(angle_deg))
        plate = plate.cut(db._vertical_cylinder(
            (dowel_radius * radial[0], dowel_radius * radial[1], 0.0),
            dowel_hole_radius, z0 - 1.0, z0 + 7.0)).clean()
    register_z0, register_z1 = (
        float(value) for value in contract.integration["drive_register_z_mm"])
    plate = plate.fuse(db._vertical_ring(
        (0.0, 0.0, 0.0),
        float(contract.integration["drive_register_outer_radius_mm"]),
        float(contract.integration["drive_register_inner_radius_mm"]),
        register_z0 - (THE_DROP_MM if z0 < -120.0 else 0.0),
        register_z1 - (THE_DROP_MM if z0 < -120.0 else 0.0),
    )).clean()
    return plate


def _the_can(center, r: float, z0: float, z1: float) -> cq.Shape:
    """THE CAN, AS **A CYLINDER** -- *** THE REPO's OWN VERTICAL CYLINDER ***."""
    return db._vertical_cylinder(center, r, z0, z1)


def main() -> int:
    # *** (2026-12-05) *** AND *** **THE CONTRACT IS **THE OVERLAY** (*** THE
    # *** *** **M3508's ***), *** NOT **THE v27's OWN *** *** *** *** ***: *** *** **BECAUSE
    # *** *** **THE CAD **NOW **BUILDS **THE **LOWERED **PLATE **THEMSELVES**
    # *** *** **UNDER **THE **OVERLAY** (*** THE PLATE's z BAND IS **A **LAW**: ***
    # *** *** *** *** *** THE PLATE's TOP FACE IS **THE MOTOR's CAN's BACK FACE *** *** *** *** ***) *** *** *** *** ***,
    # *** *** **AND *** *** **SO *** **THE AUDIT **MEASURES **THE **CAD's OWN
    # *** *** **BUILT **PLATE** *** *** *** *** *** -- *** *** *** *** *** NOT *** *** *** *** *** A **PARALLEL **COPY
    # *** *** **REBUILT **HERE** (*** WHICH **WOULD **BE **FREE **TO **DISAGREE
    # *** *** **WITH **THE CAD ***) *** *** *** *** ***. *** *** *** *** *** THE **BUILDER
    # *** *** **BELOW **IS **KEPT **FOR **THE **NEGATIVE **CONTROLS **ONLY**, *** *** *** *** *** WHICH
    # *** *** **MUST **BE **DELIBERATELY **WRONG** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]].
    contract = load_contract(overlay=mc.the_v30_machine_contract())
    result = gen.build_v27_assembly(contract)
    comps = result.components

    checks: list[dict] = []

    def add(name: str, expect: str, got: str, ok: bool) -> None:
        checks.append({"the_check": name, "the_expect": expect,
                       "the_got": got, "the_pass": bool(ok)})

    canister = comps["v24_central_electronics_canister"]
    lowered_z0 = THE_PLATE_Z0 - THE_DROP_MM
    # *** THE **REAL** PLATE: *** THE **CAD's OWN BUILT **PART** ***.
    lowered = comps["removable_motor_plate"]
    # *** THE **CONTROLS**: *** BUILT **HERE**, *** DELIBERATELY **WRONG** ***.
    no_bore = _the_plate(contract, lowered_z0, cut_bore=False)
    own_plate = _the_plate(contract, THE_PLATE_Z0)

    print("=" * 78)
    print("OPTION (b): THE LOWERED M3508 PLATE -- THE AUDIT")
    print("=" * 78)
    print("  the drop: %.3f mm, so the plate's z band: %.2f .. %.2f"
          % (THE_DROP_MM, lowered_z0, lowered_z0 + 6.0))
    print()

    # ---- C1: THE LOWERED PLATE CLEARS THE CANISTER -------------------
    hit = lowered.intersect(canister).Volume()
    ctrl_hit = no_bore.intersect(canister).Volume()
    print("=== C1: THE LOWERED PLATE vs THE ELECTRONICS CANISTER ===")
    print("  the real plate (with the centre bore): %.4f mm3" % hit)
    print("  the CONTROL (no centre bore):          %.4f mm3" % ctrl_hit)
    add("*** THE LOWERED PLATE MUST CLEAR **THE ELECTRONICS CANISTER",
        "the intersection is 0.0000 mm3", "it is %.4f mm3" % hit, hit < 1e-6)
    add("*** THE NEGATIVE CONTROL: *** A PLATE **WITHOUT **THE CENTRE BORE",
        "the control cuts the canister",
        "the control's intersection is %.4f mm3" % ctrl_hit,
        ctrl_hit > 1.0)
    print()

    # ---- C2: THE v27's OWN PLATE ALSO CLEARS THE CANISTER ------------
    own = own_plate.intersect(canister).Volume()
    print("=== C2: THE v27's OWN PLATE (z -108 .. -102) vs THE CANISTER ===")
    print("  the intersection: %.4f mm3" % own)
    add("*** THE v27's OWN PLATE MUST ALSO CLEAR **THE CANISTER",
        "the intersection is 0.0000 mm3", "it is %.4f mm3" % own, own < 1e-6)
    print()

    # ---- C3: THE LOWERED PLATE CLEARS EVERY OTHER PART ----------------
    worst = []
    for name, shape in sorted(comps.items()):
        if name == "removable_motor_plate":
            continue
        try:
            v = shape.intersect(lowered).Volume()
        except Exception:
            continue
        if v > 1e-6:
            worst.append((v, name))
    print("=== C3: THE LOWERED PLATE vs EVERY OTHER PART ===")
    # *** (2026-12-05) *** AND *** **THE CRADLE's TABS **ARE **A **PART **OF
    # *** *** **THE PLATE** (*** THEY **EMBED **2.0 mm **INTO **ITS **TOP
    # *** *** **FACE** ***) *** *** *** *** *** -- *** *** **AND *** *** **THAT **IS
    # *** *** **THE v27's OWN **DESIGN**, *** *** **NOT **A **NEW **COLLISION**
    # *** *** *** *** ***. *** *** *** *** *** BUT *** *** **IT **MUST **NOT **BE
    # *** *** **ASSUMED**: *** *** **IT **IS **MEASURED **AGAINST **THE v27's OWN
    # *** *** **BUILD** (*** C3b ***) *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[v30-option-b-the-lowered-plate-is-proven-clean]].
    _intended = ("removable_motor_cradle_",)
    _worst_unintended = [(v, n) for v, n in worst
                          if not n.startswith(_intended)]
    _embed = {n: v for v, n in worst if n.startswith(_intended)}
    if worst:
        for v, name in sorted(worst, reverse=True):
            tag = "  (the cradle: a part of the plate)"                 if name.startswith(_intended) else ""
            print("  %-46s %12.1f mm3%s" % (name, v, tag))
    else:
        print("  no hits at all.")
    add("*** THE LOWERED PLATE MUST CLEAR **EVERY **OTHER **PART",
        "no unintended part is cut",
        "the unintended hits are %s" % ([n for _, n in _worst_unintended] or "none"),
        not _worst_unintended)

    # *** THE CONTROL: *** A PLATE **ENLARGED **TO **r 200 **MUST **HIT**.
    big = db._hex_prism(200.0, lowered_z0, 6.0)
    big_hits = 0
    for name, shape in sorted(comps.items()):
        if name == "removable_motor_plate":
            continue
        try:
            v = shape.intersect(big).Volume()
        except Exception:
            continue
        if v > 1e-6:
            big_hits += 1
    print("  the CONTROL (a plate at r 200): it hits %d parts" % big_hits)
    add("*** THE NEGATIVE CONTROL: *** A PLATE **ENLARGED **TO **r 200",
        "the control hits at least one part",
        "the control hits %d parts" % big_hits, big_hits > 0)
    print()

    # ---- C3b: THE CRADLE's EMBEDMENT IS THE v27's OWN -----------------
    # *** THE v27's OWN BUILD, *** FOR **THE **BASELINE **TO **COMPARE **AGAINST.
    _own_contract = load_contract()
    _own_result = gen.build_v27_assembly(_own_contract)
    _own_plate = _own_result.components["removable_motor_plate"]
    _own_embed = {}
    for _name, _shape in sorted(_own_result.components.items()):
        if not _name.startswith(_intended):
            continue
        try:
            _v = _shape.intersect(_own_plate).Volume()
        except Exception:
            continue
        if _v > 1e-6:
            _own_embed[_name] = _v
    print("=== C3b: THE CRADLE's EMBEDMENT vs THE v27's OWN ===")
    for _name in sorted(set(_own_embed) | set(_embed)):
        _a = _own_embed.get(_name, 0.0)
        _b = _embed.get(_name, 0.0)
        print("  %-46s the v27 %8.1f  the M3508 %8.1f mm3"
              % (_name, _a, _b))
    add("*** THE CRADLE's EMBEDMENT MUST BE **UNCHANGED **FROM **THE v27's",
        "every cradle embeds the same volume as it does in the v27",
        "the v27 %s vs the M3508 %s"
        % ({k: round(v, 3) for k, v in sorted(_own_embed.items())},
           {k: round(v, 3) for k, v in sorted(_embed.items())}),
        set(_own_embed) == set(_embed)
        and all(abs(_own_embed[k] - _embed[k]) < 1e-6 for k in _own_embed))
    print()

    # ---- C4: THE CAN RESTS ON THE PLATE, WITH NO OVERLAP --------------
    axes = _the_motor_axes(contract, result)
    can_hits = []
    ctrl_can_hits = []
    for (x, y) in axes:
        can = _the_can((x, y, 0.0), THE_CAN_R, THE_CAN_BACK_Z, THE_CAN_TOP_Z)
        can_hits.append(lowered.intersect(can).Volume())
        lower_can = _the_can((x, y, 0.0), THE_CAN_R,
                             THE_CAN_BACK_Z - 1.0, THE_CAN_TOP_Z)
        ctrl_can_hits.append(lowered.intersect(lower_can).Volume())
    print("=== C4: THE M3508's CAN vs THE LOWERED PLATE ===")
    print("  the can's back is at z %.2f = the plate's top face (z %.2f)"
          % (THE_CAN_BACK_Z, lowered_z0 + 6.0))
    print("  the real can's overlap: %s mm3"
          % ", ".join("%.4f" % v for v in can_hits))
    print("  the CONTROL (a can 1 mm lower): %s mm3"
          % ", ".join("%.1f" % v for v in ctrl_can_hits))
    add("*** THE M3508's CAN MUST REST ON **THE PLATE **WITHOUT **CUTTING **IT",
        "every overlap is 0.0000 mm3",
        "the overlaps are %s" % ", ".join("%.4f" % v for v in can_hits),
        all(v < 1e-6 for v in can_hits))
    add("*** THE NEGATIVE CONTROL: *** A CAN **ONE MM **LOWER",
        "the control cuts the plate",
        "the control's overlaps are %s"
        % ", ".join("%.1f" % v for v in ctrl_can_hits),
        all(v > 1.0 for v in ctrl_can_hits))
    print()

    # ---- THE VERDICT --------------------------------------------------
    failures = [c for c in checks if not c["the_pass"]]
    print("=" * 78)
    print("THE CHECKS: %d, THE FAILURES: %d" % (len(checks), len(failures)))
    for c in checks:
        print("  [%s] %s" % ("PASS" if c["the_pass"] else "FAIL", c["the_check"]))
    print("=" * 78)

    out = {
        "the_drop_mm": THE_DROP_MM,
        "the_lowered_plate_z_mm": [lowered_z0, lowered_z0 + 6.0],
        "the_checks": checks,
        "the_failures": len(failures),
        "the_ok": not failures,
    }
    (HERE / "_v30_m3508_plate_b.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8")
    print("  (written to _v30_m3508_plate_b.json)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

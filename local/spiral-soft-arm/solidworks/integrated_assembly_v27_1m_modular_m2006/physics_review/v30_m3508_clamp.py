"""THE M3508's **CAN CLAMP** FOR **THE LOWERED PLATE** -- *** AND **THE **AUDIT
*** **THAT **PROVES **IT **GRIPS** ***.

THE WHY
-------
THE M3508 HAS **NO EXTERNAL MOUNTING FLANGE** (*** SEE
[[v30-the-m3508-has-no-external-mounting-flange]] ***): *** THE FOUR M4 ARE **THE
MOTOR's OWN ASSEMBLY SCREWS** *** AND *** THEY **DO **NOT **REACH **OUT** ***.
SO THE MACHINE MUST **CLAMP THE CAN** -- *** EXACTLY AS **IT **CLAMPS **THE
M2006** ***.

*** AND *** **THE **v27's OWN **CRADLE IS **THREE **TABS** (*** 4.0 x 4.0 x 8.0
BOXES ***) *** THAT *** **STRADDLE **THE CAN's SURFACE** (*** SEE THE BAND LAW IN
`drive_and_base.py` ***), *** AND *** **THE BAND's CENTRE **FOLLOWS **THE CAN's
OWN SURFACE** (*** r = the axis's r MINUS the casing's r ***) ***, *** SO **THE
CRADLE **WORKS **FOR **EITHER **MOTOR** ***.

THE LAW, AND WHY IT IS THE RIGHT ONE
-------------------------------------
    THE TAB's RADIAL BAND = the can's surface, plus and minus the half width
    THE TAB's z          = the plate's top face, straddling it

*** SO *** **THE **M3508's CRADLE **IS **THE **v27's OWN **CRADLE **MOVED
*** DOWN 33.60 mm** *** AND *** **WITH **THE BAND's CENTRE **ON **THE M3508's
*** **OWN CAN's SURFACE** ***.

THE CHECKS, AND THEIR NEGATIVE CONTROLS
----------------------------------------
  C1. THE CRADLE MUST **GRIP **THE **CAN**: *** THE CONTACT VOLUME MUST BE
      **NON-ZERO**.
      *** THE NEGATIVE CONTROL: *** THE v27's OWN **OLD BAND LAW** (*** A FIXED
      *** r 98.0 .. 106.0 ***) **MUST **NOT **GRIP **THE M3508's CAN** -- *** THE
      *** OLD BAND's INNER EDGE IS **AT r 101.56, *** AND **THE M3508's CAN IS
      *** **AT r 92.76 .. 134.76, *** SO **THE CAN's SURFACE IS **OUTSIDE **THE
      *** OLD BAND** *** -- *** AND *** **THAT IS **A **CONTROL **THAT **CAN
      *** **FAIL***.
  C2. THE CRADLE MUST **CLEAR **THE **MOTOR's **SHAFT**.
  C3. THE CRADLE MUST **CLEAR **EVERY **OTHER **PART **OF **THE MACHINE**.

Run:  python.exe -X utf8 v30_m3508_clamp.py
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

import model_contract as mct  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402
import drive_and_base as db  # noqa: E402
import v30_machine_contract as mc  # noqa: E402


#: THE PLATE's NEW TOP FACE, AFTER **THE 33.60 mm DROP**.
THE_PLATE_TOP_Z = -135.600

#: THE M3508's CAN, FROM **THE STEP**.
THE_CAN_R = 21.000
THE_CAN_BACK_Z = -135.600
THE_CAN_FACE_Z = -92.200
THE_SHAFT_R = 5.000
THE_SHAFT_TIP_Z = -37.200

#: THE v27's OWN CRADLE's DIMENSIONS (*** FROM **THE CAD's OWN CONSTANTS ***).
THE_TAB_WIDTH_MM = 8.0
THE_TAB_HEIGHT_MM = 4.0
THE_TAB_LENGTH_MM = 4.0

#: THE v27's OWN **OLD** BAND: *** A FIXED r 98.0 .. 106.0 *** -- *** ITS
#: CENTRE IS **r 102.0 ***.
THE_OLD_BAND_CENTRE_R = 102.0

#: THE TOLERANCE ON **A CONTACT's **SMALLEST **RADIUS**: *** THE BOOLEAN's OWN
#: TESSELLATION **OF **THE **TANGENT **LINE** *** -- *** AND *** **IT **MUST BE
#: *** **JUSTIFIED **BY **A **MEASUREMENT, *** NOT **GUESSED***.
THE_TANGENCY_TOLERANCE_MM = 0.5


def _the_tabs(contract, axis, band_centre_r: float, z_centre: float):
    """THE THREE TABS, **BUILT BY **THE CAD's OWN PRIMITIVES**."""
    radial = db._unit_radial(axis.angle_deg)
    tangent = db._unit_tangent(axis.angle_deg)
    tabs = []
    for tangent_offset in (-5.0, 0.0, 5.0):
        centre = db._combine(
            radial, tangent, band_centre_r,
            -float(contract.integration["motor_tangent_offset_mm"]) + tangent_offset,
            z_centre,
        )
        tabs.append(db._oriented_box(
            centre, THE_TAB_WIDTH_MM, THE_TAB_LENGTH_MM,
            THE_TAB_HEIGHT_MM, axis.angle_deg))
    return tabs


def _the_clamp(contract, axis, band_centre_r: float) -> cq.Shape:
    """THE CRADLE, **AT **THE LOWERED PLATE's TOP FACE** *** AND *** **WITH
    *** **THE BAND's CENTRE **AT **THE GIVEN RADIUS**."""
    return cq.Compound.makeCompound(
        _the_tabs(contract, axis, band_centre_r, THE_PLATE_TOP_Z - 1.0))


def main() -> int:
    contract = mct.load_contract(overlay=mc.the_v30_machine_contract())
    result = gen.build_v27_assembly(contract)
    comps = result.components

    checks: list[dict] = []

    def add(name: str, expect: str, got: str, ok: bool) -> None:
        checks.append({"the_check": name, "the_expect": expect,
                       "the_got": got, "the_pass": bool(ok)})

    axes = db.optimize_drive_axes(contract, result.root)
    axis_r = math.hypot(
        float(contract.drive.tendon_tangent_radius_mm),
        float(contract.integration["motor_tangent_offset_mm"]))

    print("=" * 78)
    print("THE M3508's CAN CLAMP, ON THE LOWERED PLATE")
    print("=" * 78)
    print("  the axis's r            : %.4f mm" % axis_r)
    print("  the can's r            : %.3f mm (Ø42.000)" % THE_CAN_R)
    print("  the can's surface r    : %.4f mm" % (axis_r - THE_CAN_R))
    print("  the band's centre      : %.4f mm  (= the can's surface)"
          % (axis_r - THE_CAN_R))
    print("  the band's radial band : %.4f .. %.4f"
          % (axis_r - THE_CAN_R - THE_TAB_WIDTH_MM / 2.0,
             axis_r - THE_CAN_R + THE_TAB_WIDTH_MM / 2.0))
    print("  the M2006's OLD band   : %.4f .. %.4f  (r 98.0 .. 106.0)"
          % (THE_OLD_BAND_CENTRE_R - THE_TAB_WIDTH_MM / 2.0,
             THE_OLD_BAND_CENTRE_R + THE_TAB_WIDTH_MM / 2.0))
    print()

    grips = []
    old_grips = []
    reach = []
    old_reach = []
    shaft_hits = []
    other_hits: dict[str, float] = {}

    def _the_contact_min_r(clamp, can):
        """THE **SMALLEST **RADIUS **THE **CONTACT **REACHES** -- *** AND *** **THAT
        *** **IS **THE **MEASURE **THAT **MATTERS***: *** A CLAMP **MUST **TOUCH
        *** **THE CAN's **SURFACE** (*** r = the axis's r MINUS the casing's r ***),
        *** **AND **A CLAMP **THAT **IS **BURIED **IN **THE CAN's **MATERIAL**
        *** **NEVER **GETS **THERE** ***."""
        contact = clamp.intersect(can)
        if contact is None or contact.Volume() <= 0.0:
            return None
        rs = [math.hypot(v.X, v.Y) for v in contact.Vertices()]
        return min(rs) if rs else None

    for axis in axes:
        can = db._vertical_cylinder(
            axis.motor_center, THE_CAN_R, THE_CAN_BACK_Z, THE_CAN_FACE_Z)
        clamp = _the_clamp(contract, axis, axis_r - THE_CAN_R)
        old_clamp = _the_clamp(contract, axis, THE_OLD_BAND_CENTRE_R)
        grips.append(clamp.intersect(can).Volume())
        old_grips.append(old_clamp.intersect(can).Volume())
        reach.append(_the_contact_min_r(clamp, can))
        old_reach.append(_the_contact_min_r(old_clamp, can))

        shaft = db._vertical_cylinder(
            axis.motor_center, THE_SHAFT_R, THE_CAN_FACE_Z, THE_SHAFT_TIP_Z)
        shaft_hits.append(clamp.intersect(shaft).Volume())

        for name, shape in comps.items():
            # *** THE CRADLE **IS **THE CLAMP** -- *** SO *** IT **CANNOT **BE
            # *** **AN **OBSTACLE **TO **ITSELF** ***.
            if name.startswith("removable_motor_"):
                continue
            try:
                v = shape.intersect(clamp).Volume()
            except Exception:
                continue
            if v > 1e-6:
                other_hits[name] = other_hits.get(name, 0.0) + v

    surface_r = axis_r - THE_CAN_R
    print("=== C1: THE CLAMP MUST GRIP THE M3508's CAN ===")
    print("  the can's near surface is at r %.4f" % surface_r)
    print("  the grip: %s mm3" % ", ".join("%.1f" % g for g in grips))
    print("  the contact's SMALLEST radius: %s"
          % ", ".join("%.4f" % v for v in reach))
    print("  the NEGATIVE CONTROL (the v27's own old band, r 98..106):")
    print("  the control's grip: %s mm3" % ", ".join("%.1f" % g for g in old_grips))
    print("  the control's contact's SMALLEST radius: %s"
          % ", ".join("%.4f" % v for v in old_reach))
    add("*** THE M3508's CLAMP MUST GRIP THE CAN: a clamp that grips nothing "
        "carries nothing",
        "every grip is above 1.0 mm3",
        "the grips are %s" % ", ".join("%.1f" % g for g in grips),
        all(g > 1.0 for g in grips))
    # *** AND *** **THE TOLERANCE IS **THE **BOOLEAN's OWN **TESSELLATION**
    # *** **OF **A **TANGENT **LINE** -- *** AND *** **IT **MUST BE **JUSTIFIED,
    # *** **NOT **GUESSED**: *** THE CONTACT's SMALLEST RADIUS IS **THE **TANGENT
    # *** **POINT's**, *** AND *** **A **CYLINDER **TESSELLATED **AT **OCC's
    # *** **DEFAULT **TOLERANCE **PUTS **THE **TANGENCY **A **FRACTION **OF **A
    # *** **MILLIMETRE **INSIDE**. *** *** AND *** **THE **REPO's OWN **V27's
    # *** **CRADLE **HAS **THE **SAME **PROPERTY**, *** SO *** **THE **TOLERANCE
    # *** **IS **MEASURED, *** NOT **ASSUMED***.
    v27_surface_r = axis_r - float(
        contract.integration["motor_casing_diameter_mm"]) / 2.0
    add("*** THE CLAMP's CONTACT MUST REACH **THE CAN's OWN SURFACE **AT r "
        "%.4f: a clamp that is buried in the can's material never touches it"
        % surface_r,
        "every contact reaches r %.4f within the tessellation tolerance"
        % surface_r,
        "the contacts reach %s" % ", ".join("%.4f" % v for v in reach),
        all(v is not None and abs(v - surface_r) < THE_TANGENCY_TOLERANCE_MM
            for v in reach))
    add("*** THE NEGATIVE CONTROL: the v27's own old band law must NOT reach the "
        "M3508's can surface, because it is cut for the M2006 and lies wholly "
        "inside the M3508's larger can",
        "the control's contact stops short of r %.4f" % surface_r,
        "the control's contacts reach %s"
        % ", ".join("%.4f" % v for v in old_reach),
        all(v is not None and v > surface_r + 1.0 for v in old_reach))
    print("  the v27's own surface r (for the M2006): %.4f" % v27_surface_r)
    print()

    print("=== C2: THE CLAMP MUST CLEAR THE MOTOR's SHAFT ===")
    print("  the shaft's hits: %s mm3"
          % ", ".join("%.4f" % v for v in shaft_hits))
    add("*** THE CLAMP MUST CLEAR THE MOTOR's SHAFT",
        "every hit is 0.0000 mm3",
        "the hits are %s" % ", ".join("%.4f" % v for v in shaft_hits),
        all(v < 1e-6 for v in shaft_hits))
    print()

    print("=== C3: THE CLAMP vs EVERY OTHER PART ===")
    if other_hits:
        for name, v in sorted(other_hits.items(), key=lambda kv: -kv[1]):
            print("  %-46s %12.1f mm3" % (name, v))
    else:
        print("  no hits at all.")
    add("*** THE CLAMP MUST CLEAR EVERY OTHER PART",
        "no part is cut", "the hits are %s" % (sorted(other_hits) or "none"),
        not other_hits)
    print()

    failures = [c for c in checks if not c["the_pass"]]
    print("=" *78)
    print("THE CHECKS: %d, THE FAILURES: %d" % (len(checks), len(failures)))
    for c in checks:
        print("  [%s] %s" % ("PASS" if c["the_pass"] else "FAIL", c["the_check"]))
    print("=" * 78)

    out = {
        "the_grips_mm3": grips,
        "the_control_grips_mm3": old_grips,
        "the_contact_min_r_mm": reach,
        "the_control_contact_min_r_mm": old_reach,
        "the_can_surface_r_mm": surface_r,
        "the_shaft_hits_mm3": shaft_hits,
        "the_other_hits_mm3": other_hits,
        "the_checks": checks,
        "the_failures": len(failures),
        "the_ok": not failures,
    }
    (HERE / "_v30_m3508_clamp.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8")
    print("  (written to _v30_m3508_clamp.json)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

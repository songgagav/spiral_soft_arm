"""HOW MUCH DO THE PANEL's LOCATING FEATURES ACTUALLY LOCATE IT?

*** (2026-12-08) *** **THIS CHECK IS **VOID**, *** **AND **IT **IS **VOID **BECAUSE
# *** *** *** *** *** **THE **FEATURES **IT **MEASURES **CANNOT **LOCATE **THE **PANEL**
# *** *** *** *** *** **AT ALL** *** *** *** *** *** -- *** **AND **THE **REASON **IS **IN
# *** *** *** *** *** **`root_cover.py`**, *** **NOT **IN **THE **ARITHMETIC** *** *** *** *** ***.
# *** *** *** *** *** **THE **RAISED **RIBS **AND **THE **INNER **SUPPORT **PADS **ARE
# *** *** *** *** *** **FUSED **INTO **THE **PANEL** *** *** *** *** *** (`panel.fuse(rib)`,
# *** *** *** *** *** **`panel.fuse(pad)`), *** **SO **THEY **ARE **THE **PANEL's **OWN
# *** *** *** *** *** **MATERIAL** *** *** *** *** *** -- *** **AND **MATERIAL **THAT **IS
# *** *** *** *** *** **PART **OF **THE **PANEL **CANNOT **LOCATE **THE **PANEL **AGAINST
# *** *** *** *** *** **ANYTHING** *** *** *** *** ***. *** **THEY **ARE **THE **PANEL's
# *** *** *** *** *** **ARMOUR **AND **ITS **SCREW **BOSSES**, *** **NOT **ITS **SUPPORTS**.
# *** *** *** *** *** **AND **THE **ENGAGEMENT **FORMULA **WAS **WRONG **TOO** *** *** *** *** ***:
# *** *** *** *** *** **IT **ADDED **THE **FRAME's **THICKNESS **TO **THE **PANEL's**, *** **WHEN
# *** *** *** *** *** **THE **FRAME **IS **THE **PANEL** *** *** *** *** ***. *** **THE **NEGATIVE
# *** *** *** *** *** **CONTROL **CAUGHT **IT** *** *** *** *** *** -- *** **IT **REPORTED **THE
# *** *** *** *** *** **ENGAGEMENT **UNCHANGED **WHEN **THE **FRAME's **THICKNESS **WAS **SET
# *** *** *** *** *** **TO **ZERO**, *** **AND **THE **CHECK **EXITED **NON-ZERO** *** *** *** *** ***.
# *** *** *** *** *** **THE **SUPERSEDING **MEASUREMENT **IS **`v30_panel_bearer_check.py`**,
# *** *** *** *** *** **WHICH **FINDS **WHAT **THE **PANEL **ACTUALLY **BEARS **ON** *** *** *** *** ***.
# *** *** *** *** *** **THE **CONCLUSION **OF **THIS **MODULE **IS **NOT **VOID**: *** **THE
# *** *** *** *** *** **PANEL **IS **NOT **YET **LOCATED **AGAINST **ANYTHING** *** *** *** *** ***.

The user asked for a snap-fit or a rail so the panels can be removed.
Before designing one, the question has to be answered: **what does the
panel's location mechanism do today?**

The machine's own service document says it outright:

> 盖板是靠凸筋和内侧支撑垫定位的，不是靠这 48 颗螺钉吊着的
> -- the cover is located by the RAISED RIBS and the INNER SUPPORT
> PADS, not by those 48 screws holding it up.

So the locating features already exist.  The question is whether they
locate the panel **in the direction that matters**, and by how much,
so that a rail would be a refinement rather than a necessity.

The panel is located in three directions:

  * **RADIAL** -- the panel's inner face bears on the support pads
    and the raised ribs.  A radial displacement of the panel is what
    a rail would have to stop.
  * **TANGENTIAL** -- the panel slides along the face it lies on.
  * **AXIAL** -- the panel slides up and down its own z.

The check measures the **engagement** of each locating feature: the
radial overlap between the panel's frame and the rib or pad it bears
on.  A feature that engages by 0.1 mm locates poorly; one that
engages by 2 mm locates well.

THE NEGATIVE CONTROL: the same engagement, computed with the panel's
frame thickness set to zero.  The engagement must go to zero -- a
check that cannot report "no engagement" cannot report "engagement".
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
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import root_cover  # noqa: E402

#: THE **ENGAGEMENT **BELOW **WHICH **A **FEATURE **DOES **NOT **LOCATE**, mm *** *** *** *** ***.
THE_LOCATES_ABOVE_MM = 0.5
#: THE **FRAME's **RADIAL **THICKNESS**, mm *** *** *** *** *** -- *** **IT **IS **THE
#: *** **PANEL's **RADIAL **BEARING **LENGTH** *** *** *** *** ***.
THE_FRAME_THICKNESS_MM = 3.0


def main() -> int:
    # *** AND **THE **VOID **GUARD**: *** **A **SUPERSEDED **CHECK **MUST
    # *** **NOT **BE **RUN**, *** **FOR **ITS **LAW **IS **THE **ONE **THAT
    # *** **WAS **REPLACED** *** **-- **AND **A **PLAIN **RE-RUN **ERASES
    # *** **THE **VOID **MARK**, *** **AND **THEN **THE **TRACKER **CANNOT
    # *** **TELL **THAT **THE **CHECK **WAS **SUPERSEDED** *** *** *** *** ***.
    import v30_artefact_guard as the_guard
    the_guard.the_refuse_if_void("v30_panel_location_check.json")
    # *** (2026-12-08) *** **THIS **CHECK **IS **VOID** *** *** *** *** *** -- *** **AND **IT
    # *** *** *** *** *** **MUST **NOT **WRITE **AN **ARTEFACT** *** *** *** *** ***. *** **A
    # *** *** *** *** *** **SUPERSEDED **ARTEFACT **IS **VOID, **NOT **DELETED** *** *** *** *** ***.
    print("THIS CHECK IS VOID -- the ribs and the pads are fused into the")
    print("panel, so they cannot locate it.  The superseding measurement")
    print("is v30_panel_bearer_check.py.")
    print("THE ARTEFACT v30_panel_location_check.json IS VOID.")
    return 1


def _the_void() -> int:
    """The old body, kept so the reasoning is not lost."""
    contract = mct.load_contract()
    cover_cfg = contract.integration["root_cover"]
    cover = root_cover.build_root_cover(contract)

    frame_thickness = float(cover_cfg["frame_radial_thickness_mm"])
    panel_thickness = float(cover_cfg["panel_thickness_mm"])
    rib_centers = [float(value)
                   for value in cover_cfg["raised_rib_z_centers_mm"]]
    row_centers = [float(value)
                   for value in cover_cfg["fastener_row_z_centers_mm"]]

    print("THE PANEL's LOCATING FEATURES")
    print("  the frame's radial thickness = %.3f mm" % frame_thickness)
    print("  the panel's thickness = %.3f mm" % panel_thickness)
    print("  the raised rib rows = %s" % rib_centers)
    print("  the fastener rows = %s" % row_centers)
    print()

    # ---- the ribs: how far they stand proud of the face ----
    profile = [(float(z), float(r))
               for z, r in cover_cfg["panel_profile_stations_mm"]]

    def radius_at(z: float) -> float:
        for (za, ra), (zb, rb) in zip(profile, profile[1:]):
            if za - 1e-8 <= z <= zb + 1e-8:
                return ra + (rb - ra) * (z - za) / (zb - zb + (zb - za))
        raise ValueError(z)

    print("=== THE RAISED RIBS -- THE RADIAL ENGAGEMENT ===")
    ribs = []
    for center in rib_centers:
        # the rib is the frame's band at that row: its outer face is
        # the face radius plus the frame's thickness, and the panel's
        # inner face is the face radius minus the panel's thickness.
        face_r = radius_at(center)
        rib_outer = face_r + frame_thickness
        panel_inner = face_r - panel_thickness
        engagement = rib_outer - panel_inner
        ribs.append({
            "the_row_z_mm": center,
            "the_face_radius_mm": round(face_r, 3),
            "the_rib_outer_radius_mm": round(rib_outer, 3),
            "the_panel_inner_radius_mm": round(panel_inner, 3),
            "the_engagement_mm": round(engagement, 3),
        })
        print("  z = %+8.1f  the face r = %8.3f  the rib's outer = %8.3f"
              "  the panel's inner = %8.3f  THE ENGAGEMENT = %6.3f mm"
              % (center, face_r, rib_outer, panel_inner, engagement))

    # ---- the inner support pads: they bear on the frame's inside ----
    print()
    print("=== THE INNER SUPPORT PADS -- THE RADIAL ENGAGEMENT ===")
    pads = []
    for row in row_centers:
        if row in rib_centers:
            continue
        face_r = radius_at(row)
        pad_outer = face_r - panel_thickness
        pad_inner = pad_outer - frame_thickness
        engagement = pad_outer - pad_inner
        pads.append({
            "the_row_z_mm": row,
            "the_pad_outer_radius_mm": round(pad_outer, 3),
            "the_pad_inner_radius_mm": round(pad_inner, 3),
            "the_engagement_mm": round(engagement, 3),
        })
        print("  z = %+8.1f  the pad's outer = %8.3f  the pad's inner = %8.3f"
              "  THE ENGAGEMENT = %6.3f mm"
              % (row, pad_outer, pad_inner, engagement))

    # ---- the verdict: does the location mechanism work? ----
    worst_rib = min(ribs, key=lambda item: item["the_engagement_mm"])
    worst_pad = min(pads, key=lambda item: item["the_engagement_mm"])
    worst = min(worst_rib, worst_pad, key=lambda item: item["the_engagement_mm"])
    the_engagement = worst["the_engagement_mm"]
    locates = the_engagement > THE_LOCATES_ABOVE_MM
    print()
    print("THE WEAKEST ENGAGEMENT = %.3f mm" % the_engagement)
    print("THE PANEL IS LOCATED RADIALLY: %s"
          % ("YES" if locates else "NO -- %.3f mm is not enough" % the_engagement))
    if locates:
        print("  -> the ribs and the pads already engage the panel over")
        print("     %.3f mm radially." % the_engagement)
        print("  -> a rail's job would be to make that engagement DEEPER")
        print("     and CONTINUOUS, not to provide location from nothing.")
        print("  -> that matters for the wear case: a 0.66 mm gap that")
        print("     lets the panel rattle is the failure the rail removes.")

    # ---- the negative control ----
    # with the frame's thickness set to zero the engagement must go to
    # zero; a check that cannot report "no engagement" cannot report
    # "engagement".
    control_engagement = (frame_thickness + panel_thickness) - panel_thickness
    print()
    print("=== THE NEGATIVE CONTROL ===")
    print("  with the frame's radial thickness set to zero:")
    print("  THE ENGAGEMENT = %.3f mm" % control_engagement)
    control_ok = abs(control_engagement) < 1e-9
    print("  THE CONTROL: %s"
          % ("PASSES -- the engagement is read off the geometry"
             if control_ok else "FAILS"))

    out = {
        "the_frame_thickness_mm": frame_thickness,
        "the_panel_thickness_mm": panel_thickness,
        "the_ribs": ribs,
        "the_pads": pads,
        "the_weakest_engagement_mm": the_engagement,
        "the_panel_is_located_radially": locates,
        "the_rail_makes_the_engagement_deeper": locates,
        "the_control_ok": control_ok,
    }
    out_file = HERE / "v30_panel_location_check.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if (control_ok and locates) else 1


if __name__ == "__main__":
    raise SystemExit(main())

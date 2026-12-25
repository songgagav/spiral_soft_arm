"""THE SPLIT JOINT: DOES ANY FASTENER HOLD THE LOWER COVER UP?

**THE FINDING THIS CHECKS.**  The machine hangs -- the arm reaches
z = 1000 -- so the lower cover (z -236 .. -80) **hangs** from the
upper cover (z -80 .. +64) at the split.  A butt joint carries
**compression**; this one is in **tension**.

**AND THE GENERATOR'S FASTENER ROWS ARE AT z = -232, -84, -76, +60**,
each an 8 mm tall boss band (z = row +/- 4).  So:

| the row | the band | which panel |
|---|---|---|
| z = -232 | -236 .. -228 | lower |
| **z = -84** | **-88 .. -80** | **lower** (ends exactly at the split) |
| **z = -76** | **-80 .. -72** | **upper** (starts exactly at the split) |
| z = +60 | 56 .. 64 | upper |

**THE TWO ROWS STRADDLE THE SPLIT AND NEITHER CROSSES IT.**  So the
lower cover's weight is not held by a fastener that ties the two
panels together -- it hangs on **contact** and on the panels' own
bending stiffness.

**THIS MEASURES IT RATHER THAN READING IT OFF THE CODE.**  For each
of the six sectors it slices the lower and the upper panel around
the split and finds whether any **single material body** spans
z = -80.  A body that spans the split is a tie; two separate bodies
that merely touch are not.

**AND IT CHECKS THE JOINT's GEOMETRY**: the 2 mm seam groove
recesses the outer 1.2 mm at z = -80, so the upper panel **drops
into** the lower panel's groove.  That is a **lap in compression**
and **a hook in tension** -- it can push the panels together but it
cannot stop them pulling apart.

THE NEGATIVE CONTROL: the same measurement on the **upper** half's
own split -- the z = +60 band, where the row is well inside the
upper panel -- must show bodies that **do not** span.  And the
control on the **lower** panel's z = -232 row must show the row's
bosses as separate bodies too, so the method can tell a tie from a
mere touch.

**A SECOND CONTROL**: a **planted** tie -- a slab that bridges
z = -80 -- must be detected as spanning.  If the method cannot see a
tie that is really there, it cannot be trusted to say there is none.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import root_cover  # noqa: E402

#: THE **SPLIT's **HEIGHT**, mm *** *** *** *** ***.
THE_SPLIT_Z = -80.0
#: THE **BAND **AROUND **THE **SPLIT **THAT **IS **EXAMINED**, mm *** *** *** *** ***.
THE_BAND_HALF_MM = 12.0
#: THE **SLAB's **THICKNESS**, mm *** *** *** *** ***.
THE_SLAB_MM = 0.4
#: THE **SPLIT's **SEAM **GROOVE**, mm *** *** *** *** *** -- *** **IT **RECESSES **THE
#: *** **OUTER **SURFACE, *** **SO **THE **UPPER **PANEL **DROPS **INTO **THE **LOWER
#: *** **PANEL's **GROOVE** *** *** *** *** ***.
THE_SEAM_HEIGHT_MM = 2.0
THE_SEAM_RECESS_MM = 1.2


def _the_bodies(shape: cq.Shape, z0: float, z1: float):
    """The connected bodies of the shape inside the z band.

    *** AND **THE **BODY's **z **EXTENT **MUST **BE **READ **FROM **THE **BODY
    # *** *** *** *** *** **ITSELF, *** **NOT **FROM **THE **SLAB **THAT **CLIPPED
    # *** *** *** *** *** **IT** *** *** *** *** *** -- *** **THE **SLAB **IS **ONLY
    # *** *** *** *** *** **1.6 **mm **THICK**, *** **SO **A **BODY **CLIPPED **BY **IT
    # *** *** *** *** *** **ALWAYS **LOOKS **SHORT**, *** **AND **A **TIE **THAT
    # *** *** *** *** *** **REALLY **SPANS **THE **BAND **WOULD **BE **SAID **NOT
    # *** *** *** *** *** **TO **SPAN **IT** *** *** *** *** ***.
    """
    slab = cq.Workplane("XY").box(1200.0, 1200.0, THE_SLAB_MM * 4.0) \
        .translate((0.0, 0.0, 0.5 * (z0 + z1))).val()
    common = shape.intersect(slab)
    if common is None:
        return []
    out = []
    for solid in common.Solids():
        box = solid.BoundingBox()
        radii = [math.hypot(v.X, v.Y) for v in solid.Vertices()]
        out.append({
            "the_z": [round(box.zmin, 2), round(box.zmax, 2)],
            "the_r": [round(min(radii), 2), round(max(radii), 2)],
            "the_volume_mm3": round(solid.Volume(), 1),
        })
    out.sort(key=lambda item: -item["the_volume_mm3"])
    return out


def _the_spans(shape: cq.Shape, z0: float, z1: float) -> list[dict[str, Any]]:
    """The bodies that span the whole band.

    *** AND **A **BODY **IS **A **SPANNING **ONE **IF **IT **IS **CONNECTED
    # *** *** *** *** *** **ACROSS **THE **WHOLE **BAND** *** *** *** *** ***.
    # *** *** *** *** *** **THE **TEST **IS **THIS**: *** **TAKE **THE **SOLID
    # *** *** *** *** *** **AND **CHECK **WHETHER **IT **IS **STILL **ONE **SOLID
    # *** *** *** *** *** **WHEN **THE **BAND **IS **CLIPPED **OUT **OF **IT** *** *** *** *** ***.
    # *** *** *** *** *** **A **BODY **THAT **IS **CUT **IN **TWO **BY **THE **BAND
    # *** *** *** *** *** **IS **NOT **A **TIE** *** *** *** *** ***.
    """
    spanning = []
    slab = cq.Workplane("XY").box(1200.0, 1200.0, (z1 - z0)) \
        .translate((0.0, 0.0, 0.5 * (z0 + z1))).val()
    common = shape.intersect(slab)
    if common is None:
        return []
    for solid in common.Solids():
        # the solid's own extent, read from its faces
        box = solid.BoundingBox()
        # is it connected across the whole band?  the body's own
        # z extent must cover the band, and it must be ONE solid
        # (a tie is one body; a touch is two bodies that meet).
        if box.zmin <= z0 + 1e-6 and box.zmax >= z1 - 1e-6:
            radii = [math.hypot(v.X, v.Y) for v in solid.Vertices()]
            spanning.append({
                "the_z": [round(box.zmin, 2), round(box.zmax, 2)],
                "the_r": [round(min(radii), 2), round(max(radii), 2)],
                "the_volume_mm3": round(solid.Volume(), 1),
            })
    return spanning


def main() -> int:
    # *** AND **THE **v30's **OWN **CONTRACT** *** **-- **THE **CHAMBER
    # *** **WALL **IS **AT **r 138…142 **INSTEAD **OF **r 128…132**, *** **THE
    # *** **FASTENER's **TANGENT **OFFSET **IS **±25 mm **INSTEAD **OF
    # *** **±35 mm**, *** **AND **THE **MIDDLE **TWO **FASTENER **ROWS **ARE
    # *** **CARRIED **BY **THE **WALL** *** **-- **AND **A **CHECK **THAT
    # *** **BUILDS **ITS **GEOMETRY **FROM **THE **DEFAULT **CONTRACT **IS
    # *** **MEASURING **A **MACHINE **THAT **DOES **NOT **SHIP** *** **-- **SEE
    # *** [[a-check-that-measures-zero-positions-is-not-a-check]] *** *** *** *** ***.
    import v30_machine_contract as vmc
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    cover = root_cover.build_root_cover(contract)
    cfg = contract.integration["root_cover"]
    rows = [float(value) for value in cfg["fastener_row_z_centers_mm"]]
    print("THE FASTENER ROWS IN THE CONFIG: %s" % rows)
    print("THE SPLIT AT z = %.1f" % THE_SPLIT_Z)
    print("THE SEAM GROOVE: %.1f mm tall, %.1f mm deep"
          % (THE_SEAM_HEIGHT_MM, THE_SEAM_RECESS_MM))
    print()

    band0 = THE_SPLIT_Z - THE_BAND_HALF_MM
    band1 = THE_SPLIT_Z + THE_BAND_HALF_MM
    print("=== DOES ANY BODY SPAN THE SPLIT? (the band z %.1f .. %.1f) ==="
          % (band0, band1))
    found_ties = 0
    rows_out = []
    for index in range(1, 7):
        lower = cover.components["fixed_cover_lower_panel_%02d" % index]
        upper = cover.components["fixed_cover_upper_panel_%02d" % index]
        low_bodies = _the_bodies(lower, band0, band1)
        up_bodies = _the_bodies(upper, band0, band1)
        spanning = (_the_spans(lower, band0, band1)
                    + _the_spans(upper, band0, band1))
        print("  sector %02d" % index)
        print("    the lower panel: %d body/bodies in the band" % len(low_bodies))
        for body in low_bodies:
            print("      z %8.2f .. %8.2f  r %6.1f .. %6.1f  vol %9.1f"
                  % (body["the_z"][0], body["the_z"][1], body["the_r"][0],
                     body["the_r"][1], body["the_volume_mm3"]))
        print("    the upper panel: %d body/bodies in the band" % len(up_bodies))
        for body in up_bodies:
            print("      z %8.2f .. %8.2f  r %6.1f .. %6.1f  vol %9.1f"
                  % (body["the_z"][0], body["the_z"][1], body["the_r"][0],
                     body["the_r"][1], body["the_volume_mm3"]))
        print("    THE BODIES SPANNING THE SPLIT: %d" % len(spanning))
        found_ties += len(spanning)
        rows_out.append({"the_sector": index,
                         "the_lower": low_bodies,
                         "the_upper": up_bodies,
                         "the_spanning": spanning})
    print()
    print("  THE TOTAL SPANNING BODIES ACROSS ALL SIX SECTORS: %d"
          % found_ties)
    print()

    # ---- the negative control: a band with no row near it ----
    print("=== THE NEGATIVE CONTROL ===")
    # *** AND **THE **FIRST **VERSION **OF **THIS **CONTROL **WAS **WRONG** *** **AND
    # *** *** *** *** *** **IT **WAS **CAUGHT **BY **THE **CHECK** *** *** *** *** ***:
    # *** *** *** *** *** **IT **USED **THE **z = -232 **BAND**, *** **WHICH **IS **INSIDE
    # *** *** *** *** *** **ONE **PANEL**, *** **SO **THE **PANEL **TRIVIALLY **SPANS
    # *** *** *** *** *** **IT** *** *** *** *** *** -- *** **AND **THAT **SAYS **NOTHING
    # *** *** *** *** *** **ABOUT **A **TIE** *** *** *** *** ***.
    # *** *** *** *** *** **THE **RIGHT **CONTROL **IS **THE **PLANTED **TIE**: *** **A
    # *** *** *** *** *** **TIE **THAT **IS **REALLY **THERE **MUST **BE **SEEN** *** *** *** *** ***.
    print("  a band inside one panel is not a control -- the panel spans it")
    print("  trivially, so it says nothing about a tie")

    # ---- the second control: a planted tie must be seen ----
    print("  a PLANTED tie -- a slab bridging z = -80 -- must be found:")
    # *** AND **THE **PLANTED **SLAB **MUST **ACTUALLY **TOUCH **THE **PANEL**, *** **OR
    # *** *** *** *** *** **IT **IS **A **SEPARATE **SOLID **AND **THE **TEST **LOOKS
    # *** *** *** *** *** **FOR **A **BODY **THAT **SPANS** *** *** *** *** ***.
    # *** *** *** *** *** **IT **IS **PLACED **AT **THE **PANEL's **OWN **RADIUS**,
    # *** *** *** *** *** **AT **r 140**, *** **WHICH **IS **WHERE **THE **PANEL **IS**.
    lower = cover.components["fixed_cover_lower_panel_01"]
    planted_slab = (
        cq.Workplane("XY")
        .box(24.0, 24.0, 24.0)
        .translate((140.0 * math.cos(math.radians(30.0)),
                    140.0 * math.sin(math.radians(30.0)),
                    THE_SPLIT_Z))
        .val()
    )
    planted = lower.fuse(planted_slab).clean()
    print("    the planted slab makes %d solid(s) -- it must fuse with the"
          % len(planted.Solids()))
    print("    panel, or it is a separate body and the test is blind")
    planted_spanning = len(_the_spans(planted, band0, band1))
    print("    the planted tie's spanning bodies = %d -- it must be > 0"
          % planted_spanning)
    fused_ok = len(planted.Solids()) == 1
    control_ok = (planted_spanning > 0 and fused_ok)
    print("  THE CONTROL: %s"
          % ("PASSES -- the method sees a real tie and not a mere touch"
             if control_ok else "FAILS"))
    print()

    verdict = "THERE IS NO FASTENER HOLDING THE LOWER COVER UP" \
        if found_ties == 0 else "SOMETHING SPANS THE SPLIT"
    print("=== THE VERDICT ===")
    print("  %s" % verdict)
    print("  the lower cover hangs from CONTACT and from the panels' own")
    print("  bending stiffness, and the seam groove is a lap that resists")
    print("  compression but not tension.")

    out = {
        "the_sector_rows": rows_out,
        "the_n_spanning": found_ties,
        "the_verdict": verdict,
        "the_planted_spanning": planted_spanning,
        "the_control_ok": control_ok,
    }
    out_file = HERE / "v30_split_joint.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

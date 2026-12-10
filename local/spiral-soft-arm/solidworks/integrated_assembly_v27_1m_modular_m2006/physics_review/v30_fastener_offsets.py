"""FIND THE FASTENER's TANGENTIAL OFFSETS THAT CLEAR THE MOTORS.

**THE PROBLEM, PRECISELY.**  A nut boss on the inside of the chamber
wall runs from r 128 inward by 3.9 mm, so it ends at r 124.1.  A
radial ray out of each motor meets the motor, the wall, then the
cover -- so the boss has to live **between the motors**, and three of
the twelve positions in each row are **directly in front of a motor**
(`v30_inner_boss.py`, which does a real 3D intersection).

**AND THE FASTENER's AZIMUTH IS SET BY ITS TANGENTIAL OFFSET.**  The
generator places each fastener at ``normal + tangent_offset`` on a
circle of radius 144.69, so moving the offset moves the azimuth and
moves the hole on the panel.

**THE MEASUREMENT IS DONE ONCE PER PART, NOT ONCE PER CANDIDATE.**
For every part that reaches past r 124, this measures **its outermost
radius at every azimuth** (in a 1 degree wedge, at the row's height).
That gives a radius profile per part.  A boss at a given azimuth
clashes with a part if the part's radius there is at or beyond the
boss's inner end, **expanded by the boss's own half-width** -- the
angular half-width is `asin((OD/2) / r)`, which is 2.3 degrees at
r 124.

**THIS IS THE SAME MEASUREMENT AS THE 3D INTERSECTION, DONE ONCE
INSTEAD OF 191 TIMES.**

THE NEGATIVE CONTROL: at a motor's own azimuth the radius profile
must report the motor's face, and the boss must be reported as
clashing.  If the profile says every azimuth is clear, it is blind.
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

#: THE **FASTENER's **AXIS **RADIUS**, mm *** *** *** *** ***.
THE_AXIS_R = 144.69
#: THE **CHAMBER's **INNER **FACE**, mm *** *** *** *** ***.
THE_WALL_INNER_R = 128.0
#: THE **BOSS's **SIZE**, mm *** *** *** *** ***.
THE_BOSS_OD = 10.0
THE_BOSS_LEN = 3.9
#: THE **BOSS's **INNER **END**, mm *** *** *** *** ***.
THE_BOSS_INNER_R = THE_WALL_INNER_R - THE_BOSS_LEN
#: THE **ROWS **THAT **NEED **A **MACHINE-SIDE **BOSS**, mm *** *** *** *** ***.
THE_BOSS_ROWS = (-84.0, -76.0)
#: THE **PANEL's **HALF-WIDTH**, mm *** *** *** *** ***.
THE_PANEL_HALF_WIDTH_MM = 158.0
#: THE **AZIMUTH **SAMPLING**, degrees *** *** *** *** ***.
THE_AZIMUTH_STEP = 1.0


def _the_azimuth(normal_deg: float, tangent_offset_mm: float) -> float:
    normal = math.radians(normal_deg)
    tx = -math.sin(normal)
    ty = math.cos(normal)
    x = THE_AXIS_R * math.cos(normal) + tangent_offset_mm * tx
    y = THE_AXIS_R * math.sin(normal) + tangent_offset_mm * ty
    return math.degrees(math.atan2(y, x))


def _the_radius_profile(shape: cq.Shape, z: float):
    """The outermost radius of the shape at every azimuth, at height
    z."""
    profile = {}
    count = int(round(360.0 / THE_AZIMUTH_STEP))
    for index in range(count):
        azimuth = index * THE_AZIMUTH_STEP
        a0 = math.radians(azimuth - THE_AZIMUTH_STEP / 2.0)
        a1 = math.radians(azimuth + THE_AZIMUTH_STEP / 2.0)
        points = [(0.0, 0.0)]
        for step in range(5):
            angle = a0 + (a1 - a0) * step / 4.0
            points.append((200.0 * math.cos(angle), 200.0 * math.sin(angle)))
        wedge = (cq.Workplane("XY").polyline(points).close()
                 .extrude(2.0).val())
        wedge = wedge.translate((0.0, 0.0, z - 1.0))
        try:
            common = shape.intersect(wedge)
        except Exception:
            continue
        if common is None or common.Volume() < 1.0e-9:
            continue
        profile[azimuth] = max(math.hypot(v.X, v.Y)
                               for v in common.Vertices())
    return profile


def _the_angular_half_width() -> float:
    """The boss's half-width as an angle, at the boss's inner end."""
    return math.degrees(math.asin((THE_BOSS_OD / 2.0) / THE_BOSS_INNER_R))


def main() -> int:
    # *** AND **THE **VOID **GUARD** *** *** *** *** ***.
    import v30_artefact_guard as the_guard
    the_guard.the_refuse_if_void("v30_fastener_offsets.json")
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

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components

    # the parts that can possibly reach the boss
    candidates = []
    for name, shape in assembly.items():
        if name == "fixed_common_motor_chamber":
            continue
        if name.startswith("fixed_cover_"):
            continue
        try:
            radii = [math.hypot(v.X, v.Y) for v in shape.Vertices()]
        except Exception:
            continue
        if radii and max(radii) >= THE_BOSS_INNER_R:
            candidates.append((name, shape))
    print("THE PARTS THAT REACH PAST r %.1f: %d"
          % (THE_BOSS_INNER_R, len(candidates)))
    for name, _shape in candidates:
        print("    %s" % name)
    print()

    z = THE_BOSS_ROWS[0]
    profiles = {}
    for name, shape in candidates:
        profile = _the_radius_profile(shape, z)
        if profile:
            profiles[name] = profile
    print("THE RADIUS PROFILES MEASURED AT z = %.1f: %d parts"
          % (z, len(profiles)))
    print()

    half_width = _the_angular_half_width()
    print("THE BOSS's ANGULAR HALF-WIDTH: %.2f deg (at r %.1f)"
          % (half_width, THE_BOSS_INNER_R))
    print()

    # the blocked azimuths, per part
    blocked: dict[str, list[float]] = {}
    for name, profile in profiles.items():
        hits = []
        for azimuth, radius in profile.items():
            if radius >= THE_BOSS_INNER_R:
                hits.append(azimuth)
        blocked[name] = sorted(hits)
        if hits:
            print("  %-34s blocks %.1f deg of azimuth"
                  % (name, len(hits) * THE_AZIMUTH_STEP))
    print()

    def _the_clear(azimuth: float) -> bool:
        """Is a boss centred at this azimuth clear of everything?"""
        for name, hits in blocked.items():
            for hit in hits:
                diff = abs(hit - azimuth) % 360.0
                diff = min(diff, 360.0 - diff)
                if diff <= half_width + THE_AZIMUTH_STEP:
                    return False
        return True

    # the panels' normals
    bosses = cover.nut_bosses
    normals: dict[str, float] = {}
    for boss in bosses:
        panel = boss["the_panel"]
        axis = boss["the_axis_point"]
        azimuth = math.degrees(math.atan2(axis[1], axis[0]))
        normals.setdefault(panel, azimuth)
    # the normal is the mean of the two fasteners, mirrored about it
    fixed_normals = {}
    for panel, azimuth in normals.items():
        if azimuth > 180.0:
            azimuth -= 360.0
        if azimuth < -180.0:
            azimuth += 360.0
        fixed_normals[panel] = azimuth

    print("=== THE CLEAR TANGENTIAL OFFSETS, PER PANEL ===")
    results = {}
    for panel in sorted(fixed_normals):
        normal_deg = fixed_normals[panel]
        clear = []
        for offset in range(-95, 96):
            if abs(offset) > THE_PANEL_HALF_WIDTH_MM:
                continue
            azimuth = _the_azimuth(normal_deg, offset)
            if _the_clear(azimuth):
                clear.append(offset)
        left = [value for value in clear if value < 0]
        right = [value for value in clear if value > 0]
        best_left = max(left) if left else None
        best_right = min(right) if right else None
        print("  %-28s the normal %7.1f deg : %d clear offsets, from %s to "
              "%s, the nearest to the centre are %s and %s"
              % (panel, normal_deg, len(clear),
                 min(clear) if clear else "-",
                 max(clear) if clear else "-",
                 best_left, best_right))
        results[panel] = {"the_normal_deg": normal_deg,
                          "the_clear": clear,
                          "the_best_left": best_left,
                          "the_best_right": best_right}
    print()

    print("=== THE VERDICT ===")
    # what the CURRENT +-35 gives
    for panel in sorted(fixed_normals):
        normal_deg = fixed_normals[panel]
        for offset in (-35.0, 35.0):
            azimuth = _the_azimuth(normal_deg, offset)
            print("  %-28s the offset %+6.1f -> az %7.1f deg, clear: %s"
                  % (panel, offset, azimuth, _the_clear(azimuth)))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    for name, profile in profiles.items():
        if not name.startswith("removable_motor_"):
            continue
        if name.endswith("_plate") or "_cross_pin" in name \
                or "_cradle" in name:
            continue
        if not profile:
            continue
        top = max(profile.items(), key=lambda item: item[1])
        print("  %-22s its biggest radius is %.1f at az %.1f deg, and a "
              "boss there is clear: %s (it must be NO)"
              % (name, top[1], top[0], _the_clear(top[0])))
        if _the_clear(top[0]):
            ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the profile blocks the azimuths that really are "
             "blocked" if control_ok else "FAILS"))

    out = {"the_results": results, "the_control_ok": control_ok,
           "the_half_width_deg": half_width}
    out_file = HERE / "v30_fastener_offsets.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

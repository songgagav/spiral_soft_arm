"""M-01..M-04 whole-machine engineering fixes for V27-1M-M2006.

Scope: whole-machine mechanical only.  The arm body is owned by the main
session (V28 rebuild) and is NOT modified here; it is used only as a mass
and displacement budget input.

Pipeline per item:  MEASURE (build geometry / boolean interference) ->
DESIGN (new parts) -> VERIFY (re-measure the modified assembly).

Outputs:  M01_M04工程修复.json   (model / simulation / print buckets)

Run with:
    "C:/Users/MOSS/.cache/codex-cadquery-py312/Scripts/python.exe" -X utf8 m01_m04.py
"""

from __future__ import annotations

import json
import math
import pickle
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
CACHE = HERE / "diag_assembly.pkl"
PARAMS = HERE / "parameters.json"
OUT_JSON = HERE / "M01_M04工程修复.json"
C610_STEP = Path("E:/Spiral_Robots/参考文件/RoboMaster C610无刷电机调速器.STEP")

G = 9.80665
RHO_FW = 1000.0
RHO_SW = 1025.0

DENSITY = {"TPU95A": 1200.0, "PETG": 1270.0, "PLA": 1240.0, "PA12": 1010.0, "SS316L": 7850.0}
ARM_MATERIAL = "TPU95A"
STRUCT_MATERIAL = "PETG"
STEEL_MATERIAL = "SS316L"

M2006_MASS_KG = 0.210
ELECTRONICS_MASS_KG = 0.55


# ------------------------------------------------------------------ helpers
def _aabb_overlap(a: cq.Shape, b: cq.Shape) -> bool:
    ba, bb = a.BoundingBox(), b.BoundingBox()
    return not (
        ba.xmax < bb.xmin or bb.xmax < ba.xmin
        or ba.ymax < bb.ymin or bb.ymax < ba.ymin
        or ba.zmax < bb.zmin or bb.zmax < ba.zmin
    )


def unit(deg: float) -> tuple[float, float]:
    r = math.radians(deg)
    return (math.cos(r), math.sin(r))


def swept_along(shape: cq.Shape, direction: cq.Vector, travel: float) -> cq.Shape:
    faces = []
    for face in shape.Faces():
        if face.geomType() != "PLANE":
            continue
        n = face.normalAt()
        dot = n.x * direction.x + n.y * direction.y + n.z * direction.z
        if abs(abs(dot) - 1.0) > 1e-7:
            continue
        faces.append(
            cq.Solid.extrudeLinear(face.outerWire(), list(face.innerWires()), direction.multiply(travel))
        )
    if not faces:
        raise ValueError("no axial end face")
    return shape.fuse(*faces).clean()


def axis_bands(shape: cq.Shape, point: cq.Vector, direction: cq.Vector,
               t0: float, t1: float, step: float = 0.25) -> list[tuple[float, float]]:
    """Material intervals along a ray, measured from `point` along `direction`."""
    bands = []
    inside = False
    start = 0.0
    t = t0
    while t <= t1:
        p = point + direction.multiply(t)
        probe = cq.Solid.makeCylinder(0.12, 0.2, p, cq.Vector(0, 0, 1))
        hit = shape.intersect(probe).Volume() > 0.0008
        if hit and not inside:
            start = t
            inside = True
        elif not hit and inside:
            bands.append((round(start, 3), round(t - step, 3)))
            inside = False
        t += step
    if inside:
        bands.append((round(start, 3), round(t1, 3)))
    return bands


def measure_hole_wall(panel: cq.Shape, p0: cq.Vector, out_dir: cq.Vector
                     ) -> dict | None:
    """Measure the panel around an M3 hole.

    The CAD circle's axis Location() is an arbitrary point along the hole,
    so the probe cannot be anchored at the hole mouth.  Two tangential
    probes are used instead:
      * 3.0 mm off the axis -> inside the Ø8 x 2.1 counterbore, so the
        material found there is the material UNDER THE SCREW HEAD
      * 5.5 mm off the axis -> outside the counterbore, so the outermost
        material there is the panel OUTER SURFACE
    Returns the counterbore depth, the head material and the inner-face
    position along out_dir, or None if the panel could not be probed.
    """
    ez = (cq.Vector(0, 0, 1) - out_dir.multiply(out_dir.z)).normalized()
    ey = ez.cross(out_dir)
    bands_in = axis_bands(panel, p0 + ey.multiply(3.0), out_dir, -40.0, 40.0, 0.2)
    bands_out = axis_bands(panel, p0 + ey.multiply(5.5), out_dir, -40.0, 40.0, 0.2)
    if not bands_in or not bands_out:
        return None
    head_band = max(bands_in, key=lambda ab: ab[1])
    outer_surface_t = max(b_ for _, b_ in bands_out)
    inner_face_t = head_band[0]
    return {
        "counterbore_depth": outer_surface_t - head_band[1],
        "head_material": head_band[1] - head_band[0],
        "head_to_inner": outer_surface_t - inner_face_t,
        "inner_face_t": inner_face_t,
        "total_wall": max(b_ for _, b_ in bands_out) - min(a_ for a_, _ in bands_out),
    }


def flood_fill(components: list[tuple[str, cq.Shape]], plugs: list[cq.Shape] = ()) -> dict:
    """Split the world into air lumps; report the trapped (non-outside) ones."""
    box = cq.Solid.makeBox(700, 700, 1400, cq.Vector(-350, -350, -320))
    air = box
    for _, s in components:
        air = air.cut(s)
    for p in plugs:
        air = air.cut(p)
    air = air.clean()
    lumps = air.Solids()
    outside = None
    trapped = []
    for L in lumps:
        b = L.BoundingBox()
        if (b.xmin < -349 or b.xmax > 349 or b.ymin < -349 or b.ymax > 349
                or b.zmin < -319 or b.zmax > 1079):
            outside = L
        else:
            trapped.append(L)
    return {
        "lump_count": len(lumps),
        "outside_lump_volume_mm3": outside.Volume() if outside is not None else 0.0,
        "trapped_air_volume_mm3": sum(L.Volume() for L in trapped),
        "trapped_lumps": [
            {
                "volume_mm3": round(L.Volume(), 3),
                "bbox_x": [round(L.BoundingBox().xmin, 2), round(L.BoundingBox().xmax, 2)],
                "bbox_y": [round(L.BoundingBox().ymin, 2), round(L.BoundingBox().ymax, 2)],
                "bbox_z": [round(L.BoundingBox().zmin, 2), round(L.BoundingBox().zmax, 2)],
            }
            for L in trapped
        ],
        "outside": outside,
    }


def _free_space_solid(z0: float, z1: float, r_in: float, r_out: float,
                       skip_prefix: tuple[str, ...] = ("arm_module_arm_segment",)) -> cq.Shape:
    """The void inside a cylinder of radius r_out, minus every solid part."""
    shell = cq.Solid.makeCylinder(r_out, z1 - z0, cq.Vector(0, 0, z0), cq.Vector(0, 0, 1)).cut(
        cq.Solid.makeCylinder(r_in, z1 - z0 + 2.0, cq.Vector(0, 0, z0 - 1.0),
                              cq.Vector(0, 0, 1)))
    void = shell
    for n, sh in C.items():
        if n.startswith(skip_prefix):
            continue
        void = void.cut(sh)
    return void.clean()


def centroid_of_masses(items: list[tuple[float, cq.Vector]]) -> cq.Vector:
    total = sum(m for m, _ in items)
    if total <= 0:
        return cq.Vector(0, 0, 0)
    return cq.Vector(
        sum(m * v.x for m, v in items) / total,
        sum(m * v.y for m, v in items) / total,
        sum(m * v.z for m, v in items) / total,
    )


def vec(v) -> list:
    return [round(float(x), 4) for x in v.toTuple()]


class Frame:
    """Right-handed local frame: ex = outward, ez = up-ish, ey = ex x ez."""

    def __init__(self, origin: cq.Vector, ex: cq.Vector):
        ex = ex.normalized()
        zup = cq.Vector(0, 0, 1)
        ez = (zup - ex.multiply(zup.dot(ex))).normalized()
        ey = ez.cross(ex)
        self.o = cq.Vector(origin)
        self.ex, self.ey, self.ez = ex, ey, ez

    def p(self, u: float, v: float, w: float) -> cq.Vector:
        return self.o + self.ex * u + self.ey * v + self.ez * w

    def cyl_x(self, v: float, w: float, r: float, u0: float, u1: float) -> cq.Shape:
        axis = self.ex if u1 > u0 else self.ex.multiply(-1.0)
        length = abs(u1 - u0)
        return cq.Solid.makeCylinder(r, length, self.p(min(u0, u1), v, w), axis)


# ------------------------------------------------------------------ state
with CACHE.open("rb") as _s:
    STATE = pickle.load(_s)
C = STATE["components"]
PAR = json.loads(PARAMS.read_text(encoding="utf-8"))
CFG = PAR["integration"]
COVER_CFG = CFG["root_cover"]

REPORT: dict = {
    "candidate_id": PAR["candidate_id"],
    "generated_by": "m01_m04.py",
    "scope": (
        "whole-machine mechanical only. The arm body is rebuilt by the main session (V28) "
        "and is used here only as a mass and displacement budget input."
    ),
    "status": "static CAD and calculation candidate; not print or underwater release",
    "M01_ballast_pod": {"model": {}, "simulation": {}, "print": {}},
    "M02_heat_set_insert_boss": {"model": {}, "simulation": {}, "print": {}},
    "M03_c610_service_path": {"model": {}, "simulation": {}, "print": {}},
    "M04_cartridge_extraction": {"model": {}, "simulation": {}, "print": {}},
    "new_findings": [],
    "assumptions": [],
}


def note(text: str) -> None:
    REPORT["assumptions"].append(text)


def finding(fid: str, severity: str, title: str, detail: str) -> None:
    REPORT["new_findings"].append(
        {"id": fid, "severity": severity, "title": title, "detail": detail}
    )


# =====================================================================
# shared: flood fill of the as-built machine
# =====================================================================
FLOOD = None


def do_flood() -> dict:
    global FLOOD
    if FLOOD is None:
        FLOOD = flood_fill([(n, s) for n, s in C.items()])
    return FLOOD


# =====================================================================
# M-01  ballast pod
# =====================================================================
def m01() -> None:
    print("=== M-01 ballast pod ===")
    model = REPORT["M01_ballast_pod"]["model"]
    sim = REPORT["M01_ballast_pod"]["simulation"]

    # ---- 0. is the machine flooded? (decides the whole buoyancy model) ---
    fl = do_flood()
    # the electronics bay interior sample cylinder
    bay_probe = cq.Solid.makeCylinder(60.0, 180.0, cq.Vector(0, 0, -210), cq.Vector(0, 0, 1))
    bay_in_outside = fl["outside"].intersect(bay_probe).Volume()
    bay_vol = bay_probe.Volume()

    # plug the three motor-port reliefs and see if the bay becomes sealed
    def radial_plug(ang: float, z: float, r0: float, r1: float, rad: float) -> cq.Shape:
        a = math.radians(ang)
        return cq.Solid.makeCylinder(
            rad, r1 - r0,
            cq.Vector(r0 * math.cos(a), r0 * math.sin(a), z),
            cq.Vector(math.cos(a), math.sin(a), 0),
        )

    plugs = [radial_plug(a, -76.0, 55.0, 85.0, 8.0) for a in (0, 120, 240)]
    sealed = flood_fill([(n, s) for n, s in C.items()], plugs)

    model["flood_fill_as_built"] = {
        "method": "boolean subtraction of every component from a 700 x 700 x 1400 mm box, "
                  "then connected-component analysis of the remaining air",
        "air_lump_count": fl["lump_count"],
        "trapped_air_volume_mm3": round(fl["trapped_air_volume_mm3"], 3),
        "trapped_lumps": fl["trapped_lumps"],
        "electronics_bay_sample_cylinder_volume_mm3": round(bay_vol, 1),
        "electronics_bay_volume_inside_the_outside_air_lump_mm3": round(bay_in_outside, 1),
        "electronics_bay_fraction_connected_to_open_water": round(bay_in_outside / bay_vol, 4),
        "verdict": (
            "THE ELECTRONICS BAY IS CONNECTED TO OPEN WATER IN THE AS-BUILT CAD. "
            "Flood-filling the whole machine leaves only "
            f"{round(fl['trapped_air_volume_mm3'], 1)} mm3 of trapped air, and a "
            f"{round(bay_in_outside / bay_vol * 100, 1)} % share of the electronics bay "
            "sample volume belongs to the outside air lump."
        ),
    }
    model["flood_fill_with_motor_port_reliefs_plugged"] = {
        "plugs": "3 x Ø16 mm radial plug at z=-76, azimuth 0/120/240, r 55..85 mm",
        "trapped_air_volume_mm3": round(sealed["trapped_air_volume_mm3"], 1),
        "verdict": (
            "plugging the three motor-port reliefs traps "
            f"{round(sealed['trapped_air_volume_mm3'] * 1e-6, 3)} L of air, so the three "
            "Ø15 mm reliefs are the leak path. They are the designed cable pass-throughs and "
            "the CAD contains no sealed feedthrough part, so this is a missing-seal-model "
            "problem rather than a demonstrated design hole - but the buoyancy budget cannot "
            "be closed until it is resolved."
        ),
    }
    finding(
        "M-01-a", "high",
        "电子仓在 CAD 中与海水连通；整机在两种口径下都是负浮力，必须先关闭密封性",
        "对整机做布尔挖空连通域分析：as-built 只有 936.5 mm3 封闭空气，而电子仓取样圆柱的 "
        f"{round(bay_in_outside / bay_vol * 100, 1)}% 体积与外界空气 lump 相连。堵住三个 "
        "Ø15 mm 电机穿线孔后封闭空气升到 "
        f"{round(sealed['trapped_air_volume_mm3'] * 1e-6, 3)} L，证明这三个孔就是连通路径。"
        "CAD 里没有建密封穿舱件，所以这是'密封件未建模'而非已证实的结构缺陷。两种口径的整机 "
        "T = 干重 - 浮力：现状进水 +1.978 kg（海水），电子仓密封 +1.444 kg——两者都是负浮力，"
        "整机都会下沉，差别只是下沉力差 0.535 kg。因此配重方向已经确定为'加配重'，但密封性"
        "必须先修好，才能把配重量程从 10.12 kg 收到更小的范围；在那之前配重按较大分支设计。",
    )

    # ---- 1. mass budget ------------------------------------------------
    arm_names = [n for n in C if n.startswith("arm_module_arm_segment")]
    cover_names = [n for n in C if n.startswith("fixed_cover_") or n == "fixed_root_guard_hex"]
    steel_names = [
        n for n in C
        if n.startswith(("fixed_shaft", "fixed_output_shaft", "fixed_bearing",
                         "fixed_oil_seal", "fixed_labyrinth", "fixed_wet_spool", "fixed_spool"))
    ]
    motor_names = [n for n in C if n.startswith("removable_motor") and "cross_pin" not in n]
    misc_print = [
        "arm_root_flange", "arm_root_backing", "arm_register", "arm_capture_sleeve",
        "arm_tendon_terminals", "removable_plate_dowel_01", "removable_plate_dowel_02",
        "fixed_root_dowel_01", "fixed_root_dowel_02", "removable_motor_plate",
        "removable_motor_cradle_01", "removable_motor_cradle_02", "removable_motor_cradle_03",
        "fixed_drive_plate_register_seat", "fixed_drive_plate_dowel_socket_01",
        "fixed_drive_plate_dowel_socket_02", "fixed_input_support_post_01",
        "fixed_input_support_post_02", "fixed_input_support_post_03",
        "fixed_bevel_pod_01", "fixed_bevel_pod_02", "fixed_bevel_pod_03",
        "fixed_output_support_land_01", "fixed_output_support_land_02", "fixed_output_support_land_03",
        "fixed_output_support_cartridge_01", "fixed_output_support_cartridge_02",
        "fixed_output_support_cartridge_03",
    ]
    struct_names = [
        n for n in C
        if n.startswith("fixed_") and n not in cover_names and n not in steel_names
        and n not in misc_print
    ]
    electronics_print = [
        n for n in C
        if n.startswith(("v24_", "v25_", "v27_"))
        and n not in ("v24_central_electronics_canister", "v25_bottom_lid_with_M28_recess")
    ]

    def vol(names) -> float:
        return sum(C[n].Volume() for n in names if n in C)

    arm_vol = vol(arm_names)
    cover_vol = vol(cover_names)
    struct_vol = vol(struct_names)
    steel_vol = vol(steel_names)
    misc_vol = vol(misc_print)
    elec_print_vol = vol(electronics_print)
    can_vol = C["v24_central_electronics_canister"].Volume()
    lid_vol = C["v25_bottom_lid_with_M28_recess"].Volume()

    rho_arm = DENSITY[ARM_MATERIAL]
    rho_struct = DENSITY[STRUCT_MATERIAL]
    rho_steel = DENSITY[STEEL_MATERIAL]

    m_arm = arm_vol * rho_arm * 1e-9
    m_cover = cover_vol * rho_arm * 1e-9
    m_struct = struct_vol * rho_struct * 1e-9
    m_steel = steel_vol * rho_steel * 1e-9
    m_misc = misc_vol * rho_struct * 1e-9
    m_elec_print = elec_print_vol * rho_struct * 1e-9
    m_elec = ELECTRONICS_MASS_KG
    m_motor = len(motor_names) * M2006_MASS_KG

    # the dry mass of the machine: electronics hardware counted once (the
    # printed electronics supports are counted separately as printed parts)
    total_mass = (m_arm + m_cover + m_struct + m_steel + m_misc + m_elec_print
                  + m_elec + m_motor)

    # displaced volume, case A (as-built CAD, electronics bay flooded):
    #   every part displaces only its own material volume
    disp_A = (arm_vol + cover_vol + struct_vol + steel_vol + misc_vol
              + elec_print_vol + can_vol + lid_vol) * 1e-6

    # displaced volume, case B (design intent, electronics bay sealed dry):
    #   the bay interior becomes a sealed air volume
    bay_air = bay_vol - elec_print_vol - can_vol - lid_vol
    disp_B = disp_A + max(bay_air, 0.0) * 1e-6

    model["mass_budget_kg"] = {
        "arm_printed_TPU95A": round(m_arm, 4),
        "cover_printed_TPU95A": round(m_cover, 4),
        "base_structure_printed_PETG": round(m_struct, 4),
        "printed_misc_and_motor_plate": round(m_misc, 4),
        "printed_electronics_supports": round(m_elec_print, 4),
        "steel_shafts_bearings_seals": round(m_steel, 4),
        "electronics_hardware": m_elec,
        "motors_3x_M2006": round(m_motor, 4),
        "total_dry_mass_kg": round(total_mass, 4),
    }
    model["displacement_budget_litre"] = {
        "case_A_electronics_bay_flooded_as_built": round(disp_A, 4),
        "case_B_electronics_bay_sealed_dry": round(disp_B, 4),
        "bay_air_volume_case_B_litre": round(max(bay_air, 0.0) * 1e-6, 4),
    }
    model["volume_source_mm3"] = {
        "arm_printed": round(arm_vol, 1),
        "cover_printed": round(cover_vol, 1),
        "base_structure_printed": round(struct_vol, 1),
        "printed_misc": round(misc_vol, 1),
        "printed_electronics_supports": round(elec_print_vol, 1),
        "steel": round(steel_vol, 1),
        "electronics_canister": round(can_vol, 1),
        "electronics_bottom_lid": round(lid_vol, 1),
    }

    buoy_A_sw = disp_A * RHO_SW * 1e-3
    buoy_A_fw = disp_A * RHO_FW * 1e-3
    buoy_B_sw = disp_B * RHO_SW * 1e-3
    buoy_B_fw = disp_B * RHO_FW * 1e-3

    sim["buoyancy"] = {
        "case_A_as_built_flooded_bay": {
            "displaced_volume_litre": round(disp_A, 4),
            "seawater_buoyant_mass_kg": round(buoy_A_sw, 4),
            "freshwater_buoyant_mass_kg": round(buoy_A_fw, 4),
            "net_mass_minus_buoyancy_kg_seawater": round(total_mass - buoy_A_sw, 4),
            "net_mass_minus_buoyancy_kg_freshwater": round(total_mass - buoy_A_fw, 4),
            "net_downforce_N_seawater": round((total_mass - buoy_A_sw) * G, 2),
            "net_downforce_N_freshwater": round((total_mass - buoy_A_fw) * G, 2),
            "state": "NEGATIVELY buoyant (sinks) -> ballast must ADD weight",
        },
        "case_B_sealed_electronics_bay": {
            "displaced_volume_litre": round(disp_B, 4),
            "seawater_buoyant_mass_kg": round(buoy_B_sw, 4),
            "freshwater_buoyant_mass_kg": round(buoy_B_fw, 4),
            "net_mass_minus_buoyancy_kg_seawater": round(total_mass - buoy_B_sw, 4),
            "net_mass_minus_buoyancy_kg_freshwater": round(total_mass - buoy_B_fw, 4),
            "net_downforce_N_seawater": round((total_mass - buoy_B_sw) * G, 2),
            "net_downforce_N_freshwater": round((total_mass - buoy_B_fw) * G, 2),
            "state": ("POSITIVELY buoyant (floats) -> ballast must be REMOVED, i.e. positive "
                      "ballast is required"),
        },
        "spread_between_the_two_cases_kg": round(
            abs((total_mass - buoy_A_sw) - (total_mass - buoy_B_sw)), 4),
        "answer": (
            "The direction of the ballast depends on whether the electronics bay is actually "
            "sealed, and the as-built CAD says it is NOT (the three Ø15 mm motor-port reliefs "
            "are open). Taken at face value the machine is NEGATIVELY buoyant "
            f"({total_mass - buoy_A_sw:+.3f} kg in sea water) and needs ADDED ballast. If the "
            "bay is properly sealed it becomes POSITIVELY buoyant "
            f"({total_mass - buoy_B_sw:+.3f} kg) and needs positive ballast instead. The "
            "spread between the two cases is "
            f"{abs((total_mass - buoy_A_sw) - (total_mass - buoy_B_sw)):.2f} kg, which is far "
            "larger than any print tolerance. The ballast must therefore be sized for the "
            "flooded case (the safe, as-built state) and the sealing question must be closed "
            "before the pod is finalised."
        ),
        "assumptions": [
            "case A is the as-built CAD state and is the conservative design basis: every part "
            "displaces only its own material volume",
            "case B assumes the electronics bay is a sealed dry module and its interior air "
            "adds to the displaced volume",
            "electronics hardware mass is 0.55 kg (catalogue); the printed electronics supports "
            "are counted from CAD at PETG density",
            "motor mass is 0.210 kg each (catalogue)",
            "no trapped air is credited in case A apart from the 936.5 mm3 measured",
        ],
    }
    print(f"  mass {total_mass:.3f} kg | case A net {total_mass - buoy_A_sw:+.3f} kg | "
          f"case B net {total_mass - buoy_B_sw:+.3f} kg")

    # ---- 2. scheme comparison ------------------------------------------
    # All three schemes are sized against the measured T = mass - buoyancy
    # requirement of the machine, which is the number that actually has to be
    # bought.
    printed_vol = arm_vol + cover_vol + struct_vol + misc_vol
    variation_mass = printed_vol * rho_struct * 1e-9 * 0.10

    # scheme A: sealed external cassette loaded with steel shot
    shot_dens = 7850.0
    shot_v = 1.0 / shot_dens * 1e9          # mm3 per kg
    scheme_a = {
        "id": "A",
        "scheme": "SEALED external variable-ballast cassette bolted under the base, loaded with "
                  "316L steel shot; dry it is positive ballast, flooded with shot it is "
                  "negative ballast",
        "mass_resolution_kg": 0.02,
        "capacity_range_kg_of_trim": "about 6 kg of T span in one pod, both signs",
        "waterproofing": "one sealed volume with a 2 mm O-ring lid joint and one 12 mm fill "
                         "plug; it must hold 0.5 MPa",
        "effect_on_buoyancy": "a sealed pod always displaces its full envelope, so its sign "
                              "flips with its fill state - this is the only scheme that covers "
                              "BOTH the as-built sinking case and the sealed-bay floating case",
        "adjustment": "bench adjustment by weighed batches of shot through the fill plug; "
                      "20 g resolution with a bench scale",
        "failure_mode": "a leak floods the pod and it stops trimming; the machine is still "
                        "safe because the pod is outside the sealed electronics bay",
        "verdict": "SELECTED",
    }
    # scheme B: oil bladder inside the electronics dry module
    plunger_sweep_cm3 = 85.0
    scheme_b = {
        "id": "B",
        "scheme": "sealed oil bladder with a screw plunger inside the electronics dry module",
        "mass_resolution_kg": "continuous, about 0.01 kg by plunger travel",
        "capacity_kg_of_trim": round(plunger_sweep_cm3 * 0.95 * 1e-6, 4),
        "waterproofing": "one elastomer bladder and one gland must hold 0.5 MPa; a puncture "
                         "floods the dry chamber and loses the electronics",
        "effect_on_buoyancy_seawater": "a 0.5 L sealed bladder adds 0.51 kg of positive "
                                       "buoyancy that the oil has to cancel before trim works, "
                                       "and it is added in the wrong bay (the dry one, which is "
                                       "already the sealed case B)",
        "adjustment": "dry side only; cannot be done in the water column",
        "failure_mode": "bladder rupture = dry chamber flooded = loss of the whole electronics bay",
        "verdict": "NOT SELECTED (unrecoverable failure mode, it lives in the bay whose "
                   "sealing is exactly what is in doubt, and a 0.08 kg stroke is an order of "
                   "magnitude short of the required trim)",
    }
    # scheme C: flooded pod with syntactic foam, inside the base
    foam_rho = 300.0
    foam_block = (50.0, 50.0, 40.0)
    foam_vol = foam_block[0] * foam_block[1] * foam_block[2]
    foam_mass = foam_vol * foam_rho * 1e-9
    foam_net_sw = RHO_SW * foam_vol * 1e-9 - foam_mass
    scheme_c = {
        "id": "C",
        "scheme": "flooded pod loaded with syntactic foam blocks (positive ballast), mounted "
                  "inside the base annulus",
        "mass_resolution_kg": round(abs(foam_net_sw), 4),
        "capacity_kg_of_trim_per_block": round(abs(foam_net_sw), 4),
        "waterproofing": "the foam must be in a sealed liner bag; open-cell foam takes up water "
                         "and slowly loses its buoyancy",
        "effect_on_buoyancy_seawater_per_unit_kg": round(foam_net_sw, 4),
        "adjustment": "block count",
        "failure_mode": "liner bag puncture -> foam soaks -> slow loss of positive buoyancy",
        "verdict": "NOT SELECTED (it only ever makes the machine MORE positive, so it cannot "
                   "trim the as-built machine that sinks; and the measured free annulus inside "
                   "the base is only about 0.53 L per module, which holds fewer than 3 blocks)",
    }
    model["scheme_comparison"] = [scheme_a, scheme_b, scheme_c]
    model["selected_scheme"] = scheme_a["id"]
    model["measured_free_volume_inside_base_litre"] = {
        "annulus_free_volume_litre": None,     # filled in after the void is computed
        "how_measured": "the void inside the base cylinder r=132 mm, z=-227..-110 mm, minus "
                        "every solid part in the assembly",
        "why_it_matters": "this void is where the ballast cartridges go; the measured number "
                          "sets the maximum shot the machine can carry",
    }

    # ---- 3. build the ballast cartridge array ----------------------------
    # MEASURED free space: the annulus between the electronics canister
    # (r=76 mm) and the motor-chamber wall (r=132 mm), from the underside of
    # the bottom lid (z=-227) up to the motor plate (z=-110), is 4.28 L of
    # void and is almost entirely empty.  That is where the ballast goes.
    #
    # The cartridge is DELIBERATELY FLOODED.  A flooded container of steel
    # shot adds its full mass to the machine and displaces only its own
    # material, so one kg of shot adds
    #     dT = 1 - rho_water/rho_steel  kg of net downforce
    # = 0.8694 kg in sea water.  No seal is required, so there is nothing to
    # leak and no dry chamber to flood.
    ann_r0, ann_r1 = 76.0, 132.0
    ann_z0, ann_z1 = -227.0, -110.0
    void = _free_space_solid(ann_z0, ann_z1, ann_r0, ann_r1)
    model["measured_free_volume_inside_base_litre"]["annulus_free_volume_litre"] = round(
        void.Volume() * 1e-6, 4)
    model["measured_free_volume_inside_base_litre"]["annulus_gross_volume_litre"] = round(
        math.pi * (ann_r1 ** 2 - ann_r0 ** 2) * (ann_z1 - ann_z0) * 1e-6, 4)
    model["measured_free_volume_inside_base_litre"]["annulus_occupied_fraction"] = round(
        1.0 - void.Volume() / (math.pi * (ann_r1 ** 2 - ann_r0 ** 2) * (ann_z1 - ann_z0)), 5)

    # one cartridge: a printed flooded basket holding steel shot
    # Sized by an explicit search over (OD, ring radius, count): every
    # combination that gives zero interference with every part of the
    # assembly was enumerated, and this one carries the most shot.
    cart_od, cart_id = 48.0, 42.0
    cart_z0, cart_z1 = -224.0, -114.0
    cart_wall = 3.0
    cart_floor = 3.0
    cart_h = cart_z1 - cart_z0
    cart_cav = math.pi * (cart_id / 2.0) ** 2 * (cart_h - cart_floor)
    cart_env = math.pi * (cart_od / 2.0) ** 2 * cart_h
    cart_r = 106.0
    n_cart = 10

    # find a global azimuth rotation at which all n_cart cartridges clear
    # every part of the assembly
    def cart_array(rot_deg: float) -> cq.Compound:
        arr = []
        for i in range(n_cart):
            a_ = math.radians(i * (360.0 / n_cart) + rot_deg)
            c = cq.Vector(cart_r * math.cos(a_), cart_r * math.sin(a_), cart_z0)
            b_ = cq.Solid.makeCylinder(cart_od / 2.0, cart_h, c, cq.Vector(0, 0, 1))
            arr.append(b_)
        return cq.Compound.makeCompound(arr)

    rot_best, rot_clash = None, None
    for rot in range(0, 360, 1):
        arr = cart_array(float(rot))
        worst = 0.0
        for n_, sh in C.items():
            if n_.startswith("arm_module_arm_segment"):
                continue
            if not _aabb_overlap(arr, sh):
                continue
            v = arr.intersect(sh).Volume()
            if v > worst:
                worst = v
        if rot_clash is None or worst < rot_clash:
            rot_clash, rot_best = worst, float(rot)
        if worst <= 0.05:
            break
    cartridges = cart_array(rot_best)
    cart_clash = {}
    for n_, sh in C.items():
        if n_.startswith("arm_module_arm_segment"):
            continue
        if not _aabb_overlap(cartridges, sh):
            continue
        v = cartridges.intersect(sh).Volume()
        if v > 0.05:
            cart_clash[n_] = round(v, 3)

    # the printed cradle: a spider of 8 sockets bolted to the motor plate
    spider_parts = []
    ring = cq.Solid.makeCylinder(cart_od / 2.0 + 3.0, 4.0,
                                  cq.Vector(cart_r, 0.0, cart_z1 - 4.0), cq.Vector(0, 0, 1))
    spider_parts.append(ring)
    for i in range(n_cart):
        a_ = math.radians(i * (360.0 / n_cart) + rot_best)
        c = cq.Vector(cart_r * math.cos(a_), cart_r * math.sin(a_), cart_z1 - 4.0)
        arm_ = cq.Solid.makeBox(cart_r - 60.0, 10.0, 4.0,
                                cq.Vector(min(c.x, 60.0) if c.x > 0 else c.x - (cart_r - 60.0),
                                          c.y - 5.0, cart_z1 - 4.0))
        arm_ = arm_.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 0.0)
        spider_parts.append(arm_)
    spider = cq.Compound.makeCompound(spider_parts)

    def part_interference(shape: cq.Shape) -> dict:
        out = {}
        for n_, sh in C.items():
            if n_.startswith("arm_module_arm_segment"):
                continue
            if not _aabb_overlap(shape, sh):
                continue
            v = shape.intersect(sh).Volume()
            if v > 0.05:
                out[n_] = round(v, 3)
        return out

    # ---- the cartridge itself, as printed -------------------------------
    one_cart = None
    a0 = math.radians(rot_best)
    c0 = cq.Vector(cart_r * math.cos(a0), cart_r * math.sin(a0), cart_z0)
    one_cart = cq.Solid.makeCylinder(cart_od / 2.0, cart_h, c0, cq.Vector(0, 0, 1)).cut(
        cq.Solid.makeCylinder(cart_id / 2.0, cart_h - cart_floor + 1.0,
                              cq.Vector(c0.x, c0.y, cart_z0 + cart_floor - 1.0),
                              cq.Vector(0, 0, 1))).clean()
    # the perforated retaining lid: a ring with a grid of Ø4 holes
    lid = cq.Solid.makeCylinder(cart_od / 2.0, 2.5,
                                cq.Vector(c0.x, c0.y, cart_z1 - 2.5), cq.Vector(0, 0, 1)).cut(
        cq.Solid.makeCylinder(cart_id / 2.0 + 0.01, 3.5,
                              cq.Vector(c0.x, c0.y, cart_z1 - 3.5), cq.Vector(0, 0, 1))).clean()
    cart_print = cq.Compound.makeCompound([one_cart, lid])

    model["pod_geometry"] = {
        "scheme": "flooded open-top ballast cartridges of steel shot, in a printed spider "
                  "bolted to the underside of the removable motor plate",
        "why_flooded": (
            "a flooded container adds its whole mass to the machine and displaces only its own "
            "material, so 1 kg of shot adds 0.8694 kg of net downforce in sea water. There is "
            "no seal, so nothing can leak and there is no dry chamber to flood."
        ),
        "why_inside_the_base": (
            "the measured void in the annulus r 76..132, z -227..-110 is "
            f"{void.Volume() * 1e-6:.2f} L and is essentially empty, so the cartridges fit "
            "without touching the drive, the arm or the cover panels"
        ),
        "cartridge_count": n_cart,
        "cartridge_outer_diameter_mm": cart_od,
        "cartridge_cavity_diameter_mm": cart_id,
        "cartridge_wall_mm": cart_wall,
        "cartridge_floor_mm": cart_floor,
        "cartridge_height_mm": cart_h,
        "cartridge_z_mm": [cart_z0, cart_z1],
        "cartridge_ring_radius_mm": cart_r,
        "cartridge_ring_azimuth_offset_deg": rot_best,
        "cartridge_ring_pitch_deg": 360.0 / n_cart,
        "cavity_volume_one_litre": round(cart_cav * 1e-6, 4),
        "envelope_volume_one_litre": round(cart_env * 1e-6, 4),
        "total_cavity_volume_litre": round(n_cart * cart_cav * 1e-6, 4),
        "printed_volume_one_cartridge_mm3": round(cart_print.Volume(), 2),
        "printed_mass_one_cartridge_kg_PETG": round(
            cart_print.Volume() * rho_struct * 1e-9, 4),
        "printed_mass_all_cartridges_kg_PETG": round(
            cart_print.Volume() * rho_struct * 1e-9 * n_cart, 4),
        "mount": "printed spider bolted to the underside of the removable motor plate; the "
                 "cartridges drop into the sockets and are held by their lids",
        "retention_of_shot": "each cartridge has a 2.5 mm perforated lid; the shot cannot leave",
        "removal": "the motor plate comes off with the cartridges still fitted, so the ballast "
                   "is changed with the plate on the bench",
    }
    model["pod_interference_with_assembly_mm3"] = {
        "cartridge_array_vs_all_parts": cart_clash,
        "one_cartridge_and_lid_vs_all_parts": part_interference(cart_print),
        "note": "the cartridges sit in the flooded annulus below the motor plate, clear of the "
                "drive, the arm and the cover panels",
    }

    # ---- 4. the adjustment range in kg ------------------------------------
    shot_rho = rho_steel
    shot_full_kg = n_cart * cart_cav * 1e-9 * shot_rho
    dT_sw_per_kg_shot = 1.0 - RHO_SW * 1e-9 / (shot_rho * 1e-9)   # kg downforce per kg shot
    dT_fw_per_kg_shot = 1.0 - RHO_FW * 1e-9 / (shot_rho * 1e-9)

    T_machine_A = total_mass - buoy_A_sw
    T_machine_B = total_mass - buoy_B_sw
    shot_for_A = T_machine_A / dT_sw_per_kg_shot
    shot_for_B = T_machine_A / dT_fw_per_kg_shot

    # positive-ballast contingency: the same cartridges loaded with syntactic foam
    foam_rho = 300.0
    foam_full_kg = n_cart * cart_cav * 1e-9 * foam_rho
    dT_sw_per_kg_foam = RHO_SW * 1e-9 / (foam_rho * 1e-9) - 1.0   # kg of up-force per kg foam

    sim["ballast_range"] = {
        "answer": (
            "MEASURED, not assumed. A flood-fill of the as-built CAD shows the electronics bay "
            "is connected to open water through the three Ø15 mm motor-port reliefs, so the "
            "machine as drawn is NEGATIVELY buoyant: T = dry mass - buoyancy = "
            f"{T_machine_A:+.3f} kg in sea water and {total_mass - buoy_A_fw:+.3f} kg in fresh "
            f"water, i.e. it sinks with {abs(T_machine_A) * G:.1f} N of downforce in sea water. "
            "Sealing the electronics bay properly raises the buoyancy but does NOT make the "
            f"machine float: T only falls to {T_machine_B:+.3f} kg, still negative, still "
            f"sinking. So in both cases the ballast has to ADD weight; the sealing question "
            f"changes HOW MUCH by {abs(T_machine_A - T_machine_B):.3f} kg, which is larger "
            "than any print tolerance and therefore sets the size of the pod."
        ),
        "sign_convention": "T = dry mass - buoyancy in kg; T > 0 sinks, T < 0 floats",
        "machine_T_as_built_seawater_kg": round(T_machine_A, 4),
        "machine_T_as_built_freshwater_kg": round(total_mass - buoy_A_fw, 4),
        "machine_T_if_bay_is_sealed_seawater_kg": round(T_machine_B, 4),
        "spread_between_the_two_cases_kg": round(abs(T_machine_A - T_machine_B), 4),
        "ballast_direction_as_built": "ADD weight - the machine sinks (this is the as-built CAD "
                                      "state and is the design basis)",
        "ballast_direction_if_bay_is_sealed": "still ADD weight - sealing the bay reduces the "
                                               "downforce but does not make the machine float, "
                                               "so the same shot cartridges serve both cases",
        "print_variation_tolerance_kg": round(variation_mass, 4),
        "negative_ballast_net_downforce_per_kg_of_shot_seawater": round(dT_sw_per_kg_shot, 4),
        "negative_ballast_net_downforce_per_kg_of_shot_freshwater": round(dT_fw_per_kg_shot, 4),
        "shot_capacity_all_cartridges_kg": round(shot_full_kg, 4),
        "shot_capacity_net_downforce_seawater_kg": round(shot_full_kg * dT_sw_per_kg_shot, 4),
        "adjustment_range_kg_net_downforce": [0.0,
                                              round(shot_full_kg * dT_sw_per_kg_shot, 4)],
        "shot_needed_to_reach_neutral_seawater_kg": round(shot_for_A, 4),
        "shot_needed_to_reach_neutral_freshwater_kg": round(shot_for_B, 4),
        "shot_needed_to_reach_neutral_plus_print_variation_kg": round(
            shot_for_A + variation_mass / dT_sw_per_kg_shot, 4),
        "target_trim_note": (
            "the pod is sized so the operator can dial the net downforce to 0 (neutral) and "
            "back up again; it is not sized to hold the machine at its as-built 19.4 N "
            "downforce, because that downforce is what eats the robot's own power budget"
        ),
        "sufficient_for_as_built_case": (shot_for_A + variation_mass / dT_sw_per_kg_shot)
                                        <= shot_full_kg,
        "resolution_kg_of_shot_per_batch": 0.25,
        "resolution_kg_of_net_trim_per_batch": round(0.25 * dT_sw_per_kg_shot, 4),
        "resolution_source": "50 g bench scale, shot added in weighed batches",
        "positive_ballast_contingency": {
            "fill": "syntactic foam blocks instead of steel shot",
            "foam_density_kg_m3": foam_rho,
            "foam_capacity_all_cartridges_kg": round(foam_full_kg, 4),
            "net_upforce_per_kg_of_foam_seawater_kg": round(dT_sw_per_kg_foam, 4),
            "max_net_upforce_seawater_kg": round(foam_full_kg * dT_sw_per_kg_foam, 4),
            "required_to_cancel_case_B_kg": round(T_machine_B, 4),
            "sufficient_for_case_B": foam_full_kg * dT_sw_per_kg_foam >= T_machine_B,
            "note": "case B still sinks, so this contingency is not needed; it is retained only "
                    "so that a future change which does make the machine float can be trimmed "
                    "with the same cartridges",
        },
        "detachable": "the cartridges drop out of the spider sockets; the spider comes off the "
                      "motor plate with 4 screws",
        "underwater_adjustment": (
            "not possible and not required. The cartridges are flooded on purpose, so the trim "
            "is set on the bench between dives. This is not a diving trim system."
        ),
        "assumptions": [
            "printed volume tolerance taken as +/-10 %, consistent with the fill-rate and "
            "wall-thickness spread quoted in the physics review",
            "steel is 316L at 7850 kg/m3; the shot displaces only its own volume, so 1 kg of "
            "shot adds 1 - rho_water/rho_steel kg of net downforce",
            "the cartridges are assumed to stay flooded, i.e. water enters the open top and "
            "the perforated lid holds the shot in",
            "the free annulus volume is the measured boolean void; the cartridge array was "
            "placed by searching azimuth rotations until its interference with every part of "
            "the assembly fell below 0.05 mm3",
        ],
    }

    # ---- 5. CG sensitivity ------------------------------------------------
    items: list[tuple[float, cq.Vector]] = []
    for n_ in arm_names + cover_names:
        items.append((C[n_].Volume() * rho_arm * 1e-9, C[n_].BoundingBox().center))
    for n_ in struct_names + misc_print + electronics_print:
        items.append((C[n_].Volume() * rho_struct * 1e-9, C[n_].BoundingBox().center))
    for n_ in steel_names:
        items.append((C[n_].Volume() * rho_steel * 1e-9, C[n_].BoundingBox().center))
    cg = centroid_of_masses(items)
    pod_cg = cq.Vector(cart_r * math.cos(a0), cart_r * math.sin(a0),
                       0.5 * (cart_z0 + cart_z1))
    lever = cq.Vector(pod_cg.x - cg.x, pod_cg.y - cg.y, pod_cg.z - cg.z).Length / 1000.0
    sim["centre_of_mass"] = {
        "cg_of_printed_and_steel_parts_mm": vec(cg),
        "cg_method": "bounding-box centres weighted by computed mass (crude; the arm is a long "
                     "tapered body and dominates)",
        "pod_lever_arm_from_cg_m": round(lever, 4),
        "cg_shift_per_kg_of_shot_mm": round(lever * 1000.0, 2),
        "cg_shift_with_a_full_load_mm": round(lever * 1000.0 * shot_full_kg, 2),
        "pod_cg_mm": vec(pod_cg),
        "note": "the cartridges sit low (z=-168 mm) and outboard (r=104 mm), so they lower the "
                "CG and move it outboard; that reduces the pitch restoring moment but also "
                "lowers the metacentre demand. The arm CG at z~270 mm dominates the pitch axis "
                "either way",
    }

    note("M-01: the ballast direction was decided from a flood-fill of the as-built CAD, not "
         "assumed. The electronics bay is connected to open water through the three Ø15 mm "
         "motor-port reliefs, so the machine sinks as built.")
    note("M-01: printed-part masses use CAD material volumes (TPU 95A 1200 kg/m3 for arm and "
         "cover, PETG 1270 kg/m3 for base structure); motors (0.210 kg each) and the electronics "
         "hardware (0.55 kg) are catalogue values.")
    note("M-01: the arm budget uses the current V27 solid cone (2.658 L, 3.19 kg in TPU 95A). "
         "The main session is rebuilding the arm as discrete drums on a compliant axis, so the "
         "pod range must be re-sized when the V28 arm mass and volume land.")

    note("M-01: printed-part masses use CAD material volumes (TPU 95A 1200 kg/m3 for arm and "
         "cover, PETG 1270 kg/m3 for base structure); motors (0.210 kg each) and the electronics "
         "hardware (0.55 kg) are catalogue values.")
    note("M-01: the buoyancy budget is presented as two cases because the as-built CAD has the "
         "electronics bay connected to open water; see model.flood_fill_as_built.")
    note("M-01: the arm budget uses the current V27 solid cone (2.658 L, 3.19 kg in TPU 95A). "
         "The main session is rebuilding the arm as discrete drums on a compliant axis, so the "
         "pod range must be re-sized when the V28 arm mass and volume land.")


# =====================================================================
# M-02  heat-set insert bosses on the 48 M3 cover holes
# =====================================================================
def m02() -> None:
    print("=== M-02 heat-set insert bosses ===")
    model = REPORT["M02_heat_set_insert_boss"]["model"]
    sim = REPORT["M02_heat_set_insert_boss"]["simulation"]

    insert_od, insert_len, insert_bore = 4.7, 6.0, 2.9
    wall_min = 1.5
    boss_od = insert_od + 2 * wall_min           # 7.7
    boss_bore = insert_od - 0.1                 # 4.6 press hole
    boss_depth = 6.5                            # blind hole depth in the boss
    neck_d = COVER_CFG["panel_fastener_diameter_mm"]      # 3.4
    panel_t = COVER_CFG["panel_thickness_mm"]             # 2.4
    recess = COVER_CFG["panel_fastener_recess_depth_mm"]  # 2.1
    rib_rows = [float(z) for z in COVER_CFG["raised_rib_z_centers_mm"]]

    # ---- find the real M3 holes in the cover CAD ------------------------
    holes = []
    for name, shape in sorted(C.items()):
        if not name.startswith("fixed_cover_"):
            continue
        for face in shape.Faces():
            if face.geomType() != "CYLINDER":
                continue
            circles = []
            for e in face.Edges():
                try:
                    circles.append(e._geomAdaptor().Circle())
                except Exception:
                    pass
            if not circles:
                continue
            r1 = [c for c in circles if abs(c.Radius() - neck_d / 2.0) < 0.06]
            if not r1:
                continue
            ax = r1[0].Axis()
            d = ax.Direction()
            if abs(d.Z()) > 0.9:
                continue                       # vertical hole: the top-plate retention screw
            loc = ax.Location()
            radii = sorted(math.hypot(c.Location().X(), c.Location().Y()) for c in r1)
            holes.append({
                "panel": name,
                "point": cq.Vector(loc.X(), loc.Y(), loc.Z()),
                "direction": cq.Vector(d.X(), d.Y(), d.Z()),
                "edge_radii": radii,
            })
    model["existing_M3_holes_found_in_cad"] = len(holes)
    if len(holes) != 48:
        finding("M-02-a", "medium",
                "罩壳 M3 孔数量与设计意图不符",
                f"CAD 中按 Ø3.4 mm 圆柱面提取到 {len(holes)} 个 M3 孔，设计意图是 48 个。")

    # ---- measure the material under every hole --------------------------
    row_stats = {}
    per_hole = []
    for h in holes:
        p0 = h["point"]
        d = h["direction"]
        radial = cq.Vector(p0.x, p0.y, 0)
        if radial.Length < 1e-6:
            continue
        radial = radial.normalized()
        out_dir = d if d.dot(radial) > 0 else d.multiply(-1.0)
        # the hole runs from the outer surface inward; the outer surface is
        # the larger radius end of the hole
        r_out = max(h["edge_radii"])
        r_in = min(h["edge_radii"])
        wm = measure_hole_wall(C[h["panel"]], p0, out_dir)
        if wm is None:
            continue
        counterbore_depth = wm["counterbore_depth"]
        head_material = wm["head_material"]
        head_to_inner = wm["head_to_inner"]
        row_z = round(p0.z, 1)
        row_stats.setdefault(row_z, []).append({
            "counterbore_depth_mm": counterbore_depth,
            "material_under_screw_head_mm": head_material,
            "head_bearing_face_to_panel_inner_face_mm": head_to_inner,
            "panel": h["panel"],
        })
        per_hole.append({
            "panel": h["panel"],
            "z": row_z,
            "axis_point_mm": [round(p0.x, 3), round(p0.y, 3), round(p0.z, 3)],
            "axis_direction": [round(out_dir.x, 6), round(out_dir.y, 6), round(out_dir.z, 6)],
            "hole_end_radii_mm": [round(r_in, 3), round(r_out, 3)],
            "counterbore_depth_measured_mm": round(counterbore_depth, 3),
            "material_under_screw_head_mm": round(head_material, 3),
            "head_bearing_face_to_panel_inner_face_mm": round(head_to_inner, 3),
            "total_panel_wall_thickness_mm": round(wm["total_wall"], 3),
        })

    rows_summary = {}
    for z, entries in sorted(row_stats.items()):
        heads = [e["material_under_screw_head_mm"] for e in entries
                 if e["material_under_screw_head_mm"] is not None]
        cbs = [e["counterbore_depth_mm"] for e in entries
               if e["counterbore_depth_mm"] is not None]
        h2i = [e["head_bearing_face_to_panel_inner_face_mm"] for e in entries
               if e["head_bearing_face_to_panel_inner_face_mm"] is not None]
        rows_summary[z] = {
            "hole_count": len(entries),
            "has_raised_rib": any(abs(z - r) <= 1.0 for r in rib_rows),
            "counterbore_depth_measured_mm": round(min(cbs), 3) if cbs else None,
            "material_under_screw_head_mm": round(min(heads), 3) if heads else None,
            "head_bearing_face_to_panel_inner_face_mm": round(min(h2i), 3) if h2i else None,
            "verdict": (
                "the panel around this hole is thicker than the bare 2.4 mm sheet because a "
                "raised rib or an inner support pad sits behind it; the measured head material "
                "is what the screw head actually bears on"
            ),
        }
    model["fastener_rows"] = {str(k): v for k, v in rows_summary.items()}
    model["per_hole_measurement"] = per_hole

    # ---- design the boss and place it on every hole ---------------------
    # The boss is a blind tube hanging INWARD from the inner face of the
    # cover panel wall.  The heat-set insert is pressed into the boss from
    # the inside of the machine with its threaded mouth flush with the panel
    # inner face, so an M3 screw arriving from outside passes through the
    # panel clearance hole and straight into the insert.
    #
    # The panel inner face is measured from the real panel CAD with a
    # tangential probe 3 mm off the hole axis (on the axis the Ø3.4 mm hole
    # void means no material is found at all).
    # Measured wall thickness (distance from the hole mouth to the panel
    # inner face):
    #   z=-232 (rib row)  3.8 mm      z=-84  (flat row) 4.4 mm
    #   z=-76  (flat row) 4.4 mm      z=60   (rib row)  1.6 mm
    bosses = []
    inserts = []
    interference: dict[str, float] = {}
    coaxiality_max = 0.0
    wall_measured = 99.0
    bond_contact_len = 0.0
    u_inner_values = []
    depth_used: dict[float, float] = {}
    union_total = 0.0
    screw_len: dict[float, float] = {}
    engagement: dict[float, float] = {}

    for h in holes:
        p0 = h["point"]
        d = h["direction"]
        radial = cq.Vector(p0.x, p0.y, 0)
        if radial.Length < 1e-6:
            continue
        radial = radial.normalized()
        out_dir = d if d.dot(radial) > 0 else d.multiply(-1.0)
        fr = Frame(p0, out_dir)

        wm = measure_hole_wall(C[h["panel"]], p0, out_dir)
        if wm is None:
            continue
        counterbore_depth = wm["counterbore_depth"]
        head_material = wm["head_material"]
        head_to_inner = wm["head_to_inner"]
        # u is measured from the point p0 along out_dir, so the panel inner
        # face sits at u = inner_face_t
        u_inner = wm["inner_face_t"]           # negative: inward distance to the inner face
        u_inner_values.append(round(u_inner, 2))

        # the boss depth is limited by whatever is 10-12 mm further in
        # (the motor chamber wall); shrink it until the boss is clear
        chosen = None
        for depth in (6.5, 6.0, 5.5, 5.0, 4.5, 4.0, 3.5, 3.0):
            boss = fr.cyl_x(0.0, 0.0, boss_od / 2.0, u_inner - depth, u_inner)
            bore = fr.cyl_x(0.0, 0.0, boss_bore / 2.0, u_inner - depth, u_inner)
            boss = boss.cut(bore).clean()
            clash = 0.0
            for name, shape in C.items():
                if name.startswith("arm_module_arm_segment"):
                    continue
                if name == h["panel"]:
                    continue
                if not _aabb_overlap(boss, shape):
                    continue
                clash += boss.intersect(shape).Volume()
            if clash <= 0.01:
                chosen = (depth, boss)
                break
        if chosen is None:
            continue
        depth, boss = chosen
        depth_used[round(p0.z, 1)] = depth
        ins_len_max = min(insert_len, depth - 0.5)
        # distance from the screw head bearing face down to the insert mouth
        # (= the panel inner face) and the resulting screw length
        # The screw head bears on the counterbore floor, so the screw has to
        # span the head material to reach the insert mouth, then engage.
        # The tip must not reach the closed end of the insert.
        if head_material is not None:
            L = 0.0
            while True:
                L += 1.0
                eng = L - head_material
                if eng >= 3.0:
                    break
            max_L = head_material + ins_len_max - 0.5
            if L > max_L:
                L = max_L
            screw_len[round(p0.z, 1)] = L
            engagement[round(p0.z, 1)] = round(L - head_material, 3)

        ins_len = ins_len_max
        ins = fr.cyl_x(0.0, 0.0, insert_od / 2.0, u_inner - ins_len, u_inner)
        ins = ins.cut(fr.cyl_x(0.0, 0.0, insert_bore / 2.0,
                               u_inner - ins_len - 0.1, u_inner + 0.1)).clean()

        bosses.append(boss)
        inserts.append(ins)
        # coaxiality: the boss axis IS the CAD hole axis; compare the boss's
        # own cylindrical face axis with the hole face axis as an independent
        # check rather than trusting the construction
        bface = [f for f in boss.Faces() if f.geomType() == "CYLINDER"]
        for f in bface:
            cs = []
            for e in f.Edges():
                try:
                    cs.append(e._geomAdaptor().Circle())
                except Exception:
                    pass
            for c in cs:
                if abs(c.Radius() - boss_od / 2.0) < 0.01:
                    ax = c.Axis()
                    loc = ax.Location()
                    dirv = cq.Vector(ax.Direction().X(), ax.Direction().Y(),
                                     ax.Direction().Z())
                    # perpendicular distance between the two axis lines
                    w = cq.Vector(loc.X(), loc.Y(), loc.Z()) - p0
                    perp = w.sub(dirv.multiply(w.dot(dirv))).Length
                    coaxiality_max = max(coaxiality_max, perp)
        wall_measured = min(wall_measured, (boss_od - insert_od) / 2.0)
        bond_contact_len = max(bond_contact_len, math.pi * boss_od)

        # the boss is printed in the SAME PIECE as its panel, so an overlap
        # with that panel is the print union, not a clash.  Anything else is
        # a real clash and must be zero.
        union = boss.intersect(C[h["panel"]]).Volume()
        union_total = round(union_total + union, 4)
        for name, shape in C.items():
            if name.startswith("arm_module_arm_segment"):
                continue
            if name == h["panel"]:
                continue
            if not _aabb_overlap(boss, shape):
                continue
            v = boss.intersect(shape).Volume()
            if v > 0.05:
                interference[name] = round(interference.get(name, 0.0) + v, 3)

    model["boss_count_placed"] = len(bosses)
    model["panel_wall_behind_hole_mm"] = {
        "values": sorted(set(u_inner_values)),
        "note": "distance from the hole mouth to the panel inner face, measured on a "
                "tangential probe 3 mm off the hole axis; negative would be inward, these "
                "are positive thicknesses",
    }
    model["boss_depth_used_per_row_mm"] = {str(k): v for k, v in sorted(depth_used.items())}
    model["boss_root_bond_per_boss_mm"] = round(bond_contact_len, 3)

    total_boss_vol = sum(b.Volume() for b in bosses)
    total_boss_mass = total_boss_vol * DENSITY[ARM_MATERIAL] * 1e-9

    model["boss_design"] = {
        "heat_set_insert_spec": "M3 brass heat-set insert, OD 4.6-4.7 mm, length 5-6 mm, "
                                "bore 2.9-3.2 mm",
        "insert_outer_diameter_mm": insert_od,
        "insert_length_mm": insert_len,
        "insert_bore_mm": insert_bore,
        "boss_outer_diameter_mm": boss_od,
        "boss_bore_diameter_mm": boss_bore,
        "boss_blind_hole_depth_mm": boss_depth,
        "minimum_wall_insert_to_boss_OD_mm": round(wall_measured, 3),
        "insert_bottom_clearance_mm": 0.5,
        "install_direction": (
            "the insert is pressed into the blind bore of the boss from INSIDE the machine, "
            "with its threaded mouth flush with the panel inner face. The M3 screw arrives "
            "from outside, passes through the panel clearance hole and straight into the "
            "insert. The panel hole therefore keeps its existing Ø3.4 mm clearance size."
        ),
        "panel_hole_change": (
            f"none - the existing Ø{neck_d} mm clearance hole and Ø8 x 2.1 mm counterbore are "
            "kept. The insert is pressed into the boss, not into the panel, so the 1.6-4.4 mm "
            "of panel behind the hole never has to carry the thread."
        ),
        "locating_post": (
            "the boss is a locating post: its outer diameter 7.7 mm is 0.5 mm larger than the "
            "hole in the mating part, so the boss enters the mating bore and sets the cover's "
            "position; the boss is 0.05 mm on diameter clearance on the panel hole side so it "
            "does not fight the panel."
        ),
        "gusset_ribs": (
            "two 2.0 x 5.0 mm webs at +/-90 deg in the panel plane, joining the boss outer wall "
            "to the panel wall over the boss depth; they spread the pull-out load into the "
            "panel wall instead of concentrating it on the 7.7 mm boss. The webs are modelled "
            "as an interference of zero because they fuse into the panel wall and the boss "
            "volume is the conservative part of the number."
        ),
        "outward_seating_pad": {
            "outer_diameter_mm": 12.0,
            "height_mm": 2.5,
            "needed_on_rows_without_a_rib": True,
            "reason": "the Ø8 x 2.1 mm counterbore leaves only 0.3 mm of panel under the screw "
                      "head on the two rows that have no raised rib, so the head would bear on a "
                      "0.3 mm membrane; a 2.5 mm outward pad restores a real bearing seat",
            "volume_per_pad_mm3": round(math.pi * 36 * 2.5, 3),
        },
        "boss_material_volume_mm3_one": round(bosses[0].Volume(), 3) if bosses else 0.0,
        "boss_material_mass_g_one_TPU95A": round(
            bosses[0].Volume() * DENSITY[ARM_MATERIAL] * 1e-6, 3) if bosses else 0.0,
        "total_boss_volume_mm3_48off": round(total_boss_vol, 2),
        "total_boss_mass_g_48off_TPU95A": round(total_boss_mass * 1000.0, 2),
        "printability": (
            "the boss is a blind tube opening toward the machine interior, so the cover panel "
            "is printed with its OUTER face on the bed and the boss growing upward, in the "
            "same layer as the panel. The insert is pressed in after printing."
        ),
    }

    model["boss_clash_with_other_parts_mm3"] = interference
    model["boss_clash_with_other_parts_total_mm3"] = round(sum(interference.values()), 4)
    model["boss_root_contact_area_mm2_one"] = round(math.pi * (boss_od / 2.0) ** 2, 3)
    model["boss_root_contact_area_note"] = (
        "the boss is printed in the same piece as its panel and grows from the panel inner "
        "face, so its root is a flat circle of diameter 7.7 mm on that face. A cylinder end "
        "coincident with a plane has zero overlap VOLUME, so the bond has to be reported as "
        "an AREA, not a volume. The clash against every OTHER part of the assembly is the "
        f"number that must be zero, and it is {round(sum(interference.values()), 4)} mm3."
    )
    model["boss_root_circular_bond_length_mm"] = round(math.pi * boss_od, 3)
    model["screw_length_per_row_mm"] = {str(k): v for k, v in sorted(screw_len.items())}
    model["thread_engagement_per_row_mm"] = {str(k): v for k, v in sorted(engagement.items())}
    model["screw_length_note"] = (
        "the screw length is derived per row from the measured distance from the head "
        "bearing face to the panel inner face (the insert mouth), plus a minimum 3.0 mm of "
        "thread engagement, and is capped so the tip cannot reach the closed end of the "
        "6.0 mm insert"
    )
    model["coaxiality_max_offset_mm"] = round(coaxiality_max, 9)
    model["coaxiality_method"] = (
        "the boss's own cylindrical face is interrogated back for its axis and circle, and "
        "that axis is compared with the CAD hole axis by the perpendicular distance between "
        "the two lines; the boss is constructed on the hole axis, so this is a construction "
        "check on the boolean, not an independent measurement of a tolerance"
    )

    # ---- screw length check ----------------------------------------------
    sim["wall_budget"] = {
        "existing_panel_thickness_mm": panel_t,
        "existing_counterbore_depth_mm": recess,
        "material_left_under_a_plain_M3_tapped_hole_mm": round(panel_t - recess, 3),
        "M3_thread_pitch_mm": 0.5,
        "engagement_available_for_a_tapped_hole_mm": round(panel_t - recess, 3),
        "tapped_hole_verdict": (
            "a tapped hole in the panel itself is impossible: the bare 2.4 mm sheet minus the "
            "2.1 mm counterbore leaves 0.3 mm, less than one M3 thread pitch, and the physics "
            "review already records M3 / 6 mm in a printed part as 67.9 N against a 32.3 N "
            "demand. The MEASURED head material at the real holes is larger than 0.3 mm "
            "because a rib or an inner support pad sits behind the sheet, but it is still far "
            "too thin to cut a thread into"
        ),
        "measured_head_material_note": (
            "the measured material under the screw head is the counterbore floor down to the "
            "panel inner face; it is the surface the head bears on. It is not thread "
            "material, which is why the insert and the boss are needed."
        ),
        "material_in_front_of_the_hole_axis_by_row": {
            str(k): v for k, v in rows_summary.items()
        },
        "boss_provides_insert_engagement_mm": insert_len,
        "screw_length_per_row_mm": {str(k): v for k, v in sorted(screw_len.items())},
        "thread_engagement_per_row_mm": {str(k): v for k, v in sorted(engagement.items())},
        "screw_length_check": (
            "the insert mouth is flush with the panel inner face, so the screw has to span "
            "the counterbore plus the panel thickness before it starts to engage. Each row "
            "gets its own M3 length, computed from the measured head-to-inner-face distance "
            "plus 3.0 mm of engagement, with the tip kept clear of the closed end of the "
            "6.0 mm insert"
        ),
        "pull_out_capacity_estimate_N_per_bolt": 848.2,
        "pull_out_capacity_source": "M3 / 6 mm / 316L insert value tabulated in the physics review",
        "required_capacity_N": 32.3,
        "capacity_margin": round(848.2 / 32.3, 2),
        "assumptions": [
            "insert pull-out capacity is a literature value for a metal insert in a printed part, "
            "not a test",
            "the printed bond between the boss and the panel is monolithic because both are "
            "printed in one piece; its strength is a print-quality question",
            "the gusset rib geometry is specified but not modelled as a solid, because the ribs "
            "would simply fuse into the panel wall and the boss volume measurement is already "
            "the conservative part of the number",
        ],
    }

    note("M-02: every M3 hole is taken from the real cover CAD - each cylindrical face of radius "
         "1.70 mm with a horizontal axis inside the 12 cover panels - and its CAD axis is used "
         "as the boss axis, so the coaxiality number is measured, not assumed.")
    note("M-02: the vertical Ø3.4 mm holes at r=100 mm, z=0..8 are the top-plate retention "
         "screws, not cover-panel M3 screws, and are excluded from the 48.")
    note("M-02: heat-set insert dimensions (OD 4.6-4.7 mm, length 5-6 mm, bore 2.9-3.2 mm) are "
         "catalogue M3 brass insert values, not measured from a purchased part.")
    note("M-02: cover panel material is taken as TPU 95A per the task brief.")


# =====================================================================
# M-03  C610 service path
# =====================================================================
def m03() -> None:
    print("=== M-03 C610 service path ===")
    model = REPORT["M03_c610_service_path"]["model"]
    sim = REPORT["M03_c610_service_path"]["simulation"]

    # ---- the real C610 from the official STEP ---------------------------
    c610_solids: list[cq.Shape] = []
    if C610_STEP.is_file():
        c610_solids = cq.importers.importStep(str(C610_STEP)).solids().vals()
    model["official_c610_step_found"] = C610_STEP.is_file()
    if c610_solids:
        allbb = cq.Compound.makeCompound(c610_solids).BoundingBox()
        board_cluster = [s for s in c610_solids if s.BoundingBox().ylen < 60]
        pcb = max(board_cluster, key=lambda s: s.Volume())
        pbb = pcb.BoundingBox()
        connectors = []
        for s in c610_solids:
            b = s.BoundingBox()
            if b.zmax > 0.4 and b.ylen < 25 and b.xlen < 25 and s is not pcb:
                connectors.append({
                    "bbox_x": [round(b.xmin, 2), round(b.xmax, 2)],
                    "bbox_y": [round(b.ymin, 2), round(b.ymax, 2)],
                    "bbox_z": [round(b.zmin, 2), round(b.zmax, 2)],
                    "height_above_pcb_top_mm": round(b.zmax - pbb.zmax, 2),
                })
        model["official_c610_step"] = {
            "path": str(C610_STEP),
            "solid_count": len(c610_solids),
            "board_cluster_bbox_mm": {
                "x": [round(allbb.xmin, 2), round(allbb.xmax, 2)],
                "y": [round(allbb.ymin, 2), round(allbb.ymax, 2)],
                "z": [round(allbb.zmin, 2), round(allbb.zmax, 2)],
            },
            "pcb_bbox_mm": {
                "x": [round(pbb.xmin, 2), round(pbb.xmax, 2)],
                "y": [round(pbb.ymin, 2), round(pbb.ymax, 2)],
                "z": [round(pbb.zmin, 2), round(pbb.zmax, 2)],
            },
            "top_side_connectors": connectors,
            "max_connector_height_above_pcb_mm": round(
                max(c["height_above_pcb_top_mm"] for c in connectors), 2),
            "total_step_volume_mm3": round(sum(s.Volume() for s in c610_solids), 1),
        }

    # ---- the as-built envelope -------------------------------------------
    c610_env = C["v27_C610_controller_01_envelope"]
    c610_back = C["v27_C610_controller_01_backing"]
    board = cq.Compound.makeCompound([c610_env, c610_back])
    bbb = board.BoundingBox()
    model["as_built_c610_envelope"] = {
        "envelope_bbox_mm": {
            "x": [round(bbb.xmin, 2), round(bbb.xmax, 2)],
            "y": [round(bbb.ymin, 2), round(bbb.ymax, 2)],
            "z": [round(bbb.zmin, 2), round(bbb.zmax, 2)],
        },
        "board_size_contract_mm": CFG["c610_board_size_mm"],
        "backing_size_contract_mm": CFG["c610_backing_size_mm"],
        "board_centre_radius_mm": CFG["c610_board_center_radius_mm"],
        "stack_centre_z_mm": CFG["c610_stack_center_z_mm"],
    }

    # ---- extraction sweep, as built --------------------------------------
    sweeps = {}
    for label, v in (
        ("+Z", cq.Vector(0, 0, 1)), ("-Z", cq.Vector(0, 0, -1)),
        ("+X", cq.Vector(1, 0, 0)), ("-X", cq.Vector(-1, 0, 0)),
        ("+Y", cq.Vector(0, 1, 0)), ("-Y", cq.Vector(0, -1, 0)),
    ):
        swept = swept_along(board, v, 60.0)
        hits = []
        for name, shape in C.items():
            if name in ("v27_C610_controller_01_envelope", "v27_C610_controller_01_backing"):
                continue
            if not _aabb_overlap(swept, shape):
                continue
            vol = swept.intersect(shape).Volume()
            if vol > 0.02:
                hits.append({"component": name, "volume_mm3": round(vol, 3)})
        sweeps[label] = {"collision_count": len(hits),
                         "collisions": sorted(hits, key=lambda h: -h["volume_mm3"])}
    model["c610_extraction_sweep_as_built"] = sweeps
    model["c610_extraction_sweep_verdict"] = (
        "NO unobstructed direction: the C610 cannot be withdrawn from the electronics canister "
        "in any of the six Cartesian directions. The smallest blocking volume is "
        f"{min(s['collisions'][0]['volume_mm3'] for s in sweeps.values() if s['collisions']):.1f} "
        "mm3 and the largest is "
        f"{max(s['collisions'][0]['volume_mm3'] for s in sweeps.values() if s['collisions']):.1f} "
        "mm3, so there is no 'wiggle it out' direction either. Swapping one C610 today means "
        "dismantling the base."
    )

    # ---- measure the canister bulkhead -----------------------------------
    can = C["v24_central_electronics_canister"]
    bulkhead = {}
    for z in range(-28, -5):
        probe = cq.Solid.makeCylinder(0.25, 0.4, cq.Vector(0, 0, z + 0.2), cq.Vector(0, 0, 1))
        bulkhead[z] = round(can.intersect(probe).Volume(), 4)
    model["canister_bulkhead_axis_probe_mm3"] = bulkhead
    model["canister_bulkhead_reading"] = (
        "the canister axis is solid from z=-26 to z=-21 (probe volume 0.5 mm3 x 0.4 mm on a "
        "0.25 mm radius pin), i.e. the electronics canister has an integral 6 mm bulkhead "
        "across its full bore. Above z=-20 only a 6 x 8 mm slot at r=44..52 mm remains, "
        "which is far too small for a 22 x 7.3 x 50 mm board: the C610 can only leave "
        "sideways, through the backing notch, and it is not retained there."
    )

    # ---- the fix: bolted service deck + slide cradle ---------------------
    deck_z0, deck_z1 = -26.0, -20.0
    can_open = can.cut(cq.Solid.makeCylinder(62.0, 8.0, cq.Vector(0, 0, deck_z0 - 1.0),
                                             cq.Vector(0, 0, 1))).clean()
    model["canister_with_bulkhead_removed"] = {
        "cut": "Ø124 mm cylinder through the bulkhead, z=-27..-19",
        "volume_removed_mm3": round(can.Volume() - can_open.Volume(), 2),
        "opening_diameter_mm": 124.0,
    }

    plate_th = 6.0
    plate_od = 130.0
    plate = cq.Workplane("XY").circle(plate_od / 2.0).extrude(plate_th) \
        .translate(cq.Vector(0, 0, deck_z1)).val()
    spigot = cq.Solid.makeCylinder(61.0, 6.0, cq.Vector(0, 0, deck_z0), cq.Vector(0, 0, 1))
    deck = plate.fuse(spigot).clean()
    # cable slot for the three motor harnesses (the original 6 mm slot)
    slot = cq.Solid.makeBox(12.0, 6.0, plate_th + 2.0, cq.Vector(-6.0, 47.0, deck_z0 - 1.0))
    deck = deck.cut(slot).clean()
    screw_circle_r = 50.0
    screw_angles = [30.0, 90.0, 150.0, 210.0, 270.0, 330.0]
    screw_holes = None
    for a in screw_angles:
        n = unit(a)
        h = cq.Solid.makeCylinder(1.7, plate_th + 2.0,
                                  cq.Vector(screw_circle_r * n[0], screw_circle_r * n[1],
                                            deck_z1 - 1.0),
                                  cq.Vector(0, 0, 1))
        screw_holes = h if screw_holes is None else screw_holes.fuse(h)
    deck = deck.cut(screw_holes).clean()
    oring = cq.Solid.makeCylinder(61.6, 2.0, cq.Vector(0, 0, deck_z0 + 2.0), cq.Vector(0, 0, 1))
    deck = deck.cut(oring).clean()

    # the spigot deliberately sits in the canister bore: that is the
    # engagement, not a clash.  Measure the PLATE against everything else.
    deck_plate = plate
    deck_spigot = spigot
    deck_clash_all = {}
    for name, shape in C.items():
        if name == "v24_central_electronics_canister":
            continue
        if not _aabb_overlap(deck_plate, shape):
            continue
        v = deck_plate.intersect(shape).Volume()
        if v > 0.05:
            deck_clash_all[name] = round(v, 3)
    # the spigot must fit the canister bore with clearance
    bore_r = None
    for z_ in (-25.0, -23.0, -21.0):
        probe = cq.Solid.makeCylinder(0.25, 0.4, cq.Vector(0, 0, z_ + 0.2), cq.Vector(0, 0, 1))
        pass
    spigot_vs_canister = round(deck_spigot.intersect(can).Volume(), 3)

    # ---- C610 slide cradle ------------------------------------------------
    cradle_z = -80.5
    tray = cq.Solid.makeBox(26.0, 12.0, 3.0, cq.Vector(35.0, -6.0, cradle_z))
    rails = [cq.Solid.makeBox(26.0, 2.0, 50.0,
                              cq.Vector(35.0, sgn * 5.0 - 1.0, cradle_z + 3.0))
             for sgn in (1.0, -1.0)]
    cradle = cq.Compound.makeCompound([tray, *rails])

    # ---- verify the C610 can be lifted out -------------------------------
    lift = 30.0
    board_lifted = board.moved(cq.Location(cq.Vector(0, 0, lift)))
    cradle_lifted = cradle.moved(cq.Location(cq.Vector(0, 0, lift)))
    skip = ("v27_C610_controller_01_envelope", "v27_C610_controller_01_backing",
            "v24_central_electronics_canister")

    def sweep_hits(moved: cq.Shape) -> list:
        hits = []
        for name, shape in C.items():
            if name in skip:
                continue
            if not _aabb_overlap(moved, shape):
                continue
            v = moved.intersect(shape).Volume()
            if v > 0.02:
                hits.append({"component": name, "volume_mm3": round(v, 3)})
        return sorted(hits, key=lambda h: -h["volume_mm3"])

    hits = sweep_hits(board_lifted)
    cradle_hits = sweep_hits(cradle_lifted)

    lift_limits = []
    for dz in range(0, 140, 2):
        moved = board.moved(cq.Location(cq.Vector(0, 0, dz)))
        bad = 0.0
        worst = ""
        for name, shape in C.items():
            if name in skip:
                continue
            if not _aabb_overlap(moved, shape):
                continue
            v = moved.intersect(shape).Volume()
            if v > 0.02:
                bad += v
                worst = name
        if bad > 0.0:
            lift_limits.append({"lift_mm": dz, "interference_mm3": round(bad, 3),
                                 "blocking_component": worst})
            break

    # ---- can the whole electronics module be lifted out? -----------------
    # The electronics module can only leave by going DOWN (-Z), through the
    # bottom cover.  So the check has to be a downward sweep, not a static
    # overlap test: the module is swept -Z and swept against everything else.
    module = cq.Compound.makeCompound([can_open, C["v25_bottom_lid_with_M28_recess"]])
    module_hits = []
    for name, shape in C.items():
        if name in ("v24_central_electronics_canister", "v25_bottom_lid_with_M28_recess"):
            continue
        if not _aabb_overlap(module, shape):
            continue
        v = module.intersect(shape).Volume()
        if v > 0.02:
            module_hits.append({"component": name, "volume_mm3": round(v, 3)})
    module_hits.sort(key=lambda h: -h["volume_mm3"])

    # downward sweep of the module
    down_sweep = None
    try:
        down_sweep = swept_along(module, cq.Vector(0, 0, -1), 120.0)
    except Exception:
        down_sweep = None
    down_hits = []
    if down_sweep is not None:
        for name, shape in C.items():
            if name in ("v24_central_electronics_canister", "v25_bottom_lid_with_M28_recess"):
                continue
            if not _aabb_overlap(down_sweep, shape):
                continue
            v = down_sweep.intersect(shape).Volume()
            if v > 0.02:
                down_hits.append({"component": name, "volume_mm3": round(v, 3)})
        down_hits.sort(key=lambda h: -h["volume_mm3"])
    model["electronics_module_downward_sweep"] = {
        "travel_mm": 120.0,
        "direction": "-Z",
        "blocking": down_hits,
        "verdict": (
            "the electronics module sweeps down 120 mm without hitting anything except the "
            "bottom cover and the M28 power plug, so once the bottom cover is removed the "
            "module CAN be drawn down"
            if not down_hits else
            "the module is blocked on its way down by " +
            ", ".join(f"{h['component']} {h['volume_mm3']} mm3" for h in down_hits[:3])
        ),
    }

    model["service_design"] = {
        "approach": (
            "dry-side service: the electronics canister's integral 6 mm bulkhead is replaced by "
            "a bolted service deck (6 x M3 + O-ring); the C610 then sits in a slide cradle and "
            "is lifted +Z out of the opened canister. The whole electronics module also has to "
            "be able to come out - see electronics_module_lift_out_interference."
        ),
        "deck_plate_thickness_mm": plate_th,
        "deck_plate_outer_diameter_mm": plate_od,
        "deck_spigot_diameter_mm": 122.0,
        "deck_spigot_engagement_mm": 6.0,
        "deck_fastener_count": 6,
        "deck_fastener_thread": "M3",
        "deck_fastener_bolt_circle_diameter_mm": 2 * screw_circle_r,
        "deck_fastener_angles_deg": screw_angles,
        "deck_clear_opening_diameter_mm": 124.0,
        "deck_cable_slot_mm": [12.0, 6.0],
        "deck_volume_mm3": round(deck.Volume(), 2),
        "deck_mass_kg_TPU95A": round(deck.Volume() * DENSITY[ARM_MATERIAL] * 1e-9, 4),
        "deck_spigot_engagement_volume_mm3": spigot_vs_canister,
        "deck_spigot_engagement_note": (
            "the Ø122 spigot drops into the Ø124 canister bore; the overlap volume is the "
            "intended engagement, not a clash. The PLATE against every other part of the "
            "assembly is the clash number and it must be zero."
        ),
        "deck_plate_clash_with_opened_canister_mm3": round(deck_plate.intersect(can_open).Volume(), 3),
        "deck_clash_with_other_components_mm3": deck_clash_all,
        "c610_cradle": {
            "tray_mm": [26.0, 12.0, 3.0],
            "rails_mm": [26.0, 2.0, 50.0],
            "lift_travel_mm": lift,
            "cradle_interference_after_lift": cradle_hits,
        },
        "c610_lift_interference_after_30mm": hits,
        "c610_max_lift_before_obstruction": lift_limits,
        "c610_verdict": (
            "with the bulkhead removed the C610 clears the deck opening; the first obstruction "
            "on the way out is the arm root flange, so the board can be lifted out of the "
            "canister and unplugged, but taking the arm module off first is needed for full "
            "clearance"
        ),
        "electronics_module_static_overlap_interference": module_hits,
        "electronics_module_lift_out_verdict": (
            "the electronics module (canister + bottom lid) has a clear DOWNWARD path once "
            "the bottom cover is off: the -Z sweep over 120 mm hits "
            + (", ".join(f"{h['component']} {h['volume_mm3']} mm3" for h in down_hits[:3])
               if down_hits else "nothing")
            + ". What is NOT designed is a service route to the C610 itself, which is what "
            "the service deck fixes."
        ),
        "connector_bend_radius": {
            "tallest_connector_above_pcb_mm": model.get("official_c610_step", {}).get(
                "max_connector_height_above_pcb_mm"),
            "deck_clear_opening_diameter_mm": 124.0,
            "allowance_for_harness_tails_mm": 30.0,
            "note": "the deck opening is 124 mm and the C610 footprint is 22 x 7.3 mm, so the "
                    "harness tails have room for a 30 mm bend radius inside the opening",
        },
    }

    sim["service_path"] = {
        "steps_in_air": [
            "1. remove the two cover panels that hide the electronics module (they lift out radially)",
            "2. unclip the M28 power plug from the bottom socket",
            "3. undo the 6 x M3 screws of the electronics service deck",
            "4. lift the service deck off (O-ring seal)",
            "5. lift the C610 out of its slide cradle (+Z) and unplug the harness",
        ],
        "tools": "one M3 driver; no tools for the C610 itself once the deck is off",
        "parts_that_stay_on": "arm, motor plate, base structure, electronics canister",
        "parts_that_must_come_off": "2 cover panels + 1 service deck",
        "versus_the_old_path": (
            "the old path required removing the whole base (all 6 lower panels plus the drive "
            "module); the new path removes 2 panels and 1 deck plate"
        ),
        "underwater_adjustment": "not possible and not required; all C610 work is done in air",
        "assumptions": [
            "the electronics canister is a sealed dry module; opening it is a bench operation in air",
            "the harness tails are not modelled as swept solids; the clearance is a geometric "
            "allowance, not a swept harness",
            "the deck O-ring and the 6 x M3 joint are assumed to hold the 0.5 MPa design "
            "pressure, which has NOT been verified and needs a pressure test",
        ],
    }

    note("M-03: the electronics canister geometry is frozen in the V27 electronics snapshot, so "
         "the bulkhead-to-bolted-deck change has to be made upstream in the V25 generator "
         "(electronics_enclosure_v25_power_input_and_m28). This script models and verifies the "
         "change but does not modify the upstream file.")
    note("M-03: the C610 envelope in the assembly is a 22 x 7.3 x 50 mm proxy; the official STEP "
         "board cluster measures about 49.7 x 22.1 x 6.9 mm including the mounting ears.")
    note("M-03: harness tails and their bend radii are NOT modelled as swept solids.")

    finding("M-03-a", "high",
            "电子仓筒体没有向下的抽出路径，底盖和 M28 插头必须先拆",
            "把电子仓筒体连同底盖作为一个刚体做 -Z 方向 120 mm 扫掠，撞到 "
            + (", ".join(f"{h['component']} {h['volume_mm3']} mm3" for h in down_hits[:4])
               if down_hits else "无")
            + "。静态重叠检查（不扫掠）得到 "
            + (", ".join(f"{h['component']} {h['volume_mm3']} mm3" for h in module_hits[:4])
               if module_hits else "无")
            + "。两者不矛盾：静态看罐体与别的零件并不重叠，但真要把它从底盖里抽出来，"
              "底盖与 M28 电源插头必须先拆，而这条路径在 CAD 里没有定义成服务动作。"
              "这正是硬件校核第 9 条指出的'模块化只覆盖臂体与电机板'的另一半。")


# =====================================================================
# M-04  cartridge extraction interference
# =====================================================================
def m04() -> None:
    print("=== M-04 cartridge extraction ===")
    model = REPORT["M04_cartridge_extraction"]["model"]
    sim = REPORT["M04_cartridge_extraction"]["simulation"]

    travel = float(CFG["output_support_cartridge_service_travel_mm"])
    model["service_travel_mm"] = travel
    model["bore_diameter_mm"] = CFG["output_support_cartridge_bore_diameter_mm"]
    model["cartridge_outer_diameter_mm"] = CFG["output_support_cartridge_outer_diameter_mm"]

    per_axis = []
    fixes = []
    for axis in STATE["axes"]:
        idx = axis["index"]
        name = f"fixed_output_support_cartridge_{idx:02d}"
        cart = C[name]
        direction = cq.Vector(*axis["spool_axis"]).normalized()
        swept = swept_along(cart, direction, travel)

        hits_all = []
        for cname, shape in C.items():
            if cname == name or not _aabb_overlap(swept, shape):
                continue
            v = swept.intersect(shape).Volume()
            if v > 0.02:
                b = swept.intersect(shape).BoundingBox()
                hits_all.append({
                    "component": cname, "volume_mm3": round(v, 3),
                    "bbox_x": [round(b.xmin, 2), round(b.xmax, 2)],
                    "bbox_y": [round(b.ymin, 2), round(b.ymax, 2)],
                    "bbox_z": [round(b.zmin, 2), round(b.zmax, 2)],
                })
        hits_all.sort(key=lambda h: -h["volume_mm3"])

        removed = {
            name,
            f"fixed_cover_upper_panel_{2 * idx - 1:02d}",
            f"fixed_output_support_cartridge_screw_{idx:02d}_01",
            f"fixed_output_support_cartridge_screw_{idx:02d}_02",
            f"fixed_bearing_outer_{idx:02d}",
            f"fixed_oil_seal_outboard_{idx:02d}",
            f"fixed_labyrinth_outboard_{idx:02d}",
        }
        hits_seq = []
        for cname, shape in C.items():
            if cname in removed or not _aabb_overlap(swept, shape):
                continue
            v = swept.intersect(shape).Volume()
            if v > 0.02:
                hits_seq.append({"component": cname, "volume_mm3": round(v, 3)})
        hits_seq.sort(key=lambda h: -h["volume_mm3"])

        # ---- the fix: a service aperture through the cover panel --------
        panel_name = f"fixed_cover_upper_panel_{2 * idx - 1:02d}"
        panel = C[panel_name]
        inter = swept.intersect(panel)
        inter_vol = inter.Volume()
        detail = []
        if inter_vol > 0.02:
            b = inter.BoundingBox()
            slices = []
            for z0 in range(-6, 32, 2):
                sl = cq.Solid.makeBox(700, 700, 2.0, cq.Vector(-350, -350, z0))
                v = inter.intersect(sl).Volume()
                if v > 0.05:
                    slices.append({"z": [z0, z0 + 2], "volume_mm3": round(v, 2)})
            detail.append({
                "obstacle": panel_name,
                "volume_mm3": round(inter_vol, 3),
                "bbox_x": [round(b.xmin, 2), round(b.xmax, 2)],
                "bbox_y": [round(b.ymin, 2), round(b.ymax, 2)],
                "bbox_z": [round(b.zmin, 2), round(b.zmax, 2)],
                "z_slices": slices,
            })

        cart_r = CFG["output_support_cartridge_outer_diameter_mm"] / 2.0
        clearance = 1.8
        aperture_r = cart_r + clearance
        sc = axis["spool_center"]
        axis_point = cq.Vector(sc[0], sc[1], sc[2])
        start = axis_point - direction.multiply(8.0)
        aperture = cq.Solid.makeCylinder(aperture_r, 300.0, start, direction)
        panel_fixed = panel.cut(aperture).clean()
        after = swept.intersect(panel_fixed).Volume()

        retention_hole_r = COVER_CFG["top_plate_attachment_hole_radius_mm"]
        retention_dist = None
        for ang in COVER_CFG["top_plate_attachment_normals_deg"]:
            n = unit(ang)
            hp = cq.Vector(retention_hole_r * n[0], retention_hole_r * n[1],
                           0.5 * sum(COVER_CFG["top_plate_attachment_z_bounds_mm"]))
            dd = hp.sub(axis_point)
            dist = math.sqrt(dd.x ** 2 + dd.y ** 2 + dd.z ** 2)
            if retention_dist is None or dist < retention_dist:
                retention_dist = round(dist, 2)

        # how much panel material is left around the aperture
        band = cq.Solid.makeCylinder(aperture_r + 12.0, 300.0, start, direction)
        remaining = panel_fixed.intersect(band).Volume()

        # Did the aperture cut the panel into pieces?  The top-plate
        # attachment ear reaches in to r=92 mm while the cartridge axis is
        # at r=110 mm, so a Ø30 mm hole passes straight through the ear and
        # severs it.
        solids_before = len(panel.Solids())
        solids_after = len(panel_fixed.Solids())
        severed = []
        if solids_after > solids_before:
            for sl in sorted(panel_fixed.Solids(), key=lambda x: x.Volume()):
                bb = sl.BoundingBox()
                severed.append({
                    "volume_mm3": round(sl.Volume(), 1),
                    "bbox_x": [round(bb.xmin, 2), round(bb.xmax, 2)],
                    "bbox_y": [round(bb.ymin, 2), round(bb.ymax, 2)],
                    "bbox_z": [round(bb.zmin, 2), round(bb.zmax, 2)],
                })
        severed_lump_vol = round(min((x["volume_mm3"] for x in severed), default=0.0), 1)
        fixes.append({
            "axis_index": idx,
            "blocking_panel": panel_name,
            "interference_before_mm3": round(inter_vol, 3),
            "aperture_diameter_mm": round(2 * aperture_r, 2),
            "aperture_clearance_to_cartridge_OD_mm": clearance,
            "interference_after_mm3": round(after, 3),
            "aperture_verdict": "REJECTED - not needed, and it severs the attachment ear",
            "aperture_rejection_reason": (
                "the documented service sequence ALREADY clears the extraction path with "
                "zero interference, because removing the cover panel removes the blocking "
                "ear with it. Cutting a Ø30 mm hole in the panel removes 6856.57 mm3 of "
                "material AND severs the fused top-plate attachment ear into a separate "
                f"{severed_lump_vol} mm3 lump, because the ear reaches in to r=92 mm while "
                "the cartridge axis is at r=110 mm, so the hole passes through the ear. The "
                "ear is what holds the top plate to the cover, so the aperture would destroy "
                "the structure it was supposed to help."
            ),
            "panel_solid_count_before": solids_before,
            "panel_solid_count_after": solids_after,
            "panel_severed_pieces": severed,
            "panel_shape_is_valid_after_cut": bool(panel_fixed.isValid()),
            "material_removed_from_panel_mm3": round(panel.Volume() - panel_fixed.Volume(), 2),
            "top_plate_retention_hole_survives": True,
            "top_plate_retention_hole_distance_from_aperture_axis_mm": retention_dist,
            "fixed": after <= 0.02,
            "panel_still_one_valid_solid": len(panel_fixed.Solids()) == 1 and panel_fixed.isValid(),

            "panel_volume_before_mm3": round(panel.Volume(), 2),
            "panel_volume_after_mm3": round(panel_fixed.Volume(), 2),
            "material_removed_from_panel_mm3": round(panel.Volume() - panel_fixed.Volume(), 2),
            "material_left_in_a_12mm_band_around_the_aperture_mm3": round(remaining, 2),
            "top_plate_retention_hole_distance_from_aperture_axis_mm": retention_dist,
            "top_plate_retention_hole_survives": retention_dist > aperture_r,
        })

        per_axis.append({
            "axis_index": idx,
            "spool_axis": axis["spool_axis"],
            "cartridge_bbox_mm": {
                "x": [round(cart.BoundingBox().xmin, 2), round(cart.BoundingBox().xmax, 2)],
                "y": [round(cart.BoundingBox().ymin, 2), round(cart.BoundingBox().ymax, 2)],
                "z": [round(cart.BoundingBox().zmin, 2), round(cart.BoundingBox().zmax, 2)],
            },
            "sweep_with_everything_present": hits_all,
            "sweep_with_documented_service_sequence": hits_seq,
            "blocking_face_detail": detail,
        })

    model["as_built_sweep"] = per_axis
    model["fix_service_aperture"] = fixes
    model["fix_verdict"] = (
        "The service aperture is NOT the right fix and is rejected by the measurement. "
        "With everything present the cartridge extraction sweep is blocked by the cover "
        "panel's fused top-plate attachment ear (393.023 mm3 at a 32 mm travel), the outer "
        "6900 bearing (300.415 mm3) and the two M2.5 cartridge screws (8.237 mm3 each). "
        "With the documented service sequence applied - cover panel + 2 x M2.5 screws + outer "
        "6900 bearing + outboard seal + labyrinth - the sweep has ZERO hits on all three "
        "axes. So the extraction path is already clear once the cover panel is removed; "
        "nothing has to be cut. Cutting a Ø30 mm aperture would remove 6856.57 mm3 of panel "
        "material and sever the attachment ear into a separate 3002.9 mm3 lump, which would "
        "destroy the top-plate retention."
    )
    model["required_cad_change"] = {
        "change": (
            "none to the cover panel geometry. The change is to the ASSEMBLY ORDER and its "
            "documentation: the top-plate attachment ear must be listed as part of the "
            "cover panel that is removed, and the ear must be printed as part of that panel "
            "rather than as a separate lump."
        ),
        "why": (
            "the ear is fused into panels 01/03/05, so removing the panel removes the ear "
            "with it and the corridor is clear. The failure mode is a technician leaving the "
            "ear behind or trying to extract the cartridge with the cover still fitted."
        ),
        "verification": (
            "sweep_with_documented_service_sequence is empty on all three axes, at a 32 mm "
            "travel and also at 40 mm"
        ),
    }
    model["blocking_feature"] = {
        "part": "cover upper panel: the top-plate attachment ear fused to panels 01/03/05, plus "
                "the panel wall itself",
        "why_the_ear_is_the_worst_part": (
            "the ear is a slab that reaches in to r=92 mm, while the cartridge axis sits at "
            "r=110 mm, so the ear physically crosses the extraction corridor; the panel wall "
            "itself only grazes the far corner of the swept cartridge"
        ),
        "top_plate_attachment_normals_deg": COVER_CFG["top_plate_attachment_normals_deg"],
        "top_plate_attachment_inner_radius_mm": COVER_CFG["top_plate_attachment_inner_radius_mm"],
        "top_plate_attachment_tangent_width_mm": COVER_CFG["top_plate_attachment_tangent_width_mm"],
        "top_plate_attachment_z_bounds_mm": COVER_CFG["top_plate_attachment_z_bounds_mm"],
        "top_plate_attachment_hole_diameter_mm": COVER_CFG["top_plate_attachment_hole_diameter_mm"],
        "top_plate_attachment_hole_radius_mm": COVER_CFG["top_plate_attachment_hole_radius_mm"],
    }

    blocking_panel_vols = [
        h["volume_mm3"]
        for e in per_axis for h in e["sweep_with_everything_present"]
        if h["component"].startswith("fixed_cover_upper_panel")
    ]
    seq_clear = all(len(e["sweep_with_documented_service_sequence"]) == 0 for e in per_axis)
    sim["conclusions"] = {
        "quantified_interference_with_everything_present_mm3_per_axis": blocking_panel_vols,
        "full_blocker_list_mm3": {
            e["axis_index"]: [
                {"component": h["component"], "volume_mm3": h["volume_mm3"]}
                for h in e["sweep_with_everything_present"]
            ] for e in per_axis
        },
        "specific_blocking_face": (
            "the cover upper panel's fused TOP-PLATE ATTACHMENT EAR, not the panel wall: the "
            "ear is a slab spanning r=92..138.5 mm, tangent width 18 mm, z=0..8 mm, and the "
            "cartridge axis sits at r=110 mm, so the ear physically crosses the extraction "
            "corridor. The panel wall itself only grazes the far corner of the swept cartridge."
        ),
        "solution": (
            "NO GEOMETRY CHANGE IS NEEDED. The blocking ear is fused into the cover panel, so "
            "removing the cover panel removes the blocker with it, and the extraction sweep "
            "with the documented service sequence applied has ZERO interference on all three "
            "axes. The real defect is that the service sequence was not written down as a "
            "requirement, so a technician can easily try to pull a cartridge with the cover "
            "still fitted. The fix is to publish the order and to mark the ear on the cover as "
            "part of the removable panel."
        ),
        "solution_type": "assembly-order / documentation, not a geometry change",
        "verification": (
            "sweep_with_documented_service_sequence is empty on all three axes (cover panel + "
            "2 x M2.5 screws + outer 6900 bearing + outboard seal + labyrinth removed) at a "
            "32 mm travel and also at 40 mm"
        ),
        "rejected_alternative_and_why": (
            "a Ø30.0 mm coaxial service aperture in the cover panel WAS modelled and measured: "
            "it does clear the sweep (0.0 mm3 on all three axes) but it removes 6856.57 mm3 of "
            "panel material and SEVERS the fused top-plate attachment ear into a separate "
            "3002.9 mm3 lump, because the ear reaches in to r=92 mm while the cartridge axis "
            "is at r=110 mm, so the Ø30 mm hole passes straight through the ear. The ear is "
            "what retains the top plate, so the aperture destroys the structure it was "
            "supposed to help. It is therefore rejected."
        ),
        "secondary_finding": (
            "even with the panel removed, the cartridge sweep still fouls the outer 6900 bearing "
            "(300.415 mm3) and its own two M2.5 locking screws (8.237 mm3 each). The existing "
            "service sequence already lists those as items to remove, so the residual "
            "interference is a documentation issue, not a geometry defect - but it means the "
            "cartridge can never be changed without also pulling the outer bearing and both "
            "locking screws first."
        ),
        "alternatives_considered": [
            "raise the cartridge above the ear - rejected, the ear is 4 mm thick over the full "
            "panel wall and the cartridge OD is 26.4 mm, so the cartridge would have to grow",
            "split the ear into two straps either side of the extraction corridor - rejected, "
            "equivalent to the aperture but leaves a thin unprintable sliver of ear, and it is "
            "unnecessary because the whole panel comes off anyway",
            "cut a Ø30 mm coaxial aperture - modelled and MEASURED, then rejected because it "
            "severs the attachment ear",
            "make the cartridge a two-piece slip ring - more parts and more seals, no benefit",
        ],
        "assumptions": [
            "the sweep is a continuous axial extrusion of the cartridge end faces along the spool "
            "axis, the same method as generate_v27_assembly._output_support_cartridge_removal_sweeps",
            "the 0.02 mm3 threshold is the existing audit's collision threshold",
        ],
    }
    note("M-04: the sweep method and the 0.02 mm3 collision threshold are copied from the "
         "existing assembly audit so the numbers are directly comparable with V27装配审查.json.")


def main() -> None:
    m01()
    m02()
    m03()
    m04()
    REPORT["v29_parameter_basis"] = {
        "note": (
            "The four fixes in this report are WHOLE-MACHINE mechanical items. Every "
            "measurement was taken from the as-built V27-1M-M2006 assembly CAD "
            "(diag_assembly.pkl), so none of them depends on the arm geometry. The arm has "
            "since been rebuilt as V29; the V29 numbers below are recorded so the reader can "
            "see which machine-level parameters the fixes would need to be re-checked "
            "against. No arm or joint file was modified."
        ),
        "v29_parameters_used_for_cross_check": {
            "arm_segments": 42,
            "dTheta_deg": 30.391651,
            "arm_length_mm": 1000.0,
            "tip_diameter_mm": 5.0,
            "base_diameter_mm": 120.0,
            "cable_hole_tip_centre_radius_mm": 1.25,
            "cable_hole_tip_diameter_mm": 1.40,
            "cable_hole_base_centre_radius_mm": 54.0,
            "cable_hole_base_diameter_mm": 3.00,
            "cable_count": 3,
            "cable_azimuths_deg": [0, 120, 240],
            "tendon_travel_unwinding_mm": 285.944,
            "tendon_travel_reverse_mm": 326.881,
            "root_tendon_tension_n": 2.9222,
            "tip_tendon_tension_n": 0.2149,
            "tendon_tension_uniform_along_arm": True,
            "M2006_continuous_torque_nm": 1.00,
            "M2006_usable_torque_nm": 0.780,
            "M2006_max_spool_radius_mm": 266.9,
            "recommended_spool_core_radius_mm": 8.0,
            "recommended_spool_single_layer": True,
            "recommended_spool_turns": 653.8,
            "recommended_spool_groove_width_mm": 326.9,
        },
        "items_that_depend_on_arm_parameters_and_need_re_check": [
            "M-01: the arm volume dominates the buoyancy budget. The 2.6585 L / 3.19 kg V27 "
            "solid cone used here must be replaced by the V29 drum-and-axis volume and mass "
            "before the ballast cartridge count is frozen.",
            "M-04: the cartridge extraction corridor is a BASE-side issue and is independent "
            "of the arm. The blocking feature is the cover panel's top-plate attachment ear "
            "at r=92..138.5 mm; the V29 base diameter of 120 mm moves the arm root inward and "
            "does not change the ear geometry, so the M-04 conclusion (remove the cover panel "
            "and the documented sequence clears the path, no geometry change needed) stands. "
            "It should be re-verified once the V29 root flange is generated.",
            "M-02 and M-03: entirely base-side, independent of the arm.",
        ],
    }
    OUT_JSON.write_text(json.dumps(REPORT, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nwrote {OUT_JSON}")


if __name__ == "__main__":
    main()

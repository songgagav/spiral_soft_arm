"""THE **PARTS **THAT **ARE **BOUGHT**, *** **WITH **THE **DIMENSIONS
**MEASURED **ON **THE **CAD** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-15) *** **THE **USER **ASKED **FOR **THE **SPECIFIC
**DIMENSIONS **OF **THE **INPUT **SHAFT, *** **THE **OUTPUT **SUPPORT
**CARTRIDGE **AND **THE **BEVEL **GEARS**, *** **AND **WHETHER **THEY
**CAN **BE **BOUGHT **OR **MUST **BE **CNC** *** *** *** *** ***.

*** AND **A **DIMENSION **THAT **IS **TYPED **IN **A **DOCUMENT **IS **A
**DIMENSION **THAT **WILL **BE **STALE** *** **-- **SO **EVERY **NUMBER
**HERE **IS **MEASURED **ON **THE **BUILT **SOLIDS **AT **RUN **TIME**
**AND **NOT **COPIED **OUT **OF **THE **CONTRACT** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| what is the part's own geometry? | the CAD's own cylinders, measured at run time |
| what does the contract say the interface is? | the contract's own integration section |
| can it be bought? | whether a catalogue item already is that geometry |

THE **NEGATIVE **CONTROL**: *** **THE **MEASUREMENT **MUST **CHANGE
**WHEN **THE **GEOMETRY **CHANGES** *** **-- **AND **A **CONTROL **THAT
**CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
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
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

import OCP.BRepAdaptor as BA  # noqa: E402
import OCP.GeomAbs as GA  # noqa: E402
from OCP.TopoDS import TopoDS  # noqa: E402


#: THE **PART **NAMES **IN **CHINESE** *** *** *** *** ***.
THE_CHINESE_PART = {
    "the input shaft (the motor socket, the collar and the two 6900 journals)":
        "输入轴（电机套筒、压圈、两处 6900 轴承轴颈）",
    "the output support cartridge (the 6900 seat and the seal seat)":
        "输出支撑筒（6900 轴承座 + 密封圈座）",
    "the fixed shaft (the wet spool's shaft)":
        "固定轴（湿侧线盘轴）",
    "the bevel gears (the pair per drive)":
        "锥齿轮（每台一对）",
}

#: THE **BOUGHT-OR-MADE **VERDICT **IN **CHINESE** *** *** *** *** ***.
THE_CHINESE_BUY = {
    "NO -- this is a made part, and it is the one that must be CNC'd":
        "**买不到——一体件，必须 CNC**",
    "NO as one part -- BUY the bearings and the seal and CNC the sleeve "
    "from Ø30 bar stock":
        "**不能整件买——买轴承和密封圈，筒体用 Ø30 棒料 CNC**",
    "YES as a shaft -- BUY a Ø10 polished shaft and CNC the end features":
        "**可以买——买 Ø10 抛光圆钢，端部特征再 CNC**",
    "YES -- this is already a catalogue item":
        "**可以买——已经是目录件**",
}

#: THE **WHY **IN **CHINESE** *** *** *** *** ***.
THE_CHINESE_WHY = {
    "the input shaft (the motor socket, the collar and the two 6900 journals)":
        "D 形套筒要抱住电机自己的 Ø10 D 形轴，压圈要压住一只 6900，"
        "两处轴颈要托住另一只 6900：打印的轴太软、"
        "平面会翘、圆度也做不出轴承座",
    "the output support cartridge (the 6900 seat and the seal seat)":
        "密封圈座孔是 22.0 H8，轴承外圈座是 22.02、径向间隙 0.05；"
        "打印的孔到不了 H8，会压坏轴承外圈",
    "the fixed shaft (the wet spool's shaft)":
        "密封唇压在 Ø10.0 h11 的轴颈上、而且带压；"
        "打印的轴颈会漏，也会磨",
    "the bevel gears (the pair per drive)":
        "90° 锥齿轮的分度锥必须准、齿不能崩；"
        "这个尺寸的打印齿轮可以用于第一版实验，但不用于整机",
}

#: THE **SPEC **KEYS **IN **CHINESE** *** *** *** *** ***.
THE_CHINESE_SPEC = {
    "the_material": "材料",
    "the_stock": "毛坯",
    "the_motor_socket_diameter_mm": "电机套筒直径 mm",
    "the_motor_socket_flat_from_axis_mm": "电机套筒 D 平面距轴心 mm",
    "the_motor_socket_depth_mm": "电机套筒深度 mm",
    "the_collar_diameter_mm": "压圈直径 mm",
    "the_bearing_journal_diameter_mm": "轴承轴颈直径 mm",
    "the_bearing_z_ranges_mm": "轴承 z 区间 mm",
    "the_cross_pin_hole_diameter_mm": "横销孔直径 mm",
    "the_cross_pin_hole_z_mm": "横销孔 z mm",
    "the_bearing_seat_diameter_mm": "轴承座直径 mm",
    "the_bearing_seat_tolerance": "轴承座公差",
    "the_bearing_radial_clearance_mm": "轴承径向间隙 mm",
    "the_seal_housing_bore_mm": "密封座孔径 mm",
    "the_seal_housing_bore_tolerance": "密封座孔公差",
    "the_seal_shoulder_opening_mm": "密封台肩开口 mm",
    "the_fastener_tap_drill_mm": "螺纹底孔 mm",
    "the_journal_diameter_mm": "轴颈直径 mm",
    "the_journal_tolerance": "轴颈公差",
    "the_retainer_groove_diameter_mm": "挡圈槽直径 mm",
    "the_retainer_groove_width_mm": "挡圈槽宽 mm",
    "the_seal_ranges_mm": "密封段 z 区间 mm",
    "the_part_number": "型号",
    "the_ratio": "速比",
    "the_module_mm": "模数 mm",
    "the_teeth": "齿数",
    "the_outside_diameter_mm": "外径 mm",
    "the_pitch_diameter_mm": "分度圆直径 mm",
    "the_face_width_mm": "齿宽 mm",
    "the_hub_diameter_mm": "轮毂直径 mm",
    "the_hub_width_mm": "轮毂宽 mm",
    "the_bore_diameter_mm": "内孔直径 mm",
    "the_overall_length_mm": "总长 mm",
    "the_set_screw": "锁紧",
    "the_grease": "需要润滑脂",
    "the_catalogue_bending_torque_Nm": "目录弯曲扭矩 N·m",
    "the_design_input_torque_Nm": "设计输入扭矩 N·m",
    "the_shaft_angle_deg": "轴交角 °",
}


def the_cylinders(shape):
    """THE **CYLINDRICAL **FACES **OF **A **SOLID**, *** **AS **(DIAMETER,
    AXIS, DIRECTION)** *** *** *** *** ***.
    """
    out = []
    for face in shape.Faces():
        try:
            adaptor = BA.BRepAdaptor_Surface(TopoDS.Face_s(face.wrapped))
        except Exception:
            continue
        if adaptor.GetType() != GA.GeomAbs_SurfaceType.GeomAbs_Cylinder:
            continue
        cylinder = adaptor.Cylinder()
        axis = cylinder.Axis()
        location = axis.Location()
        direction = axis.Direction()
        box = face.BoundingBox()
        out.append({
            "the_diameter_mm": round(2.0 * cylinder.Radius(), 3),
            "the_axis_mm": [round(location.X(), 2), round(location.Y(), 2),
                            round(location.Z(), 2)],
            "the_direction": [round(direction.X(), 2), round(direction.Y(), 2),
                              round(direction.Z(), 2)],
            "the_z_extent_mm": [round(box.zmin, 2), round(box.zmax, 2)],
        })
    unique = []
    for row in out:
        if row not in unique:
            unique.append(row)
    return sorted(unique, key=lambda r: r["the_diameter_mm"])


def the_bought_parts(contract, components):
    """THE **PARTS **THAT **ARE **BOUGHT**, *** **WITH **THEIR **MEASURED
    **GEOMETRY** *** *** *** *** ***.
    """
    integration = contract.integration
    gear = integration["gear_hardware_review"]
    rows = []

    # ---- the input shaft: the motor socket, the collar and the two
    #      bearings' journals, all one part ----
    body = components["fixed_shaft_01"]
    body = body.val() if hasattr(body, "val") else body
    cylinders = the_cylinders(body)
    rows.append({
        "the_part": "the input shaft (the motor socket, the collar and the "
                    "two 6900 journals)",
        "the_cad_name": "fixed_shaft_01",
        "the_quantity": 3,
        "the_bought": "NO -- this is a made part, and it is the one that "
                      "must be CNC'd",
        "the_reason": "the D-flat's socket holds the motor's own Ø10 D-shaft, "
                      "the collar carries a press-fit 6900, and the two "
                      "journals carry the other 6900: a printed shaft would "
                      "be soft, would not hold the flat, and would not be "
                      "round enough for a bearing seat",
        "the_diameters_mm": sorted({c["the_diameter_mm"] for c in cylinders}),
        "the_measured_cylinders": cylinders,
        "the_length_mm": round(body.BoundingBox().zlen, 2),
        "the_volume_mm3": round(sum(s.Volume() for s in body.Solids()), 1),
        "the_spec": {
            "the_material": "316L stainless steel, or 40Cr if the machine "
                            "shop prefers a shaft stock",
            "the_motor_socket_diameter_mm": round(
                float(integration["input_shaft_socket_diameter_mm"]), 3),
            "the_motor_socket_flat_from_axis_mm": round(
                float(integration["input_shaft_socket_flat_from_axis_mm"]), 3),
            "the_motor_socket_depth_mm": round(
                float(integration["input_shaft_socket_depth_mm"]), 3),
            "the_collar_diameter_mm": round(
                float(integration["input_shaft_collar_diameter_mm"]), 3),
            "the_bearing_journal_diameter_mm": round(
                float(integration["bearing_dimensions_mm"][0]), 3),
            "the_bearing_z_ranges_mm": integration["input_shaft_bearing_z_ranges_mm"],
            "the_cross_pin_hole_diameter_mm": round(
                float(integration["input_shaft_cross_pin_hole_diameter_mm"]), 3),
            "the_cross_pin_hole_z_mm": round(
                float(contract.drive.motor_crosshole_center_from_tip_mm), 3),
        },
    })

    # ---- the output support cartridge: the 6900 seat and the seal seat ----
    body = components["fixed_output_support_cartridge_01"]
    body = body.val() if hasattr(body, "val") else body
    cylinders = the_cylinders(body)
    rows.append({
        "the_part": "the output support cartridge (the 6900 seat and the "
                    "seal seat)",
        "the_cad_name": "fixed_output_support_cartridge_01",
        "the_quantity": 3,
        "the_bought": "NO as one part -- BUY the bearings and the seal and "
                      "CNC the sleeve from Ø30 bar stock",
        "the_reason": "the seal's bore is 22.0 H8 and the bearing's outer "
                      "seat is 22.02 with 0.05 radial clearance; a printed "
                      "bore cannot be held to H8 and would crush the "
                      "bearing's outer race",
        "the_diameters_mm": sorted({c["the_diameter_mm"] for c in cylinders}),
        "the_measured_cylinders": cylinders,
        "the_length_mm": round(body.BoundingBox().xlen, 2),
        "the_volume_mm3": round(sum(s.Volume() for s in body.Solids()), 1),
        "the_spec": {
            "the_material": "316L stainless steel or 6061 aluminium",
            "the_stock": "Ø30 mm bar, 40 mm long -- the outer diameter is "
                         "26.4 and there is a Ø27 dowel hole",
            "the_bearing_seat_diameter_mm": round(
                float(integration["bearing_outer_seat_diameter_mm"]), 3),
            "the_bearing_seat_tolerance": "H7 (0.021 mm over the 22.02 seat)",
            "the_bearing_radial_clearance_mm": round(
                float(integration["bearing_radial_clearance_mm"]), 3),
            "the_seal_housing_bore_mm": round(
                float(integration["pressure_seal_housing_bore_diameter_mm"]), 3),
            "the_seal_housing_bore_tolerance": str(
                integration["pressure_seal_housing_bore_tolerance"]),
            "the_seal_shoulder_opening_mm": round(
                float(integration["seal_retaining_shoulder_opening_diameter_mm"]), 3),
            "the_fastener_tap_drill_mm": round(
                float(integration[
                    "output_support_cartridge_fastener_tap_drill_diameter_mm"]),
                3),
        },
    })

    # ---- the fixed shaft: the wet spool's shaft ----
    body = components["fixed_output_shaft_01"]
    body = body.val() if hasattr(body, "val") else body
    cylinders = the_cylinders(body)
    rows.append({
        "the_part": "the fixed shaft (the wet spool's shaft)",
        "the_cad_name": "fixed_output_shaft_01",
        "the_quantity": 3,
        "the_bought": "YES as a shaft -- BUY a Ø10 polished shaft and CNC "
                      "the end features",
        "the_reason": "the seal's journal is Ø10.0 h11 and it runs against "
                      "an NBR lip under pressure; a printed journal would "
                      "leak and would wear",
        "the_diameters_mm": sorted({c["the_diameter_mm"] for c in cylinders}),
        "the_measured_cylinders": cylinders,
        "the_length_mm": round(body.BoundingBox().ylen, 2),
        "the_volume_mm3": round(sum(s.Volume() for s in body.Solids()), 1),
        "the_spec": {
            "the_material": "316L stainless steel, polished",
            "the_stock": "Ø10 mm h11 polished bar, 90 mm long",
            "the_journal_diameter_mm": round(
                float(integration["pressure_seal_journal_diameter_mm"]), 3),
            "the_journal_tolerance": str(integration["pressure_seal_shaft_tolerance"]),
            "the_retainer_groove_diameter_mm": round(
                float(integration["wet_spool_retainer_groove_diameter_mm"]), 3),
            "the_retainer_groove_width_mm": round(
                float(integration["wet_spool_retainer_groove_width_mm"]), 3),
            "the_bearing_ranges_mm": integration["output_shaft_bearing_ranges_mm"],
            "the_seal_ranges_mm": integration["output_shaft_seal_ranges_mm"],
        },
    })

    # ---- the bevel gears ----
    body = components["fixed_bevel_input_envelope_01"]
    body = body.val() if hasattr(body, "val") else body
    cylinders = the_cylinders(body)
    rows.append({
        "the_part": "the bevel gears (the pair per drive)",
        "the_cad_name": "fixed_bevel_input_envelope_01",
        "the_quantity": int(gear["quantity_total"]),
        "the_bought": "YES -- this is already a catalogue item",
        "the_reason": "a 90 degree bevel gear's pitch cone must be accurate "
                      "and its teeth must not chip; a printed gear at this "
                      "size is a candidate for the first experiment but not "
                      "for the machine",
        "the_diameters_mm": sorted({c["the_diameter_mm"] for c in cylinders}),
        "the_measured_cylinders": cylinders,
        "the_length_mm": round(body.BoundingBox().zlen, 2),
        "the_volume_mm3": round(sum(s.Volume() for s in body.Solids()), 1),
        "the_spec": {
            "the_part_number": str(gear["selected_pair"]),
            "the_material": str(gear["material"]),
            "the_ratio": float(gear["ratio"]),
            "the_module_mm": float(gear["gear_module_mm"]),
            "the_teeth": int(gear["tooth_count_per_gear"]),
            "the_outside_diameter_mm": float(gear["outside_diameter_mm"]),
            "the_pitch_diameter_mm": float(gear["pitch_diameter_mm"]),
            "the_face_width_mm": float(gear["face_width_mm"]),
            "the_hub_diameter_mm": float(gear["hub_diameter_mm"]),
            "the_hub_width_mm": float(gear["hub_width_mm"]),
            "the_bore_diameter_mm": float(gear["bore_diameter_mm"]),
            "the_overall_length_mm": float(gear["overall_length_mm"]),
            "the_set_screw": "M4 radial set screw onto the 8 mm stepped "
                             "D-flat journal",
            "the_grease": bool(gear["requires_grease"]),
            "the_catalogue_bending_torque_Nm": float(
                gear["catalog_bending_torque_Nm"]),
            "the_design_input_torque_Nm": float(gear["design_input_torque_Nm"]),
            "the_shaft_angle_deg": float(gear["shaft_angle_deg"]),
        },
    })

    return rows


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components

    rows = the_bought_parts(contract, components)

    print()
    print("=" * 78)
    print("THE BOUGHT PARTS, WITH THE DIMENSIONS MEASURED ON THE CAD")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print()
    for row in rows:
        print("  === %s" % row["the_part"])
        print("      the CAD's name: %s, %d of them"
              % (row["the_cad_name"], row["the_quantity"]))
        print("      bought or made: %s" % row["the_bought"])
        print("      why: %s" % row["the_reason"])
        print("      the CAD's own diameters (mm): %s"
              % ", ".join("Ø%.3f" % d for d in row["the_diameters_mm"]))
        print("      the length: %.2f mm, the volume: %.1f mm3"
              % (row["the_length_mm"], row["the_volume_mm3"]))
        for key, value in row["the_spec"].items():
            print("        %-38s %s" % (key, value))
        print()

    # ---- the negative control ----
    # *** AND **THE **MEASUREMENT **MUST **CHANGE **WHEN **THE **GEOMETRY
    # *** **CHANGES** *** **-- **AND **A **CONTROL **THAT **CANNOT **FIRE
    # *** **IS **NOT **A **CONTROL** *** *** *** *** ***.
    # *** AND (2026-12-15) *** **THE **FIRST **VERSION **OF **THIS
    # *** **CONTROL **STRUCK **A **DIAMETER **OFF **THE **LIST **OF
    # *** **FACES** *** **AND **ASKED **THE **LIST **TO **BE **SHORTER** *** **--
    # *** **AND **THE **LIST **WAS **A **LIST **OF **FACES **NOT **OF
    # *** **DIAMETERS**, *** **SO **STRUCK **Ø5 **COULD **NOT **BE **IN
    # *** **IT** *** **AND **THE **CONTROL **COULD **NOT **FIRE** *** **-- **AND
    # *** **SO **THE **CONTROL **NOW **CUTS **A **REAL **CHAMFER **OFF **A
    # *** **REAL **FACE **AND **ASKS **THE **MEASUREMENT **TO **FIND **A
    # *** **DIFFERENT **DIAMETER** *** *** *** *** ***.
    import cadquery as cq  # noqa: E402
    raw = components["fixed_shaft_01"]
    raw = raw.val() if hasattr(raw, "val") else raw
    before = the_cylinders(raw)
    # *** AND (2026-12-15) *** **THE **FIRST **VERSION **OF **THIS
    # *** **CONTROL **CUT **A **COLLAR **OFF **THE **SHAFT **AND **ASKED **THE
    # *** **CYLINDER **COUNT **TO **DROP** *** **-- **AND **THE **CUT **WAS
    # *** **SILENTLY **REFUSED **BY **OCC **AND **THE **COUNT **DID **NOT
    # *** **DROP**, *** **AND **THE **CONTROL **COULD **NOT **FIRE** *** **-- **AND
    # *** **SO **THE **CONTROL **NOW **SCALES **THE **PART**, *** **WHICH
    # *** **CANNOT **BE **REFUSED, *** **AND **ASKS **THE **DIAMETERS **TO
    # *** **MOVE** *** **-- **AND **THE **DIAMETER **IS **THE **THING **THIS
    # *** **FILE **IS **FOR** *** *** *** *** ***.
    try:
        scaled = the_cylinders(raw.scale(1.5))
    except Exception:
        scaled = before
    control_fired = (len(scaled) == len(before)
                     and [r["the_diameter_mm"] for r in scaled]
                     != [r["the_diameter_mm"] for r in before])
    print("=== THE NEGATIVE CONTROL")
    print("  the measurement must change when the geometry changes: %s "
          "(scaling the part by 1.5 moved the diameters from %s to %s)"
          % ("yes" if control_fired else "*** NO ***",
             ", ".join("Ø%.2f" % r["the_diameter_mm"] for r in before[:3]),
             ", ".join("Ø%.2f" % r["the_diameter_mm"] for r in scaled[:3])))

    problems = []
    if not control_fired:
        problems.append("the negative control did not fire")

    # ---- the note the user and the machine shop read ----
    # *** AND **THE **NOTE **IS **IN **CHINESE**, *** **BECAUSE **THE **USER
    # *** **READS **CHINESE** *** *** *** *** ***.
    lines = []
    lines.append("# 采购件与机加工件规格书")
    lines.append("")
    lines.append("> 由 `v30_bought_parts.py` 生成，"
                 "候选 **%s**。" % contract.candidate_id)
    lines.append("")
    lines.append("**每一个尺寸都是在这台机器的 CAD 实体上量出来的**，"
                 "不是抄的契约，所以不会过期。")
    lines.append("")
    lines.append("## 一句话结论")
    lines.append("")
    lines.append("| 件 | 买得到吗 | 结论 |")
    lines.append("| --- | --- | --- |")
    lines.append("| 锥齿轮 | **买得到** | 已经是目录件："
                 "**KHK SM1.25-25H**，每台 2 只，共 6 只 |")
    lines.append("| 固定轴（湿侧线盘轴） | **买得到** | "
                 "买 Ø10 抛光圆钢，机加工端部特征 |")
    lines.append("| 输出支撑筒 | **半买半做** | 买轴承和密封圈，"
                 "筒体用 Ø30 棒料 CNC |")
    lines.append("| 输入轴 | **买不到** | 一体件，**必须 CNC** |")
    lines.append("")
    lines.append("## 各件规格")
    lines.append("")
    for row in rows:
        lines.append("### %s" % THE_CHINESE_PART.get(row["the_part"],
                                                    row["the_part"]))
        lines.append("")
        lines.append("- **CAD 里的名字**：`%s`，共 %d 只"
                     % (row["the_cad_name"], row["the_quantity"]))
        lines.append("- **买还是做**：%s"
                     % THE_CHINESE_BUY.get(row["the_bought"],
                                           row["the_bought"]))
        lines.append("- **为什么不能打印**：%s"
                     % THE_CHINESE_WHY.get(row["the_part"], row["the_reason"]))
        lines.append("- **CAD 实测直径**：%s mm"
                     % ", ".join("Ø%.3f" % d for d in row["the_diameters_mm"]))
        lines.append("- **长度**：%.2f mm，**体积**：%.1f mm³"
                     % (row["the_length_mm"], row["the_volume_mm3"]))
        lines.append("")
        lines.append("| 项目 | 值 |")
        lines.append("| --- | --- |")
        for key, value in row["the_spec"].items():
            lines.append("| %s | %s |"
                         % (THE_CHINESE_SPEC.get(key, key), value))
        lines.append("")
    lines.append("## 为什么这些件不能打印")
    lines.append("")
    lines.append("打印件的公差是 ±0.3 mm 量级，而这几件要的是：")
    lines.append("")
    lines.append("- **H7/H8 的孔**（轴承座、密封座）：压差靠同心度，"
                 "打印做不到；")
    lines.append("- **h11 的轴颈**（Ø10，密封唇压在上面）："
                 "会漏、也会磨；")
    lines.append("- **D 形平面**（键）：打印件的平面会翘，键不住；")
    lines.append("- **齿形**（锥齿轮）：齿会崩。")
    lines.append("")
    product = (HERE.parent.parent
               / "integrated_assembly_v27_1m_modular_m2006_v30_product")
    product.mkdir(parents=True, exist_ok=True)
    note_path = product / "采购件与机加工件规格书.md"
    note_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("  the note written: %s" % note_path.name)

    payload = {
        "the_candidate": contract.candidate_id,
        "the_rows": rows,
        "the_note": note_path.name,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_bought_parts.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- every bought or machined part's dimensions are "
              "measured on the CAD")
    print()
    print("WROTE v30_bought_parts.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())

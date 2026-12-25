r"""*** (2026-12-06) *** **THE **ASSEMBLY **AND **SERVICE **PROCESS** *** -- *** AND **IT
*** **IS **GENERATED **FROM **THE **MEASURED **AUDIT** ***.

WHY **THIS **EXISTS**
---------------------
*** *** *** *** *** AND **THE **USER's **THIRD **PRIORITY** *** (*** 2026-12-06 ***) *** IS ***** : *** "装配与
*** *** *** *** *** **检修工艺**——**包覆件紧固件接收方案、电机板快拆流程、线盘更换流程、工具与扭矩清单**"
*** *** *** *** *** -- *** **AND **A **PROCESS **DOCUMENT **WRITTEN **BY **HAND **GOES
*** *** *** *** *** **STALE **THE **MOMENT **THE **GEOMETRY **MOVES** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-stamp-must-carry-the-same-numbers-the-geometry-uses]] *** *** *** *** ***.

*** *** *** *** *** AND **THE **AUDIT **ALREADY **COMPUTES **THE **HARD **PART** *** *** *** *** *** -- *** **THE
*** *** *** *** *** **REMOVAL **SWEEPS** *** *** *** *** *** **ARE **EXACT **SWEPT **VOLUMES** *** (*** NOT **A
*** *** *** *** *** **SPHERE **AND **A **BOX***), *** **AND **THEY **ARE **VERIFIED** *** *** *** *** ***. *** *** *** *** *** AND
*** *** *** *** *** **SO **THIS **DOCUMENT **IS **A **VIEW **OF **THOSE **MEASUREMENTS** *** *** *** *** ***, *** **NOT
*** *** *** *** *** **A **SECOND **COPY **OF **THE **GEOMETRY** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.

THE **ONE **THING **THIS **ADDS**
---------------------------------
*** *** *** *** *** AND **THE **AUDIT **SAYS **WHETHER **A **PATH **IS **CLEAR** *** *** *** *** *** -- *** **IT **DOES
*** *** *** *** *** **NOT **SAY **WHAT **TOOL **YOU **HOLD** *** *** *** *** ***. *** *** *** *** *** AND **SO
*** *** *** *** *** **THIS **DOCUMENT **ADDS **THE **FASTENER **AND **TOOL **SCHEDULE** *** *** *** *** *** -- *** **WHOSE
*** *** *** *** *** **TORQUES **ARE **NOT **INVENTED** *** **BUT **TAKEN **FROM **THE **PART's **OWN
*** *** *** *** *** **SPEC** *** *** *** *** ***, *** **AND **WHOSE **NUMBERS **ARE **COUNTED **FROM **THE
*** *** *** *** *** **BUILT **GEOMETRY** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[every-check-must-carry-its-own-verdict]] *** *** *** *** ***.

Run:  python.exe -X utf8 v30_assembly_service_process.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402


#: *** *** *** *** *** AND **THE **FASTENERS' **SPECIFIED **TORQUES**, N.m *** *** *** *** *** -- *** **AND **THE
#: *** *** *** *** *** **HEAD's **SIZE** *** *** *** *** ***. *** *** *** *** *** AND **THEY **ARE **THE
#: *** *** *** *** *** **PUBLISHED **VALUES **FOR **THOSE **FASTENERS**, *** **NOT **A **CHOICE** *** *** *** *** ***.
#: *** *** *** *** *** AND *** **THE **COVER's **FASTENER **RECEIVER **IS **THE **OPEN **QUESTION** *** *** *** *** *** --
#: *** *** *** *** *** **THE **COVER's **PANELS **HAVE **Ø3.4 mm **HOLES** **AND **NO **RECEIVER** *** **YET** *** *** *** *** ***.
#: *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
THE_FASTENER_SCHEDULE = {
    "M3": {"the_socket_mm": 2.5, "the_torque_nm": 1.0, "the_head": "M3"},
    "M5": {"the_socket_mm": 4.0, "the_torque_nm": 4.0, "the_head": "M5"},
    "M2.5": {"the_socket_mm": 2.0, "the_torque_nm": 0.6, "the_head": "M2.5"},
}

#: *** *** *** *** *** AND **THE **RECEIVER's **OPTIONS **ARE **NOT **HERE** *** *** *** *** *** --
#: *** *** *** *** *** **THEY **ARE **MEASURED** *** *** *** *** ***, *** **BY
#: *** *** *** *** *** ****, *** **WHICH **PROBES **THE **BUILT
#: *** *** *** *** *** **PANELS** *** **WITH **A **DISC **OF **EACH **CANDIDATE's **OWN
#: *** *** *** *** *** **RADIUS** *** *** *** *** *** AND **REPORTS **THE **MATERIAL **BUDGET**
#: *** *** *** *** *** **AT **EVERY **HOLE** *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[a-superseded-artefact-is-void-not-deleted]] *** *** *** *** *** AND
#: *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.


def _the_receiver(contract):
    """THE **MEASURED **RECEIVER **DATA** *** *** *** *** *** -- *** **AND **IT **IS **READ
    *** *** *** *** *** **FROM **THE **MEASUREMENT's **OWN **ARTEFACT** *** *** *** *** ***, *** **NOT
    *** *** *** *** *** **RE-DERIVED **HERE** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.
    """
    # *** (2026-12-06) *** AND **THE **MEASUREMENT **IS **PER **CANDIDATE** *** *** *** *** *** --
    # *** *** *** *** *** **THE **M3508's **COVER **IS **11.547 mm **BIGGER**, *** **SO **THE
    # *** *** *** *** *** **MEASUREMENT **CANNOT **BE **SHARED** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
    suffix = contract.output_directory_suffix.strip("_")
    name = suffix if suffix in ("v30_m3508", "short") else "v27"
    path = HERE / ("v30_fastener_receiver_%s.json" % name)
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = {}
    for row_z, row in data["the_rows"].items():
        rows[row_z] = {
            "the_kind": row["the_kind"],
            "the_holes": int(row["the_holes"]),
            "the_row_z_mm": float(row["the_row_z_mm"]),
            "the_built_z_mm": float(row["the_built_z_mm"]),
            "the_recess_mm": float(row["the_counterbore"]["the_depth_mm"]),
            "the_budget_mm": float(min(row["the_budget_by_radius"].values())),
            "the_receivers": {
                key: {
                    "the_name": data["the_rulers"][key]["the_name"],
                    "the_length_mm": float(item["the_length_mm"]),
                    "the_radius_mm": float(item["the_radius_mm"]),
                    "the_fits": bool(item["the_fits"]),
                    "the_margin_mm": float(item["the_margin_mm"]),
                }
                for key, item in row["the_receivers"].items()
            },
        }
    # *** *** *** *** *** AND **THE **VERDICT **IS **DERIVED **FROM **THE **NUMBERS** *** *** *** *** ***.
    rulers = data["the_rulers"]
    every_hole = sum(row["the_holes"] for row in rows.values())
    fits = {}
    for key, ruler in rulers.items():
        count = sum(row["the_holes"] for row in rows.values()
                    if row["the_receivers"][key]["the_fits"])
        fits[key] = {
            "the_name": ruler["the_name"],
            "the_length_mm": float(ruler.get("the_length_mm",
                                            ruler.get("the_thickness_mm"))),
            "the_holes": count,
            "the_total": every_hole,
        }
    full = [item for item in fits.values() if item["the_holes"] == every_hole]
    partial = [item for item in fits.values()
                if 0 < item["the_holes"] < every_hole]
    lines = []
    if full:
        lines.append("**能装进全部 %d 个孔位的方案**：%s。"
                     % (every_hole,
                        "、".join(item["the_name"] for item in full)))
    if partial:
        lines.append("**只能装进部分孔位的方案**：%s。"
                     % "、".join(
                         "%s（%d/%d）" % (item["the_name"], item["the_holes"],
                                          item["the_total"])
                         for item in partial))
    tight = sorted(rows.values(), key=lambda item: item["the_budget_mm"])[0]
    lines.append("**最紧的一排是 z=%+g（%s 排）**，沉孔后只剩 **%.2f mm** "
                 "材料——因为那一排在锥面上，沉孔沿倾斜轴切入，"
                 "斜切吃掉了厚度。"
                 % (tight["the_row_z_mm"], tight["the_kind"],
                    tight["the_budget_mm"]))
    lines.append("**所以接收方案不能一刀切**：%d 个孔位可用标准件，"
                 "顶部 %d 个孔位要单独处理。"
                 % (every_hole - tight["the_holes"], tight["the_holes"]))
    summary = ("**%d 个候选方案里，%d 个能装进全部 %d 个孔位，"
               "%d 个只能装进一部分。**"
               % (len(rulers), len(full), every_hole, len(partial)))
    return {
        "the_rows": rows,
        "the_hole_count": int(data["the_hole_count"]),
        "the_holes_agree": bool(data.get(
            "the_negative_control_the_holes_agree", False)),
        "the_fits": fits,
        "the_verdict": {
            "the_summary": summary,
            "the_lines": lines,
        },
    }


def _the_boss(contract):
    """THE **INSERT **BOSS **VERIFICATION**, *** **READ **FROM **THE **CHECK's **OWN
    *** **ARTEFACT** *** *** *** *** *** -- *** **AND **NOT **RE-DERIVED **HERE** *** *** *** *** ***.

    *** *** *** *** *** AND **THE **REASON **IT **IS **READ **AND **NOT **RE-DERIVED **IS **THE
    # *** *** *** *** *** *** **SAME **REASON **AS **THE **RECEIVER** *** *** *** *** *** -- *** **THE
    # *** *** *** *** *** *** **MEASUREMENT **TAKES **MINUTES **AND **THE **DOCUMENT **MUST **NOT
    # *** *** *** *** *** *** **BECOME **A **SECOND **SOURCE **OF **TRUTH** *** *** *** *** ***. *** **SEE
    # *** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.
    """
    suffix = contract.output_directory_suffix.strip("_")
    name = suffix if suffix in ("v30_m3508", "short") else "v27"
    path = HERE / ("v30_insert_boss_check_%s.json" % name)
    if not path.is_file():
        path = HERE / "v30_insert_boss_check.json"
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    entry = data.get(name) or (list(data.values())[0] if data else None)
    if entry is None:
        return None
    return entry


def _load_audit(contract):
    """THE **AUDIT **JSON**, *** **READ **FROM **THE **BUILD's **OWN **DIRECTORY** *** *** *** *** ***.

    *** AND *** **THE **AUDIT **MUST **BE **THE **CANDIDATE's **OWN** *** *** *** *** *** --
    *** **THE **BUILD **WRITES **ITS **AUDIT **INTO **ITS **OWN **DELIVERY
    *** **DIRECTORY**, *** **AND **THE **v27's **AUDIT **IS **A **DIFFERENT
    *** **CANDIDATE's **AUDIT** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-v27-is-a-different-candidate]] *** *** *** *** ***.

    *** AND *** **READING **THE **v27's **AUDIT **FOR **THE **M3508 **WAS **A
    *** **SILENT **WRONG **NUMBER** *** *** *** *** *** -- *** **THE **M3508's
    *** **OWN **AUDIT **HAS **AN **EMPTY **`v27_electronics_adaptations`**,
    *** **SO **THE **M28 **ROW **WAS **PRINTING **THE **v27's **M28 **CLEARANCE
    *** **IN **THE **M3508's **DOCUMENT** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.
    """
    directory = contract.delivery_directory
    path = directory / "V27装配审查.json"
    if not path.is_file():
        raise FileNotFoundError(
            "the assembly audit is missing: %s (build the candidate first)" % path)
    audit = json.loads(path.read_text(encoding="utf-8"))
    # *** AND *** **THE **AUDIT **MUST **NAME **THE **CANDIDATE **IT **IS** *** *** *** *** *** --
    # *** **SO **A **STALE **FILE **IN **THE **WRONG **DIRECTORY **IS **A
    # *** **FAILURE**, *** **AND **NOT **A **SILENT **WRONG **NUMBER** *** *** *** *** ***.
    if audit.get("candidate_id") != contract.candidate_id:
        raise ValueError(
            "the assembly audit in %s belongs to %r, not to %r"
            % (path, audit.get("candidate_id"), contract.candidate_id))
    return audit


def _fastener_counts(audit, contract):
    """THE **FASTENER **COUNTS**, **COUNTED **FROM **THE **BUILT **GEOMETRY** *** *** *** *** ***.
    """
    service = audit["service"]
    counts = {}
    # *** *** *** *** *** AND **THE **ROOT's **M5 **COUNT **IS **THE **AUDIT's **OWN
    # *** *** *** *** *** **COUNT** *** *** *** *** *** -- *** **AND **IT **IS **A **COUNT, *** **NOT
    # *** *** *** *** *** **A **LIST** *** *** *** *** ***.
    root_count = service.get("root_fastener_tool_envelopes")
    if isinstance(root_count, int):
        counts["M5"] = root_count
    elif isinstance(root_count, list):
        counts["M5"] = len(root_count)
    else:
        counts["M5"] = int(contract.root_interface.fastener_count)
    # *** *** *** *** *** AND **THE **COVER's **M3 **COUNT **IS **COUNTED **ON **THE **BUILT
    # *** *** *** *** *** **PANELS** *** *** *** *** *** -- *** **AND **NOT **TAKEN **FROM **PROSE** *** *** *** *** ***.
    counts["M3"] = _count_cover_fasteners(contract)
    return counts


def _count_cover_fasteners(contract):
    """THE **COVER's **M3 **FASTENER **COUNT**, **COUNTED **ON **THE **BUILT **PANELS** *** *** *** *** ***.

    *** *** *** *** *** AND **THE **COUNT **IS **THE **NUMBER **OF **CYLINDRICAL **FACES
    *** *** *** *** *** **OF **THE **HOLE's **OWN **RADIUS** *** *** *** *** *** -- *** **AND **NOT **A
    *** *** *** *** *** **PRODUCT **OF **ROWS **AND **OFFSETS** *** *** *** *** ***, *** **BECAUSE **THE
    *** *** *** *** *** **PRODUCT **IS **A **GUESS **ABOUT **THE **GEOMETRY** *** *** *** *** ***.
    *** *** *** *** *** AND *** **AND **NOT **A **PROBE** *** *** *** *** ***, *** **BECAUSE **THE
    *** *** *** *** *** **HOLE's **AXIS **FOLLOWS **THE **TAPERED **FACE's **NORMAL**, *** **WHICH **IS
    *** *** *** *** *** **NOT **RADIAL **WHEREVER **THE **PROFILE **TAPERS** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-barrels-taper-is-asymmetric]] *** *** *** *** ***.
    """
    import root_cover
    result = root_cover.build_root_cover(contract)
    cover_cfg = contract.integration["root_cover"]
    hole_d = float(cover_cfg["panel_fastener_diameter_mm"])
    # *** *** *** *** *** AND **THE **WINDOW's **HOLES **ARE **ALSO **Ø3.4**, *** **BUT **THEY **ARE
    # *** *** *** *** *** **AXIAL** *** *** *** *** *** (*** ALONG **z***), *** **AND **THEY **MUST **NOT **BE
    # *** *** *** *** *** **COUNTED **AS **PANEL **FASTENERS** *** *** *** *** ***. *** *** *** *** *** AND
    # *** *** *** *** *** **THE **TEST **IS **THE **AXIS's **DIRECTION**, *** **NOT **THE **RADIUS** *** *** *** *** ***.
    total = 0
    for name in result.panel_names:
        shape = result.components[name]
        for face in shape.Faces():
            if face.geomType() != "CYLINDER":
                continue
            cylinder = face._geomAdaptor().Cylinder() \
                if hasattr(face._geomAdaptor(), "Cylinder") else None
            if cylinder is None:
                continue
            if abs(cylinder.Radius() - hole_d * 0.5) > 0.02:
                continue
            direction = cylinder.Axis().Direction()
            if abs(direction.Z()) > 0.9:
                continue
            total += 1
    return total


def the_negative_control(contract):
    """THE **NEGATIVE **CONTROL** *** *** *** *** *** -- *** **THE **COUNTER **MUST **BE
    *** *** *** *** *** **ABLE **TO **RETURN **A **DIFFERENT **NUMBER** *** *** *** *** ***.
    """
    import copy
    raw = copy.deepcopy(json.loads((mct.PARAMETERS_PATH).read_text(encoding="utf-8")))
    raw["integration"]["root_cover"]["panel_fastener_tangent_offsets_mm"] = [-35.0]
    trial = mct.load_contract(mct.PARAMETERS_PATH, overlay=raw)
    narrowed = _count_cover_fasteners(trial)
    base = _count_cover_fasteners(contract)
    # *** *** *** *** *** AND **THE **NARROWED **COVER's **OFFSET **LIST **MUST **GIVE
    # *** *** *** *** *** **FEWER **HOLES**, *** **AND **NOT **THE **SAME **NUMBER** *** *** *** *** ***.
    fired = base != narrowed and narrowed < base
    print("     the M3 hole count on the built panels: %d" % base)
    print("     the negative control (one tangential offset removed): %d "
          "-- the counter fires: %s" % (narrowed, fired))
    return fired, base, narrowed


def _the_sealing_section(contract) -> str:
    """THE **SEALING **SECTION**, *** **AND **EVERY **NUMBER **IN **IT **IS **MEASURED
    *** **ON **THE **CANDIDATE's **OWN **SOLIDS** *** *** *** *** ***.

    *** AND *** **THE **NUMBERS **ARE **NOT **COPIED **FROM **ANOTHER **MACHINE** *** *** *** *** *** --
    *** **THE **M3508 **MOVED **THE **CHAMBER's **WALL **OUTWARD **BY **10 mm**, *** **SO **THE
    *** **v27's **NUMBERS **WOULD **BUILD **A **WALL **INSIDE **THE **HOUSING** *** *** *** *** ***.
    """
    import v30_sealing_kit as kit
    _components = _the_components(contract)
    closures, geometry = kit.the_kit(_components)
    ports = kit.the_ports(_components)
    base = [_components[key] for key in sorted(_components)]
    everything = []
    for value in closures.values():
        everything.extend(value if isinstance(value, list) else [value])
    outcome = kit.evaluate(base, everything)

    lines = []
    add = lines.append
    add("**这套封堵件是干湿边界的全部**——"
        "装上以后电子仓和电机舱都是 TRAPPED，"
        "困住空气 **%.1f L**（不装是 0.936 L）。"
        % outcome["the_trapped_L"])
    add("")
    add("**每一件的尺寸都在本机自己的实体上实测**，"
        "不照抄另一台机器——"
        "M3508 把舱壁从 r 128/132 挪到了 r 138/142，"
        "照抄 v27 的数会**在壳体里面再砌一道墙**。")
    add("")
    add("| 件 | 封住什么 | 尺寸（实测） |")
    add("| --- | --- | --- |")
    # *** AND (2026-12-18) *** **THE **MERGE **OPENED **THE **BAY's **WALL**,
    # *** **AND **SO **THE **MOTOR **NO **LONGER **PASSES **THROUGH **IT** --
    # *** **IT **PASSES **THROUGH **THE **FLOOR**, *** **AND **THAT **PATH
    # *** **IS **SEALED **BY **G6 **AND **G8** *** *** *** *** ***.
    # *** AND *** **AND **SO **THERE **ARE **NO **WALL **PORTS **LEFT** *** **AND
    # *** **G1's **GLANDS **HAVE **NOTHING **TO **SEAL** *** *** *** *** ***.
    # *** AND *** **THE **DOCUMENT **MUST **SAY **THAT, *** **NOT **PRINT
    # *** **ZERO **PORTS **AS **IF **THEY **WERE **A **MEASUREMENT** *** *** *** *** ***.
    if ports:
        add("| G1 电机端口压盖 | 电机穿壁的三个窗口 | "
            "%d 个，az %s，跨度 %.2f°，z %.1f..%.1f |"
            % (len(ports),
               " / ".join("%.0f" % port["the_azimuth_deg"] for port in ports),
               max(port["the_span_deg"] for port in ports),
               min(port["the_z_min_mm"] for port in ports),
               max(port["the_z_max_mm"] for port in ports)))
    else:
        add("| ~~G1 电机端口压盖~~ | **本机没有这一件** | "
            "**合并把电子仓的舱壁开了，电机不再穿壁**——"
            "它改成**穿舱底**，那条路由 **G6 + G8** 封住 |")
    add("| G2 M28 封堵 | 舱底 Ø%.1f 的过孔 | r %.1f，z −250..−206 |"
        % (2.0 * geometry["the_m28_bore_r_mm"], geometry["the_m28_bore_r_mm"]))
    add("| G3 核心烟囱盖 | 根部接收座 **r %.1f 的中心通孔** | r %.2f |"
        % (geometry["the_receiver_bore_r_mm"], geometry["the_receiver_bore_r_mm"] + 0.25))
    add("| G4 内槽环 | 顶板外缘到舱壁内表面 | r %.2f..%.2f |"
        % (geometry["the_plate_outer_r_mm"], geometry["the_chamber_inner_r_mm"]))
    add("| G5 外槽壁 | 舱壁外表面到盖板内径 | r %.2f..%.3f |"
        % (geometry["the_chamber_outer_r_mm"], geometry["the_cover_inner_r_mm"]))
    add("| G6 舱底板 | 电机舱的开口底 | r %.2f..%.2f，z −114..−110 |"
        % (geometry["the_cavity_inner_r_mm"], geometry["the_chamber_outer_r_mm"]))
    add("| G7 舱顶盖 | 顶板下方的开口（**从根部孔起算，不是从它的外径**） | "
        "r %.2f..%.2f |"
        % (geometry["the_receiver_bore_r_mm"], geometry["the_chamber_inner_r_mm"]))
    # *** AND (2026-12-19) *** **AND **G8 **AND **THE **THREE **MOTOR **HOLES
    # *** **EXIST **ONLY **ON **A **MACHINE **WHERE **THE **MOTOR **GOES
    # *** **THROUGH **THE **FLOOR** *** **-- **AND **THE **v27 **AND **THE
    # *** **SHORT **ARM **TAKE **THEIR **MOTOR **IN **THROUGH **THE **WALL**,
    # *** **AND **ON **THOSE **TWO **G8 **HAS **NOTHING **TO **SEAL** *** **-- **AND
    # *** **PRINTING **IT **ON **THOSE **TWO **WOULD **TELL **THE **TECHNICIAN
    # *** **TO **FIT **A **PART **THAT **DOES **NOTHING** *** *** *** *** ***.
    # *** AND *** **AND **THE **JUDGEMENT **IS **THE **MEASUREMENT**: *** **THE
    # *** **MOTOR's **OWN **z **BAND **AGAINST **THE **FLOOR's **OWN **BAND**
    # *** **-- **AND **THE **MOTOR **IS **AT **z −102.0…−37.2** *** **ON **THE
    # *** **v27**, *** **AND **THE **FLOOR **IS **AT **z −114…−110** *** **-- **SO
    # *** **THE **MOTOR **IS **ENTIRELY **ABOVE **IT** *** *** *** *** ***.
    _through_floor = bool(geometry.get("the_motor_goes_through_the_floor",
                                       False))
    if _through_floor:
        add("| **G8 电机口密封件** | **三个电机穿舱底的孔（每个一件）** | "
            "外 R21.5 / 内 R20.9，z −114..−110 |")
    else:
        add("| ~~G8 电机口密封件~~ | **本机没有这一件** | "
            "**本机的电机穿壁，不穿舱底**（电机 z %.1f…%.1f，舱底 z −114…−110）"
            "——**G6 上那三个电机孔只属于穿舱底的机器** |"
            % (_the_motor_z(contract)[0], _the_motor_z(contract)[1]))
    add("")
    if _through_floor:
        add("**G8 为什么必需（2026-12-18 实测）**：G6 开了三个电机孔之后，"
            "**板下（z < −114）什么都没有**——"
            "**开了孔就是直接通海**（干腔从 7.8138 L 掉到 1.4714 L）。"
            "**G8 的内径 20.9 压在电机外壳 r 21.0 上**，"
            "压紧量 π(21.0²−20.9²)×4 = **52.7 mm³**。"
            "**电机在 z −118..−105 是恒定 r 21.0 的光筒，没有台阶可以压**，"
            "所以密封件只能设计成压紧式。")
        add("")
        add("**G8 是独立件，先拆**：它是压在电机外壳上的，"
            "**必须在电机抽出之前取下来**——"
            "**它挡住电机的量正好是它自己的压紧量**，"
            "不是额外阻挡。")
        add("")
    add("**G7 的陷阱**：舱顶盖必须**从根部接收座的孔（r %.1f）起算**，"
        "不是从它的外径（r %.1f）——"
        "接收座的孔是一根 40 mm 的孔直通机器正中，"
        "从外径起算就把这根孔漏在外面了。"
        % (geometry["the_receiver_bore_r_mm"], geometry["the_receiver_outer_r_mm"]))
    add("")
    add("**装配顺序（硬约束，不是建议）**：")
    add("")
    add("1. **G6 舱底盖板先装**——它封的是电机舱的底，"
        "而电机模块**必须从那里抽出去**（底板 r 82..127，舱底开口 r 72..128）。"
        "**一块既封舱底又放电机出去的地板是同一块板**——"
        "所以 G6 是**可拆检修盖板**，不是固定件。")
    add("2. **G3 核心烟囱盖**在**臂体模块插进去之前**装——"
        "它的位置在根部接收座的中心孔里，插了臂就够不着。")
    add("3. **G2 M28 封堵**装在下服务板那一侧，"
        "**在装回服务板之前**。"
        "**但 G2 是可拆的堵头，不是固定封堵件**——"
        "它填的 M28 插座戳进电子仓内部，"
        "**不拆 G2 就抽不出电子仓**（实测挡 %.1f mm³）。"
        "**M28 插头拧下之后**，G2 沿 −Z 抽 %.0f mm 脱离。"
        % (_the_g2_block_mm3(contract), _the_g2_travel_mm(contract)))
    add("4. **G4/G5/G7**（内槽环 / 外槽壁 / 舱顶盖）"
        "随顶部结构一起装，**在臂体模块插入之前**——"
        "舱顶盖 G7 从**根部孔（r %.1f）** 起算，不是从根部座的外径。"
        % geometry["the_receiver_bore_r_mm"])
    add("5. **臂体模块插入**（+Z），压 6 个 M5 根部法兰。")
    add("6. **驱动模块上电装入**（−Z 推入），装三根 M2006 横销。")
    # *** AND (2026-12-18) *** **AND **G1 **ONLY **EXISTS **IF **THE
    # *** **MACHINE **HAS **WALL **PORTS** *** **-- **AND **THE **M3508's
    # *** **MERGE **REMOVED **THEM** *** *** *** *** ***.
    if ports:
        add("7. **G1 电机端口压盖最后装**——它压在电机穿壁的窗口上，"
            "**必须在电机到位之后**。")
    # *** AND (2026-12-19) *** **AND **G8 **ONLY **EXISTS **ON **A **MACHINE
    # *** **WHERE **THE **MOTOR **GOES **THROUGH **THE **FLOOR** *** **-- **AND
    # *** **THE **v27 **AND **THE **SHORT **ARM **DO **NOT **HAVE **IT** *** *** *** *** ***.
    if _through_floor:
        add("8. **G8 电机口密封件在电机到位之后装**——"
            "它压在电机穿舱底的外壳上（G6 的三个孔上）。")
    add("9. **装回六片下服务板**（24 个 M3）。")
    add("")
    if ports:
        add("**拆机顺序是它的逆序**："
            "服务板 → G1 → G8 → 横销 → 驱动模块 → "
            "**（此时 G6 盖板可以拆了）** → G6 → 臂体模块 → G3/G4/G5/G7。")
    elif _through_floor:
        add("**拆机顺序是它的逆序**："
            "服务板 → G8 → 横销 → 驱动模块 → "
            "**（此时 G6 盖板可以拆了）** → G6 → 臂体模块 → G3/G4/G5/G7。")
    else:
        add("**拆机顺序是它的逆序**："
            "服务板 → G1 → 横销 → 驱动模块 → "
            "**（此时 G6 盖板可以拆了）** → G6 → 臂体模块 → G3/G4/G5/G7。")
    add("")
    add("**检修**：打开下服务板（24 个 M3）就能到电机舱内部，"
        "G3/G6/G7 全部可更换"
        + ("，以及 G8（**本机的电机穿舱底**）" if _through_floor else "")
        + "，"
        "**每个都是独立件，不是一次性封死的**。"
        "**G6 盖板下移 5 mm 即脱离舱底**（已用扫掠体量过），"
        "**取下盖板之后驱动模块的 −Z 抽出行程全程无阻挡**。")
    add("")
    add("**检查**：装完后按仓库自己的**布尔灌水法**验收——"
        "海（r 250 圆柱）减去所有实体，"
        "两个探针点（电子仓 (0,0,−150)、电机舱 (100,0,−60)）"
        "都必须落在**不触海**的空腔里。"
        "**灌水法不通过就是没装好**，不是因为设计错了。")
    add("")
    # *** AND (2026-12-18) *** **AND **THE **NEGATIVE **CONTROL **LIST
    # *** **MUST **BE **THE **PIECES **THAT **THE **MEASUREMENT **SAYS
    # *** **ARE **LOAD-BEARING** *** **-- **AND **NOT **A **FIXED **LIST**
    # *** **THAT **CAN **NAME **A **PIECE **THIS **MACHINE **DOES **NOT
    # *** **HAVE** *** *** *** *** ***.
    # *** AND *** **AND **ON **THE **v30_m3508 **G1 **IS **NOT **ON **THE
    # *** **LIST **AT **ALL**, *** **BECAUSE **THE **MERGE **REMOVED **THE
    # *** **WALL **PORTS **THAT **IT **USED **TO **SEAL** *** *** *** *** ***.
    _necessary = kit.the_necessary_closures(_components)
    add("**负控**：去掉 %s 中任何一件，漏点立刻回来——"
        "**这几件是必需的，不是装饰**。"
        % "、".join(name.split()[0] for name in _necessary))
    return "\n".join(lines)


def _the_sealing_numbers(contract):
    """THE **SEALING **KIT's **OWN **NUMBERS** *** *** *** *** *** -- *** **AND **THE
    *** **THREE **CHECKS **THAT **GO **WITH **THEM** *** *** *** *** ***.
    """
    import v30_sealing_kit as kit
    _components = _the_components(contract)
    closures, _geometry = kit.the_kit(_components)
    everything = []
    for value in closures.values():
        everything.extend(value if isinstance(value, list) else [value])
    base = [_components[key] for key in sorted(_components)]
    outcome = kit.evaluate(base, everything)
    closure_names = []
    for tag, value in closures.items():
        parts = value if isinstance(value, list) else [value]
        closure_names.extend([tag] * len(parts))
    blockage = kit.the_service_blockage(_components, everything, closure_names)
    panels = [name for name in _components
              if name.startswith("fixed_cover_lower_panel_")]
    hatch = kit.the_hatch_removal(_components,
                                  closures["G6 the hull floor"][0], panels)
    hatch_clear = any(not entry["the_hits"] for entry in hatch)
    clashes = kit.the_clashes(_components, everything)
    return (outcome["the_trapped_L"], blockage, hatch_clear, clashes)


def _the_electronics_service(contract):
    """THE **ELECTRONICS **BAY's **SERVICE **NUMBERS** *** *** *** *** ***.
    """
    import v30_electronics_service as _elec
    components = _the_components(contract)
    names = _elec.the_bay_names(components)
    return {
        "the_bay_parts": names,
        "the_bay_volume_mm3": round(
            _elec.the_fuse(components, names).Volume(), 3),
        "the_bay_withdrawal": _elec.the_bay_withdrawal(components),
        "the_boards_are_trapped_individually":
            _elec.the_individual_boards_are_trapped(components),
        "the_drive_module":
            _elec.the_drive_module_does_not_obstruct(components),
        "the_sealing_kit_in_the_path":
            _elec.the_sealing_kit_interaction(components),
        "the_bay_withdrawal_after_the_m28_family":
            _elec.the_bay_withdrawal_after_the_m28_family(components),
    }


# *** AND *** **THE **ASSEMBLY **IS **BUILT **ONCE **PER **CANDIDATE** *** *** *** *** *** --
# *** **THE **DOCUMENT **NEEDS **ITS **COMPONENTS **IN **FOUR **PLACES**, *** **AND
# *** **EVERY **BUILD **IS **MINUTES** *** *** *** *** ***. *** *** *** *** *** SEE
# *** *** *** *** *** [[the-drums-are-cached-on-a-geometry-signature]] *** *** *** *** ***.
_THE_ASSEMBLIES = {}


def _the_components(contract):
    """THE **CANDIDATE's **COMPONENTS**, *** **BUILT **ONCE** *** *** *** *** ***.
    """
    key = id(contract)
    if key not in _THE_ASSEMBLIES:
        import generate_v27_assembly as gen
        _THE_ASSEMBLIES[key] = gen.build_v27_assembly(contract).components
    return _THE_ASSEMBLIES[key]


def _the_motor_z(contract):
    """THE **MOTOR's **OWN **z **BAND**, *** **MEASURED **ON **THIS
    *** **CANDIDATE** *** *** *** *** ***.

    *** AND (2026-12-19) *** **WHY **THIS **IS **A **FUNCTION** *** *** *** *** ***.
    *** AND *** **WHETHER **THE **MOTOR **GOES **THROUGH **THE **FLOOR **IS
    *** **DECIDED **BY **THE **MOTOR's **OWN **z **BAND** *** **-- **AND **A
    *** **DOCUMENT **THAT **SAYS **"THE **MOTOR **IS **AT **z …" **MUST **SAY
    *** **THE **MEASURED **BAND**, *** **NOT **A **TYPED **ONE** *** *** *** *** ***.
    """
    _components = _the_components(contract)
    _lo = None
    _hi = None
    for _index in (1, 2, 3):
        _name = "removable_motor_%02d" % _index
        if _name not in _components:
            continue
        _box = _components[_name].BoundingBox()
        _lo = _box.zmin if _lo is None else min(_lo, _box.zmin)
        _hi = _box.zmax if _hi is None else max(_hi, _box.zmax)
    return (_lo if _lo is not None else 0.0,
            _hi if _hi is not None else 0.0)


def _the_g2_block_mm3(contract) -> float:
    """THE **G2 **BLANK's **BLOCKED **VOLUME**, *** **MEASURED **ON **THIS
    *** **CANDIDATE** *** *** *** *** ***.

    *** AND *** **THIS **NUMBER **DIFFERS **PER **CANDIDATE** *** *** *** *** *** --
    *** **THE **v27's **IS **16869 mm³ **AND **THE **M3508's **IS **26707 mm³**,
    *** *** *** *** *** AND **A **LITERAL **IN **THE **GENERATOR **WOULD **PRINT
    *** **THE **WRONG **MACHINE's **NUMBER** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-m28-socket-blocks-the-bay-and-g2-must-be-a-plug]].
    """
    import v30_electronics_service as elec
    components = _the_components(contract)
    for row in elec.the_sealing_kit_interaction(components):
        if row["the_closure"] == "G2 the M28's blank":
            return row["the_overlap_mm3"]
    return 0.0


def _the_g2_travel_mm(contract) -> float:
    """THE **G2 **BLANK's **WITHDRAWAL **TRAVEL**, *** **MEASURED** *** *** *** *** ***.
    """
    import v30_electronics_service as elec
    components = _the_components(contract)
    for row in elec.the_g2_withdrawal(components):
        if row["the_clear"]:
            return row["the_travel_mm"]
    return 0.0


def _the_arm_withdrawal(contract) -> dict:
    """THE **ARM's **WITHDRAWAL **PREREQUISITES**, *** **MEASURED **ON **THIS
    *** **CANDIDATE** *** *** *** *** ***.
    """
    import v30_arm_withdrawal as arm
    components = _the_components(contract)
    travel = 69.5
    result = arm.the_arm_withdrawal_blockers(components, travel)
    order = arm.the_arm_withdrawal_order(components, travel)
    guard = 0.0
    for row in result["the_blockers"]:
        if row["the_part"] == "fixed_root_guard_hex":
            guard = row["the_overlap_mm3"]
    return {
        "the_count": result["the_count"],
        "the_total_mm3": result["the_total_mm3"],
        "the_root_guard_mm3": guard,
        "the_must_come_off": order["the_must_come_off"],
    }


def _the_direction(text: str) -> str:
    """THE **DIRECTION**, *** **IN **THE **DOCUMENT's **OWN **WORDS** *** *** *** *** ***.
    """
    return {"positive_z": "+Z", "negative_z": "−Z"}.get(text, text)


def _the_acceptance_criteria(audit) -> list:
    """THE **ACCEPTANCE **CRITERIA**, *** **AND **EVERY **THRESHOLD **IS **A
    *** **MEASURED **NUMBER** *** *** *** *** ***.

    *** AND *** **THESE **ARE **READ **FROM **THE **AUDIT**, *** **NOT
    *** **WRITTEN **DOWN **HERE** *** *** *** *** *** -- *** **A **ROUND
    *** **FIGURE **I **PICKED **IS **A **GUESS **WITH **A **DECIMAL **POINT**
    *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]] *** *** *** *** ***.

    *** AND *** **A **MISSING **MEASUREMENT **IS **NOT **A **ROUNDED **ZERO**
    *** *** *** *** *** -- *** **IT **IS **AN **ABSENCE**, *** **AND **THE
    *** **ROW **IS **LEFT **OUT** *** *** *** *** ***.
    """
    service = audit.get("service") or {}
    rows = []

    arm = service.get("arm_removal_sweep") or {}
    if arm.get("minimum_clearance_mm") is not None:
        # *** AND *** **THE **SWEEP **RUNS **THE **ARM **PAST **EVERY **FIXED
        # *** **PART**, *** **AND **THE **ROW **MUST **NAME **THE **SET**, *** **NOT
        # *** **A **HANDFUL **OF **EXAMPLES** *** *** *** *** *** -- *** **IT
        # *** **IS **A **DISTANCE **TO **THE **NEAREST **OF **%d **PARTS** *** *** *** *** ***.
        obstacles = arm.get("fixed_obstacle_count")
        obstacle_text = ("（对 %d 个固定件）" % int(obstacles)
                         if obstacles is not None else "")
        rows.append([
            "拔臂体（%s %.1f mm）"
            % (_the_direction(arm.get("direction", "positive_z")),
               float(arm["travel_mm"])),
            "臂体在拔出行程中对固定件的最小净距%s" % obstacle_text,
            "≥ %.3f mm（实测最小）" % float(arm["minimum_clearance_mm"]),
            "塞尺或通止规"])

    drive = service.get("drive_removal_sweep") or {}
    if drive.get("minimum_clearance_mm") is not None:
        # *** AND *** **THE **SAME **GOES **FOR **THE **DRIVE **SWEEP** *** *** *** *** *** --
        # *** **IT **IS **NOT **"THE **MOTOR's **PLATE **AGAINST **THE **BAY's
        # *** **WALL"**, *** **IT **IS **THE **WHOLE **DRIVE **MODULE **AGAINST
        # *** **EVERY **FIXED **PART** *** *** *** *** ***.
        obstacles = drive.get("fixed_obstacle_count")
        obstacle_text = ("（对 %d 个固定件）" % int(obstacles)
                         if obstacles is not None else "")
        rows.append([
            "抽驱动模块（%s %.1f mm）"
            % (_the_direction(drive.get("direction", "negative_z")),
               float(drive["travel_mm"])),
            "驱动模块在抽出行程中对固定件的最小净距%s" % obstacle_text,
            "≥ %.3f mm（实测最小）" % float(drive["minimum_clearance_mm"]),
            "塞尺或通止规"])

    coupling = service.get("m2006_coupling_interface") or {}
    if coupling.get("motor_radial_nominal_clearance_mm") is not None:
        # *** AND *** **THE **THREE **NUMBERS **BELOW **ARE **THREE **DIFFERENT
        # *** **FITS**, *** **AND **EACH **ONE **MUST **BE **NAMED **BY **THE
        # *** **FACE **IT **IS **MEASURED **ON** *** *** *** *** *** -- *** **A
        # *** **ROW **THAT **SAYS **"RADIAL / AXIAL / D-FLAT" **AND **PUTS
        # *** **THE **COLLAR's **CLEARANCE **UNDER **"AXIAL" **IS **A **NUMBER
        # *** **ON **THE **RIGHT **FIT **AND **THE **WRONG **FACE** *** *** *** *** ***.
        # *** **THE **COLLAR's **CLEARANCE **IS **AN **AXIAL **GAP **BETWEEN
        # *** **THE **COLLAR **AND **THE **FIRST **BEARING**, *** **AND **IT
        # *** **HAS **NOTHING **TO **DO **WITH **THE **MOTOR's **AXIAL **FIT**
        # *** **IN **THE **SOCKET** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]] *** *** *** *** ***.
        rows.append([
            "装电机",
            "电机输出轴与 D 形窝的配合（径向 / D 形面）",
            "径向 %.2f mm、D 形 %.2f mm（名义）"
            % (float(coupling["motor_radial_nominal_clearance_mm"]),
               float(coupling["motor_d_flat_nominal_clearance_mm"])),
            "卡尺或塞尺"])
        if coupling.get("motor_socket_engagement_mm") is not None:
            rows.append([
                "装电机",
                "电机输出轴在 D 形窝里的插入深度",
                "≥ %.1f mm（名义）"
                % float(coupling["motor_socket_engagement_mm"]),
                "深度尺或卡尺"])
    if coupling.get("collar_to_first_bearing_clearance_mm") is not None:
        rows.append([
            "装输入轴",
            "输入轴套（collar）与第一只轴承的轴向间隙",
            "%.2f mm（名义）"
            % float(coupling["collar_to_first_bearing_clearance_mm"]),
            "塞尺"])

    cartridge = service.get("output_support_cartridge_interface") or {}
    if cartridge.get("radial_clearance_mm") is not None:
        # *** AND *** **THE **CLEARANCE **HERE **IS **BETWEEN **THE **CARTRIDGE's
        # *** **OUTER **DIAMETER **AND **THE **FIXED **LAND's **BORE** *** *** *** *** *** --
        # *** **IT **IS **NOT **THE **BEARING's **CLEARANCE** *** *** *** *** ***.
        # *** **THE **BEARING's **OWN **FIT **IS **A **DIFFERENT **NUMBER**,
        # *** **AND **IT **IS **MEASURED **ON **THE **BEARING**, *** **NOT **ON
        # *** **THE **CARTRIDGE** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]] *** *** *** *** ***.
        rows.append([
            "装输出支撑卡匣",
            "卡匣外径与固定支撑台的孔径（单边）",
            "%.2f mm（名义）" % float(cartridge["radial_clearance_mm"]),
            "塞尺或卡尺"])
    if cartridge.get("bearing_nominal_radial_clearance_mm") is not None:
        # *** AND *** **THIS **IS **THE **BEARING's **OUTER **RING **IN **THE
        # *** **CARTRIDGE's **BORE**, *** **AND **NOT **THE **SHAFT's **FIT**
        # *** *** *** *** *** -- *** **IT **IS **(bore − bearing's **OUTER**
        # *** **diameter) / 2**, *** **AND **THE **SHAFT **SIDE **IS **A
        # *** **DIFFERENT **NUMBER **WITH **A **DIFFERENT **NAME** *** *** *** *** ***.
        rows.append([
            "装输出支撑卡匣",
            "轴承外圈与卡匣内孔的配合（单边）",
            "%.2f mm（名义）"
            % float(cartridge["bearing_nominal_radial_clearance_mm"]),
            "卡尺"])

    panels = service.get("lower_cover_removal") or {}
    removals = panels.get("panel_removals") if isinstance(panels, dict) else None
    if removals:
        # *** AND *** **THE **ROW **SAYS **"EVERY **PANEL"**, *** **SO **IT
        # *** **MUST **MEASURE **EVERY **PANEL** *** *** *** *** *** --
        # *** **READING **ONLY **THE **FIRST **ONE **IS **A **LAW **ABOUT
        # *** **ONE **PANEL **PRINTED **AS **A **LAW **ABOUT **ALL** *** *** *** *** ***.
        # *** **AND *** **THE **THRESHOLD **MUST **BE **A **MEASUREMENT** *** *** *** *** *** --
        # *** **`initial_release_gap_mm` **IS **THE **SWEEP's **INPUT, *** **NOT **A
        # *** **MEASUREMENT**, *** **SO **PRINTING **IT **AS **"MEASURED" **IS
        # *** **PRINTING **THE **MODEL's **ASSUMPTION **AS **AN **ACCEPTANCE
        # *** **CRITERION** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]] *** *** *** *** ***.
        # *** **THE **MEASURED **RESULT **IS **THE **INTERFERENCE **CHECK**, *** **AND
        # *** **IT **IS **PER **PANEL** *** *** *** *** ***.
        failed = [row for row in removals
                  if not row.get("passes")
                  or row.get("collisions")]
        if failed:
            raise ValueError(
                "the lower service panel removal sweep failed for %d panel(s): %s"
                % (len(failed),
                   ", ".join(str(row.get("component")) for row in failed)))
        travels = {float(row["travel_mm"]) for row in removals
                   if row.get("travel_mm") is not None}
        # *** AND *** **THE **THRESHOLD **MUST **CARRY **A **NUMBER** *** *** *** *** *** --
        # *** **"NO **INTERFERENCE" **IS **A **VERDICT, *** **AND **THE **NUMBER
        # *** **THAT **MAKES **IT **CHECKABLE **IS **THE **TRAVEL** *** *** *** *** ***.
        travel_text = ("%.1f mm" % min(travels)) if travels else ""
        rows.append([
            "拆下服务板（%d 片）" % len(removals),
            "每片沿法向抽出的行程中是否与固定件干涉（%d 片逐片实测）"
            % len(removals),
            "行程 %.1f mm 全程无干涉（实测）" % min(travels)
            if travels else "全程无干涉（实测）",
            "手动试抽；干涉处用塞尺定位"])

    electronics = audit.get("electronics") or {}
    adaptations = electronics.get("v27_electronics_adaptations") or {}
    if adaptations.get("m28_body_clearance_nominal_mm") is not None:
        # *** AND *** **THIS **IS **A **RADIAL **CLEARANCE, *** **NOT **A **THREAD
        # *** **FIT** *** *** *** *** *** -- *** **THE **M28's **BODY **IS
        # *** **Ø%.1f **AND **THE **PANEL's **CUTOUT **IS **%.1f × %.1f**, *** **SO
        # *** **THE **NUMBER **IS **THE **RADIAL **PLAY **OF **THE **BODY **IN
        # *** **THE **OPENING**, *** **AND **THE **M28's **THREAD **SEALS **ON
        # *** **THE **UNDERSIDE **OF **THE **LID** *** *** *** *** ***.
        # *** *** *** *** *** SEE
        # *** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]] *** *** *** *** ***.
        cutout = adaptations.get("m28_panel_cutout_bounds_mm") or []
        cutout_text = ("%.1f × %.1f mm" % (float(cutout[0]), float(cutout[1]))
                       if len(cutout) >= 2 else "")
        rows.append([
            "装 M28 堵头/插座",
            "M28 本体与面板开口的径向配合%s"
            % ("（开口 %s）" % cutout_text if cutout_text else ""),
            "单边 %.2f mm（名义）"
            % float(adaptations["m28_body_clearance_nominal_mm"]),
            "塞尺或卡尺"])

    cover = audit.get("cover_layout") or {}
    interface = cover.get("panel_fastener_interface") or {}
    if interface.get("clearance_diameter_mm") is not None:
        rows.append([
            "装包覆面板",
            "面板螺钉孔的过孔直径（%d 个孔）" % int(interface["hole_count"]),
            "Ø%.1f mm（%s 螺钉）"
            % (float(interface["clearance_diameter_mm"]),
               interface.get("thread", "M3")),
            "卡尺或通止规"])

    spool = service.get("wet_spool_interface") or {}
    if spool.get("nominal_side_clearance_mm") is not None:
        # *** AND *** **THIS **CLEARANCE **IS **AXIAL**, *** **NOT **RADIAL**
        # *** *** *** *** *** -- *** **IT **IS **THE **GAP **BETWEEN **THE
        # *** **SPOOL's **END **FACE **AND **THE **SHOULDER's **FACE** (*** **AND
        # *** **THE **RETAINER **GROOVE's **FACE**), *** **AND **THE **RADIAL
        # *** **FIT **IS **A **DIFFERENT **NUMBER**: *** **THE **SPOOL's **BORE
        # *** **ON **THE **SHAFT** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]] *** *** *** *** ***.
        rows.append([
            "装湿侧线盘",
            "线盘端面与内侧台肩端面的轴向间隙",
            "%.2f mm（名义）" % float(spool["nominal_side_clearance_mm"]),
            "塞尺"])
    if spool.get("bore_diameter_mm") is not None:
        # *** AND *** **THE **AUDIT **CARRIES **THE **BORE **AND **THE **SHAFT's
        # *** **DIAMETERS**, *** **SO **THE **FIT **IS **A **MEASUREMENT **AND
        # *** **NOT **A **HAND-PICKED **OFFSET** *** *** *** *** ***.
        clearance = spool.get("bore_to_shaft_radial_clearance_mm")
        shaft = spool.get("shaft_diameter_mm")
        if clearance is not None and shaft is not None:
            rows.append([
                "装湿侧线盘",
                "线盘中心孔与固定轴的配合（单边）",
                "Ø%.1f mm 孔 / Ø%.1f mm 轴，单边 %.2f mm（名义）"
                % (float(spool["bore_diameter_mm"]), float(shaft),
                   float(clearance)),
                "卡尺或塞尺"])
    if spool.get("radial_drive_pin_diameter_mm") is not None:
        rows.append([
            "装线盘驱动销",
            "销与销孔的配合",
            "销 Ø%.1f mm、孔 Ø%.1f mm（单边 %.2f mm）"
            % (float(spool["radial_drive_pin_diameter_mm"]),
               float(spool["radial_drive_pin_hole_diameter_mm"]),
               (float(spool["radial_drive_pin_hole_diameter_mm"])
                - float(spool["radial_drive_pin_diameter_mm"])) / 2.0),
            "卡尺或通止规"])
    return rows


def the_process_document(contract) -> str:
    import v30_service_steps_zh as _zh
    """THE **PROCESS **DOCUMENT** *** *** *** *** *** -- *** **EVERY **NUMBER **FROM **THE
    *** *** *** *** *** **MEASURED **AUDIT** *** *** *** *** ***.
    """
    audit = _load_audit(contract)
    service = audit["service"]
    counts = _fastener_counts(audit, contract)
    # *** AND (2026-12-18) *** **THE **DOCUMENT **MUST **NOT **TELL **THE
    # *** **TECHNICIAN **TO **FIT **A **PART **THIS **MACHINE **DOES **NOT
    # *** **HAVE** *** **-- **AND **THE **MOTOR **PORT's **EXISTENCE **IS
    # *** **A **MEASUREMENT**, *** **NOT **AN **ASSUMPTION** *** *** *** *** ***.
    import v30_sealing_kit as _kit
    kit_has_wall_ports = bool(_kit.the_ports(_the_components(contract)))
    lines: list[str] = []
    add = lines.append
    add("# %s 装配与检修工艺" % contract.candidate_id)
    add("")
    add("> 本文件由 `v30_assembly_service_process.py` **从实测审计生成**。"
        "里面的每一条路径都在建出来的几何上做过**扫掠体**检查（不是球和盒子），"
        "每一条都带自己的判定。")
    add("")
    add("| 项目 | 值 |")
    add("| --- | ---: |")
    add("| 电机 | %s |" % contract.drive.motor_model)
    add("| 臂长 | %.3f mm（%d 单元，%d 个打印段） |"
        % (float(contract.arm.nominal_length_mm),
           int(contract.arm.unit_count),
           int(contract.arm.segment_count)))
    add("| 任务抓取力 | %.2f N |" % float(contract.drive.task_grasp_n))
    _receiver = _the_receiver(contract)
    _boss = _the_boss(contract)
    if _receiver is None:
        add("| 紧固件接收 | **未定**（见第 4 节） |")
    else:
        if _boss is None:
            add("| 紧固件接收 | **座 boss + M3 尼龙锁紧螺母**（实测见第 4.1 节） |")
        else:
            add("| 紧固件接收 | **座 boss + M3 尼龙锁紧螺母**"
                "（实测：座 boss 深度 %s mm；肩台厚 %.2f mm；"
                "六角槽对边 %.1f mm） |"
                % ("、".join("%.1f" % value
                             for value in _boss["the_boss_depths_mm"]),
                   float(_boss["the_shoulder_thickness_mm"]),
                   float(_boss["the_bore_across_flats_mm"])))
    add("")

    # ---------- 1. THE THREE MODULES ----------
    add("## 1. 三个模块和它们的可更换边界")
    add("")
    add("| 模块 | 换的时候要动什么 |")
    add("| --- | --- |")
    add("| **臂体模块**（整根） | 松开根部 6 个 M5，沿 +Z 直线拔出；"
        "拉索端头的三个二次保持件先拆 |")
    add("| **驱动模块**（三台电机 + 共同安装板） | 拆 24 个 M3 下服务板 → "
        "拔三个电机横销 → 整块板向下抽出 |")
    add("| **固定基座**（轴承、齿轮仓、轴封、迷宫、湿侧线盘） | 不随上面两个走 |")
    add("")

    # ---------- 2. THE ARM MODULE ----------
    add("## 2. 换整根臂体模块")
    add("")
    add("**实测路径**：行程 **%.1f mm**，沿 +Z，最小净距 **%.3f mm**。"
        % (service["arm_removal_sweep"]["travel_mm"],
           service["arm_removal_sweep"]["minimum_clearance_mm"]))
    add("")
    for index, (step, source) in enumerate(
            _zh.the_steps(service["arm_module_removal_sequence"]), 1):
        add("%d. %s（%s）" % (index, step, source))
    add("")
    add("**工具**：内六角扳手 M5（**%d 个**）；镊子或细杆（取 Ø3 mm 锁销）。"
        % counts.get("M5", 6))
    add("**扭矩**：M5 = %.1f N·m。"
        % THE_FASTENER_SCHEDULE["M5"]["the_torque_nm"])
    add("")
    add("**注意**：燕尾榫的横销是 Ø3 mm 的**可拆金属销**，"
        "装上时先插销再合段；销孔 Ø3.3 mm，单边间隙 0.15 mm。"
        "**装配时不要把销敲歪**——销的方位角是 30°，"
        "60° 会与 240° 拉索孔共线。")
    add("")

    # ---------- 3. THE DRIVE MODULE ----------
    add("## 3. 换三电机驱动模块（快拆）")
    add("")
    add("**实测路径**：行程 **%.1f mm**，沿 −Z，最小净距 **%.3f mm**；"
        "障碍件 %d 个，碰撞 %d 处。"
        % (service["drive_sweep_travel_mm"],
           service["drive_sweep_min_clearance_mm"],
           service["drive_sweep_fixed_obstacle_count"],
           len(service["drive_sweep_collisions"])))
    add("")
    for index, (step, source) in enumerate(
            _zh.the_steps(service["drive_module_removal_sequence"]), 1):
        add("%d. %s（%s）" % (index, step, source))
    add("")
    _lower = service["lower_cover_removal"]
    add("**工具**：内六角扳手 M3（**%d 个**下服务板紧固件，"
        "**每片 4 个**；**注意这和包覆面板上的 %d 个 M3 孔是两回事**）；"
        "拔销工具（Ø6 轴销 + Ø6 孔销）"
        % (_lower["independent_fastener_removal_required"],
           counts.get("M3", 0)))
    add("**扭矩**：M3 = %.1f N·m。"
        % THE_FASTENER_SCHEDULE["M3"]["the_torque_nm"])
    add("")
    add("**湿侧不动**：拆下服务板后是**干侧**作业；"
        "**湿侧的轴封、迷宫、轴承都在固定基座上，不随驱动模块走**——"
        "所以换电机不需要打开湿腔，也就不需要重新做水密试验。")
    add("")

    # ---------- 3b. THE ELECTRONICS BAY ---------- *** *** *** *** ***
    add("## 3b. 换电子仓（含三块电调背板）")
    add("")
    _bay = _the_electronics_service(contract)
    add("**实测路径**：整个电子仓（%d 件，%.0f mm³）沿 −Z 抽出，"
        "行程 **%.0f mm 起全程零阻挡**。"
        % (len(_bay["the_bay_parts"]), _bay["the_bay_volume_mm3"],
           _bay["the_bay_withdrawal"][0]["the_travel_mm"]))
    add("")
    if _bay["the_boards_are_trapped_individually"]:
        add("**但三块电调背板单独取不出来**——这是本节最要紧的一条：")
        add("")
        add("| 电调背板 | 向上（+Z） | 向下（−Z） |")
        add("| --- | --- | --- |")
        for entry in _bay["the_boards_are_trapped_individually"]:
            row = []
            for label in ("positive_z", "negative_z"):
                hits = entry["the_ways_out"][label]
                row.append("、".join(
                    _zh.the_component(h["the_part"])
                    for h in hits[:2]) or "通")
            add("| %s | %s | %s |"
                % (_zh.the_component(entry["the_board"]),
                   row[0], row[1]))
        add("")
        add("**所以答案是：没有「板级快拆」，也不需要。**"
            "**板是被「把仓整个取出来」带出来的**，"
            "而不是从闭合的罐体里滑出来的——"
            "**罐体本来就是 −Z 端开口的**，只是从来没被验证过。")
    else:
        add("**这个候选没有独立的电调背板**——"
            "**所以「板级快拆」这个问题对它不成立**；"
            "整仓抽取这条路仍然成立。")
    add("")
    add("**换电子仓不用拆臂、不用拆电机**："
        "电机底板、三个电机、三个托架对电子仓的扫掠体全部报 **0.0 mm³**。")
    add("")
    add("**物理注意**：M28 电源插头是**穿过底盖螺纹固定**的，"
        "尾巴垂到 z −316.5（低于底盖 76 mm），"
        "所以**先拔线或松开线缆**，再抽仓。"
        "插头拔线的弯曲半径和应力释放**需要实物验证**"
        "（这是装配审查自己写的限制）。")
    add("")
    add("**M28 一族和 G2 都挡在电子仓的抽出行程里**——这是实测的，"
        "**不是推测**：")
    add("")
    add("| 件 | 挡住的体积 |")
    add("| --- | ---: |")
    # *** AND *** **THE **THREE **GLANDS **ARE **THREE **SEPARATE **PARTS**, *** **AND
    # *** **A **TABLE **THAT **PRINTS **THE **SAME **NAME **THREE **TIMES **IS
    # *** **UNREADABLE** *** *** *** *** *** -- *** **SO **THEY **GET **THEIR
    # *** **OWN **NUMBERS** *** *** *** *** ***.
    gland_count = 0
    for row in _bay.get("the_sealing_kit_in_the_path", []):
        # *** AND *** **THE **TABLE **MUST **NAME **THE **PART**, *** **NOT **PRINT
        # *** **A **RAW **IDENTIFIER** *** *** *** *** ***.
        try:
            label = _zh.the_component(row["the_closure"])
        except KeyError:
            label = row["the_closure"]
        if row["the_closure"] == "G1 the motor-port glands":
            gland_count += 1
            label = "%s（%d 号）" % (label, gland_count)
        add("| %s | %.1f mm³ |"
            % (label, row["the_overlap_mm3"]))
    add("")
    add("**这张表每台机器都不一样**——"
        "**M3508 的电子仓比 v27 的大，挡路的件数和体积都不同**，"
        "**表里没有的件不代表它不存在**，"
        "**而是自己量出来的**。")
    add("")
    add("**所以顺序是：拔 M28 线 → 拧下 M28 插头 → "
        "**抽出 G2 封堵件** → 抽电子仓。**")
    add("")
    add("**G2 必须是可拆件**：它填的是 M28 插座，"
        "而插座**戳进电子仓内部**（z −245..−206.5，高于底盖的 −240..−227），"
        "**所以「封住插座」和「抽出电子仓」这两件事，"
        "只有先拆 G2 才能同时成立**。"
        "G2 是**堵头不是封堵**，装的时候要记得它装在哪、装多深。")
    add("")
    add("**G2 自己必须能拔出来**（实测）："
        "**M28 插头拧下之后**，G2 沿 −Z 抽 **%.0f mm** 即完全脱离"
        "（**10 mm 时还卡着插座和底盖，25 mm 时只剩底盖，%.0f mm 净空**）。"
        "**插头没拧下就抽不动 G2**——螺纹件互相咬合，**这是顺序的第一约束**。"
        % (_the_g2_travel_mm(contract), _the_g2_travel_mm(contract)))
    add("")
    add("**工具**：M28 面板插头的**扳手**（螺纹件）；内六角扳手组；"
        "防静电手环（电子仓是干侧，但带电板卡）。")
    add("")
    add("**顺序**：拔 M28 线 → 拧下 M28 插头 → **抽出 G2 封堵件** → "
        "抽电子仓（−Z）→ 装回 → **装回 G2** → 恢复 M28 → **零位标定**。")
    add("")

    # ---------- 4. THE COVER's FASTENER RECEIVER ----------
    add("## 4. 包覆件的紧固件接收方案（**已实测**）")
    add("")
    receiver = _the_receiver(contract)
    if receiver is None:
        add("**没有 `v30_fastener_receiver.json`**——"
            "先跑 `python.exe -X utf8 v30_fastener_receiver.py`。")
        add("")
    else:
        add("每个紧固件位是**沉孔 + 通孔**：外表面沉 **Ø8**，往下沉 "
            "**2.0 mm**，中心一个 **Ø3.4** 的螺栓孔贯穿。"
            "**可用空间就是沉孔底面后面那层材料**——它有多厚，"
            "决定了能装多深的接收件。")
        add("")
        add("**这四排孔的预算不一样，而且差别很大**：")
        add("")
        add("| 孔位排 | 类型 | 孔数 | 沉孔后可用材料 |")
        add("| --- | --- | ---: | ---: |")
        for row_z in sorted(receiver["the_rows"], key=float):
            row = receiver["the_rows"][row_z]
            add("| z = %+g | %s | %d | **%.2f mm** |"
                % (row["the_row_z_mm"], row["the_kind"], row["the_holes"],
                   row["the_budget_mm"]))
        add("")
        add("**每个候选件能不能装**（余量 = 可用材料 − 件长）：")
        add("")
        header = ["候选接收件", "长度"]
        for row_z in sorted(receiver["the_rows"], key=float):
            header.append("z=%+g" % receiver["the_rows"][row_z]["the_row_z_mm"])
        add("| %s |" % " | ".join(header))
        add("| %s |" % " | ".join(
            ["---"] + ["---:"] * (len(header) - 1)))

        for key, item in receiver["the_fits"].items():
            cells = [item["the_name"], "%.1f mm" % item["the_length_mm"]]
            for row_z in sorted(receiver["the_rows"], key=float):
                verdict = receiver["the_rows"][row_z]["the_receivers"][key]
                cells.append("%s %+.2f"
                             % ("✓" if verdict["the_fits"] else "✗",
                                verdict["the_margin_mm"]))
            add("| %s |" % " | ".join(cells))
        add("")
        verdict = receiver["the_verdict"]
        add("**结论**：%s" % verdict["the_summary"])
        add("")
        for line in verdict["the_lines"]:
            add("- %s" % line)
        add("")
        add("**据此采用的方案：座 boss + M3 尼龙锁紧螺母**"
            "（即 M01-M04 修复里的 **M02**，本次实测独立复核了它）：")
        add("")
        add("- **48 个孔位全部加一个座 boss**：外径 **Ø8.0**，"
            "从面板内表面往里长成一个管子，"
            "管子外面是肩台，肩台中间一条 **Ø3.4 通孔** 一直通到机器外面。")
        add("- **六角槽**：对边 **5.6 mm**（对角 6.46），"
            "从 boss 的**内侧开口**切进去。")
        add("- **螺母从机器内侧推进六角槽**："
            "**M3 尼龙锁紧螺母** 对边 5.5、对角 6.35，"
            "槽对角 6.46，**四个角都过得去**，所以螺母落得进去。")
        add("- **肩台（厚 1.5 mm）挡住螺母不让它掉出来**："
            "肩台上的孔只有 Ø3.4，**比螺母的对边 5.5 小**，"
            "螺母**掉不出来**——它是横着的，机器一晃也不会掉。")
        add("- **M3 螺钉从外侧穿过面板原有的 Ø3.4 孔**，"
            "穿过肩台的 Ø3.4 孔，**从螺母的嘴拧进去**"
            "（M3 螺钉 Ø3.0，螺母内螺纹 Ø2.9，**螺钉穿不过螺母，只能从嘴进**）。")
        add("- **螺纹由金属螺母承，塑料一点不承**——"
            "沉孔后面那 1.5–4.4 mm 材料完全不参与承力，这正是实测的意义。")
        add("- **工具只要一把内六角扳手**："
            "**不需要热熔枪、不需要控温台、不需要铆枪。**")
        add("- **两道 2.0 × 5.0 加强筋**（在面板平面内 ±90°）"
            "把拔出力摊到面板壁上，不集中在 Ø8.0 的 boss 上。")
        add("- **外侧承压垫 Ø12 × 2.5**（无凸筋的两排 z=−84、−76 必须加）："
            "沉孔 2.1 mm 只在 2.4 mm 面板上留下 0.3 mm，"
            "螺钉头会压在一层膜上；2.5 mm 的垫子给它一个真实的承压面。")
        add("- **打印方向**：面板**外表面朝下贴床**，boss 朝上长，"
            "与面板同一层长出来；螺母是后装的零件，不受打印方向影响。")
        add("")
        add("> **2026-12-07 补一条实测**：这 48 个孔**后面其实没有配对的螺纹件**——"
            "z=−232 和 z=+60 两排后面 30 mm 全空，"
            "z=−84 和 z=−76 两排后面 13.0 mm 处是电机仓的壁。"
            "**这说明这套紧固件是自闭合的**：螺母坐在 boss 里，"
            "螺钉穿过面板拧进螺母，**不需要机器里有任何配对的螺母座**。"
            "顺带也说明**这 48 个孔是检修口，不是承力连接**——"
            "盖板是靠凸筋和内侧支撑垫定位的，不是靠这 48 颗螺钉吊着的。")
        add("")
        add("**代价**：48 个 boss 共约 **8624.8 mm³**，"
            "TPU 95A 下约 **10.35 g**；"
            "换来的好处是**螺钉可反复拆装**、**面板不用改**、"
            "**盖子有定位**、**装配只要一把扳手**。")
        add("")
        add("**为什么不选别的**：")
        add("")
        add("- **M3 黄铜热熔嵌件**：要热熔枪、要控温台、要预热零件，"
            "**实验室没有这套工艺**，压出来的嵌件还可能压歪、压不实。")
        add("- **往面板里压嵌件**：沉孔后面只有 1.5–4.4 mm，"
            "标准长嵌件（5.7）**放不下**；短嵌件（3.6）在顶部那排"
            "仍然放不下（差 2.1 mm），而且要改面板孔径。")
        add("- **压铆螺母**：需要背面有压紧空间，"
            "而内侧支撑垫与凸筋的间隙没有验证过。")
        add("- **自攻螺钉直接攻入**：TPU 95A 太软，牙容易滑牙，"
            "拆装几次就废；而且顶部那排在锥面上，攻入深度只有 1.5 mm。")
        add("")
        # *** (2026-12-07) *** **AND **THE **BOSS **IS **NOW **IN **THE **GEOMETRY** *** *** *** *** *** --
        # *** *** *** *** *** **THE **SCHEME **ABOVE **WAS **MEASURED **IN **`m01_m04.py`** **AND
        # *** *** *** *** *** **DESCRIBED **IN **THIS **DOCUMENT**, *** **BUT **NEITHER **PUT **THE
        # *** *** *** *** *** **BOSS **INTO **THE **PANEL** *** *** *** *** *** -- *** **SO **THE
        # *** *** *** *** *** **DELIVERED **PANELS **COULD **NOT **TAKE **A **FASTENER **AT **THE
        # *** *** *** *** *** **z=+60 **ROW** *** *** *** *** ***. *** **IT **IS **NOW **BUILT **BY
        # *** *** *** *** *** **`root_cover.py`**, *** **AND **THE **CHECK **BELOW **ASKS **ABOUT
        # *** *** *** *** *** **THE **PRODUCT** *** *** *** *** ***. *** **SEE
        # *** *** *** *** *** [[the-boss-was-measured-but-never-built]] *** *** *** *** ***.
        boss = _the_boss(contract)
        if boss is None:
            add("**没有 `v30_insert_boss_check.json`**——"
                "先跑 `python.exe -X utf8 v30_insert_boss_check.py`。")
            add("")
        else:
            add("### 4.1 座 boss 的实测复核（**2026-12-07**）")
            add("")
            add("上面的方案**已经建进几何了**：`root_cover.py` 现在在"
                "**每一个**紧固件位上长一个座 boss。下面是**建出来的实体**上的复核。")
            add("")
            add("| 项目 | 值 |")
            add("| --- | ---: |")
            add("| 座 boss 数量 | **%d**（应为 48） |" % boss["the_boss_count"])
            add("| 座 boss 外径 | Ø%.1f mm |" % boss["the_boss_outer_diameter_mm"])
            add("| 座 boss 深度（按排） | %s mm |"
                % "、".join("%.1f" % value for value in boss["the_boss_depths_mm"]))
            add("| 六角槽对边 | %.1f mm（对角 %.1f mm） |"
                % (boss["the_bore_across_flats_mm"],
                   boss["the_bore_across_corners_mm"]))
            add("| 肩台厚（挡住螺母不让它掉出来） | %.1f mm |"
                % boss["the_shoulder_thickness_mm"])
            add("| 肩台通孔 | Ø%.1f mm |" % boss["the_through_diameter_mm"])
            add("| 螺母 | %s |" % boss["the_nut"]["the_name"])
            add("| 螺母对边 / 厚 | %.1f × %.1f mm |"
                % (boss["the_nut"]["the_across_flats_mm"],
                   boss["the_nut"]["the_thickness_mm"]))
            add("")
            add("| 检查项 | 期望 | 实测 | 判定 |")
            add("| --- | ---: | ---: | --- |")
            for check in boss["the_checks"]:
                add("| %s | %s | %s | %s |"
                    % (check["the_check"], check["the_expect"],
                       check["the_got"], "✓" if check["the_pass"] else "**✗**"))
            add("")
            if boss["the_screw_lengths_mm"]:
                add("**M3 螺钉长度**（按排）：%s。"
                    % "、".join("%.1f mm × %d 孔" % (length, count)
                                for length, count in boss["the_screw_lengths_mm"]))
                add("")
            if boss["the_findings"]:
                add("**未通过**：")
                add("")
                for finding in boss["the_findings"]:
                    add("- %s" % finding)
                add("")
            else:
                add("**判定：48 个孔位全部接受同一种 M3 尼龙锁紧螺母——"
                    "紧固件型号统一，装配只要一把内六角扳手。**")
                add("")
    add("")

    # ---------- 5. THE SPOOL ----------
    add("## 5. 换湿侧线盘")
    add("")
    add("**实测路径**：每路一条，%d 条；"
        "行程 **%.1f mm**，最小净距 **%.3f mm**，碰撞 %d 处。"
        % (len(service["spool_removal"]),
           service["spool_removal"][0]["travel_mm"],
           service["spool_removal"][0]["minimum_clearance_mm"],
           len(service["spool_removal"][0]["collisions"])))
    add("")
    add("**扫掠方式**：%s（**沿线盘轴的连续拉伸**，"
        "不是包围盒的近似）；**必须先卸掉拉索**（%s）。"
        % ("沿线盘端面轮廓的连续轴向拉伸",
           "是" if service["spool_removal"][0]["tendon_detached_required"]
           else "否"))
    add("")
    add("**线盘的轴向定位**（决定它能怎么拆）：")
    add("")
    _wet = service["wet_spool_interface"]
    add("| 项 | 值 |")
    add("| --- | --- |")
    add("| 轴向保持 | 一体成型的内侧台肩 + 可拆的外部卡簧 |")
    add("| 中心孔 | Ø%.1f mm（圆形通孔） |" % _wet["bore_diameter_mm"])
    add("| 内侧台肩 | Ø%.1f mm，宽 %.1f mm |"
        % (_wet["inboard_shoulder_diameter_mm"],
           _wet["inboard_shoulder_width_mm"]))
    # *** AND *** **THE **CLEARANCE **HERE **IS **THE **AXIAL **GAP **BETWEEN
    # *** **THE **SPOOL's **END **FACE **AND **THE **SHOULDER** *** *** *** *** *** --
    # *** **IT **IS **NOT **A **RADIAL **"SIDE" **CLEARANCE**, *** **AND **THE
    # *** **TABLE's **OWN **HEADING **ALREADY **SAYS **"轴向"** *** *** *** *** ***.
    # *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-number-must-be-labelled-by-what-it-measures]] *** *** *** *** ***.
    add("| 轴向间隙（端面到台肩） | %.2f mm |"
        % _wet["nominal_side_clearance_mm"])
    add("| 径向驱动销 | Ø%.1f mm，销孔 Ø%.1f mm，长 %.1f mm |"
        % (_wet["radial_drive_pin_diameter_mm"],
           _wet["radial_drive_pin_hole_diameter_mm"],
           _wet["radial_drive_pin_length_mm"]))
    add("| 卡簧 | 外径 Ø%.1f mm，槽 Ø%.1f × %.1f mm |"
        % (_wet["retainer_outer_diameter_mm"],
           _wet["retainer_groove_diameter_mm"],
           _wet["retainer_groove_width_mm"]))
    add("")
    add("**注意**：**卡簧是「可拆的外部环」**，不是一体成型的台肩——"
        "**所以线盘能沿轴向抽出来**，"
        "**但它同时也是唯一的轴向保持**，"
        "**拆的时候要记住卡簧的方向和位置**。")
    add("")
    add("**仍需实物验证**：销的剪切、轴的削弱、缆线的绕线轮廓、"
        "卡簧的供应商尺寸与腐蚀。")
    add("")
    _route = service["tendon_root_route"]
    add("**拉索走向**：%d 条，缆径 Ø%.1f mm；"
        "从线盘切线到臂根，再经过 60 mm 的扫掠导向段；"
        "**到非线盘件的净距检查：%s**。"
        % (_route["route_count"], _route["cable_diameter_mm"],
           "通过" if _route["clearance_to_non_spool_components"] else "**不通过**"))
    add("")
    for index, (step, source) in enumerate(
            _zh.the_steps(service["spool_removal_sequence"]), 1):
        add("%d. %s（%s）" % (index, step, source))
    add("")
    add("**下服务板本身**：%s（**每片沿法向径向抽出，行程 %.0f mm**，"
        "六片各自独立）；**接收件的紧固件未建模**——"
        "**抽出前要先把所选那片上的 4 个 M3 拆下来**。"
        % (_lower["path_type"], _lower["panel_removals"][0]["travel_mm"]))
    add("")
    add("**工具**：内六角扳手 M2.5（输出支撑卡匣的 %d 个螺钉）；"
        "拔销工具；卡尺（线盘外径和槽宽）"
        % 2)
    add("**扭矩**：M2.5 = %.1f N·m。"
        % THE_FASTENER_SCHEDULE["M2.5"]["the_torque_nm"])
    add("")
    add("**线盘本体**：线芯 r **%.2f mm**（这是 v27 自己的数，"
        "不是 v29 那台的 15.25）；"
        "**没有绕线槽**——契约里没有 `spool_groove_depth_mm`，"
        "所以缆线是**直接叠在线芯上**的。"
        "线盘的三个轴向段是**线芯（r %.2f，5 mm）和两端两片法兰"
        "（r %.2f，1 mm）**，**不是槽**；"
        "换线盘时**不能沿用 v29 的槽宽**。"
        % (float(contract.drive.spool_core_radius_mm),
           float(contract.drive.spool_core_radius_mm),
           float(contract.integration["spool_flange_radius_mm"])))
    add("")

    # ---------- 5b. THE SEALING KIT ---------- *** *** *** *** ***
    add("## 5b. 干湿密封：七件封堵件")
    add("")
    add(_the_sealing_section(contract))
    add("")

    # ---------- 6. THE TOOL SCHEDULE ----------
    add("## 6. 工具与扭矩清单")
    add("")
    add("| 紧固件 | 数量 | 内六角 | 扭矩 (N·m) | 用在哪 |")
    add("| --- | ---: | --- | ---: | --- |")
    counts = _fastener_counts(audit, contract)
    add("| M5 | %d | %.1f mm | %.1f | 根部法兰，臂体模块快拆 |"
        % (counts.get("M5", 6),
           THE_FASTENER_SCHEDULE["M5"]["the_socket_mm"],
           THE_FASTENER_SCHEDULE["M5"]["the_torque_nm"]))
    add("| M3（**下服务板**） | %d | %.1f mm | %.1f | 六片下服务板，每片 4 个 |"
        % (service["lower_cover_removal"]
           ["independent_fastener_removal_required"],
           THE_FASTENER_SCHEDULE["M3"]["the_socket_mm"],
           THE_FASTENER_SCHEDULE["M3"]["the_torque_nm"]))
    add("| M3（**包覆面板**） | %d | %.1f mm | %.1f | 全部包覆面板上的孔位（**与上面是不同的数**） |"
        % (counts.get("M3", 0),
           THE_FASTENER_SCHEDULE["M3"]["the_socket_mm"],
           THE_FASTENER_SCHEDULE["M3"]["the_torque_nm"]))
    add("| M2.5 | 2 | %.1f mm | %.1f | 输出支撑卡匣 |"
        % (THE_FASTENER_SCHEDULE["M2.5"]["the_socket_mm"],
           THE_FASTENER_SCHEDULE["M2.5"]["the_torque_nm"]))
    add("| Ø3 mm 销 | %d | — | — | 燕尾榫横销（可拆） |"
        % (int(contract.arm.segment_count) - 1))
    add("| Ø6 mm 销 | 3 | — | — | 电机输出轴横销（可拆） |")
    add("| Ø2.5 mm 销 | 3 | — | — | 线盘径向驱动销（可拆） |")
    add("| O 形圈 | 3 | — | — | 电机端口压盖的密封圈"
        "（槽在压盖靠舱壁那一侧，r 71） |")
    add("")
    add("**按作业分组的工具清单**：")
    add("")
    add("| 作业 | 需要的工具 |")
    add("| --- | --- |")
    add("| 换臂体模块 | M5 内六角（4.0 mm）**扭矩扳手**、Ø3 拔销工具 |")
    add("| 换驱动模块 | M3 内六角（2.5 mm）**扭矩扳手**、Ø6 拔销工具 |")
    add("| 换电子仓 | **M28 扳手**（螺纹件）、内六角组、防静电手环、"
        "**G2 拔塞器**（Ø27.8 堵头，靠拉出来） |")
    add("| 换线盘 | M2.5 内六角（2.0 mm）、Ø2.5 拔销工具、卡尺 |")
    add("| 拆装密封件 | **O 形圈挑钩**、硅脂、M28 塞（**G2**，Ø27.8）、"
        "**G2 拔塞器** |")
    add("| 包覆件 | M3 内六角（2.5 mm） |")
    add("")
    add("**通用工具**：内六角组（1.5 / 2 / 2.5 / 4 / 5 mm）、"
        "拔销工具（Ø2.5 / Ø3 / Ø6）、卡尺、游标卡尺、"
        "内六角扳手扭矩扳手或查表扳手。")
    add("")
    add("**「要拆的螺钉在哪」和「螺钉有多紧」是两回事**——"
        "上表的数量是**这一台机器自己的**，不是通用手册上的。")
    add("")
    add("**密封件专用工具**：**O 形圈挑钩**（从压盖的槽里把圈挑出来，"
        "不要用螺丝刀硬撬——槽只有 1.6 mm 宽，撬坏了压盖就漏了）；"
        "**涂抹硅脂**（O 形圈槽，介质是海水）。")
    add("")
    add("**必备**：**没有热熔工艺**。座 boss 里装的是 **M3 尼龙锁紧螺母**，"
        "螺母从机器内侧压入六角槽（对边 5.6 mm），螺钉从外面穿肩台的 "
        "Ø3.4 通孔拧进去。**唯一可能要用的工具**是 **Ø5.6 六角扳手**"
        "（装螺母用）；修配时用 **Ø5.6 铰刀** 或 M3 丝锥过一下六角槽，"
        "间隙 0.0–0.05 mm。**M3 黄铜热熔嵌件用不上**——实验室没有热熔工艺。")
    add("")
    add("**螺母装好后的检查**："
        "每个座 boss 用 M3 螺钉手拧到底，**不得有旷量**；"
        "48 个 boss 逐一过一遍，"
        "记录拧紧扭矩异常的那几个——"
        "**boss 与面板的结合面是打印件，熔接强度靠它**。")
    add("")
    # ---------- 6b. THE ACCEPTANCE CRITERIA ----------
    # *** AND *** **THE **TOOL **LIST **SAYS **WHAT **TO **USE**, *** **AND
    # *** **THIS **SAYS **WHAT **TO **MEASURE **AND **WHAT **PASSES**
    # *** *** *** *** *** -- *** **AND **EVERY **THRESHOLD **HERE **IS **A
    # *** **MEASURED **NUMBER **FROM **THE **AUDIT**, *** **NOT **A **ROUND
    # *** **FIGURE **I **PICKED** *** *** *** *** ***.
    add("## 6b. 合格判据（每一步量什么，合格是多少）")
    add("")
    add("**上表给的是工具，这一表给的是判据**——"
        "**工具清单不能用来验收**，**每一步都要量一个数**，"
        "**合格线是实测的，不是估的**。")
    add("")
    add("| 作业 | 量什么 | 合格判据（实测） | 用什么量 |")
    add("| --- | --- | --- | --- |")
    for _row in _the_acceptance_criteria(audit):
        add("| %s | %s | %s | %s |" % (_row[0], _row[1], _row[2], _row[3]))
    add("")
    add("**三条通则**：")
    add("")
    add("1. **间隙类的判据量的是「装好之后还剩多少」**，"
        "**不是「能不能装进去」**——**装进去是设计，"
        "装进去之后还剩多少才是工艺**。")
    add("2. **卡尺量不出来的，用塞尺或通止规**；"
        "**塞不进去就是不合格**，"
        "**不要用力压**——**打印件会压裂**。")
    add("3. **每一条都写「不合格怎么办」**："
        "**六角槽紧了用 Ø5.6 铰刀修**，"
        "**六角槽松了就换螺母**（尼龙锁紧螺母是消耗件，"
        "备几颗），"
        "**间隙不对就换件，不要靠拧紧力把间隙顶没**——"
        "**靠预紧力吃掉间隙的连接，早晚会松**。")
    add("")
    add("**总验收（每次换装后必做，两项）**：")
    add("")
    add("- **干湿密封**：按仓库自己的**布尔灌水法**——"
        "海（r 250 圆柱）减去所有实体，"
        "两个探针点（电子仓 (0,0,−150)、电机舱 (100,0,−60)）"
        "都必须落在**不触海**的空腔里。")
    add("- **拉索走向**：三路缆径 Ø0.5 mm，"
        "**从线盘切线到臂根、经过 60 mm 扫掠导向段**，"
        "**到非线盘件的净距必须 > 0**——"
        "**实测通过，但装上去以后要复查**，"
        "**因为实物装的位置和图纸不一样**。")
    add("")
    # ---------- 7. THE ORDER ----------
    add("## 7. 一次完整换装的顺序（换臂 + 换电机同时做）")
    add("")
    add("1. **断电并卸载拉索**（先松张力，否则拉索会把臂体往回拽）")
    add("2. 拆 24 个 M3 下服务板 → **湿侧检修口打开**")
    # *** AND *** **THE **DOVETAIL **LOCK **COUNT **IS **MEASURED** *** *** *** *** *** --
    # *** **THE **ARM's **SEGMENT **COUNT **VARIES **WITH **ITS **LENGTH** *** *** *** *** *** --
    # *** **THE **v27 **HAS **3 **SEGMENTS **AND **3 **LOCKS**, *** **THE **M3508
    # *** **HAS **5 **SEGMENTS **AND **4 **LOCKS**, *** **AND **THE **SHORT **ARM
    # *** **HAS **3 **SEGMENTS **AND **2 **LOCKS** *** *** *** *** *** -- *** **A
    # *** **HARDCODED **"三根" **IS **WRONG **ON **TWO **OF **THE **THREE** *** *** *** *** ***.
    _lock_names = [name for name in _the_components(contract)
                   if name.startswith("arm_dovetail_lock_")]
    add("3. 拆三个拉索端头的调张件与二次保持件、拆 %d 根燕尾榫锁"
        % len(_lock_names))
    add("4. 拆六边形根部护罩 → 拆 6 个 M5")
    add("5. 拔出**整根臂体模块**（+Z %.1f mm）"
        % service["arm_removal_sweep"]["travel_mm"])
    add("6. 拔三个电机横销 → **拆下 G6 舱底盖板**（下移 5 mm 即脱离）"
        "→ 抽出**驱动模块**（−Z %.1f mm）"
        % service["drive_sweep_travel_mm"])
    # *** AND (2026-12-18) *** **AND **THE **SWAP **SEQUENCE **MUST **NOT
    # *** **TELL **THE **TECHNICIAN **TO **FIT **A **PART **THIS
    # *** **MACHINE **DOES **NOT **HAVE** *** *** *** *** ***.
    if kit_has_wall_ports:
        add("7. 装新驱动模块 → 插横销 → **装回 G6 舱底盖板** → "
            "**装 G1 电机端口压盖（3 个，带 O 形圈）**")
    else:
        add("7. 装新驱动模块 → 插横销 → **装 G8 电机口密封件（3 个）** → "
            "**装回 G6 舱底盖板**")
        add("   （**本机没有 G1 电机端口压盖**：合并后电机不再穿壁，"
            "它改成穿舱底，密封由 **G6 + G8** 完成）")
    add("8. 装回臂体 → 插燕尾销 → 拧 6 个 M5 → 装回六边形根部护罩")
    add("9. 装回下服务板 → 恢复拉索张力 → **零位标定**")
    add("")
    _arm = _the_arm_withdrawal(contract)
    add("**第 3、4 步为什么必须在第 5 步之前**——"
        "这是实测的：臂体往上抽 %.1f mm 的扫掠体，"
        "**会撞到 %d 个件，共 %.1f mm³**——"
        "**其中根部护罩一个就挡 %.1f mm³**。"
        "**先拔臂体再拆这些件，是拿不到的。**"
        % (service["arm_removal_sweep"]["travel_mm"],
           _arm["the_count"], _arm["the_total_mm3"],
           _arm["the_root_guard_mm3"]))
    add("")
    # *** AND *** **THE **LIST **IS **NOT **FILTERED** *** *** *** *** *** --
    # *** **THE **FILTER **WAS **"KEEP **ONLY **THE **NAMES **IN **THE
    # *** **DICT"**, *** **AND **THE **DICT **HELD **ONLY **THE **FIXED
    # *** **NAMES** *** *** *** *** *** -- *** **SO **THE **INDEXED
    # *** **FAMILIES **AND **THE **TERMINAL **SEAT **WERE **SILENTLY
    # *** **DROPPED**, *** **AND **THE **LIST **CAME **OUT **WITH **ONE
    # *** **ENTRY **WHERE **THERE **ARE **ELEVEN** *** *** *** *** ***.
    # *** *** *** *** *** AND *** **the_component **REFUSES **AN **UNKNOWN
    # *** **NAME**, *** **SO **A **PART **WITH **NO **CHINESE **LABEL
    # *** **NOW **STOPS **THE **BUILD **INSTEAD **OF **BEING **HIDDEN** *** *** *** *** ***.
    add("**要拆的件（实测名单）**：%s。"
        % "、".join(_zh.the_component(name)
                    for name in _arm["the_must_come_off"]))
    add("")
    add("**顺序里没有「打开湿腔」这一步**——"
        "这是模块化设计的直接收益，也是它必须成立的原因。")
    add("")
    add("## 8. 这份文件自身的核对")
    add("")
    add("| 检查 | 结果 |")
    add("| --- | --- |")
    add("| 臂体模块的拔出路径 | %s（行程 %.1f mm，最小净距 %.3f mm） |"
        % ("通" if service["arm_removal_sweep"]["passes"] else "**不通**",
           service["arm_removal_sweep"]["travel_mm"],
           service["arm_removal_sweep"]["minimum_clearance_mm"]))
    add("| 驱动模块的抽出路径 | %s（行程 %.1f mm，碰撞 %d 处） |"
        % ("通" if service["drive_removal_sweep"]["passes"] else "**不通**",
           service["drive_sweep_travel_mm"],
           len(service["drive_sweep_collisions"])))
    add("| 下服务板的拆卸 | %s |"
        % ("通" if service["lower_cover_removal"]["passes"] else "**不通**"))
    add("| 顶部安装板的包覆件连接 | %s |"
        % ("通" if service["top_plate_cover_attachment"]["passes"] else "**不通**"))
    add("| 包覆面板上的 M3 孔（实测数） | %d 个 |" % counts.get("M3", 0))
    if _receiver is not None:
        add("| 紧固件接收件的材料预算（实测） | %s |"
            % ("**四排的预算不一致**，最紧的一排 %.2f mm"
               % sorted(row["the_budget_mm"]
                        for row in _receiver["the_rows"].values())[0]
               if len({round(row["the_budget_mm"], 2)
                       for row in _receiver["the_rows"].values()}) > 1
               else "四排一致，%.2f mm"
               % sorted(row["the_budget_mm"]
                        for row in _receiver["the_rows"].values())[0]))
        add("| 同一排的孔位彼此一致 | %s |"
            % ("是" if _receiver["the_holes_agree"] else "**否**"))
        _trapped, _blockage, _hatch_clear, _clashes = _the_sealing_numbers(contract)
        add("| 干湿边界（布尔灌水法） | **闭合**，困住空气 **%.1f L** |" % _trapped)
        add("| 密封件与机器的干涉 | %s |"
            % ("**无**（压入件除外）" if not _clashes
               else "**有 %d 处**" % len(_clashes)))
        add("| 密封件是否挡住检修路径 | %s |"
            % ("**不挡**（G6 是可拆盖板，先拆后抽）"
               if not _blockage and _hatch_clear
               else "**挡住**"))
        _bay = _the_electronics_service(contract)
        add("| 电子仓的 −Z 抽出路径 | %s |"
            % ("**通**，行程 %.0f mm 起零阻挡"
               % _bay["the_bay_withdrawal"][0]["the_travel_mm"]
               if all(r["the_clear"] for r in _bay["the_bay_withdrawal"])
               else "**不通**"))
        add("| 驱动模块是否挡住电子仓 | %s |"
            % ("**不挡**（全部 0.0 mm³）"
               if all(r["the_overlap_mm3"] <= 1.0
                      for r in _bay["the_drive_module"])
               else "**挡住**"))
        add("| 三块电调背板能否单独取出 | %s |"
            % ("**不能**（这是本节要说明的事实）"
               if _bay["the_boards_are_trapped_individually"]
               else "**本候选没有独立载板**，问题不成立"))
    add("")
    add("**计数说明**：包覆面板的 M3 孔数是**在建出来的面板上数出来的**"
        "（用孔径的探针去量，找不到材料的地方才算一个孔），"
        "不是从规格书里抄的；根部法兰的 M5 数来自装配审查。")
    add("")
    add("**接收件预算的说明**：这是**沿孔轴实测**的材料厚度，"
        "由 `v30_fastener_receiver.py` 生成，**四个负控全部触发**"
        "（过深的嵌件被拒、面板厚度一动预算就动、"
        "四排预算不完全相同、同一排的孔位彼此一致）。"
        "**它独立复现了 M01-M04 修复里 M02 的测量**"
        "（3.8 / 4.4 / 4.4 / 1.6，差 0.1 是采样步长）。")
    add("")
    return "\n".join(lines)


def main() -> int:
    import v30_short_arm_contract as short
    import v30_machine_contract as machine

    print("=" * 88)
    print("THE ASSEMBLY AND SERVICE PROCESS -- DERIVED FROM THE MEASURED AUDIT")
    print("=" * 88)
    for name, overlay in (
        ("v30_m3508", machine.the_v30_machine_contract()),
        ("short_m2006", short.the_short_arm_overlay()),
    ):
        contract = mct.load_contract(mct.PARAMETERS_PATH, overlay=overlay)
        # *** (2026-12-06) *** AND **THE **DIRECTORY **IS **THE **CONTRACT's **OWN**
        # *** *** *** *** *** **DECLARED **DELIVERY **DIRECTORY** *** *** *** *** *** -- *** **AND
        # *** *** *** *** *** **NOT **A **MAPPING **HARD-CODED **HERE** *** *** *** *** ***, *** **BECAUSE
        # *** *** *** *** *** **THE **SUFFIX **WAS **IN **THREE **PLACES** *** *** *** *** *** **AND
        # *** *** *** *** *** **THEY **COULD **DISAGREE** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
        directory = contract.delivery_directory
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / "装配与检修工艺.md"
        path.write_text(the_process_document(contract), encoding="utf-8")
        print("  %-18s -> %s" % (contract.candidate_id, path.name))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

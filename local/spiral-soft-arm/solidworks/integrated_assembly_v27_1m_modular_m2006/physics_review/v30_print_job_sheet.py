r"""*** (2026-12-07) *** **THE **PRINT **JOB **SHEET** *** -- *** AND **IT **IS **WHAT **THE
*** **PRINTER **IS **GIVEN** *** *** *** *** ***.

*** *** *** *** *** AND **WHY **THIS **FILE **EXISTS** *** *** *** *** *** -- *** **THE
*** **PREPRINT **REVIEW** (`preprint_review/V27打印前审查.md`) *** **IS **DATED
*** **2026-11-15** *** **AND **IT **CHECKS **THE **ARM **AGAINST **A **350 × 350 × 320 **MM
*** **BED** *** *** *** *** ***, *** **WHILE **THE **MACHINE **IS **A **BAMBU **X1C** *** **WITH
*** **A **256 × 256 × 256 **MM **BED** *** *** *** *** ***. *** **IT **ALSO **COVERS **ONLY
*** **THE **v27 **CANDIDATE** *** *** *** *** *** -- *** **NOT **THE **M3508** *** **AND **NOT
*** **THE **SHORT **ARM** *** *** *** *** ***. *** **A **PRINT **JOB **SHEET **THAT **IS
*** **WRITTEN **BY **HAND **WILL **GO **STALE** *** *** *** *** *** -- *** **THE **v27 **README
*** **ALREADY **DID** *** *** *** *** ***. *** **SO **THIS **FILE **IS **GENERATED **FROM **THE
*** **CONTRACT **AND **THE **EXPORTED **JSON** *** *** *** *** ***, *** **AND **IT **CARRIES
*** **THE **SAME **STAMP **AS **THE **REST **OF **THE **DELIVERY** *** *** *** *** ***. *** **SEE
*** [[the-artefacts-must-carry-the-designs-stamp]] *** *** *** *** ***.

*** *** *** *** *** AND **WHAT **IT **DELIBERATELY **DOES **NOT **SAY** *** *** *** *** *** --
*** **LAYER **HEIGHT, **WALL **COUNT, **INFILL, **BRIM, **SUPPORT** *** **AND **PRINT
*** **ORIENTATION** *** **ARE **SLICER **DECISIONS** *** *** *** *** ***, *** **AND **THE
*** **REVIEW **SAYS **SO**: *** "此 **项 **留待 **取得 **切片 **工具 **后 **完成**" *** *** *** *** ***.
*** **THIS **SHEET **GIVES **THE **TECHNICIAN **THE **FACTS **THE **SLICER **CANNOT **KNOW**
*** *** *** *** ***: *** **WHICH **FILE, **HOW **MANY **UNITS **IT **CARRIES, **ITS **ENVELOPE,
*** **WHERE **THE **DOVETAIL **AND **LOCK **PIN **GO, **AND **WHAT **MUST **BE **CHECKED
*** **BEFORE **THE **JOB **IS **RELEASED** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_print_job_sheet.py --candidate short
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402


#: THE **BAMBU **X1C's **BED**, *** **AND **THE **USABLE **AREA **INSIDE **IT** *** *** *** *** ***.
THE_BED_MM = (256.0, 256.0, 256.0)
THE_USABLE_BED_MM = (240.0, 240.0, 240.0)

#: THE **MATERIAL**, *** **AND **IT **IS **THE **ONE **THE **STRENGTH **NUMBER **USES** *** *** *** *** ***.
THE_MATERIAL = "TPU 95A"

#: THE **LAYER **HEIGHT **RECOMMENDATION** *** **AND **WHY** *** *** *** *** ***.
#: *** *** *** *** *** AND **THE **SEAM **STIFFNESS **MEMORY **SAYS **THE **SEAMS **ARE **182-2944×
#: *** **TOO **STIFF **FOR **THE **WORST **CASE** *** *** *** *** *** -- *** **SEE
#: [[v29-the-print-seams-are-182-2944x-too-stiff]] *** *** *** *** ***.
THE_LAYER_HEIGHT_MM = 0.2
THE_WALL_COUNT = 4

#: THE **SLEEVE **AND **THE **ROPE** *** *** *** *** ***.
THE_TENDON = "Ø0.5 mm UHMWPE"

#: THE **PRINT **ORIENTATION **RULE**, *** **AND **IT **IS **NOT **A **CHOICE** *** *** *** *** ***.
#: *** *** *** *** *** AND **EVERY **SEGMENT **IS **ALREADY **ORIENTED** *** **SO **THAT **ITS
#: *** **LOCAL **Z **IS **THE **PRINT **Z** *** *** *** *** *** -- *** **THE **EXPORT **SAYS
#: *** "each part translated so local zmin equals 0" *** *** *** *** ***. *** **SO **THE **SEGMENT
#: *** **GOES **ON **THE **BED **WITH **ITS **ROOT **FACE **DOWN** *** *** *** *** ***.
THE_ORIENTATION = ("每段的局部 Z 就是打印 Z（导出时已把 zmin 平移到 0），"
                    "所以**根部端面贴床**；"
                    "沿臂轴方向立起来打印，层纹方向垂直于弯曲方向")


def _the_overlay(name):
    if name in (None, "", "v27"):
        return {}
    if name == "v30_m3508":
        import v30_machine_contract as machine
        return machine.the_v30_machine_contract()
    if name == "short":
        import v30_short_arm_contract as short
        return short.the_short_arm_overlay()
    raise ValueError("unknown candidate: %s" % name)


def _the_contract(name):
    overlay = _the_overlay(name)
    if not overlay:
        return mct.load_contract()
    return mct.load_contract(mct.PARAMETERS_PATH, overlay=overlay)


def _the_slicer_files(directory: Path, contract):
    """THE **SLICER's **FILES**, *** **ON **THE **DISK**, *** **BY **THE
    **CANDIDATE's **OWN **ID** *** *** *** *** ***.

    *** AND **THE **JOB **SHEET **IS **WHAT **THE **USER **PRINTS **FROM**,
    *** **AND **THE **OLD **SHEET **LISTED **THE **SUPERSEDED **`v27` **STL's**
    *** **-- **WHICH **ARE **RECORDED **AS **VOID** *** *** *** *** ***.
    """
    tag = contract.candidate_id.replace("/", "_")
    return sorted(directory.glob("SpiRobs_%s_打印段*.3mf" % tag))


def _the_mesh_bounds(path: Path):
    """THE **BOUNDING **BOX **OF **A **3MF's **MESH**, *** **MEASURED **OUT
    **OF **THE **FILE** *** *** *** *** ***.

    *** AND **THE **FILE **IS **WHAT **THE **SLICER **WILL **READ**, *** **AND
    *** **A **SHEET **THAT **QUOTES **A **BOUNDING **BOX **FROM **AN **OLD
    *** **EXPORT **IS **QUOTING **A **NUMBER **ABOUT **A **FILE **THAT **IS
    *** **NO **LONGER **PRINTED** *** *** *** *** ***.
    """
    import zipfile
    import xml.etree.ElementTree as etree
    try:
        with zipfile.ZipFile(path) as archive:
            raw = None
            for name in archive.namelist():
                if name.endswith(".model"):
                    raw = archive.read(name)
                    break
        if raw is None:
            return None
        tree = etree.fromstring(raw)
        namespace = ""
        if tree.tag.startswith("{"):
            namespace = tree.tag[:tree.tag.index("}") + 1]
        xs, ys, zs = [], [], []
        for vertex in tree.findall(".//%svertex" % namespace):
            xs.append(float(vertex.get("x")))
            ys.append(float(vertex.get("y")))
            zs.append(float(vertex.get("z")))
        if not xs:
            return None
        return {"x": (min(xs), max(xs)), "y": (min(ys), max(ys)),
                "z": (min(zs), max(zs))}
    except Exception:
        return None


def _the_segment_rows(directory: Path):
    path = directory / "V27打印段导出.json"
    if not path.is_file():
        return []
    return json.loads(path.read_text(encoding="utf-8")).get("segments", [])


def _the_dovetails(directory: Path):
    path = directory / "V27打印段导出.json"
    if not path.is_file():
        return []
    return json.loads(path.read_text(encoding="utf-8")).get(
        "dovetail_interfaces", [])


def _the_pins(directory: Path):
    path = directory / "V27打印段导出.json"
    if not path.is_file():
        return []
    return json.loads(path.read_text(encoding="utf-8")).get("lock_pins", [])


def the_job_sheet(name: str) -> str:
    """THE **WHOLE **PRINT **JOB **SHEET**, *** **AS **A **MARKDOWN **STRING** *** *** *** *** ***.
    """
    contract = _the_contract(name)
    directory = contract.delivery_directory
    segments = _the_segment_rows(directory)
    dovetails = _the_dovetails(directory)
    pins = _the_pins(directory)

    arm = contract.arm
    lines = []
    add = lines.append

    add("# 打印作业单：%s" % contract.candidate_id)
    add("")
    add("> 本文件由 `v30_print_job_sheet.py` **从契约与导出 JSON 生成**。"
        "手写的作业单会过期——本项目的 v27 README 就写过期的数。")
    add("")
    add("## 这张单子解决什么")
    add("")
    add("旧的打印前审查（`preprint_review/V27打印前审查.md`，2026-11-15）"
        "有两个问题：**它按 350 × 350 × 320 mm 的床核的**，而实际机器是 "
        "Bambu X1C，床只有 **256 × 256 × 256 mm**；**它只覆盖 v27**，"
        "没有 M3508 和短臂。")
    add("")
    add("本单据给出**切片器不知道、而只有 CAD 知道**的事实："
        "哪个文件、装哪几个单元、包围盒多大、燕尾和锁销在哪、"
        "释放之前必须核什么。")
    add("")
    add("**本单据不给出**层高、壁数、填充、brim、支撑和摆放——"
        "那些是切片器的活，旧审查也明说了「此项留待取得切片工具后完成」。")
    add("")

    # ---------------- THE MACHINE ----------------
    add("## 机器与材料")
    add("")
    add("| 项目 | 值 |")
    add("| --- | ---: |")
    add("| 打印机 | Bambu X1C |")
    add("| 床 | %.0f × %.0f × %.0f mm |" % THE_BED_MM)
    add("| 可用区（扣掉边距与移动公差） | %.0f × %.0f × %.0f mm |"
        % THE_USABLE_BED_MM)
    add("| 臂体材料 | %s |" % THE_MATERIAL)
    add("| 建议层高 | %.1f mm |" % THE_LAYER_HEIGHT_MM)
    add("| 建议壁数 | %d |" % THE_WALL_COUNT)
    add("| 拉索 | %s |" % THE_TENDON)
    add("| 名义臂长 | %.3f mm |" % float(arm.nominal_length_mm))
    add("| 离散单元 | %d |" % int(arm.unit_count))
    add("| 根径 / 梢径 | %.1f / %.1f mm |"
        % (float(arm.root_diameter_mm), float(arm.tip_diameter_mm)))
    add("| 拉索路数 | %d |" % int(arm.tendon_count))
    add("")
    add("**层高为什么给建议值**：接缝的刚度按层高变化很大，"
        "本项目的记忆里有「接缝比最坏情况硬 182–2944 倍」这条；"
        "层高越大接缝越硬，臂就卷不动。**%s 用 %.1f mm / %d 壁**是保守起点，"
        "打印后必须实测回卷角。" % (THE_MATERIAL, THE_LAYER_HEIGHT_MM,
                                   THE_WALL_COUNT))
    add("")

    # ---------------- THE SEGMENTS ----------------
    add("## 打印段")
    add("")
    add("| 段 | 文件 | 单元 | 成品高度 mm | 贴床 XY mm | 床内 |")
    add("| --- | --- | --- | ---: | ---: | --- |")
    # *** AND **THE **ROW **IS **THE **SLICER's **FILE **THAT **IS **ON **THE
    # *** **DISK**, *** **AND **ITS **SIZE **IS **MEASURED **OUT **OF **THE
    # *** **MESH** *** *** *** *** ***.
    slicers = _the_slicer_files(directory, contract)
    for index, segment in enumerate(segments, start=1):
        bounds = segment["local_bounds_mm"]
        x = float(bounds["x"][1]) - float(bounds["x"][0])
        y = float(bounds["y"][1]) - float(bounds["y"][0])
        height = float(segment["finished_print_height_mm"])
        units = segment.get("unit_range_in_arm", ["?", "?"])
        the_file = segment["file"]
        if index <= len(slicers):
            the_file = slicers[index - 1].name
            measured = _the_mesh_bounds(slicers[index - 1])
            if measured is not None:
                x = measured["x"][1] - measured["x"][0]
                y = measured["y"][1] - measured["y"][0]
                height = measured["z"][1] - measured["z"][0]
        fits = (max(x, y) <= THE_USABLE_BED_MM[0]
                and height <= THE_USABLE_BED_MM[2])
        add("| %02d | `%s` | %s–%s | %.2f | %.2f × %.2f | %s |"
            % (index, the_file, units[0], units[1], height, x, y,
               "是" if fits else "**否**"))
    add("")
    add("**相邻两段共用一个分段单元**（上表的单元范围首尾相接处重叠），"
        "所以段间的接头是**一段臂体同时带两个燕尾**——"
        "装的时候先对榫、再穿锁销。")
    add("")
    add("**打印方向**：%s。" % THE_ORIENTATION)
    add("")

    # ---------------- THE JOINTS ----------------
    add("## 段间接头：燕尾与锁销")
    add("")
    add("| 名称 | 位置 z mm | 啮合量 mm | 单边间隙 mm | 锁销 Ø mm | 孔 Ø mm | 锁销长 mm | 销到拉索孔 mm |")
    add("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for dovetail in dovetails:
        pin = None
        for candidate in pins:
            if candidate.get("split_joint_unit") == dovetail.get(
                    "split_joint_unit"):
                pin = candidate
                break
        if pin is None:
            continue
        add("| %s | %.2f | %.1f | %.2f | %.1f | %.1f | %.2f | %.2f |"
            % (dovetail["name"], float(dovetail["boundary_z_mm"]),
               float(dovetail["engagement_mm"]),
               float(dovetail["clearance_per_side_mm"]),
               float(pin["diameter_mm"]), float(pin["hole_diameter_mm"]),
               float(pin["length_mm"]),
               float(pin["minimum_tendon_clearance_mm"])))
    add("")
    if dovetails:
        tightest_dovetail = min(float(d["minimum_tendon_clearance_mm"])
                                for d in dovetails)
        tightest_pin = min(float(p["minimum_tendon_clearance_mm"])
                           for p in pins)
        add("**最窄处**：燕尾榫体到拉索孔约 %.3f mm，"
            "锁销到拉索孔约 %.3f mm。这是**名义**净距，"
            "**不含**打印公差、收缩和拉索实际外径。"
            % (tightest_dovetail, tightest_pin))
        add("")

    # ---------------- THE RELEASE CHECKLIST ----------------
    add("## 释放打印前必须核的项")
    add("")
    add("下面每一条都是**还没有闭合**的，闭合方式是实测或选型，不是再算一遍。")
    add("")
    add("| # | 事项 | 现在的状态 | 闭合方式 |")
    add("| --- | --- | --- | --- |")
    rows = [
        ("面板紧固件的接收方式**待采购确认**",
         "接收件**已按实体的孔道余量算过**（`v30_fastener_receiver.py`，48 孔 / 4 行）："
         "M3 六角螺母（对边 5.5 / 厚 2.4）**装得下**，余量 1.5 mm；"
         "标准长热熔嵌件（Ø4.0 / 长 5.7）**装不下**，余量 −1.8 mm；"
         "短热熔嵌件（长 3.6）**装得下**，余量 0.3 mm",
         "按实际采购件定稿：买 M3 六角螺母或短嵌件，采购后核对对边与长度"),
        ("燕尾榫的层纹方向未定",
         "本单据给了根部贴床的起点，**层纹方向未定**",
         "先打第 03 单元的短样，对比弯曲刚度与回卷角"),
        ("TPU 收缩未实测",
         "0.30 mm 单边间隙是**名义**值",
         "打一根 Ø20 × 100 mm 的棒，实测 XY 与 Z 收缩率"),
        ("拉索孔会不会被切片器封死",
         "CAD 孔是通的",
         "切片后逐孔目视，必要时改用 Ø0.9 mm 孔"),
        ("接缝刚度未实测",
         "记忆里「接缝比最坏情况硬 182–2944 倍」",
         "打一根三单元短样，量实际回卷角"),
        ("回卷角未实测",
         "模型输出 1230.00°（TPU 95A 下另有结论）",
         "短样实测，与模型对照"),
        ("段间燕尾的装配手感未验证",
         "有梯度试样（0.20/0.30/0.40 mm）",
         "先打试样再打整臂"),
        ("**轴 **的 **动密封 **未 **冻结**",
         "舱体边界已闭合并有零件（`sealing_kit/`），但**轴颈的**油封**"
         "（套筒 + 唇形密封）**只 **为 **M2006 **做过**（`sealing_kit_v29/`）**，"
         "**M3508 **与 **短臂 **没有 **对应零件**",
         "按实际轴颈尺寸定稿唇封与套筒，出采购件号"),
        ("密封件与扭矩未冻结",
         "销的剪切、轴的削弱、卡簧尺寸待定",
         "按实际采购件冻结，出一版扭矩清单"),
    ]
    for number, (item, status, close) in enumerate(rows, start=1):
        add("| %d | %s | %s | %s |" % (number, item, status, close))
    add("")

    # ---------------- THE SEALING KIT ----------------
    add("## 密封套件")
    add("")
    kit_dir = directory / "sealing_kit"
    kit_steps = sorted(p.name for p in kit_dir.glob("*.step")) \
        if kit_dir.is_dir() else []
    add("`sealing_kit/` 里是**本机自己的**封堵件，**每个零件都由本候选的实体量出来**"
        "（`v30_sealing_kit_export.py`），不是从别的机器复制的。")
    add("")
    add("| 零件 | 文件 | 说明 |")
    add("| --- | --- | --- |")
    kit_notes = {
        "G1": "电机口压盖 ×3（穿线口）",
        "G2": "M28 电缆入口的堵头",
        "G3": "芯的烟囱帽（穿过接收座的内孔）",
        "G4": "内槽环（顶板边缘到舱壁内面）",
        "G5": "外槽壁（舱壁外面到包覆件内面）",
        "G6": "舱底（电机舱的开口底）",
        "G7": "舱顶（接收座下方的间隙）",
        # *** AND (2026-12-18) *** **AND **G8 **IS **THE **MOTOR **PORT's
        # *** **SEAL**, *** **ONE **PER **MOTOR** *** **-- **AND **WHERE
        # *** **THE **MOTOR **PASSES **THROUGH **DEPENDS **ON **THE
        # *** **CANDIDATE** *** *** *** *** ***.
        "G8": "电机口密封件（每个电机一件）",
    }
    # *** AND (2026-12-18) *** **AND **THE **G8's **NOTE **MUST **SAY **WHERE
    # *** **THE **MOTOR **ACTUALLY **PASSES **THROUGH** *** **-- **AND **THAT
    # *** **IS **DIFFERENT **ON **THE **v30_m3508** (*** THE **MERGE **MOVED
    # *** **IT **TO **THE **FLOOR ***), *** **SO **A **FIXED **PHRASE **WOULD
    # *** **BE **WRONG **ON **ONE **OF **THEM** *** *** *** *** ***.
    _manifest = kit_dir / "the_manifest.json"
    if _manifest.is_file():
        _payload = json.loads(_manifest.read_text(encoding="utf-8"))
        _n_ports = len(_payload.get("the_geometry", {}).get("the_ports", []))
        _has_g1 = any(e.get("the_name", "").startswith("G1")
                      for e in _payload.get("the_parts", []))
        # *** AND (2026-12-19) *** **AND **THE **G8's **EXISTENCE **IS **A
        # *** **MEASUREMENT**, *** **NOT **A **GUESS** *** **-- **AND **THE
        # *** **MANIFEST **SAYS **WHETHER **THE **MOTOR **GOES **THROUGH
        # *** **THE **FLOOR** *** **-- **AND **IF **IT **DOES **NOT**, *** **THE
        # *** **KIT **HAS **NO **G8 **AT **ALL** *** **-- **AND **THE **PRINT
        # *** **JOB **SHEET **MUST **NOT **NAME **A **PART **THE **MACHINE
        # *** **DOES **NOT **HAVE** *** *** *** *** ***.
        _through_floor = bool(
            _payload.get("the_geometry", {}).get(
                "the_motor_goes_through_the_floor", False))
        if not _through_floor:
            kit_notes.pop("G8", None)
        elif _has_g1:
            kit_notes["G8"] = "电机口密封件（每个电机一件，装在舱底三个电机孔上）"
        else:
            kit_notes["G8"] = ("电机口密封件（每个电机一件，"
                               "**装在舱底三个电机孔上**——"
                               "本机电机穿舱底，不穿壁）")
    for tag in sorted(kit_notes):
        names = [f for f in kit_steps if f.split("_")[0] == tag]
        if not names:
            continue
        add("| %s | %s | %s |"
            % (tag, "、".join("`%s`" % n for n in names), kit_notes[tag]))
    add("")
    add("**这套件只封舱体边界，不封轴**。轴颈的动密封另算，见上面的释放清单。")
    add("")

    # ---------------- THE STAMP ----------------
    add("## 标识")
    add("")
    add("| 项目 | 值 |")
    add("| --- | --- |")
    add("| 候选 | %s |" % contract.candidate_id)
    add("| 名义臂长 | %.3f mm |" % float(arm.nominal_length_mm))
    add("| 单元数 | %d |" % int(arm.unit_count))
    add("| 打印段数 | %d |" % len(segments))
    add("| 材料 | %s |" % THE_MATERIAL)
    add("| 层高 / 壁数 | %.1f mm / %d |"
        % (THE_LAYER_HEIGHT_MM, THE_WALL_COUNT))
    add("| 交付目录 | `%s` |" % directory.name)
    add("")
    add("**这一张单子的数与几何用的是同一组数**："
        "臂长、单元数、段高、燕尾与锁销全部取自 `V27打印段导出.json`，"
        "材料与长度取自契约。")
    add("")

    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", default="v27",
                        choices=["v27", "v30_m3508", "short"])
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    names = ["v27", "v30_m3508", "short"] if args.all else [args.candidate]
    for name in names:
        contract = _the_contract(name)
        directory = contract.delivery_directory
        text = the_job_sheet(name)
        path = directory / "打印作业单.md"
        path.write_text(text, encoding="utf-8")
        print("  %s -> %s" % (contract.candidate_id, path.name))
    return 0


if __name__ == "__main__":
    sys.exit(main())

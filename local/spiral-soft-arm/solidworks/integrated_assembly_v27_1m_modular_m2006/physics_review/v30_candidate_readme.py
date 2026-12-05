r"""*** (2026-12-06) *** **THE **CANDIDATE's **README **GENERATOR** *** -- *** AND **IT
*** **DERIVES **EVERY **NUMBER **FROM **THE **CONTRACT** ***.

WHY **THIS **EXISTS**
---------------------
*** *** *** *** *** AND **THE v27's **OWN **README **WAS **WRITTEN **BY **HAND**, *** **AND
*** *** *** *** *** **THAT **IS **HOW **IT **WENT **STALE** *** *** *** *** *** -- *** **IT
*** *** *** *** *** **SAID "1 m 四段臂体"** *** **AND **"350 mm 平台"** *** **AND
*** *** *** *** *** **THE **v27's **FOUR **SEGMENTS **AND **THE **v27's **PRINTED **ARM
*** *** *** *** *** **DOES **NOT **FIT **THE **USER's **X1C** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-stamp-must-carry-the-same-numbers-the-geometry-uses]] *** *** *** *** ***.

*** *** *** *** *** AND **THE **USER's **REQUIREMENT** *** (*** 2026-12-05 ***) *** IS ***** : *** "需要可更换的
*** *** *** *** *** **机械臂体和电机模块化设计，M2006电机用于较短机械臂，M3508电机用于较长机械臂" *** *** *** *** *** -- *** **SO
*** *** *** *** *** **THERE **ARE **TWO **CANDIDATES** *** *** *** *** ***, *** **AND **BOTH **NEED **A **README**
*** *** *** *** *** **THAT **IS **TRUE **OF **THEM** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-v30-short-arm-is-a-second-paper-instance]] *** *** *** *** ***.

WHAT **IT **WRITES**
-------------------
*** *** *** *** *** AND **IT **WRITES **A **README **INTO **THE **BUILD's **OWN **OUTPUT
*** *** *** *** *** **DIRECTORY** *** *** *** *** *** -- *** **NOT **INTO **THE **SOURCE
*** *** *** *** *** **TREE** *** *** *** *** ***, *** **BECAUSE **THE **SOURCE **TREE **IS
*** *** *** *** *** **THE v27's** *** *** *** *** *** **AND **THE v27's **README **IS
*** *** *** *** *** **THE v27's** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-v27-is-a-different-candidate]] *** *** *** *** ***.

Run:  python.exe -X utf8 v30_candidate_readme.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import v30_x1c_segmentation as seg  # noqa: E402


def the_motor_code(motor_model: str) -> str:
    """THE **MOTOR's **SHORT **CODE** *** *** *** *** *** -- *** **READ **OFF **THE **NAME** *** *** *** *** ***,
    *** **NOT **TYPED **IN** *** *** *** *** ***.
    """
    return next(
        token for token in str(motor_model).split()
        if token.startswith("M") and token[1:].isdigit()
    )


def _cover_result(contract):
    """THE **COVER's **OWN **BUILD** *** *** *** *** *** -- *** **MEASURED, NOT
    *** *** *** *** *** **QUOTED** *** *** *** *** ***.
    """
    import root_cover
    return root_cover.build_root_cover(contract)


def _cover_envelope(contract):
    """THE **COVER's **ASSEMBLY **ENVELOPE** *** *** *** *** *** -- *** **AND **THIS **IS
    *** *** *** *** *** **NOT **A **PRINTED **PART** *** *** *** *** ***.
    """
    result = _cover_result(contract)
    return result.actual_panel_assembly_bounds_mm


def _panel_footprints(contract):
    """THE **PRINTED **PIECES' **FOOTPRINTS** *** *** *** *** *** -- *** **MEASURED **ON
    *** *** *** *** *** **THE **BUILT **SOLIDS** *** *** *** *** ***.
    """
    result = _cover_result(contract)
    upper = [result.panel_print_envelopes[name]
             for name in result.upper_panel_names]
    lower = [result.panel_print_envelopes[name]
             for name in result.lower_panel_names]
    def _summary(items):
        if not items:
            return "n/a"
        return "%.2f × %.2f mm（最大，共 %d 块）" % (
            max(e["the_tangential_mm"] for e in items),
            max(e["the_axial_mm"] for e in items),
            len(items))
    guard = result.root_guard_print_envelope
    return (_summary(upper), _summary(lower),
            "%.2f × %.2f × %.2f mm" % guard["the_assembly_bbox_mm"])


def _the_cover_fit_verdict(contract) -> str:
    """THE **COVER's **BED **VERDICT** *** *** *** *** *** -- *** **AND **IT **CARRIES
    *** *** *** *** *** **ITS **OWN **VERDICT** *** *** *** *** ***.
    """
    result = _cover_result(contract)
    bad = [name for name in result.panel_names
           if not result.panel_print_envelopes[name]["the_fits"]]
    if not result.root_guard_print_envelope["the_fits"]:
        bad.append(result.root_guard_name)
    if bad:
        return "> **⚠ 装不下的件：%s**" % ", ".join(bad)
    return ("> **全部 %d 块面板与根部短护圈逐件都装得下 %s 的床**"
            "（可用床面 %s mm，扣除边缘余量）。"
            % (len(result.panel_names), seg.THE_PRINTER_NAME,
               " × ".join("%.0f" % v for v in result.usable_bed_mm)))


def the_readme(contract) -> str:
    """THE **README's **TEXT** *** *** *** *** *** -- *** **EVERY **NUMBER **FROM **THE
    *** *** *** *** *** **CONTRACT** *** *** *** *** ***.
    """
    arm = contract.arm
    drive = contract.drive
    motor = the_motor_code(drive.motor_model)
    length = float(arm.nominal_length_mm)
    units = int(arm.unit_count)
    segments = int(arm.segment_count)
    bed = seg.THE_PRINTER_BED_MM
    cover = contract.integration["root_cover"]
    cover_r = float(cover["outer_circumradius_mm"])
    cover_z = cover["panel_z_bounds_mm"]
    cover_height = float(cover_z[1]) - float(cover_z[0])
    lines: list[str] = []
    add = lines.append
    add("# %s：%s 臂体与 %s 模块化总装候选" % (
        contract.candidate_id,
        ("%d mm" % round(length)),
        motor))
    add("")
    add("> 本文件由 `v30_candidate_readme.py` **从契约生成**，**每一个数都是契约里的数**。"
        "手写的 README 会过期——v27 那份就写着「1 m 四段」和「350 mm 平台」，"
        "而 X1C 的床只有 256 mm。")
    add("")
    add("## 打印机")
    add("")
    add("| 项目 | 值 |")
    add("| --- | ---: |")
    add("| 打印机 | %s |" % seg.THE_PRINTER_NAME)
    add("| 床 | %.0f × %.0f × %.0f mm |" % bed)
    add("| 臂体打印分段 | %d 段 |" % segments)
    add("| 燕尾啮合量 | %.1f mm（**末段不计**） |"
        % float(arm.dovetail.engagement_mm))
    add("")
    add("## 臂体")
    add("")
    add("| 项目 | 值 |")
    add("| --- | ---: |")
    add("| 名义长度 | %.3f mm |" % length)
    add("| 离散单元 | %d |" % units)
    add("| 根径 / 梢径 | %.1f / %.1f mm |"
        % (float(arm.root_diameter_mm), float(arm.tip_diameter_mm)))
    add("| 拉索 | %d 路 |" % int(arm.tendon_count))
    add("| 打印分段 | %d 段 |" % segments)
    add("")
    add("### 这条臂为什么是 %d 单元 / %.1f mm" % (units, length))
    add("")
    add("**因为它不是把长臂切短得来的。** 对数螺旋由单元数、长度、根/梢宽度和关节角"
        "共同定死，所以切短会留下一根关节角不对、梢部直径仍不对的螺旋。"
        "短臂必须按同一条律重解（仓库自己的 `derive_paper_spiral`），"
        "关节角取 v27 自己量出来的值，不是凑整的数。")
    add("")
    add("## 驱动")
    add("")
    add("| 项目 | 值 |")
    add("| --- | ---: |")
    add("| 电机 | %s |" % drive.motor_model)
    add("| 电机数量 | %d |" % int(drive.motor_count))
    add("| 电机总长 | %.1f mm |" % float(drive.motor_total_length_mm))
    add("| 输出轴径 | %.1f mm |" % float(drive.motor_output_shaft_diameter_mm))
    add("| 线盘有效半径 | %.2f mm |" % float(drive.spool_effective_radius_mm))
    add("| 电子件快照 | %s |"
        % contract.source_specs["electronics_snapshot_manifest"]["path"])
    add("")
    add("## 共享接口（**换臂不动电机，换电机不动臂**）")
    add("")
    add("| 项目 | 值 |")
    add("| --- | ---: |")
    add("| 顶板对角 | %.1f mm |"
        % float(contract.root_interface.top_plate_circumdiameter_mm))
    add("| 止口 | Ø%.1f × %.1f mm |"
        % (float(contract.root_interface.register_diameter_mm),
           float(contract.root_interface.register_height_mm)))
    add("| 定位销 | %d × Ø%.1f mm @ %s° |"
        % (int(contract.root_interface.dowel_count),
           float(contract.root_interface.dowel_diameter_mm),
           ", ".join("%.0f" % a
                     for a in contract.root_interface.dowel_angles_deg)))
    add("| 紧固件 | %d × %s @ PCD %.1f mm |"
        % (int(contract.root_interface.fastener_count),
           contract.root_interface.fastener_thread,
           float(contract.root_interface.fastener_pcd_mm)))
    add("")
    add("**这一组数里没有任何电机专属的量**，所以两个电机可以共用同一根臂体。")
    add("")
    add("## 包覆件")
    add("")
    add("**每一块要打印的面板单独量，而不是量装配包围盒。**")
    add("装配包围盒是十二块面板装好之后的整机外形，"
        "**从来不是一件要打印的零件**——拿它跟床比，"
        "会把一个能印的东西说成不能印。")
    add("")
    add("| 项目 | 值 |")
    add("| --- | ---: |")
    add("| 装配包围盒（不打印） | %.2f × %.2f × %.2f mm |"
        % _cover_envelope(contract))
    add("| 单块上板（切向 × 轴向） | %s |" % _panel_footprints(contract)[0])
    add("| 单块下板（切向 × 轴向） | %s |" % _panel_footprints(contract)[1])
    add("| 根部短护圈 | %s |" % _panel_footprints(contract)[2])
    add("")
    add(_the_cover_fit_verdict(contract))
    add("")
    add("包覆件只覆盖根部固定区，径向密封边界由舱壁决定，"
        "面板内表面仍在舱壁之外；**减半径不会改变密封边界**。")
    add("")
    add("## 状态")
    add("")
    add("当前状态是可追溯的几何、装配和初步计算候选，**不是打印或下水放行版本**。")
    add("所有数字都能在同目录的 JSON 里找到来源；`来源与SHA256.csv` 给出全部来源文件的哈希。")
    add("")
    return "\n".join(lines)


def main() -> int:
    import v30_short_arm_contract as short
    import v30_machine_contract as machine

    print("=" * 88)
    print("THE CANDIDATE READMEs -- DERIVED, NOT WRITTEN BY HAND")
    print("=" * 88)
    # *** *** *** *** *** AND *** **THE v27's **OWN **README **IS **NOT **GENERATED**
    # *** *** *** *** *** **HERE** *** *** *** *** *** -- *** **IT **IS **A **SOURCE
    # *** *** *** *** *** **FILE **WITH **ITS **OWN **VERIFICATION**, *** **AND **IT **WAS
    # *** *** *** *** *** **OVERWRITTEN **ONCE** *** *** *** *** *** (*** 279 LINES -> 62 ***)
    # *** *** *** *** *** **BEFORE **THIS **WAS **NOTICED** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-v27-is-a-different-candidate]] *** *** *** *** ***.
    written = []
    for name, overlay in (
        ("v30_m3508", machine.the_v30_machine_contract()),
        ("short_m2006", short.the_short_arm_overlay()),
    ):
        contract = mct.load_contract(mct.PARAMETERS_PATH, overlay=overlay)
        directory = contract.output_directory
        if name != "v27":
            directory = directory.parent / (directory.name + {
                "v30_m3508": "_v30_m3508",
                "short_m2006": "_short",
            }[name])
        path = directory / "README.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(the_readme(contract), encoding="utf-8")
        print("  %-18s -> %s" % (contract.candidate_id, path.name))
        written.append(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

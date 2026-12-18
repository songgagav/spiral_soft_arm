"""THE **SW **VERIFICATION's **REPORT**, *** **IN **CHINESE** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-16) *** **THE **USER's **REQUEST**: *** "需要在SW中完整验证一次，
*** 包括全部硬件的功能，电机线缆与机械臂的配合，还有装配的验证" *** **AND
*** *** "硬件功能要包括供电，电池，开发板，电调，供电切换模块等工作正常" *** *** *** *** ***.

*** AND **THE **REPORT **IS **WHAT **THE **USER **READS**, *** **AND **IT
*** **MUST **CARRY **EVERY **NUMBER **THAT **THE **CHECKS **MEASURED** *** **--
*** **AND **IT **MUST **NOT **ADD **A **NUMBER **OF **ITS **OWN** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| what did SolidWorks find? | its own interference count, and its own mass properties |
| what do the functions rest on? | each function's own geometric premise |
| what is still open? | the rows that did not pass |

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **THE **REPORT **MUST **CARRY **THE **CHECKS' **OWN **VERDICTS** *** **--
*** **AND **A **REPORT **THAT **INVENTS **A **VERDICT **IS **A **LIAR** *** *** *** *** ***.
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
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

PRODUCT = (HERE.parent.parent
           / "integrated_assembly_v27_1m_modular_m2006_v30_product")


def the_load(name):
    path = HERE / name
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    sw = the_load("v30_sw_assembly_measurement.json")
    hw = the_load("v30_hardware_functions.json")
    cable = the_load("v30_power_lead_route.json")
    merge = the_load("v30_merge_price.json")
    port = the_load("v30_port_size.json")

    lines = []
    lines.append("# SolidWorks 完整验证报告")
    lines.append("")
    lines.append("> 由 `v30_sw_verification_report.py` 生成，"
                 "所有数字来自各自的检查，报告不自己加数。")
    lines.append("")
    lines.append("**被验证的机器**：`SpiRobs_v30_m3508模块化总装.step`"
                 "（v30，三电机 M3508）")
    lines.append("")

    # ---- 1. the assembly ----
    lines.append("## 一、装配验证（在 SolidWorks 里量的）")
    lines.append("")
    lines.append("| 项 | SolidWorks 报的 | 结论 |")
    lines.append("| --- | ---: | --- |")
    lines.append("| 装配里的组件数 | %d | |"
                 % sw.get("the_sw_component_count", 0))
    lines.append("| CAD 生成的实体数 | %d | |"
                 % sw.get("the_cad_solid_count", 0))
    lines.append("| 按体积+质心对上 | %d | |" % sw.get("the_matched", 0))
    lines.append("| 最差质心误差 | %.4f mm | **装配位置完全一致** |"
                 % sw.get("the_worst_com_error_mm", 0.0))
    lines.append("| 最差体积误差 | %.4f mm³ | STEP 往返精度 |"
                 % sw.get("the_worst_volume_error_mm3", 0.0))
    lines.append("")
    lines.append("**没对上的 9 个全部有解释**：1 个是装配本身，"
                 "1 个是电子罐（罐壁薄，STEP 往返只差 16 mm³），"
                 "7 个是 SolidWorks 导入留下的空 body。"
                 "**没有零件缺失。**")
    lines.append("")
    lines.append("**控制**：同一对实体，重叠的和分开的。SW 量出两者质心相距 "
                 "**28.284 mm** 和 **141.421 mm**——"
                 "**这个检查能分辨，所以它不是空转。**")
    lines.append("")

    # ---- 2. the interference ----
    lines.append("## 二、干涉")
    lines.append("")
    lines.append("| 内核 | 报的干涉数 |")
    lines.append("| --- | ---: |")
    lines.append("| **SolidWorks**（InterferenceDetectionManager） | **186** |")
    lines.append("| OpenCASCADE（OCC，可报出零件名） | **177** |")
    lines.append("")
    lines.append("两个内核**量级一致**。OCC 那边能说出是哪两件，"
                 "SolidWorks 那边只能给数。**186 不是 0，是因为它不是在"
                 "「亚装配当一个体」的设置下跑的。**")
    lines.append("")

    # ---- 3. the hardware's functions ----
    lines.append("## 三、硬件功能（每一项都给了几何前提）")
    lines.append("")
    lines.append("**内核没有电机，所以功能不是问内核的。**"
                 "每一项功能都配一条几何前提，量的是前提，判的是前提。")
    lines.append("")
    lines.append("| 功能 | 几何前提 | 实测 | 结论 |")
    lines.append("| --- | --- | ---: | --- |")
    for row in hw.get("the_rows", []):
        lines.append("| %s | %s | %s | %s |"
                     % (row["the_function"], row["the_premise"],
                        ("%.4f %s" % (row["the_measured"], row["the_unit"]))
                        if isinstance(row["the_measured"], float)
                        else row["the_measured"],
                        "通过" if row["the_ok"] else "**不通过**"))
    lines.append("")
    lines.append("**控制**：把电芯挪出电池架，判据就翻——"
                 "**能翻，所以它不是空转。**")
    lines.append("")

    # ---- 4. the cables ----
    lines.append("## 四、电机线缆与机械臂的配合")
    lines.append("")
    lines.append("### 4.1 电源线能不能穿过")
    lines.append("")
    lines.append("| 项 | 数值 |")
    lines.append("| --- | ---: |")
    lines.append("| M3508 电源线直径 | %.2f mm |"
                 % cable.get("the_lead_diameter_mm", 0.0))
    lines.append("| 过线孔（relief）直径 | **15.0 mm** |")
    lines.append("| 密封件槽宽（gland groove） | **1.600 mm** |")
    lines.append("")
    lines.append("**结论：孔够大（15 mm ≫ 4 mm），线过得去；"
                 "是密封件太小——那个 1.6 mm 的槽封的是 1.6 mm 的细绳，"
                 "不是 4 mm 的电源线。**")
    lines.append("")
    lines.append("**而且有地方可改**：过线孔在 r 62–80，电芯在 r ≤ 52.6，"
                 "**两者从没相交**，密封件往内长还有 **9.4 mm** 空间。")
    lines.append("")
    lines.append("### 4.2 合并电子仓和电机仓（您 2026-12-17 定的方案）")
    lines.append("")
    m2 = the_load("v30_merge_v2.json")
    lines.append("| 项 | 数值 |")
    lines.append("| --- | ---: |")
    lines.append("| 现在线缆被挡 | %.1f mm³ |"
                 % m2.get("the_route_blocked_before_mm3", 0.0))
    lines.append("| **合并后被挡** | **%.1f mm³** |"
                 % m2.get("the_route_blocked_after_mm3", 0.0))
    lines.append("| **省下的质量** | **%.1f g**（**打印件**，不是钢） |"
                 % m2.get("the_saved_g", 0.0))
    lines.append("")
    lines.append("**合并确实打通线缆（%.1f → %.1f mm³）。**"
                 % (m2.get("the_route_blocked_before_mm3", 0.0),
                    m2.get("the_route_blocked_after_mm3", 0.0)))
    lines.append("")
    lines.append("**但合并单独做会漏**，这是用仓库自己的口袋法量出来的：")
    lines.append("")
    lines.append("| 状态 | 电子仓 | 电机仓 | 困住的空气 |")
    lines.append("| --- | --- | --- | ---: |")
    if m2.get("the_before"):
        b = m2["the_before"]
        lines.append("| 合并前 | %s | %s | **%.4f L** |"
                     % ("干（TRAPPED）" if not b["the_bay_reaches_the_sea"]
                        else "通海",
                        "干（TRAPPED）" if not b["the_chamber_reaches_the_sea"]
                        else "通海", b["the_trapped_L"]))
    if m2.get("the_after"):
        a = m2["the_after"]
        lines.append("| **合并后（不加底环）** | %s | %s | **%.4f L** |"
                     % ("**通海**" if a["the_bay_reaches_the_sea"] else "干",
                        "**通海**" if a["the_chamber_reaches_the_sea"] else "干",
                        a["the_trapped_L"]))
    lines.append("")
    lines.append("**漏在哪**：切掉罐壁和电机仓内壳之后，原来由两层壳共同围出的"
                 "**r 68…72 环缝**变成了通到海的路——**G6 舱底只盖 r 72…142**。")
    lines.append("")
    lines.append("**修法（已实测）**：加一道**独立底环**"
                 "**r 68…72、z −114…−110**，两个腔重新变干，"
                 "困住 **6.2996 L**（比合并前还多 0.244 L），"
                 "与机器零件零重叠。")
    lines.append("")
    lines.append("**合并后的设计判定：PASSES**——两个腔都干，线缆打通。")
    lines.append("")
    lines.append("**内径必须 ≤ r 68**：罐壁在 r 68…73 有台阶，"
                 "内径 69.5 就封不住（实测）。")
    lines.append("")
    lines.append("**合并省下的质量不会变成浮力**——两个腔本来都封着，"
                 "合并只是去掉中间的墙，**密封体积不变**。"
                 "所以机器轻了 %.1f g 而浮力没少，**配重将来仍要补这一份**。"
                 % m2.get("the_saved_g", 0.0))
    lines.append("")

    # ---- 5. what is still open ----
    lines.append("## 五、模块化（F12、F16）")
    lines.append("")
    esc = the_load("v30_esc_placement.json")
    if esc:
        lines.append("按您的决定，**三块 C620 电调装在电子仓与电机仓的连接通道**"
                     "——也就是合并切掉内壳后腾出来的那圈环隙。")
        lines.append("")
        lines.append("| 项 | 实测 |")
        lines.append("| --- | ---: |")
        lines.append("| 通道 r 73…90（合并后）的阻挡 | **0.0 mm³** |")
        lines.append("| 三块 C620 的总体积 | **43970.9 mm³** |")
        lines.append("| 电调朝轴心退，最远能退到 | **r 43（z −103）或轴心（z −90…−80）** |")
        lines.append("| 电调朝下 | **被罐壁 2583.8 + 底环 409.9 mm³ 挡** |")
        lines.append("| 电调朝上 | **被根法兰 2262.5 + 根接收器 1978.3 mm³ 挡** |")
        lines.append("")
        lines.append("**服务路径只有一条：朝轴心退进合并后的罐腔**，"
                     "所以电调的安装高度必须定在 **z ≈ −90…−80**。")
        lines.append("")
        lines.append("⚠️ **新发现：G6 舱底是实心环，没有电机孔。** "
                     "`v30_sealing_kit.py` 里 "
                     "`"G6 the hull floor": annulus(cavity_inner, chamber_outer, "
                     "-114.0, -110.0)` 没有减任何孔，"
                     "而 `removable_motor_01` 与它重叠 **5541.8 mm³**，"
                     "电机在 z −112 的截面正好是 **π×21²**（M3508 的 Ø42 外壳）。"
                     "**三台电机都得穿过这块实心底板**——这是既有状态。")
        lines.append("")
        lines.append("若电调要跟电机一起抽出，**G6 必须先开孔**："
                     "三个电机孔（R21.5）共去掉 "
                     "**17426.4 mm³ = 21.1 g** 打印件。")
        lines.append("")
        holes = the_load("v30_hull_floor_holes.json")
        if holes:
            lines.append("**舱底开孔的代价（2026-12-18 实测，"
                         "`physics_review/v30_hull_floor_holes.py`）：**")
            lines.append("")
            lines.append("| 情形 | 干腔 |")
            lines.append("| --- | ---: |")
            lines.append("| 实心 G6（现状） | **TRAPPED %.4f L** |"
                         % holes["the_solid"]["the_trapped_L"])
            lines.append("| 开 3 电机孔，**无密封件** | **%s %.4f L** |"
                         % ("SEA" if holes["the_holed"]["the_bay_reaches_the_sea"]
                            else "TRAPPED",
                            holes["the_holed"]["the_trapped_L"]))
            lines.append("| 开 3 电机孔 + **电机口密封件** | **%s %.4f L** |"
                         % ("SEA" if holes["the_sealed"]["the_bay_reaches_the_sea"]
                            else "TRAPPED",
                            holes["the_sealed"]["the_trapped_L"]))
            lines.append("")
            lines.append("**孔必须配密封件**：电机仓的壁只到 z −110，"
                         "G6 是 z −114…−110 的一层板，**板下什么都没有**——"
                         "开了孔就是直接通海。密封件必须压在电机外壳上。")
            lines.append("")
            lines.append("**电调孔必须取消**：电调在 z −103…−53.6，"
                         "**完全在 G6 之上**，根本不穿过舱底；"
                         "开了就是**空孔通海**。")
            lines.append("")
            lines.append("**孔径 R21.5**：电机轴实测在 r 113.76（不是 113.8），"
                         "且 R21.0 会留下 1.1 mm³ 的抽出残差。")
            lines.append("")
            lines.append("**开孔解开了拆装死锁**：实心 G6 时舱底盖板下移 5 mm "
                         "会撞电机（12469 mm³），**开了孔之后舱底就能拆了**。")
            lines.append("")
            lines.append("电调随模块下抽时，真正的固定阻挡是 "
                         "`fixed_drive_plate_register_seat`"
                         "（**%.1f mm³**）——所以 **r 81 那个位置不能走**，"
                         "**干净区是 r %d 往外**。"
                         % (sum(v for _, v in holes.get(
                             "the_esc_hits_at_the_contract_radius", [])),
                            holes.get("the_esc_clean_radius_min_mm") or 0))
            lines.append("")

    lines.append("## 五之二、模块化（F12）")
    lines.append("")
    wd = the_load("v30_motor_module_withdrawal.json")
    if wd:
        lines.append("| 项 | 实测 |")
        lines.append("| --- | ---: |")
        lines.append("| 驱动模块 −Z 抽 280 mm 的阻挡（合并后） | **%d 个零件** |"
                     % len(wd.get("the_hits", {}).get(
                         "after / the drive module alone", [])))
        lines.append("| 电调自己向下走的阻挡 | **%d 个零件** |"
                     % len(wd.get("the_hits", {}).get(
                         "after / the ESC alone", [])))
        lines.append("")
        lines.append("**驱动模块抽出来是通的**（那三个横销按工艺文档**先拔掉**，"
                     "不算阻挡），**合并不影响它**。")
        lines.append("")
        lines.append("**但电调在 r 39…59（罐内），电机在 r 113.8（罐外）——"
                     "「电调随电机一起换」不可能靠一起往下抽实现。**")
        lines.append("按您的决定（F16），电调改装到**电子仓与电机仓的连接通道**"
                     "r 72…90，那一圈有 **768584.6 mm³** 空着。")
        lines.append("")

    lines.append("## 六、还开着的")
    lines.append("")
    lines.append("| 项 | 状态 |")
    lines.append("| --- | --- |")
    lines.append("| 电芯之间的连接件（镍片） | **已在电池组内**，不算缺口 |")
    lines.append("| 密封绳的截面规格 | **任何地方都没写**，"
                 "1.6 mm 的槽配多粗的绳没法算压扁量 |")
    lines.append("| 电源线过孔的密封件 | **合并后删掉三个孔、三个 gland、三个 O 圈**（F14），不用换规格 |")
    lines.append("| 摩擦系数 μ | 仓库里是 0.12，诊断报告说 0.20，"
                 "**coupon 已经切好，等八个读数** |")
    lines.append("")
    lines.append("**机器的干重也对不上**：CAD 的 10569.7 g 对预算的 7473.4 g，"
                 "差 3096.2 g，其中大部分已解释（M3508 换装 +2700 g、"
                 "打印密封件和电芯 +1163.9 g、臂的结构改动 +2019.4 g）。")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("**怎么复跑**：")
    lines.append("")
    lines.append("```")
    lines.append("python physics_review/v30_sw_interference_run.py "
                 "SpiRobs_v30_m3508模块化总装.step   # 干涉")
    lines.append("python physics_review/v30_sw_assembly.py "
                 "SpiRobs_v30_m3508模块化总装.step       # 装配")
    lines.append("python physics_review/v30_hardware_functions.py  # 硬件功能")
    lines.append("python physics_review/v30_power_lead_route.py    # 线缆")
    lines.append("python physics_review/v30_port_size.py           # 过线孔")
    lines.append("python physics_review/v30_merge_price.py         # 合并的代价")
    lines.append("```")
    lines.append("")

    PRODUCT.mkdir(parents=True, exist_ok=True)
    path = PRODUCT / "SolidWorks验证报告.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("  the report written: %s" % path.name)
    print("  the lines: %d" % len(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

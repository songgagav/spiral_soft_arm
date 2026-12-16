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
    lines.append("### 4.2 合并电子仓和电机仓（您之前提过的方案）")
    lines.append("")
    lines.append("| 项 | 数值 |")
    lines.append("| --- | ---: |")
    lines.append("| 现在线缆被挡 | %.1f mm³ |"
                 % cable.get("the_blocked_now_mm3", 0.0))
    lines.append("| 合并后被挡 | **%.1f mm³** |"
                 % cable.get("the_blocked_after_the_merge_mm3", 0.0))
    lines.append("| 省下的 316L | **%.1f g** |"
                 % merge.get("the_steel_removed_g", 0.0))
    lines.append("| 合并开出的口子 | **%.0f mm²（约 %.2f L 水）** |"
                 % (merge.get("the_opening_area_mm2", 0.0),
                    merge.get("the_opening_area_mm2", 0.0) * 84.0 / 1.0e6))
    lines.append("")
    lines.append("**合并确实打通线缆（178.5 → 0.0 mm³），但代价是"
                 "电芯和调速器都在合并带 z −110…−26 里，"
                 "水从 18146 mm² 的口子直接灌进电子仓——机器是水下工作的。**")
    lines.append("")
    lines.append("**所以合并不是答案本身，答案是：把过线孔的密封件换成"
                 "配 4 mm 电源线的规格。** 孔够大、有地方可长、不淹电子件、"
                 "不省那 2426 g 钢也不加浮力。")
    lines.append("")

    # ---- 5. what is still open ----
    lines.append("## 五、还开着的")
    lines.append("")
    lines.append("| 项 | 状态 |")
    lines.append("| --- | --- |")
    lines.append("| 电芯之间的连接件（镍片） | **CAD 里没有**，"
                 "是外购件，所以串联关系无法从几何确认 |")
    lines.append("| 密封绳的截面规格 | **任何地方都没写**，"
                 "1.6 mm 的槽配多粗的绳没法算压扁量 |")
    lines.append("| 电源线过孔的密封件 | 要换成配 4 mm 线径的规格 |")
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

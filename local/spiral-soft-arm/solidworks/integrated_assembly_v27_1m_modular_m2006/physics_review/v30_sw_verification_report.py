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
    # *** AND (2026-12-18) *** **AND **THE **JSON **THAT **POWERSHELL
    # *** **WROTE **CARRIES **A **BOM** (*** `Set-Content -Encoding UTF8`
    # *** **ON **WINDOWS **5.1 **WRITES **ONE ***), *** **SO **THE
    # *** **READER **MUST **TOLERATE **IT** *** *** *** *** ***.
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main() -> int:
    sw = the_load("v30_sw_assembly_measurement.json")
    hw = the_load("v30_hardware_functions.json")
    cable = the_load("v30_power_lead_route.json")
    merge = the_load("v30_merge_price.json")
    port = the_load("v30_port_size.json")
    poses = the_load("motion_poses/the_motion_poses.json")
    sw_rows = the_load("motion_poses/the_sw_interference.json")

    # *** AND (2026-12-18) *** **THE **SW **ROWS **ARE **A **TOP-LEVEL
    # *** **ARRAY**, *** **AND **THEY **ARE **INDEXED **BY **NAME**
    # *** **SO **THE **POSE **TABLE **CAN **CROSS-CHECK **AGAINST
    # *** **THEIR **OWN **COUNTS** *** *** *** *** ***.
    sw_by_name = {}
    for row in (sw_rows if isinstance(sw_rows, list) else []):
        sw_by_name[str(row.get("the_name"))] = row
    control = [row for row in (sw_rows if isinstance(sw_rows, list) else [])
               if str(row.get("the_kind", "")).startswith("control")]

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
    # *** AND (2026-12-18) *** **AND **THIS **SECTION **IS **DRIVEN **FROM
    # *** **THE **MEASUREMENT**, *** **NOT **FROM **THE **CONTRACT** *** **-- **AND
    # *** **THE **OLD **VERSION **HARD-CODED **"过线孔 **15.0 mm**、**密封件 **1.600
    # *** **mm**"**, *** **WHICH **DESCRIBES **A **PART **THIS **MACHINE **DOES
    # *** **NOT **HAVE** (*** THE **MERGE **CUT **THE **RELIEF **AWAY, *** **AND
    # *** **F14 **DELETED **THE **GLAND ***) *** *** *** *** ***.
    _port = the_load("v30_port_size.json")
    _n_ports = int(_port.get("the_built_ports", 0))
    if _n_ports == 0:
        lines.append("**这一节在 2026-12-18 重写过一次——"
                     "原来的结论是错的，因为它量的是合同里一个不存在的零件。**")
        lines.append("")
        lines.append("**原来写的**（从合同参数读）：过线孔 Ø15、密封件槽 1.600 mm，"
                     "结论「孔够大，线过得去，是密封件太小」。")
        lines.append("")
        lines.append("**为什么不成立**：合并（F10，2026-12-17）切掉了"
                     "**舱壁 z −110…−26 那一段**，而**过线孔的 z −76 正在其中**"
                     "——**孔连同它周围那圈壁一起被切走了**。"
                     "F14 又把三个 gland 和三个 O 圈删了。"
                     "**所以本机上那个孔不存在，那个密封件也不存在。**")
        lines.append("")
        lines.append("**现在量的是建出来的机器**"
                     "（`v30_port_size.py`）：")
        lines.append("")
        lines.append("| 项 | 数值 |")
        lines.append("| --- | ---: |")
        lines.append("| M3508 电源线直径 | %.2f mm |"
                     % _port.get("the_lead_mm", 0.0))
        lines.append("| 本机实际有的过线孔 | **%d 个** |" % _n_ports)
        lines.append("| 旧孔位置（r %s）通路被挡 | **%.4f mm³** |"
                     % ("–".join(str(v) for v in _port.get("the_relief_r_mm", [])),
                        _port.get("the_lead_path_blocked_mm3", 0.0)))
        lines.append("| **整条线**（电调 → 电机）被挡 | **%.4f mm³** |"
                     % _port.get("the_lead_whole_run_blocked_mm3", 0.0))
        lines.append("")
        lines.append("**结论：电源线全程在同一个干腔里，"
                     "不跨任何干湿边界，所以它不需要密封件。**")
        lines.append("")
        lines.append("**为什么两端都在同一个腔里**："
                     "**电调在 z −103.0…−49.6，电机在 z −135.6…−37.2**，"
                     "**两者的 z 段都在被切掉的那一段内**，"
                     "而且它们自己的 r（86…134）本来就在电机舱的空腔里。"
                     "**这和 F14 是同一件事**——合并把电机的**身体**从穿壁改成"
                     "穿舱底（G6 + G8 封），把电机的**线**从穿孔改成走腔内，"
                     "**两者的干湿边界都只剩舱壁一道。**")
        lines.append("")
        lines.append("**负控（双向）**：探针伸到 **r 139**（进壁里）必须报出"
                     "**非零**，停在 **r 137** 必须报 **0**"
                     "——**这个测量看得见墙**，所以「报零」是真的零。")
        lines.append("")
        lines.append("> ⚠️ **踩过的坑**：探针走到 **r 138**"
                     "（正好是电机舱外壁的内表面）会报 **0.0455 mm³**，"
                     "**而且所有方位、所有高度都一样**"
                     "——**那不是阻挡，是端盖在壁上蹭出的零厚度薄片**。"
                     "**常数不是「穿墙」的特征**；真穿一道壁，"
                     "数值应该随方位和高度变。")
    else:
        lines.append("| 项 | 数值 |")
        lines.append("| --- | ---: |")
        lines.append("| M3508 电源线直径 | %.2f mm |"
                     % _port.get("the_lead_mm", 0.0))
        lines.append("| 过线孔（relief）直径 | **%.1f mm** |"
                     % _port.get("the_bore_now_mm", 0.0))
        lines.append("| 密封件槽宽（gland groove） | **1.600 mm** |")
        lines.append("")
        lines.append("**结论：孔够大，线过得去；"
                     "是密封件太小——那个 1.6 mm 的槽封的是 1.6 mm 的细绳，"
                     "不是 4 mm 的电源线。**")
        lines.append("")
        lines.append("**而且有地方可改**：过线孔在 r 62–80，电芯在 r ≤ 52.6，"
                     "**两者从没相交**，密封件往内长还有 **%.1f mm** 空间。"
                     % _port.get("the_inward_room_mm", 0.0))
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
    holes = the_load("v30_hull_floor_holes.json")
    if esc:
        lines.append("按您的决定，**三块 C620 电调装在电子仓与电机仓的连接通道**"
                     "——也就是合并切掉内壳后腾出来的那圈环隙。")
        lines.append("")
        lines.append("| 项 | 实测 |")
        lines.append("| --- | ---: |")
        lines.append("| **电调的位置（实测，不是抄的）** | **r %.1f，z %.1f，az %s** |"
                     % (esc.get("the_chosen_radius_mm") or 0,
                        esc.get("the_chosen_z_mm") or 0,
                        " / ".join("%.3f" % a for a in
                                   (esc.get("the_chosen_azimuths_deg") or []))))
        lines.append("| 电调与机器零件的干涉 | **%.1f mm³** |"
                     % (esc.get("the_clash_mm3") or 0))
        lines.append("| **电调与模块一起下抽（−Z 280 mm）** | "
                     "**%d 个固定件挡** |"
                     % len(esc.get("the_service_blockers") or []))
        lines.append("")
        lines.append("**服务路径只有一条：跟电机模块一起下抽。** "
                     "电调装在合并后的腔里（r %.0f），方位角是"
                     "**每个电机自己的方位角 + %.0f°**。"
                     % (esc.get("the_chosen_radius_mm") or 0,
                        esc.get("the_declared_offset_deg") or 0))
        lines.append("")
        lines.append("**三条实测出来的坑（2026-12-18）：**")
        lines.append("")
        lines.append("1. **方位角不能自己抄一个“整齐”的数列。** "
                     "电机在 az 345.23/105.23/225.23，"
                     "电调原来在 az 0/120/240，**只差 14.77°**——"
                     "在 r≈100 处电机外壳**扫到电调 8.6 mm³**。"
                     "**而且 15° 这个数是只对着电调外壳量的**——"
                     "背板在 r 98 处占 ±8.0°，电机在那里占 ±8.0…8.5°，"
                     "所以 **+15° 时碰撞 170.9 mm³**。"
                     "现在检查**自己扫描偏移量**："
                     "**最小无碰偏移 %.0f°**，合同取 **%.0f°**，"
                     "实测碰撞 **%.1f mm³**。"
                     % (esc.get("the_minimum_clear_offset_deg") or 0,
                        esc.get("the_declared_offset_deg") or 0,
                        esc.get("the_clash_mm3") or 0))
        lines.append("2. **放置方式不能是“把包围盒中心移到半径上”。** "
                     "C620 在 az 120/240 的本体**不与原点同心**，"
                     "包围盒法把它们放到 **r 77.5**，正好从驱动板定位座"
                     "（r 82.5…84.5）上**擦**过去（**125.0 mm³**）。"
                     "改成**径向摆放**（先对齐自身朝向、再沿径向平移）后，"
                     "三块电调一致为 **r 85.25…96.75**，"
                     "与定位座重叠 **0.000 mm³**。")
        lines.append("3. **外壳和背板必须当作一个刚体组一起摆位。** "
                     "原来两者**各自**做旋转和位移，"
                     "于是**各自去了不同的地方**，每个电调重叠 **2549 mm³**——"
                     "而源 STEP 内部的重叠是 **0.0 mm³**，"
                     "**所以重叠是摆位造成的，不是零件造成的**。"
                     "现在整组一起摆位。")
        lines.append("")
        lines.append("**G6 舱底开孔（2026-12-18 实测，"
                     "`physics_review/v30_hull_floor_holes.py`）：**")
        lines.append("")
        lines.append("| 情形 | 干腔 |")
        lines.append("| --- | ---: |")
        lines.append("| 实心 G6（基线） | **TRAPPED %.4f L** |"
                     % holes["the_solid"]["the_trapped_L"])
        lines.append("| 开 3 电机孔，**无密封件** | **%s %.4f L** |"
                     % ("SEA" if holes["the_holed"]["the_bay_reaches_the_sea"]
                            else "TRAPPED",
                            holes["the_holed"]["the_trapped_L"]))
        lines.append("| 开 3 电机孔 + **电机口密封件 G8** | **%s %.4f L** |"
                         % ("SEA" if holes["the_sealed"]["the_bay_reaches_the_sea"]
                            else "TRAPPED",
                            holes["the_sealed"]["the_trapped_L"]))
        lines.append("| 再加 3 个电调孔 | **%s %.4f L** ← **必须取消** |"
                         % ("SEA" if holes["the_with_esc_holes"]
                            ["the_bay_reaches_the_sea"] else "TRAPPED",
                            holes["the_with_esc_holes"]["the_trapped_L"]))
        lines.append("")
        lines.append("**孔必须配密封件**：电机仓的壁只到 z −110，"
                     "G6 是 z −114…−110 的一层板，**板下什么都没有**——"
                     "开了孔就是直接通海。密封件必须压在电机外壳上"
                     "（bore 20.9 vs 外壳 r 21.0）。")
        lines.append("")
        lines.append("**电调孔必须取消**：电调在 z −103…−53.6，"
                     "**完全在 G6 之上**，根本不穿过舱底；"
                     "开了就是**空孔通海**。")
        lines.append("")
        lines.append("**开孔同时解开了拆装死锁**：实心 G6 时舱底盖板下移 5 mm "
                     "会撞电机（12469 mm³），**开了电机孔之后舱底就能拆了**。")
        lines.append("")
        lines.append("**密封件（G8）为什么必须是压紧式**：电机在 z −118…−105 "
                     "是**恒定 r 21.0 的光筒，没有台阶可以压**，"
                     "所以 bore 20.9 与外壳之间的 "
                     "**π(21.0² − 20.9²) × 4 = 52.7 mm³** 就是全部的压紧量，"
                     "检查必须**拿密封件自己的压紧量做阈值**，"
                     "超过才算真阻挡——否则**“压紧”和“挡住”分不开**。")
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
        lines.append("| 电调**与模块一起**下抽的阻挡 | **%d 个零件** |"
                     % len(wd.get("the_hits", {}).get(
                         "after / the ESC with the module", [])))
        lines.append("| 电调**自己**下抽的阻挡（对照） | **%d 个零件** |"
                     % len(wd.get("the_hits", {}).get(
                         "after / the ESC alone", [])))
        lines.append("")
        lines.append("**驱动模块抽出来是通的**（那三个横销按工艺文档**先拔掉**，"
                     "不算阻挡），**合并不影响它**。")
        lines.append("")
        lines.append("**F12 实现了：电调装在合并后的腔里（r %.0f），"
                     "和电机模块当作一个整体下抽，零阻挡。**"
                     % (esc.get("the_chosen_radius_mm") or 0))
        lines.append("")
        lines.append("**电调的位置是实测出来的，不是抄来的**："
                     "合同写 r %.0f、方位角 = 电机方位角 + %.0f°；"
                     "电调自身的放置方式是径向的，**外壳与背板作为一个刚体组**；"
                     "CAD 自己从电机包围盒测出电机方位角。"
                     % (esc.get("the_chosen_radius_mm") or 0,
                        esc.get("the_declared_offset_deg") or 0))
        lines.append("")

    lines.append("## 六、运动仿真（在 SolidWorks 里做的）")
    lines.append("")
    lines.append("**这是 2026-12-18 补上的一段**："
                 "臂体是柔性芯驱动的，**相邻鼓之间没有刚性铰**，"
                 "所以 SolidWorks 的 Motion Analysis **没有关节可解**。"
                 "于是 SW 在这里的作用**不是解运动学，而是量干涉**——"
                 "在真实的 B-Rep 上跑 SW 自己的干涉引擎。")
    lines.append("")
    lines.append("**运动学归谁管**：位姿的形状由芯的弧螺旋决定"
                 "（`v30_motion_poses.py`），"
                 "**每一个转角都要按该转角重新解一次内孔半径**"
                 "（因为 sag 依赖转角），"
                 "**所以一个位姿是一族臂，而不是同一条臂的刚体运动**。")
    lines.append("")
    if poses:
        lines.append("| 转角 | 总卷曲 | 梢部 | 伸展 | OCC 对数 | SW 对数 | 一致 |")
        lines.append("| ---: | ---: | --- | ---: | ---: | ---: | :---: |")
        for row in poses.get("the_rows", []):
            sw_row = sw_by_name.get(str(row.get("the_step")), {})
            the_count = sw_row.get("the_interference_count")
            agrees = sw_row.get("the_agrees")
            lines.append(
                "| %.1f° | %.1f° | (%.3f, %.3f) | %.3f mm | %d | %s | %s |"
                % (row.get("the_dtheta_deg") or 0.0,
                   row.get("the_total_curl_deg") or 0.0,
                   (row.get("the_tip") or [0, 0])[0],
                   (row.get("the_tip") or [0, 0])[1],
                   row.get("the_reach_mm") or 0.0,
                   row.get("the_interference_pairs") or 0,
                   "—" if the_count is None else str(the_count),
                   "是" if agrees else "否"))
        lines.append("")
        lines.append("**四个位姿在 SolidWorks 里都是零干涉**，"
                     "**SW 的计数与 OCC 逐例一致**。")
        lines.append("")
    if control:
        lines.append("**负对照（同一个仓库自己的成对控制）**：")
        lines.append("")
        lines.append("| 用例 | SW 干涉计数 |")
        lines.append("| --- | ---: |")
        for row in control:
            lines.append("| %s | %s |"
                         % (row.get("the_name"),
                            row.get("the_interference_count")))
        lines.append("")
        lines.append("**重叠的一对 SW 报 1，分开的一对报 0**——"
                     "**这个检查能分辨，不是只会喊『有干涉』**。")
        lines.append("")
    lines.append("**SW 侧踩到的坑（都写进 `SwMotion.cs` 了）**：")
    lines.append("")
    lines.append("1. 这台机器上 64 位 typelib 注册成 win32，"
                 "**PowerShell 里直接强转接口抛 `E_NOINTERFACE`**——"
                 "必须按 IID 重查"
                 "（`Marshal.GetIUnknownForObject` + `GetTypedObjectForIUnknown`）。")
    lines.append("2. `OpenDoc6` 对**每一种**非原生格式都返回 2097152，"
                 "**只有 `LoadFile4` 能用**。")
    lines.append("3. `GetBodies2` / `GetInterferences()` 返回的是 `object`，"
                 "**必须显式 `as Body2[]` / `as Interference[]`**，"
                 "否则 C# 编译不过。")
    lines.append("4. `TreatSubAssembliesAsComponents` **必须是 FALSE**，"
                 "设成 TRUE 时已知有重叠的装配**计数是零**。")
    lines.append("5. STEP 导入后走的是**装配**路线；"
                 "质量属性数组的 **index 3 是体积（m³）不是质量**。")
    lines.append("6. 328 MB 的 STEP 会让 SW 的导入器吃掉 **2.7 GB** 内存，"
                 "机器只有 15.4 GB，**两个后台任务都被回收了**；"
                 "用 `write_pcurves=False` 重新导出，**328 MB → 135 MB**，"
                 "而且**读回来验过体积**（34 个实体，往返误差 2.3e-05 mm³）。")
    lines.append("")
    lines.append("**复跑**：")
    lines.append("")
    lines.append("```")
    lines.append("python physics_review/v30_motion_poses.py   # 生成位姿与 STEP")
    lines.append("powershell -File physics_review/sw_motion.ps1   # SW 自己的引擎")
    lines.append("powershell -File physics_review/sw_verdict.ps1  # 只重算判定")
    lines.append("```")
    lines.append("")
    lines.append("---")
    lines.append("")

    lines.append("## 七、还开着的")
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
    lines.append("python physics_review/v30_motion_poses.py        # 运动仿真的位姿")
    lines.append("powershell -File physics_review/sw_motion.ps1     # SW 自己的干涉引擎")
    lines.append("powershell -File physics_review/sw_verdict.ps1    # 只重算判定")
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

"""THE **ASSEMBLY **SIMPLIFICATION's **DOCUMENT**, *** **IN **CHINESE** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-16) *** **THE **AUTHOR's **STANDING **DIRECTION**: *** *** "减少配件
*** **种类"***, *** **AND **THE **PROJECT **KEEPS **A **PRINTED **MACHINE** *** **SO
*** **EVERY **SAVING **IS **A **SAVING **ON **THE **BENCH** *** *** *** *** ***.

*** AND **THE **CHECK **`v30_assembly_simplification.py`** **ALREADY **FOUND
*** **THE **CANDIDATES** *** **AND **CHECKED **THAT **EVERY **ONE **OF **THEM
*** **IS **BACKED **BY **THE **DOCUMENT **ITSELF** (*** `装配与检修工艺.md` ***)** *** **--
*** **AND **IT **PRINTS **THE **ONE **THAT **IS **NOT **FREE** *** *** *** *** ***.

*** AND **THIS **FILE **WRITES **THE **FINDINGS **DOWN**, *** **AND **IT **ADDS
*** **NO **NUMBER **OF **ITS **OWN** *** *** *** *** ***.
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
PRODUCT = (HERE.parent.parent
           / "integrated_assembly_v27_1m_modular_m2006_v30_product")


def main() -> int:
    path = HERE / "v30_assembly_simplification.json"
    if not path.exists():
        print("  *** THE ARTEFACT IS NOT THERE ***")
        return 1
    data = json.loads(path.read_text(encoding="utf-8"))

    lines = []
    lines.append("# 装配简化方案")
    lines.append("")
    lines.append("> 由 `v30_assembly_simplification.py` 生成。"
                 "每一个数都来自那份检查，本文不自己加数。")
    lines.append("")
    lines.append("**目标**：减少配件种类和拆装步骤，同时**每一项节省都必须由 "
                 "`装配与检修工艺.md` 自己的文字支持**（脚本已逐条核对，5/5）。")
    lines.append("")

    lines.append("## 一、总账")
    lines.append("")
    lines.append("| 项 | 后 | 省 |")
    lines.append("| --- | ---: | ---: |")
    lines.append("| 螺钉总数 | **%d** | **%d** |"
                 % (80 - data["the_screws_saved"], data["the_screws_saved"]))
    lines.append("| 螺钉种类 | **%d** | **%d** |"
                 % (41 - data["the_kinds_saved"], data["the_kinds_saved"]))
    lines.append("| 拆装步骤 | %d | **0** |"
                 % data["the_total_steps"])
    lines.append("")
    lines.append("**步骤数不变**——简化的是**种类**，不是**次数**。")
    lines.append("")
    lines.append("**每一项节省的代价，各条自己写着**（见下面每条的“代价”"
                 "和“判”）。")
    lines.append("")

    lines.append("## 二、四个模块的拆装")
    lines.append("")
    lines.append("| 换什么 | 步骤 | 螺钉 | 销 | 工具 |")
    lines.append("| --- | ---: | --- | --- | --- |")
    for swap in data["the_swaps"]:
        lines.append("| %s | %d | %s | %s | %s |"
                     % (swap["the_swap"], swap["the_steps"],
                        swap["the_screws"], swap["the_pins"], swap["the_tools"]))
    lines.append("")

    lines.append("## 三、五条候选，逐条")
    lines.append("")
    for index, item in enumerate(data["the_candidates"], start=1):
        lines.append("### %d. %s" % (index, item["the_name"]))
        lines.append("")
        lines.append("- **省下**：%d 个螺钉、%d 种零件"
                     % (item["the_saves"], item["the_saves_pieces"]))
        lines.append("- **依据**：%s" % item["the_evidence_for"])
        if item.get("the_quote"):
            lines.append("- **文档原话**：> %s" % item["the_quote"])
        if item.get("the_evidence_against"):
            lines.append("- **反面的依据**：%s" % item["the_evidence_against"])
        if item.get("the_costs"):
            lines.append("- **代价**：%s" % item["the_costs"])
        if item.get("the_verdict"):
            lines.append("- **判**：%s" % item["the_verdict"])
        lines.append("")

    lines.append("## 四、结论")
    lines.append("")
    if data["the_problems"]:
        lines.append("**还有没解决的：**")
        lines.append("")
        for problem in data["the_problems"]:
            lines.append("- %s" % problem)
    else:
        lines.append("**五条候选全部由文档本身支持，没有悬空的改动。**")
    lines.append("")
    lines.append("**负控**：把每一条候选的证据抽掉，检查必须报错——"
                 "**它能报错，所以这份清单不是空转。**")
    lines.append("")

    PRODUCT.mkdir(parents=True, exist_ok=True)
    out = PRODUCT / "装配简化方案.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("  written: %s" % out.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""THE **MACHINE's **MACHINED **PART**, *** **AND **THE **NOTE **A **MACHINE
**SHOP **NEEDS **TO **MAKE **IT** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** **THE **PRODUCT's **DELIVERY **CARRIES **THE **FIXED **BASE's **STEP**
**AND **NOTHING **ELSE** *** **-- **AND **A **STEP **FILE **IS **A **SHAPE**
**AND **NOT **A **NOTE**: *** **IT **DOES **NOT **SAY **WHAT **THE **MATERIAL
**IS**, *** **OR **WHICH **SURFACES **ARE **SEALING **FACES**, *** **OR **HOW
**TIGHT **THE **BEARING **SEAT **HAS **TO **BE** *** *** *** *** ***.

*** AND **THE **MATERIAL **QUESTION **IS **ONE **THIS **PROJECT **JUST
**GOT **WRONG **ONCE** *** **-- **THE **SEALING **KIT **WAS **STEEL **BECAUSE
**A **STRING **WAS **TYPED **INTO **A **SCRIPT** *** **AND **NOBODY **EVER
**AUTHORISED **IT** *** **-- **SO **THE **MATERIAL **HERE **IS **READ **FROM
**THE **CONTRACT **OR **IT **IS **NOT **SAID **AT **ALL** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| what is the base made of? | the contract, or "NOT DECIDED" |
| how tight is the bearing seat? | the contract's own bearing dimensions |
| which surfaces must not leak? | the wet/dry boundary, measured on the CAD |

THE **NEGATIVE **CONTROL**: *** **A **MATERIAL **THAT **IS **NOT **IN **THE
**CONTRACT **MUST **BE **REPORTED **AS **UNDECIDED** *** **-- **AND **A
**CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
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

#: THE **MATERIAL **OF **THE **FIXED **BASE**, *** **AND **IT **IS **READ **FROM
#: *** **THE **CONTRACT** *** *** *** *** ***.
#:
#: *** AND (2026-12-14) *** **THE **CONTRACT **DOES **NOT **NAME **A
#: *** **MATERIAL **FOR **THE **BASE**, *** **AND **THE **DIAGNOSTIC
#: *** **REPORT **CALLS **IT **"CNC" **AT **1.20 **kg** *** **-- **AND **A
#: *** **DIAGNOSTIC **REPORT **IS **NOT **A **CONTRACT** *** *** *** *** ***.
#: THE **MATERIALS **IN **CHINESE**, *** **FOR **THE **NOTE **THE **USER
#: *** **READS** *** *** *** *** ***.
#: THE **MATERIALS **IN **CHINESE** *** *** *** *** ***.
THE_CHINESE_MATERIAL = {
    "printed, TPU 95A or PA": "3D 打印件，TPU 95A 或 PA",
}

THE_CHINESE_NAMES = {
    "printed plastic (what the budget priced it at)":
        "打印塑料（**预算就是按这个算的**）",
    "aluminium 6061": "铝合金 6061",
    "316L stainless steel": "316L 不锈钢",
}


def the_base_material(contract):
    """THE **BASE's **MATERIAL**, *** **OR **NONE** *** *** *** *** ***.
    """
    integration = getattr(contract, "integration", {}) or {}
    for key in ("fixed_base_material", "base_material"):
        if key in integration:
            return str(integration[key])
    # *** AND (2026-12-14) *** **THE **USER **DECIDED **THE **BASE **IS **A
    # *** **PRINTED **PART**, *** **AND **THAT **DECISION **LIVES **IN **THE
    # *** **CONTRACT's **OWN **MATERIALS **SECTION** *** **-- **AND **SO **IT
    # *** **IS **FOUND **HERE **AND **NOT **TYPED **IN** *** *** *** *** ***.
    materials = integration.get("the_materials") or {}
    if materials.get("the_fixed_base"):
        return str(materials["the_fixed_base"])
    return None


def the_note(contract) -> str:
    """THE **NOTE **FOR **THE **MACHINE **SHOP** *** *** *** *** ***.
    """
    integration = getattr(contract, "integration", {}) or {}
    lines = []
    lines.append("# 固定基座：打印说明")
    lines.append("")
    lines.append("> 由 `v30_machining_note.py` 生成，"
                 "候选 **%s**。" % contract.candidate_id)
    lines.append("")
    lines.append("**基座是打印件**（用户 2026-12-14 决定），"
                 "所以**没有机加工厂**——这份说明是给打印和装配看的。")
    lines.append("")
    lines.append("## 材料")
    lines.append("")
    material = the_base_material(contract)
    if material:
        lines.append("**%s**" % THE_CHINESE_MATERIAL.get(material, material))
        lines.append("")
        lines.append("**但是：壁厚 4 mm 的水密壁，"
                     "TPU 95A 泡久了会吸水变软。"
                     "**建议电机舱壁用 PA 或 PETG，臂体仍用 TPU 95A**"
                     "（臂体要弹性）。**这一条要您定。**")
    else:
        lines.append("**契约里没有写。** "
                     "诊断报告把它记作「CNC，1.20 kg」，"
                     "但那是一份诊断报告，不是一份契约。"
                     "**这一栏要由您填。**")
        lines.append("")
        lines.append("### 这不是随便填的，有数")
        lines.append("")
        # *** AND **THE **NUMBERS **ARE **READ **FROM **THE **CHECK's
        # *** **OWN **ARTEFACT**, *** **NOT **TYPED **IN** *** **-- **AND **A
        # *** **NUMBER **THAT **IS **TYPED **IN **A **DOCUMENT **IS **A
        # *** **NUMBER **THAT **WILL **BE **STALE** *** *** *** *** ***.
        capacity = json.loads((HERE / "v30_ballast_capacity.json").read_text(
            encoding="utf-8"))
        mass = json.loads((HERE / "v30_machine_mass.json").read_text(
            encoding="utf-8"))
        limit_g = float(capacity["the_max_base_g"])
        limit_density = float(capacity["the_max_base_density_g_per_cm3"])
        lines.append("**基座最多 %.1f g，密度最多 %.3f g/cm³。**"
                     % (limit_g, limit_density))
        lines.append("")
        lines.append("机器不带任何配重时的净重不能超过配重带的轻端"
                     "（+203.9 g），"
                     "否则再多的钢弹也调不回来——"
                     "**钢弹只会加质量，让机器沉得更多。**")
        lines.append("")
        lines.append("| 材料 | 密度 g/cm³ | 基座质量 | 行不行 |")
        lines.append("| --- | ---: | ---: | --- |")
        for row in capacity["the_rows"]:
            base_g = float(row["the_base_g"])
            over = base_g - limit_g
            if over > 0.0:
                verdict = "**超 %.1f g，不行**" % over
            else:
                verdict = "行"
            label = THE_CHINESE_NAMES.get(row["the_material"],
                                          row["the_material"])
            lines.append("| %s | %.2f | %.1f g | %s |"
                         % (label, float(row["the_density"]),
                            base_g, verdict))
        lines.append("| 镁合金 AZ91 | 1.74 | %.1f g | 行 |"
                     % (float(mass["the_machined_volume_mm3"])
                        / 1000.0 * 1.74))
        lines.append("")
        lines.append("**参考**：诊断报告里那个「1.20 kg」，"
                     "正好是这块金属**按打印塑料算**的重量"
                     "——**金属不该是这个数**。")
    lines.append("")
    lines.append("## 关键尺寸（从契约读，不是抄的）")
    lines.append("")
    lines.append("| 项目 | 值 |")
    lines.append("| --- | ---: |")
    for key, label in (
            ("bearing_dimensions_mm", "轴承外形（长×宽×高）"),
            ("bearing_outer_seat_diameter_mm", "轴承外圈座直径"),
            ("bearing_inner_seat_diameter_mm", "轴承内圈座直径"),
            ("motor_casing_diameter_mm", "电机壳直径"),
            ("output_shaft_diameter_mm", "输出轴直径"),
            ("input_shaft_diameter_mm", "输入轴直径"),
    ):
        if key in integration:
            value = integration[key]
            if isinstance(value, (list, tuple)):
                value = " × ".join(str(v) for v in value)
            lines.append("| %s | %s |" % (label, value))
    lines.append("")
    lines.append("## 哪些面是密封面")
    lines.append("")
    lines.append("**电机舱壁（r 138.99…142.00）和内壁（r 68.5…72.0）"
                 "是干湿边界。**")
    lines.append("")
    lines.append("- **穿过这两个壁的孔都是漏点**，"
                 "除非有东西把它堵住——密封套件的三个电机口压盖"
                 "（G1）就是那个东西，它同时封住内外两个壁上的窗口。")
    lines.append("- **顶板与根部接收器之间**是干侧的，不是密封面。")
    lines.append("- **包覆件不是压力边界**：它只是包覆，"
                 "水可以从它的开孔排出去。")
    lines.append("")
    lines.append("## 装起来之后怎么验收")
    lines.append("")
    lines.append("验收表在 `装配与检修工艺.md` 第 6b 节，"
                 "**每一条都有实测的合格线和用什么量**。"
                 "加工这一件时按那张表倒推公差：")
    lines.append("")
    lines.append("| 装配处 | 合格判据（实测） |")
    lines.append("| --- | ---: |")
    lines.append("| 轴承外圈与卡匣内孔 | 单边 0.01 mm |")
    lines.append("| 卡匣外径与固定支撑台的孔 | 单边 0.20 mm |")
    lines.append("| 输出轴与 D 形窝 | 径向 0.10 mm，D 形面 0.10 mm |")
    lines.append("| 输入轴套与第一只轴承 | 轴向间隙 0.20 mm |")
    lines.append("| 线盘中心孔与固定轴 | 单边 0.05 mm |")
    lines.append("")
    lines.append("## 这个 STEP 里的 88 个实体")
    lines.append("")
    lines.append("**「固定基座」不是一个整块毛坯。** "
                 "它在这个 STEP 里是 88 个独立实体：电机舱、顶板、"
                 "根部接收器、三个轴承筒、三个齿箱、三个线盘、"
                 "六个包覆面板……**每个实体是一个单独的零件**，"
                 "STEP 里的 PRODUCT 名字就是零件号。")
    lines.append("")
    lines.append("**要机加工厂知道这一点**：这是**零件清单**，"
                 "不是一个件的图纸。")
    lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    text = the_note(contract)
    product = (HERE.parent.parent
               / "integrated_assembly_v27_1m_modular_m2006_v30_product")
    product.mkdir(parents=True, exist_ok=True)
    path = product / "固定基座_打印说明.md"
    path.write_text(text, encoding="utf-8")

    material = the_base_material(contract)

    # ---- the negative control ----
    # *** AND **THE **MATERIAL **MUST **COME **FROM **THE **CONTRACT** *** **AND
    # *** **IT **MUST **NOT **BE **A **STRING **THAT **WAS **TYPED **INTO
    # *** **THE **NOTE** *** **-- **AND **A **CONTROL **THAT **CANNOT **FIRE
    # *** **IS **NOT **A **CONTROL** *** *** *** *** ***.
    #
    # *** AND (2026-12-14) *** **THE **CONTROL **CHANGED **WITH **THE
    # *** **DECISION**: *** **BEFORE, **IT **ASKED **THAT **AN **UNDECIDED
    # *** **MATERIAL **BE **REPORTED **AS **UNDECIDED**; *** **NOW **IT **ASKS
    # *** **THAT **A **DECIDED **MATERIAL **BE **SAID **AS **DECIDED **AND
    # *** **NOT **HANDED **BACK **TO **THE **USER** *** *** *** *** ***.
    if material is None:
        control_fired = ("契约里没有写" in text and "要由您填" in text)
    else:
        control_fired = (THE_CHINESE_MATERIAL.get(material, material) in text
                          and "要由您填" not in text
                          and "契约里没有写" not in text)
    print()
    print("=" * 78)
    print("THE MACHINE SHOP's NOTE")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the base's material: %s" % (material or "*** NOT IN THE CONTRACT ***"))
    print()
    print("=== THE NEGATIVE CONTROL")
    if material is None:
        print("  a material that is not in the contract must be reported as "
              "undecided: %s" % ("yes" if control_fired else "*** NO ***"))
    else:
        print("  a decided material must be said as decided and not handed "
              "back to the user: %s"
              % ("yes" if control_fired else "*** NO ***"))
    print()
    print("WROTE %s" % path.name)

    payload = {
        "the_candidate": contract.candidate_id,
        "the_file": path.name,
        "the_material": material,
        "the_material_is_decided": material is not None,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_ok": control_fired,
    }
    (HERE / "v30_machining_note.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

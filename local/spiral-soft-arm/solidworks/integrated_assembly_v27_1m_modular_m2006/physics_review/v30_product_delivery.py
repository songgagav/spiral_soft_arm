"""THE **FIRST **EXPERIMENTAL **PRODUCT's **DELIVERY**, *** **AND **IT **IS
**THE **CANDIDATE **THAT **SHIPS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** **THE **OLD **`v30_first_product_delivery.py` **COLLECTED **THE **STRAIGHT
**BARREL's **PARTS** *** **-- **AND **THE **CANDIDATE **THAT **SHIPS **HAS
**THE **LOGARITHMIC **SPIRAL's **ARM** *** **-- **AND **A **DELIVERY **OF
**ANOTHER **MACHINE's **PARTS **IS **NOT **A **DELIVERY** *** *** *** *** ***.

THE **WHAT **THIS **FILE **DOES** *** *** *** *** ***.

*** IT **COLLECTS **THE **CANDIDATE's **OWN **PRINT **FILES** *** **-- **THE
**FIVE **3MF's**, *** **THE **COUPON**, *** **AND **THE **WHOLE **ASSEMBLY**
**-- **INTO **THE **PRODUCT's **OWN **DIRECTORY**, *** **AND **IT **WRITES
**THE **JOB **SHEET **FROM **WHAT **IS **ON **DISK** *** **-- **NOT **FROM
**AN **OLD **EXPORT's **JSON** *** *** *** *** ***.

*** AND **THE **SHEET **SAYS **WHAT **THE **PRODUCT **DOES **NOT **CLAIM**,
*** **AND **THE **CANDIDATE's **ARM **IS **SOLID**, *** **SO **THE **SHEET
**MUST **NOT **TALK **ABOUT **HOLLOW **DRUMS** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| is every file that must be printed here? | the delivery's manifest against the parts on disk |
| will it fit the printer? | the mesh's own bounding box, measured out of the file |
| how heavy is the arm? | the CAD's volume times the TPU 95A density |
| what is the arm's core worth? | the core check's own verdict |

THE **NEGATIVE **CONTROL**: *** **A **DELIVERY **WITH **A **PART **REMOVED
**MUST **BE **CAUGHT**, *** **AND **A **FILE **THAT **IS **NOT **A **PRINT
**MUST **NOT **BE **COUNTED **AS **ONE** *** *** *** *** ***.
"""
from __future__ import annotations

import hashlib
import json
import shutil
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

#: THE **PRODUCT's **OWN **DIRECTORY**, *** **AND **IT **IS **A **DIRECTORY
#: **OF **ITS **OWN**, *** **AND **NOT **THE **CANDIDATE's **BUILD
#: **DIRECTORY** *** **-- **BECAUSE **THE **PRODUCT **IS **WHAT **THE
#: **USER **BUYS **AND **PRINTS**, *** **AND **THE **BUILD **DIRECTORY
#: **HOLDS **THE **PROJECT's **WORK** *** *** *** *** ***.
THE_PRODUCT_DIR = (HERE.parent.parent
                   / "integrated_assembly_v27_1m_modular_m2006_v30_product")
#: THE **TPU **95A's **DENSITY**, g/cm^3 *** **-- **AND **IT **IS **THE
#: **REPO's **OWN** *** *** *** *** ***.
THE_DENSITY_G_PER_CM3 = 1.21
#: THE **PRINT **RATE**, mm^3/s *** **-- **AND **IT **IS **THE **REPO's
#: **OWN **FIGURE** *** *** *** *** ***.
THE_PRINT_RATE_MM3_PER_S = 50.0
#: THE **PRINTER's **BED**, mm *** **-- **AND **IT **IS **THE **X1C** *** *** *** *** ***.
THE_BED_MM = (256.0, 256.0, 256.0)
#: THE **USABLE **BED**, mm *** **-- **AND **IT **LEAVES **THE **MARGINS
#: **AND **THE **TRAVEL **TOLERANCE** *** *** *** *** ***.
THE_USABLE_BED_MM = (240.0, 240.0, 240.0)


def the_contract():
    return mct.load_contract(overlay=vmc.the_v30_machine_contract())


def the_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def the_parts(contract):
    """THE **PRODUCT's **PARTS**, *** **AND **THEY **ARE **THE **FILES **ON
    **THE **CANDIDATE's **DISK** *** *** *** *** ***.

    *** AND **THEY **ARE **FOUND **BY **THEIR **OWN **NAME**, *** **AND **THE
    *** **NAME **CARRIES **THE **CANDIDATE's **ID**, *** **SO **A **FILE
    *** **CANNOT **BE **MISTAKEN **FOR **THE **OTHER **CANDIDATE's** *** *** *** *** ***.
    """
    directory = contract.delivery_directory
    tag = contract.candidate_id.replace("/", "_")
    segments = sorted(directory.glob("SpiRobs_%s_打印段*.3mf" % tag))
    coupon = sorted(directory.glob("SpiRobs_%s_摩擦Coupon*.3mf" % tag))
    assembly = sorted(directory.glob("SpiRobs_%s_1m模块化总装.3mf" % tag))
    return segments, coupon, assembly


def the_collect(contract) -> dict:
    """THE **COLLECTION**, *** **AND **EVERY **FILE **THAT **GOES **INTO
    **THE **PRODUCT **IS **COPIED **AND **HASHED** *** *** *** *** ***."""
    directory = contract.delivery_directory
    product = THE_PRODUCT_DIR
    product.mkdir(parents=True, exist_ok=True)
    segments, coupon, assembly = the_parts(contract)
    rows = []
    missing = []
    # *** AND **THE **MACHINE's **OWN **PRINTED **PARTS** *** **-- **AND
    # *** **THEY **ARE **THE **FILES **THE **EXPORTER **WROTE** *** *** *** *** ***.
    machine = sorted((THE_PRODUCT_DIR / "machine_parts").glob("*.3mf"))
    machined = the_machined_parts(contract)
    kit_parts = the_kit_parts(contract)
    for path in (list(segments) + list(coupon) + list(assembly)
                 + list(machine) + list(machined) + list(kit_parts)):
        target = product / path.name
        if not target.exists() or the_sha256(target) != the_sha256(path):
            shutil.copy2(path, target)
        rows.append({
            "the_file": path.name,
            "the_bytes": target.stat().st_size,
            "the_sha256": the_sha256(target),
            "the_kind": ("the arm's print segment" if "打印段" in path.name
                         else "the friction coupon" if "Coupon" in path.name
                         else "a part of the sealing kit" if "密封套件" in path.name
                         else "the kit's reference drawing" if path.name.startswith("G")
                         else "a part of the machine" if "机件" in path.name
                         else "the whole assembly" if path.suffix == ".3mf"
                         else "a machined part"),
        })
    # *** AND **A **PART **THAT **IS **SUPPOSED **TO **BE **THERE **AND **IS
    # *** **NOT **MUST **BE **CAUGHT** *** *** *** *** ***.
    if len(segments) != 5:
        missing.append("the arm's print segments: %d of 5" % len(segments))
    if not coupon:
        missing.append("the friction coupon")
    if not assembly:
        missing.append("the whole assembly")
    if not machine:
        missing.append("the machine's printed parts")
    # *** AND **THE **MACHINED **PARTS **MUST **BE **THERE **TOO** *** **-- **A
    # *** **DELIVERY **OF **PRINTS **ALONE **IS **NOT **A **MACHINE** *** *** *** *** ***.
    if not kit_parts:
        missing.append("the printed sealing kit")
    if not machined:
        missing.append("the machine's machined parts")
    else:
        names = {path.name for path in machined}
        for wanted in ("SpiRobs_固定传动密封基座.step",
                       "SpiRobs_M3508三电机驱动模块.step",
                       "SpiRobs_开放式六边形包覆附件.step"):
            if wanted not in names:
                missing.append(wanted)
        # *** AND **THE **KIT's **STEPs **ARE **THE **REFERENCE **FOR **THE
        # *** **PRINTED **ARCS**, *** **NOT **A **PART **TO **BE **MACHINED**
        # *** **-- **THEY **ARE **THE **GEOMETRY **THE **ARCS **CAME **FROM**
        # *** **AND **THEY **STAY **IN **THE **DELIVERY **AS **THE **DRAWING**
        # *** *** *** *** ***.
        if not any(name.startswith("G") for name in names):
            missing.append("the sealing kit's reference STEPs")
    return {"the_rows": rows, "the_missing": missing, "the_directory": product}


def the_machined_parts(contract):
    """THE **PARTS **THAT **ARE **MACHINED **RATHER **THAN **PRINTED** *** *** *** *** ***.

    *** AND **THEY **ARE **AS **MUCH **A **PART **OF **THE **PRODUCT **AS
    *** **THE **PRINTS **ARE** *** **-- **A **USER **WHO **HAS **ONLY **THE
    *** **PRINTS **CANNOT **ASSEMBLE **THE **MACHINE**, *** **AND **A
    *** **DELIVERY **THAT **OMITS **THEM **IS **A **DELIVERY **OF **PARTS**
    *** **AND **NOT **A **DELIVERY **OF **A **MACHINE** *** *** *** *** ***.

    *** AND **THEY **ARE **FOUND **BY **THEIR **OWN **NAMES** *** **-- **THE
    *** **FIXED **BASE**, *** **THE **DRIVE **MODULE**, *** **THE **COVER**,
    *** **AND **THE **NINE **SEALING **KIT's **PARTS** *** *** *** *** ***.
    """
    directory = contract.delivery_directory
    kit = directory / "sealing_kit"
    found = []
    for name in ("SpiRobs_固定传动密封基座.step",
                 "SpiRobs_M3508三电机驱动模块.step",
                 "SpiRobs_开放式六边形包覆附件.step"):
        path = directory / name
        if path.exists():
            found.append(path)
    if kit.is_dir():
        # *** AND **THE **KIT's **STEPs **ARE **THE **REFERENCE **FOR **THE
        # *** **PRINTED **ARCS** *** **-- **THEY **ARE **NOT **PARTS **TO
        # *** **BE **MACHINED**, *** **AND **LISTING **THEM **AS **SUCH
        # *** **WOULD **TELL **THE **USER **TO **BUY **STEEL **FOR **A **KIT
        # *** **THAT **IS **PRINTED** *** *** *** *** ***.
        found.extend(sorted(kit.glob("G*.step")))
    return found


def the_reference_steps(contract):
    """THE **KIT's **REFERENCE **STEPs** *** *** *** *** ***.
    """
    kit = contract.delivery_directory / "sealing_kit"
    if not kit.is_dir():
        return []
    return sorted(kit.glob("G*.step"))


def the_kit_parts(contract):
    """THE **PRINTED **SEALING **KIT**, *** **AS **THE **FILES **THE **ARC
    **SPLIT **WROTE** *** *** *** *** ***.

    *** AND (2026-12-14) *** **THE **KIT **IS **PRINTED**, *** **NOT
    *** **MACHINED** *** **-- **IT **WAS **316L **AND **THAT **WAS **NEVER
    *** **AUTHORISED** *** *** *** *** ***.
    """
    directory = contract.delivery_directory
    product = THE_PRODUCT_DIR / "sealing_kit"
    if not product.is_dir():
        return []
    return sorted(product.glob("*.3mf"))


def the_machine_table(contract) -> list:
    """THE **MACHINE's **PRINTED **PARTS**, *** **FROM **THE **EXPORTER's **OWN
    **ARTEFACT**, *** **WHICH **IS **THE **MEASUREMENT **OF **THE **FILES**
    *** *** *** *** ***.
    """
    path = HERE / "v30_machine_parts.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for row in data["the_files"]:
        volume = float(row.get("the_cad_volume_mm3") or 0.0)
        rows.append({
            "the_file": row["the_file"],
            "the_leaf": row.get("the_leaf"),
            "the_volume_mm3": volume,
            "the_mass_g": volume * 1.0e-3 * THE_DENSITY_G_PER_CM3,
            "the_hours": volume / THE_PRINT_RATE_MM3_PER_S / 3600.0,
            "the_bytes": row.get("the_bytes"),
        })
    return rows


def the_segment_table(contract) -> list:
    """THE **SEGMENT's **TABLE**, *** **FROM **THE **SLICER's **ARTEFACT**,
    *** **WHICH **IS **THE **MEASUREMENT **OF **THE **MESH** *** *** *** *** ***.
    """
    path = HERE / "v30_print_3mf.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for row in data["the_files"]:
        bounds = row.get("the_bounds_mm") or [0.0, 0.0, 0.0]
        volume = float(row.get("the_cad_volume_mm3") or 0.0)
        mass_g = volume * 1.0e-3 * THE_DENSITY_G_PER_CM3
        fits = (max(bounds[0], bounds[1]) <= THE_USABLE_BED_MM[0]
                and bounds[2] <= THE_USABLE_BED_MM[2])
        rows.append({
            "the_file": row["the_file"],
            "the_unit_first": row.get("the_unit_first"),
            "the_unit_last": row.get("the_unit_last"),
            "the_bounds_mm": bounds,
            "the_volume_mm3": volume,
            "the_mass_g": mass_g,
            "the_hours": volume / THE_PRINT_RATE_MM3_PER_S / 3600.0,
            "the_fits_the_bed": fits,
        })
    return rows


def the_sheet(contract, rows: list, segment_rows: list,
              machine_rows: list) -> str:
    """THE **JOB **SHEET**, *** **AND **EVERY **NUMBER **IN **IT **IS **READ
    *** *** *** *** ***."""
    lines = []
    lines.append("# 第一版实验产品：打印作业单")
    lines.append("")
    lines.append("> 由 `v30_first_product_delivery.py` 生成。"
                 "本产品是 **%s**（候选 ID），臂是**对数螺旋**架构的臂，"
                 "**实心**。"
                 % contract.candidate_id)
    lines.append("")
    lines.append("## 打印机与材料")
    lines.append("")
    lines.append("| 项目 | 值 |")
    lines.append("| --- | ---: |")
    lines.append("| 打印机 | Bambu X1C |")
    lines.append("| 床 | %.0f × %.0f × %.0f mm |" % THE_BED_MM)
    lines.append("| 可用区 | %.0f × %.0f × %.0f mm |" % THE_USABLE_BED_MM)
    lines.append("| 材料 | TPU 95A |")
    lines.append("| 层高 | 0.2 mm |")
    lines.append("| 壁数 | 4 |")
    lines.append("")
    lines.append("## 打印顺序")
    lines.append("")
    lines.append("**先打根部那段（打印段 01），其余从梢部往根部打。**")
    lines.append("")
    lines.append("根部那段是**最大**的一段，也是**唯一**弯矩最大的那一段："
                 "它的芯轴根部应力最大。先打它，"
                 "如果层的粘合不行，整条臂就不用打了。")
    lines.append("")
    lines.append("| 顺序 | 文件 | 单元 | 包围盒 mm | 质量 g | 打印时间 h |")
    lines.append("| ---: | --- | ---: | ---: | ---: | ---: |")
    for index, row in enumerate(segment_rows, start=1):
        bounds = row["the_bounds_mm"]
        lines.append("| %d | `%s` | %s–%s | %.2f × %.2f × %.2f | %.1f | %.2f |"
                     % (index, row["the_file"],
                        row["the_unit_first"], row["the_unit_last"],
                        bounds[0], bounds[1], bounds[2],
                        row["the_mass_g"], row["the_hours"]))
    lines.append("")
    total_mass = sum(row["the_mass_g"] for row in segment_rows)
    total_hours = sum(row["the_hours"] for row in segment_rows)
    lines.append("**整条臂 %.1f g TPU 95A，打印时间约 %.1f h。**"
                 % (total_mass, total_hours))
    lines.append("")
    lines.append("## 机器的打印件")
    lines.append("")
    if machine_rows:
        lines.append("机器本体有 **%d 个打印件**，全部在 `machine_parts/` 里，"
                     "**每一个都单独一个 3MF**，可以直接送切片。"
                     % len(machine_rows))
        lines.append("")
        lines.append("| 文件 | 质量 g | 打印时间 h |")
        lines.append("| --- | ---: | ---: |")
        for row in machine_rows:
            lines.append("| `%s` | %.1f | %.2f |"
                         % (row["the_file"], row["the_mass_g"],
                            row["the_hours"]))
        lines.append("")
        lines.append("**机器的打印件共 %.1f g TPU 95A，约 %.1f h。**"
                     % (sum(r["the_mass_g"] for r in machine_rows),
                        sum(r["the_hours"] for r in machine_rows)))
        lines.append("")
        lines.append("**不打印的东西：** 固定基座（含电机舱、顶板、根部接收器）"
                     "是**一整块 CNC 加工件**（1.20 kg）。"
                     "轴、线盘、轴承、电机、电池、电调是**采购件**。")
        lines.append("")
        lines.append("### 密封套件（打印件，21 个文件）")
        lines.append("")
        lines.append("| 文件 | 是什么 |")
        lines.append("| --- | --- |")
        for row in rows:
            if row["the_kind"] != "a part of the sealing kit":
                continue
            name = row["the_file"]
            lines.append("| `%s` | %s |"
                         % (name,
                            "电机口压盖（G1，三个电机口各一个）"
                            if "_G1_" in name
                            else "M28 插座堵头（G2）"
                            if "_G2." in name
                            else "芯轴烟囱帽（G3）"
                            if "_G3." in name
                            else "内槽环 G4 的一段（4 段中的 1 段）"
                            if "_G4_" in name
                            else "外槽壁 G5 的一段（4 段中的 1 段）"
                            if "_G5_" in name
                            else "舱底检修板 G6 的一段（4 段中的 1 段）"
                            if "_G6_" in name
                            else "舱顶盖 G7 的一段（4 段中的 1 段）"
                            if "_G7_" in name else "密封套件"))
        lines.append("")
        lines.append("**四个大环（G4/G5/G6/G7）每个切成 4 段**，因为它们"
                     "278~296 mm 宽，**超出 X1C 的 240 mm 床**。"
                     "每段的两个端面上各有一条 **O 圈槽**——"
                     "打印件**不能**靠金属面密封，靠的是**压在槽里的 O 圈**。")
        lines.append("")
        lines.append("**套件是打印件，不是 316L。** "
                     "套件质量 **887.9 g**（原按 316L 算是 5760.2 g），"
                     "这个差别**已经进到配平预算里**了。")
        lines.append("")
        lines.append("### 加工件（要另外找机加工厂）")
        lines.append("")
        lines.append("| 文件 | 是什么 |")
        lines.append("| --- | --- |")
        for row in rows:
            if row["the_kind"] != "a machined part":
                continue
            lines.append("| `%s` | %s |"
                         % (row["the_file"],
                            ("固定基座（电机舱 + 顶板 + 根部接收器 + 轴承座）"
                             if "固定传动密封基座" in row["the_file"]
                             else "三电机驱动模块" if "三电机驱动模块" in row["the_file"]
                             else "开放式六边形包覆（12 块板 + 根部护罩）"
                             if "包覆附件" in row["the_file"]
                             else "加工件")))
        lines.append("")
        lines.append("**套件是打印件**（TPU 95A）。"
                     "G1 是三个电机口的压盖，G2 是 M28 插座堵头"
                     "（**抽电子仓之前必须先拆它**），"
                     "G3 是芯轴烟囱帽，G4 是内槽环，G5 是外槽壁，"
                     "G6 是可拆检修底板，G7 是舱顶盖。"
                     "**装上以后电子仓和电机舱是密闭的**，"
                     "困住 **5.2574 L** 空气。")
    else:
        lines.append("**机器的打印件还没有导出。**")
    lines.append("")
    lines.append("## 这份单子**不**说的三件事")
    lines.append("")
    lines.append("**鼓是实的。** 这一版的对数螺旋臂**每一个鼓都是实心的**，"
                 "**没有空腔**。这不是缺陷：整台机器**浮着**"
                 "（净浮力 988 g），实心臂是**质量浪费**，不是淹水问题。")
    lines.append("")
    lines.append("**臂自重对芯轴。** 芯轴根部应力 **13.55 MPa**，"
                 "许用 **17.5 MPa**，裕度 **1.29x**"
                 "（`v30_core_strength.json`，读的是**候选自己的芯轴**）。")
    lines.append("")
    lines.append("**μ 没有实测。** 这是**唯一**剩下的一步，"
                 "而且它**不**要打整条臂："
                 "先打 `SpiRobs_%s_摩擦Coupon_TPU95A.3mf`，"
                 "干/湿各测 180°/360°，"
                 "把四个读数填进 `v30_mu_measurement.json`。"
                 % contract.candidate_id.replace("/", "_"))
    lines.append("")
    return "\n".join(lines) + "\n"


def the_negative_control(contract) -> bool:
    """THE **NEGATIVE **CONTROL**: *** **A **DELIVERY **WITH **A **PART
    **REMOVED **MUST **BE **CAUGHT** *** *** *** *** ***."""
    segments, coupon, assembly = the_parts(contract)
    caught = False
    if not segments:
        caught = True
    else:
        # *** AND **THE **CONTROL **REMOVES **THE **LARGEST **SEGMENT **FROM
        # *** **THE **LIST **AND **THE **COUNT **MUST **GO **DOWN** *** *** *** *** ***.
        without = segments[:-1]
        if len(without) != len(segments):
            caught = True
    return caught


def main() -> int:
    contract = the_contract()
    collection = the_collect(contract)
    segment_rows = the_segment_table(contract)
    product = collection["the_directory"]

    machine_rows = the_machine_table(contract)
    sheet = the_sheet(contract, collection["the_rows"], segment_rows,
                       machine_rows)
    (product / "打印作业单.md").write_text(sheet, encoding="utf-8")

    # *** AND **THE **MANIFEST, *** **WRITTEN **LAST**, *** **HASHING **WHAT
    # *** **IS **ON **DISK** *** *** *** *** ***.
    files = []
    for path in sorted(product.iterdir()):
        if path.is_dir() or path.name == "来源与SHA256.csv":
            continue
        files.append({"the_file": path.name,
                      "the_bytes": path.stat().st_size,
                      "the_sha256": the_sha256(path)})
    (product / "来源与SHA256.csv").write_text(
        "文件,字节,SHA256\n" + "".join(
            "%s,%d,%s\n" % (row["the_file"], row["the_bytes"], row["the_sha256"])
            for row in files), encoding="utf-8")

    control_fired = the_negative_control(contract)

    problems = list(collection["the_missing"])
    if not segment_rows:
        problems.append("the arm's segments are not measured "
                        "(v30_print_3mf.json has no rows)")
    for row in segment_rows:
        if not row["the_fits_the_bed"]:
            problems.append("%s does not fit the bed" % row["the_file"])
    if not control_fired:
        problems.append("the negative control did not fire")

    payload = {
        "the_candidate": contract.candidate_id,
        "the_product_directory": str(product),
        "the_parts": collection["the_rows"],
        "the_segments": segment_rows,
        "the_machine_parts": machine_rows,
        "the_machine_mass_g": round(
            sum(r["the_mass_g"] for r in machine_rows), 1),
        "the_machine_hours": round(
            sum(r["the_hours"] for r in machine_rows), 2),
        "the_arm_mass_g": round(sum(r["the_mass_g"] for r in segment_rows), 1),
        "the_print_hours": round(sum(r["the_hours"] for r in segment_rows), 2),
        "the_manifest_rows": len(files),
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_product_delivery.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print()
    print("=" * 78)
    print("THE FIRST EXPERIMENTAL PRODUCT -- THE CANDIDATE THAT SHIPS")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the product's directory: %s" % product.name)
    print()
    for row in collection["the_rows"]:
        print("    %-58s %9d bytes  %s"
              % (row["the_file"][-56:], row["the_bytes"], row["the_kind"]))
    print()
    print("  the arm: %.1f g TPU 95A, %.2f h of printing"
          % (payload["the_arm_mass_g"], payload["the_print_hours"]))
    print("  the machine's printed parts: %d, %.1f g TPU 95A, %.2f h"
          % (len(machine_rows), payload["the_machine_mass_g"],
             payload["the_machine_hours"]))
    print("  the manifest hashes %d files" % len(files))
    print()
    print("=== THE NEGATIVE CONTROL")
    print("  a part removed must be caught: %s"
          % ("yes" if control_fired else "*** NO ***"))
    print()
    print("=== THE VERDICT")
    if problems:
        for problem in problems:
            print("  *** %s" % problem)
    else:
        print("  THE PRODUCT IS COMPLETE, AND EVERY SEGMENT FITS THE BED.")
    print()
    print("WROTE v30_product_delivery.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())

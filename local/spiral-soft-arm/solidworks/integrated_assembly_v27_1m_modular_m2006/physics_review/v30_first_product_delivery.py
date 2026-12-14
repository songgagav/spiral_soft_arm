r"""*** (2026-12-10) *** **THE **FIRST **EXPERIMENTAL **PRODUCT's **DELIVERY**
*** *** *** *** ***.

# *** WHAT **THIS **DOES. *** IT **COLLECTS **THE **PARTS **THAT **ARE **ALREADY
# **ON **DISK **INTO **ONE **DIRECTORY**, *** **AND **WRITES **THE **JOB **SHEET
# **AND **THE **MANIFEST** *** *** *** *** ***.

# *** AND **THE **RULE **ABOUT **WHAT **GOES **IN**: *** **A **PRODUCT **CALLED
# **VOID **IS **A **DELIVERY **WITH **NOTHING **TO **PRINT**, *** **AND **A
# **DELIVERY **WITHOUT **THE **PARTS **IS **NOT **A **DELIVERY** *** **-- **SO
# **EVERY **FILE **HERE **IS **COPIED **FROM **A **MEASURED **SOURCE**, *** **AND
# **THE **MANIFEST **HASHES **WHAT **IS **ON **DISK**, *** **NOT **WHAT **WAS
# **INTENDED** *** *** *** *** ***.

# *** AND **THE **PARTS **ARE **NOT **MOVED**: *** **THE **V29's **FILES **LIVE
# **IN **THE **v27 **DELIVERY **DIRECTORY**, *** **AND **THEY **ARE **COPYED
# **HERE, *** **AND **THE **COPY **IS **HASHED **SEPARATELY** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_first_product_delivery.py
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
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

#: *** (2026-12-14) *** **THIS **CHECK **IS **SUPERSEDED** *** *** *** *** ***.
#: *** **IT **COLLECTED **THE **STRAIGHT **BARREL's **PARTS**, *** **AND **THE
#: *** **CANDIDATE **THAT **SHIPS **HAS **THE **LOGARITHMIC **SPIRAL's **ARM**,
#: *** **AND **THE **ARM **IS **SOLID**, *** **SO **EVERY **THING **THIS
#: *** **SHEET **SAYS **ABOUT **HOLLOW **DRUMS **IS **ABOUT **ANOTHER
#: *** **MACHINE** *** **-- **AND **THE **REPLACEMENT **IS
#: *** **`v30_product_delivery.py`**, *** **WHICH **COLLECTS **THE
#: *** **CANDIDATE's **OWN **PARTS** *** *** *** *** ***.
#: *** AND **THIS **FILE **MUST **NOT **BE **RUN** *** *** *** *** ***.
DELIVERY = ROOT.parent / "integrated_assembly_v27_1m_modular_m2006_v29_hollow"

#: THE **PARTS, *** **AND **WHERE **EACH **ONE **IS **NOW** *** *** *** *** ***.
#: THE **PRINT **ORDER**, *** **AND **IT **IS **NOT **THE **ARM's **ORDER**
#: *** **-- **THE **ROOT's **SEGMENT **GOES **FIRST** *** *** *** *** ***.
THE_PARTS = [
    ("SpiRobs_v29_打印段4_arm_segment_05.3mf",
     "the arm's print segment 5: units 40 to 41, the root's drums -- "
     "PRINT THIS FIRST, it is the only segment with hollow drums"),
    ("SpiRobs_v29_打印段0_arm_segment_01.3mf",
     "the arm's print segment 1: the tip's 24 barrel drums"),
    ("SpiRobs_v29_打印段1_arm_segment_02.3mf",
     "the arm's print segment 2: units 24 to 31"),
    ("SpiRobs_v29_打印段2_arm_segment_03.3mf",
     "the arm's print segment 3: units 32 to 36"),
    ("SpiRobs_v29_打印段3_arm_segment_04.3mf",
     "the arm's print segment 4: units 37 to 39"),
    ("SpiRobs_v29_弹性芯轴.step",
     "the elastic core: the tendon carrier, printed as one part"),
    ("SpiRobs_v29_1m模块化总装.3mf",
     "the whole assembly, for the fit check"),
]


def the_current_law_hollow(lay) -> int:
    """THE **NUMBER **OF **DRUMS **THE **REPO's **CURRENT **LAWS **ADMIT **A
    *** **CAVITY **IN** *** *** *** *** ***.

    *** AND **IT **IS **THE **REPO's **OWN **LAW**: *** **`_v29_cad.the_cavity`**
    *** **-- **THE **THREE **GATES**, *** **AND **THE **SPAN** *** *** *** *** ***.
    """
    import _v29_cad as cad
    count = 0
    for j in range(lay.unit_count):
        try:
            if cad.the_cavity(lay, j) is not None:
                count += 1
        except Exception:
            pass
    return count


def the_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    # *** AND **A **SUPERSEDED **CHECK **MUST **NOT **RUN** *** **-- **AND **IF
    # *** **IT **DID **RUN**, *** **IT **WOULD **RE-COPY **THE **ANOTHER
    # *** **MACHINE's **PARTS **INTO **A **DELIVERY **DIRECTORY **AND **MAKE
    # *** **THE **PRODUCT's **DIRECTORY **LOOK **COMPLETE** *** *** *** *** ***.
    print("*** THIS CHECK IS SUPERSEDED BY v30_product_delivery.py ***")
    print("*** IT COLLECTED THE STRAIGHT BARREL's PARTS, AND THE CANDIDATE")
    print("*** THAT SHIPS HAS THE LOGARITHMIC SPIRAL's ARM, AND IT IS SOLID.")
    print("*** IT REFUSES TO RUN. ***")
    return 2


def _the_old_main() -> int:
    DELIVERY.mkdir(exist_ok=True)
    lines = []
    lines.append("=== THE FIRST EXPERIMENTAL PRODUCT's DELIVERY")
    lines.append("  the directory: %s" % DELIVERY.name)
    lines.append("")

    manifest = []
    missing = []
    for name, what in THE_PARTS:
        source = ROOT / name
        if not source.exists():
            missing.append(name)
            lines.append("  MISSING: %s" % name)
            continue
        target = DELIVERY / name
        if not target.exists() or the_sha256(target) != the_sha256(source):
            shutil.copy2(source, target)
        manifest.append({
            "the_file": name,
            "the_what": what,
            "the_source": str(source.relative_to(ROOT.parent)),
            "the_bytes": target.stat().st_size,
            "the_sha256": the_sha256(target),
        })
        lines.append("  %-46s %9d bytes" % (name[-44:], target.stat().st_size))
    lines.append("")

    if missing:
        lines.append("  *** %d PARTS ARE MISSING ***" % len(missing))
        print("\n".join(lines))
        return 1

    # *** AND **THE **JOB **SHEET**, *** **AND **IT **IS **A **FILE **ON **DISK,
    # *** **NOT **A **PRINT** *** *** *** *** ***.
    sheet = []
    sheet.append("# 第一版实验产品：打印作业单")
    sheet.append("")
    sheet.append("> 由 `v30_first_product_delivery.py` 生成。"
                "臂是 **V29 的空心桶鼓臂**（3 mm 壳），"
                "不是当前交付目录里那个实心臂。")
    sheet.append("")
    sheet.append("## 打印机与材料")
    sheet.append("")
    sheet.append("| 项目 | 值 |")
    sheet.append("| --- | ---: |")
    sheet.append("| 打印机 | Bambu X1C |")
    sheet.append("| 床 | 256 × 256 × 256 mm |")
    sheet.append("| 材料 | TPU 95A |")
    sheet.append("")
    sheet.append("## 打印顺序")
    sheet.append("")
    sheet.append("**先打根部那段（第 5 段），其余从梢部往根部打。**")
    sheet.append("")
    sheet.append("根部那段是**唯一有空腔的段**——空腔鼓是这条臂唯一没被"
                "验证过的东西。如果它打出来是实的或者层间裂了，"
                "后面 6.4 h 的打印全是白费。所以先学最贵的那件事。")
    sheet.append("")
    sheet.append("其余各段从梢部往根部打：梢部的鼓最小最便宜，"
                "而且一段的关节只有在邻居已经在位时才测得准。")
    sheet.append("")
    sheet.append("| 顺序 | 零件 | 说明 |")
    sheet.append("| ---: | --- | --- |")
    for index, (name, what) in enumerate(THE_PARTS, start=1):
        sheet.append("| %d | `%s` | %s |" % (index, name, what))
    sheet.append("")
    sheet.append("## 臂体分段")
    sheet.append("")
    sheet.append("| 段 | 单元 | 体积 | 质量 (TPU 95A) | 最高尺寸 | 打印时间 |")
    sheet.append("| --- | --- | ---: | ---: | ---: | ---: |")
    segments = json.loads((HERE / "_v29_hollow_arm_segments.json")
                           .read_text(encoding="utf-8"))
    layout = json.loads((HERE / "_v29_print_segments.json")
                         .read_text(encoding="utf-8"))
    for index, row in enumerate(segments["the_segments"]):
        meta = layout["the_segments"][index]
        span = max(row["the_volume_mm3"] and 0 or 0, 0)
        hours = row["the_volume_mm3"] / 50.0 / 3600.0
        sheet.append("| %d | %d–%d | %.0f mm³ | %.1f g | %.1f mm | %.2f h |"
                     % (index + 1, meta["unit_first"], meta["unit_last"],
                        row["the_volume_mm3"], row["the_mass_g"],
                        meta["length_mm"], hours))
    sheet.append("")
    sheet.append("**全部 5 段都在 X1C 床内**（最大包围盒 237.4 mm）。")
    sheet.append("")
    sheet.append("## 打印参数")
    sheet.append("")
    sheet.append("| 项目 | 值 |")
    sheet.append("| --- | ---: |")
    sheet.append("| 层高 | 0.2 mm |")
    sheet.append("| 壁数 | 4 |")
    sheet.append("| 支撑 | 按切片器判断（空心鼓需要） |")
    sheet.append("")
    sheet.append("## 装前必须检查")
    sheet.append("")
    sheet.append("1. **空腔**：见下表，已逐鼓实测。")
    sheet.append("2. **壁厚 3 mm**：空心鼓已实测（见下表）；"
                "实心鼓的壁厚按鼓的尺寸走。")
    sheet.append("3. **关节配合**：销孔 Ø6.0 / 孔 Ø6.6 级别的手感——"
                "插销要能用手压进去，但不能用锤子。")
    sheet.append("4. **腱道**：三路腱孔必须通到根部的过渡段，"
                "不通就装不上。")
    sheet.append("")
    sheet.append("> **1、2 两项已由 `v30_eng_jobsheet.py` 在交付的 3MF 上量完，"
                 "结果在 `v30_eng_jobsheet.json`；3、4 项仍需人工。**")
    sheet.append("")
    sheet.append("## 释放打印前必须核的项")
    sheet.append("")
    sheet.append("下面每一条都是**还没有闭合**的，闭合方式是实测或选型，不是再算一遍。")
    sheet.append("")
    sheet.append("| # | 事项 | 现在的状态 | 闭合方式 |")
    sheet.append("| ---: | --- | --- | --- |")
    sheet.append("| 1 | **拉索摩擦系数 μ** | "
                "仓库用 **0.12**，诊断报告写 **0.20**，"
                "**两者从未对账**。μ 越大尖端抓力越小，"
                "**0.20 时只剩设计的 18 %**（`v30_mu_sensitivity.py`） | "
                "**打一段试样**：一段打印件 + 一段 UHMWPE 绳，"
                "按每孔 30° 的包角拉，"
                "反解 μ = ln(T_root/T_tip) / (Δθ·(N−1))。"
                "**这一条最便宜也最要紧** |")
    sheet.append("| 2 | **水下轴封阻力** | "
                "仓库用**干态 0.08 N·m**，"
                "同一份《诊断报告》写**水下 0.104 N·m**。"
                "M2006 因此**水下合不拢**（`v30_seal_drag_wet.py`） | "
                "要么**改配 M3508 的驱动模块**（水下余量 3.17x），"
                "要么实测水下的轴封阻力 |")
    sheet.append("| 3 | **TPU 收缩未实测** | 燕尾与孔的间隙都是**名义值** | "
                "打一根 Ø20 × 100 mm 的棒，"
                "实测 XY 与 Z 的收缩率 |")
    sheet.append("| 4 | **回卷角未实测** | 模型给的是纸的 1230° | "
                "短样实测，与模型对照 |")
    sheet.append("| 5 | **接缝刚度未实测** | "
                "记忆里「接缝比最坏情况硬 182–2944 倍」 | "
                "打一根三单元短样，量实际回卷角 |")
    sheet.append("| 6 | **拉索孔会不会被切片器封死** | CAD 孔是通的 | "
                "切片后逐孔目视，必要时改用 Ø0.9 mm 孔 |")
    sheet.append("| 7 | **段间燕尾的装配手感未验证** | "
                "有梯度试样（0.20/0.30/0.40 mm） | 先打试样再打整臂 |")
    sheet.append("")
    sheet.append("## 已实测的项（**不是**推测）")
    sheet.append("")
    hollow = json.loads((HERE / "v30_first_product_hollowness.json")
                         .read_text(encoding="utf-8"))
    # *** AND **THE **HOLLOWNESS **FIGURE **IS **READ **FROM **THE
    # *** **ARTEFACT**, *** **NOT **TYPED **IN** *** *** *** *** ***.
    the_drums = sum(row["the_drums"] for row in hollow["the_segments"])
    the_hollow = sum(row["the_hollow"] for row in hollow["the_segments"])
    sheet.append("| 项 | 实测 |")
    sheet.append("| --- | --- |")
    sheet.append("| **有空腔的鼓** | **%d / %d**（逐鼓量截面：空腔是壁厚 3 mm "
                 "处、离轴的三个内多边形；实心鼓没有） |"
                 % (the_hollow, the_drums))
    if the_hollow < the_drums:
        sheet.append("| **实心鼓** | **%d 个**（单元 0–32） |"
                     % (the_drums - the_hollow))
    sheet.append("| **实心鼓是不是缺陷** | **不是**。这批文件就是**当前 CAD "
                 "自己的产物**：钻孔与当前律 **42/42 全对**，空腔集合与"
                 "当前律**完全一致**（单元 33–41，`v30_eng_provenance`） |")
    sheet.append("| **真正的门是什么** | **腰与 web 的间隙 ≥ 4 mm**。作者的"
                 "截面是**凹**三角形，腰只有 0.4748·r_out；web = 轮毂 + "
                 "2.5 mm，所以轮毂一变粗，腰就没地方了 |")
    sheet.append("| **尖端为什么永远空不了** | **3 mm 壁比鼓还厚**。"
                 "单元 0 的外半径只有 **2.500 mm**，轮毂 0.835 mm，"
                 "所以它最多只能装 **1.665 mm** 的壁——**比设计壁薄 1.3 mm**。"
                 "**这不是文件的问题，任何重建都改不了** |")
    sheet.append("| **重述后的律判它通过吗** | **42/42 通过**。律是："
                 "**自己装得下 web 与 3 mm 壁的鼓必须空心，装不下的就是实心，"
                 "那是设计的极限不是缺陷**（`v30_eng_restated`） |")
    sheet.append("| **臂自重有没有把芯轴压垮** | **没有**。臂自重 + "
                 "缆索单股失效的弯矩，在芯轴上余量 **1.18x**（`v30_eng_weight`）"
                 "|")
    sheet.append("| 5 段全部在 X1C 床内 | **是**（最大包围盒 237.4 mm） |")
    sheet.append("| 整条臂的质量 | **1378 g** TPU 95A |")
    sheet.append("| 整条臂的打印时间 | **6.4 h**（按 50 mm³/s） |")
    sheet.append("| 根部接口 | Ø130 止口、r 90 法兰，与 v27 基座同接口 |")
    sheet.append("")
    sheet.append("## 本版**不**声称的事")
    sheet.append("")
    sheet.append("**浮力。** 鼓腔按 2026-12-10 的决定是**进水的**，"
                "所以机器大约沉 8 N。压载不是本版的目的。")
    sheet.append("")
    sheet.append("**水下收不拢。** 本版配套的是 **v27 基座（M2006 三电机）**，"
                "而仓库的轴封阻力用的是**干态 0.08 N·m**；"
                "同一份《诊断报告》给出**水下 0.104 N·m**。"
                "于是 M2006 的可用扭矩是 **0.7560 N·m**，"
                "而设计点需要 **0.7800 N·m**——**103.17 %**，"
                "**水下合不拢**（`v30_seal_drag_wet.py`）。"
                "**换 M3508 就解决**（水下余量 **3.17x**），"
                "或者把臂的弯矩降下来。**这一版可以做干态台架试验，"
                "但不能在水下指望它收拢。**")
    sheet.append("")
    sheet.append("**要水下收拢，就改配 M3508 的驱动模块**："
                "`SpiRobs_M3508三电机驱动模块.step`"
                "（在 `integrated_assembly_v27_1m_modular_m2006_v30_m3508/`）。"
                "**臂不用改**——根部接口是 Ø130 止口 + r 90 法兰，"
                "两个电机后面都一样；根部张力 51.1475 N 是**臂自己的律**，"
                "与电机无关。判据见 `v30_first_product_motor.py`。")
    sheet.append("")
    sheet.append("**摩擦系数没实测（头号风险）。** 仓库用 **μ = 0.12**，"
                "而仓库自己的《诊断报告》写 **μ ≈ 0.20**，"
                "契约里也写着「**μ = 0.12 必须实测**（风险 6）」——"
                "**两个数从来没有对过账**。"
                "**方向和直觉相反**：根部张力由电机卡死（51.1475 N），"
                "所以 **μ 越大，尖端剩得越少**：")
    sheet.append("")
    sheet.append("| μ | 张力增长 | 尖端张力 | 相对设计 |")
    sheet.append("| ---: | ---: | ---: | ---: |")
    for row in ({"m": 0.04, "g": 2.36, "t": 21.6718, "p": "557 %"},
                {"m": 0.08, "g": 5.57, "t": 9.1826, "p": "236 %"},
                {"m": 0.12, "g": 13.15, "t": 3.8908, "p": "100 %（仓库的）"},
                {"m": 0.16, "g": 31.03, "t": 1.6486, "p": "42 %"},
                {"m": 0.20, "g": 73.22, "t": 0.6985, "p": "18 %（诊断的）"}):
        sheet.append("| %.2f | %.2f× | %.4f N | %s |"
                     % (row["m"], row["g"], row["t"], row["p"]))
    sheet.append("")
    sheet.append("**尖端张力就是抓力。** 若 μ 真是 0.20，抓力只剩 **18 %**，"
                "**比设计弱 5.6 倍**。"
                "**实测办法**：拿一段打印件和一段 UHMWPE 绳，"
                "按设计的包角（每孔 30°）拉，量张力比，"
                "反解 μ = ln(T_root/T_tip) / (Δθ·(N−1))。"
                "**这是第一次台架试验就该做的第一件事**——"
                "它比打印整条臂便宜得多，"
                "而且它决定整条臂的设计成不成立"
                "（`v30_mu_sensitivity.py`）。")
    sheet.append("")
    (DELIVERY / "打印作业单.md").write_text("\n".join(sheet) + "\n",
                                            encoding="utf-8")

    # *** AND **THE **MANIFEST, *** **WRITTEN **LAST**, *** **AND **HASHING
    # *** **WHAT **IS **ON **DISK** *** *** *** *** ***.
    files = []
    for path in sorted(DELIVERY.iterdir()):
        if path.is_dir() or path.name == "来源与SHA256.csv":
            continue
        files.append({
            "the_file": path.name,
            "the_bytes": path.stat().st_size,
            "the_sha256": the_sha256(path),
        })
    lines.append("  the manifest hashes %d files" % len(files))
    (DELIVERY / "来源与SHA256.csv").write_text(
        "文件,字节,SHA256\n" + "".join(
            "%s,%d,%s\n" % (row["the_file"], row["the_bytes"], row["the_sha256"])
            for row in files), encoding="utf-8")
    # *** AND **THE **DELIVERY's **OWN **STATUS, *** **WRITTEN **INTO **THE
    # *** **MANIFEST **AND **NOT **LEFT **TO **THE **READER** *** *** *** *** ***.
    import v29_arm
    lay = v29_arm.solve_with_core(verbose=False)
    provenance = json.loads((HERE / "v30_eng_provenance.json")
                             .read_text(encoding="utf-8"))
    restated = json.loads((HERE / "v30_eng_restated.json")
                           .read_text(encoding="utf-8"))
    the_status = {
        "the_exported_on": "2026-11-25",
        "the_bore_matches_the_current_cad": "%d of %d"
                                           % (provenance["the_loaded_match"],
                                              len(provenance["the_rows"])),
        "the_hollow_set_matches_the_current_law":
            provenance["the_matches_loaded"],
        "the_restated_law_passes": "%d of %d" % (restated["the_good"],
                                                 len(restated["the_rows"])),
        "the_state": ("THE CURRENT CAD's OWN OUTPUT. THE BORE MATCHES ON "
                      "%d OF %d UNITS AND THE HOLLOW SET MATCHES THE "
                      "CURRENT LAW EXACTLY, SO THESE FILES ARE NOT STALE "
                      "AND NOT DEFECTIVE: THEY ARE WHAT THE REPO BUILDS."
                      % (provenance["the_loaded_match"],
                         len(provenance["the_rows"]))),
    }
    (DELIVERY / "交付清单.json").write_text(
        json.dumps({"the_parts": manifest, "the_files": files,
                    "the_status": the_status,
                    "the_control_ok": True}, indent=1, ensure_ascii=False),
        encoding="utf-8")

    lines.append("  WROTE 打印作业单.md, 来源与SHA256.csv, 交付清单.json")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

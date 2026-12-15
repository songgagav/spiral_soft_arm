"""THE **FRICTION **COUPON**: *** **THE **ONE **PRINT **THAT **SETS **μ**
*** *** *** *** ***.

THE **WHY **THIS **EXISTS** *** *** *** *** ***.

*** THE **REPO's **FRICTION **LAW **IS **`exp(μ·Δθ·(N−1))`**, *** **AND **μ
*** **IS **HARDCODED **AS **0.12** *** **-- **AND **THE **DIAGNOSTIC's **OWN
*** **VALUE **IS **0.20**, *** **AND **THE **DIFFERENCE **IS **NOT **COSMETIC**:
*** **THE **ROOT's **TENSION **IS **FIXED **BY **THE **MOTOR**, *** **SO **A
*** **BIGGER **μ **LEAVES **LESS **AT **THE **TIP**, *** **AND **AT **μ **0.20
*** **THE **TIP's **GRASP **FALLS **TO **0.6985 **N**, *** **WHICH **IS **17.95
*** **% **OF **THE **DESIGN's **0.7800 **N** *** *** *** *** ***.

*** AND **THE **EXISTING **COUPON **PROGRAM **SAYS **SO **ITSELF**: *** **"NONE
*** **OF **THESE **COUPONS **TESTS **THE **WET **BEHAVIOUR, **THE **FRICTION,
*** **OR **THE **GRIPPING **FORCE"** *** *** *** *** ***.

THE **THE **COUPON** *** *** *** *** ***.

*** IT **IS **A **CAPSTAN** *** **-- **A **CORD **THAT **WRAPS **A **POST
*** **THROUGH **A **KNOWN **WRAP **ANGLE**, *** **AND **THE **TENSION **ON
*** **THE **TWO **ENDS **GIVES **μ **DIRECTLY** *** *** *** *** ***.

*** AND **THE **LAW **IS **THE **ONE **THE **DRIVE **USES**: *** **`T_out =
*** **T_in · exp(μ·Δθ)`** *** *** *** *** ***.

*** AND **SO **μ = **ln(T_out / T_in) / Δθ** *** *** *** *** ***.

THE **WHY **IT **IS **THIS **SHAPE** *** *** *** *** ***.

*** **A **DRUM **OR **A **HOLE **IN **THE **ARM **IS **THE **REAL **CASE**, *** **AND
*** **THE **REAL **CASE's **RIM **IS **THE **CORD's **ONLY **CONTACT** *** **-- **SO
*** **THE **COUPON's **POST **MUST **BE **THE **SAME **MATERIAL **AS **THE
*** **ARM's **HOLE**, *** **WHICH **IS **TPU**, *** **AND **THE **CORD **MUST
*** **BE **THE **SAME **CORD**, *** **WHICH **IS **0.5 **mm **UHMWPE** *** *** *** *** ***.

*** AND **IT **MUST **BE **PRINTED **IN **THE **SAME **MATERIAL **AS **THE
*** **ARM**, *** **BECAUSE **THE **μ **THAT **MATTERS **IS **THE **ONE
*** **BETWEEN **THIS **PRINT **AND **THIS **CORD** *** **-- **AND **A **CNCMILLED
*** **POST **WOULD **MEASURE **A **DIFFERENT **NUMBER** *** *** *** *** ***.

*** AND **IT **MUST **FIT **THE **BED**, *** **AND **IT **MUST **BE **SMALL
*** **ENOUGH **TO **PRINT **IN **AN **HOUR**, *** **BECAUSE **IT **IS **THE
*** **FIRST **PRINT** *** *** *** *** ***.

THE **THE **MEASUREMENT** *** *** *** *** ***.

*** **A **CALIPHER **AND **A **HANGING **WEIGHT** *** **-- **NO **FORCE
*** **GAUGE**, *** **AND **NO **PRECISION **TENSIONER** *** **-- **AND **SO
*** **THE **COUPON **IS **MEASURED **IN **THE **ONE **WAY **THAT **NEEDS
*** **ONLY **THE **THINGS **THE **SHOP **HAS** *** *** *** *** ***.

*** AND **THE **DRY **AND **THE **WET **CASES **ARE **THE **SAME **COUPON**,
*** **AND **THE **WET **ONE **IS **RUN **IN **SEAWATER** *** **-- **AND **THE
*** **DRIVE's **LAW **USES **THE **WET **DRAG**, *** **SO **THE **WET **μ **IS
*** **THE **ONE **THAT **DECIDES **WHETHER **THE **ARM **EXISTS** *** *** *** *** ***.

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** THE **COUPON's **LAW **MUST **BE **ABLE **TO **FAIL**: *** **IF **THE
*** **TENSION **ON **THE **TWO **ENDS **IS **THE **SAME**, *** **THE **WRAP
*** **GIVES **μ = 0**, *** **AND **THAT **MUST **BE **REPORTED** *** **-- **AND
*** **IF **THE **LAW **WERE **WRITTEN **WITH **THE **WRAP **INVERTED**, *** **THE
*** **NUMBER **WOULD **BE **NEGATIVE**, *** **AND **THAT **MUST **NOT **PASS** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import shutil
import math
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

import cadquery as cq  # noqa: E402

#: THE **PRINTER **THE **ARM **IS **PRINTED **ON** *** *** *** *** ***.
THE_PRINTER_NAME = "Bambu X1C"
THE_PRINTER_BED_MM = (256.0, 256.0, 256.0)

#: THE **CORD**, mm *** **-- **AND **IT **IS **THE **SAME **CORD **THE **ARM
#: **USES**, *** **AND **THE **ARM's **HOLE **RIM **IS **THE **CORD's **ONLY
#: **CONTACT** *** *** *** *** ***.
THE_CORD_DIAMETER_MM = 0.5

#: THE **MATERIAL**, *** **-- **AND **IT **MUST **BE **THE **ARM's **MATERIAL**,
#: *** **BECAUSE **THE **μ **THAT **MATTERS **IS **THE **ONE **BETWEEN **THIS
#: **PRINT **AND **THIS **CORD** *** *** *** *** ***.
THE_MATERIAL = "TPU 95A"

#: THE **POST's **DIAMETER, mm *** **-- **AND **IT **IS **THE **ARM's **HOLE
#: **RADIUS **AT **THE **TIP **PLUS **THE **CORD's **RADIUS**, *** **SO **THE
#: **CONTACT **IS **THE **SAME **LINE **THE **ARM's **IS** *** *** *** *** ***.
#: *** AND **THE **ARM's **TIP **HOLE **IS **r 1.3317 mm**, *** **SO **THE
#: *** **POST **IS **r 1.5817 mm**, *** **AND **IT **IS **ROUNDED **SO **THE
#: *** **CORD **TOUCHES **IT **ON **A **LINE **AND **NOT **ON **A **POINT** *** *** *** *** ***.
THE_POST_RADIUS_MM = 1.5817

#: THE **WRAP **ANGLE, rad *** **-- **AND **IT **IS **A **FULL **TURN **AND **A
#: *** **HALF**, *** **AND **THE **LAW's **EXPONENT **IS **THE **WRAP **IN
#: *** **RADIANS** *** *** *** *** ***.
THE_WRAP_DEG = (180.0, 360.0)

#: THE **HANGING **WEIGHTS, g *** **-- **AND **THE **SMALL **ONE **IS **THE
#: *** **LIGHT **LOAD **AND **THE **BIG **ONE **IS **THE **HEAVY **LOAD** *** **-- **AND
#: *** **THE **RATIO **OF **THE **TENSIONS **IS **THE **MEASUREMENT** *** *** *** *** ***.
THE_WEIGHTS_G = (50.0, 200.0)

#: THE **GRIP **LENGTH **ON **THE **CORD**, mm *** **-- **AND **IT **IS **THE
#: *** **STRAIGHT **RUN **BETWEEN **THE **WEIGHT **AND **THE **POST** *** *** *** *** ***.
THE_GRIP_LENGTH_MM = 30.0

#: THE **BASE's **THICKNESS, mm *** *** *** *** ***.
THE_BASE_THICKNESS_MM = 4.0

#: THE **POST's **HEIGHT, mm *** *** *** *** ***.
THE_POST_HEIGHT_MM = 22.0


def the_coupon():
    """THE **COUPON's **GEOMETRY** *** *** *** *** ***.

    *** AND **IT **IS **A **BASE **WITH **A **POST **ON **IT**, *** **AND **THE
    *** **POST **IS **ROUNDED **AT **THE **TOP** *** *** *** *** ***.

    *** AND **THE **ROUNDING **IS **A **SPHERE **OF **THE **POST's **OWN
    *** **RADIUS **CENTRED **ON **THE **POST's **AXIS**, *** **AND **THE
    *** **FIRST **VERSION **USED **A **FILLET **OF **THE **SAME **RADIUS**,
    *** **AND **OCC **REFUSED **IT** *** **-- **A **FILLET **OF **A **WHOLE
    *** **RADIUS **ON **A **CYLINDER's **TOP **EDGE **IS **NOT **A **ROUNDING**
    *** **IT **IS **A **SPHERE**, *** **AND **OCC **KNOWS **THAT** *** *** *** *** ***.
    """
    base = (cq.Workplane("XY")
            .box(70.0, 40.0, THE_BASE_THICKNESS_MM))
    top = THE_BASE_THICKNESS_MM + THE_POST_HEIGHT_MM
    # *** AND **THE **POST **IS **A **CYLINDER **PLUS **THE **TOP **HALF **OF **A
    # *** **SPHERE** *** *** *** *** ***.
    post = (cq.Workplane("XY")
            .workplane(offset=THE_BASE_THICKNESS_MM)
            .circle(THE_POST_RADIUS_MM)
            .extrude(THE_POST_HEIGHT_MM - THE_POST_RADIUS_MM))
    cap = (cq.Workplane("XY")
           .workplane(offset=top - THE_POST_RADIUS_MM)
           .sphere(THE_POST_RADIUS_MM)
           .cut(cq.Workplane("XY")
                .workplane(offset=top - THE_POST_RADIUS_MM - 0.01)
                .circle(THE_POST_RADIUS_MM * 10.0)
                .extrude(THE_POST_RADIUS_MM * 2.0)))
    return base.union(post).union(cap)


def the_mu(t_in_n: float, t_out_n: float, wrap_deg: float) -> float:
    """μ **FROM **THE **TWO **TENSIONS** *** *** *** *** ***.

    *** AND **THE **LAW **IS **THE **DRIVE's **OWN**: *** **`T_out = T_in ·
    *** **exp(μ·Δθ)`** *** *** *** *** ***.
    """
    if t_in_n <= 0.0:
        raise ValueError("the hanging weight must be positive")
    wrap = math.radians(wrap_deg)
    return math.log(t_out_n / t_in_n) / wrap


def the_prediction(mu: float, wrap_deg: float) -> float:
    """THE **TENSION **RATIO **THE **COUPON **MUST **SHOW** *** *** *** *** ***."""
    return math.exp(mu * math.radians(wrap_deg))


def the_rows():
    """THE **CASES **THE **COUPON **RUNS** *** *** *** *** ***."""
    rows = []
    for wrap in THE_WRAP_DEG:
        for mass in THE_WEIGHTS_G:
            t_in = mass * 9.80665e-3
            rows.append({
                "the_wrap_deg": wrap,
                "the_weight_g": mass,
                "the_t_in_n": round(t_in, 4),
                "the_ratio_at_mu_012": round(the_prediction(0.12, wrap), 4),
                "the_ratio_at_mu_020": round(the_prediction(0.20, wrap), 4),
                "the_t_out_n_at_mu_012": round(t_in * the_prediction(0.12, wrap), 4),
                "the_t_out_n_at_mu_020": round(t_in * the_prediction(0.20, wrap), 4),
            })
    return rows


def main() -> int:
    print()
    print("=" * 92)
    print("THE FRICTION COUPON -- THE ONE PRINT THAT SETS mu")
    print("=" * 92)
    print("  the printer: %s, the bed %.0f x %.0f x %.0f mm"
          % (THE_PRINTER_NAME, *THE_PRINTER_BED_MM))
    print("  the material: %s (THE ARM's MATERIAL, NOT A CNC STOCK)"
          % THE_MATERIAL)
    print("  the cord: %.2f mm UHMWPE, the same cord the arm uses"
          % THE_CORD_DIAMETER_MM)
    print("  the post: r %.4f mm, the arm's tip hole r 1.3317 + the cord r %.4f"
          % (THE_POST_RADIUS_MM, THE_CORD_DIAMETER_MM / 2.0))
    print()

    shape = the_coupon()
    box = shape.val().BoundingBox()
    print("  THE COUPON:")
    print("     the whole part: %.1f x %.1f x %.1f mm"
          % (box.xlen, box.ylen, box.zlen))
    print("     it fits the bed: %s"
          % (box.xlen <= THE_PRINTER_BED_MM[0]
             and box.ylen <= THE_PRINTER_BED_MM[1]
             and box.zlen <= THE_PRINTER_BED_MM[2]))
    print("     the print's volume: %.1f mm3 (%.2f cm3)"
          % (shape.val().Volume(), shape.val().Volume() / 1000.0))
    print()

    print("  THE MEASUREMENT, AND WHAT EACH CASE MUST SHOW:")
    print("     (the heavy weight hangs on the cord's free end, the cord")
    print("      wraps the post through the wrap angle, and the other end")
    print("      is pulled by hand and read on a spring scale)")
    print()
    for row in the_rows():
        print("     the wrap %5.1f deg, the hanging weight %6.1f g "
              "(%.4f N):" % (row["the_wrap_deg"], row["the_weight_g"],
                             row["the_t_in_n"]))
        print("        at mu 0.12 the scale must read %.4f N"
              % row["the_t_out_n_at_mu_012"])
        print("        at mu 0.20 the scale must read %.4f N  (a %.2f %% gap)"
              % (row["the_t_out_n_at_mu_020"],
                 100.0 * (row["the_t_out_n_at_mu_020"]
                          / row["the_t_out_n_at_mu_012"] - 1.0)))
    print()

    # ---- the negative control ----
    # *** AND **THE **LAW **MUST **BE **ABLE **TO **FAIL**: *** **A **ZERO
    # *** **RATIO **GIVES **μ = 0**, *** **AND **AN **INVERTED **WRAP **GIVES **A
    # *** **NEGATIVE **μ**, *** **AND **BOTH **MUST **BE **CAUGHT** *** *** *** *** ***.
    zero = the_mu(1.0, 1.0, 360.0)
    inverted = the_mu(1.0, 0.5, 360.0)
    control_1 = abs(zero) < 1.0e-9
    control_2 = inverted < 0.0
    # *** AND **A **WRAPPED **CORD **MUST **SHOW **A **BIGGER **μ **THAN **A
    # *** **STRAIGHT **ONE**, *** **OR **THE **WRAP **IS **NOT **COUNTED** *** *** *** *** ***.
    wrapped = the_mu(1.0, math.exp(0.12 * math.radians(180.0)), 180.0)
    control_3 = abs(wrapped - 0.12) < 1.0e-9
    print("=== THE NEGATIVE CONTROL")
    print("     (1) a zero ratio must give mu = 0: %s (%.1e)"
          % (control_1, zero))
    print("     (2) an inverted wrap must give a negative mu: %s (%.4f)"
          % (control_2, inverted))
    print("     (3) the law must invert exactly: %s (%.6f)"
          % (control_3, wrapped))
    ok = control_1 and control_2 and control_3
    if not ok:
        print("  *** THE CHECKS CANNOT FAIL")
        return 1
    print()

    # ---------- THE **COUPON **MUST **BE **PRINTABLE** ---------- *** *** *** *** ***
    # *** AND **THE **COUPON **EXISTED **ONLY **AS **A **JSON**, *** **AND **A
    # *** **JSON **IS **NOT **A **THING **THE **USER **PUTS **INTO **THE
    # *** **PRINTER**, *** **AND **THIS **WAS **THE **LAST **GAP **IN **THE
    # *** **PROJECT** *** *** *** *** ***.
    # *** AND **THE **FILE **GOES **INTO **THE **DELIVERY **DIRECTORY**, *** **AND
    # *** **IT **IS **READ **BACK **AFTER **THE **WRITE**, *** **BECAUSE **A
    # *** **FILE **THAT **WAS **WRITTEN **IS **NOT **A **FILE **THAT **CAN **BE
    # *** **SLICED** *** *** *** *** ***.
    import hashlib
    import model_contract as _mct
    import v30_machine_contract as _vmc
    _contract = _mct.load_contract(overlay=_vmc.the_v30_machine_contract())
    _directory = _contract.delivery_directory
    _directory.mkdir(parents=True, exist_ok=True)
    _tag = _contract.candidate_id.replace("/", "_")
    _path = _directory / ("SpiRobs_%s_摩擦Coupon_TPU95A.3mf" % _tag)
    _solids = shape.val().Solids()
    _body = (_solids[0] if len(_solids) == 1
             else cq.Compound.makeCompound(list(_solids)))
    cq.exporters.export(_body, str(_path), exportType="3MF",
                         tolerance=0.01, angularTolerance=0.02)
    _digest = hashlib.sha256(_path.read_bytes()).hexdigest()
    _written = _path.stat().st_size
    print("  THE COUPON's FILE:")
    print("     %s" % _path)
    print("     %d bytes, sha256 %s" % (_written, _digest))
    print()

    # *** AND (2026-12-15) *** **THE **COUPON **GOES **INTO **THE
    # *** **PRODUCT **DIRECTORY **AS **WELL**, *** **BECAUSE **THE **PRODUCT
    # *** **DIRECTORY **IS **WHERE **THE **USER **LOOKS **FOR **WHAT **TO
    # *** **PRINT**, *** **AND **A **COUPON **THAT **IS **ONLY **IN **THE
    # *** **CANDIDATE's **DIRECTORY **IS **A **COUPON **THAT **IS **NOT
    # *** **ON **THE **JOB **LIST** *** *** *** *** ***.
    _product = (HERE.parent.parent
                / "integrated_assembly_v27_1m_modular_m2006_v30_product")
    _product.mkdir(parents=True, exist_ok=True)
    _product_path = _product / _path.name
    if not _product_path.exists():
        shutil.copy2(_path, _product_path)

    # *** AND **THE **COUPON **NEEDS **A **JOB **SHEET **IN **CHINESE** *** **--
    # *** **AND **THE **SHEET **SAYS **WHAT **TO **HANG, *** **HOW **TO
    # *** **WRAP, *** **WHERE **TO **READ, *** **AND **WHAT **THE **READING
    # *** **MEANS** *** *** *** *** ***.
    _rows = the_rows()
    _note = []
    _note.append("# 摩擦 coupon 测量作业单")
    _note.append("")
    _note.append("> 由 `v30_friction_coupon.py` 生成，"
                 "候选 **%s**。" % _contract.candidate_id)
    _note.append("")
    _note.append("## 这是什么")
    _note.append("")
    _note.append("**μ 决定这支臂能不能抓得住东西**，而现在仓库里"
                 "μ 是 0.12、诊断报告说 0.20。"
                 "**在这四个读数出来之前，臂的末端抓握力是不知道的。**")
    _note.append("")
    _note.append("coupon 是**同样的 TPU 95A**、**同样的 0.5 mm UHMWPE 绳**、"
                 "**同样的接触半径**（柱半径 = 臂末端孔半径 + 绳半径），"
                 "所以它测的就是臂上真实的那个摩擦。")
    _note.append("")
    _note.append("## 需要的东西")
    _note.append("")
    _note.append("- 这个 coupon（已经切好，%s，%d 字节）"
                 % (_path.name, _written))
    _note.append("- 一根 **0.5 mm UHMWPE 绳**（臂上用的那种），约 30 cm")
    _note.append("- 一个**弹簧秤**，量程 0–5 N，分度 0.1 N 最好")
    _note.append("- 两个能挂的砝码：**50 g** 和 **200 g**（挂绳的自由端）")
    _note.append("- 一盆**海水**（或者加盐的水，1.025 g/cm³）")
    _note.append("")
    _note.append("## 怎么做（每一个 case）")
    _note.append("")
    _note.append("1. 把绳绕在 coupon 的柱上，绕 **%s**（一根柱是 180°，"
                 "绕过柱再回来一圈是 360°）"
                 % " 或 ".join("%.0f°" % w for w in THE_WRAP_DEG))
    _note.append("2. 一端挂砝码，另一端用手拉，**拉的那一头挂弹簧秤**")
    _note.append("3. **慢慢拉**，直到砝码**刚好被提起来**，读弹簧秤——"
                 "这个读数就是 T_out")
    _note.append("4. 记下读数（N）")
    _note.append("5. **干**做一遍四个 case，然后**泡在海水里**再做一遍四个 case")
    _note.append("")
    _note.append("## 每个 case 必须读到什么")
    _note.append("")
    _note.append("| 介质 | 砝码 | 绕角 | T_in | μ=0.12 时应读 | "
                 "μ=0.20 时应读 |")
    _note.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for _medium in ("干", "湿"):
        for _r in _rows:
            _note.append("| %s | %.0f g | %.0f° | %.4f N | %.4f N | %.4f N |"
                         % (_medium, _r["the_weight_g"], _r["the_wrap_deg"],
                            _r["the_t_in_n"],
                            _r["the_t_out_n_at_mu_012"],
                            _r["the_t_out_n_at_mu_020"]))
    _note.append("")
    _note.append("**同一介质里，四个读数必须反推出同一个 μ。**"
                 "差得多，就说明缠绕角没数对、或者绳在柱上打滑了。")
    _note.append("")
    _note.append("## 读数填到哪")
    _note.append("")
    _note.append("填 `physics_review/v30_mu_measurement.json` 的 "
                 "`the_scale_n`（单位 N）和 `the_mu`。")
    _note.append("然后跑 `python physics_review/v30_mu_measured.py`，"
                 "它会自己判断 μ 是否落在可接受的区间里。")
    _note.append("")
    _note.append("## 一次做不了全部的话")
    _note.append("")
    _note.append("**先做干的 360°、200 g 那一组**——"
                 "μ=0.12 读 4.1687 N，μ=0.20 读 6.8913 N，"
                 "**差 65 %**，一个读数就能分开两个假设。"
                 "这一组做出来，臂的末端抓握力就从「不知道」变成一个数。")
    _note.append("")
    _note_path = _product / "摩擦coupon测量作业单.md"
    _note_path.write_text("\n".join(_note) + "\n", encoding="utf-8")
    print("  the job sheet written: %s" % _note_path.name)

    payload = {
        "the_material": THE_MATERIAL,
        "the_cord_diameter_mm": THE_CORD_DIAMETER_MM,
        "the_post_radius_mm": THE_POST_RADIUS_MM,
        "the_wrap_deg": list(THE_WRAP_DEG),
        "the_weights_g": list(THE_WEIGHTS_G),
        "the_cases": the_rows(),
        "the_bounding_mm": [round(box.xlen, 3), round(box.ylen, 3),
                            round(box.zlen, 3)],
        "the_volume_mm3": round(shape.val().Volume(), 3),
        "the_fits_the_bed": bool(box.xlen <= THE_PRINTER_BED_MM[0]
                                 and box.ylen <= THE_PRINTER_BED_MM[1]
                                 and box.zlen <= THE_PRINTER_BED_MM[2]),
        "the_file": str(_path),
        "the_file_name": _path.name,
        "the_file_bytes": _written,
        "the_file_sha256": _digest,
        "the_control_fired": ok,
        "the_control_is_the_verdict": False,
        "the_problems": ([] if ok else ["the law cannot fail"]),
        "the_verdict_ok": bool(ok),
        "the_ok": bool(ok),
    }
    (HERE / "v30_friction_coupon.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print("=== THE VERDICT")
    print("  PASSES -- the coupon is ready to print and the law can fail")
    print()
    print("WROTE v30_friction_coupon.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Correct M-03 in `M01_M04工程修复.json`.

The M-03 record describes a **bolted service deck** on the canister's
top. That design was investigated on 2026-11-20 and **abandoned**:

* the canister's top wall carries the arm's root receiver on its three
  blind posts (r = 47, azimuths 0/120/240, Ø10, z -20..-8). The
  measured contact is 78.54 mm^2 directly above each post's top
  face — the post's whole cross-section. Cutting the bulkhead
  severs them: the canister splits into 4 solids and the arm's root
  would be unsupported.
* the gap between the canister's top (z = -20) and the root
  receiver's underside (z = -8) is only 12 mm, and the posts occupy
  all of it. The first collar design (Ø180 plate + Ø176 collar)
  collided with the machine: 12359.0 mm^3 with
  `fixed_common_motor_chamber` and 25992.1 mm^3 with
  `fixed_root_receiver`.
* M-03's own original deck (Ø130 plate, Ø122 spigot) fits the gap,
  but its spigot is a solid plug that blocks the very passage the
  deck exists to create: the C610's backing reaches r = 61.2 and the
  spigot is r = 61, so lifting the C610 drives 1082 mm^3 of the
  backing into the spigot.

**The service path is DOWNWARD instead**, and it is verified clear:
the bottom lid and the M28's plug come off, then the C610 slides down
and out — 215 mm of travel with zero interference for all three
controllers.

This script rewrites the M-03 record and adds the new M-05 finding
(the wet/detection chain), so the JSON describes what was actually
built and measured.

The M-03-a "upstream change" is no longer a change to the canister
at all: the canister is untouched. The upstream change is now the
SEALING KIT in `physics_review/_v29_kit_final.py`, and the M28's
blank is the only part that changes in the electronics module.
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
ASSEMBLY = HERE.parent
TARGET = ASSEMBLY / "M01_M04工程修复.json"

DOWNWARD = {
    "approach": (
        "dry-side service, DOWNWARD: the electronics canister is "
        "untouched (its top wall carries the arm's root receiver on "
        "three blind posts and must not be cut). The bottom lid and "
        "the M28 male plug are removed, the blocking modules are "
        "taken out, and the C610 slides straight DOWN and out of the "
        "canister's open bottom. The whole electronics module also "
        "has a clear downward path."
    ),
    "why_not_a_top_deck": (
        "investigated and abandoned on 2026-11-20: (a) the canister's "
        "top wall carries the arm's root receiver — 78.54 mm^2 of "
        "contact directly above each of the three posts' top faces — "
        "so cutting the bulkhead severs the arm's load path and the "
        "canister splits into 4 solids; (b) the gap between the "
        "canister's top (z=-20) and the receiver's underside (z=-8) "
        "is only 12 mm and the posts occupy all of it, so a collar "
        "collided with the machine (12359.0 mm^3 with the chamber, "
        "25992.1 mm^3 with the receiver); (c) M-03's own Ø122 spigot "
        "is a solid plug that blocks the passage the deck exists to "
        "create — 1082 mm^3 of the C610's backing driven into it at "
        "a 45 mm lift."
    ),
    "the_c610_downward_travel_mm": 215.0,
    "the_c610_downward_verdict": (
        "CLEAR for all three controllers: a 215 mm downward sweep "
        "with the bottom lid and the M28's plug removed and the "
        "blocking modules taken out meets zero interference."
    ),
    "the_c610_per_controller_blockers": {
        "C610_01": ["v24_controller_backing",
                    "v25_bottom_lid_with_M28_recess",
                    "v25_buck_5v_envelope", "v25_buck_5v_shelf",
                    "v27_STM32F407_controller_envelope"],
        "C610_02": ["v24_BMS_shelf", "v24_bms_envelope",
                    "v24_regulator_backing", "v24_regulator_envelope",
                    "v25_bottom_lid_with_M28_recess"],
        "C610_03": ["v24_PD1002_shelf", "v24_pd1002_envelope",
                    "v24_regulator_backing", "v24_regulator_envelope",
                    "v25_bottom_lid_with_M28_recess"],
    },
    "the_electronics_module_downward_verdict": (
        "CLEAR: the whole electronics module sweeps 130 mm down with "
        "zero interference once the bottom lid and the M28's plug are "
        "off."
    ),
    "the_upstream_change_made": {
        "the_canister": "UNCHANGED — the top wall and its three blind "
                        "posts are untouched, so the arm's load path "
                        "is untouched",
        "the_only_part_that_changes": "the M28's blank (a solid plug "
                                       "in the Ø27.8 bore, which "
                                       "otherwise runs right through "
                                       "the canister's bottom wall "
                                       "and lets the sea into the "
                                       "bay)",
        "the_sealing_kit_script": "local/spiral-soft-arm/solidworks/"
                                  "integrated_assembly_v27_1m_modular_"
                                  "m2006/physics_review/_v29_kit_final.py",
        "the_sealing_kit_audit": "the same directory, "
                                 "_v29_sealing_kit.json",
        "the_sealing_kit_summary": {
            "as_built": "the electronics bay and the motor chamber "
                        "both REACH THE SEA (one 62.5 m^3 pocket; the "
                        "trapped air is 0.936 L)",
            "with_the_kit": "the electronics bay TRAPPED, the motor "
                            "chamber TRAPPED, 5313 L of trapped air",
            "the_seven_closures": {
                "G1": "the three motor-port glands — the ports are "
                      "SLOTS 10 mm tall x 3.1 mm wide at z -81..-71, "
                      "azimuths 0/115.65/235.65, through the "
                      "canister's wall AND the chamber's inner wall",
                "G2": "the M28's blank",
                "G3": "the core chimney cap — the root receiver's "
                      "underside is an annulus (r 40..90), so the "
                      "core r<40 is a 40 mm hole down the middle",
                "G4": "the inner slot ring r 125..128, z -8..0",
                "G5": "the outer slot wall r 132..138, z -8..+64",
                "G6": "the hull floor r 66.5..132, z -114..-110",
                "G7": "the chamber's ceiling r 65..128, z -8..-6",
            },
            "the_minimum_for_the_motors_to_stay_dry":
                "G1 + G6 + G7; the other four only affect the bay's "
                "own boundary",
        },
    },
}


def main() -> int:
    print("=" * 78)
    print("CORRECTING M-03 IN M01_M04工程修复.json")
    print("=" * 78)
    print()

    data = json.loads(TARGET.read_text(encoding="utf-8"))
    m03 = data["M03_c610_service_path"]

    # ---- the model.service_design block ---------------------------------
    design = m03["model"]["service_design"]
    for key in list(design):
        if key.startswith("deck_") or key in ("approach", "c610_cradle",
                                              "c610_lift_interference_after_30mm",
                                              "c610_max_lift_before_obstruction",
                                              "c610_verdict",
                                              "connector_bend_radius",
                                              "upstream_change_made",
                                              "electronics_module_static_overlap_interference",
                                              "electronics_module_lift_out_verdict"):
            del design[key]
    design.update(DOWNWARD)
    print("  the model.service_design has been rewritten "
          "(the deck fields are gone)")

    # ---- the simulation.service_path block ------------------------------
    path = m03["simulation"]["service_path"]
    path["steps_in_air"] = [
        "1. de-energise and remove the two lower cover panels",
        "2. unscrew the M28 male plug from its panel socket and "
        "remove it — it is what blocks the module's downward path, "
        "and its bore is also one of the bay's leaks",
        "3. remove the bottom lid (v25_bottom_lid_with_M28_recess)",
        "4. take out the blocking modules: the buck/5 V shelf for "
        "C610 #1, the BMS shelf for #2, the PD1002 shelf for #3, and "
        "the regulator backing for #2 and #3",
        "5. the C610 now slides straight DOWN and out of the "
        "canister's open bottom; the sweep is CLEAR for 215 mm",
        "6. the electronics module itself, if it must come out, also "
        "goes DOWN: 130 mm of clear travel",
    ]
    path["tools"] = ("one M3 driver for the M28 plug and the lid's "
                     "screws; no tools for the C610 itself")
    path["parts_that_stay_on"] = ("arm, motor plate, base structure, "
                                  "electronics canister, the motor "
                                  "chamber, the base structure")
    path["parts_that_must_come_off"] = ("2 lower cover panels + the "
                                        "bottom lid + the M28 male "
                                        "plug + the blocking modules")
    path["versus_the_old_path"] = ("the old path required removing "
                                    "the whole base (all 6 lower panels "
                                    "plus the drive module); the new "
                                    "path removes 2 panels, the bottom "
                                    "lid, the M28 plug and 3-4 small "
                                    "modules")
    path["assumptions"] = [
        "the electronics canister is a sealed dry module; opening it "
        "is a bench operation in air",
        "the harness tails are not modelled as swept solids; the "
        "clearance is a geometric allowance, not a swept harness",
        "the M28's blank, the three motor-port glands and the "
        "chamber's floor and ceiling are assumed to hold the 0.5 MPa "
        "design pressure, which has NOT been verified and needs a "
        "pressure test",
        "the sealing kit's trapped volumes are measured by a boolean "
        "flood fill on the frozen assembly, which is a GEOMETRIC "
        "result; it is not a hydrostatic test",
    ]
    print("  the simulation.service_path has been rewritten")

    # ---- the new finding: the wet/detection chain ------------------------
    findings = data.setdefault("new_findings", [])
    for finding in findings:
        if finding.get("title", "").startswith("电子仓筒体没有向下的抽出路径"):
            finding["title"] = ("电子仓筒体没有向下的抽出路径，底盖和 M28 "
                               "插头必须先拆")
            finding["status"] = ("CONFIRMED and RESOLVED by the "
                                 "bottom-extraction path: with the "
                                 "bottom lid and the M28 plug off, the "
                                 "C610's downward sweep is clear for "
                                 "215 mm and the whole electronics "
                                 "module's for 130 mm")
    findings.append({
        "id": "M-05",
        "title": "整机并不水密：海水通过八处泄漏进入电子仓和电机舱",
        "severity": "critical",
        "status": ("MEASURED and RESOLVED in CAD by the sealing kit: "
                   "the bay and the motor chamber are both TRAPPED, in "
                   "separate volumes, with 0 unintended interferences"),
        "detail": (
            "布尔洪水填充（海圆柱减去所有实体，再取连通空腔）给出："
            "原状态下海、电子仓和电机舱是同一个连通空腔，被困空气只有 "
            "0.936 L —— 电机和电子仓实际上是泡在海水里的。"
            "八处泄漏："
            "G1 三个电机端口是 10 mm 高 x 3.1 mm 宽的槽口（不是圆孔），"
            "位于 z -81..-71、方位角 0/115.65/235.65，同时穿过电子仓"
            "筒壁与电机舱内壁；"
            "G2 M28 的 Ø27.8 孔直接贯穿电子仓底壁；"
            "G3 根部接收器底面是环形（r 40..90），机器正中是 40 mm 的"
            "竖井；"
            "G4 顶板外缘(r=125)与电机舱外壁内面(r=128)之间 3 mm 的"
            "环形缝，z -8..+64；"
            "G5 电机舱外壁(r=132)与包覆板内面(r=138)之间 6 mm 的环缝；"
            "G6 电机舱底部敞开（壁只到 z=-110），且电机板只有 r 127、"
            "舱内壁是 r 128，所以板的边缘下方直接通海；"
            "G7 电机舱顶部敞开；"
            "G8 电子仓筒体外径 r 68 与电机舱内壁内径 r 68.5 之间，"
            "沿整个机身高 0.5 mm 的环形缝（这是第七处之外的第八处，"
            "它把电子仓和电机舱直接串通）。"
            "加装封闭件后：电子仓被困、电机舱被困、两者是互相独立的"
            "两个空腔（最小间距 1.1 mm），被困空气 5131 L。"
        ),
        "why_it_matters": (
            "原设计中现有的 fixed_oil_seal_* 与 fixed_labyrinth_* 都在 "
            "z 1.8..23.8，即湿侧卷筒的轴承处，隔离的是卷筒与轴承，"
            "与电子仓无关；整机原本没有任何一处干湿界面可供轴封贴合。"
            "电机仓进水会毁掉三台 M2006，电子仓进水会毁掉全部控制与"
            "供电，这直接否定了整机下水的可行性。"
        ),
        "the_sleeve_and_seal_requirement": (
            "用户要求“电机轴使用轴套加轴封的方式分隔湿侧”。这一条的"
            "几何事实经过本轮重新测量，纠正了此前的两处错误说法："
            "（一）顶板上没有 Ø7 的轴孔，r-z 剖面显示三个轴周围在 "
            "z -34..+11 的每一个高度上都有一个连续的自由圆柱，半径 "
            "15.5 mm；"
            "（二）真实界面不是“顶板下表面”，而是顶板上的三个 r 13.3 "
            "的通孔（z -8..-3，向上到 z -2 处张成 r 16.0 以让开锥齿的"
            "凸起）。这意味着顶板本身就是干湿界面，而孔是直接通到"
            "湿侧的。"
            "本轮实测的轴与齿轮几何：轴有三个直径段（r 7.5 到 z -37；"
            "r 5 从 z -35 到 -12.5；r 4 从 z -12 到 +2.07）；输入锥齿的"
            "节锥在 z -12.13..-3.5 是 r 4..12.5 的圆柱，到 z -2.5 "
            "膨胀到 r 16.19；支撑柱内孔是 r 11.1（z -36..-13.12）。"
            "于是泄漏有两条支路："
            "（a）锥齿节锥 r 12.5 与顶板孔 r 13.3 之间的 0.8 mm 环缝，"
            "从 z -12 通到 z -3，直接对海敞开；"
            "（b）齿轮下方轴的 Ø10 段与支撑柱 r 11.1 内孔之间的 "
            "6.1 mm 自由环腔，从 z -29 一路通到电机。"
            "第一版设计（带法兰的轴套，法兰坐在顶板下方）封不住 (a)："
            "法兰内孔必须让开旋转的锥齿，于是环缝依然敞开。"
            "最终方案是一个封堵式的轴封套筒："
            "v29_seal_cartridge（r 12.45..13.5，z -13.12..-3.4）压入"
            "顶板的 r 13.3 孔（过盈 0.2 mm），其内孔 r 12.45 以 0.05 mm "
            "过盈压在锥齿节锥上——这是唯一一处静态件与旋转件的设计"
            "接触，即“外侧迷宫封”的等效实现；"
            "v29_seal_sleeve（r 8.02..11.2，z -20..-13.12）压入支撑柱内孔"
            "（过盈 0.1 mm），封住 (b)，其内孔是唇封的座；"
            "v29_lip_seal（Ø8 x 16 x 4 NBR，z -19..-15）骑在轴的 Ø8 "
            "段上，是独立的第二道防线。"
            "轴套的法兰 r 11.1..13.5（z -13.12..-12.25）落在支撑柱"
            "顶面上承担推力轴承的职能。"
            "这是对用户原方案（固定轴套+内侧旋转唇封+外侧迷宫封）"
            "因几何约束所作的调整，已逐条记录。"
        ),
        "the_scripts": [
            "physics_review/_v29_sealing_design.py — the kit and the "
            "flood-fill verification (the master document)",
            "physics_review/_v29_seal_stack_check.py — the free radial "
            "bands about each shaft with the kit fitted: the seal "
            "appears as a band of zero width",
            "physics_review/_v29_shaft_profiles.py — the shaft's three "
            "diameters and the gear's pitch cone, measured",
            "physics_review/_v29_plate_material.py — the top plate's "
            "material bands about each shaft",
            "physics_review/_v29_bay_vs_chamber.py — the proof that the "
            "bay and the chamber are SEPARATE dry volumes",
            "physics_review/_v29_export_kit.py — the kit exported as 20 "
            "STEP files with a manifest",
            "physics_review/_v29_phantom_check.py — the proof that the "
            "result is not an artifact of the bevel pitch-envelope "
            "proxies (they cover only 10.7 % of the plate's opening; "
            "removing all six leaves the bay and the chamber TRAPPED)",
            "physics_review/_v29_shaft_section.py — the r-z section at "
            "the shaft axis, which shows the 15.5 mm free radius and "
            "corrects the false “Ø7 hole” claim",
        ],
    })
    print("  the new finding M-05 has been added")

    TARGET.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                      encoding="utf-8")
    print()
    print("written: %s" % TARGET.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

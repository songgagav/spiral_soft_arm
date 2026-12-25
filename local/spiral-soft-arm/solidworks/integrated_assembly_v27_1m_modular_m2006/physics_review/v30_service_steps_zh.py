"""THE **SERVICE **SEQUENCES' **CHINESE** *** *** *** *** ***.

WHAT THIS IS
------------
The assembly audit states its three service sequences in English, which
is right for a machine-readable audit and wrong for a document a
technician reads at the bench. This is the translation.

THE RULE
--------
*** AND *** **EVERY **STEP **MUST **HAVE **A **TRANSLATION** *** *** *** *** *** --
*** **AND **A **STEP **WITHOUT **ONE **MUST **BE **REFUSED, **NOT **PRINTED
*** **IN **ENGLISH** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[every-check-must-carry-its-own-verdict]] *** *** *** *** ***.

*** AND *** **THE **ORIGINAL **WORDING **IS **KEPT** *** *** *** *** *** -- *** **EVERY
*** **STEP **IS **PRINTED **WITH **ITS **ENGLISH **SOURCE **IN **PARENTHESES**,
*** **SO **THE **DOCUMENT **CAN **BE **CHECKED **AGAINST **THE **AUDIT**
*** *** *** *** ***.
"""
from __future__ import annotations

THE_STEPS = {
    # ---------- THE ARM MODULE ---------- *** *** *** *** ***
    "deenergize_all_power_sources_and_unload_tendons":
        "断所有电源并卸载拉索张力",
    "release_and_remove_three_tendon_terminals_adjusters_and_retentions":
        "松开并取下三个拉索端头的调张件与二次保持件",
    "remove_fixed_hexagonal_root_guard":
        "拆下六边形根部护罩",
    "remove_six_root_M5_fasteners":
        "拆下 6 个根部 M5 紧固件",
    "translate_entire_arm_module_along_positive_z":
        "**沿 +Z 拔出整根臂体模块**",

    # ---------- THE DRIVE MODULE ---------- *** *** *** *** ***
    "remove_24_M3_lower_cover_fasteners":
        "拆下 24 个 M3 下服务板紧固件",
    "remove_fixed_cover_lower_panel_01":
        "拆下第 1 片下服务板",
    "remove_fixed_cover_lower_panel_02":
        "拆下第 2 片下服务板",
    "remove_fixed_cover_lower_panel_03":
        "拆下第 3 片下服务板",
    "remove_fixed_cover_lower_panel_04":
        "拆下第 4 片下服务板",
    "remove_fixed_cover_lower_panel_05":
        "拆下第 5 片下服务板",
    "remove_fixed_cover_lower_panel_06":
        "拆下第 6 片下服务板",
    "disconnect_motor_harnesses":
        "**拔掉三个电机的线束**",
    "remove_three_motor_cross_pins":
        "拔出三个电机横销（Ø6）",
    "translate_plate_downward_to_withdraw_D6_shafts":
        "**向下平移电机底板，抽出 Ø6 输出轴**",

    # ---------- THE SPOOL ---------- *** *** *** *** ***
    "deenergize_system_and_unload_the_selected_tendon":
        "断电并卸载该路拉索的张力",
    "detach_and_unwind_the_tendon_from_the_spool":
        "**把拉索从线盘上退绕下来**",
    "withdraw_the_radial_spool_drive_pin":
        "拔出径向驱动销（Ø2.5）",
    "remove_the_spool_retaining_ring":
        "取下线盘卡簧（外径 Ø16）",
    "remove_the_outboard_6900_bearing_labyrinth_and_oil_seal_from_the_cartridge":
        "取下卡匣外侧的 6900 轴承、迷宫与油封",
    "remove_two_M2_5_output_support_cartridge_screws":
        "拆下输出支撑卡匣的 2 个 M2.5 螺钉",
    "withdraw_the_output_support_cartridge_32_mm_along_the_positive_spool_axis":
        "**沿 +Z 抽出输出支撑卡匣 32 mm**",
    "slide_the_wet_spool_32_mm_through_the_fixed_support_land_tunnel":
        "**沿轴向把湿侧线盘滑出固定支撑台 32 mm**",
}


def the_step(text):
    """ONE **STEP **IN **CHINESE**, *** **AND **THE **REFUSAL **OF **AN
    *** **UNTRANSLATED **ONE** *** *** *** *** ***.
    """
    if text not in THE_STEPS:
        raise KeyError(
            "the service step %r has no Chinese translation -- a document "
            "that prints one in English is half in a language the "
            "technician cannot use" % text)
    return THE_STEPS[text]


def the_steps(sequence):
    """A **WHOLE **SEQUENCE**, *** **IN **CHINESE** *** *** *** *** ***.
    """
    return [(the_step(text), text) for text in sequence]


THE_COMPONENTS = {
    "arm_capture_sleeve": "臂体捕获套",
    "arm_register": "臂体寄存器",
    "arm_root_backing": "臂根背板",
    "arm_root_flange": "臂根法兰",
    "arm_module_arm_segment_01": "臂体第 1 段",
    "arm_module_arm_segment_02": "臂体第 2 段",
    "v25_bottom_lid_with_M28_recess": "带 M28 沉口的舱底盖",
    "v24_BMS_shelf": "BMS 搁板",
    "v24_bms_envelope": "BMS 外形",
    "v24_PD1002_shelf": "PD1002 搁板",
    "v24_pd1002_envelope": "PD1002 外形",
    "v24_regulator_backing": "稳压背板",
    "v24_regulator_envelope": "稳压模块外形",
    "v24_central_electronics_canister": "电子仓罐体",
    "v24_UPS_backing": "UPS 背板",
    "v24_ups_envelope": "UPS 外形",
    "v24_ideal_diode_envelope": "理想二极管外形",
    "v24_ideal_diode_shelf": "理想二极管搁板",
    "v24_buck_5v_envelope": "5V 降压外形",
    "v24_buck_5v_shelf": "5V 降压搁板",
    "v24_21700_cell_1": "21700 电芯 1",
    "v24_21700_cell_2": "21700 电芯 2",
    "v24_21700_cell_3": "21700 电芯 3",
    "v24_21700_cell_4": "21700 电芯 4",
    "v24_4S_cell_carrier": "4S 电池架",
    "v24_M12_USB_C_inside_stem_proxy": "M12 USB-C 内侧柱",
    "v24_controller_backing": "STM32 载板",
    "v27_STM32F407_controller_envelope": "STM32F407 控制器外形",
    "v25_M28_panel_socket_assembly": "M28 面板插座",
    "v25_M28_male_plug_envelope": "M28 公插头",
    "fixed_root_receiver": "根部接收座",
    "fixed_common_motor_chamber": "共用电机舱",
    "fixed_root_guard_hex": "六边形根部护罩",
    "removable_motor_plate": "电机模块安装板",
    # *** AND (2026-12-18) *** **THE **ONES **THAT **ARE **NOT **INDEXED
    # *** **FAMILIES** *** *** *** *** ***.
    "fixed_top_plate": "顶板",
    "fixed_motor_chamber_nut_bosses": "电机舱螺母凸台",
    "fixed_drive_plate_register_seat": "驱动板定位座",
    "v30_merge_floor_ring": "合并底环",
    "v24_M12_USB_C_outside_flange_proxy": "M12 USB-C 外侧法兰",
    "v25_buck_5v_envelope": "5V 降压模块",
    "v25_buck_5v_shelf": "5V 降压模块搁板",
    # *** AND *** **THE **SEALING **KIT's **PARTS **ARE **NAMED **TOO** *** *** *** *** *** --
    # *** **THE **DOCUMENT **TALKS **ABOUT **THEM **BY **NAME** *** *** *** *** ***.
    "G1 the motor-port glands": "电机端口压盖（G1）",
    "G2 the M28's blank": "M28 堵头（G2）",
    "G3 the core chimney cap": "核心烟囱盖（G3）",
    "G4 the inner land ring": "内槽环（G4）",
    "G5 the outer land wall": "外槽壁（G5）",
    "G6 the hull floor": "舱底检修盖板（G6）",
    "G7 the chamber top cap": "舱顶盖（G7）",
}


# *** AND *** **THE **INDEXED **FAMILIES** *** *** *** *** *** -- *** **AND
# *** **THEIR **NAMES **ARE **A **LAW**, *** **NOT **A **LIST** *** *** *** *** *** --
# *** **A **LIST **OF **THIRTY **STRINGS **THAT **A **PART **NUMBER **CHANGE
# *** **WOULD **SILENTLY **INVALIDATE** *** *** *** *** ***.
THE_FAMILIES = (
    ("arm_dovetail_lock_", "燕尾榫锁"),
    ("arm_terminal_adjustment_", "拉索端头调张件"),
    ("arm_terminal_secondary_retention_", "拉索端头二次保持件"),
    ("arm_tip_tendon_anchor_", "梢部拉索锚点"),
    # *** AND (2026-12-18) *** **THE **DRIVE **MODULE **AND **THE
    # *** **SPOOL's **OUTBOARD **PARTS** *** **ARE **INDEXED
    # *** **FAMILIES**, *** **AND **THEY **NEED **NAMES **TOO** *** *** *** *** ***.
    # *** AND *** **THEY **SHOWED **UP **IN **THE **DOCUMENT **WHEN **THE
    # *** **DRIVE **MODULE **WAS **ADDED **TO **THE **BAY's **WITHDRAWAL
    # *** **CHECK** *** **-- **AND **THE **CHECK **REFUSED **TO **PRINT
    # *** **A **RAW **PART **IDENTIFIER** *** *** *** *** ***.
    ("removable_motor_cradle_", "电机托架"),
    ("removable_motor_", "M3508 电机"),
    ("removable_motor_cross_pin_", "电机横销"),
    ("removable_plate_dowel_", "电机模块定位销"),
    ("fixed_bearing_outer_", "输出轴承外圈"),
    ("fixed_bearing_inner_", "输出轴承内圈"),
    ("fixed_input_bearing_1_", "输入轴承座 1"),
    ("fixed_input_bearing_2_", "输入轴承座 2"),
    ("fixed_oil_seal_outboard_", "输出端油封"),
    ("fixed_oil_seal_drive_side_", "输入端油封"),
    ("fixed_labyrinth_outboard_", "输出端迷宫密封"),
    ("fixed_labyrinth_drive_side_", "输入端迷宫密封"),
    ("fixed_spool_retainer_", "卷盘压环"),
    ("fixed_spool_drive_pin_", "卷盘驱动销"),
    ("fixed_output_support_cartridge_screw_", "输出轴承座螺钉"),
    ("fixed_output_support_cartridge_", "输出轴承座"),
    ("fixed_output_support_land_", "输出轴承座台肩"),
    ("fixed_output_shaft_", "输出轴"),
    ("fixed_shaft_", "电机轴"),
    ("fixed_input_support_post_", "输入轴承立柱"),
    ("fixed_wet_spool_", "湿卷盘"),
    ("fixed_root_dowel_", "根部定位销"),
    ("fixed_drive_plate_dowel_socket_", "驱动板销孔"),
    ("fixed_cover_upper_panel_", "上盖板"),
    ("fixed_cover_lower_panel_", "下盖板"),
    ("fixed_bevel_pod_", "倒角凸台"),
    ("fixed_bevel_input_envelope_", "输入端倒角包络"),
    ("fixed_bevel_output_envelope_", "输出端倒角包络"),
)


def the_component(name):
    """A **COMPONENT's **NAME **IN **CHINESE**, *** **AND **THE **REFUSAL
    *** **OF **AN **UNKNOWN **ONE** *** *** *** *** ***.
    """
    if name in THE_COMPONENTS:
        return THE_COMPONENTS[name]
    # *** AND *** **AN **INDEXED **FAMILY** *** *** *** *** ***.
    for prefix, label in THE_FAMILIES:
        if name.startswith(prefix) and name[len(prefix):].isdigit():
            return "%s %s" % (label, name[len(prefix):])
    # *** AND (2026-12-18) *** **A **SCREW's **NAME **CARRIES **TWO
    # *** **INDICES** (*** THE **AXIS **AND **THE **SCREW ***), *** **SO
    # *** **IT **IS **NOT **A **PLAIN **DIGIT **SUFFIX** *** *** *** *** ***.
    if name.startswith("fixed_output_support_cartridge_screw_"):
        return "输出轴承座螺钉 %s" % name[len("fixed_output_support_cartridge_screw_"):]
    if name == "arm_tendon_terminals":
        return "拉索端头座"
    # *** AND *** **A **BOARD-CARRIER **PLATE **IS **NAMED **BY **THE
    # *** **CANDIDATE**, *** **SO **THE **INDEX **IS **KEPT** *** *** *** *** ***.
    for prefix in ("v27_C610_controller_", "v30_C620_controller_"):
        if name.startswith(prefix) and name.endswith("_backing"):
            # *** AND *** **THE **INDEX **IS **THE **TWO **DIGITS **BEFORE
            # *** **_backing**, *** **AND **NOT **AN **OFFSET **INTO **THE
            # *** **PREFIX** *** *** *** *** ***.
            return "电调载板 %s" % name[:-len("_backing")].rsplit("_", 1)[-1]
        if name.startswith(prefix) and name.endswith("_envelope"):
            # *** AND (2026-12-18) *** **AND **THE **ENVELOPE **TOO** *** *** *** *** ***.
            return "电调模块 %s" % name[:-len("_envelope")].rsplit("_", 1)[-1]
    raise KeyError(
        "the component %r has no Chinese name -- the document must not "
        "print a raw part identifier where a technician has to read it"
        % name)

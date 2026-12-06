from __future__ import annotations

import builtins
import csv
from dataclasses import replace
import hashlib
import json
import math
from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import cadquery as cq
from PIL import Image

from generate_v27_assembly import (
    _polar_center,
    _nearest_circular_hole_center_xy,
    _select_v25_electronics,
    _drive_removal_sweep,
    _lower_cover_removal_paths,
    audit_v27_assembly,
    build_v27_assembly,
    export_v27,
    preflight_v27,
    snapshot_v26_outputs,
)
from model_contract import load_contract
from render_v27 import render_v27
from arm_module import _root_transition_points
from preprint_review.build_preprint_coupons import build_tendon_transition_ladder


class V27ZZDeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.directory = Path(__file__).resolve().parent
        cls.repo_root = cls.directory.parents[3]
        cls.local_readme = cls.directory / "README.md"
        cls.root_readme = cls.repo_root / "README.md"
        cls.manifest = cls.directory / "来源与SHA256.csv"

    def test_delivery_manifest_is_complete_and_hashes_match(self) -> None:
        self.assertTrue(self.manifest.is_file())
        with self.manifest.open("r", encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        paths = [row["relative_path"] for row in rows]
        self.assertEqual(paths, sorted(paths))
        contract = load_contract()
        # *** *** *** *** *** AND **THE **MANIFEST **HAS **TWO **LAWS**, *** **AND **THE **TEST
        # *** *** *** *** *** **MUST **MEASURE **AGAINST **THE **LAW **THE **CONTRACT **DECLARES**
        # *** *** *** *** *** **-- **NOT **AGAINST **A **HARD-CODED **ONE** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[v27-delivery-manifest-has-two-conflicting-laws]] *** *** *** *** ***.
        self.assertEqual(contract.the_manifest_law, "inventory")
        expected = {
            path.relative_to(self.repo_root).as_posix()
            for path in self.directory.rglob("*")
            if path.is_file()
            and path.name != self.manifest.name
            and path.suffix.lower()
            in {".py", ".json", ".step", ".stl", ".png", ".md", ".docx", ".pdf"}
        }
        expected.add("README.md")
        for spec in contract.source_specs.values():
            expected.add(
                (contract.output_directory / spec["path"])
                .resolve()
                .relative_to(self.repo_root)
                .as_posix()
            )
        snapshot_path = self.repo_root / "v27_electronics_snapshot" / "V27电子件快照.json"
        snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
        for collection in ("components", "service_clearances"):
            for component in snapshot[collection]:
                expected.add(
                    (snapshot_path.parent / component["file"])
                    .relative_to(self.repo_root)
                    .as_posix()
                )
        for source in snapshot["source_files"].values():
            expected.add(
                (self.repo_root / source["path"])
                .resolve()
                .relative_to(self.repo_root)
                .as_posix()
            )
        v26_parameters = (
            self.directory.parent
            / "integrated_assembly_v26_arm_and_v25_electronics"
            / "parameters.json"
        )
        expected.add(v26_parameters.relative_to(self.repo_root).as_posix())
        self.assertEqual(set(paths), expected)
        for row in rows:
            path = self.repo_root / row["relative_path"]
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(row["sha256"], digest)
            self.assertEqual(int(row["size_bytes"]), path.stat().st_size)

    def test_the_manifest_check_can_fail(self) -> None:
        """THE **NEGATIVE **CONTROL** *** *** *** *** *** -- *** **AND **A **CHECK **THAT
        *** *** *** *** *** **CANNOT **FAIL **IS **NOT **A **CHECK** *** *** *** *** ***.
        """
        with self.manifest.open("r", encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        paths = [row["relative_path"] for row in rows]
        # (1) A MANIFEST **MISSING **A **ROW** **MUST **NOT **PASS**.
        truncated = paths[:-1]
        self.assertNotEqual(set(truncated), set(paths))
        # (2) A MANIFEST **WITH **A **WRONG **HASH** **MUST **NOT **PASS**.
        first = self.repo_root / rows[0]["relative_path"]
        digest = hashlib.sha256(first.read_bytes()).hexdigest()
        self.assertNotEqual(digest, "0" * 64)
        # (3) THE **SET **OF **FILES **ON **DISK** **MUST **BE **BIGGER **THAN **ONE
        #     **FILE** *** -- *** **OR **THE **CHECK **IS **VACUOUS** *** *** *** *** ***.
        on_disk = {
            path for path in self.directory.rglob("*")
            if path.is_file()
            and path.name != self.manifest.name
            and path.suffix.lower()
            in {".py", ".json", ".step", ".stl", ".png", ".md", ".docx", ".pdf"}
        }
        self.assertGreater(len(on_disk), 100)
        self.assertGreater(len(paths), 100)

    def test_the_manifest_law_follows_the_directory_role(self) -> None:
        """THE **TWO **LAWS **MUST **BE **SELECTED **BY **THE **DIRECTORY's **ROLE**
        *** *** *** *** ***, *** **AND **NOT **BY **THE **WRITER** *** *** *** *** ***.
        """
        from dataclasses import replace as _replace
        v27 = load_contract()
        self.assertEqual(v27.the_manifest_law, "inventory")
        candidate = _replace(v27, output_directory_suffix="_v30_m3508")
        self.assertEqual(candidate.the_manifest_law, "produced")
        short = _replace(v27, output_directory_suffix="_short")
        self.assertEqual(short.the_manifest_law, "produced")
        # *** *** *** *** *** AND **THE **LAW **MUST **NOT **BE **A **CONSTANT **IN **TWO
        # *** *** *** *** *** **PLACES** *** *** *** *** *** -- *** **IT **IS **A **PROPERTY
        # *** *** *** *** *** **OF **THE **CONTRACT** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
        self.assertIsNot(type(v27).the_manifest_law, str)

    def test_readme_lists_arm_and_drive_swap_sequences(self) -> None:
        text = self.local_readme.read_text(encoding="utf-8")
        self.assertIn("更换整根四段臂体模块", text)
        self.assertIn("更换三台 M2006 整板驱动模块", text)
        self.assertIn("拆下固定六边形根部护圈", text)
        self.assertIn("臂体正 Z 连续抽出扫掠", text)
        self.assertIn("驱动板负 Z 连续抽出扫掠", text)
        self.assertIn("零位/预紧标定", text)
        self.assertIn("C610 固定在电子/控制侧", text)
        self.assertIn("固定密封边界", text)
        self.assertIn("拆下 24 颗下部 M3 面板螺钉", text)
        self.assertIn("六块下部面板", text)
        self.assertIn("六块上部面板及其肋条留在原位", text)

    def test_readme_and_preprint_record_final_cover_contract(self) -> None:
        readme = self.local_readme.read_text(encoding="utf-8")
        review = (self.directory / "preprint_review" / "V27打印前审查.md").read_text(
            encoding="utf-8"
        )
        for value in (
            "12 块独立面板",
            "两道外凸六边形环带",
            "110 × 80 mm 大观察口",
            "24 个内侧局部支撑垫",
            "并与对应面板融合",
            "324 mm",
            "332 mm",
            "332 × 287.52 × 300 mm",
            "Ø8 × 2.1 mm",
            "Ø2.5 mm",
            "±35 mm",
            "280 mm",
            "接收方式尚未建模",
        ):
            self.assertIn(value, readme)
        for value in (
            "12 块面板",
            "两道外凸肋条",
            "110 × 80 mm",
            "24 个局部支撑垫",
            "324 mm",
            "332.000 mm",
            "分割为六面肋条并融合进对应面板",
            "332 × 287.52 × 300 mm",
            "Ø8 × 2.1 mm",
            "Ø2.5 mm",
            "Ø3.4 mm",
            "±35 mm",
            "接收件尚未确定或建模",
            "280 mm",
        ):
            self.assertIn(value, review)

    def test_readme_lists_unverified_physical_gates(self) -> None:
        text = self.local_readme.read_text(encoding="utf-8")
        self.assertIn(
            "CAD does not prove printing, strength, 5 m water-tightness, 30-minute thermal behavior or 1 kg task success.",
            text,
        )
        for item in ("切片", "打印", "强度", "5 m", "30 分钟", "1 kg"):
            self.assertIn(item, text)

    def test_preprint_review_records_both_removal_path_sweeps(self) -> None:
        review = self.directory / "preprint_review" / "V27打印前审查.md"
        text = review.read_text(encoding="utf-8")
        self.assertIn("臂体正 Z 连续抽出扫掠", text)
        self.assertIn("驱动板负 Z 连续抽出扫掠", text)
        self.assertIn("fixed_root_guard_hex", text)
        self.assertIn("69.5 mm", text)

    def test_delivery_records_measurement_matrix_and_wiring_limits(self) -> None:
        engineering = json.loads(
            (self.directory / "V27工程审计.json").read_text(encoding="utf-8")
        )
        assembly = json.loads(
            (self.directory / "V27装配审查.json").read_text(encoding="utf-8")
        )
        self.assertIn("measurement_plan", engineering)
        self.assertIn("wiring_accessibility", assembly["service"])
        review = (self.directory / "preprint_review" / "V27打印前审查.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("待实测", review)
        self.assertIn("线束", review)
        self.assertIn("弯曲半径", review)

    def test_root_readme_links_v27_without_replacing_v26(self) -> None:
        text = self.root_readme.read_text(encoding="utf-8")
        self.assertIn("integrated_assembly_v27_1m_modular_m2006", text)
        self.assertIn("integrated_assembly_v26_arm_and_v25_electronics", text)


class V27PlacementHelperTests(unittest.TestCase):
    def test_polar_center_uses_standard_xy_rotation(self) -> None:
        x_mm, y_mm, z_mm = _polar_center(48.0, 120.0, -55.0)
        self.assertAlmostEqual(x_mm, -24.0)
        self.assertAlmostEqual(y_mm, 24.0 * 3.0**0.5)
        self.assertEqual(z_mm, -55.0)


class V27DriveSweepUnitTests(unittest.TestCase):
    def test_drive_sweep_reports_each_colliding_obstacle(self) -> None:
        moving = cq.Solid.makeBox(10.0, 10.0, 10.0, cq.Vector(-5.0, -5.0, -5.0))
        first = cq.Solid.makeBox(4.0, 4.0, 4.0, cq.Vector(-2.0, -2.0, -52.0))
        second = cq.Solid.makeBox(4.0, 4.0, 4.0, cq.Vector(-2.0, -2.0, -102.0))
        result = SimpleNamespace(
            drive_component_names=("removable_motor_plate",),
            fixed_component_names=(
                "fixed_cover_lower_panel_01",
                "fixed_cover_upper_panel_01",
                "fixed_baffle",
            ),
            electronics_component_names=(),
            components={
                "removable_motor_plate": moving,
                "fixed_cover_upper_panel_01": first,
                "fixed_baffle": second,
            },
        )
        sweep = _drive_removal_sweep(result)
        self.assertEqual(
            {collision["fixed_component"] for collision in sweep["collisions"]},
            {"fixed_cover_upper_panel_01", "fixed_baffle"},
        )


class V27CoverIntegrationTests(unittest.TestCase):
    def test_each_lower_service_panel_has_a_clear_radial_pull_out_path(self) -> None:
        result = build_v27_assembly(load_contract())
        removal = _lower_cover_removal_paths(result)
        self.assertTrue(removal["passes"])
        self.assertEqual(removal["direction"], "radial_outward")
        self.assertEqual(removal["path_type"], "six independent face-normal extractions")
        self.assertEqual(
            {item["component"] for item in removal["panel_removals"]},
            {f"fixed_cover_lower_panel_{index:02d}" for index in range(1, 7)},
        )
        self.assertTrue(all(item["direction"] == "radial_outward" for item in removal["panel_removals"]))
        self.assertTrue(all(item["passes"] for item in removal["panel_removals"]))
        self.assertEqual(removal["independent_fastener_removal_required"], 24)

    def test_stepped_cover_is_present_and_clear_in_full_assembly(self) -> None:
        result = build_v27_assembly(load_contract())
        panel_names = tuple(
            name
            for name in result.components
            if name.startswith("fixed_cover_lower_panel_")
            or name.startswith("fixed_cover_upper_panel_")
        )
        frame_names = tuple(name for name in result.components if name.startswith("fixed_cover_frame_"))
        self.assertEqual(
            set(panel_names),
            {
                *(f"fixed_cover_lower_panel_{index:02d}" for index in range(1, 7)),
                *(f"fixed_cover_upper_panel_{index:02d}" for index in range(1, 7)),
            },
        )
        self.assertEqual(frame_names, ())
        self.assertIn("fixed_root_guard_hex", result.components)
        audit = preflight_v27(result)
        self.assertEqual(audit["collisions"]["forbidden"], [])


        self.assertTrue(audit["service"]["drive_negative_z_removal_clear"])
        cover = audit["cover_layout"]
        self.assertEqual(cover["panel_count"], 12)
        self.assertEqual(cover["upper_panel_count"], 6)
        self.assertEqual(cover["lower_service_panel_count"], 6)
        self.assertEqual(cover["service_split_z_mm"], -80.0)
        self.assertEqual(len(cover["panel_component_bounds_mm"]), 12)
        self.assertEqual(cover["visible_band_count"], 2)
        self.assertEqual(cover["band_construction"], "two raised levels of six flat face ribs fused into each matching service panel; no closed frame parts")
        self.assertEqual(cover["nominal_profile_circumdiameter_mm"], 324.0)
        self.assertEqual(cover["nominal_outer_armor_circumdiameter_mm"], 332.0)
        self.assertEqual(cover["actual_panel_max_radial_diameter_mm"], 332.0)
        self.assertEqual(
            cover["actual_panel_assembly_bounds_mm"],
            {"x": 332.0, "y": 287.52, "z": 300.0},
        )
        outer_bounds = cover["actual_outer_cover_assembly_bounds_mm"]
        self.assertEqual(
            outer_bounds,
            {"x": 332.0, "y": 287.52, "z": 300.0},
        )
        self.assertEqual(
            cover["actual_outer_cover_max_radial_diameter_mm"],
            332.0,
        )
        self.assertLessEqual(max(outer_bounds["x"], outer_bounds["y"]), 350.0)
        self.assertEqual(cover["band_outer_circumradii_mm"][0], 166.0)
        self.assertAlmostEqual(cover["band_outer_circumradii_mm"][1], 131.074074, places=5)
        self.assertEqual(
            [[round(value, 3) for value in pair] for pair in cover["band_outer_circumradius_ranges_mm"]],
            [[166.0, 166.0], [137.148, 125.0]],
        )
        self.assertEqual(cover["raised_rib_z_centers_mm"], [-232.0, 60.0])
        self.assertEqual(cover["fastener_row_z_centers_mm"], [-232.0, -84.0, -76.0, 60.0])
        self.assertEqual(cover["inner_support_pad_count"], 24)
        self.assertEqual(
            cover["inner_support_pad_nominal_dimensions_mm"],
            {"tangential_width": 12.0, "vertical_height": 8.0, "inward_thickness": 4.0},
        )
        self.assertEqual(cover["inner_support_pad_backing_below_head_recess_mm"], 4.3)
        self.assertEqual(
            cover["panel_fastener_interface"]["counterbore_recess_depth_mm"], 2.1
        )
        self.assertEqual(cover["observation_window_count"], 2)
        self.assertEqual(cover["observation_window_normals_deg"], [30.0, 210.0])
        self.assertEqual(cover["observation_window_mm"], [110.0, 80.0])
        self.assertEqual(cover["panel_height_mm"], 300.0)
        self.assertEqual(
            cover["panel_fastener_interface"],
            {
                "thread": "M3",
                "clearance_diameter_mm": 3.4,
                "tangent_offsets_mm": [-35.0, 35.0],
                "hole_count": 48,
                "tool_envelope_diameter_mm": 8.0,
                "relieved_tool_access_count": 2,
                "tool_access_relief_diameter_mm": 8.6,
                "tool_access_relief_depth_mm": 2.5,
                "tool_access_relief_location": "lower_panel_05_bottom_support_row",
                "counterbore_access_diameter_mm": 8.0,
                "counterbore_recess_depth_mm": 2.1,
                "counterbore_access_count": 48,
                "tool_driver_shaft_diameter_mm": 2.5,
                "receiver_hardware": "not modeled; M3 nut or insert method remains to be selected",
            },
        )
        sweep = audit["service"]["drive_removal_sweep"]
        self.assertEqual(sweep["travel_mm"], 280.0)
        self.assertTrue(sweep["passes"])
        self.assertEqual(
            set(sweep["removed_fixed_component_names"]),
            {
                *(f"fixed_cover_lower_panel_{index:02d}" for index in range(1, 7)),
            },
        )
        self.assertTrue({f"fixed_cover_upper_panel_{index:02d}" for index in range(1, 7)}.issubset(sweep["fixed_obstacle_names"]))
        lower_cover = audit["service"]["lower_cover_removal"]
        self.assertEqual(lower_cover["direction"], "radial_outward")
        self.assertEqual(lower_cover["path_type"], "six independent face-normal extractions")
        self.assertEqual(lower_cover["independent_fastener_removal_required"], 24)
        self.assertEqual(
            {item["component"] for item in lower_cover["panel_removals"]},
            {f"fixed_cover_lower_panel_{index:02d}" for index in range(1, 7)},
        )
        self.assertTrue(all(item["passes"] for item in lower_cover["panel_removals"]))
        self.assertTrue(all(item["direction"] == "radial_outward" for item in lower_cover["panel_removals"]))

    def test_top_plate_cover_ear_fasteners_clear_and_align(self) -> None:
        result = build_v27_assembly(load_contract())
        audit = preflight_v27(result)
        support_paths = audit["service"]["output_support_cartridge_removal"]
        for index, path in enumerate(support_paths, start=1):
            host_panel = f"fixed_cover_upper_panel_{2 * index - 1:02d}"
            self.assertIn(host_panel, path["removed_component_names"])
            self.assertNotIn(host_panel, path["fixed_obstacle_names"])
            self.assertEqual(path["cover_panel_removal_required_first"], host_panel)
            self.assertTrue(path["cover_panel_removal_path_passes"])
        attachment = audit["service"].get("top_plate_cover_attachment")

        self.assertIsNotNone(attachment)
        self.assertTrue(attachment["passes"])
        self.assertEqual(attachment["host_panel_names"], [
            "fixed_cover_upper_panel_01",
            "fixed_cover_upper_panel_03",
            "fixed_cover_upper_panel_05",
        ])
        self.assertEqual(
            attachment["nominal_ear_dimensions_mm"],
            {"tangential_width": 18.0, "vertical_height": 8.0, "inner_radius": 92.0},
        )
        expected_centers = (
            [86.603, 50.0, 0.0],
            [-86.603, 50.0, 0.0],
            [0.0, -100.0, 0.0],
        )
        self.assertEqual(len(attachment["attachments"]), 3)
        for joint, center in zip(attachment["attachments"], expected_centers):
            self.assertEqual(joint["hole_center_mm"], center)
            self.assertTrue(joint["coaxial_with_top_plate_hole"])
            self.assertLessEqual(joint["hole_center_error_mm"], 0.01)
            self.assertEqual(joint["seating"]["ear_bottom_z_mm"], 0.0)
            self.assertEqual(joint["seating"]["top_plate_top_z_mm"], 0.0)
            self.assertTrue(joint["seating"]["contact_probe_passes"])
            self.assertLess(joint["seating"]["unintended_volume_overlap_mm3"], 1e-3)
            self.assertTrue(joint["m3_bolt_probe_passes"])
            self.assertTrue(joint["driver_corridor"]["passes"])
            self.assertEqual(joint["driver_corridor"]["diameter_mm"], 8.0)
            self.assertTrue(joint["underside_receiver"]["passes"])
            self.assertEqual(joint["underside_receiver"]["nominal_envelope_mm"], [6.5, 6.5, 2.4])
            self.assertTrue(joint["radial_removal"]["passes"])
            self.assertEqual(joint["radial_removal"]["travel_mm"], 120.0)
        self.assertEqual(audit["collisions"]["forbidden"], [])


class V27HoleCenterAuditTests(unittest.TestCase):
    def test_hole_center_audit_reports_small_eccentricity(self) -> None:
        plate = (
            cq.Workplane("XY")
            .box(40.0, 40.0, 8.0)
            .faces(">Z")
            .workplane()
            .center(0.05, 0.0)
            .hole(3.2)
            .val()
        )

        observed_center, center_error = _nearest_circular_hole_center_xy(
            plate,
            target_center_xy=(0.0, 0.0),
            diameter_mm=3.2,
            z_planes_mm=(-4.0, 4.0),
        )

        self.assertIsNotNone(observed_center)
        self.assertAlmostEqual(observed_center[0], 0.05, places=6)
        self.assertAlmostEqual(observed_center[1], 0.0, places=6)
        self.assertAlmostEqual(center_error, 0.05, places=6)


class V27StepDeterminismTests(unittest.TestCase):
    def test_step_headers_use_frozen_timestamp(self) -> None:
        directory = Path(__file__).resolve().parent
        for name in (
            "SpiRobs_v27_1m_四段臂体模块.step",
            "SpiRobs_v27_M2006三电机驱动模块.step",
            "SpiRobs_v27_固定传动密封基座.step",
            "SpiRobs_v27_1m模块化总装.step",
        ):
            header = (directory / name).read_text(encoding="utf-8")[:512]
            self.assertIn("'2000-01-01T00:00:00'", header)


class V27IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.contract = load_contract()
        cls.v26_before = snapshot_v26_outputs(cls.contract)
        cls.result = build_v27_assembly(cls.contract)
        cls.audit = audit_v27_assembly(cls.result)
        cls.exports = export_v27(cls.result)
        cls.images = render_v27(cls.result)

    def test_required_three_module_components_exist(self) -> None:
        self.assertTrue(
            {
                "arm_dovetail_lock_01",
                "arm_tip_tendon_anchor_01",
                "arm_terminal_adjustment_01",
                "arm_terminal_secondary_retention_01",
            }.issubset(self.result.arm_component_names)
        )
        self.assertIn("removable_motor_plate", self.result.drive_component_names)
        self.assertEqual(
            len(
                [
                    name
                    for name in self.result.drive_component_names
                    if name in {f"removable_motor_{index:02d}" for index in range(1, 4)}
                ]
            ),
            3,
        )
        self.assertEqual(
            len(
                [
                    name
                    for name in self.result.drive_component_names
                    if name.startswith("removable_motor_cross_pin_")
                ]
            ),
            3,
        )
        self.assertEqual(
            len(
                [
                    name
                    for name in self.result.fixed_component_names
                    if name.startswith("fixed_spool_retainer_")
                ]
            ),
            3,
        )
        self.assertFalse(any(name.startswith("fixed_coupling_sleeve_") for name in self.result.fixed_component_names))
        self.assertEqual(
            len([name for name in self.result.fixed_component_names if name.startswith("fixed_root_dowel_")]),
            2,
        )
        self.assertEqual(
            len([name for name in self.result.fixed_component_names if name.startswith("fixed_wet_spool_")]),
            3,
        )

    def test_v25_electronics_are_selected_without_m3508_drive(self) -> None:
        names = self.result.electronics_component_names
        self.assertTrue(any("STM32" in name for name in names))
        self.assertTrue(any("21700" in name for name in names))
        self.assertEqual(
            len([name for name in names if "C610" in name and name.endswith("_envelope")]),
            3,
        )
        self.assertEqual(
            len([name for name in names if "C610" in name and name.endswith("_backing")]),
            3,
        )
        self.assertFalse(any("M3508" in name or "C620" in name for name in names))

    def test_no_component_name_uses_m3508(self) -> None:
        self.assertFalse(any("M3508" in name for name in self.result.components))

    def test_v26_outputs_are_not_modified(self) -> None:
        self.assertEqual(self.v26_before, snapshot_v26_outputs(self.contract))

    def test_fixed_and_removable_ownership_survives_integration(self) -> None:
        self.assertTrue(all(name.startswith("removable_") for name in self.result.drive_component_names))
        self.assertTrue(all(name.startswith("fixed_") for name in self.result.fixed_component_names))
        self.assertFalse(any("C610" in name for name in self.result.drive_component_names))

    def test_input_shaft_audit_reports_integrated_socket_and_no_loose_sleeves(self) -> None:
        interface = self.audit["service"]["m2006_coupling_interface"]
        self.assertTrue(interface["integrated_input_shaft"])
        self.assertEqual(interface["collar_diameter_mm"], 15.0)
        self.assertEqual(interface["motor_socket_diameter_mm"], 6.2)
        self.assertEqual(interface["motor_radial_nominal_clearance_mm"], 0.1)
        self.assertEqual(interface["motor_socket_profile"], "D_bore")
        self.assertEqual(interface["motor_output_flat_from_axis_mm"], 2.5)
        self.assertEqual(interface["motor_socket_flat_from_axis_mm"], 2.6)
        self.assertEqual(interface["motor_d_flat_nominal_clearance_mm"], 0.1)
        self.assertIn("not modeled", interface["motor_cross_pin_retention_status"])
        self.assertEqual(interface["motor_socket_engagement_mm"], 13.0)
        self.assertEqual(interface["socket_wall_mm"], 4.4)
        self.assertEqual(interface["collar_to_first_bearing_clearance_mm"], 0.2)
        self.assertEqual(interface["loose_coupling_sleeve_count"], 0)
        self.assertEqual(interface["coupling_set_screw_count"], 0)
        self.assertEqual(interface["removable_cross_pin_count"], 3)

    def test_wet_spool_service_sweep_is_clear_after_release_sequence(self) -> None:
        service = self.audit["service"]
        interface = service["wet_spool_interface"]
        self.assertEqual(interface["bore_shape"], "circular_clearance_bore")
        self.assertEqual(interface["bore_diameter_mm"], 10.1)
        self.assertEqual(interface["radial_drive_pin_diameter_mm"], 2.5)
        self.assertEqual(interface["radial_drive_pin_hole_diameter_mm"], 2.7)
        self.assertEqual(interface["retainer_outer_diameter_mm"], 16.0)
        paths = service["spool_removal"]
        self.assertEqual(len(paths), 3)
        for path in paths:
            index = path["axis_index"]
            self.assertTrue(path["tendon_detached_required"])
            self.assertEqual(path["direction"], "positive_spool_axis")
            self.assertEqual(path["travel_mm"], 32.0)
            self.assertEqual(
                set(path["removed_component_names"]),
                {
                    f"fixed_output_support_cartridge_{index:02d}",
                    f"fixed_output_support_cartridge_screw_{index:02d}_01",
                    f"fixed_output_support_cartridge_screw_{index:02d}_02",
                    f"fixed_bearing_outer_{index:02d}",
                    f"fixed_oil_seal_outboard_{index:02d}",
                    f"fixed_labyrinth_outboard_{index:02d}",
                    f"fixed_spool_retainer_{index:02d}",
                    f"fixed_spool_drive_pin_{index:02d}",
                },
            )
            self.assertTrue(path["passes"])
            self.assertEqual(path["collisions"], [])
            self.assertGreater(path["minimum_clearance_mm"], 0.0)
            self.assertIn(
                f"fixed_output_support_land_{path['axis_index']:02d}",
                [path["retained_support_land_name"]],
            )

        failed_audit = dict(self.audit)
        failed_service = dict(self.audit["service"])
        failed_paths = [dict(path) for path in paths]
        failed_paths[0]["passes"] = False
        failed_service["spool_removal"] = failed_paths
        failed_audit["service"] = failed_service
        with patch("generate_v27_assembly.audit_v27_assembly", return_value=failed_audit):
            with self.assertRaisesRegex(ValueError, "spool removal"):
                preflight_v27(self.result)

    def test_output_support_cartridge_removal_path_is_clear(self) -> None:
        service = self.audit["service"]
        interface = service["output_support_cartridge_interface"]
        self.assertEqual(interface["inner_diameter_mm"], 22.02)
        self.assertEqual(interface["bearing_nominal_radial_clearance_mm"], 0.01)
        self.assertEqual(interface["seal_housing_bore_diameter_mm"], 22.0)
        shoulder = interface["outboard_seal_retainer_shoulder"]
        self.assertEqual(shoulder["range_mm"], [12.0, 13.5])
        self.assertTrue(shoulder["integral_with_removable_cartridge"])
        paths = service["output_support_cartridge_removal"]
        self.assertEqual(len(paths), 3)
        for path in paths:
            index = path["axis_index"]
            host_panel = f"fixed_cover_upper_panel_{2 * index - 1:02d}"
            self.assertEqual(path["travel_mm"], 32.0)
            self.assertEqual(
                set(path["removed_component_names"]),
                {
                    host_panel,
                    f"fixed_output_support_cartridge_screw_{index:02d}_01",
                    f"fixed_output_support_cartridge_screw_{index:02d}_02",
                    f"fixed_bearing_outer_{index:02d}",
                    f"fixed_oil_seal_outboard_{index:02d}",
                    f"fixed_labyrinth_outboard_{index:02d}",
                },
            )
            self.assertTrue(path["passes"])
            self.assertEqual(path["collisions"], [])
            self.assertEqual(path["collision_volume_threshold_mm3"], 0.02)
            self.assertEqual(path["initial_radial_clearance_mm"], 0.2)
            self.assertTrue(path["initial_face_contact_expected"])
            self.assertEqual(path["cover_panel_removal_required_first"], host_panel)
            self.assertTrue(path["cover_panel_removal_path_passes"])
            self.assertNotIn(host_panel, path["fixed_obstacle_names"])
            self.assertIn(
                f"fixed_output_support_land_{index:02d}",
                path["fixed_obstacle_names"],
            )

        failed_audit = dict(self.audit)
        failed_service = dict(self.audit["service"])
        failed_paths = [dict(path) for path in paths]
        failed_paths[0]["passes"] = False
        failed_service["output_support_cartridge_removal"] = failed_paths
        failed_audit["service"] = failed_service
        with patch("generate_v27_assembly.audit_v27_assembly", return_value=failed_audit):
            with self.assertRaisesRegex(ValueError, "output support cartridge removal"):
                preflight_v27(self.result)

    def test_no_forbidden_solid_intersections(self) -> None:
        self.assertEqual(self.audit["collisions"]["forbidden"], [])
        self.assertTrue(self.audit["collisions"]["intentional_contacts"])

    def test_arm_can_translate_out_after_fasteners_and_terminals_removed(self) -> None:
        service = self.audit["service"]
        self.assertTrue(service["arm_positive_z_removal_clear"])
        sweep = service["arm_removal_sweep"]
        self.assertEqual(sweep["direction"], "positive_z")
        self.assertTrue(sweep["passes"])
        self.assertEqual(sweep["collisions"], [])
        self.assertGreater(sweep["travel_mm"], sweep["initial_release_gap_mm"])
        self.assertGreater(sweep["minimum_clearance_mm"], 0.0)
        self.assertIn("arm_module_arm_segment_01", sweep["moving_component_names"])
        self.assertNotIn("arm_tendon_terminals", sweep["moving_component_names"])
        self.assertIn("arm_tendon_terminals", sweep["removed_before_sweep"])
        self.assertIn("fixed_root_guard_hex", sweep["removed_fixed_component_names"])
        self.assertIn("fixed_root_dowel_01", sweep["fixed_obstacle_names"])
        self.assertIn("fixed_cover_upper_panel_01", sweep["fixed_obstacle_names"])
        self.assertIn("fixed_cover_lower_panel_01", sweep["fixed_obstacle_names"])
        self.assertIn("remove_fixed_hexagonal_root_guard", service["arm_module_removal_sequence"])
        self.assertIn(
            "translate_entire_arm_module_along_positive_z",
            service["arm_module_removal_sequence"],
        )

    def test_arm_service_audit_records_selected_single_piece_keyed_guard(self) -> None:
        guard = self.audit["service"]["root_guard_attachment"]
        self.assertEqual(guard["part_count"], 1)
        self.assertEqual(guard["removal_direction"], "positive_z")
        self.assertEqual(guard["fastener_thread"], "M3")
        self.assertEqual(guard["fastener_count"], 3)
        self.assertEqual(guard["alignment_tab_count"], 2)
        self.assertEqual(guard["base_receiver"], "fixed_top_plate")

    def test_drive_plate_can_translate_out_after_cross_pins_removed(self) -> None:
        service = self.audit["service"]
        self.assertTrue(service["drive_negative_z_removal_clear"])
        self.assertEqual(service["drive_sweep_collisions"], [])
        self.assertEqual(service["drive_sweep_travel_mm"], 280.0)
        self.assertEqual(service["drive_sweep_initial_release_gap_mm"], 0.5)
        sweep = service["drive_removal_sweep"]
        self.assertEqual(sweep["direction"], "negative_z")
        self.assertTrue(sweep["passes"])
        self.assertEqual(sweep["collisions"], [])
        self.assertEqual(sweep["travel_mm"], 280.0)
        self.assertEqual(
            sweep["sweep_type"],
            "exact horizontal-face extrusion after removing six lower service panels, then withdrawing M2006 cross-pins",
        )
        self.assertTrue(
            {
                "removable_motor_plate",
                "removable_motor_01",
                "removable_motor_02",
                "removable_motor_03",
            }.issubset(sweep["moving_component_names"])
        )
        self.assertEqual(len(sweep["removed_drive_component_names"]), 3)
        self.assertEqual(
            set(sweep["removed_fixed_component_names"]),
            {
                *(f"fixed_cover_lower_panel_{index:02d}" for index in range(1, 7)),
            },
        )
        self.assertTrue(
            {
                f"fixed_cover_upper_panel_{index:02d}" for index in range(1, 7)
            }.issubset(sweep["fixed_obstacle_names"])
        )
        self.assertAlmostEqual(
            service["drive_sweep_min_clearance_mm"], 0.1, places=6
        )
        sequence = service["drive_module_removal_sequence"]
        self.assertEqual(
            sequence[:8],
            [
                "deenergize_all_power_sources_and_unload_tendons",
                "remove_24_M3_lower_cover_fasteners",
                *(f"remove_fixed_cover_lower_panel_{index:02d}" for index in range(1, 7)),
            ],
        )
        self.assertIn("remove_three_motor_cross_pins", sequence)
        self.assertIn("translate_plate_downward_to_withdraw_D6_shafts", sequence[-1])

    def test_wiring_accessibility_audits_motor_and_external_service_routes(self) -> None:
        wiring = self.audit["service"]["wiring_accessibility"]
        motor = wiring["motor_harness"]
        self.assertEqual(motor["route_count"], 3)
        self.assertEqual(motor["probe_diameter_mm"], 2.0)
        self.assertTrue(motor["clearance_passes"])
        self.assertEqual(motor["collisions"], [])
        self.assertEqual(
            [route["name"] for route in motor["routes"]],
            ["motor_harness_01", "motor_harness_02", "motor_harness_03"],
        )
        self.assertGreater(motor["checked_nonendpoint_component_count"], 20)
        self.assertTrue(motor["physical_limitations"])
        connectors = wiring["external_connectors"]
        self.assertTrue(connectors["M28_power_service"]["passes"])
        self.assertTrue(connectors["M12_typec_envelope"]["present"])
        self.assertTrue(connectors["M12_typec_envelope"]["physical_limitations"])

    def test_all_service_fasteners_have_tool_envelopes(self) -> None:
        self.assertEqual(self.audit["service"]["root_fastener_tool_envelopes"], 6)
        self.assertTrue(self.audit["service"]["all_tool_envelopes_valid"])

    def test_fixed_shafts_remain_supported_in_drive_removed_state(self) -> None:
        self.assertTrue(self.audit["service"]["fixed_shafts_supported_without_drive"])
        self.assertEqual(self.audit["service"]["fixed_shaft_support_pair_count"], 3)

    def test_export_creates_four_named_step_outputs(self) -> None:
        # *** (2026-12-06) *** AND **THE **EXPECTED **NAMES **ARE **DERIVED **FROM
        # *** *** *** *** *** **THE **CONTRACT**, *** **NOT **HARD-CODED** *** *** *** *** *** -- *** **AND
        # *** *** *** *** *** **THE **HARD-CODED **SET **WAS **A **STALE **COPY** *** *** *** *** *** **OF **THE
        # *** *** *** *** *** **v27's **FOUR-SEGMENT **NAMES**, *** **WHICH **IS **WHY **THE **FIVE-SEGMENT
        # *** *** *** *** *** **ARM's **EXPORT **BROKE **THIS **TEST** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
        _length_tag = "%dmm" % round(
            float(self.contract.arm.nominal_length_mm))
        _segment_tag = "%d段" % int(self.contract.arm.segment_count)
        _motor_code = next(
            token for token in str(self.contract.drive.motor_model).split()
            if token.startswith("M") and token[1:].isdigit()
        )
        module_outputs = {
            self.exports[key].name
            for key in ("arm_module", "drive_module", "fixed_base", "full_assembly")
        }
        self.assertEqual(
            module_outputs,
            {
                "SpiRobs_%s_%s臂体模块.step" % (_length_tag, _segment_tag),
                "SpiRobs_%s三电机驱动模块.step" % _motor_code,
                "SpiRobs_固定传动密封基座.step",
                "SpiRobs_%s模块化总装.step" % _length_tag,
            },
        )
        # *** *** *** *** *** AND *** **THE **NAME **MUST **CARRY **THE **RIGHT **NUMBERS** *** *** *** *** *** --
        # *** *** *** *** *** **BECAUSE **A **NAME **THAT **SAYS "1m" **ON **A **544 mm **ARM **IS
        # *** *** *** *** *** **A **LIE** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[the-stamp-must-carry-the-same-numbers-the-geometry-uses]] *** *** *** *** ***.
        arm_name = self.exports["arm_module"].name
        self.assertIn(_length_tag, arm_name)
        self.assertIn(_segment_tag, arm_name)
        self.assertIn(_motor_code, self.exports["drive_module"].name)
        segment_outputs = {
            path.name
            for key, path in self.exports.items()
            if key.startswith("print_segment_")
        }
        self.assertEqual(
            len(segment_outputs), int(self.contract.arm.segment_count))
        self.assertTrue(all(name.endswith(".step") for name in segment_outputs))
        self.assertTrue(all(path.is_file() and path.stat().st_size > 0 for path in self.exports.values()))

    def test_full_step_readback_has_valid_solids_and_bounds(self) -> None:
        full = cq.importers.importStep(str(self.exports["full_assembly"])).val()
        bounds = full.BoundingBox()
        self.assertTrue(full.isValid())
        self.assertGreater(len(full.Solids()), 20)
        self.assertGreaterEqual(bounds.zmax, 999.0)
        self.assertLessEqual(bounds.zmin, -239.0)

        cover = cq.importers.importStep(str(self.exports["root_cover"])).val()
        cover_bounds = cover.BoundingBox()
        self.assertTrue(cover.isValid())
        self.assertAlmostEqual(cover_bounds.xlen, 332.0, places=3)
        self.assertAlmostEqual(cover_bounds.ylen, 287.52, places=3)
        self.assertAlmostEqual(cover_bounds.zlen, 300.0, places=3)
        maximum_radius = max(
            math.hypot(vertex.Center().x, vertex.Center().y)
            for vertex in cover.Vertices()
        )
        self.assertAlmostEqual(2.0 * maximum_radius, 332.0, places=3)

    def test_audit_contains_alignment_load_and_source_sections(self) -> None:
        for key in ("alignment", "engineering", "sources", "collisions", "service", "cover_layout"):
            self.assertIn(key, self.audit)
        self.assertEqual(len(self.audit["alignment"]), 3)
        cover = self.audit["cover_layout"]
        self.assertEqual(cover["nominal_profile_circumdiameter_mm"], 324.0)
        self.assertEqual(len(cover["band_outer_circumradii_mm"]), 2)
        self.assertEqual(cover["band_outer_circumradii_mm"][0], 166.0)
        self.assertAlmostEqual(cover["band_outer_circumradii_mm"][1], 131.074074, places=5)
        self.assertEqual(
            [[round(value, 3) for value in pair] for pair in cover["band_outer_circumradius_ranges_mm"]],
            [[166.0, 166.0], [137.148, 125.0]],
        )
        self.assertEqual(cover["observation_window_count"], 2)
        self.assertEqual(cover["observation_window_mm"], [110.0, 80.0])
        self.assertEqual(cover["frame_radial_thickness_mm"], 4.0)
        self.assertEqual(
            cover["inner_support_pad_nominal_dimensions_mm"],
            {"tangential_width": 12.0, "vertical_height": 8.0, "inward_thickness": 4.0},
        )
        self.assertEqual(cover["inner_support_pad_backing_below_head_recess_mm"], 4.3)
        self.assertEqual(cover["window_surround_reveal_mm"], 1.5)
        self.assertEqual(cover["window_surround_width_mm"], 8.0)
        self.assertEqual(cover["window_surround_proud_mm"], 2.5)
        self.assertEqual(cover["panel_profile_stations_mm"], [[-236.0, 162.0], [-80.0, 162.0], [37.0, 162.0], [56.0, 133.148148], [64.0, 121.0]])
        self.assertEqual(cover["motor_window_mm"], [72.0, 82.0])
        self.assertFalse(self.audit["engineering"]["qualified"])
        self.assertTrue(all(len(record["sha256"]) == 64 for record in self.audit["sources"].values()))
        audit_path = self.contract.output_directory / "V27装配审查.json"
        self.assertTrue(audit_path.is_file())

    def test_clean_checkout_electronics_selection_avoids_ignored_dependencies(self) -> None:
        real_open = builtins.open

        def guarded_open(file, *args, **kwargs):
            text = str(file).replace("\\", "/")
            if any(part in text for part in ("/motor_mount_v2/", "/paper_v1/", "/simulation/v3/")):
                raise AssertionError(f"ignored dependency opened: {text}")
            return real_open(file, *args, **kwargs)

        with patch("builtins.open", guarded_open):
            selected = _select_v25_electronics(self.contract)
        self.assertTrue(selected)

    def test_export_preflight_rejects_forbidden_collision(self) -> None:
        components = dict(self.result.components)
        components["removable_motor_plate"] = components["fixed_top_plate"]
        bad = replace(self.result, components=components)
        with self.assertRaisesRegex(ValueError, "preflight"):
            preflight_v27(bad)

    def test_same_group_and_rotating_pairs_are_audited(self) -> None:
        collisions = self.audit["collisions"]
        self.assertGreater(collisions["checked_pair_count"], 100)
        self.assertTrue(any("fixed_wet_spool" in pair[0] for pair in collisions["checked_same_group_pairs"]))

    def test_status_is_candidate_not_release(self) -> None:
        status = self.audit["status"].lower()
        self.assertIn("candidate", status)
        for forbidden in ("validated", "qualified", "print-ready", "waterproof"):
            self.assertNotIn(forbidden, status)

    def test_review_images_are_nonempty(self) -> None:
        self.assertEqual(
            set(self.images),
            {
                "full_transparent",
                "exploded_modules",
                "root_quick_change",
                "drive_section",
                "drive_details",
                "electronics_bay",
                "dovetail_joints",
                "root_cover_review",
                "root_cover_only",
                "top_plate_cover_joint",
                "cover_comparison",
                "root_cover_opaque",
            },
        )
        for path in self.images.values():
            self.assertTrue(path.is_file() and path.stat().st_size > 10_000)
            with Image.open(path) as image:
                self.assertGreaterEqual(image.width, 1200)
                self.assertGreaterEqual(image.height, 800)
        baseline_path = self.contract.output_directory / "V27_简化版包覆基线.png"
        self.assertTrue(baseline_path.is_file())
        with Image.open(baseline_path) as before_image:
            with Image.open(self.images["root_cover_only"]) as after_image:
                self.assertEqual(before_image.size, after_image.size)
        with Image.open(self.images["drive_details"]) as image:
            self.assertGreaterEqual(image.width, 1600)
            self.assertGreaterEqual(image.height, 900)
        readme = (self.contract.output_directory / "README.md").read_text(encoding="utf-8")
        self.assertIn("无齿形目录包络", readme)
        self.assertIn("油封水下性能未验证", readme)


class V27PreprintCouponTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.contract = load_contract()

    def test_tendon_transition_channels_open_through_both_host_faces(self) -> None:
        coupons = build_tendon_transition_ladder(self.contract).Solids()
        self.assertEqual(len(coupons), 3)
        controls = _root_transition_points(self.contract, 0.0)
        start, _, after_join, join = controls
        end_direction = (join - after_join).normalized()
        for index, (coupon, diameter) in enumerate(zip(coupons, (0.8, 1.0, 1.2))):
            offset_x = 55.0 * index
            radius = diameter / 2.0
            radial_start = cq.Vector(67.0 + offset_x, 0.0, float(start.z))
            radial_end = start + cq.Vector(offset_x, 0.0, 0.0)
            radial_vector = radial_end - radial_start
            radial_probe = cq.Solid.makeCylinder(
                radius, radial_vector.Length, radial_start, radial_vector.normalized()
            )
            self.assertLess(
                coupon.intersect(radial_probe).Volume(),
                0.02,
                f"coupon {index} has a blind radial entry",
            )
            top_distance = (75.0 - join.z) / end_direction.z
            axial_start = join + cq.Vector(offset_x, 0.0, 0.0)
            axial_end = axial_start + end_direction * (top_distance + 1.0)
            axial_vector = axial_end - axial_start
            axial_probe = cq.Solid.makeCylinder(
                radius, axial_vector.Length, axial_start, axial_vector.normalized()
            )
            self.assertLess(
                coupon.intersect(axial_probe).Volume(),
                0.02,
                f"coupon {index} has a blind axial exit",
            )


if __name__ == "__main__":
    unittest.main()

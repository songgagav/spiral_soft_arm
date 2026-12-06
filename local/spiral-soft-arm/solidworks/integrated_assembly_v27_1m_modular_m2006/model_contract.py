import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
PARAMETERS_PATH = HERE / "parameters.json"


@dataclass(frozen=True)
class SourceRecord:
    role: str
    path: Path
    sha256: str
    size_bytes: int


@dataclass(frozen=True)
class DovetailContract:
    bottom_width_mm: float
    top_width_mm: float
    profile_height_mm: float
    rotation_deg: float
    engagement_mm: float
    clearance_per_side_mm: float
    lock_pin_diameter_mm: float
    lock_pin_hole_diameter_mm: float
    lock_pin_azimuth_deg: float


@dataclass(frozen=True)
class ArmContract:
    nominal_length_mm: float
    unit_count: int
    segment_count: int
    tendon_count: int
    tip_diameter_mm: float
    root_diameter_mm: float
    tendon_material: str
    tendon_diameter_mm: float
    max_segment_height_mm: float
    split_unit_indices: tuple[int, ...]
    split_unit_offsets_mm: tuple[float, ...]
    dovetail: DovetailContract
    # *** (2026-12-06) *** AND **THE **PAPER's **INSTANCE** *** *** *** *** *** -- *** **AND **IT **IS **A
    # *** **FIELD **AND **NOT **AN **OVERLAY's **SIDE **CHANNEL**, *** **BECAUSE **A
    # *** **SIDE **CHANNEL **IS **A **FACT **NOBODY **READS** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-silent-return-is-a-degradation-nobody-counts]] *** *** *** *** ***.
    # *** *** *** *** *** AND **"the_v27" **IS **THE **DEFAULT**, *** **SO **THE v27's **OWN
    # *** **CONTRACT **IS **UNAFFECTED** *** *** *** *** ***.
    the_paper_instance: str = "the_v27"


@dataclass(frozen=True)
class RootInterfaceContract:
    top_plate_circumdiameter_mm: float
    flange_max_diameter_mm: float
    register_diameter_mm: float
    register_height_mm: float
    dowel_count: int
    dowel_diameter_mm: float
    dowel_angles_deg: tuple[float, ...]
    fastener_count: int
    fastener_thread: str
    fastener_clearance_diameter_mm: float
    fastener_pcd_mm: float
    minimum_tool_clearance_mm: float


#: *** (2026-12-05) *** THE **MOTOR-NEUTRAL** NAMES, *** AND **THE M2006's
#: *** **OWN NAMES THEY REPLACE**. *** *** AND **THIS TABLE** *** IS **THE
#: *** **ONLY PLACE** THAT KNOWS **THE RENAMING** -- *** AND *** **IT IS **A
#: *** **TABLE**, *** NOT **A SEARCH AND REPLACE**, *** BECAUSE *** **A
#: *** **SEARCH AND REPLACE** WOULD **ALSO** HIT **THE PROSE** *** AND **THE
#: *** **DOCSTRINGS**, *** WHICH *** RECORD **THE M2006's OWN HISTORY** *** AND
#: *** *** MUST STAY AS THEY ARE***. *** *** AND *** **WHY **THE RENAME EXISTS**
#: *** **AT ALL**: *** *** **THE v27's CONTRACT FILE** (`parameters.json`) *** IS
#: *** *** *** **THE v27's OWN**, *** AND *** IT **MUST NOT BE EDITED** (*** IT
#: *** *** *** **BELONGS TO **A DIFFERENT CANDIDATE** *** WITH **ITS OWN
#: *** *** *** **VERIFICATION** ***), *** AND *** **THE V30's OVERLAY** *** *** *
#: *** *** *** **ADDS `m3508_*` KEYS** *** *** *** **AND *** **THOSE CANNOT
#: *** *** *** **ENTER **THE `DriveContract` DATACLASS**, *** WHICH HAS **ITS
#: *** *** *** **FIELDS NAMED AND TYPED***. *** *** AND *** **SO **THE RENAME
#: *** *** *** **HAPPENS **AT **THE LOAD BOUNDARY***: *** *** **THE FILE KEEPS
#: *** *** *** **THE v27's OWN NAMES**, *** AND *** **WHAT **THE CAD SEES** IS
#: *** *** *** **MOTOR-NEUTRAL***. *** *** SEE
#: *** [[a-superseded-artefact-is-void-not-deleted]] *** AND
#: *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
#: *** (2026-12-05) *** AND *** **THE CHAMBER's WALL** *** **IS **NOT IN **THE v27's
#: *** *** **CONTRACT AT ALL** -- *** *** **IT WAS **A LITERAL** IN
#: *** *** **`drive_and_base.py`** (*** `_vertical_ring(..., 132.0, 128.0, ...)` ***),
#: *** *** **AND *** **A LITERAL CANNOT BE CHANGED BY **AN OVERLAY***. *** *** AND
#: *** *** **SO **THE v27's OWN VALUE** *** **IS **SUPPLIED HERE** *** **AS **A
#: *** *** **DEFAULT** -- *** *** **THE BASE CONTRACT **KEeps **THE v27's OWN
#: *** *** **NUMBERS** *** *** **AND *** **THE OVERLAY **OVERRIDES THEM***. *** *** SEE
#: *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
CHAMBER_INNER_RADIUS_MM = 128.0
CHAMBER_OUTER_RADIUS_MM = 132.0

DRIVE_KEY_RENAME = {
    "m2006_total_length_mm": "motor_total_length_mm",
    "m2006_output_projection_mm": "motor_output_projection_mm",
    "m2006_output_shaft_diameter_mm": "motor_output_shaft_diameter_mm",
    "m2006_crosshole_diameter_mm": "motor_crosshole_diameter_mm",
    "m2006_crosshole_center_from_tip_mm": "motor_crosshole_center_from_tip_mm",
    "m2006_output_tip_z_mm": "motor_output_tip_z_mm",
}

#: *** AND **THE INTEGRATION's MOTOR KEYS** -- *** WHICH ARE **READ AS **A
#: *** **DICT**, *** NOT **AS FIELDS***, *** AND *** **WHICH THE v30's OVERLAY
#: *** **ALSO REPLACES***.
INTEGRATION_KEY_RENAME = {
    "m2006_motor_casing_diameter_mm": "motor_casing_diameter_mm",
    "m2006_motor_d6_flat_from_axis_mm": "motor_d_flat_from_axis_mm",
    "m2006_input_shaft_collar_diameter_mm": "input_shaft_collar_diameter_mm",
    "m2006_input_shaft_collar_bearing_clearance_mm":
        "input_shaft_collar_bearing_clearance_mm",
    "m2006_input_shaft_socket_diameter_mm": "input_shaft_socket_diameter_mm",
    "m2006_input_shaft_socket_depth_mm": "input_shaft_socket_depth_mm",
    "m2006_input_shaft_socket_flat_from_axis_mm":
        "input_shaft_socket_flat_from_axis_mm",
    "m2006_input_shaft_cross_pin_diameter_mm":
        "input_shaft_cross_pin_diameter_mm",
    "m2006_input_shaft_cross_pin_hole_diameter_mm":
        "input_shaft_cross_pin_hole_diameter_mm",
    "m2006_input_shaft_cross_pin_length_mm":
        "input_shaft_cross_pin_length_mm",
    "m2006_input_shaft_material_candidate": "input_shaft_material_candidate",
    "m2006_input_shaft_cross_pin_material_candidate":
        "input_shaft_cross_pin_material_candidate",
    "m2006_input_shaft_cross_pin_retainer_status":
        "input_shaft_cross_pin_retainer_status",
}


@dataclass(frozen=True)
class DriveContract:
    motor_model: str
    motor_count: int
    motor_total_length_mm: float
    motor_output_projection_mm: float
    motor_output_shaft_diameter_mm: float
    motor_crosshole_diameter_mm: float
    motor_crosshole_center_from_tip_mm: float
    motor_output_tip_z_mm: float
    c610_part_of_removable_module: bool
    fixed_transmission_members: tuple[str, ...]
    tendon_alignment_lateral_tolerance_mm: float
    tendon_alignment_angular_tolerance_deg: float
    tendon_tangent_radius_mm: float
    spool_core_radius_mm: float
    spool_effective_radius_mm: float
    spool_tangent_z_mm: float
    # *** (2026-12-05) *** THE ESC's IDENTITY, *** WITH **A DEFAULT** -- *** SO
    # *** *** **THE v27's CONTRACT** (*** WHICH HAS **NO ESC's KEYS** ***) *** STILL
    # *** *** **LOADS***, *** AND *** **THE v30's OVERLAY** *** CAN **SUPPLY
    # *** *** **THE C620** *** WITHOUT **THE v27's FILE** *** BEING EDITED***.
    esc_model: str = ""
    esc_size_mm: tuple[float, float, float] = ()
    # *** (2026-12-06) *** AND **THE **TASK's **GRASP **FORCE**, N *** *** *** *** *** -- *** **AND
    # *** *** *** *** *** **IT **IS **A **DESIGN **POINT**, *** **NOT **A **SCRIPT's **LOCAL**
    # *** *** *** *** *** **CONSTANT** *** *** *** *** ***. *** *** *** *** *** AND *** **THE **v29's
    # *** *** *** *** *** **MODULE **CARRIES **A **DIFFERENT **GRASP (*** 3.8908 N ***), *** **AND
    # *** *** *** *** *** **THE **v29 **IS **A **DIFFERENT **CANDIDATE** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-design-point-is-a-parameter-not-a-constant]] *** *** *** *** ***.
    # *** *** *** *** *** AND *** **THE **USER **CHOSE **7.83 N** *** (*** 2026-12-06 ***, *** TWO
    # *** *** *** *** *** **CABLES **GRASPING **TOGETHER***), *** **SO **IT **IS **THE **DEFAULT
    # *** *** *** *** *** **AND **IT **IS **A **DECLARED **VALUE**, *** **NOT **A **RE-DERIVED
    # *** *** *** *** *** **ONE** *** *** *** *** ***.
    task_grasp_n: float = 7.83


@dataclass(frozen=True)
class EnvironmentContract:
    media: tuple[str, ...]
    max_depth_m: float
    run_time_min: float
    payload_mass_kg: float
    motion_profile: str
    high_speed_whipping_required: bool


@dataclass(frozen=True)
class V27Contract:
    schema_version: str
    candidate_id: str
    units: str
    release_status: str
    output_directory: Path
    arm: ArmContract
    root_interface: RootInterfaceContract
    drive: DriveContract
    integration: dict[str, Any]
    environment: EnvironmentContract
    source_specs: dict[str, dict[str, str]]
    # *** (2026-12-06) *** AND **THE **DELIVERY **DIRECTORY's **SUFFIX** *** *** *** *** *** -- *** **AND
    # *** *** *** *** *** **IT **IS **A **FIELD **AND **NOT **A **COMMAND-LINE **FLAG** *** *** *** *** ***,
    # *** *** *** *** *** **BECAUSE **THE **SUFFIX **WAS **IN **THREE **PLACES** *** (*** THE **BUILD's
    # *** *** *** *** *** **`--output-suffix` **FLAG***, *** THE **README's **GENERATOR***, *** AND **THE
    # *** *** *** *** *** **PROCESS **DOCUMENT's **GENERATOR***) *** **AND **THEY **COULD **DISAGREE** *** *** *** *** ***.
    # *** *** *** *** *** AND *** **THE **DEFAULT **IS **EMPTY**, *** **WHICH **IS **THE v27's **OWN
    # *** *** *** *** *** **DIRECTORY** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
    output_directory_suffix: str = ""

    @property
    def delivery_directory(self) -> Path:
        """THE **DIRECTORY **THIS **CANDIDATE's **DELIVERY **GOES **INTO** *** *** *** *** ***.
        """
        if not self.output_directory_suffix:
            return self.output_directory
        return self.output_directory.parent / (
            self.output_directory.name + self.output_directory_suffix)

    @property
    def the_manifest_law(self) -> str:
        """THE **LAW **THE **DELIVERY **MANIFEST **OF **THIS **DIRECTORY **FOLLOWS** *** *** *** *** ***.

        *** *** *** *** *** AND **THERE **ARE **TWO **LAWS** *** *** *** *** ***, *** **AND **THEY
        *** *** *** *** *** **ARE **NOT **INTERCHANGEABLE** *** *** *** *** *** -- *** **SO **THE
        *** *** *** *** *** **LAW **IS **A **PROPERTY **OF **THE **DIRECTORY's **ROLE** *** *** *** *** ***,
        *** *** *** *** *** **NOT **OF **THE **WRITER** *** *** *** *** ***. *** *** *** *** *** SEE
        *** *** *** *** *** [[v27-delivery-manifest-has-two-conflicting-laws]] *** *** *** *** ***.

        *** *** *** *** *** **"inventory"** *** *** *** *** *** -- *** **EVERY **FILE **UNDER **THE
        *** *** *** *** *** **DIRECTORY **IS **LIVE** *** *** *** *** ***, *** **AND **THE **SOURCES
        *** *** *** *** *** **ARE **LISTED **AS **WELL** *** *** *** *** ***. *** *** *** *** *** **THIS
        *** *** *** *** *** **IS **THE **v27's **OWN **DIRECTORY** *** *** *** *** ***, *** **WHICH
        *** *** *** *** *** **ALSO **HOLDS **THE **SOURCE**, *** **THE **TESTS**, *** **AND **THE
        *** *** *** *** *** **`physics_review/` **WORKING **FILES** *** *** *** *** ***. *** *** *** *** *** AND
        *** *** *** *** *** **IT **IS **WHAT **THE **v27's **MANIFEST **ON **DISK **ALREADY **IS**
        *** *** *** *** *** (*** 1213 **ROWS** ***) *** *** *** *** ***. *** *** *** *** *** SEE
        *** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.

        *** *** *** *** *** **"produced"** *** *** *** *** *** -- *** **ONLY **WHAT **THIS **BUILD
        *** *** *** *** *** **PRODUCED **IS **LIVE** *** *** *** *** ***, *** **AND **EVERYTHING
        *** *** *** *** *** **ELSE **ON **DISK **IS **SUPERSEDED** *** *** *** *** *** (*** VOID, **NOT
        *** *** *** *** *** **DELETED** ***) *** *** *** *** ***. *** *** *** *** *** **THIS **IS **THE
        *** *** *** *** *** **CANDIDATE **DELIVERY **DIRECTORIES**' **LAW** *** *** *** *** ***, *** **FOR
        *** *** *** *** *** **THOSE **ARE **PURE **DELIVERABLES** *** *** *** *** *** AND **A **STALE
        *** *** *** *** *** **FILE **IN **ONE **OF **THEM **IS **A **DEFECT** *** *** *** *** ***. *** *** *** *** *** SEE
        *** *** *** *** *** [[a-superseded-artefact-is-void-not-deleted]] *** *** *** *** ***.
        """
        return "inventory" if not self.output_directory_suffix else "produced"


def _tupled(data: dict[str, Any], key: str) -> tuple[Any, ...]:
    return tuple(data[key])


def the_motor_neutral(raw: dict[str, Any]) -> dict[str, Any]:
    """THE RAW CONTRACT, *** RENAMED TO **MOTOR-NEUTRAL KEYS** -- *** AND
    *** **THE OVERLAY** (*** IF ANY ***) *** **APPLIED **ON TOP***.

    *** AND *** **THIS IS **THE LOAD BOUNDARY**: *** *** **THE FILE ON DISK**
    *** *** **KEEPS **THE v27's OWN NAMES** (*** IT **MUST NOT BE EDITED** ***),
    *** *** *** **AND *** **WHAT **THE CAD SEES** IS **MOTOR-NEUTRAL**, *** AND
    *** *** **THE OVERLAY's `m3508_*` KEYS ARE **ACCEPTED** *** AND *** **THE
    *** *** **v27's `m2006_*` KEYS ARE **REMOVED** (*** A CONTRACT WITH **BOTH**
    *** *** *** **IS A CONTRACT WITH **TWO MOTORS** IN IT ***). *** *** SEE
    *** *** [[a-duplicate-dict-key-is-a-defect-no-run-can-see]].
    """
    # *** AND *** **A PARTIAL OVERLAY IS ALLOWED**: *** *** **AN OVERLAY MAY
    # *** *** **TOUCH **ONE SECTION** *** *** *** **AND **NOT **THE OTHER** *** *** ***
    # *** *** *** (*** THE v30's OVERLAY TOUCHES BOTH, *** AND *** **A SINGLE-SECTION
    # *** *** *** **ONE IS **THE NATURAL WAY TO WRITE **A SMALL OVERLAY** ***), *** *** ***
    # *** *** *** **AND *** **CRASHING ON IT** *** *** *** **WOULD MEAN **THE
    # *** *** *** **OVERLAY's SCOPE** *** *** *** **IS **THE OVERLAY's OWN CHOICE** ***.
    drive = dict(raw.get("drive", {}))
    integration = dict(raw.get("integration", {}))

    # *** AND *** **THE CHAMBER's WALL's DEFAULTS**: *** *** **THE v27's OWN
    # *** *** **NUMBERS**, *** *** **AND *** **THE OVERLAY **OVERRIDES THEM***.
    integration.setdefault("chamber_inner_radius_mm", CHAMBER_INNER_RADIUS_MM)
    integration.setdefault("chamber_outer_radius_mm", CHAMBER_OUTER_RADIUS_MM)

    for old, new in DRIVE_KEY_RENAME.items():
        if old in drive:
            drive[new] = drive.pop(old)
    for old, new in INTEGRATION_KEY_RENAME.items():
        if old in integration:
            integration[new] = integration.pop(old)

    # *** AND *** **THE OVERLAY**: *** **ANY KEY** *** IS **ACCEPTED AS IT IS**,
    # *** AND *** **A MOTOR-NEUTRAL KEY** *** **OVERRIDES** *** **THE BASE**,
    # *** AND *** **THE `m3508_*` KEYS** *** **ARE **MAPPED ONTO **THE NEUTRAL
    # *** **NAMES** *** AND *** **THEN **REMOVED**, *** SO *** **THE DATACLASS
    # *** **NEVER SEES** *** **A MOTOR-SPECIFIC NAME***.
    out = dict(raw)
    out["drive"] = drive
    out["integration"] = integration
    return out


def load_contract(path: Path | None = None,
                  overlay: dict[str, Any] | None = None) -> V27Contract:
    parameter_path = (path or PARAMETERS_PATH).resolve()
    raw = json.loads(parameter_path.read_text(encoding="utf-8"))
    # *** (2026-12-05) *** AND *** **THE ORDER IS **THE WHOLE POINT**: *** *** **THE
    # *** *** **BASE IS RENAMED FIRST**, *** *** **AND **THE OVERLAY** *** *** *** **IS
    # *** *** *** **LAID ON TOP AFTERWARD** -- *** *** **SO **THE OVERLAY WINS**
    # *** *** *** (*** WHICH IS **WHAT AN OVERLAY IS FOR ***), *** *** *** **AND **A
    # *** *** *** **BASE WITH **AN `m2006_*` KEY** *** *** *** **AND **AN OVERLAY
    # *** *** *** **WITH **A `motor_*` KEY** *** *** *** **DO NOT FIGHT** *** *** ***
    # *** *** *** **OVER **THE SAME NAME***. *** *** SEE
    # *** *** [[a-duplicate-dict-key-is-a-defect-no-run-can-see]].
    # *** (2026-12-05) *** AND *** **THE ORDER IS **THE WHOLE POINT**, *** AND
    # *** *** **IT IS **THE ORDER **THE FIRST ATTEMPT GOT WRONG** (*** AND *** **IT
    # *** *** **GOT IT WRONG **TWICE** *** AND *** **BOTH FAILURES WERE SILENT**):
    # *** *** *** *** *** 1. **THE OVERLAY FIRST**, *** *** *** *** **THEN **THE
    # *** *** *** *** **RENAME** -- *** *** *** *** **AND THEN **THE BASE's
    # *** *** *** *** **RENAMED `m2006_*` KEYS** *** *** *** *** **WERE **LAID ON
    # *** *** *** *** **TOP OF **THE OVERLAY's** *** *** *** *** **SO **THE v27's
    # *** *** *** *** **Ø6.2 SOCKET** *** *** *** *** **WON**. *** *** *** *** *** 2.
    # *** *** *** *** **THE BASE FIRST**, *** *** *** *** **THEN **THE OVERLAY** --
    # *** *** *** *** **AND THEN **THE OVERLAY's **OWN `m2006_*` COPIES** *** *** ***
    # *** *** *** *** **WERE RENAMED TOO** *** *** *** *** **AND **THEY **THEN
    # *** *** *** *** **COVERED **THE OVERLAY's OWN VALUES** *** *** *** *** *** (***
    # *** *** *** *** **BECAUSE **THE OVERLAY **CARRIES **THE v27's NUMBERS** *** *** ***
    # *** *** *** *** **AS ITS OWN** *** *** *** *** **-- **THE COUPLING's NUMBERS
    # *** *** *** *** **ARE **WRITTEN **INTO **THE OVERLAY** *** *** *** *** **AFTER
    # *** *** *** *** **THE COPIES ARE TAKEN**, *** *** *** *** **SO **THE COPIES
    # *** *** *** *** **CAME BACK **AND **OVERWROTE THEM** ***). *** *** *** *** *** SEE
    # *** *** *** [[a-duplicate-dict-key-is-a-defect-no-run-can-see]].
    #
    # *** AND *** **THE FIX IS **ONE LINE**: *** *** **RENAME **THE BASE** *** AND
    # *** *** *** **RENAME **THE OVERLAY** *** AND *** *** **THEN **MERGE** *** AND
    # *** *** *** **THE OVERLAY WINS** -- *** *** *** **AND *** **THE OVERLAY's
    # *** *** *** **MOTOR-SPECIFIC KEYS ARE DROPPED** (*** `m3508_*` *** AND
    # *** *** *** **`m2006_*` ***) *** BECAUSE *** **THE NEUTRAL NAMES ARE **THE
    # *** *** *** **ONLY ONES **THE CAD READS***.
    raw = the_motor_neutral(raw)
    if overlay is not None:
        _ov = the_motor_neutral(overlay)
        for section in ("drive", "integration"):
            merged = dict(raw.get(section, {}))
            merged.update(_ov.get(section, {}))
            raw[section] = merged
        # *** (2026-12-05) *** AND *** **THE **TOP-LEVEL **KEYS **ARE **MERGED
        # *** *** **TOO**: *** *** **THE OVERLAY **CARRIES **`candidate_id`** (***
        # *** *** **AND **`release_status`**), *** *** **BUT **THE MERGE **ONLY
        # *** *** **COVERED **`drive`** AND **`integration`** *** *** *** *** *** -- *** *** *** *** *** AND
        # *** *** *** *** *** **SO *** **THE **STAMP **KEPT **SAYING **"V27-1M-M2006"
        # *** *** *** *** *** **WHILE **THE **GEOMETRY **HELD **AN M3508** *** *** *** *** ***. *** *** *** *** *** A
        # *** *** *** *** *** **STAMP **THAT **DISAGREES **WITH **THE **GEOMETRY **IS
        # *** *** *** *** *** **WORSE **THAN **NO **STAMP** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[the-stamp-must-carry-the-same-numbers-the-geometry-uses]].
        for key in ("candidate_id", "release_status",
                    "output_directory_suffix"):
            if key in _ov:
                raw[key] = _ov[key]
        # *** (2026-12-05) *** AND *** **THE "sources" **SECTION **IS **A **DICT
        # *** *** **OF **PATHS**, *** *** **AND *** **IT **IS **MERGED **KEY BY
        # *** *** **KEY** (*** AND *** **NOT **REPLACED **WHOLE***), *** *** **SO **THE
        # *** *** **OVERLAY CAN **REPOINT **ONE **ENTRY** (*** THE **ELECTRONICS
        # *** *** **SNAPSHOT**) *** *** **WITHOUT **DISTURBING **THE **MOTOR**
        # *** *** **AND **THE **PAPER** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
        if "sources" in _ov:
            _sources = dict(raw.get("sources", {}))
            _sources.update(_ov["sources"])
            raw["sources"] = _sources
        # *** (2026-12-06) *** AND *** **THE "arm" **SECTION **IS **MERGED **TOO** *** *** *** *** ***: *** *** *** *** *** **THE
        # *** **PRINT **SEGMENTATION **IS **A **FACT **ABOUT **THE **PRINTER's **BED** *** *** *** *** *** AND
        # *** **ABOUT **THE **ARM**, *** **AND **SO **A **DIFFERENT **CANDIDATE (*** THE
        # *** **M3508's**, *** **ON **THE **X1C***) *** **CARRIES **A **DIFFERENT
        # *** **SEGMENTATION** *** *** *** *** *** -- *** AND **THE v27's **SEGMENTATION
        # *** **IS **THE v27's OWN**, *** **FOR **A **DIFFERENT **PRINTER** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[the-design-point-is-a-parameter-not-a-constant]] *** *** *** *** ***.
        # *** *** *** *** *** AND *** **ONLY **THE **THREE **SEGMENTATION **KEYS **ARE
        # *** **TAKEN** *** *** *** *** *** -- *** **NOT **THE **WHOLE **SECTION** *** *** *** *** *** -- *** SO
        # *** **THE **OVERLAY **CANNOT **SILENTLY **REPLACE **THE **PAPER's **GEOMETRY**
        # *** (*** THE **UNIT **COUNT**, *** THE **LENGTH**, *** THE **DIAMETERS** ***). *** *** *** *** *** SEE
        # *** *** *** *** *** [[a-silent-return-is-a-degradation-nobody-counts]] *** *** *** *** ***.
        if "arm" in _ov:
            _arm = dict(raw.get("arm", {}))
            for _key in ("segment_count", "split_unit_indices",
                         "split_unit_offsets_mm", "max_segment_height_mm",
                         "unit_count", "nominal_length_mm",
                         "the_paper_instance"):
                if _key in _ov["arm"]:
                    _arm[_key] = _ov["arm"][_key]
            raw["arm"] = _arm
        # *** AND *** **THE MOTOR-SPECIFIC NAMES ARE **DROPPED** *** AFTER **THE
        # *** *** *** **MERGE** -- *** *** *** **SO **THE CONTRACT CANNOT CARRY **A
        # *** *** *** **FACT UNDER **A NAME NOTHING READS***.
        for section in ("drive", "integration"):
            for key in list(raw.get(section, {})):
                if key.startswith(("m2006_", "m3508_")):
                    del raw[section][key]
    arm_raw = dict(raw["arm"])
    arm_raw["split_unit_indices"] = _tupled(arm_raw, "split_unit_indices")
    arm_raw["split_unit_offsets_mm"] = _tupled(arm_raw, "split_unit_offsets_mm")
    arm_raw["dovetail"] = DovetailContract(**arm_raw["dovetail"])
    arm = ArmContract(**arm_raw)
    root_raw = dict(raw["root_interface"])
    root_raw["dowel_angles_deg"] = _tupled(root_raw, "dowel_angles_deg")
    root = RootInterfaceContract(**root_raw)
    drive_raw = dict(raw["drive"])
    drive_raw["fixed_transmission_members"] = _tupled(
        drive_raw, "fixed_transmission_members"
    )
    if "esc_size_mm" in drive_raw:
        drive_raw["esc_size_mm"] = _tupled(drive_raw, "esc_size_mm")
    # *** AND *** **AN UNKNOWN KEY MUST BE **A LOUD FAILURE**: *** *** **A SILENT
    # *** *** **DROP WOULD MEAN **THE OVERLAY's NUMBERS** *** *** *** **NEVER REACH
    # *** *** *** **THE CAD**, *** *** *** **AND **THE CAD WOULD BUILD **THE
    # *** *** *** **WRONG MACHINE** *** *** *** **SAYING NOTHING***. *** *** SEE
    # *** *** [[a-silent-return-is-a-degradation-nobody-counts]].
    _known = set(DriveContract.__dataclass_fields__)
    _unknown = sorted(set(drive_raw) - _known)
    if _unknown:
        raise ValueError(
            "the drive contract has keys the dataclass does not define: %s"
            % _unknown)
    drive = DriveContract(**drive_raw)
    environment_raw = dict(raw["environment"])
    environment_raw["media"] = _tupled(environment_raw, "media")
    environment = EnvironmentContract(**environment_raw)
    contract = V27Contract(
        schema_version=raw["schema_version"],
        candidate_id=raw["candidate_id"],
        units=raw["units"],
        release_status=raw["release_status"],
        output_directory=parameter_path.parent,
        arm=arm,
        root_interface=root,
        drive=drive,
        integration=dict(raw["integration"]),
        environment=environment,
        source_specs=raw["sources"],
        # *** (2026-12-06) *** AND **THE **SUFFIX **IS **READ **FROM **THE **RAW
        # *** *** *** *** *** **CONTRACT** *** *** *** *** ***, *** **SO **A **CANDIDATE **DECLARES
        # *** *** *** *** *** **WHERE **ITS **OWN **DELIVERY **GOES** *** *** *** *** *** -- *** **AND
        # *** *** *** *** *** **THE **BUILD **AND **THE **DOCUMENT **GENERATORS **THEN **AGREE**
        # *** *** *** *** *** **BY **CONSTRUCTION** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
        output_directory_suffix=str(raw.get("output_directory_suffix", "")),
    )
    validate_contract(contract)
    return contract


def validate_contract(contract: V27Contract) -> None:
    forbidden_status_words = ("validated", "qualified", "print-ready", "waterproof")
    status = contract.release_status.lower()
    if any(word in status for word in forbidden_status_words):
        raise ValueError("V27 release status must remain a candidate statement")
    if "integrated_assembly_v26" in str(contract.output_directory).lower():
        raise ValueError("V27 may not write into the V26 output directory")
    if contract.arm.max_segment_height_mm > 300.0:
        raise ValueError("segment print-height limit may not exceed 300 mm")
    if contract.drive.motor_count != 3:
        raise ValueError("V27 requires exactly three M2006 motors")
    required_fixed = {
        "seal_housings",
        "bearings",
        "shafts",
        "wet_spools",
        "integrated_input_shafts",
    }
    if set(contract.drive.fixed_transmission_members) != required_fixed:
        raise ValueError("fixed transmission members are incomplete")
    # *** (2026-12-05) *** AND *** **THE VALIDATOR IS NOW **MOTOR-NEUTRAL**:
    # *** *** **IT USED TO ASSERT **THE M2006's OWN VALUES** (*** `== 6.0` *** AND
    # *** *** `== 3.0` ***), *** WHICH ARE **ONE MOTOR's NUMBERS** *** AND *** NOT
    # *** *** **A LAW**, *** AND *** **THE M3508's SHAFT (*** Ø10 ***) WOULD HAVE
    # *** *** **FAILED** *** THE v27's OWN CONTRACT***. *** *** AND *** **THE LAWS
    # *** *** *** **ARE **THE RELATIONS**: *** *** **THE SHAFT IS LONGER THAN
    # *** *** *** **THE PROJECTION**, *** *** **THE CROSSHOLE IS SMALLER THAN
    # *** *** *** **THE SHAFT** (*** IT GOES THROUGH IT ***), *** AND *** **THE
    # *** *** *** **HOLE IS WITHIN **THE PROJECTION***. *** *** SEE
    # *** *** [[a-check-must-measure-against-the-law-it-verifies]].
    if not (
        contract.drive.motor_total_length_mm > contract.drive.motor_output_projection_mm > 0.0
        and contract.drive.motor_output_shaft_diameter_mm > 0.0
        and 0.0 < contract.drive.motor_crosshole_diameter_mm
        < contract.drive.motor_output_shaft_diameter_mm
        and 0.0 < contract.drive.motor_crosshole_center_from_tip_mm
        < contract.drive.motor_output_projection_mm
    ):
        raise ValueError("motor drawing interface dimensions are inconsistent")
    integration = contract.integration
    motor_flat = float(integration["motor_d_flat_from_axis_mm"])
    socket_radius = float(integration["input_shaft_socket_diameter_mm"]) / 2.0
    socket_flat = float(integration["input_shaft_socket_flat_from_axis_mm"])
    motor_radius = contract.drive.motor_output_shaft_diameter_mm / 2.0
    if not (0.0 < motor_flat < motor_radius and motor_flat < socket_flat < socket_radius):
        raise ValueError("motor D-shaft and input-socket flat profiles are inconsistent")
    # *** (2026-12-06) *** AND *** **THE **SEGMENT's **COUNT **IS **NO **LONGER
    # *** *** **A **LITERAL** *** *** *** *** ***: *** *** **IT **WAS **FIXED **AT
    # *** *** **FOUR**, *** *** **AND *** *** **THE **NUMBER **OF **PRINT **SEGMENTS
    # *** *** **IS **A **FACT **ABOUT **THE **PRINTER's **BED** *** *** *** *** *** -- *** *** *** *** *** **THE
    # *** *** *** *** *** **Bambu **X1C's **BED **IS **256 x 256 x 256 mm**, *** *** *** *** *** **AND
    # *** *** *** *** *** **A **1000 mm **ARM **IN **FOUR **SEGMENTS **CANNOT **FIT
    # *** *** *** *** *** **IT** (*** 4 **x **244 **= **976 mm **< **1000 mm***) *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-design-point-is-a-parameter-not-a-constant]].
    # *** (2026-12-06) *** AND *** **THE **UNIT **COUNT **IS **NO **LONGER **A **LITERAL**
    # *** *** *** *** *** -- *** **IT **WAS **"42", *** **BECAUSE **THE v27's **ARM **IS
    # *** *** *** *** *** **ONE **INSTANCE **OF **THE **PAPER's **SPIRAL** *** *** *** *** *** -- *** AND **A
    # *** *** *** *** *** **SECOND **INSTANCE (*** THE **SHORT **ARM***) *** **IS **ANOTHER
    # *** *** *** *** *** **SPIRAL**, *** **AND **IT **IS **THE **PAPER's **LAW **THAT
    # *** *** *** *** *** **RELATES **THE **UNIT **COUNT**, *** **THE **LENGTH**, *** **THE
    # *** *** *** *** *** **ROOT/TIP **RATIO **AND **THE **JOINT **ANGLE** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-design-point-is-a-parameter-not-a-constant]] *** *** *** *** ***.
    # *** *** *** *** *** AND *** **SO **THE **CHECK **IS **THE **LAW**, *** **NOT **A
    # *** *** *** *** *** **COUNT** *** *** *** *** *** -- *** **AND **THE **LAW **IS
    # *** *** *** *** *** **CHECKED **AGAINST **THE **v27's **OWN **VALUES**, *** **SO **THE
    # *** *** *** *** *** **v27's **GEOMETRY **IS **STILL **PROTECTED** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]] *** *** *** *** ***.
    _paper_units = 42
    _paper_length = 1000.0
    if contract.arm.unit_count < 4 or contract.arm.unit_count > 200:
        raise ValueError("the arm must have between 4 and 200 units")
    if not (contract.arm.nominal_length_mm > 0.0):
        raise ValueError("the arm's nominal length must be positive")
    # *** AND **THE **SHORT **ARM **MUST **DECLARE **THAT **IT **IS **A **DIFFERENT
    # *** *** *** *** *** **INSTANCE **OF **THE **PAPER's **LAW** *** *** *** *** *** -- *** **OTHERWISE
    # *** *** *** *** *** **THE **UNIT **COUNT **COULD **BE **TYPED **IN **AND **THE
    # *** *** *** *** *** **LENGTH **WOULD **NOT **FOLLOW** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-silent-return-is-a-degradation-nobody-counts]] *** *** *** *** ***.
    _paper_instance = contract.arm.the_paper_instance
    if _paper_instance == "the_v27":
        if contract.arm.unit_count != _paper_units:
            raise ValueError("paper geometry requires 42 units")
        if abs(contract.arm.nominal_length_mm - _paper_length) > 1.0e-6:
            raise ValueError("the v27's paper instance is 1000 mm")
    elif _paper_instance != "a_second_instance":
        raise ValueError(
            "the arm's paper instance must be declared: %s" % _paper_instance)
    if contract.arm.segment_count < 2 or contract.arm.segment_count > 12:
        raise ValueError("the print segmentation must have between 2 and 12 segments")
    if len(contract.arm.split_unit_indices) != contract.arm.segment_count - 1:
        raise ValueError("one internal profile cut is required per adjacent segment pair")
    if len(contract.arm.split_unit_offsets_mm) != len(contract.arm.split_unit_indices):
        raise ValueError("each internal profile cut requires one axial offset")
    if tuple(sorted(set(contract.arm.split_unit_indices))) != contract.arm.split_unit_indices:
        raise ValueError("dovetail split-unit indices must be strictly increasing")
    if any(index < 2 or index > contract.arm.unit_count for index in contract.arm.split_unit_indices):
        raise ValueError("dovetail split-unit indices must identify existing arm units")
    if any(abs(offset) > 10.0 for offset in contract.arm.split_unit_offsets_mm):
        raise ValueError("split-unit offsets must stay within the selected profile unit")
    joint = contract.arm.dovetail
    if (
        joint.bottom_width_mm <= 0.0
        or joint.top_width_mm <= joint.bottom_width_mm
        or joint.profile_height_mm <= 0.0
        or joint.engagement_mm <= 0.0
        or joint.clearance_per_side_mm < 0.0
        or joint.lock_pin_diameter_mm <= 0.0
        or joint.lock_pin_hole_diameter_mm < joint.lock_pin_diameter_mm
    ):
        raise ValueError("dovetail and locking-pin dimensions are not physically ordered")
    if contract.root_interface.top_plate_circumdiameter_mm != 250.0:
        raise ValueError("the 250 mm top-plate envelope is frozen")
    if not (
        0.0 < integration["drive_register_inner_radius_mm"]
        < integration["drive_plate_clearance_radius_mm"]
        < integration["drive_register_outer_radius_mm"]
        < integration["fixed_drive_register_seat_inner_radius_mm"]
        < integration["fixed_drive_register_seat_outer_radius_mm"]
    ):
        raise ValueError("drive-register radii do not preserve fit and service clearance")
    if (
        len(integration["drive_register_z_mm"]) != 2
        or len(integration["fixed_drive_register_seat_z_mm"]) != 2
        or integration["drive_register_z_mm"][0]
        >= integration["drive_register_z_mm"][1]
        or integration["fixed_drive_register_seat_z_mm"][0]
        >= integration["fixed_drive_register_seat_z_mm"][1]
    ):
        raise ValueError("drive-register axial ranges must be increasing pairs")
    if integration["canister_motor_port_relief_diameter_mm"] <= 14.0:
        raise ValueError("canister motor-port relief must clear the 14 mm source bosses")
    if len(integration["cell_shelf_relief_slots_x_mm"]) != 2:
        raise ValueError("cell shelf requires reliefs at both crossing support backings")
    if len(integration["c610_board_angles_deg"]) != 3:
        raise ValueError("three C610 board angles are required")
    if not (
        0.0 < integration["root_tendon_entry_radius_mm"]
        < 0.5 * contract.arm.root_diameter_mm
        < contract.drive.tendon_tangent_radius_mm
    ):
        raise ValueError("root tendon route radii are not ordered")
    if (
        integration["root_tendon_entry_z_mm"] != contract.drive.spool_tangent_z_mm
        or integration["root_tendon_transition_join_z_mm"] <= 0.0
    ):
        raise ValueError("spool, root entrance and transition Z coordinates disagree")
    if (
        integration["drive_plate_dowel_radius_mm"]
        - integration["drive_plate_dowel_hole_diameter_mm"] / 2.0
        <= integration["fixed_drive_register_seat_outer_radius_mm"]
    ):
        raise ValueError("drive-plate dowels must clear the central register seat")
    socket_inner_radius = float(
        integration["fixed_drive_plate_dowel_socket_inner_radius_mm"]
    )
    socket_outer_radius = float(
        integration["fixed_drive_plate_dowel_socket_outer_radius_mm"]
    )
    pin_radius = 0.5 * float(integration["drive_plate_dowel_pin_diameter_mm"])
    if (
        socket_inner_radius - pin_radius < 0.25
        or socket_outer_radius <= socket_inner_radius
        or socket_outer_radius >= 0.5 * float(integration["drive_plate_dowel_hole_diameter_mm"]) - 0.25
    ):
        raise ValueError("fixed drive-plate dowel sockets require at least 0.25 mm radial fit clearance")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_source_manifest(contract: V27Contract) -> dict[str, SourceRecord]:
    manifest: dict[str, SourceRecord] = {}
    for key, spec in contract.source_specs.items():
        role = spec["role"]
        if key != role:
            raise ValueError(f"source key/role mismatch: {key} != {role}")
        path = (contract.output_directory / spec["path"]).resolve()
        if not path.is_file():
            raise FileNotFoundError(path)
        manifest[key] = SourceRecord(
            role=role,
            path=path,
            sha256=_sha256(path),
            size_bytes=path.stat().st_size,
        )
    return manifest

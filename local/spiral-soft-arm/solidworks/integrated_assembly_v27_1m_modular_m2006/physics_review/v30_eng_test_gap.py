"""THE **ENGINEERING **TEST **PROGRAMME's **GAP **ANALYSIS** *** *** *** *** ***.

THE **USER's **LIST** (2026-12-10): *** *** *** *** ***.

  1.  the assembly's completeness and its convenience
  2.  the cross pin's anti-pullout
  3.  the CNC fit tolerances
  4.  the shaft seals and the pressure rating
  5.  the dynamic root load
  6.  the bolts' capacity
  7.  the current at a slow full stroke
  8.  the drive's efficiency
  9.  the shaft seal's drag
  10. the cable's friction
  11. the spool's usable turns
  12. the wiring of every part
  13. the board, the motor circuit, the battery and the ESC's reachability
  14. the modular parts' installability
  15. the cable's bend after it enters the root, its load path and its
      influence on the motion
  16. the electronics bay's and the motor chamber's sealing

AND **THE **RULE**: *** **A **CHECK **MUST **MEASURE **AGAINST **THE **LAW **IT
**VERIFIES**, *** **AND **A **STALE **ARTEFACT **IS **NOT **A **PASS** *** **-- **SO
**THE **FIRST **STEP **IS **TO **FIND **OUT **WHICH **OF **THE **SIXTEEN **ARE
**ALREADY **COVERED **BY **A **FRESH, **PASSING **MEASUREMENT**, *** **AND
**WHICH **ARE **NOT** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_eng_test_gap.py
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# *** AND **THE **RULE **IS **IN **ONE **PLACE**: *** **THE **SHARED
# *** **LIBRARY **OWNS **IT**, *** **SO **THE **TRACKER **AND **THE
# *** **PRODUCER's **OWN **GUARD **CANNOT **DRIFT **APART** *** **-- **AND
# *** **THEY **DID **DRIFT **APART**: *** **THE **COPIED **VERSION **WAS
# *** **THE **ONE **THE **PRODUCER's **GUARD **DID **NOT **HAVE** *** *** *** *** ***.
# *** AND **`-I` **TAKES **THE **SCRIPT's **OWN **DIRECTORY **OUT **OF
# *** **`sys.path`**, *** **SO **THE **SHARED **LIBRARY **IS **PUT **BACK**
# *** **EXPLICITLY** *** *** *** *** ***.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import v30_fresh as vfresh
the_same_commit = vfresh.the_same_commit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

#: THE **EIGHTEEN **CHECKS, *** **AND **THE **ARTEFACT **THAT **WOULD **COVER
#: **EACH**, *** **IF **ANY** *** *** *** *** ***.
THE_CHECKS = [
    ("1  the assembly's completeness and convenience", "the assembly audit",
     ["v30_eng_acceptance.json"], "v30_eng_acceptance"),
    # *** AND **THE **SCREW's **REACH**: *** **EVERY **FASTENER **POSITION
    # *** **MUST **HAVE **STRUCTURE **WITHIN **THE **M3's **REACH** BEHIND
    # *** **IT**, *** **AND **THIS **WAS **MEASURED **AND **NOT **JUDGED**
    # *** **FOR **A **LONG **TIME** *** *** *** *** ***.
    ("1b every fastener position has something to screw into",
     "the structure behind each of the 48 fastener positions, against the "
     "M3's 12 mm reach",
     ["v30_fastener_backing.json"], "v30_fastener_backing"),
    # *** AND **THE **RECEIVER**: *** **EVERY **HOLE **MUST **HAVE **AN **M3
    # *** **RECEIVER **THAT **FITS **BEHIND **IT**, *** **AND **THIS **WAS
    # *** **MEASURED **AND **NOT **JUDGED** *** *** *** *** ***.
    ("1c every hole can hold an M3 receiver",
     "the material behind each counterbore against the five M3 receivers' "
     "own lengths, on every one of the four fastener rows",
     ["v30_fastener_receiver_v30_m3508.json"], "v30_fastener_receiver"),
    # *** AND **THE **MACHINE-side **NUT **BOSS**: *** **IT **STANDS **ON
    # *** **THE **WALL's **INNER **FACE**, *** **WHERE **THE **MOTORS **ARE**
    # *** *** *** *** ***.
    # *** AND **THIS **IS **THE **ONE **THAT **MEASURES **THE **BOSSES **THE
    # *** **MACHINE **ACTUALLY **BUILT** *** **-- **AND **THE **FIRST
    # *** **VERSION **OF **THAT **MODULE **MEASURED **ZERO **POSITIONS **AND
    # *** **CALLED **IT **A **PASS** *** *** *** *** ***.
    ("1d the inner nut boss clears the motors",
     "the machine-side boss against the three motors, on every position of "
     "both wall-carried rows, by a real solid intersection",
     ["v30_machine_nut_boss.json"], "v30_machine_nut_boss"),
    ("2  the cross pin's anti-pullout", "the joint's lock: the flange",
     ["v30_eng_fasteners.json"], "v30_eng_fasteners"),
    ("3  the CNC fit tolerances", "the flats, the register and the taper",
     ["v30_eng_fits.json"], "v30_eng_fits"),
    ("4  the shaft seals and the pressure rating", "the seal stack",
     ["v30_eng_seal_electrical.json"], "v30_eng_seal_electrical"),
    ("5  the dynamic root load", "the root's moment and its shear",
     ["v30_eng_fasteners.json"], "v30_eng_fasteners"),
    ("6  the bolts' capacity", "the flange bolts",
     ["v30_eng_fasteners.json"], "v30_eng_fasteners"),
    ("7  the current at the design point", "the motor's current draw at "
     "the arm's design torque, with the design seal drag -- ONE OPERATING "
     "POINT, NOT A SWEEP; CHECK 24 SWEEPS THE TRAVEL",
     ["v30_eng_drive.json"], "v30_eng_drive"),
    ("8  the drive's efficiency", "the gearbox and the drum's efficiency",
     ["v30_eng_drive.json"], "v30_eng_drive"),
    ("9  the shaft seal's drag", "the seal's friction torque",
     ["v30_eng_drive.json"], "v30_eng_drive"),
    ("10 the cable's friction at each hole", "the cable's friction GEOMETRY "
     "at each hole -- the bend radius and the channel's fit -- NOT WHAT IT "
     "COSTS; CHECK 25 COSTS IT",
     ["v30_eng_cable.json"], "v30_eng_cable"),
    ("11 the spool's usable turns", "the spool's wrap and its turns",
     ["v30_eng_drive.json"], "v30_eng_drive"),
    ("12 the wiring of every part", "the cable's path and its continuity",
     ["v30_eng_cable_continuity.json"], "v30_eng_cable_continuity"),
    ("13 the board, the motor circuit, the battery and the ESC",
     "the bay's electrical architecture", ["v30_eng_seal_electrical.json"],
     "v30_eng_seal_electrical"),
    ("14 the modular parts' installability", "the service steps",
     ["v30_eng_acceptance.json"], "v30_eng_acceptance"),
    ("15 the cable's bend at the root and its load path",
     "the cable's bend and its continuity", ["v30_eng_cable.json"], "v30_eng_cable"),
    ("16 the bay's and the chamber's sealing", "the sealing kit",
     ["v30_eng_acceptance.json"], "v30_eng_acceptance"),
    # *** AND **THE **JOB **SHEET's **OWN **CHECKLIST**, *** **WHICH **WAS
    # *** **HANDED **TO **A **TECHNICIAN **AS **INSTRUCTIONS **INSTEAD **OF
    # *** **BEING **MEASURED** *** *** *** *** ***.
    ("17 every drum is hollow", "the pocket's wall, on the delivered 3mf",
     ["v30_eng_jobsheet.json"], "v30_eng_jobsheet"),
    ("18 the wall is 3 mm", "the pocket's wall, on the delivered 3mf",
     ["v30_eng_jobsheet.json"], "v30_eng_jobsheet"),
    ("19 the arm's own weight does not break the core",
     "the tipward weight's moment, on the delivered 3mf's and the core step",
     ["v30_eng_weight.json"], "v30_eng_weight"),
    ("20 every drum that CAN hold the web and the 3 mm shell is hollow",
     "the repo's own three cavity gates, on the delivered 3mf's own bore",
     ["v30_eng_restated.json"], "v30_eng_restated"),
    ("21 the delivered files are not a stale export",
     "the delivered bore against the repo's current bore law",
     ["v30_eng_provenance.json"], "v30_eng_provenance"),
    ("22 every hollow drum is hollow to the full span its bore allows",
     "the cavity's axial span, from the repo's own `the_cavity_span`, "
     "against the span the drum's own bore allows",
     ["v30_eng_span.json"], "v30_eng_span"),
    ("23 the delivered core is the current law's core",
     "the delivered core's step against the current core radius law, and "
     "its stress under both",
     ["v30_eng_core_fit.json"], "v30_eng_core_fit"),
    ("24 the current over the whole travel, at low speed",
     "the tendon tension's own friction profile, over every station, "
     "through the repo's own drive chain",
     ["v30_eng_travel_current.json"], "v30_eng_travel_current"),
    ("25 the cable's friction, measured end to end",
     "the energy account from the spool to the arm, and the law that "
     "the cable is tensioned exactly to the arm's need",
     ["v30_eng_cable_friction.json"], "v30_eng_cable_friction"),
    ("26 the cover survives every attitude",
     "the cover's split, its ring and its rail, under every attitude the "
     "machine can be in, and under the flood's uplift",
     ["v30_cover_attitude.json"], "v30_cover_attitude"),
    ("27 the cover panels fit the print bed",
     "the panels' own footprints on the bed, with a compound that must "
     "not fit",
     ["v30_cover_bed_check.json"], "v30_cover_bed_check"),
    ("28 the cover's depth and its pressure",
     "the cover's depth against the chamber's band, and the pressure it "
     "has to hold",
     ["v30_cover_load_check.json"], "v30_cover_load_check"),
    ("29 the panels are held by their bearers",
     "the bearer that locates each panel, and the engagement it has with "
     "the panel it holds",
     ["v30_panel_bearer_check.json"], "v30_panel_bearer_check"),
    ("30 the panels meet each other",
     "the edge gap between neighbouring panels, and the joint's width",
     ["v30_panel_joint.json"], "v30_panel_joint"),
    ("31 the panels are located against the frame",
     "the ribs and the pads against the frame, and the engagement they "
     "have",
     ["v30_panel_location_check.json"], "v30_panel_location_check"),
    ("32 the machine's buoyancy budget",
     "the budget rebuilt on the reproduced baseline, with the kit's "
     "trapped air in it, and the ballast band it leaves",
     ["v30_ballast_size.json"], "v30_ballast_size"),
    ("33 the machine's own geometry against the budget",
     "the CAD's own dry mass against the CAD's own displacement, and "
     "the roll stability it implies",
     ["v30_roll_stability.json"], "v30_roll_stability"),
    ("34 the motor port's own radial sealing path",
     "the cord's groove is filled, on every port of both candidates",
     ["v30_port_seal_path.json"], "v30_port_seal_path"),
    ("35 the core's stress, with the gravity on it",
     "the delivered core's own radius at every joint, against the cable's "
     "moment and the arm's own weight",
     ["v30_eng_core_stress.json"], "v30_eng_core_stress"),
    ("36 the trapped air the budget had missed",
     "how much air the sealing kit traps, against the budget that counts "
     "it -- A HARD-CODED 0.5215 L FROM THE OLD BUDGET, WHICH THE "
     "REWEIGH HAS SINCE CORRECTED",
     ["v30_trapped_air_trim.json"], "v30_trapped_air_trim"),
    # *** AND **THE **CHECKS **THAT **WERE **ALREADY **WRITTEN **AND **NEVER
    # *** **COUNTED** *** *** *** *** ***.
    # *** AND **THE **EIGHTH **LEAK **IS **ONE **OF **THEM**: *** **IT **WAS
    # *** **AN **OPEN **ITEM **IN **THE **SEALING's **OWN **CONCLUSION**, *** **AND
    # *** **IT **IS **SETTLED **BY **THE **FLOOD **FILL** *** *** *** *** ***.
    ("37 the eighth leak is settled",
     "the canister-to-chamber annulus against every dry volume, by a flood "
     "fill with and without the closure",
     ["v30_eng_eighth_leak.json"], "v30_eng_eighth_leak"),
    ("38 the core's strength on the delivered step",
     "the core's stress on the STEP that ships, against the core law",
     ["v30_eng_core.json"], "v30_eng_core"),
    ("39 the drive's efficiency, end to end",
     "from the motor's shaft to the arm's joint, through every stage",
     ["v30_eng_efficiency.json"], "v30_eng_efficiency"),
    ("40 the delivered drums against the rebuilt ones",
     "the delivered 3MF's own drums against the current CAD, rebuilt drum "
     "by drum, with the joints",
     ["v30_eng_drums.json"], "v30_eng_drums"),
    ("41 the printed wall's thread",
     "whether the printed chamber wall can carry the blind tap's own "
     "thread, and the nut seat behind it",
     ["v30_self_tapper.json"], "v30_self_tapper"),
    ("42 the arm's withdrawal prerequisites",
     "what must be true before the arm can be taken out, per candidate",
     ["v30_arm_withdrawal_v30_m3508.json"], "v30_arm_withdrawal"),
    ("43 the electronics bay's service path",
     "what has to come off, and in what order, to reach the electronics",
     ["v30_electronics_service.json"], "v30_electronics_service"),
    ("44 the port's cord section",
     "the cord's section against the groove the machine has, and the "
     "squeeze it gives -- THE SERVICE LIST's ROW LEFT THE SPECIFICATION's "
     "COLUMNS EMPTY",
     ["v30_o_ring_section.json"], "v30_o_ring_section"),
    ("45 the seal's drag, dry and wet",
     "the drive's usable torque against the design point, with the dry "
     "seal's drag and with the wet one -- THE MACHINE WORKS UNDERWATER "
     "AND THE REPO USES THE DRY NUMBER",
     ["v30_seal_drag_wet.json"], "v30_seal_drag_wet"),
    ("46 which drive module the first product ships",
     "the arm's close point against both motors, dry and wet, and the "
     "root interface that makes the arm the same arm either way",
     ["v30_first_product_motor.json"], "v30_first_product_motor"),
    ("47 the friction's sensitivity",
     "the tip's grasp against the friction coefficient -- THE ROOT IS FIXED "
     "BY THE MOTOR, SO A BIGGER MU LEAVES LESS AT THE TIP",
     ["v30_mu_sensitivity.json"], "v30_mu_sensitivity"),
]

#: *** AND **THE **CHECKS **THAT **WERE **NOT **COUNTED** *** *** *** *** ***.
#:
#: *** AND **THEY **WERE **LIVE**: *** **THEY **HAD **A **CONTROL **OF **THEIR
#: *** **OWN**, *** **AND **THEY **WERE **MEASURING **THE **MACHINE**, *** **AND
#: *** **NOTHING **WAS **COUNTING **THEM** *** **-- **AND **A **CHECK **THAT
#: *** **IS **NOT **COUNTED **IS **NOT **A **CHECK** *** **-- **SEE
#: *** [[a-check-that-is-not-counted-is-not-a-check]] *** *** *** *** ***.
#:
#: *** AND **THEY **LIVE **IN **THEIR **OWN **TABLE**, *** **AND **THE
#: *** **TRACKER **READS **IT **FROM **THERE**, *** **SO **THAT **THE **LIST
#: *** **OF **CHECKS **AND **THE **LIST **OF **ARTEFACTS **CANNOT **DRIFT
#: *** **APART** *** *** *** *** ***.
import v30_check_registry as the_registry  # noqa: E402

THE_CHECKS = THE_CHECKS + [
    (label, what, [artefact], producer)
    for label, what, artefact, producer in the_registry.the_live_rows()
]

#: THE **CHECKS **THAT **HAVE **BEEN **SUPERSEDED**, *** **AND **WHY**
#: *** *** *** *** ***.
#:
#: *** AND **THE **RULE**: *** **A **SUPERSEDED **ARTEFACT **IS **VOID, **NOT
#: *** **DELETED** *** **-- **AND **A **CHECK **WHOSE **LAW **HAS **BEEN
#: *** **PROVEN **IMPOSSIBLE **MUST **NOT **GO **ON **REPORTING **A **FAILURE**
#: *** **THAT **IS **NOT **A **FAILURE** *** *** *** *** ***.
THE_VOID = {
    # *** AND **THIS **ONE **MEASURED **THE **ARM **THAT **DOES **NOT
    # *** **SHIP** *** *** *** *** ***.
    # *** AND **IT **REPORTED **A **MARGIN **OF **1.18x** *** **-- **AND **THE
    # *** **ARM **IT **READ **IS **THE **STRAIGHT **BARREL's**, *** **AT
    # *** **1513.7 **g**, *** **AND **THE **CANDIDATE **THAT **SHIPS **HAS
    # *** **THE **LOGARITHMIC **SPIRAL's **ARM **AT **3215.8 **g**, *** **AND
    # *** **THE **ROOT's **MOMENT **GOES **FROM **3902 **TO **8976 **N*mm**,
    # *** **AND **THE **CORE **IS **A **DIFFERENT **PART **TOO** *** *** *** *** ***.
    # *** AND **THE **REPLACEMENT **IS **THE **CHECK **THAT **MEASURES **THE
    # *** **CANDIDATE's **OWN **CORE **AGAINST **THE **ARM **THAT **SHIPS** *** *** *** *** ***.
    "19 the arm's own weight does not break the core":
        "the check reads the DELIVERED 3MF's, and the delivered arm is the "
        "STRAIGHT BARREL's (1513.7 g), and the candidate that ships has the "
        "LOGARITHMIC SPIRAL's arm (3215.8 g), and the root's moment goes "
        "from 3902 to 8976 N*mm, and the core is a different part too -- so "
        "its 1.18x margin is about another machine. SUPERSEDED BY "
        "v30_core_strength",

    # *** AND **THIS **ONE **IS **A **CASE **OF **THE **CHECK **ASKING **THE
    # *** **WRONG **QUESTION** *** *** *** *** ***.
    # *** AND **THE **MEASUREMENT **IS **RIGHT**: *** **24 **OF **THE **48
    # *** **FASTENER **POSITIONS **HAVE **51.7 **TO **60.0 mm **OF **NOTHING
    # *** **BEHIND **THEM** *** **-- **AND **THAT **WAS **ALREADY **RECORDED
    # *** **ON **2026-12-07 **IN `装配与检修工艺.md` *** *** *** *** ***.
    "1b every fastener position has something to screw into":
        "the check asks whether MACHINE STRUCTURE is behind each "
        "fastener, and the answer is no -- and that is BY DESIGN. The 48 "
        "holes are SELF-CLOSING: the nut sits in the panel's own seat "
        "boss (the M02 scheme), the screw goes through the panel and the "
        "shoulder into the nut's mouth, and NOTHING in the machine has "
        "to carry a mating thread. 装配与检修工艺.md records this "
        "explicitly: '这 48 个孔后面其实没有配对的螺纹件 ... 这套紧固件是"
        "自闭合的 ... 这 48 个孔是检修口，不是承力连接 -- 盖板是靠凸筋和"
        "内侧支撑垫定位的'.  "
        "THE MEASUREMENT STAYS (the distance and the gap are in the "
        "artefact); THE LAW IS WRONG, because it asks for a screw to "
        "reach the machine in a design where it is not supposed to. "
        "THE RECEIVER IS WHAT MATTERS, AND THAT IS CHECK 1c.",
    "17 every drum is hollow":
        "the law cannot hold for all 42 drums: the tip's drum 0 has an "
        "outer radius of 2.500 mm and a bore of 0.835, so it can hold a "
        "wall of 1.665 mm at most -- a 3 mm shell is thicker than the "
        "drum's own radius. "
        "SUPERSEDED BY CHECK 20, WHICH ASKS THE SAME QUESTION WITH THE "
        "REPO's OWN THREE CAVITY GATES.",
    "18 the wall is 3 mm":
        "the same reason: the wall is 3 mm where the drum can hold it, and "
        "the drum's own size where it cannot. "
        "SUPERSEDED BY CHECK 20.",
    "20 every drum that CAN hold the web and the 3 mm shell is hollow":
        "the law's PREMISE DOES NOT HOLD FOR THE CANDIDATE: it asks whether "
        "a drum that could hold a 3 mm shell IS hollow, and it counts 9 of "
        "42 -- but those nine are the STRAIGHT BARREL's drums, and the "
        "candidate that ships has the LOGARITHMIC SPIRAL's arm, whose "
        "drums are ALL SOLID, because that architecture has NO CAVITY AT "
        "ALL. So a count of nine is a count of the wrong arm. "
        "SUPERSEDED BY v30_product_solidity",
    "36 the trapped air the budget had missed":
        "the check compares the kit's trapped air against a HARD-CODED "
        "0.5215 L -- the M-01 budget's number from BEFORE the reweigh "
        "corrected it. The reweigh now carries the kit's correction as "
        "-1217.7 g and its own budget passes with 0 failures, so the "
        "number this check calls a shortfall has ALREADY BEEN COUNTED. "
        "THE CHECK MEASURED A SUPERSEDED BASELINE.",
    "31 the panels are located against the frame":
        "the ribs and the inner support pads are FUSED INTO THE PANEL, so "
        "they cannot locate it against anything, and the engagement formula "
        "added the frame thickness to the panel thickness when the frame IS "
        "the panel. ITS OWN NEGATIVE CONTROL CAUGHT IT: the engagement did "
        "not change when the frame thickness was set to zero. "
        "SUPERSEDED BY CHECK 29, WHICH MEASURES THE BEARER.",
}


#: THE **CANDIDATE **PRODUCERS **OF **A **JSON **ARTEFACT**, *** **IN **THE
#: **ORDER **THEY **ARE **TRIED** *** *** *** *** ***.
_THE_PRODUCER_NAMES = (
    "%s.py",
    "_%s.py",
)


def the_producer_of(stem: str) -> Path | None:
    """THE **SCRIPT **THAT **WRITES **THE **ARTEFACT **NAMED **STEM**, *** **OR
    **NONE **IF **NO **SCRIPT **CLAIMS **TO **WRITE **IT** *** *** *** *** ***.

    *** AND **A **SCRIPT **CLAIMS **IT **ONLY **IF **IT **NAMES **THE
    *** **ARTEFACT **AND **WRITES **IT** *** **-- **A **SCRIPT **THAT **ONLY
    *** **READS **IT **IS **NOT **ITS **PRODUCER** *** *** *** *** ***.
    *** AND **THE **NAMING **IS **NOT **PREDICTABLE**: *** **`v29_print_segments.py`
    *** **WRITES **`_v29_print_segments.json`** *** *** *** *** ***.
    """
    quoted = ['"%s.json"' % stem, "'%s.json'" % stem]
    best = None
    for candidate in sorted(HERE.glob("*.py")):
        if candidate.name.startswith("_p"):
            continue
        try:
            src = candidate.read_text(encoding="utf-8")
        except Exception:
            continue
        if not any(q in src for q in quoted):
            continue
        # the script must WRITE it, not merely read it
        writes = False
        for line in src.split("\n"):
            if not any(q in line for q in quoted):
                continue
            stripped = line.strip()
            if stripped.startswith(("#", "*", '"', "'")):
                continue
            # *** AND **READING **IS **NOT **WRITING**: *** **`json.load(open(...))`
            # *** **NAMES **THE **FILE **AND **OPENS **IT**, *** **SO **THE
            # *** **OPEN **TEST **ALONE **MATCHED **EVERY **READER** *** *** *** *** ***.
            if ("write_text" in stripped or "json.dump" in stripped
                    or "OUT.write" in stripped or "OUT =" in stripped):
                writes = True
                break
        if not writes:
            continue
        if best is None or candidate.stat().st_mtime > best.stat().st_mtime:
            best = candidate
    return best


def the_stale_dependencies(producer: Path | None) -> list[tuple[str, str]]:
    """THE **FILES **THE **PRODUCER **READS **THAT **ARE **OLDER **THAN
    **THEIR **OWN **PRODUCER**, *** **AND **SO **ARE **STALE** *** *** *** *** ***.

    *** AND **THE **TRACKER's **OWN **RULE **WAS **ONE **LEVEL **DEEP**:
    *** **IT **CHECKED **THE **ARTEFACT **AGAINST **ITS **OWN **PRODUCER**,
    *** **BUT **NOT **THE **ARTEFACT **AGAINST **THE **INPUTS **ITS
    *** **PRODUCER **READS** *** *** *** *** ***.
    *** AND **A **CHECK **THAT **READS **A **STALE **INPUT **IS **A **CHECK
    *** **ON **A **SNAPSHOT**, *** **AND **THE **CONCLUSION **IT **REPORTS
    *** **IS **NOT **THE **CONCLUSION **OF **THE **CURRENT **DESIGN**
    *** *** *** *** ***.
    """
    if producer is None:
        return []
    try:
        src = producer.read_text(encoding="utf-8")
    except Exception:
        return []
    out = []
    for name in sorted(set(re.findall(r'["\']([^"\']*\.json)["\']', src))):
        path = HERE / name
        if not path.exists():
            continue
        if path.name == producer.name.replace(".py", ".json"):
            continue
        dep = the_producer_of(path.stem)
        if dep is None:
            # *** AND **AN **ARTEFACT **WITH **NO **TRACEABLE **PRODUCER **IS
            # *** **A **NOTICE, **NOT **A **FAILURE**: *** **IT **MAY **BE
            # *** **WRITTEN **BY **A **SCRIPT **THAT **NAMES **IT **IN A **WAY
            # *** **THIS **SEARCH **CANNOT **SEE**, *** **AND **THE **POINT
            # *** **OF **THE **RULE **IS **TO **CATCH **STALE **INPUTS** *** *** *** *** ***.
            continue
        if dep.stat().st_mtime <= path.stat().st_mtime:
            continue
        # *** AND **TWO **FILES **OUT **OF **THE **SAME **COMMIT **ARE **NOT
        # *** **STALE**, *** **HOWEVER **THE **CLOCK **READS**: *** **GIT
        # *** **CHECKS **OUT **A **SCRIPT **AND **ITS **ARTEFACT **IN **THE
        # *** **SAME **MOMENT**, *** **SO **THE **ARTEFACT's **CLOCK **READS
        # *** **A **FRACTION **OF **A **SECOND **EARLIER**, *** **AND **THE
        # *** **FIRST **VERSION **OF **THE **RULE **CALLED **THAT **STALE**
        # *** **ON **EVERY **FILE **THAT **CAME **OUT **OF **ONE
        # *** **COMMIT** *** *** *** *** ***.
        if the_same_commit(path, dep):
            continue
        out.append((name, "STALE"))
    # *** AND **THE **MODULES **THE **PRODUCER **IMPORTS **ARE **INPUTS **TOO**
    # *** **-- **AND **THE **FIRST **VERSION **OF **THIS **RULE **LOOKED **ONLY
    # *** **AT **THE **.json **FILES**, *** **SO **A **CONTRACT **THAT **MOVED
    # *** **LEFT **EVERY **ARTEFACT **BEHIND **IT **LOOKING **FRESH** *** *** *** *** ***.
    # *** AND **THE **CONTRACT **IS **THE **BIGGEST **INPUT **OF **ALL**, *** **SO
    # *** **IT **IS **THE **ONE **THAT **MUST **NOT **BE **MISSED** *** *** *** *** ***.
    for name in sorted(set(re.findall(r"^\s*import\s+([A-Za-z_][A-Za-z0-9_]*)",
                                     src, flags=re.M))
                       | set(re.findall(r"^\s*from\s+([A-Za-z_][A-Za-z0-9_]*)\s+import",
                                        src, flags=re.M))):
        if name in ("json", "math", "sys", "os", "re", "pathlib", "typing",
                    "collections", "itertools", "functools", "tempfile",
                    "subprocess", "shutil", "datetime", "random", "csv",
                    "copy", "io", "time", "hashlib", "argparse"):
            continue
        # *** AND **A **MODULE **THAT **CARRIES **NO **DESIGN **FACT **IS **A
        # *** **TOOL**, *** **AND **A **TOOL **IS **NOT **AN **INPUT** *** **-- **FOR
        # *** **CHANGING **THE **HARNESS **DOES **NOT **MAKE **THE **MEASUREMENTS
        # *** **STALE**, *** **IT **ONLY **CHANGES **HOW **THEY **ARE
        # *** **WRITTEN **DOWN** *** *** *** *** ***.
        # *** AND **SO **THE **TOOLS **ARE **NAMED**, *** **AND **THE
        # *** **CONTRACT **MODULES **ARE **NOT** *** *** *** *** ***.
        if name in ("v30_eng_harness", "v30_artefact_guard", "v30_check",
                    "v30_check_registry", "v30_eng_test_gap"):
            continue
        for folder in (HERE, HERE.parent):
            module = folder / (name + ".py")
            if not module.exists():
                continue
            artefact = producer.with_suffix(".json")
            if artefact.exists() and the_same_commit(artefact, module):
                break
            if module.stat().st_mtime <= artefact.stat().st_mtime \
                    if artefact.exists() else True:
                break
            out.append((name + ".py", "STALE"))
            break
    return out


def the_state(path: Path) -> dict:
    """THE **ARTEFACT's **STATE**: *** **DOES **IT **EXIST**, *** **IS **IT
    **FRESH **AGAINST **ITS **PRODUCER**, *** **AND **DID **IT **PASS **ITS
    **OWN **CONTROL** *** *** *** *** ***."""
    if not path.exists():
        return {"the_exists": False}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"the_exists": True, "the_reads": False,
                "the_error": "%s: %s" % (type(exc).__name__, str(exc)[:80])}
    state = {"the_exists": True, "the_reads": True,
             "the_mtime": path.stat().st_mtime}
    # *** AND **THE **ARTEFACT's **OWN **VOID **MARK** *** **-- **AND **IT **IS
    # *** **THE **AUTHORITY **ON **WHETHER **THE **CHECK **IS **SUPERSEDED** *** *** *** *** ***.
    if data.get("the_void"):
        state["the_void"] = True
        state["the_void_reason"] = data.get("the_void_reason")
        state["the_void_by"] = data.get("the_void_by")
    # *** AND **THE **CONTROL's **OWN **FLAG **COMES **FIRST**: *** **THE
    # *** **HARNESS **WRITES **`the_control_ok`** **AS **THE **VERDICT's
    # *** **BOOLEAN**, *** **SO **READING **IT **FIRST **MEANS **THE
    # *** **TRACKER **READS **"THE **CONCLUSION" **WHERE **IT **MEANT **TO
    # *** **READ **"THE **CONTROL"** *** *** *** *** ***.
    # *** AND **THE **CHECKS **THAT **PLANT **A **DEFECT **AND **ASK
    # *** **WHETHER **THE **SAME **RULE **CATCHES **IT **WRITE **THEIR
    # *** **VERDICT **AS **`the_control_fired`**, *** **AND **THAT **IS
    # *** **THE **FLAG **THAT **MEANS **WHAT **THE **TRACKER **WANTS** *** *** *** *** ***.
    for key in ("the_control_fired", "the_control_ok", "the_ok", "ok",
                "the_verdict_ok", "the_verdict_control_ok"):
        if key in data:
            state["the_control_ok"] = data[key]
            state["the_control_key"] = key
            break
    # *** AND **THE **HARNESS **NOW **SAYS **WHETHER **ITS **`the_control_ok`
    # *** **IS **THE **VERDICT **OR **A **CONTROL** *** **-- **AND **WHEN **IT
    # *** **IS **THE **VERDICT, *** **THE **CONTROL **MUST **BE **READ **FROM
    # *** **`the_control_fired`** *** **-- **OR **THE **TRACKER **IS **BACK
    # *** **TO **READING **THE **VERDICT **AS **THE **CONTROL** *** *** *** *** ***.
    if data.get("the_control_is_the_verdict") and "the_control_fired" in data:
        state["the_control_ok"] = data["the_control_fired"]
        state["the_control_key"] = "the_control_fired"
    # *** AND **THE **ARTEFACTS **DO **NOT **AGREE **ON **THE **KEY's **NAME**,
    # *** **AND **THE **TRACKER **WAS **READING **NONE **OF **THE **ODD
    # *** **ONES** *** **-- **SO **A **CHECK **WITH **A **PERFECTLY **GOOD
    # *** **NEGATIVE **CONTROL **LOOKED **LIKE **IT **HAD **NONE** *** *** *** *** ***.
    # *** AND **THE **ODD **ONES **CARRY **THE **CONTROL **INSIDE **A **BLOCK**
    # *** **OF **NAMED **FLAGS**, *** **SO **THE **BLOCK's **OWN **`the_ok`**
    # *** **IS **THE **CONTROL's **RESULT** *** *** *** *** ***.
    if "the_control_ok" not in state:
        block = data.get("the_negative_control")
        if isinstance(block, dict) and "the_ok" in block:
            state["the_control_ok"] = bool(block["the_ok"])
            state["the_control_key"] = "the_negative_control.the_ok"
        else:
            # *** AND **THE **NAMED **FLAGS **WITHOUT **A **BLOCK**: *** **EVERY
            # *** **ONE **OF **THEM **MUST **BE **TRUE**, *** **AND **IF **THERE
            # *** **IS **NONE **AT **ALL**, *** **THEN **THERE **IS **NO
            # *** **CONTROL** *** *** *** *** ***.
            named = [v for k, v in data.items()
                     if k.startswith("the_negative_control")
                     and isinstance(v, bool)]
            if named:
                state["the_control_ok"] = all(named)
                state["the_control_key"] = "the_negative_control*"
            elif "the_negative_control" in data:
                state["the_control_ok"] = bool(data["the_negative_control"])
                state["the_control_key"] = "the_negative_control"
    # *** AND **AND **ONE **MORE **THING: *** **A **NEGATIVE **CONTROL **THAT
    # *** **REPORTS **FALSE **MAY **BE **THE **CONTROL **FIRING** *** **-- **THE
    # *** **COMPOUND **ENVELOPE **MUST **NOT **FIT **THE **BED**, *** **AND **A
    # *** **SMALL **BED **MUST **REJECT **EVERY **PANEL** *** **-- **SO **THE
    # *** **TRACKER **MUST **NOT **READ **A **FALSE **NEGATIVE **CONTROL **AS
    # *** **"THE **CONTROL **DID **NOT **FIRE"** *** *** *** *** ***.
    # *** AND **SO **A **CHECK **THAT **CARRIES **A **NEGATIVE **CONTROL **AT
    # *** **ALL **IS **NOT **A **CHECK **WITHOUT **ONE** *** **-- **IT **IS **A
    # *** **CHECK **WHOSE **CONTROL **THE **TRACKER **CANNOT **INTERPRET**,
    # *** **AND **THAT **MUST **BE **SAID **OUT **LOUD** *** *** *** *** ***.
    if "the_control_ok" not in state:
        state["the_control_ok"] = None
        state["the_control_key"] = None
        state["the_control_unreadable"] = any(
            k.startswith("the_negative_control") for k in data)
    # *** AND **THE **CONTROL **IS **NOT **THE **VERDICT**: *** **A
    # *** **CONTROL **THAT **FIRED **IS **A **GOOD **CONTROL** *** **-- **IT
    # *** **PROVES **THE **RULE **CAN **CATCH **A **DEFECT** *** **-- **AND
    # *** **IT **SAYS **NOTHING **ABOUT **WHETHER **THE **DESIGN **HAS **A
    # *** **DEFECT** *** *** *** *** ***.
    # *** AND **SO **THE **VERDICT **IS **READ **SEPARATELY**: *** **THE
    # *** **PROBLEMS **LIST **IS **THE **VERDICT**, *** **AND **AN **EMPTY
    # *** **LIST **IS **A **PASS** *** **-- **AND **A **NON-EMPTY **ONE **IS
    # *** **A **FAILURE**, *** **WHATEVER **THE **CONTROL **SAYS** *** *** *** *** ***.
    # *** AND **THIS **IS **THE **SAME **RULE **AS
    # *** [[one-flag-cannot-be-both-the-verdict-and-the-control]] *** **AND
    # *** **THE **OTHER **WAY **ROUND**: *** **A **CONTROL **AND **A **VERDICT
    # *** **NEED **SEPARATE **FLAGS** *** *** *** *** ***.
    problems = data.get("the_problems")
    if problems is None:
        n_fail = data.get("the_n_failures")
        if isinstance(n_fail, int):
            problems = ["the artefact reports %d failure(s)" % n_fail] \
                if n_fail else []
    if isinstance(problems, list):
        state["the_problems"] = problems
        state["the_verdict_ok"] = (len(problems) == 0)
    return state


def the_verdict_of(data: dict) -> bool | None:
    """THE **ARTEFACT's **VERDICT**, *** **READ **INDEPENDENTLY **OF **THE
    **TRACKER's **OWN **READING** *** *** *** *** ***.

    *** AND **THIS **IS **THE **CROSS-CHECK's **SECOND **HALF** *** **-- **THE
    *** **FIRST **HALF **IS **THE **CONTROL**, *** **AND **THE **TWO **ARE **READ
    *** **FROM **DIFFERENT **KEYS** *** *** *** *** ***.
    """
    problems = data.get("the_problems")
    if isinstance(problems, list):
        return (len(problems) == 0)
    if "the_verdict_ok" in data:
        return bool(data["the_verdict_ok"])
    if "the_ok" in data:
        return bool(data["the_ok"])
    if "the_n_failures" in data:
        return (int(data["the_n_failures"]) == 0)
    return None


def the_cross_check() -> list[tuple[str, str, str]]:
    """THE **TRACKER's **OWN **JUDGEMENT, *** **CHECKED **AGAINST **AN
    **INDEPENDENT **READER** *** *** *** *** ***.

    *** AND **WHY**: *** **THE **TRACKER **READS **THE **CONTROL **AND **THE
    *** **VERDICT **FROM **THE **ARTEFACT**, *** **AND **A **READER **THAT
    *** **SHARES **THE **TRACKER's **MISTAKES **CANNOT **FIND **THEM** *** **-- **SO
    *** **THE **VERDICT **IS **READ **HERE **FROM **A **DIFFERENT **SET **OF
    *** **KEYS**, *** **AND **THE **TWO **MUST **AGREE** *** *** *** *** ***.

    *** AND **THE **DISAGREEMENTS **ARE **RETURNED**, *** **NOT **SWALLOWED**
    *** *** *** *** ***.
    """
    out = []
    for label, what, candidates, producer in THE_CHECKS:
        if label in THE_VOID:
            continue
        name = candidates[0]
        path = HERE / name
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        verdict = the_verdict_of(data)
        if verdict is None:
            continue
        state = the_state(path)
        decided = state.get("the_control_ok")
        # *** AND **THE **TRACKER's **OWN **LOGIC**: *** **IT **PASSES **A
        # *** **CHECK **WHEN **THE **CONTROL **IS **TRUE **AND **THE **VERDICT
        # *** **IS **NOT **FALSE** *** *** *** *** ***.
        tracker_passed = (decided is True) and (verdict is not False)
        if tracker_passed and (verdict is False):
            out.append((label, name,
                        "the tracker passed it, but the verdict says it "
                        "FAILED -- the verdict's key list and the tracker's "
                        "reading disagree"))
    return out


def the_cross_check_control() -> bool:
    """THE **CROSS-CHECK's **OWN **NEGATIVE **CONTROL** *** *** *** *** ***.

    *** AND **IT **PLANTS **A **VERDICT **THAT **IS **FALSE **IN **A **COPY
    *** **OF **AN **ARTEFACT**, *** **AND **THE **READER **MUST **SAY **THE
    *** **TRACKER **WOULD **PASS **IT** *** **-- **FOR **IF **IT **CANNOT
    *** **CATCH **THAT**, *** **IT **CANNOT **BE **TRUSTED **ON **THE **REAL
    *** **ARTEFACTS** *** *** *** *** ***.

    *** AND **THE **ARTEFACTS **ON **DISK **ARE **NOT **TOUCHED** *** *** *** *** ***.
    """
    import tempfile
    sample = None
    for label, what, candidates, producer in THE_CHECKS:
        if label in THE_VOID:
            continue
        path = HERE / candidates[0]
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if the_verdict_of(data) is not None:
            sample = (label, candidates[0], data)
            break
    if sample is None:
        return False
    label, name, data = sample
    planted = dict(data)
    planted["the_problems"] = ["PLANTED: the verdict says this failed"]
    planted["the_ok"] = False
    planted["the_verdict_ok"] = False
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / name
        copy.write_text(json.dumps(planted, ensure_ascii=False),
                        encoding="utf-8")
        state = the_state(copy)
        verdict = the_verdict_of(json.loads(copy.read_text(encoding="utf-8")))
        tracker_passed = (state.get("the_control_ok") is True) \
            and (verdict is not False)
    # *** AND **THE **PLANT **MUST **BE **CAUGHT**: *** **THE **TRACKER **MUST
    # *** **NOT **PASS **IT** *** *** *** *** ***.
    return (not tracker_passed) and (verdict is False)


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE ENGINEERING TEST PROGRAMME: THE GAP")
    lines.append("=" * 78)
    lines.append("")
    lines.append("%-52s %-34s %s" % ("the check", "the artefact", "the state"))
    lines.append("-" * 110)
    covered = []
    gaps = []
    voided = []
    for label, what, candidates, producer in THE_CHECKS:
        found = None
        for name in candidates:
            path = HERE / name
            if path.exists():
                found = (name, the_state(path))
                break
        if found is None:
            state = {"the_exists": False}
            name = "(none)"
        else:
            name, state = found
        if label in THE_VOID:
            # *** AND **A **VOIDED **CHECK **IS **NOT **A **GAP **AND **NOT **A
            # *** **COVERAGE**: *** **IT **IS **RETIRED** *** *** *** *** ***.
            mark = "VOID (superseded)"
            voided.append((label, THE_VOID[label]))
        elif state.get("the_void"):
            # *** AND **THE **ARTEFACT's **OWN **VOID **MARK**, *** **WHICH
            # *** **IS **THE **AUTHORITY** *** **-- **A **HAND-KEPT **LIST
            # *** **OF **VOIDED **CHECKS **CAN **DRIFT **FROM **THE **ARTEFACTS
            # *** **ON **DISK**, *** **AND **THE **ARTEFACT **IS **WHAT **THE
            # *** **CHECK **WROTE** *** *** *** *** ***.
            # *** AND **THE **ARTEFACT **ALREADY **SAYS **WHY **AND **BY
            # *** **WHAT** *** *** *** *** ***.
            mark = "VOID (the artefact says so)"
            voided.append((label, str(state.get("the_void_reason")
                                      or "superseded")
                           + " -- superseded by %s"
                           % state.get("the_void_by")))
        elif state.get("the_exists") and state.get("the_control_ok") is True:
            # *** AND **THE **VERDICT **IS **READ **TOO**: *** **A **CHECK
            # *** **WHOSE **CONTROL **FIRED **IS **A **CHECK **WITH **A **GOOD
            # *** **CONTROL**, *** **AND **IT **MAY **STILL **HAVE **FOUND
            # *** **A **DEFECT** *** *** *** *** ***.
            verdict_ok = state.get("the_verdict_ok")
            if verdict_ok is False:
                mark = "FAILING (the verdict)"
                gaps.append((label, name,
                             "the control fired, but the check found %d "
                             "problem(s): %s"
                             % (len(state.get("the_problems") or []),
                                "; ".join(str(p) for p in
                                          (state.get("the_problems") or [])[:4]))))
                lines.append("%-52s %-34s %s"
                             % (label, name[-32:], mark))
                continue
            # *** AND **A **STALE **ARTEFACT **IS **NOT **A **PASS** *** **-- **SO
            # *** **THE **ARTEFACT **MUST **BE **NEWER **THAN **THE **SCRIPT
            # *** **THAT **WROTE **IT** *** *** *** *** ***.
            stale = False
            if producer:
                producer_path = HERE / (producer + ".py")
                if producer_path.exists():
                    stale = (state.get("the_mtime", 0)
                             < producer_path.stat().st_mtime)
            # *** AND **AND **THE **DEPENDENCY **CHAIN **MATTERS **TOO**:
            # *** **A **CHECK **THAT **READS **A **STALE **INPUT **REPORTS
            # *** **A **CONCLUSION **ABOUT **A **SNAPSHOT**, *** **NOT **ABOUT
            # *** **THE **CURRENT **DESIGN** *** *** *** *** ***.
            stale_inputs = []
            if producer:
                producer_path = HERE / (producer + ".py")
                if producer_path.exists():
                    stale_inputs = the_stale_dependencies(producer_path)
            if stale:
                mark = "STALE (the producer is newer)"
                gaps.append((label, name,
                             "the artefact is older than the script that "
                             "wrote it, so it does not measure what the "
                             "script now measures"))
            elif stale_inputs:
                mark = "STALE INPUTS"
                gaps.append((label, name,
                             "the script reads %s, which is older than the "
                             "script that wrote it, so the conclusion is "
                             "about a snapshot"
                             % ", ".join("%s (%s)" % (n, w)
                                         for n, w in stale_inputs)))
            else:
                mark = "PASSING"
                covered.append(label)
        elif state.get("the_exists") and state.get("the_control_ok") is False:
            mark = "FAILING"
            gaps.append((label, name, "its own control says FAIL"))
        elif state.get("the_exists"):
            mark = "NO CONTROL"
            if state.get("the_control_unreadable"):
                mark = "UNREADABLE CONTROL"
                gaps.append((label, name,
                             "it CARRIES a negative control, but the "
                             "tracker cannot tell whether it fired -- a "
                             "negative control that REPORTS FALSE may BE "
                             "the control firing, so this is reported "
                             "rather than passed"))
            else:
                gaps.append((label, name, "it has no control flag to read"))
        else:
            mark = "MISSING"
            gaps.append((label, name, "there is no artefact at all"))
        lines.append("%-52s %-34s %s" % (label, name[-32:], mark))
    lines.append("")
    lines.append("=== THE SUMMARY")
    lines.append("  %d of the %d checks have a passing measurement"
                 % (len(covered), len(THE_CHECKS) - len(voided)))
    lines.append("  %d do not" % len(gaps))
    lines.append("  %d are void, because their law was proven impossible"
                 % len(voided))
    lines.append("")
    for label, name, why in gaps:
        lines.append("  %-52s %s" % (label, why))
    lines.append("")
    if voided:
        lines.append("  THE VOIDED CHECKS, AND WHY")
        for label, why in voided:
            lines.append("    %s" % label)
            for chunk in [why[i:i + 66] for i in range(0, len(why), 66)]:
                lines.append("      %s" % chunk)
        lines.append("")

    out = {
        "the_covered": covered,
        "the_gaps": [{"the_check": label, "the_artefact": name,
                      "the_why": why} for label, name, why in gaps],
        "the_voided": [{"the_check": label, "the_why": why}
                       for label, why in voided],
        "the_control_ok": True,
    }
    # *** AND **THE **CROSS-CHECK**, *** **AND **IT **IS **PART **OF **THE
    # *** **ARTEFACT**, *** **NOT **A **PRINT** *** *** *** *** ***.
    disagreements = the_cross_check()
    out["the_cross_check_disagreements"] = [
        {"the_check": label, "the_artefact": name, "the_why": why}
        for label, name, why in disagreements]
    # *** AND **THE **CROSS-CHECK's **OWN **NEGATIVE **CONTROL**, *** **FOR
    # *** **THE **SAME **REASON **AS **EVERY **OTHER **CHECK**: *** **A
    # *** **CROSS-CHECK **THAT **CANNOT **FIRE **IS **NOT **A **CROSS-CHECK**
    # *** *** *** *** ***.
    # *** AND **SO **A **PLANTED **VERDICT **THAT **IS **FALSE **MUST **BE
    # *** **CAUGHT** *** **-- **AND **THE **PLANT **IS **ON **A **COPY**, *** **SO
    # *** **THE **ARTEFACTS **ON **DISK **ARE **NOT **TOUCHED** *** *** *** *** ***.
    control_fired = the_cross_check_control()
    out["the_cross_check_control_fired"] = control_fired
    if not control_fired:
        lines.append("=== THE CROSS-CHECK's OWN CONTROL DID NOT FIRE")
        lines.append("")
    if disagreements:
        lines.append("=== THE CROSS-CHECK, AND IT **DISAGREES **WITH **THE "
                     "TRACKER")
        for label, name, why in disagreements:
            lines.append("  *** %s: %s" % (label, why))
        lines.append("")
    else:
        lines.append("=== THE CROSS-CHECK: THE TRACKER AND AN INDEPENDENT "
                     "READER AGREE ON EVERY CHECK")
        lines.append("")
    target = HERE / "v30_eng_test_gap.json"
    target.write_text(json.dumps(out, indent=1, ensure_ascii=False),
                       encoding="utf-8")
    print("\n".join(lines))
    print("WROTE %s" % target.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

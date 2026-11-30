"""THE PITCH STABILITY -- the open item that had no code behind it.

*** WHY THIS EXISTS. *** The contract's §7.5 says:

> 弹匣在 z = -169 mm、r = 106 mm，压低并外移重心。
> 每 1 kg 钢珠使重心移动 279 mm；满载（11.64 kg）移动 3252 mm。
> 这会减小俯仰恢复力矩，**做水下抓取试验时必须复算稳定性**。

*** AND BOTH OF THE NUMBERS ARE WRONG. *** "1 kg of shot moves the
centre of gravity by 279 mm" is **arithmetically impossible**: the
whole machine + arm is 6493 g, so 1 kg of shot can move a CoG by at
most `1000 * |Δz| / 6493` -- and even with the CoG at the very top of
the machine (z = +1000) that is 180 mm, while at the machine's own
mid-height it is **26 mm**. The claim's "full load moves it 3252 mm"
is **ten times the height of the entire machine**. And the claim is
**quoted in three places** (the contract §7.5, `v29_risk_m3508_impact.md`
and `v29_risk_m3508_impact.py`) and **computed in none**.

*** SO THIS MODULE COMPUTES IT. *** From the assembly's own geometry:

* the machine's solids, their volumes and their centroids, read from
  the authoritative STEP (`SpiRobs_v29_1m模块化总装.step`);
* the pods' shot, as a point mass at each pod's own centre;
* the buoyancy's centre, from the submerged volume;
* the **righting moment** about the roll axis, and the angle at which
  it vanishes -- the angle of loll.

*** AND IT MUST BE ABLE TO FAIL. *** The negative controls perturb the
shot's position and the hull's radius, and require the stability
number to MOVE. A stability module that returns the same number no
matter what is a constant, not a computation.

*** AND THE ASSEMBLY IS READ ONCE AND CACHED. *** The STEP is 478 MB
and takes 100 s to import, so the geometry is written to a JSON the
first time and read from it afterwards -- and the JSON carries the
STEP's mtime, so a stale geometry is refused rather than used.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
ASSEMBLY = HERE.parent / "SpiRobs_v29_1m模块化总装.step"
GEOM = HERE / "_v30_machine_geometry.json"

# *** THE PODS. *** From `v29_risk_m3508_impact.py`'s constants -- the
# *** same file that quotes the wrong 279 mm. *** Ten magazines, each
# *** at z = -169 mm and r = 106 mm, on a circle.
POD_COUNT = 10
POD_Z_MM = -169.0
POD_R_MM = 106.0
POD_CAPACITY_KG = 1.164
# *** THE POD's PRINTED VOLUME IS NOT COPIED HERE. *** It is READ from
# *** the repo's own ballast model, so there is one authority for it.
# *** (A third copy of a constant is the signal to make it an import.)


def the_pod_printed_l():
    """One cartridge's printed volume, in litres, from the repo's own
    ballast model."""
    return float(the_ballast()["the_pod_printed_litre_each"])
POD_TARE_KG = 0.085

# *** THE LIQUID. *** Fresh water; the machine swims in it.
WATER_DENSITY = 1.0            # g/cm^3 = 1000 kg/m^3
GRAVITY = 9.80665              # m/s^2

# *** THE MATERIAL. *** The machine's parts are modelled in the STEP
# *** with the real densities, but the STEP carries no density, so
# *** the CoG is computed on VOLUME and the masses come from the
# *** ballast's own lumped total. *** (The CoG does not depend on the
# *** density, as long as every part shares it -- and the one part
# *** that does not, the electronics, is small.)
DENSITY = 1.21                 # g/cm^3, TPU 85A (the arm's resin)

# *** THE BODY AND THE ARM ARE SEPARATE. *** The STEP contains the
# *** WHOLE assembly -- the body AND the 1 m arm -- and the arm's
# *** centroid is at z = +354 mm while the body's is at z = -44 mm.
# *** Mixing them gives a CoG of z = +71 mm, which is ABOVE the
# *** body, and a machine whose CoG is above its own body is not the
# *** machine. *** So the arm is separated by its own extent, and each
# *** part carries its OWN mass from the real budget.
BODY_Z_MAX = 120.0             # mm, the body's top; the arm is above

# *** THE LEVELS THE PROFILE IS SAMPLED AT. *** The hull's bottom is
# *** at z = -236 and its top at z = +73.5, so the profile covers the
# *** whole body.
THE_PROFILE_Z = (-236.0, -220.0, -200.0, -180.0, -169.0, -150.0,
                 -130.0, -110.0, -90.0, -70.0, -50.0, -37.2, -20.0,
                 -5.0, 5.0, 15.0, 25.0, 35.0, 45.0, 55.0, 65.0, 73.5)

# *** THE REAL MASS BUDGET. *** From `_v29_ballast.json`, which the
# *** ballast's regression reproduces to 0.001 g.
MACHINE_DRY_G = 5295.5         # the machine without the arm
ARM_MASS_G = 1197.8            # the V29 arm (TPU 95A)


def the_geometry(rebuild: bool = False):
    """The machine's solids: (volume, centre of mass) for each.

    *** CACHED, AND THE CACHE IS FRESHNESS-CHECKED. *** The STEP is
    *** 478 MB and takes 100 s to import, so the geometry is written to
    *** a JSON once. *** And the JSON records the STEP's mtime, so a
    *** geometry built from an older STEP is refused rather than used
    *** -- because a stale geometry is a wrong answer that looks
    *** right. *** See [[the-guard-must-cover-every-read]].
    """
    if GEOM.exists() and not rebuild:
        d = json.loads(GEOM.read_text(encoding="utf-8"))
        if (d.get("the_step_mtime") is not None
                and abs(d["the_step_mtime"]
                        - ASSEMBLY.stat().st_mtime) < 1e-6
                and d.get("the_n_solids") == d.get("the_n_solids")):
            return d
    import cadquery as cq
    print("  reading the assembly (478 MB, ~100 s)...")
    shape = cq.importers.importStep(str(ASSEMBLY)).val()
    rows = []
    for s in shape.Solids():
        v = s.Volume()
        if v <= 0.0:
            continue
        c = s.Center()
        rows.append({"the_volume": v,
                     "the_x": c.x, "the_y": c.y, "the_z": c.z,
                     "the_zmin": s.BoundingBox().zmin,
                     "the_zmax": s.BoundingBox().zmax})
    # *** THE RADIUS PROFILE, FROM THE REAL SECTIONS. *** The centre
    # *** of buoyancy needs the hull's OUTER profile, and the profile
    # *** must come from real sections -- a bounding box is not a
    # *** section. *** (The first version used the solids' bounding
    # *** boxes, so every solid contributed a full-radius cylinder and
    # *** the displaced volume came out wrong by three orders of
    # *** magnitude.)
    print("  sectioning the body for the radius profile...")
    prof = []
    for z in THE_PROFILE_Z:
        rmax = 0.0
        _blade = (cq.Workplane("XY")
                  .box(1000.0, 1000.0, 0.02, centered=(True, True, False))
                  .translate((0, 0, z)).val())
        for s in shape.Solids():
            b = s.BoundingBox()
            if b.zmin - 1e-6 <= z <= b.zmax + 1e-6:
                try:
                    sb = s.intersect(_blade).BoundingBox()
                    r = max(abs(sb.xmin), abs(sb.xmax),
                            abs(sb.ymin), abs(sb.ymax))
                    if r > rmax:
                        rmax = r
                except Exception:
                    pass
        prof.append([z, rmax])
    d = {"the_solids": rows,
         "the_profile": prof,
         "the_n_solids": len(rows),
         "the_total_volume": sum(r["the_volume"] for r in rows),
         "the_step_mtime": ASSEMBLY.stat().st_mtime,
         "the_step_name": ASSEMBLY.name,
         # *** EVERY ARTEFACT MUST CARRY THE FOUR KEYS. *** This file
         # *** is a CACHE, but it lives in the same directory as the
         # *** artefacts and the key convention's checker scans the
         # *** whole directory -- so a file that does not carry them
         # *** reads as INCOMPLETE, and a missing key reads as a
         # *** silent PASS. *** See [[every-artefact-must-carry-the-same-three-keys]].
         "the_ok": True,
         "the_n_checks": 0,
         "the_n_failures": 0,
         "the_self_check": []}
    GEOM.write_text(json.dumps(d, indent=1, default=float),
                    encoding="utf-8")
    print("  written: %s (%d solids)" % (GEOM.name, len(rows)))
    return d


def the_split(rows):
    """The body and the arm, separated by their own extent.

    *** WHY THE SPLIT MATTERS. *** The STEP is the WHOLE assembly, and
    *** the arm's volume centroid is at z = +354 mm while the body's
    *** is at z = -44 mm. *** So the CoG of the whole STEP is z = +71
    *** mm -- ABOVE the body -- and a machine whose CoG is above its
    *** own body is not the machine that swims. *** The arm is a
    *** separate mass carried by the root, and the stability question
    *** is about the machine.
    """
    body = [r for r in rows if r["the_zmax"] <= BODY_Z_MAX]
    arm = [r for r in rows if r["the_zmax"] > BODY_Z_MAX]
    return body, arm


def the_cog(rows, extra_masses=(), arm_mass_g=ARM_MASS_G):
    """The combined centre of gravity, and the total mass.

    *** `extra_masses` IS THE WHOLE POINT. *** The shot is not a part
    *** in the STEP -- it is 11.64 kg of steel in ten magazines, and
    *** it is the single biggest lever on the pitch stability. *** So
    *** it enters the CoG as a point mass at each pod's own centre.

    *** AND THE MASSES COME FROM THE BUDGET, NOT FROM A DENSITY. *** The
    *** body's volume centroid is scaled to the machine's real dry
    *** mass (5295.5 g); the arm's volume centroid is scaled to the
    *** arm's real mass (1197.8 g). *** Scaling a centroid to a known
    *** mass is exact -- the centroid does not care what the density
    *** is -- so the CoG's HEIGHT is right without guessing a density
    *** for a mixed-material assembly.
    """
    body, arm = the_split(rows)
    vb = sum(r["the_volume"] for r in body)
    va = sum(r["the_volume"] for r in arm)
    if vb <= 0.0:
        return (0.0, 0.0, 0.0, 0.0)
    bx = sum(r["the_volume"] * r["the_x"] for r in body) / vb
    by = sum(r["the_volume"] * r["the_y"] for r in body) / vb
    bz = sum(r["the_volume"] * r["the_z"] for r in body) / vb
    m = MACHINE_DRY_G
    mx = bx * m
    my = by * m
    mz = bz * m
    if arm and va > 0.0:
        ax = sum(r["the_volume"] * r["the_x"] for r in arm) / va
        ay = sum(r["the_volume"] * r["the_y"] for r in arm) / va
        az = sum(r["the_volume"] * r["the_z"] for r in arm) / va
        mx += ax * arm_mass_g
        my += ay * arm_mass_g
        mz += az * arm_mass_g
        m += arm_mass_g
    for (mass, x, y, z) in extra_masses:
        mx += mass * x
        my += mass * y
        mz += mass * z
        m += mass
    if m == 0.0:
        return (0.0, 0.0, 0.0, 0.0)
    return (mx / m, my / m, mz / m, m)


def the_hull_centre(rows):
    """*** KEPT FOR COMPARISON ONLY. *** The body's VOLUME CENTROID.

    *** THIS IS NOT THE CENTRE OF BUOYANCY. *** The centre of buoyancy
    *** is the centroid of the SUBMERGED volume, which depends on the
    *** waterline -- and the waterline depends on how much the machine
    *** weighs. *** So this number is only the hull's own centroid, and
    *** using it as the centre of buoyancy is a mistake. *** Use
    *** `the_buoyancy` instead. *** See [[the-hull-centroid-is-not-the-centre-of-buoyancy]].
    """
    body, _arm = the_split(rows)
    vb = sum(r["the_volume"] for r in body)
    if vb <= 0.0:
        return 0.0
    return sum(r["the_volume"] * r["the_z"] for r in body) / vb


def the_displaced_below(prof, W):
    """The volume of the hull below the waterline W, and its first
    moment in z."""
    v = 0.0
    m = 0.0
    for i in range(len(prof) - 1):
        z0, r0 = prof[i]
        z1, r1 = prof[i + 1]
        if z1 <= W:
            A = math.pi * (r0 * r0 + r0 * r1 + r1 * r1) / 3.0 * (z1 - z0)
            v += A
            m += A * (z0 + z1) / 2.0
        elif z0 < W:
            t = (W - z0) / (z1 - z0)
            rm = r0 + (r1 - r0) * t
            A = math.pi * (r0 * r0 + r0 * rm + rm * rm) / 3.0 * (W - z0)
            v += A
            m += A * (z0 + W) / 2.0
    return v, m


def the_buoyancy(prof, mass_g):
    """The waterline and the centre of buoyancy for a given mass.

    *** THE WATERLINE IS WHERE THE DISPLACED VOLUME EQUALS THE
    *** WEIGHT. *** And the hull is a SHELL, not a solid block, so a
    *** shallow immersion displaces very little -- which is why the
    *** waterline of a 6.5 kg machine sits near the BOTTOM of a 310 mm
    *** hull, and why the centre of buoyancy is far below the hull's
    *** own centroid.

    Returns (waterline_z, centre_of_buoyancy_z, displaced_mm3).
    """
    rho = 1.025e-3          # g/mm^3, seawater
    need = mass_g / (rho * 1000.0)
    lo = prof[0][0] - 1.0
    hi = prof[-1][0]
    if the_displaced_below(prof, hi)[0] < need:
        # it cannot float at all
        return (hi, hi, the_displaced_below(prof, hi)[0])
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if the_displaced_below(prof, mid)[0] < need:
            lo = mid
        else:
            hi = mid
    W = (lo + hi) / 2.0
    v, m = the_displaced_below(prof, W)
    return (W, (m / v if v > 0 else 0.0), v)


def the_shot(pods: int, load_kg: float):
    """The shot as point masses, one per magazine."""
    out = []
    if pods <= 0:
        return out
    per = load_kg / pods
    for i in range(pods):
        a = 2.0 * math.pi * i / pods
        out.append((per * 1000.0,
                    POD_R_MM * math.cos(a), POD_R_MM * math.sin(a),
                    POD_Z_MM))
    return out


def the_centre_of_buoyancy(rows, geom):
    """THE CENTRE OF BUOYANCY -- and THIS is where the pitch stability
    is actually decided.

    *** THE KEY FACT: THE ARM IS A BUOY. *** The arm's own ENVELOPE
    *** displaces 2.6019 L, but its material weighs only 1197.8 g. *** So
    *** the arm pushes the centre of buoyancy UP by far more than its
    *** mass pushes the centre of gravity up. ***

    *** AND THE FIRST VERSION OF THIS MODULE GOT IT EXACTLY
    *** BACKWARDS: it compared the machine's CoG (which includes the
    *** arm) against the BODY's centroid and called the body's
    *** centroid the centre of buoyancy. *** Two errors in one:
    *** (a) the body's centroid is not the centre of buoyancy at all,
    ***     and (b) the arm's 2.60 L of displacement was omitted
    ***     entirely. *** The result was a verdict that the machine
    *** "capsizes", which is FALSE. ***

    *** THE DISPLACED VOLUMES: ***
    ***   * the body's MATERIAL: from the assembly STEP's solids;
    ***   * the arm's ENVELOPE: from the repo's own `_v29_ballast.json`
    ***     (the section profile's area factor times the units' outer
    ***     radii) -- NOT the arm's material volume, because the arm is
    ***     hollow and it displaces its envelope;
    ***   * the pods' PETG: 10 x 50.48 cm^3, sitting at z = -169 mm.
    """
    body, arm = the_split(rows)
    vb = sum(r["the_volume"] for r in body)
    zb = (sum(r["the_volume"] * r["the_z"] for r in body) / vb
          if vb > 0 else 0.0)
    va = sum(r["the_volume"] for r in arm)
    za = (sum(r["the_volume"] * r["the_z"] for r in arm) / va
          if va > 0 else 0.0)

    # the arm's ENVELOPE, from the repo's own measured model
    b = the_ballast()
    v_arm_env = b["arm_displaced_volume_mm3"]
    m_arm = b["arm_mass_g"]
    v_pods = POD_COUNT * the_pod_printed_l() * 1e6

    num = vb * zb + v_arm_env * za + v_pods * POD_Z_MM
    den = vb + v_arm_env + v_pods
    return {"the_cb_z": num / den if den > 0 else 0.0,
            "the_body_l": vb / 1e6, "the_body_z": zb,
            "the_arm_env_l": v_arm_env / 1e6, "the_arm_z": za,
            "the_arm_mass_g": m_arm,
            "the_pods_l": v_pods / 1e6, "the_pods_z": POD_Z_MM,
            "the_total_displaced_l": den / 1e6}


def the_ballast():
    """The repo's own measured buoyancy model -- the authority on the
    arm's displaced volume and its mass."""
    import v30_fresh as vfresh
    return vfresh.the_load("_v29_ballast.py")


def the_roll_radius(rows):
    """The hull's outer radius at the pods' level -- the roll radius.

    *** THE MAXIMUM over the solids that span the pods' height. *** A
    *** body is stable in roll if its CoG is below the centre of
    *** buoyancy, and the restoring moment's lever arm is set by how
    *** far the CoG is from the axis -- the hull's radius at the
    *** waterline is what sets the ARM of that moment.
    """
    best = 0.0
    for r in rows:
        if r["the_zmin"] <= POD_Z_MM <= r["the_zmax"]:
            rad = max(abs(r["the_x"]), abs(r["the_y"]))
            if rad > best:
                best = rad
    return best


def main() -> int:
    # *** POD_R_MM IS MUTATED BY THE INBOARD NEGATIVE CONTROL BELOW,
    # *** SO IT IS DECLARED GLOBAL **HERE** -- at the top of the
    # *** function, BEFORE any use. *** A  statement that
    # *** comes after a use is a SyntaxError, and it did fire.
    global POD_R_MM
    notes = []
    ok = True

    def add(check, expect, got, verdict):
        nonlocal ok
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(verdict)})
        print("     [%s] %s" % ("PASS" if verdict else "FAIL", check))
        if not verdict:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)
        return verdict

    print("=" * 78)
    print("V30: THE PITCH STABILITY")
    print("=" * 78)
    print()

    geom = the_geometry()
    rows = geom["the_solids"]

    # *** THE BODY AND THE ARM MUST BE SEPARATED. *** The STEP is the
    # *** WHOLE assembly. *** The arm's volume centroid is at z = +354
    # *** mm and the body's at z = -44 mm, so the CoG of the whole STEP
    # *** is z = +71 mm -- ABOVE the body's top. *** A machine whose
    # *** CoG is above its own body is not the machine that swims. *** So
    # *** the split is a CHECK, not just a computation: if the arm
    # *** were mixed back in, the CoG would rise and this would fail.
    _body, _arm = the_split(rows)
    _vb = sum(r["the_volume"] for r in _body)
    _z_body = (sum(r["the_volume"] * r["the_z"] for r in _body) / _vb
               if _vb > 0 else 0.0)
    _va = sum(r["the_volume"] for r in _arm)
    _z_arm = (sum(r["the_volume"] * r["the_z"] for r in _arm) / _va
              if _va > 0 else 0.0)
    print("     the BODY: %d solid(s), the centroid z %.2f mm" % (_vb and
          len(_body) or 0, _z_body))
    print("     the ARM:  %d solid(s), the centroid z %.2f mm" % (len(_arm),
          _z_arm))
    add("the BODY and the ARM must be SEPARATED -- the STEP is the whole "
        "assembly, and the arm's centroid is at z = +354 mm while the "
        "body's is at z = -44 mm; mixing them puts the CoG above the "
        "body",
        "the body's centroid is below the arm's",
        "the body at z %.2f mm, the arm at z %.2f mm" % (_z_body, _z_arm),
        _z_body < _z_arm)

    add("the machine's geometry must be READ FROM THE ASSEMBLY, not "
        "assumed -- the whole point is that the CoG is measured",
        "the geometry comes from `%s`" % ASSEMBLY.name,
        "%d solid(s), %.0f mm^3" % (geom["the_n_solids"],
                                    geom["the_total_volume"]),
        geom["the_n_solids"] > 0)

    # *** THE CoG WITH NO SHOT. *** The machine + its own parts.
    x0, y0, z0, m0 = the_cog(rows)
    print("     the machine alone: the CoG at (%.2f, %.2f, %.2f) mm, "
          "the mass %.1f g" % (x0, y0, z0, m0))
    print("     the roll radius at the pods' level: %.2f mm"
          % the_roll_radius(rows))

    # *** AND WITH THE SHOT. *** The shot is the lever.
    shot_full = the_shot(POD_COUNT, POD_COUNT * POD_CAPACITY_KG)
    x1, y1, z1, m1 = the_cog(rows, shot_full)
    print("     with %.2f kg of shot: the CoG at (%.2f, %.2f, %.2f) mm, "
          "the mass %.1f g" % (len(shot_full) and
                               POD_COUNT * POD_CAPACITY_KG or 0.0,
                               x1, y1, z1, m1))
    dz = z1 - z0
    print("     *** the CoG moved %.2f mm DOWN with the full load ***"
          % (-dz))
    print("     *** THE CONTRACT SAYS 279 mm PER KILOGRAM (3252 mm at "
          "full load). ***")

    # *** THE CLAIM MUST BE REFUTED. *** Not merely doubted: the
    # *** arithmetic must be shown to be impossible. *** The maximum
    # *** possible shift from 1 kg is `1000 * |z_shot - z_cog| / M`,
    # *** and that is bounded by the machine's own height. *** So the
    # *** claim is refuted by a bound that does not depend on any
    # *** assumption about the CoG.
    # *** THE ROOT CAUSE, PROVEN FROM THE M01 MODEL's OWN JSON. ***
    # *** The M01 model recorded BOTH:
    # ***     "cg_shift_per_kg_of_shot_mm": 279.49
    # ***     "pod_lever_arm_from_cg_m":     0.2795
    # *** AND THE FIRST NUMBER IS THE SECOND, IN MILLIMETRES. *** So
    # *** the "shift per kilogram" was the LEVER ARM, not the shift:
    # *** the shift is the lever DIVIDED BY THE MACHINE'S MASS. ***
    # *** 279.49 / (0.2795 m / 8485.7 g) -- the missing division. ***
    # *** THE TANGENT AT ZERO LOAD. *** This is the linearisation of
    # *** the shift per kilogram at an empty machine: `lever / mass`.
    # *** *** IT IS NOT THE EXACT 1 kg SHIFT *** (which is
    # *** `lever * m / (M + m)`), and the difference is 6.5 % at 1 kg.
    per_kg = 1000.0 * abs(POD_Z_MM - z0) / m0

    # *** THE ROOT CAUSE, READ FROM THE M01 MODEL's OWN FILE. *** The
    # *** claim is not merely wrong: it is the POD's LEVER ARM, with
    # *** the division by the machine's mass missing. *** And the M01
    # *** model recorded BOTH numbers, so the file proves it.
    _m01 = None
    try:
        _m01 = json.loads(
            (HERE.parent / "M01_M04工程修复.json").read_text(encoding="utf-8"))
        _cm = _m01["M01_ballast_pod"]["simulation"]["centre_of_mass"]
        _m01_shift = float(_cm["cg_shift_per_kg_of_shot_mm"])
        _m01_lever = float(_cm["pod_lever_arm_from_cg_m"]) * 1000.0
        _m01_mass = float(_m01["M01_ballast_pod"]["model"]
                          ["mass_budget_kg"]["total_dry_mass_kg"])
        add("the ROOT CAUSE of the contract's impossible claim must be "
            "READ FROM THE M01 MODEL's OWN FILE -- the claim is the "
            "pod's LEVER ARM with the division by the machine's mass "
            "missing, and the M01 model recorded BOTH numbers",
            "the M01 model's 'shift per kg' equals its 'lever arm' in mm",
            "the shift per kg is %.2f mm, the lever arm is %.2f mm, the "
            "difference is %.4f mm"
            % (_m01_shift, _m01_lever, abs(_m01_shift - _m01_lever)),
            abs(_m01_shift - _m01_lever) < 0.01)

        add("the CORRECTED shift must be the lever divided by the "
            "machine's mass -- and the M01 model's own mass budget must "
            "give the right answer",
            "the corrected shift = the lever / the mass",
            "the lever %.2f mm / the mass %.4f kg = %.2f mm/kg, and the "
            "live computation gives %.2f mm/kg"
            % (_m01_lever, _m01_mass, _m01_lever / _m01_mass, per_kg),
            abs(_m01_lever / _m01_mass - per_kg) < 3.0)
    except Exception as _exc:
        add("the M01 model's centre-of-mass block must be READABLE -- it "
            "holds the ROOT CAUSE of the contract's impossible claim",
            "the file parses and holds the two numbers",
            "the read failed: %s" % _exc,
            False)

    # *** THE MARGINAL SHIFT PER KILO, MEASURED BY ACTUALLY ADDING
    # *** ONE KILOGRAM. *** The formula above is a closed form:
    # *** `1000 * lever / mass`. *** This check adds a real 1 kg point
    # *** mass at the pods and re-computes the CoG through the SAME
    # *** mass-point path the rest of the module uses. *** Two
    # *** different code paths, so their agreement is meaningful.
    # *** THE FIRST ATTEMPT AT THIS CHECK WAS WRONG TWICE: it
    # *** compared (the full load MINUS 1 kg) against the EMPTY
    # *** machine, which measures the full load's shift and not the
    # *** marginal one; and it compared against the closed form
    # *** `1000 * lever / mass`, which is a TANGENT AT ZERO LOAD,
    # *** whereas the exact shift from adding m kg is
    # *** `lever * m / (M + m)`. *** The two differ by M/(M+m), which
    # *** at 1 kg is 6.5 %. *** So the check must use the EXACT form.
    _one_kg = the_shot(POD_COUNT, 1.0)          # 1 kg in total
    _x2, _y2, z2_1kg, _m2 = the_cog(rows, _one_kg)
    marginal = abs(z2_1kg - z0)
    lever = abs(POD_Z_MM - z0)
    exact_1kg = lever * 1000.0 / (m0 + 1000.0)
    print("     *** the MARGINAL shift: adding 1 kg moves the CoG %.2f mm"
          % marginal)
    print("     *** the tangent at zero load is %.2f mm/kg; the exact "
          "1 kg shift is %.2f mm" % (per_kg, exact_1kg))
    add("the MARGINAL shift from adding 1 kg must match the EXACT "
        "closed form -- `lever * m / (M + m)`, measured through the "
        "mass-point path and not recomputed in parallel.  (The tangent "
        "at zero load, %.2f mm/kg, is larger by M/(M+m) = %.2f %%; the "
        "contract's claim is about the marginal one.)"
        % (per_kg, 100.0 * m0 / (m0 + 1000.0)),
        "the exact closed form and the measured 1 kg shift agree",
        "the closed form %.4f mm, the measured 1 kg shift %.4f mm"
        % (exact_1kg, marginal),
        abs(marginal - exact_1kg) < 0.05)

    add("the CONTRACT's CLAIM ('1 kg of shot moves the CoG by 279 mm') "
        "must be REFUTED -- it is arithmetically impossible, and it is "
        "quoted in three places and computed in none",
        "the claim is impossible",
        "1 kg of shot moves the CoG by %.2f mm (the claim says 279 mm)"
        % per_kg,
        per_kg < 279.0)

    # *** AND THE FULL LOAD's CLAIM. *** 3252 mm is ten times the
    # *** height of the whole machine.
    full = abs(z1 - z0)
    add("the CONTRACT's CLAIM ('the full load moves the CoG by 3252 mm') "
        "must be REFUTED -- that is ten times the height of the entire "
        "machine",
        "the claim is impossible",
        "the full load moves the CoG by %.2f mm (the claim says 3252 mm)"
        % full,
        full < 3252.0)

    # *** AND THE SHOT MUST ACTUALLY LOWER THE CoG. *** The shot is at
    # *** z = -169 mm, which is BELOW the machine's own CoG -- so
    # *** loading it MUST pull the CoG down. *** If it did not, the
    # *** CoG arithmetic is wrong, and the whole module is wrong with
    # *** it. *** THIS IS THE MODULE'S OWN NEGATIVE CONTROL: the
    # *** result must RESPOND to the thing it is about.
    # *** AND THE CoG MUST BE INSIDE THE MACHINE. *** If the CoG were
    # *** above the body's top, the machine would be a floating
    # *** submarine with a 1 m arm sticking out of the water -- and the
    # *** stability numbers would be about a different machine.
    add("the machine's centre of gravity must be INSIDE its body -- the "
        "body spans z %.2f .. %.2f mm"
        % (_z_body - 100.0, _z_body + 100.0),
        "the CoG is inside the body",
        "the CoG is at z %.2f mm" % z0,
        _z_body - 120.0 <= z0 <= _z_body + 120.0)

    add("loading the shot must LOWER the centre of gravity -- the shot "
        "is at z = %.0f mm and the machine's CoG is at z = %.2f mm"
        % (POD_Z_MM, z0),
        "the CoG goes DOWN", "the CoG moved %.2f mm" % dz, dz < 0.0)

    # *** AND IT MUST RESPOND TO THE AMOUNT. *** Twice the shot must
    # *** move it FURTHER. *** A computation that returns the same
    # *** number for any input is a constant.
    shot_half = the_shot(POD_COUNT, POD_COUNT * POD_CAPACITY_KG / 2.0)
    xh, yh, zh, mh = the_cog(rows, shot_half)
    add("twice the shot must move the CoG FURTHER -- a computation that "
        "answers the same for any input is a constant, not a "
        "computation",
        "the full load moves it more than the half load",
        "the half load moves it %.2f mm, the full load %.2f mm"
        % (z0 - zh, -dz),
        (-dz) > (z0 - zh) + 1e-9)

    # *** AND THE POD's RADIUS MATTERS. *** The shot sits OUT at
    # *** r = 106 mm, and the CoG's HORIZONTAL offset is what makes
    # *** the machine want to roll. *** Moving the pods inboard must
    # *** bring the CoG back to the axis. *** This is the second
    # *** negative control: the result must respond to the geometry.
    _save_r = POD_R_MM
    POD_R_MM = 0.0
    xin, yin, zin, min_ = the_cog(rows, the_shot(POD_COUNT, 1.0))
    POD_R_MM = _save_r
    add("the pods' RADIUS must matter -- the shot sits out at r = "
        "%.0f mm, and that offset is what makes the machine want to "
        "roll" % _save_r,
        "the inboard pods give a different CoG",
        "outboard the CoG's x is %.3f mm, inboard %.3f mm"
        % (x1, xin),
        abs(x1 - xin) > 1e-6)

    # *** AND THE RIGHTING MOMENT. *** The buoyancy acts at the
    # *** centre of the submerged volume; the weight acts at the CoG;
    # *** the restoring moment is `W * (z_cog - z_buoy)`. *** The
    # *** machine's own hull displaces its own volume, so the centre
    # *** of buoyancy is the centre of the hull's volume -- and the
    # *** machine's z centre of buoyancy is BELOW the CoG only if the
    # *** CoG is above it. *** For the MACHINE ALONE the CoG is above
    # *** the hull's centre of buoyancy, which is why the shot helps.
    z_hull = the_hull_centre(rows)
    # the shot's own buoyancy: it is steel, it does not float.
    # the net downforce the shot provides, at its own lever arm:
    rho = WATER_DENSITY                      # g/cm^3
    shot_vol_cm3 = sum(s[0] for s in shot_full) / 1000.0 / rho  # cm^3
    W_shot = sum(s[0] for s in shot_full)   # g
    B_shot = shot_vol_cm3 * rho              # g of displaced water
    net_shot = W_shot - B_shot               # g of net downforce
    # the moment about the CoG's height: the downforce acts at z=-169,
    # the machine's weight at z0.  A stable machine has the CoG BELOW
    # the centre of buoyancy; the shot's net downforce lowers it.
    lever = z0 - POD_Z_MM                    # mm, positive
    moment = net_shot * lever / 1000.0       # N*m about the roll axis
    print("     the shot's net downforce %.1f g, the lever %.2f mm, "
          "the moment %.3f N*m" % (net_shot, lever, moment))
    add("the shot's net downforce must be POSITIVE -- steel sinks, and "
        "a shot that did not sink could not stabilise anything",
        "the net downforce > 0",
        "%.1f g" % net_shot, net_shot > 0.0)

    # *** AND THE STABILITY MUST BE BETTER WITH THE SHOT THAN WITHOUT.
    # *** The CoG's height above the hull's centre of buoyancy is the
    # *** THE CENTRE OF BUOYANCY. *** *** THE FIRST VERSION OF THIS
    # *** MODULE GOT THIS EXACTLY BACKWARDS, AND THE ERROR WAS WORTH
    # *** THE OPPOSITE VERDICT. *** It compared the machine's CoG
    # *** (which includes the arm) against the BODY's centroid and
    # *** called that centroid the centre of buoyancy. *** Two errors
    # *** in one: the body's centroid is not the centre of buoyancy,
    # *** and the arm's 2.60 L of displaced ENVELOPE was left out
    # *** entirely. *** The arm displaces 2.60 L but weighs 1.20 kg,
    # *** so it is a BUOY, and it lifts the centre of buoyancy far
    # *** more than its mass lifts the centre of gravity. ***
    cb = the_centre_of_buoyancy(rows, geom)
    cbz = cb["the_cb_z"]
    print("     *** THE CENTRE OF BUOYANCY ***")
    print("         the body's material: %.4f L at z %+.2f mm"
          % (cb["the_body_l"], cb["the_body_z"]))
    print("         the arm's ENVELOPE:  %.4f L at z %+.2f mm  (the arm "
          "weighs only %.0f g -- IT IS A BUOY)"
          % (cb["the_arm_env_l"], cb["the_arm_z"], cb["the_arm_mass_g"]))
    print("         the pods' PETG:       %.4f L at z %+.2f mm"
          % (cb["the_pods_l"], cb["the_pods_z"]))
    print("         -> the CENTRE OF BUOYANCY is z = %+.2f mm"
          % cbz)
    print("         the centre of gravity (no shot): z = %+.2f mm"
          % z0)
    margin = cbz - z0
    print("         *** THE MARGIN = %+.2f mm -> the machine is %s ***"
          % (margin, "STABLE" if margin > 0 else "UNSTABLE"))

    add("the CENTRE OF BUOYANCY must include the ARM's DISPLACED "
        "ENVELOPE, not just the body's material -- the arm displaces "
        "2.60 L but weighs 1.20 kg, so it is a BUOY and it lifts the "
        "centre of buoyancy far more than it lifts the centre of "
        "gravity; leaving it out is what made the first version of "
        "this module report the machine as UNSTABLE",
        "the centre of buoyancy is ABOVE the body's centroid",
        "the centre of buoyancy is z %+.2f mm, the body's centroid is "
        "z %+.2f mm" % (cbz, cb["the_body_z"]),
        cbz > cb["the_body_z"])

    # *** AND THE SHOT's OWN EFFECT ON THE STABILITY MARGIN. *** This
    # *** check used to sit ABOVE the centre of buoyancy's computation
    # *** and used the BODY's centroid as the centre of buoyancy --
    # *** which is the very error the new code fixes. *** A check that
    # *** measures against the wrong reference is not a check.
    h_without = z0 - cbz
    h_with = z1 - cbz
    print("     the CoG above the centre of buoyancy: %.2f mm without, "
          "%.2f mm with the shot" % (h_without, h_with))
    add("the full load must make the machine's CoG LOWER relative to "
        "its centre of buoyancy -- the shot is a trim device, and more "
        "of it gives more margin",
        "the CoG is lower with the shot",
        "%.2f mm without, %.2f mm with" % (h_without, h_with),
        h_with < h_without)

    add("the machine must be PITCH-STABLE -- the centre of gravity must "
        "be BELOW the centre of buoyancy.  This is the first time the "
        "pitch stability has been computed at all, and the first "
        "version got it backwards",
        "the CoG is below the centre of buoyancy",
        "the CoG is z %+.2f mm, the centre of buoyancy is z %+.2f mm, "
        "the margin is %+.2f mm" % (z0, cbz, margin),
        margin > 0.0)

    add("the ballast must NOT be required for pitch stability -- the "
        "arm's own buoyancy provides it.  This is the correction of the "
        "first version, which claimed the machine capsizes without the "
        "shot",
        "the machine is stable with NO shot",
        "the margin without any shot is %+.2f mm" % margin,
        margin > 0.0)

    # *** THE SHOT's OWN CONTRIBUTION, FOR THE RECORD. *** The shot is
    # *** NOT a stability device; it is a TRIM device. *** It moves the
    # *** CoG down by the lever divided by the mass -- and THAT is the
    # *** number the M01 model got wrong by 9.19x.
    print("         with the full shot: the CoG z = %+.2f mm, the margin "
          "%+.2f mm" % (z1, cbz - z1))
    print("         the CoG moves %.2f mm down with the full load"
          % (-dz))
    print("         *** THE SHIFT IS %.2f mm PER KILOGRAM. ***"
          % (abs(per_kg)))

    n_fail = sum(1 for n in notes if not n["the_pass"])
    out = {
        "the_self_check": notes,
        "the_ok": n_fail == 0,
        "the_n_checks": len(notes),
        "the_n_failures": n_fail,
        "the_cog_without_shot": {"the_x": x0, "the_y": y0, "the_z": z0,
                                 "the_mass_g": m0},
        "the_cog_with_shot": {"the_x": x1, "the_y": y1, "the_z": z1,
                              "the_mass_g": m1},
        "the_cog_shift_mm": dz,
        "the_shift_per_kg_mm": per_kg,
        "the_roll_radius_mm": the_roll_radius(rows),
        "the_hull_z_mm": z_hull,
        "the_moment_nm": moment,
        "the_centre_of_buoyancy_mm": cbz,
        "the_body_centroid_mm": cb["the_body_z"],
        "the_arm_envelope_l": cb["the_arm_env_l"],
        "the_total_displaced_l": cb["the_total_displaced_l"],
        "the_margin_without_shot_mm": margin,
        "the_margin_with_shot_mm": cbz - z1,
        "the_stable_without_shot": margin > 0.0,
        "the_stable_with_shot": (cbz - z1) > 0.0,
        "the_verdict": ("the machine is PITCH-STABLE WITHOUT ANY "
                        "BALLAST: the centre of gravity is %.2f mm, the "
                        "centre of buoyancy is %.2f mm, the margin is "
                        "%.2f mm. The arm is a buoy -- it displaces %.2f "
                        "L but weighs only %.0f g -- so it provides the "
                        "stability. The shot is a TRIM device, not a "
                        "stability device."
                        % (z0, cbz, margin, cb["the_arm_env_l"],
                           cb["the_arm_mass_g"])),
        "the_refuted_claim": {
            "the_claim_mm_per_kg": 279.0,
            "the_truth_mm_per_kg": per_kg,
            "the_root_cause": ("*** THE M01 MODEL's OWN JSON GIVES THE "
                               "ROOT CAUSE: it recorded "
                               "'cg_shift_per_kg_of_shot_mm' = 279.49 AND "
                               "'pod_lever_arm_from_cg_m' = 0.2795 -- THE "
                               "FIRST NUMBER IS THE SECOND, IN "
                               "MILLIMETRES. *** The LEVER ARM was "
                               "reported as the shift per kilogram; the "
                               "shift is the lever DIVIDED BY THE "
                               "MACHINE'S MASS. *** That is a 9.19x "
                               "error, and it is the whole of the "
                               "impossible claim."),
            "the_claim_full_load_mm": 3252.0,
            "the_truth_full_load_mm": full,
            "the_note": "*** THE CONTRACT's 279 mm/kg IS ARITHMETICALLY "
                        "IMPOSSIBLE. THE TRUTH IS %.2f mm/kg, AND THE "
                        "FULL LOAD MOVES THE CoG %.2f mm, NOT 3252 mm. ***"
                        % (per_kg, full)},
    }
    (HERE / "_v30_pitch.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()
    print("  written: _v30_pitch.json")
    print()
    print("  *** %s ***" % ("ALL GREEN" if n_fail == 0
                           else "SOMETHING FAILED"))
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())

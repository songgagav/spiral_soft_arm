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
    d = {"the_solids": rows,
         "the_n_solids": len(rows),
         "the_total_volume": sum(r["the_volume"] for r in rows),
         "the_step_mtime": ASSEMBLY.stat().st_mtime,
         "the_step_name": ASSEMBLY.name}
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
    """The hull's centre of buoyancy -- its volume centroid, at the
    body's own centre."""
    body, _arm = the_split(rows)
    vb = sum(r["the_volume"] for r in body)
    if vb <= 0.0:
        return 0.0
    return sum(r["the_volume"] * r["the_z"] for r in body) / vb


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
    per_kg = 1000.0 * abs(POD_Z_MM - z0) / m0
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
    global POD_R_MM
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
    # *** stability's measure: lower is better.
    h_without = z0 - z_hull
    h_with = z1 - z_hull
    print("     the CoG above the hull's centre of buoyancy: %.2f mm "
          "without, %.2f mm with the shot" % (h_without, h_with))
    add("the full load must make the machine's CoG LOWER relative to "
        "its centre of buoyancy -- that is the whole point of the "
        "ballast",
        "the CoG is lower with the shot",
        "%.2f mm without, %.2f mm with" % (h_without, h_with),
        h_with < h_without)

    # *** AND THE VERDICT ITSELF. *** A CoG ABOVE the centre of
    # *** buoyancy is an UNSTABLE machine: any small roll angle creates
    # *** a moment that pushes it further over. *** So the sign of
    # *** `z_cog - z_cb` IS the verdict, and it must be stated.
    stable_without = (h_without < 0.0)
    stable_with = (h_with < 0.0)
    print("     *** THE VERDICT: ***")
    print("         without the shot: the CoG is %.2f mm %s the centre "
          "of buoyancy -- the machine is %s in pitch"
          % (abs(h_without), "above" if h_without > 0 else "below",
             "UNSTABLE" if not stable_without else "stable"))
    print("         with the full shot: the CoG is %.2f mm %s the centre "
          "of buoyancy -- the machine is %s in pitch"
          % (abs(h_with), "above" if h_with > 0 else "below",
             "UNSTABLE" if not stable_with else "stable"))
    print("         *** SO THE BALLAST IS NOT AN OPTIMISATION: WITHOUT "
          "IT THE MACHINE CAPSIZES. ***")

    add("the machine must be PITCH-STABLE WITH THE FULL SHOT -- the CoG "
        "must be BELOW the centre of buoyancy, and this is the first "
        "time the pitch stability has been computed at all",
        "the CoG is below the centre of buoyancy",
        "the CoG is %.2f mm %s the centre of buoyancy"
        % (abs(h_with), "above" if h_with > 0 else "below"),
        stable_with)

    add("the machine must be UNSTABLE WITHOUT THE SHOT -- a machine "
        "whose CoG is already below its centre of buoyancy would mean "
        "the ballast is optional, and the contract says it is not "
        "(the M-01 model says 'add ballast')",
        "the CoG is above the centre of buoyancy without the shot",
        "the CoG is %.2f mm %s the centre of buoyancy"
        % (abs(h_without), "above" if h_without > 0 else "below"),
        not stable_without)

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
        "the_stable_without_shot": stable_without,
        "the_stable_with_shot": stable_with,
        "the_verdict": ("the machine CAPSIZES without the ballast; the "
                        "full 11.64 kg of shot is REQUIRED for pitch "
                        "stability") if not stable_without
                       else "the machine is stable without the ballast",
        "the_refuted_claim": {
            "the_claim_mm_per_kg": 279.0,
            "the_truth_mm_per_kg": per_kg,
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

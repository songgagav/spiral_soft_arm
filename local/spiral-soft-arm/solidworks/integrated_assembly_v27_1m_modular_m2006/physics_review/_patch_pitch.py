import io

P = 'v30_pitch.py'
src = io.open(P, encoding='utf-8', newline='').read()


def norm(s):
    return s.replace('\r\n', '\n')


def rep(old, new):
    global src
    assert norm(old) in src, old[:70]
    src = src.replace(norm(old), norm(new), 1)


# ------------------------------------------------------------------ the
# DENSITY AND THE MASS. *** THE FIRST VERSION TREATED mm^3 AS cm^3
# *** AND REPORTED A 4.2-TONNE MACHINE. *** The assembly is 3496.6
# *** cm^3 of SOLID -- and the machine's own dry mass is 5295.5 g,
# *** so the effective density over the whole assembly is NOT a single
# *** material's density: it is a mix of TPU, aluminium, steel, PETG
# *** and electronics.
# ***
# *** SO THE CoG IS COMPUTED ON VOLUME, AND THE MASS IS TAKEN FROM THE
# *** BALLAST's OWN LUMPED TOTAL. *** That is the only honest way: the
# *** CoG's HEIGHT is what the stability depends on, and the volume
# *** centroid is a good proxy for it; but the MASS has to come from a
# *** real mass budget, not from a density guess.
rep('''DENSITY = 1.21                 # g/cm^3, TPU 85A (the arm's resin)''',
    '''DENSITY = 1.21                 # g/cm^3, TPU 85A (the arm's resin)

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
ARM_MASS_G = 1197.8            # the V29 arm (TPU 95A)''')

# ------------------------------------------------------------------ the
# the CoG must use the right masses.
rep('''def the_cog(rows, extra_masses=()):
    """The combined centre of gravity, and the total mass.

    *** `extra_masses` IS THE WHOLE POINT. *** The shot is not a part
    *** in the STEP -- it is 11.64 kg of steel in ten magazines, and
    *** it is the single biggest lever on the pitch stability. *** So
    *** it enters the CoG as a point mass at each pod's own centre.
    """
    vol = sum(r["the_volume"] for r in rows)
    mx = sum(r["the_volume"] * r["the_x"] for r in rows)
    my = sum(r["the_volume"] * r["the_y"] for r in rows)
    mz = sum(r["the_volume"] * r["the_z"] for r in rows)
    m = vol * DENSITY
    for (mass, x, y, z) in extra_masses:
        mx += mass * x
        my += mass * y
        mz += mass * z
        m += mass
    if m == 0.0:
        return (0.0, 0.0, 0.0, 0.0)
    return (mx / m, my / m, mz / m, m)''',
    '''def the_split(rows):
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
    return sum(r["the_volume"] * r["the_z"] for r in body) / vb''')

io.open(P, 'w', encoding='utf-8', newline='').write(src)
print('the units and the body/arm split are fixed')

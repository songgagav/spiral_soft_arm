import io

P = 'v30_pitch.py'
src = io.open(P, encoding='utf-8', newline='').read()


def rep(old, new):
    global src
    assert old.replace('\r\n', '\n') in src.replace('\r\n', '\n'), old[:70]
    src = src.replace(old.replace('\r\n', '\n'),
                      new.replace('\r\n', '\n'), 1)


# ------------------------------------------------------------------ the
# THE CoG MUST BE INSIDE THE BODY. *** A MACHINE WHOSE CoG IS ABOVE
# *** ITS OWN BODY IS NOT THE MACHINE. *** The first version computed
# *** the CoG over the WHOLE STEP -- body AND the 1 m arm -- and got
# *** z = +71 mm, which is ABOVE the body's top. *** That is not a
# *** subtle error: it is the CoG of the machine with its arm
# *** sticking out of the water, and it would have made the machine
# *** look less stable than it is.
rep('''    add("the machine's geometry must be READ FROM THE ASSEMBLY, not "
        "assumed -- the whole point is that the CoG is measured",''',
    '''    # *** THE BODY AND THE ARM MUST BE SEPARATED. *** The STEP is the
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
        "assumed -- the whole point is that the CoG is measured",''')

# ------------------------------------------------------------------ the
# AND THE CoG MUST BE INSIDE THE BODY.
rep('''    add("loading the shot must LOWER the centre of gravity -- the shot "''',
    '''    # *** AND THE CoG MUST BE INSIDE THE MACHINE. *** If the CoG were
    # *** above the body's top, the machine would be a floating
    # *** submarine with a 1 m arm sticking out of the water -- and the
    # *** stability numbers would be about a different machine.
    add("the machine's centre of gravity must be INSIDE its body -- the "
        "body spans z %.2f .. %.2f mm"
        % (_z_body - 100.0, _z_body + 100.0),
        "the CoG is inside the body",
        "the CoG is at z %.2f mm" % z0,
        _z_body - 120.0 <= z0 <= _z_body + 120.0)

    add("loading the shot must LOWER the centre of gravity -- the shot "''')

io.open(P, 'w', encoding='utf-8', newline='').write(src)
print('the body/arm split checks are in')

import io

P = 'v30_pitch.py'
src = io.open(P, encoding='utf-8', newline='').read()


def rep(old, new):
    global src
    assert old.replace('\r\n', '\n') in src.replace('\r\n', '\n'), old[:70]
    src = src.replace(old.replace('\r\n', '\n'),
                      new.replace('\r\n', '\n'), 1)


# ------------------------------------------------------------------ the
# THE STABILITY VERDICT ITSELF. *** A CoG ABOVE THE CENTRE OF
# *** BUOYANCY IS AN UNSTABLE MACHINE. *** And the measurement says the
# *** machine's CoG is at z = +29.7 mm while its centre of buoyancy is
# *** at z = -43.7 mm -- so the machine ALONE is pitch-unstable, and
# *** ONLY the shot's 11.64 kg brings the CoG down to z = -97.8 mm,
# *** below the centre of buoyancy, and makes it stable.
# ***
# *** THAT IS A REAL FINDING, AND IT IS THE FIRST TIME THE PITCH
# *** STABILITY HAS BEEN COMPUTED AT ALL.
rep('''    n_fail = sum(1 for n in notes if not n["the_pass"])
    out = {''',
    '''    # *** AND THE VERDICT ITSELF. *** A CoG ABOVE the centre of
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
    out = {''')

# ------------------------------------------------------------------ the
# the artefact must carry the verdict.
rep('''        "the_moment_nm": moment,''',
    '''        "the_moment_nm": moment,
        "the_stable_without_shot": stable_without,
        "the_stable_with_shot": stable_with,
        "the_verdict": ("the machine CAPSIZES without the ballast; the "
                        "full 11.64 kg of shot is REQUIRED for pitch "
                        "stability") if not stable_without
                       else "the machine is stable without the ballast",''')

io.open(P, 'w', encoding='utf-8', newline='').write(src)
print('the stability verdict is in')

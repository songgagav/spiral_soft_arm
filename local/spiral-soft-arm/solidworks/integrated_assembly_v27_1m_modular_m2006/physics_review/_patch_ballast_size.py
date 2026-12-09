from pathlib import Path

p = Path("v30_ballast_size.py")
src = p.read_text(encoding="utf-8")

old = '''    print("=== THE **BALLAST's **ARITHMETIC** ===")
    print("  adding m grams of stainless steel:")
    print("    the dry mass rises by m")
    print("    the buoyancy rises by m x (RHO_STEEL / RHO_SEA) = m x %.4f"
          % (RHO_STEEL_G_PER_CM3 / RHO_SEA_G_PER_CM3))
    print("    so the net changes by m - m x %.4f = m x %.4f"
          % (RHO_STEEL_G_PER_CM3 / RHO_SEA_G_PER_CM3,
             1.0 - RHO_STEEL_G_PER_CM3 / RHO_SEA_G_PER_CM3))
    print("    *** STEEL **IS **HEAVIER **THAN **THE **WATER **IT **DISPLACES**, *** **SO")
    print("    *** IT **PUSHES **THE **MACHINE **DOWN **IN **BOTH **CASES** *** *** *** *** ***.")
    factor = 1.0 - RHO_STEEL_G_PER_CM3 / RHO_SEA_G_PER_CM3
    print()'''

new = '''    print("=== THE **SIGN **CONVENTION**, *** **READ **FROM **THE **BUDGET** ===")
    # *** AND **THE **SIGN **MUST **BE **READ **OUT **OF **THE **BUDGET**, *** **NOT
    # *** **ASSUMED**: *** **THE **BUDGET's **OWN **NUMBERS **GIVE **IT** *** *** *** *** ***.
    sample = current["A"]
    by_difference = float(sample["the_dry_g"]) - float(sample["the_buoyancy_g"])
    if abs(by_difference - float(sample["the_net_g"])) > 1.0e-6:
        raise RuntimeError("the net is NOT dry minus buoyancy -- the sign "
                           "convention must be read from the budget")
    print("  the net = the dry mass - the buoyancy, checked against the "
          "budget's own numbers")
    print("    %.1f - %.1f = %+.1f g, and the budget says %+.1f g"
          % (float(sample["the_dry_g"]), float(sample["the_buoyancy_g"]),
             by_difference, float(sample["the_net_g"])))
    print("  *** SO A POSITIVE NET MEANS HEAVIER THAN ITS BUOYANCY,")
    print("  *** I.E. THE MACHINE SINKS.")
    print()

    print("=== THE **BALLAST's **ARITHMETIC** ===")
    print("  adding m grams of stainless steel:")
    print("    the dry mass rises by m")
    print("    the buoyancy rises by m x (RHO_STEEL / RHO_SEA) = m x %.4f"
          % (RHO_STEEL_G_PER_CM3 / RHO_SEA_G_PER_CM3))
    # *** AND **THE **NET **IS **dry - buoyancy**, *** **SO **ADDING **STEEL **MAKES
    # *** **THE **NET **RISE **BY **m x (1 - RHO_STEEL/RHO_SEA)** *** **-- **AND
    # *** **THAT **FACTOR **IS **NEGATIVE**, *** **BECAUSE **STEEL **IS **HEAVIER
    # *** **THAN **THE **SEAWATER **IT **DISPLACES** *** *** *** *** ***.
    factor = 1.0 - RHO_STEEL_G_PER_CM3 / RHO_SEA_G_PER_CM3
    print("    so the net changes by m - m x %.4f = m x %+.4f"
          % (RHO_STEEL_G_PER_CM3 / RHO_SEA_G_PER_CM3, factor))
    print("  *** STEEL IS HEAVIER THAN THE WATER IT DISPLACES, SO ADDING")
    print("  *** STEEL MAKES THE NET RISE = THE MACHINE SINKS MORE, IN BOTH")
    print("  *** CASES.")
    print()'''

old2 = '''    for case in ("A", "B"):
        net_g = float(current[case]["the_net_g"])
        target_g = THE_TARGET_NET_N[1] / 9.80665 * 1000.0
        # the net must FALL from net_g to target_g
        needed_g = (net_g - target_g) / factor
        volume_cm3 = needed_g / RHO_STEEL_G_PER_CM3'''

new2 = '''    for case in ("A", "B"):
        net_g = float(current[case]["the_net_g"])
        # *** THE **TARGET **IS **A **FLOATING **TARGET**: *** **A **NEGATIVE
        # *** **NET **MEANS **THE **MACHINE **FLOATS**, *** **SO **THE **TARGET
        # *** **IS **target_g **= **THE **NET **OF **A **MACHINE **THAT **FLOATS
        # *** **BY **THE **TARGET **FORCE** *** *** *** *** ***.
        target_g = -THE_TARGET_NET_N[0] / 9.80665 * 1000.0
        # *** AND **THE **NET **MUST **FALL **FROM **net_g **TO **target_g**, *** **AND
        # *** **factor **IS **NEGATIVE**, *** **SO **THE **MASS **IS **POSITIVE**
        needed_g = (net_g - target_g) / factor
        volume_cm3 = needed_g / RHO_STEEL_G_PER_CM3'''

old3 = '''        print("  case %s: the net is %+.1f g, so the ballast must be "
              "**%+.1f g** (%.3f kg), which is %.1f cm3 of 316L"
              % (case, net_g, needed_g, needed_g / 1000.0, volume_cm3))'''

new3 = '''        print("  case %s: the net is %+.1f g, so the ballast must be "
              "**%.1f g** (%.3f kg), which is %.1f cm3 of 316L"
              % (case, net_g, needed_g, needed_g / 1000.0, volume_cm3))'''

old4 = '''        after = net_g - size_g * factor'''
new4 = '''        after = net_g + size_g * factor'''

old5 = '''        after_zero = net_g - 0.0 * factor'''
new5 = '''        after_zero = net_g + 0.0 * factor'''

old6 = '''        after_some = net_g - 100.0 * factor
        if not after_some < net_g:
            print("  *** ADDING 100 g DID NOT MAKE CASE %s HEAVIER" % case)
            ok = False
    print("  a zero ballast leaves the net unchanged, and 100 g makes it "
          "heavier: %s"
          % ("YES" if ok else "NO"))'''

new6 = '''        after_some = net_g + 100.0 * factor
        if not after_some < net_g:
            print("  *** ADDING 100 g DID NOT MAKE CASE %s HEAVIER" % case)
            ok = False
    print("  a zero ballast leaves the net unchanged, and 100 g of steel makes "
          "the machine sink by %.1f g more: %s"
          % (100.0 * -factor, "YES" if ok else "NO"))'''

old7 = '''    target_g = THE_TARGET_NET_N[1] / 9.80665 * 1000.0
    if abs(results[worst]["the_net_after_g"] - target_g) > 1.0:'''
new7 = '''    target_g = -THE_TARGET_NET_N[0] / 9.80665 * 1000.0
    if abs(results[worst]["the_net_after_g"] - target_g) > 1.0:'''

old8 = '''    print("  the target net: %.1f N … %.1f N  (%.1f … %.1f g of net)"
          % (THE_TARGET_NET_N[0], THE_TARGET_NET_N[1],
             THE_TARGET_NET_N[0] / 9.80665 * 1000.0,
             THE_TARGET_NET_N[1] / 9.80665 * 1000.0))'''

new8 = '''    print("  the target: a net that FLOATS by %.1f N … %.1f N"
          % (THE_TARGET_NET_N[0], THE_TARGET_NET_N[1]))
    print("  *** AND A NEGATIVE NET MEANS FLOATS, SO THE TARGET's NET IS")
    print("  *** %.1f g … %.1f g"
          % (-THE_TARGET_NET_N[0] / 9.80665 * 1000.0,
             -THE_TARGET_NET_N[1] / 9.80665 * 1000.0))'''

old9 = '''        each_cm3 = each_g / RHO_STEEL_G_PER_CM3
        print("  | %d | %.1f g | a %.0f x %.0f x %.0f mm block |"
              % (n_blocks, each_g, each_cm3 ** (1.0 / 3.0) * 10.0,
                 each_cm3 ** (1.0 / 3.0) * 10.0,
                 each_cm3 ** (1.0 / 3.0) * 10.0))'''

new9 = '''        each_cm3 = each_g / RHO_STEEL_G_PER_CM3
        # *** AND **THE **BLOCK **IS **A **PLATE**: *** **THIN **IN **ONE **AXIS**,
        # *** **SO **THE **TABLE **GIVES **A **CUBE **AND **A **PLATE** *** *** *** *** ***.
        cube_mm = each_cm3 ** (1.0 / 3.0) * 10.0
        plate_mm = each_cm3 / (cube_mm * cube_mm / 100.0) * 10.0
        print("  | %d | %.1f g | a %.0f x %.0f x %.0f mm cube, or a %.0f mm "
              "plate of the same volume |"
              % (n_blocks, each_g, cube_mm, cube_mm, cube_mm, plate_mm))'''

old10 = '''    if worst_after >= 0.0:
        print("  *** THE BALLAST DID NOT MAKE THE NET NEGATIVE")
        ok = False'''
new10 = '''    if worst_after >= 0.0:
        print("  *** THE BALLAST DID NOT MAKE THE MACHINE FLOAT")
        ok = False'''

for old_s, new_s in ((old, new), (old2, new2), (old3, new3), (old4, new4),
                     (old5, new5), (old6, new6), (old7, new7), (old8, new8),
                     (old9, new9), (old10, new10)):
    assert old_s in src, "not found: " + old_s[:60]
    src = src.replace(old_s, new_s, 1)

p.write_text(src, encoding="utf-8")
print("patched")

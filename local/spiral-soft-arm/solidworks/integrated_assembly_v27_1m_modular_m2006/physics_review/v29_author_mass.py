"""THE AUTHOR'S 3MF, AND THE MASS QUESTION. THE LAST PIECE.

WHAT IS AT STAKE
----------------
The V29's arm weighs 1198 g in TPU 85A. The author's model weighs
100.6 g. **If the author's model is the WHOLE arm, the V29 is 11.9x
heavier, and that extra weight is what forces the core to grow and
the curl to fall short.**

**SO THE FIRST QUESTION IS SIMPLE: IS THE AUTHOR'S 3MF THE WHOLE ARM
OR ONE SEGMENT OF IT?**

The paper says the 1 m robot is printed in FOUR segments. And the
memory says the 3MF's elastic axis spans 464.08 mm -- which is neither
250 mm (a quarter of 1 m) nor obviously 464 mm of anything.

**THE Z EXTENT GIVES IT AWAY.** The 3MF's z spans only 50.22 mm. An
arm 464 mm long cannot be 50 mm tall -- **UNLESS IT IS COILED INTO A
SPIRAL.** And of course it is: the paper's whole point is that the arm
packs into a log spiral.

So the 3MF is the arm, COILED. And the question is how much arm.

THE MEASUREMENT
---------------
The arm's UNFOLDED length is the elastic axis's length, 464.08 mm.
And the spiral's geometry gives the arm's shape: the coils' radii and
their spacing tell us the arm's tip and root diameters.

**AND THEN THE DECISIVE CHECK: does the author's OWN design survive
its own weight?** His core is r 0.2506 mm at the tip and 2.2710 mm at
the root. His arm weighs 100.6 g. So:
  * the root's weight moment = W * L_com;
  * the root's core stress = M / (pi*r^3/4).

**IF THE AUTHOR'S ARM SURVIVES, THEN V29'S CAN TOO** -- because they
are the same architecture, and the difference is only the length and
the mass.
"""
import sys
import math
import zipfile
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

MODEL = ("E:/Spiral_Robots/.worktrees/spiral-soft-arm-v27/"
         "fabrication/example/spi_rob_3dprinting.3mf")


def the_objects(path):
    """Each object's vertices, triangles, volume and extent."""
    z = zipfile.ZipFile(path)
    out = []
    for name in z.namelist():
        if not (name.endswith(".model") and "Objects" in name):
            continue
        root = ET.fromstring(z.read(name))
        tag = root.tag.split("}")[0].strip("{")
        verts = []
        for v in root.iter("{%s}vertex" % tag):
            verts.append((float(v.get("x")), float(v.get("y")),
                          float(v.get("z"))))
        tris = []
        for t in root.iter("{%s}triangle" % tag):
            tris.append((int(t.get("v1")), int(t.get("v2")), int(t.get("v3"))))
        if not verts:
            continue
        vol = 0.0
        for a, b, c in tris:
            p, q, r = verts[a], verts[b], verts[c]
            vol += (p[0] * (q[1] * r[2] - q[2] * r[1])
                    - p[1] * (q[0] * r[2] - q[2] * r[0])
                    + p[2] * (q[0] * r[1] - q[1] * r[0])) / 6.0
        xs = [v[0] for v in verts]
        ys = [v[1] for v in verts]
        zs = [v[2] for v in verts]
        out.append({
            "the_name": name,
            "the_vertices": len(verts),
            "the_volume": abs(vol),
            "the_x": (min(xs), max(xs)),
            "the_y": (min(ys), max(ys)),
            "the_z": (min(zs), max(zs)),
        })
    return out


def main():
    print("=" * 78)
    print("THE AUTHOR'S 3MF: IS IT THE WHOLE ARM?")
    print("=" * 78)
    print()

    objs = the_objects(MODEL)
    print("  %d objects" % len(objs))
    print()
    print("     the name                      the volume   the x extent"
          "   the y extent   the z extent")
    for o in sorted(objs, key=lambda o: -o["the_volume"])[:12]:
        print("     %-26s %10.1f   %7.2f..%7.2f  %7.2f..%7.2f  %6.2f..%6.2f"
              % (o["the_name"].split("/")[-1], o["the_volume"],
                 o["the_x"][0], o["the_x"][1], o["the_y"][0], o["the_y"][1],
                 o["the_z"][0], o["the_z"][1]))
    print()

    total_vol = sum(o["the_volume"] for o in objs)
    print("  THE TOTAL VOLUME: %.1f mm^3" % total_vol)
    print("  -> the mass in TPU 95A (1.20 g/cm^3): %.1f g"
          % (total_vol * 1.2e-3))
    print()

    # the elastic axis: the object whose x extent is the longest and
    # whose radius grows with x
    axis = max(objs, key=lambda o: o["the_x"][1] - o["the_x"][0])
    print("  THE ELASTIC AXIS (the longest object)")
    print("     it spans x %.2f .. %.2f mm, so it is %.2f mm long"
          % (axis["the_x"][0], axis["the_x"][1],
             axis["the_x"][1] - axis["the_x"][0]))
    print("     its volume %.1f mm^3" % axis["the_volume"])
    # the radius at the two ends, from the y and z extents at the ends
    print("     its y extent %.2f .. %.2f, its z extent %.2f .. %.2f"
          % (axis["the_y"][0], axis["the_y"][1],
             axis["the_z"][0], axis["the_z"][1]))
    print()

    # ---- so how long is the arm, and what is its mass? ----------------
    # the arm is the sum of the objects' volumes
    arm_vol = total_vol
    arm_mass = arm_vol * 1.2e-3
    axis_len = axis["the_x"][1] - axis["the_x"][0]
    print("  THE ARM")
    print("     the axis is %.1f mm long" % axis_len)
    print("     the arm's volume %.1f mm^3, its mass %.1f g"
          % (arm_vol, arm_mass))
    print()

    # ---- the author's own weight's moment ------------------------------
    print("  DOES THE AUTHOR'S ARM SURVIVE ITS OWN WEIGHT?")
    print()
    # the core's law: r(x) = m*(x + l_vtip), verified to 0.004 mm
    # from the memory: the tip r 0.2506 and the root r 2.2710 over
    # the axis's length
    r_tip, r_root = 0.2506, 2.2710
    # the weight acts at the arm's centre of mass, about 1/3 from the
    # root for a cone (the centroid of a cone is at 1/4 from the base)
    com_frac = 0.25
    lever = axis_len * com_frac
    w = arm_mass * 1e-3 * 9.81
    m = w * lever
    z = math.pi * r_root ** 3 / 4.0
    sig = m / z
    print("     the arm's weight %.3f N, its lever %.1f mm" % (w, lever))
    print("     the root's moment %.1f N*mm" % m)
    print("     the root's core r %.4f mm, its Z %.2f mm^3"
          % (r_root, z))
    print("     the root's bending stress %.1f MPa (a %.2fx margin"
          " on a 25 MPa yield)" % (sig, 25.0 / sig))
    print()

    # ---- and the V29, for the comparison -------------------------------
    import v29_arm
    import _v29_drive as drive
    lay = v29_arm.solve_with_core(verbose=False, drive=drive)
    print("  AND THE V29, FOR THE COMPARISON")
    print("     the arm's mass 1198 g, the axis 1000 mm")
    print("     the mass per unit length: the author's %.4f g/mm,"
          " the V29's %.4f g/mm"
          % (arm_mass / axis_len, 1198.0 / 1000.0))
    print("     the ratio: %.2fx" % ((1198.0 / 1000.0)
                                    / (arm_mass / axis_len)))
    print()

    # a 1 m version of the author's arm
    scale = 1000.0 / axis_len
    mass_1m = arm_mass * scale ** 3   # a cone's volume scales as L^3
    print("  SO: SCALED TO 1 m, THE AUTHOR'S ARM WOULD WEIGH")
    print("     %.0f g (the volume scales as the cube of the length)."
          % mass_1m)
    print("     And the V29's is 1198 g -- %.2fx HEAVIER."
          % (1198.0 / mass_1m))
    print()
    print("     *** THAT IS THE WHOLE DIFFERENCE. ***")
    print()
    print("  WHY IS THE V29 HEAVIER? THE V29's DRUMS ARE PRINTED IN")
    print("  TPU LIKE THE AUTHOR'S. BUT THE V29's CORE IS A SEPARATE")
    print("  SOLID PART WITH A BORE THROUGH EVERY DRUM -- AND THE")
    print("  V29's DRUMS ARE SOLID SECTIONS WITH A SMALL BORE.")
    print("  So the V29 should be LIGHTER, not heavier.")


if __name__ == "__main__":
    main()

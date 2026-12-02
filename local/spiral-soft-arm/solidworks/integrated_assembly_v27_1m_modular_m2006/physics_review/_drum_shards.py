"""THE DRUM's BOOLEAN LOOP, SHARDED AND INCREMENTAL.

*** (2026-12-01) *** `v30_drum.py`'s intrusion loop is 52 OCC booleans
*** of a curved core against a drum, and at the new design point each
*** drum is BIGGER (the root drum is 133 mm long with a 60 mm radius)
*** and the CORE is FATTER, so the boolean is much slower than it was at
*** 42 units. *** The run TIMED OUT at 50 minutes -- and the timeout
*** kill left a LOG THAT LOOKED FINE (the last line before it was the
*** table's header) and the STALE ARTEFACT from Nov 30 still on disk.
*** See [[the-exit-code-not-the-log]] and
*** [[the-v29-cad-artefact-was-stale-and-nobody-checked]].

*** *** AND THE FIRST SHARDING ATTEMPT OOM'd: *** ten OCC processes at
*** once, each holding multi-gigabyte solids, on a 15.4 GB machine --
*** four shards finished and six died silently on their FIRST drum, with
*** nothing in their logs. *** So the shards are INCREMENTAL (each row
*** is appended the moment it is measured, so a death loses one drum and
*** not the shard) and they are run FOUR AT A TIME. ***

*** *** AND THE ROWS ARE ONLY ACCEPTED IF THE LAW STILL MATCHES: *** the
*** rows carry the bore's radius, and the reader recomputes it and
*** refuses the file if they disagree -- so a rows file from another
*** design point cannot be read as this one's answer. *** See
*** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] and
*** [[the-guard-must-cover-every-read]].
"""
import io
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
ROWS = os.path.join(HERE, "_drum_rows.jsonl")


def the_jobs():
    """the (j, r_face, r_bore) for every drum, from the layout."""
    import math
    import v30_layout as vl
    import v30_drum as vd
    lay = vl.the_layout()
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    th = math.radians(lay.dtheta_deg)
    out = []
    for j in range(n):
        u = lay.unit(j)
        if j >= n - 1:
            R, a1, sag = 0.0, 0.0, 0.0
        else:
            R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j],
                                              theta=th)
        rc = radii[j]
        rb = rc + sag + vd.CLEAR
        rf = rb + vd.the_wall(u.r_out_max)
        out.append((j, rf, rb, sag, rc))
    return out


def the_measure(j, r_face, r_bore, sag, r_core):
    """the intrusion volume, guarded."""
    import v30_layout as vl
    import v30_drum as vd
    lay = vl.the_layout()
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    try:
        drum = vd.build_v30_drum(lay, j, r_face, r_bore)
        core = vd.build_the_curved_core(lay, j, r_core, l_bond=bonds[j])
        inter = drum.intersect(core)
        if inter is None:
            return float("nan"), True
        return inter.Volume(), False
    except Exception as e:
        sys.stderr.write("the drum %d: %s\n" % (j, e))
        return float("nan"), True


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "worker":
        # the drum indices, and the output file
        idxs = [int(a) for a in sys.argv[2].split(",")]
        out_path = sys.argv[3]
        jobs = {j: (rf, rb, sag, rc)
                for (j, rf, rb, sag, rc) in the_jobs()}
        with open(out_path, "a", encoding="utf-8") as f:
            for j in idxs:
                rf, rb, sag, rc = jobs[j]
                v, failed = the_measure(j, rf, rb, sag, rc)
                rec = {"j": j, "the_sag": sag, "r_core": rc,
                       "r_bore": rb, "r_face": rf,
                       "the_intrusion": v, "the_boolean_failed": failed}
                f.write(json.dumps(rec, default=float) + "\n")
                f.flush()
                sys.stderr.write("the drum %d done (%s)\n" % (j, v))
                sys.stderr.flush()
    elif mode == "plan":
        jobs = the_jobs()
        # *** THE BIG DRUMS FIRST: *** they are the slow ones, so they
        # *** start while the machine is otherwise idle.
        order = sorted(range(len(jobs)),
                       key=lambda i: -jobs[i][0])
        nsh = int(sys.argv[2]) if len(sys.argv) > 2 else 4
        groups = [[] for _ in range(nsh)]
        for k, i in enumerate(order):
            groups[k % nsh].append(jobs[i][0])
        for g in groups:
            print(",".join(str(x) for x in g))
    elif mode == "merge":
        rows = []
        seen = set()
        with open(ROWS, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if rec["j"] in seen:
                    continue
                seen.add(rec["j"])
                rows.append(rec)
        rows.sort(key=lambda r: r["j"])
        print("the rows: %d" % len(rows))
        with open(os.path.join(HERE, "_drum_rows.json"), "w",
                  encoding="utf-8") as f:
            json.dump(rows, f, default=float)

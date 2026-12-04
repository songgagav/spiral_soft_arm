import io
import json
import os
import subprocess
import sys

HERE = ("E:\\Spiral_Robots\\.worktrees\\spiral-soft-arm-v27\\local\\spiral-soft-arm"
        "\\solidworks\\integrated_assembly_v27_1m_modular_m2006\\physics_review")

# *** THE ARTEFACTS ON DISK AGAINST THE ARTEFACTS IN GIT. *** A file
# *** that is newer than its committed version means the committed one
# *** is a STALE ANSWER -- and a stale answer that looks right is the
# *** worst kind. *** The freshness guard (`v30_fresh`) protects the
# *** READERS; this protects the REPOSITORY.
# ***
# *** GIT'S OWN MTIME IS USELESS HERE. *** Git checks the CONTENT, not
# *** the time, so a file can be modified and committed and still have
# *** the same mtime. *** So compare the CONTENT: hash the working
# *** copy and hash git's blob.

out = subprocess.run(["git", "ls-files", "-s"], capture_output=True,
                     cwd=HERE).stdout.decode("utf-8", "replace")
blobs = {}
for line in out.split("\n"):
    if not line.strip():
        continue
    meta, path = line.split("\t", 1)
    mode, sha, stage = meta.split()
    if "_v30_" in path and path.endswith(".json"):
        blobs[os.path.basename(path)] = sha

print("%-28s %-10s %-10s %s" % ("artefact", "on disk", "in git", "state"))
print("-" * 64)
n_stale = 0
n_ok = 0
for name in sorted(blobs):
    p = os.path.join(HERE, name)
    if not os.path.exists(p):
        print("%-28s %-10s %-10s %s" % (name, "-", blobs[name][:8],
                                        "*** MISSING ***"))
        n_stale += 1
        continue
    # *** THE WORKING COPY'S BLOB. *** `git hash-object` computes the
    # *** SAME hash git stores -- so this compares the CONTENT.
    h = subprocess.run(["git", "hash-object", p], capture_output=True,
                       cwd=HERE).stdout.decode().strip()
    same = (h == blobs[name])
    if same:
        n_ok += 1
        state = "the same"
    else:
        state = "*** STALE IN GIT ***"
        n_stale += 1
    print("%-28s %-10s %-10s %s" % (name, h[:8], blobs[name][:8], state))

print()
print("the artefacts that agree: %d, the stale: %d" % (n_ok, n_stale))

# *** AND THE ARTEFACT's OWN VERDICT. *** A file that agrees with git
# *** can still say "the_ok": false -- and that must be visible.
print()
print("=== EACH ARTEFACT's OWN VERDICT ===")
for name in sorted(blobs):
    p = os.path.join(HERE, name)
    if not os.path.exists(p):
        continue
    try:
        d = json.loads(io.open(p, encoding="utf-8").read())
    except Exception as e:
        print("  %-28s *** UNREADABLE: %s" % (name, e))
        continue
    ok = d.get("the_ok")
    n = d.get("the_n_checks")
    nf = d.get("the_n_failures")
    if n is None:
        sc = d.get("the_self_check")
        if isinstance(sc, list):
            n = len(sc)
            nf = sum(1 for c in sc if not c.get("the_pass", True))
    print("  %-28s the_ok=%-6s the checks=%-4s the failures=%s"
          % (name, ok, n, nf))

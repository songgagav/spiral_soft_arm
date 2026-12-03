"""PATCH: THE CRITERION's CONTROL's MESSAGE HAS THE WRONG PRECEDENCE.

*** (2026-12-03) *** THE CONTROL NOW FIRES AT ALL 29 JOINTS, *** and THE
*** *** VERIFY IS GREEN, *** BUT IT PRINTS A CONTRADICTION:
*** ***
*** ***     [PASS] the criterion's NEGATIVE CONTROL fired at every joint
*** ***            *** THE CRITERION NEVER FIRES ***
*** *
*** *** THE REASON IS THE CONDITIONAL's PRECEDENCE. *** THE MESSAGE WAS:
*** ***
*** ***     "the collapsed joint fired the criterion at %d of the %d joints"
*** ***     % (n - 1 - len(ctrl_bad), n - 1)
*** ***     if ctrl_bad else "*** THE CRITERION NEVER FIRES ***"
*** *
*** *** IN PYTHON, "%" BINDS TIGHTER THAN THE CONDITIONAL, *** so THIS
*** *** PARSES AS:
*** ***
*** ***     ("..." % (...)) if ctrl_bad else "*** NEVER FIRES ***"
*** *
*** *** AND WHEN THE CONTROL *DOES* FIRE, "ctrl_bad" IS EMPTY, *** so THE
*** *** CONDITIONAL TAKES THE "else" BRANCH *** AND PRINTS "NEVER FIRES"
*** *** EXACTLY WHEN IT FIRED MOST. *** *** IT READS AS A PASS WITH A
*** *** CONTRADICTORY NOTE, *** AND A READER CANNOT TELL WHICH HALF IS
*** *** TRUE. *** *** SEE [[a-silent-return-is-a-degradation-nobody-counts]]
*** *** AND [[one-key-name-for-the-checks]].
*** *
*** *** THE FIX: *** PARENTHESES THE FORMATTED STRING, *** so THE
*** *** CONDITIONAL CHOOSES BETWEEN TWO WHOLE MESSAGES. *** AND THE
*** *** SUCCESS MESSAGE ITSELF IS KEPT SEPARATE FROM THE FAILURE TEXT, so
*** *** A PASS NEVER CARRIES THE FAILURE's WORDS.

*** THE REPLACEMENT TEXT LIVES IN ITS OWN FILE, *** "_ctrl_msg_new.txt", so
*** *** THIS SCRIPT HAS NO QUOTING TO GET WRONG. *** *** THAT IS THE SAME
*** *** REASON THE REPO's PATCHES ARE FILES AND NOT HEREDOCS.
"""

import io

HERE = 'local/spiral-soft-arm/solidworks/integrated_assembly_v27_1m_modular_' \
       'm2006/physics_review/'
p = HERE + 'v30_verify.py'
new_txt = HERE + '_ctrl_msg_new.txt'

raw = io.open(p, 'r', encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in raw else '\n'

NEW = io.open(new_txt, 'r', encoding='utf-8', newline='').read()
if '\r\n' in raw and '\r\n' not in NEW:
    NEW = NEW.replace('\n', '\r\n')
if '\n' in NEW and '\r\n' not in NEW:
    NEW = NEW.replace('\n', nl)

# THE OLD BLOCK: FROM THE "say(not ctrl_bad," LINE TO THE LINE THAT ENDS IT.
lines = raw.split(nl)
out = []
i = 0
hits = 0
while i < len(lines):
    ln = lines[i]
    if (ln.strip() == 'say(not ctrl_bad,' and i + 1 < len(lines)
            and "criterion's NEGATIVE CONTROL fired at every joint"
            in lines[i + 1]):
        # SKIP TO THE END OF THIS say() CALL
        j = i
        depth = 0
        while j < len(lines):
            depth += lines[j].count('(') - lines[j].count(')')
            if depth == 0 and j > i:
                break
            j += 1
        out.append(NEW.rstrip('\r\n'))
        hits += 1
        i = j + 1
        continue
    out.append(ln)
    i += 1

assert hits == 1, hits
raw = nl.join(out)
io.open(p, 'w', encoding='utf-8', newline='').write(raw)
print("PATCHED the control's message")

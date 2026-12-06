"""COMMIT WITH A CHINESE MESSAGE, WITHOUT THE HEREDOC MANGLING IT.

*** THE PROBLEM. *** A bash heredoc (`cat > f <<'EOF' ... EOF`) mangles
the Chinese text: some characters come out as U+FFFD (the replacement
character).  Three commits in a row were affected, and each one had to
be amended.  The shell is not the culprit -- it is the encoding
round-trip through the heredoc.

*** THE FIX. *** Write the message with the Write tool (which writes
UTF-8 directly), then commit with `git commit -F <file>`.

*** THIS SCRIPT IS THE LAST LINE OF DEFENCE. *** It checks the message
for U+FFFD before committing, and refuses to commit a mangled one.

Usage:
    python _commit.py <message-file> [<paths> ...]
"""
import subprocess
import sys

BAD = "�"


def the_message(path):
    with open(path, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8")
    return text


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    msg_path = argv[1]
    paths = argv[2:]

    text = the_message(msg_path)
    if BAD in text:
        print("*** THE MESSAGE IS MANGLED *** (%d replacement character(s))"
              % text.count(BAD))
        for i, line in enumerate(text.split("\n")):
            if BAD in line:
                print("  the line %d: %r" % (i + 1, line))
        print("*** NOTHING WAS COMMITTED. ***")
        print("Write the message with the Write tool, not with a")
        print("shell heredoc -- the heredoc mangles the Chinese.")
        return 1
    print("the message is clean (%d characters, %d lines)"
          % (len(text), text.count("\n") + 1))

    cmd = ["git", "commit", "-F", msg_path]
    if paths:
        cmd += ["--"] + paths
    out = subprocess.run(cmd, capture_output=True)
    sys.stdout.write(out.stdout.decode("utf-8", "replace"))
    sys.stderr.write(out.stderr.decode("utf-8", "replace"))
    return out.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv))

"""parts.py: which open lines of a file go with a landing or a try, while another has open lines in the same file.

`src/a.rs:12-20` stands for the open changes that touch these lines, as the file stands now. The person who names it leaves all else there as it is."""
# /// script
# requires-python = ">=3.9"
# [tool.furb]  # no check: land.py and `cargo xtask try` call it, and tries.py proves it
# ///
import re, subprocess, sys

def part(word):
  """The path that a word names, and its first and last line, or 0 for the whole."""
  found = re.fullmatch(r"(.+?):(\d+)(?:-(\d+))?", word)
  return (found[1], int(found[2]), int(found[3] or found[2])) if found else (word, 0, 0)

def put(words, at, env):
  """Takes these paths as they stand in a tree into the index that env names, and touches no file there."""
  def git(*words, given=b""):
    got = subprocess.run(["git", *words], cwd=at, env=env, input=given, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if got.returncode: sys.exit(f"git {words[0]}: {got.stderr.decode(errors='replace').strip()}")
    return got.stdout
  some = {}
  for name, *lines in map(part, words): some.setdefault(name, []).append(lines)
  if whole := [name for name, lines in some.items() if [0, 0] in lines]: git("add", "-A", "--", *whole)
  for name in some.keys() - {*whole}:
    head, *changes = re.split(rb"(?m)^(?=@@ )", git("diff", "-U0", "--no-color", "--no-ext-diff", "--no-renames", "HEAD", "--", name))
    taken, stands, left = [], [], 0
    for one in changes:
      old, gone, new, came = (int(n) for n in re.match(rb"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", one).groups(b"1"))
      last = new + came - 1 if came else new + 1  # lines that went away stood between these two
      if any(new <= hi and last >= lo for lo, hi in some[name]): taken.append(b"@@ -%d,%d +%d,%d @@\n" % (old, gone, new - left, came) + one.split(b"\n", 1)[1])
      else: left += came - gone; stands.append(f"{new}-{last}")
    if not taken: sys.exit(f"{name} has no open change at the lines that you name. {'Open are ' + ', '.join(stands) if stands else 'None is open there, and a new file goes whole'}")
    git("apply", "--cached", "--unidiff-zero", "-", given=head + b"".join(taken))

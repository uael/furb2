"""usage: does each command of furb tell its own usage, does a mistyped one name the nearest, and does none of this start a daemon?

  python3 xtask/check/usage.py

A script stands in place of the model, so a word that goes there by mistake costs nothing. Each planted fault is a program in front of furb
that brings the fault back, and the same judge must see it. A person at a terminal reads ~ for his home, and a pipe gets the path whole. At the end a text that only speaks of --help must still reach the session."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.usage]
# when = "after"
# builds = true
# reads = ["xtask/check/scripted"]
# ///
import os, pty, re, shutil, sqlite3, subprocess, sys
from kills import FURB, TMP, Session

COMMANDS = "ask", "say", "watch", "log", "stop", "restart", "rollback", "config", "run", "sessions", "serve", "socket", "keep", "compile"
HELP = [[name, flag] for name in COMMANDS for flag in ("--help", "-h")] + [["run", "--model", "scripted", "--help"], ["run", "--model", "scripted", "-h"], ["config", "--here", "--help"], ["config", "--project", "-h"], ["say", "--help", "me"]]
MISTYPED = {"rnu": "run", "aks": "ask", "sya": "say", "wacth": "watch", "confg": "config", "server": "serve", "kepe": "keep", "compil": "compile"}
WRONG = ["say"], ["ask"], ["run"], ["say", ""], ["ask", "--hlep"], ["say", "--hlep", "me"], ["run", "--model", "scripted"], ["run", "--model", "scripted", "--hlep"], ["watch", "now"], ["log", "main", "a", "b"], ["stop", "now"], ["restart", "now"], ["rollback", "now"], ["sessions", "now"], ["socket", "a", "b"], ["serve"], ["keep"], ["compile", "interpreter"]
PLANTS = [  # each with the call that must show it, and what stands in front of "$FURB"
  ("the word --help goes to the model", "say --help", 'case "$*" in "say --help") exec "$FURB" say "the word --help";; esac; exec "$FURB" "$@"'),
  ("a command is not listed", "--help", 'case "$1" in --help) "$FURB" --help | grep -v "^  watch";; *) exec "$FURB" "$@";; esac'),
  ("a usage has no example", "ask -h", 'case "$2" in -h) "$FURB" "$@" | grep -v Example;; *) exec "$FURB" "$@";; esac'),
  ("a mistyped command names no other", "sya", '[ "$1" != sya ] || { echo "furb: no command has the name sya" >&2; exit 1; }; exec "$FURB" "$@"'),
  ("a terminal shows a home whole", "serve ~/none", 'case "$*" in "serve "*/none) "$FURB" "$@" 2>&1 | cat >&2; exit 1;; esac; exec "$FURB" "$@"'),
  ("help is told as a fault", "ask --help", 'case "$2" in --help) "$FURB" "$@"; exit 1;; esac; exec "$FURB" "$@"'),
]

BOUND = 60  # seconds after which a call counts as one that never ends: a busy machine needs some to begin a session

class Place(Session):
  """A folder whose session no command has opened yet. The model answers at once, so a word that reaches it by mistake starts no long work."""
  def __init__(self, folder):
    super().__init__(folder, 1)
    (folder / "h/kits/scripted/words").write_text("say('the model answers') if furb.asking.get().id == 'room' else answer('the model answers')")

  def furb(self, program, *words, bound=BOUND):
    try: got = subprocess.run([*program, *words], cwd=self.work, env={**self.env, "FURB": FURB}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=bound)
    except subprocess.TimeoutExpired: return None, "", f"it never ended in {bound} s"
    return got.returncode, got.stdout, got.stderr

  def faulted(self, program, *words):
    """What stands on a terminal, and what comes by a pipe, when a command with these words fails under a home of its own."""
    ours, theirs = pty.openpty()
    how = {"cwd": self.work, "env": {**self.env, "FURB": FURB, "HOME": str(self.folder)}, "stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "timeout": BOUND}
    try:
      subprocess.run([*program, *words], stderr=theirs, **how)
      return os.read(ours, 4000).decode(), subprocess.run([*program, *words], stderr=subprocess.PIPE, text=True, **how).stderr
    finally: os.close(ours), os.close(theirs)

  def daemons(self): return subprocess.run(["pgrep", "-f", f"serve {self.work.resolve()}"], capture_output=True, text=True).stdout.split()

  def clean(self):
    subprocess.run(["pkill", "-KILL", "-f", f"serve {self.work.resolve()}"])
    shutil.rmtree(self.folder, ignore_errors=True)

def judge(place, program):
  faults = []
  def law(holds, words, *seen): holds or faults.append(f"furb {' '.join(words)}: {' '.join(map(repr, seen))[:400]}")
  code, listed, err = place.furb(program, "--help")
  about = {row.split()[0]: row.split(None, 1)[1] for row in listed.splitlines() if row[:2] == "  " and row.split()[0] in COMMANDS}
  law((code, err) == (0, "") and [*about] == [*COMMANDS], ["--help"], "lists", [*about], code, err)
  for word in "-h", "help": law(place.furb(program, word) == (0, listed, ""), [word], "is not furb --help")
  for words in HELP:
    code, out, err = place.furb(program, *words)
    rows = out.splitlines()
    law((code, err) == (0, "") and rows[0] == about.get(words[0]) and rows[2].startswith(f"Usage: furb {words[0]}") and rows[-1].startswith(f"Example: furb {words[0]}"), words, code, out, err)
  for word, name in MISTYPED.items():
    code, out, err = place.furb(program, word, "--help")
    law((code, out) == (1, "") and f"no command has the name {word}. Did you mean {name}" in err, [word], code, out, err)
  for words in WRONG:
    code, out, err = place.furb(program, *words)
    law((code, out) == (1, "") and f"\nUsage: furb {words[0]}" in err and f"\nExample: furb {words[0]}" in err, words, code, out, err)
  code, out, err = place.furb(program, "--in", "x", "sessions")
  law((code, out) == (1, "") and "it takes no --in" in err, ["--in", "x", "sessions"], code, out, err)
  shown, piped = place.faulted(program, "serve", f"{place.folder}/none")
  law("furb: ~/none: " in shown and str(place.folder) not in shown, ["serve", "~/none"], "a terminal shows", shown)
  law(f"furb: {place.folder}/none: " in piped, ["serve", "~/none"], "a pipe gets", piped)
  law(not (place.folder / "h/sessions").exists(), ["..."], "a session was made")
  law(not (runs := place.daemons()), ["..."], "daemons run", runs)
  return faults

def said(place):
  """A text that speaks of an option or begins like one is a text, and it shows that a daemon would be seen."""
  faults = []
  for words in ["say", "what", "does", "--help", "do"], ["say", "- a list"], ["say", "--help says too much"], ["say", "-help me"]:
    code, out, err = place.furb([FURB], *words)
    if code != 0 or not place.daemons(): return [f"furb {' '.join(words)}: exit {code}, {out!r} {err[-400:]!r}, daemons {place.daemons()}"]
    db = sqlite3.connect(place.place / "main/log")
    try: kept = db.execute("select count(*) from entry where kind = 'message' and said like ?", [f'%"{" ".join(words[1:])}"%']).fetchone()[0]
    finally: db.close()
    if kept != 1: faults.append(f"furb {' '.join(words)}: the text stands {kept} times in the log")
  for words, want in (["config", "kits.wishes.uses", "date", "--here"], ["date"]), (["config", "kits.wishes.uses", "--", "--date"], ["--date"]):
    got = place.furb([FURB], *words)
    stands = [value for line in "\n".join(file.read_text() for file in place.folder.rglob("furb.toml")).splitlines() if "uses" in line for value in re.findall(r'"([^"]*)"', line)]
    if got[0] or not {*want} <= {*stands} or any("--here" in value for value in stands): faults.append(f"furb {' '.join(words)}: {got}, and the files say {stands}")
  return faults

def main():
  base = TMP / f"furb-usage/{os.getpid()}"
  place, wrong = Place(base / "0"), []
  try: wrong += judge(place, [FURB]) + said(place)
  finally: place.clean()
  for n, (name, call, script) in enumerate(PLANTS, 1):
    place = Place(base / str(n))
    try: seen = judge(place, ["sh", "-c", script, "furb"])  # no new file to execute, which macOS would examine for seconds
    finally: place.clean()
    print(f"planted: {name}: {seen[0][:150] if seen else 'NOT SEEN'}", flush=True)
    if not seen or not seen[0].startswith(f"furb {call}: ") or any("never ended" in one for one in seen): wrong.append(f"a planted fault is not seen by its own call: {name}: {seen[:3]}")
  shutil.rmtree(base, ignore_errors=True)
  print(f"{len(COMMANDS)} commands, {len(HELP)} calls for help, {len(MISTYPED)} mistyped, {len(WRONG)} with wrong words, {len(PLANTS)} planted faults")
  print("\n".join([f"{len(wrong)} faults", *wrong[:8]]) if wrong else "no fault")
  return bool(wrong)

if __name__ == "__main__": sys.exit(main())

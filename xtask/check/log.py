"""log: what a session did and what it waits for, read from its log while it runs or after.

  python3 xtask/check/log.py <a log, or a folder that holds sessions> [--last <rows>] [--since <row>] [--wide <letters>] [--faults]

Each row has its number, its time, the seconds since the row before, and its words. Each agent has a log of its own. "!!" marks what failed: a program that
raised, a call that ended with a fault, a row that was cut. Then each open call with its age, and at the end which build serves the session and how long that one took to get it. It writes nothing."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb]  # no check: a person or a program calls it
# ///
import argparse, json, pathlib, re, sqlite3, time


def clock(at): return time.strftime("%H:%M:%S", time.localtime(at))


def cause(text):
  """The line that names the error, else the last one: a program can print more after its traceback."""
  lines = str(text).strip().splitlines()
  return next((line for line in reversed(lines) if re.match(r"[\w.]*(Error|Exception|Refused|Exit)\b", line)), lines[-1])


def faults(kind, words, cut):
  if cut: yield f"cut: {cause(cut)}"
  if kind == "done" and len(words) > 3 and words[3]: yield f"{words[1]}: {cause(words[3])}"
  if kind == "reply":
    for name, text in words[4]:
      if "Traceback (most recent" in str(text): yield f"{name}: {cause(text)}"


def told(path, last, since, wide, only):
  print(f"== {path}")
  db = sqlite3.connect(path)
  try: rows = db.execute("select row, at, kind, said, undone from entry order by row").fetchall()
  except sqlite3.OperationalError as why: return print(f"   {why}")
  before = rows[0][1] if rows else 0
  for i, (n, at, kind, said, cut) in enumerate(rows):
    gap, before = at - before, at
    if n < since or (last and i < len(rows) - last): continue
    wrong = list(faults(kind, json.loads(said), cut))
    if not only: print(f"{n:>5} {clock(at)} {f'+{gap:.1f}' if gap >= 0.05 else '':>7} {said[:wide]}".replace("\\n", " / "))
    for one in wrong: print(f"   !! {f'{n} {clock(at)} ' if only else ''}{one[:4 * wide]}")
  begun = {f"{kind}{n}": at for n, at, kind, *_ in rows}
  for name, in db.execute("select name from call"):
    print(f"   open: {name} of {path.parent.name}" + (f", since {clock(begun[name])}, {time.time() - begun[name]:.0f} s" if name in begun else ""))


parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("path", type=pathlib.Path)
parser.add_argument("--last", type=int, default=0)
parser.add_argument("--since", type=int, default=0)
parser.add_argument("--wide", type=int, default=160)
parser.add_argument("--faults", action="store_true")
words = parser.parse_args()
within = "*/log" if (words.path / "main/log").exists() else "**/log"  # the scratch folders of a session hold sessions of checks, which come and go
found = [words.path] if words.path.is_file() else sorted((p for p in words.path.glob(within) if p.is_file() and p.stat().st_size), key=lambda p: p.stat().st_mtime)
if not found: raise SystemExit(f"no log of a session stands under {words.path}")
for path in found: told(path, words.last, words.since, words.wide, words.faults)
for path in sorted({path.parent.with_name("build.json") for path in found}):
  if not path.exists(): continue
  note = json.loads(path.read_text())
  print(f"== {path.parent} runs the build {note.get('good')}" + (f", which had it {note['took']:.0f} s after it stood there" if note.get("took") else ""))
  if (left := note.get("left")) and left.get("why"): print(f"   !! it went back from {left['furb'].get('root')}: {cause(left['why'])}")

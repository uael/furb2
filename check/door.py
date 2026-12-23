"""door: `cargo xtask check` plays what a change calls for and nothing else, and tells a fault each time it is asked.

It plays check/all.py in a repository of its own, with checks of one line that write down that they ran. Each planted fault is one edit of all.py, and the law that it names must see it."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.door]
# when = "change"
# reads = ["check/all.py"]
# ///
import pathlib, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from kills import ROOT, TMP

HEAD = '# /// script\n# requires-python = "==3.14.*"\n# [tool.furb.{name}]\n# when = "commit"\n# reads = ["{reads}"]\n# ///\nimport os, pathlib, signal\nopen("{out}/ran", "a").write("{name} ")\n'
CHECKS = {"holds": ("a.txt", ""), "breaks": ("b.txt", 'raise SystemExit("the bridge is out")'), "killed": ("c.txt", 'if not pathlib.Path("{out}/calm").exists(): os.kill(os.getpid(), signal.SIGKILL)')}
PLANTS = [  # the law that sees it, and the edit
  ("what held", 'and not bench and proof(name, digest).exists()]', "and False]"), ("what broke", 'due if row[0] not in held and row[0] not in broke', "due if row[0] not in held"),
  ("what broke", "good, cold = not broke,", "good, cold = True,"), ("an edit", 'hashlib.sha256(repr([row', 'hashlib.sha256(repr([row[0]'),
  ("a name", "if name not in asked and not bench and name not in held and", "if name not in held and"), ("a kill", "if wrong and not 0 <= CODES.get(name, 1) <= 128:", "if False:"),
]

def played(source):
  """The law that this all.py breaks first, with what was seen, or nothing."""
  with tempfile.TemporaryDirectory(dir=TMP, prefix="furb-door-") as at:
    root = pathlib.Path(at) / "r"
    (root / "check").mkdir(parents=True)
    git = lambda *words: subprocess.run(["git", "-C", root, "-c", "user.name=a", "-c", "user.email=a@b", *words], check=True, capture_output=True)
    (root / "check/all.py").write_text(source)
    (root / ".gitignore").write_text("target\n")
    for name, (reads, body) in CHECKS.items():
      (root / f"check/{name}.py").write_text((HEAD + body).format(name=name, reads=reads, out=root.parent))
      (root / reads).write_text("one\n")
    git("init", "-q"); git("add", "-A"); git("commit", "-q", "-m", "one")
    def check(*words):
      """What ran, the exit code and what was told."""
      (root.parent / "ran").write_text("")
      got = subprocess.run([sys.executable, "-B", "check/all.py", *(words or ["--quick"])], cwd=root, capture_output=True, text=True)
      return sorted((root.parent / "ran").read_text().split()), got.returncode, got.stdout + got.stderr
    laws = [
      ("the first run", lambda: check(), lambda ran, code, told: ran == ["breaks", "holds", "killed"] and code and "the bridge is out" in told and "holds: holds (" in told),
      ("what held", lambda: check(), lambda ran, code, told: "holds" not in ran and "held before on the same files: holds" in told),
      ("a kill", lambda: (root.parent / "calm").write_text("x") and check(), lambda ran, code, told: "killed" in ran and "killed: holds (" in told),
      ("what broke", lambda: check(), lambda ran, code, told: ran == [] and code and "the bridge is out" in told),
      ("a name", lambda: check("breaks"), lambda ran, code, told: ran == ["breaks"] and code and told.count("the bridge is out") == 1),
      ("an edit", lambda: (root / "a.txt").write_text("two\n") and check(), lambda ran, code, told: ran == ["holds"]),
    ]
    for law, act, holds in laws:
      if not holds(*(got := act())): return law, got
  return None

def main():
  source = (ROOT / "check/all.py").read_text()
  if gone := [old for _, old, _ in PLANTS if source.count(old) != 1]: return print("FAULT the place of a planted fault is gone:", *gone, sep="\n") or True
  with ThreadPoolExecutor() as pool: right, *wrong = pool.map(played, [source, *(source.replace(old, new) for _, old, new in PLANTS)])
  if right: return print(f"FAULT {right[0]}: {right[1]}") or True
  missed = [f"{law}: {old!r} became {new!r}, and {seen[0] if seen else 'nothing'} saw it" for (law, old, new), seen in zip(PLANTS, wrong) if not seen or seen[0] != law]
  print(*(f"NOT SEEN {one}" for one in missed), f"6 laws hold, and {len(PLANTS) - len(missed)} of {len(PLANTS)} planted faults are seen", sep="\n")
  return bool(missed)

if __name__ == "__main__": sys.exit(main())

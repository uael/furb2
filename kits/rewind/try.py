"""try: the scripts with which this kit keeps files and puts them back, on a repository of git in a folder of its own, week after week.

No daemon and no model take part. Each case must hold, and each planted fault must break one."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.rewind]
# when = "change"
# reads = ["kits/rewind"]
# ///
import ast, os, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "check"))
import kills  # noqa: F401 since it takes away what names a repository from outside

TEXT = (HERE / "agent.py").read_text()
PLANTS = [
  ("a store needs the one of the week before", '[ "$own/furb.index" -nt "$began" ] && ', ""),
  ("no store ever goes", "tail -n +5", "tail -n +500"),
  ("what is older is read as no change", '|| { echo "furb keeps', '|| true || { echo "furb keeps'),
  ("a large file is kept", "$1 > 20000", "$1 > 20000000"),
]

class Place:
  def __init__(self, base, text):
    self.base, self.work = base, base / "w"
    names = {}
    for one in ast.parse(text).body:
      if isinstance(one, ast.Assign) and one.targets[0].id in ("_HEAD", "_ALL", "_KEEP", "_DIFF", "_DROP", "_PUT"): exec(ast.unparse(one), names)
    self.scripts = names
    (base / "bin").mkdir(parents=True); (self.work / "deep").mkdir(parents=True)
    (base / "bin/date").write_text('#!/bin/sh\necho "$WEEK"\n'); (base / "bin/date").chmod(0o755)
    self.git("init", "-q"); (self.work / "a").write_text("one\n"); (self.work / ".gitignore").write_text("free\n")
    self.git("add", "."); self.git("-c", "user.name=ada", "-c", "user.email=ada@example.com", "-c", "commit.gpgsign=false", "commit", "-qm", "first")

  def git(self, *words): return subprocess.run(["git", *words], cwd=self.work, capture_output=True, text=True, check=True).stdout

  def run(self, name, *words, week="2026-01", stdin=""):
    env = {**os.environ, "PATH": f"{self.base / 'bin'}:{os.environ['PATH']}", "WEEK": week}
    ran = subprocess.run(["sh", "-c", self.scripts[name], "sh", *words], cwd=self.work / "deep", env=env, input=stdin, capture_output=True, text=True)
    return ran.returncode, ran.stdout

  def keep(self, week="2026-01"):
    code, out = self.run("_KEEP", week=week)
    assert not code, out
    big, tree, _, top = out.split("\n")[-5:-1]
    assert pathlib.Path(top).samefile(self.work), top
    return tree, big

  def back(self, now, was, week="2026-01"):
    """Take the files back, as the kit does. It gives why not."""
    code, out = self.run("_DIFF", now, was, week=week)
    if code: return out.strip()
    rows = out.split("\0")[:-1]
    those = dict(zip(rows[1::2], rows[::2]))
    gone, there = ("".join(p + "\0" for p, how in those.items() if (how == "D") == one) for one in (True, False))
    for ran in self.run("_DROP", week=week, stdin=gone), self.run("_PUT", was, week=week, stdin=there): assert not ran[0], ran

  def files(self): return {str(p.relative_to(self.work)): p.read_text() for p in sorted(self.work.rglob("*")) if p.is_file() and ".git" not in p.relative_to(self.work).parts}

def one_change(at):
  """What changed, came and went is as it was, and git knows of nothing."""
  (at.work / "new é").write_text("mine\n"); (at.work / "free").write_text("ignored\n")
  seen = lambda: (at.git("count-objects", "-v"), at.git("ls-files", "-s"), at.git("for-each-ref"), at.git("log", "--oneline"))
  git, files, (was, big) = seen(), at.files(), at.keep()
  (at.work / "a").write_text("two\n"); (at.work / "new é").unlink(); (at.work / "deep/er").mkdir(parents=True); (at.work / "deep/er/b").write_text("b\n")
  now, _ = at.keep()
  assert at.back(now, was) is None and at.files() == files and seen() == git and not big, at.files()
  assert at.back(was, now) is None and at.files()["a"] == "two\n" and "new é" not in at.files(), at.files()

def weeks(at):
  """The store of each week stands alone, the oldest goes, and who asks for what went reads so."""
  (at.work / "new").write_text("never in git\n")
  trees = [at.keep(f"2026-0{n}")[0] for n in range(1, 7)]
  stores = sorted(p.name for p in (at.work / ".git/furb").iterdir())
  assert stores == ["2026-03", "2026-04", "2026-05", "2026-06"], stores
  (at.work / "new").unlink(); now, _ = at.keep("2026-06")
  assert at.back(now, trees[2], "2026-06") is None and at.files()["new"] == "never in git\n", at.files()
  (at.work / "a").write_text("two\n"); now, _ = at.keep("2026-07")
  subprocess.run(["rm", "-r", *(str(at.work / ".git/furb" / name) for name in stores[1:])], check=True)
  (at.work / "new").unlink()
  assert at.back(at.keep("2026-07")[0], now, "2026-07") is None and at.files()["new"] == "never in git\n", at.files()
  gone = subprocess.run(["git", "mktree"], cwd=at.work, input="", capture_output=True, text=True, env={**os.environ, "GIT_OBJECT_DIRECTORY": str(at.base)}).stdout.strip()
  assert "longer ago" in (at.back(now, "1" * 40, "2026-07") or "") and gone, "what is gone reads as no change"

def large(at):
  """A new file over 20 MB is not kept, and is named with its time and size, so its change shows."""
  (at.work / "huge file").write_bytes(b"x" * (21 << 20))
  tree, big = at.keep()
  assert "huge" not in at.git("--git-dir", ".git", "status", "--short", "a") and big.split(" ", 2)[1:] == [str(21 << 20), "huge file\t"], big[:200]
  (at.work / "huge file").write_bytes(b"x" * (22 << 20))
  assert at.keep()[0] == tree and at.keep()[1] != big, big

CASES = one_change, weeks, large

def broken(text):
  told = []
  for case in CASES:
    with tempfile.TemporaryDirectory(prefix="furb-rewind-") as base:
      try: case(Place(pathlib.Path(base), text))
      except Exception as why: told.append(f"{case.__name__}: {type(why).__name__}: {why}")
  return told

bad = broken(TEXT)
for name, old, new in PLANTS:
  if TEXT.count(old) != 1: bad.append(f"the place of a planted fault is gone: {name}")
  elif not broken(TEXT.replace(old, new)): bad.append(f"no case sees that {name}")
print("\n".join([*bad, f"{len(CASES)} cases, {len(PLANTS)} planted faults, {len(bad)} do not hold"]))
sys.exit(bool(bad))

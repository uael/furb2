"""clouds.py: what cloud.py makes of the words of GitHub, played with a stand-in of its API. A run that the list of runs lacks for one look still waits, and is no end.
The run of a play that was killed is cancelled, since it would take a machine for nobody.

  uv run -q --no-project -p 3.14 python -B xtask/check/clouds.py"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.clouds]
# when = "change"
# reads = ["xtask/check/cloud.py", "xtask/check/public.py"]
# ///
import contextlib, io, json, os, pathlib, subprocess, sys, tempfile, time, types
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).parent
FAULTS = {
  "a play ends once our calls of the hour are used up": ('time.sleep(60); continue', "pass"),
  "each command takes a machine": ("SIDE = 3", "SIDE = 1"),
  "a run that the list lacks has ended": ('or json.loads(api(f"runs/{run}", home))["status"]', 'or "completed"'),
  "the run of a killed play stays": ("for one in run: said(", "for one in []: said("),
}

class GitHub:
  """Answers as the API does: a run waits for five looks, and the third list lacks it."""
  def __init__(self, real, home): self.real, self.home, self.looks, self.name, self.cancelled, self.kept = real, home, 0, "", [], None
  def said(self, *words, at=".", ok=False, **env):
    if words[0] != "gh": return self.real(*words, at=at, ok=ok, **env)
    line, over = " ".join(map(str, words)), self.looks > 5
    status = "completed" if over else "queued"
    if "workflow run" in line: self.name = next(word[5:] for word in words if str(word).startswith("name=")); return ""
    if "run cancel" in line: self.cancelled.append(str(words[3])); return ""
    if "caches?" in line: return '{"total_count": 1}'
    if "prove.yml/runs" in line:
      self.looks += 1
      if self.looks == 5: self.kept = json.loads((self.home / f".git/cloud/{os.getpid()}.jobs").read_text())
      return json.dumps({"workflow_runs": [] if self.looks == 3 else [{"id": 7, "display_title": self.name, "status": status, "repository": {"private": False}}]})
    if line.endswith("/runs/7"): return json.dumps({"id": 7, "status": status})
    if "/runs/7/jobs" in line: return json.dumps({"jobs": [{"id": 1, "name": "machine 0", "status": status, "conclusion": "success" if over else None, "started_at": "2026-01-01T00:00:00Z", "completed_at": "2026-01-01T00:00:30Z" if over else None}]})
    if "/jobs/1/logs" in line: return "".join(f"2026-01-01T00:00:01.0Z {row}\n" for n, word in enumerate(("hello", "red")) for row in (f"== BEGIN {n}", word, f"== END {n} {n * 3}")) if over else ""
    if "run view" in line: return ""
    raise AssertionError(f"the stand-in knows no {line}")

def faults(text):
  """What is wrong with this text of cloud.py."""
  found = []
  with tempfile.TemporaryDirectory() as own:
    tempfile.tempdir, home = own, pathlib.Path(own) / "home"
    git = lambda *words: subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@localhost", *words], cwd=home, check=True, capture_output=True)
    home.mkdir(); subprocess.run(["git", "init", "-q", "--bare", f"{own}/origin"], check=True)
    git("init", "-q", "-b", "main"); (home / "a").write_text("a"); git("add", "a"); git("commit", "-q", "-m", "a"); git("remote", "add", "origin", f"{own}/origin"); git("push", "-q", "origin", "main")
    cloud = types.ModuleType("cloud"); exec(compile(text, "cloud.py", "exec"), cloud.__dict__)
    there = GitHub(cloud.said, home); cloud.said, cloud.LOOK = there.said, -1
    cloud.time = types.SimpleNamespace(sleep=lambda _: None, monotonic=time.monotonic, time=time.time)
    with contextlib.redirect_stdout(io.StringIO()) as told, contextlib.redirect_stderr(io.StringIO()): code = cloud.plays("HEAD", home, home, ["echo hello", "echo red; exit 3"])
    if code != 3 or not all(word in told.getvalue() for word in ("exit 0", "exit 3", "\nhello", "\nred")): found.append(f"a run that one list lacked gave {code} after {there.looks} looks: {told.getvalue()[:200]}")
    if there.kept != [1, None, 7] and code == 3: found.append(f"a play keeps {there.kept}, so nobody can end its run")
    (home / ".git/cloud/99999999.jobs").write_text(json.dumps([2, None, 7]))
    count = cloud.going(home)
    if count or there.cancelled != ["7"]: found.append(f"after a play that was killed {count} machines count, and these runs are cancelled: {there.cancelled}")
    if (split := cloud.machines(["a", "b # alone", "c", "d", "e"])) != [[1], [0, 2, 3], [4]]: found.append(f"five commands, one of them alone, go to {split}")
    answers = iter([1] * 5 + [0])
    cloud.subprocess = types.SimpleNamespace(DEVNULL=None, run=lambda *_, **__: types.SimpleNamespace(returncode=next(answers), stdout="yes", stderr="gh: API rate limit exceeded"))
    try: got = there.real("gh", "api", "x")
    except cloud.Nothing as why: got = why
    if got != "yes": found.append(f"a play ends once our calls of the hour are used up: {got}")
  tempfile.tempdir = None
  return found

if __name__ == "__main__":
  for name in [name for name in os.environ if name.startswith(("GIT_", "FURB"))]: del os.environ[name]
  os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
  text, red = (HERE / "cloud.py").read_text(), 0
  for name, (old, new) in FAULTS.items():
    if text.count(old) != 1: sys.exit(f"FAULT the planted fault finds its line {text.count(old)} times: {name}")
    seen = faults(text.replace(old, new)); red += not seen
    print(f"planted: {name}: {'seen' if seen else 'NOT SEEN'}")
  for fault in (found := faults(text)): print("FAULT", fault)
  print(f"{len(FAULTS)} faults were planted, and the text of now has {len(found)}")
  sys.exit(bool(red or found))

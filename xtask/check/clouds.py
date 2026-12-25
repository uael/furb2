"""clouds.py: what cloud.py makes of the words of GitHub, played with a stand-in of its API and with the step of .github/workflows/prove.yml itself as the machine. A run that the list of runs lacks for one look still waits, and is no end.
What a command said comes as it ends, and a machine that broke is told. The run of a play that was killed is cancelled, since it would take a machine for nobody.

  uv run -q --no-project -p 3.14 python -B xtask/check/clouds.py"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.clouds]
# when = "change"
# reads = ["xtask/check/cloud.py", "xtask/check/public.py", ".github/workflows/prove.yml"]
# ///
import concurrent.futures, contextlib, io, json, os, pathlib, subprocess, sys, tempfile, textwrap, time, types
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).parent
STEP = textwrap.dedent((HERE.parents[1] / ".github/workflows/prove.yml").read_text().partition("- name: commands\n")[2].partition("run: |\n")[2])
WAITS = "until [ -e go ]; do sleep .05; done; echo red; exit 3"  # the second command ends once the first was told
FAULTS = {
  "a play ends once our calls of the hour are used up": ("time.sleep(60); continue", "pass"),
  "each command takes a machine": ("SIDE = 3", "SIDE = 1"),
  "a run that the list lacks has ended": ('or json.loads(api(f"runs/{run}", home))["status"]', 'or "completed"'),
  "the run of a killed play stays": ("for one in run: said(", "for one in []: said("),
  "what a command said waits for the others": ("if n in codes: continue", "if n in codes or len(there) < len(commands): continue"),
  "what a play said stays at origin": ("forgets(home, [name]); mine.unlink()", "mine.unlink()"),
  "the plays leave no machine to the suite": ("while (before := ahead(home, how[\"began\"], mac)) and", "while (before := 0) and"),
  "what compiles waits here for a busy machine": ("here <= TAKES and not re.search(RUST, command)", "here <= TAKES"),
  "a command that writes in its clone goes there": ("not all(re.fullmatch(STEP, step)", "not all(True"),
  "a command that names another place of this machine goes there": ("if re.search(HERE, bare) or", "if"),
  "another project goes there": ("or first(folder) != first(home)", ""),
  "a play that only compiles builds a furb first": ('"none" if compiles(commands) else key', "key"),
  "a play that runs a furb gets none": (" and not re.search(FURB, command)", ""),
  "a try goes there though no machine is free": ("many >= OURS[False] or here", "here"),
  "a machine whose commands ended counts yet": ("sum(any(n not in codes for n in group) for group in groups)", "len(groups)"),
  "one play takes all machines": ("return min(WIDE[mac], ", "return max(0, "),
  "a play waits for those that began after it": ('how.get("began", 0) < began', 'how.get("began", 0) != began'),
  "a machine that broke counts as well": ("codes.get(n, 69)", "codes.get(n, 0)"),
}

class GitHub:
  """Answers as the API does. The machine begins after a minute, when the list of runs lacks it for one look, and with `breaks` it ends before its second command."""
  def __init__(self, real, home, told, breaks): self.real, self.home, self.told, self.breaks, self.looks, self.asks, self.name, self.cancelled, self.kept, self.machine, self.early = real, home, told, breaks, 0, 0, "", [], None, None, False
  def said(self, *words, at=".", ok=False, **env):
    line = " ".join(map(str, words))
    if "ls-remote" in line and "refs/plays/" in line and not "refs/drafts/" in line:
      self.asks += 1; time.sleep(.02)
      if self.asks == 4:
        temp = self.home.parent / "temp"; temp.mkdir()
        self.machine = subprocess.Popen(["bash", "-e", "-c", STEP], cwd=self.home, env={**os.environ, "RUNNER_TEMP": str(temp), "NAME": self.name, "COMMANDS": json.dumps(self.group[:1] if self.breaks else self.group)}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
      self.early = self.early or "\nhello" in self.told.getvalue() and self.machine.poll() is None
      if self.early or self.asks > 60: (self.home / "go").touch()
    if words[0] != "gh": return self.real(*words, at=at, ok=ok, **env)
    status = "queued" if not self.machine else "in_progress" if self.machine.poll() is None else "completed"
    if "workflow run" in line:
      given = dict(word.split("=", 1) for word in words if "=" in str(word)); self.name, self.group, self.began = given["name"], json.loads(given["commands"])[0], self.clock[0]; return ""
    if "run cancel" in line: self.cancelled.append(str(words[3])); return ""
    if "caches?" in line: return '{"total_count": 1}'
    if "prove.yml/runs" in line:
      self.looks += 1
      if self.looks == 3: self.kept = json.loads((self.home / f".git/cloud/{os.getpid()}.jobs").read_text())
      return json.dumps({"workflow_runs": [] if self.looks == 3 else [{"id": 7, "display_title": self.name, "status": status, "repository": {"private": False}}]})
    if line.endswith("/runs/7"): return json.dumps({"id": 7, "status": status})
    if "run view" in line: return "machine 0\tcommands\t2026-01-01T00:00:01.0Z ##[error]the disk is full\nmachine 0\tend\t2026-01-01T00:00:01.0Z cleans up"
    raise AssertionError(f"the stand-in knows no {line}")

def played(text, breaks):
  """A play by this text of cloud.py: its exit code, what it told, the stand-in, the module, and what is left at origin."""
  own = pathlib.Path(tempfile.mkdtemp()); home, tempfile.tempdir = own / "home", str(own)
  git = lambda *words: subprocess.run(["git", *words], cwd=home, check=True, capture_output=True, text=True).stdout
  home.mkdir(); subprocess.run(["git", "init", "-q", "--bare", f"{own}/origin"], check=True)
  git("init", "-q", "-b", "main"); git("config", "user.name", "a"); git("config", "user.email", "a@localhost")
  (home / "a").write_text("a"); git("add", "a"); git("commit", "-q", "-m", "a"); git("remote", "add", "origin", f"{own}/origin"); git("push", "-q", "origin", "main")
  (home / "a").write_text("b"); git("commit", "-q", "-am", "a draft")
  cloud, clock = types.ModuleType("cloud"), [0]; exec(compile(text, "cloud.py", "exec"), cloud.__dict__)
  first = home / f".git/cloud/{os.getppid()}.jobs"; first.parent.mkdir(); first.write_text(json.dumps([cloud.OURS[False], "first", {"began": 0, "mac": False}, 6]))  # a play that lives and has all machines of ours for a minute
  def sleep(seconds):
    clock[0] += seconds
    if clock[0] >= 60: first.unlink(missing_ok=True)
  cloud.time = types.SimpleNamespace(sleep=sleep, monotonic=lambda: clock[0], time=time.time)
  with contextlib.redirect_stdout(io.StringIO()) as told, contextlib.redirect_stderr(io.StringIO()):
    there = GitHub(cloud.said, home, told, breaks); there.clock = clock; cloud.said, cloud.LOOK, cloud.NEXT = there.said, -1, 30
    code = cloud.plays("HEAD", home, home, ["echo hello", WAITS])
  if there.machine: (home / "go").touch(); there.machine.wait(30)
  return code, told.getvalue(), there, cloud, git("ls-remote", "origin")

def faults(text):
  """What is wrong with this text of cloud.py."""
  found, before = [], tempfile.tempdir
  with tempfile.TemporaryDirectory() as own:
    tempfile.tempdir = own
    code, told, there, cloud, left = played(text, False)
    if code != 3 or not all(word in told for word in ("exit 0", "exit 3", "\nhello", "\nred")): found.append(f"a run that one list lacked gave {code} after {there.looks} looks: {told[:200]}")
    if code == 3 and not there.early: found.append("what the first command said came after the second one ended")
    if code == 3 and [there.kept[at] for at in (0, 1, -1)] != [1, there.name, 7]: found.append(f"a play keeps {there.kept}, so nobody can end its run")
    if there.began < 60: found.append(f"a play begins after {there.began} s beside one that has all machines of ours")
    (there.home / f".git/cloud/{os.getppid()}.jobs").write_text(json.dumps([3, "later", {"began": 5, "mac": False}]))
    if (ahead := [cloud.ahead(there.home, 9, False), cloud.ahead(there.home, 9, True), cloud.ahead(there.home, 2, False)]) != [3, 0, 0]: found.append(f"before a later play, one of the other system and one that began first stand {ahead} machines")
    (there.home / f".git/cloud/{os.getppid()}.jobs").unlink()
    if there.cancelled: found.append(f"a run whose commands all ended is cancelled: {there.cancelled}")
    if "refs/plays/" in left or "refs/drafts/" in left: found.append(f"a play left at origin: {left}")
    (there.home / ".git/cloud/99999999.jobs").write_text(json.dumps([2, "prove-dead", 7]))
    count = cloud.going(there.home)
    if count or there.cancelled != ["7"]: found.append(f"after a play that was killed {count} machines count, and these runs are cancelled: {there.cancelled}")
    six = [[0, 1], [2], [3], [4], [5], [6]]; counts = [cloud.holds(six, codes, mac) for codes, mac in (({0}, False), ({0, 1, 2, 3, 4, 5}, False), ({0}, True), (range(7), False))]
    if counts != [4, 1, 2, 0]: found.append(f"a play of six machines counts as {counts}")
    if f"&& {cloud.WIDE[True]} || {cloud.WIDE[False]} }}}}" not in (HERE.parents[1] / ".github/workflows/prove.yml").read_text(): found.append(f"prove.yml gives a play other machines than {cloud.WIDE}")
    if (given := [cloud.compiles(commands) for commands in (["cargo test -p furb 2>&1 | tail"], ["cargo clippy -p a", "cargo xtask check b"], ["cargo test -p a; python3 b.py"])]) != [True, False, False]: found.append(f"of three plays these get no furb: {given}")
    if '"none" if compiles(commands) else key(at, tree, mac)' not in text: found.append("a play that only compiles waits for a build of furb")
    if (split := cloud.machines(["a", "b # alone", "c", "d", "e"])) != [[1], [0, 2, 3], [4]]: found.append(f"five commands, one of them alone, go to {split}")
    cloud.subprocess, went = types.SimpleNamespace(run=lambda *_, **__: types.SimpleNamespace(returncode=0)), []
    for command, wait, many in (("cargo xtask try kits/a -- cargo xtask check a", 0, 0), ("cargo xtask try kits/a -- cargo xtask check a", 90, 0), ("cargo xtask try --over a -- 'cargo test -p a'", 0, 0), ("cargo xtask try --over a -- 'cargo test -p a'", 90, 14), ("cargo xtask check a", 90, 0)):
      cloud.waits, cloud.going, cloud.ahead = lambda _: wait, lambda _: 0, lambda *_: many
      with contextlib.redirect_stdout(io.StringIO()): went.append(cloud.elsewhere(command, there.home) != 69)
    if went != [False, True, True, False, False]: found.append(f"of five commands these go there by themselves: {went}")
    many, wait, sent, cloud.subprocess = 0, 0, [], subprocess; cloud.plays = lambda at, tree, home, commands, raw=False: sent.append((at, tree, *commands)) or 0
    clone, other = there.home.parent / "clone", there.home.parent / "other"
    for words in (["clone", "-q", there.home, clone], ["init", "-q", other], ["-C", other, "commit", "-q", "--allow-empty", "-m", "a"]): subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@localhost", *words], check=True)
    trial = there.home / ".agents/skills/testing/trial.py"; trial.parent.mkdir(parents=True); trial.write_text("def stands(tree): return 'draft'\n"); sys.modules.pop("trial", None)
    proves = f'cd "{clone}" && export CARGO_BUILD_WARNINGS=warn CARGO_TARGET_DIR=$TMPDIR/target; nice cargo test -q -p a 2>&1 | grep -E \'^/|a\' | tail -9'
    cloud.said = there.real
    for command in (proves, f"cd {clone} && cargo test -p a > $TMPDIR/out", f"cd {clone} && cargo clippy --fix -p a", f"cd {clone} && rm -rf a; cargo test -p a", f"cd {clone} && cargo test -p a; cat ~/a", f"cd {there.home} && cargo test -p a", f"cd {other} && cargo test -p a"):
      with contextlib.redirect_stdout(io.StringIO()), contextlib.suppress(cloud.Nothing): cloud.elsewhere(command, there.home)
    if sent != [("draft", clone.resolve(), "export CARGO_BUILD_WARNINGS=warn CARGO_TARGET_DIR=target; nice cargo test -q -p a 2>&1 | grep -E '^/|a' | tail -9")]: found.append(f"of seven commands in a folder the one that only proves something in a clone goes there, and these went: {sent}")
    answers = iter([1] * 5 + [0])
    cloud.subprocess = types.SimpleNamespace(DEVNULL=None, run=lambda *_, **__: types.SimpleNamespace(returncode=next(answers), stdout="yes", stderr="gh: API rate limit exceeded"))
    try: got = there.real("gh", "api", "x")
    except cloud.Nothing as why: got = why
    if got != "yes": found.append(f"a play ends once our calls of the hour are used up: {got}")
    tempfile.tempdir = own
    code, told, *_ = played(text, True)
    if code != 69 or "the disk is full" not in told or "cleans up" in told or "\nhello" not in told: found.append(f"a machine that broke gave {code}: {told[-300:]}")
  tempfile.tempdir = before
  return found

if __name__ == "__main__":
  for name in [name for name in os.environ if name.startswith(("GIT_", "FURB"))]: del os.environ[name]
  os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
  text, red = (HERE / "cloud.py").read_text(), 0
  for name, (old, _) in FAULTS.items():
    if text.count(old) != 1: sys.exit(f"FAULT the planted fault finds its line {text.count(old)} times: {name}")
  with concurrent.futures.ProcessPoolExecutor() as pool: found, *wrong = pool.map(faults, [text, *(text.replace(old, new) for old, new in FAULTS.values())])
  for name, seen in zip(FAULTS, wrong): red += not seen; print(f"planted: {name}: {f'seen, {seen[0][:160]!r}' if seen else 'NOT SEEN'}")
  for fault in found: print("FAULT", fault)
  print(f"{len(FAULTS)} faults were planted, and the text of now has {len(found)}")
  sys.exit(bool(red or found))

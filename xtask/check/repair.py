"""repair: a fault of furb that a session meets becomes a case that fails, then a change that passes, then runs in that session, with nobody there.

  python3 xtask/check/repair.py FOLDER            watch the session of a folder, and repair each new fault of furb that it meets
  python3 xtask/check/repair.py FOLDER --met      only tell the faults that its log holds
  python3 xtask/check/repair.py FOLDER --once     repair the first fault that comes, and end
  python3 xtask/check/repair.py --control         give the judge nine bad repairs and two good ones

The session of FOLDER runs on this checkout. An agent of its own repairs the fault, in a copy of the repository. It writes
xtask/check/cases/<name>.py and changes the Python or the Rust of furb. Then this program judges, in a second copy that begins as the commit from before the
repair: it takes from the agent the case and the changed texts, and each check stays as that commit holds it. So no repair can touch its judge.
The case must break on the old text by a law of its own, and hold on the new one, and the short checks must hold. What was judged is what
`cargo xtask land` brings into main, and what the session takes: a text with /reload, and Rust with the build of that landing. A refusal goes back to the agent, three times at most, and then to the people of the session."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.repair]
# when = "after"
# builds = true
# reads = ["xtask/check"]
# args = ["--control"]
# split = 10
# on = "cargo"
# ///
import atexit, argparse, fcntl, hashlib, json, os, pathlib, re, shutil, socket, sqlite3, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

from kills import FURB, ROOT, TMP, goes, share
from parts import cloned
RUST = ".rs", "Cargo.toml"  # the ends of what needs a build
TEXTS = "crates/", "kits/"
BUILD = "nice", "-n", "10", "cargo", "build", "-q", "-j", "4", "-p", "furb"
CHECKS = "walks", "commands", "shows", "replies", "size", "names"
TRIES = 3
STEPS = None  # the file in the session that holds each step, for the view of kits/improve
TASK = '''A session of furb met this fault, inside furb and not in the program of its agent:

{fault}

The program that met it, or its end:
{program}

This folder is a copy of the repository of furb for you alone. AGENTS.md says what stands where. Another copy of furb runs you.
1. Find the cause. When the fault is right, such as a clear refusal of a wrong use, change nothing and answer with "no fault: " and why.
2. Write xtask/check/cases/{name}.py: one function `{name}(s)` that plays the fault on the real program, as the cases in xtask/check/breaks.py do. Its first line
   says in one sentence what went wrong for a person or an agent. law() must break in it on the text of now, by what the session does and never by a
   text of the code. `law`, `json`, `time` and `os` are bound in it. Run it with: FURB={furb} FURB_ROOT=$PWD python3 -B xtask/check/breaks.py {name}
3. Repair the cause for its whole class, with the least code, in crates/furb-agent/text/, crates/furb-window/widgets/, crates/furb-agent/interpreter/kernel.py, kits/ or crates/. The checks and all other
   files are those of your judge: a change of them is refused. Only a change in crates/ needs a build: cp -Rc {root}/target target once, then
   cargo build -q -j 4 -p furb, and FURB=$PWD/target/debug/furb in the line above.
4. Leave the change in this folder with no commit, and answer with one line for its commit, such as "fix: ...", that says what changes for a person.'''

def tell(kind, words):
  """One step of a repair, for who reads this output and for who looks from the window. Its kinds: watches, fault, try, refuses, holds, note, landing, and at the end repaired or left."""
  print(f"{time.strftime('%H:%M')} {kind}: {words}", flush=True)
  if STEPS: STEPS.write(json.dumps([time.time(), kind, words[:8000]]) + "\n"); STEPS.flush()

def opened(session):
  """The file of these steps. One loop holds it at a time, since two would repair each fault twice."""
  (session / ".repair").mkdir(exist_ok=True)
  file = open(session / ".repair/steps", "a")
  for _ in range(20):  # a look from the window holds it for a moment too
    try: fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB); return file
    except BlockingIOError: time.sleep(0.1)
  sys.exit("furb repairs itself in this session already")

def ran(*words, cwd=ROOT, **more):
  got = subprocess.run([*map(str, words)], cwd=cwd, capture_output=True, text=True, **more)
  return got.returncode, (got.stdout + got.stderr).strip()

def git(*words, cwd=ROOT, **more):
  code, out = ran("git", *words, cwd=cwd, **more)
  if code: raise RuntimeError(f"git {' '.join(map(str, words))}: {out}")
  return out

def shared():
  """The git folder that all worktrees of this repository share."""
  return pathlib.Path(git("rev-parse", "--path-format=absolute", "--git-common-dir"))

def own(folder):
  """The git folder of a copy. It stands in TMP, since each check finds that folder from the place of its git folder."""
  return TMP / f"{folder.name}.git"

def kept_build():
  """The program that this run uses to its end: the newest that landed, since what is judged begins as a commit, and the build of a tree in which others write is older than their files within minutes. A landing takes the folder of the build before away, and this one runs for minutes or for days, so it has a copy."""
  ready = ROOT / "target/ready/furb"
  build = pathlib.Path(ready if "FURB" not in os.environ and ready.exists() else FURB).resolve().parent
  if not (build / "crates/furb-agent/text/engine.py").exists(): return FURB  # a build of this tree, which no landing takes away
  own = ROOT / f"target/repair-{os.getpid()}"
  goes(own); atexit.register(shutil.rmtree, own, ignore_errors=True)
  cloned(build, own)
  return str(own / "furb")

def copied(prefix, *at):
  """A folder that holds a commit, as a repository of its own that reads the objects of this one. Two worktrees share one list, and git fails when it
  reads an entry there that another run takes away. One that a kill leaves goes an hour later with aired() of xtask/check/kills.py, and its git folder at the next start here: one held 24 GB."""
  place = pathlib.Path("/tmp").resolve()
  for old in TMP.glob("furb-*-*.git"):
    if not (place / old.stem).exists(): shutil.rmtree(old, ignore_errors=True)
  folder = pathlib.Path(tempfile.mkdtemp(prefix=prefix, dir=place))
  git("clone", "-q", "--shared", "--no-checkout", "--separate-git-dir", own(folder), ROOT, folder); git("checkout", "-q", *at, cwd=folder)
  with open(own(folder) / "info/exclude", "a") as out: out.write(".of\n")
  goes(folder)
  return folder

def dropped(folder):
  for one in own(folder), folder: shutil.rmtree(one, ignore_errors=True)

def here():
  """The words with which git writes the objects of a copy into this repository, where a commit is made of them."""
  return {"env": {**os.environ, "GIT_OBJECT_DIRECTORY": str(shared() / "objects")}}

TOLD = re.compile(r"\A(A task raised that nobody awaits:\n|Your program caught this\.[^\n]*\n)?Traceback \(most recent call last\):\n")  # as _fault() of the engine and the kernel tell a fault. An output of a command that holds one begins otherwise

def file_of(name):
  """Where the text stands that a traceback calls by this name, or nothing when it is none of furb."""
  known = {"furb": "crates/furb-agent/text/engine.py", "kernel": "crates/furb-agent/interpreter/kernel.py", "window": "crates/furb-window/widgets"}
  return known.get(name) or (f"kits/{name}" if re.fullmatch(r"\w+", name) and (ROOT / "kits" / name).is_dir() else "")

def told_in(text):
  """The place of a fault and its name, from the last traceback of a text."""
  last = text.rpartition("Traceback (most recent call last):")[2]
  frames = re.findall(r'(?m)^\s*File "([^"]+)", line \d+(?:, in (\S+))?', last)
  name = next((m[1] for line in last.splitlines()[1:] if (m := re.match(r"([\w.]+)(:|$)", line))), "")  # the first line with no indent: what follows it is the text of the fault
  return (*frames[-1], name) if frames and file_of(frames[-1][0]) and not re.search("Refused|Cancelled", name) else None

def met(log, since=0):
  """Each fault that rose inside the text of furb for one agent, or in its daemon, as (row of its log, its key, its text, the program). One whose file changed since is left out: that text runs no more."""
  if log.name == "daemon.log":
    said = log.read_text(errors="replace") if log.exists() else ""
    for m in re.finditer(r"panicked at (crates/\S+?):\d+:\d+:\n(.*)", said):
      if m.end() > since: yield m.end(), (m[1], pathlib.Path(m[1]).stem, m[2][:200]), said[m.start():m.end() + 3000], "The daemon ended by it, so no program is known."
    return
  db = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10)
  try: yield from risen(db, since)
  finally: db.close()

def end_of(log):
  """How far a log goes now, so a look reads only what came since."""
  if log.name == "daemon.log": return log.stat().st_size if log.exists() else 0
  db = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10)
  try: return db.execute("select max(row) from entry").fetchone()[0] or 0
  finally: db.close()

def risen(db, since, changed=lambda path: int(git("log", "-1", "--format=%ct", "--", path) or 0), now=time.time):
  """The faults of the last two hours, since an older one was met by a text that few still run. A log holds up to 400 MB, so the search for the words comes before anything is parsed."""
  for row, at, said, undone in db.execute("select row, at, said, undone from entry where row > ? and at > ? and (undone is not null or kind = 'reply' and instr(said, 'Traceback (most recent call last)')) order by row", (since, now() - 7200)):
    turns = json.loads(said)[4] if json.loads(said)[0] == "reply" else []
    for text in [*(turn for _, turn in turns if TOLD.match(str(turn))), *([undone] if undone else [])]:
      if (key := told_in(str(text))) and changed(file_of(key[0])) < at: yield row, key, str(text)[-4000:], "\n".join(str(turn) for name, turn in turns if name.startswith("reply"))[-4000:]

def broken(names, **where):
  """Each short check that breaks, with what it says."""
  where["env"] = {**where["env"], "FURB_ALONE": "1"}  # nobody waits for this play, so a busy machine stops no check that ends
  code, out = ran("cargo", "xtask", "check", *names, **where)
  found = {name: f"{name}: {said}" for name, said in re.findall(r"(?ms)^([\w-]+): (?=fails)(.*?)(?=^[\w-]+: |\Z)", out)}
  return found or ({"": out} if code else {})

def worse(now, before):
  """Whether a check says more than it did before: a fault that is new, or a sum that went further past its bound. Other numbers may change, such as a time or a line."""
  def faults(text):
    rows = text.splitlines()[1:]
    return {re.sub(r"[\d.,]+", "", row): int(sum_[1].replace(",", "")) if (sum_ := re.search(r"([\d,]+) of [\d,]", row)) else 0 for row in [row for row in rows if "FAULT" in row] or rows}
  old = faults(before)
  return any(fault not in old or many > old[fault] for fault, many in faults(now).items())

def judged(tree, base, name, checks=CHECKS):
  """Why a repair is refused, or its commit."""
  git("add", "-A", cwd=tree)
  paths = git("diff", "--cached", "--name-only", "--no-renames", base, cwd=tree).splitlines()
  case = f"xtask/check/cases/{name}.py"
  if case not in paths: return f"{case} is missing", None
  texts = [path for path in paths if path != case]
  if wrong := [path for path in texts if not path.startswith(TEXTS) or path.endswith("/check.py")]: return f"these files belong to the judge, so put them back: {wrong}", None
  if not texts: return "no text of furb changed", None
  court = copied("furb-court-", "--detach", base)
  env = {**os.environ, "FURB": FURB, "FURB_ROOT": str(court), "CARGO_TARGET_DIR": str(ROOT / "target")}
  def play(): return ran(sys.executable, "-B", "xtask/check/breaks.py", name, cwd=court, env=env)
  try:
    (court / case).parent.mkdir(exist_ok=True); shutil.copy(tree / case, court / case)
    code, out = play()
    if not code: return "the case holds on the old text too, so it shows no fault", None
    if "\n  Broken: " not in out: return f"on the old text the case must break by a law of its own, and not by another fault:\n{out[-2500:]}", None
    for path in texts:
      if (tree / path).exists(): (court / path).parent.mkdir(parents=True, exist_ok=True); shutil.copy(tree / path, court / path)
      else: (court / path).unlink()
    was = {**env}
    if any(path.endswith(RUST) for path in texts):
      cloned(ROOT / "target", court / "target")
      env.update(CARGO_TARGET_DIR=str(court / "target"), FURB=str(court / "target/debug/furb"))
      code, out = ran(*BUILD, cwd=court, env=env)
      if code: return f"it does not build:\n{out[-3500:]}", None
    code, out = play()
    if code: return f"the case still breaks:\n{out[-2500:]}", None
    if now := broken(checks, cwd=court, env=env):  # main moves with no check, so one can break there for a reason that is no repair's
      git("stash", "-q", "--include-untracked", cwd=court)
      before = broken([name for name in now if name] or checks, cwd=court, env=was)
      git("stash", "pop", "-q", cwd=court)
      if held := {name: said for name, said in now.items() if not name or worse(said, before.get(name, ""))}: return f"what held breaks, {' '.join(held)}:\n" + "\n".join(said[-3500 // len(held):] for said in held.values()), None
      tell("note", f"no fault of the repair, since the commit before it has them too: {' '.join(now)}")
    git("add", "--", *paths, cwd=court, **here())
    return "", git("write-tree", cwd=court, **here())
  finally: dropped(court)

def repaired(folder, key, fault, program):
  """Repair one fault, and give whether its agent can go on with it, and what the session reads."""
  first = re.sub(r"\W+", "_", key[1].split(".")[-1]).strip("_").lower()[:12] or key[0]  # a longer name makes the path of a socket too long
  taken = {path.stem for path in (ROOT / "xtask/check/cases").glob("*.py")} | {*git("for-each-ref", "--format=%(refname:lstrip=2)", "refs/repairs").split()}
  name = next(one for one in (first, *(f"{first}_{n}" for n in range(2, 99))) if one not in taken)
  base = git("rev-parse", "HEAD")
  git("update-ref", f"refs/repairs/{name}", base)  # the name is taken from here on. It is no branch: all work stands on main
  tree = copied("furb-repair-", "--detach", base)
  said, why, kept = TASK.format(fault=fault, program=program, name=name, furb=FURB, root=ROOT), "", None
  try:
    for n in range(TRIES):
      code, title = ran(FURB, "ask", cwd=tree, input=said, env={**os.environ, "FURB_ROOT": str(ROOT)})
      tell("try", title)
      if code: why = title; break
      if title.lower().startswith("no fault"): return False, title
      why, kept = judged(tree, base, name)
      tell("refuses", why) if why else tell("holds", title)
      if kept: break
      said = f"The judge refuses it: {why}\n\nRepair that, and answer with the line for the commit again."
    if not kept: git("commit", "-q", "--allow-empty", "-m", f"wip: {why[:60]}", cwd=tree); git("fetch", "-q", tree, f"+HEAD:refs/repairs/{name}")
    if not kept: return False, f"A fault of furb has no repair yet, after {n + 1} tries. {why[:600]}\n`git log -p -1 refs/repairs/{name}` shows it. The fault:\n{fault[-600:]}"
    title = title.strip().splitlines()[0][:200]
    commit = git("commit-tree", kept, "-p", base, "-m", f"{title}\n\nfurb repaired itself after a fault of a session: {key[-1]} in {key[0]}.")
    git("update-ref", f"refs/repairs/{name}", commit)
    with tempfile.TemporaryDirectory() as over:  # the one door into main: it refuses what meets an open edit, builds, tries it and gives sessions the new build
      index = {"env": {**os.environ, "GIT_INDEX_FILE": f"{over}.index"}}
      git("read-tree", commit, **index); git("checkout-index", f"--prefix={over}/", "--", *git("diff", "--name-only", "--no-renames", base, commit).splitlines(), **index); os.unlink(f"{over}.index")
      code, out = ran("cargo", "xtask", "land", git("log", "-1", "--format=%B", commit), "--over", over, cwd=ROOT)
    tell("landing", out.strip()[-300:])
    kept = kept if title in git("log", "--format=%s", f"{base}..main").splitlines() else None  # it also ends with a fault when main has it and only the trial of the build failed
    if not kept: return False, f"furb repaired itself, and main does not take it: {title}. `git log -p -1 refs/repairs/{name}` shows it. {out.strip()[-600:]}"
    if code: return False, f"furb repaired itself and main has it: {title}. But no session has it yet, since the landing ended with a fault after main had moved. {out.strip()[-600:]}"
    code, out = ran(FURB, "say", "/reload", cwd=folder)
    return not code, f"furb met a fault and repaired it: {title}. {out if not code else f'/reload failed: {out}'}"
  finally:
    stop(tree)
    dropped(tree)
    if kept: git("update-ref", "-d", f"refs/repairs/{name}")

def place(folder):
  """Where the session of a folder stands."""
  home = pathlib.Path(os.environ.get("FURB_HOME") or pathlib.Path.home() / ".furb")
  return home / "sessions" / hashlib.sha256(os.fsencode(folder)).hexdigest()[:12]

def tell_people(session, said):
  """Say what only a person can act on. Its agent would take it for a task, and repair furb beside its own work."""
  link = socket.socket(socket.AF_UNIX)
  link.connect(str(session / "socket"))
  link.sendall((json.dumps({"key": f"repair{time.time()}", "to": "", "for": "@people", "say": said}) + "\n").encode())
  link.recv(1 << 16); link.close()

def stop(folder):
  """End the daemon of a session, and wait for its end."""
  code, out = ran("pgrep", "-f", f"furb serve {re.escape(str(folder.resolve()))}$")
  for pid in out.split() if not code else []: os.kill(int(pid), 15)
  end = time.monotonic() + 20
  while not ran("pgrep", "-f", f"furb serve {re.escape(str(folder.resolve()))}$")[0] and time.monotonic() < end and not code: time.sleep(0.1)

def control():
  """A judge that takes a bad repair is none: each one here must be refused for its own reason, and the good one taken. The fault is planted.
  They play side by side, each in a copy of its own, since one after the other took 27 minutes. One plays every check
  that a judge asks, and the others the shortest: what each check sees is shown by its own control."""
  sums = [f"size: fails ({n} s)\n  heaviest: {n}\n  FAULT Rust that ships: {n} of 12000 lines" for n in (12005, 12006)]
  if worse(sums[0], sums[1]) or not worse(sums[1], sums[0]) or not worse(sums[0] + "\n  FAULT more", sums[0]) or not worse(sums[0], ""): sys.exit("what a repair adds is not told from what was red before it")
  good, bad = "return self if self.before is None else self.before", "return self.before if self.before.before is None else self.before.before"
  case = (ROOT / "xtask/check/cases/undo.py").read_text()
  tree = copied("furb-repair-", "--detach", git("rev-parse", "HEAD"))
  def put(tree, files):
    for path, text in files.items(): (tree / path).parent.mkdir(exist_ok=True); (tree / path).write_text(text)
  def plays(name, files, says):  # without the walks, which are a check of their own: they took a minute of the four that a machine at GitHub gives
    mine, began = copied("furb-repair-", "--detach", base), time.monotonic()
    try: put(mine, files); why, kept = judged(mine, base, "undo", CHECKS[1:] if name == "a good repair" else ["names"])
    finally: dropped(mine)
    seen = says in why and bool(kept) == (not says)
    print(f"{name}: {'taken' if kept else 'refused'} ({time.monotonic() - began:.0f} s){'' if seen else f', NOT AS IT MUST: {why[:600]}'}", flush=True)
    return seen
  try:
    engine = (tree / "crates/furb-agent/text/engine.py").read_text()
    if engine.count(good) != 1: sys.exit("the place of the planted fault is gone")
    (tree / "xtask/check/cases/undo.py").unlink(missing_ok=True)
    put(tree, {"crates/furb-agent/text/engine.py": engine.replace(good, bad)}); git("add", "-A", cwd=tree, **here())
    base = git("commit-tree", git("write-tree", cwd=tree, **here()), "-p", "HEAD", "-m", "plant")
    rust = "crates/furb-session/src/work.rs"
    work, old, new = (tree / rust).read_text(), "a part of it still runs after its end", "a part of it goes on"
    if work.count(old) != 1: sys.exit("the place of a planted fault is gone")
    left = f'def undo(s):\n  "The end of a command says too little."\n  got = s.answer(s.ask("a", "answer(str(await bash(\'sleep 5 & echo x\')) + str(inbox))"))\n  law({new!r} in got, got)\n'
    repairs = (  # the longest first, so each share has one of them
      ("a good repair", {"xtask/check/cases/undo.py": case, "crates/furb-agent/text/engine.py": engine}, ""),
      ("a good repair in Rust", {"xtask/check/cases/undo.py": left, rust: work.replace(old, new)}, ""),
      ("a repair that breaks a law", {"xtask/check/cases/undo.py": case, "crates/furb-agent/text/engine.py": engine + "\ndef more(): return nothing_binds_it\n"}, "names: fails"),
      ("Rust that does not build", {"xtask/check/cases/undo.py": left, rust: work + "\nfn"}, "it does not build"),
      ("it changes its judge", {"xtask/check/breaks.py": "", "xtask/check/cases/undo.py": case, "crates/furb-agent/text/engine.py": engine}, "belong to the judge"),
      ("it changes the check of a kit", {"kits/memory/check.py": "", "xtask/check/cases/undo.py": case, "crates/furb-agent/text/engine.py": engine}, "belong to the judge"),
      ("no case", {"crates/furb-agent/text/engine.py": engine}, "is missing"),
      ("a case that sees nothing", {"xtask/check/cases/undo.py": 'def undo(s):\n  "Nothing."\n', "crates/furb-agent/text/engine.py": engine}, "holds on the old text too"),
      ("a case that fails by itself", {"xtask/check/cases/undo.py": 'def undo(s):\n  "A raise."\n  nothing()\n', "crates/furb-agent/text/engine.py": engine}, "by a law of its own"),
      ("no repair", {"xtask/check/cases/undo.py": case}, "no text of furb"),
      ("a repair of nothing", {"xtask/check/cases/undo.py": case, "crates/furb-agent/text/engine.py": engine.replace(good, bad) + "\n# more\n"}, "the case still breaks"))
    subprocess.run(["cargo", "clippy", "--version"], cwd=ROOT, stdout=subprocess.DEVNULL)  # installs the toolchain once: on a new machine the repairs side by side each did, and broke the download of the others
    with ThreadPoolExecutor(6) as pool:
      runs = {pool.submit(plays, *one): one for one in share(repairs)}
      if not all(run.result() for run, (*_, says) in runs.items() if not says): pool.shutdown(wait=False, cancel_futures=True); sys.exit("a judge that takes nothing refuses each bad repair too, so the rest would prove nothing")
      wrong = sum(not run.result() for run in runs)
  finally: dropped(tree)
  print(f"FAULT {wrong} of {len(runs)} repairs are judged wrong" if wrong else f"the control is seen: {len(runs)} repairs judged, and each bad one is refused for its own reason"); return bool(wrong)

def main():
  global FURB, STEPS
  if sys.argv[1:] == ["--control"]: FURB = kept_build(); sys.exit(control())
  words = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  words.add_argument("folder"); words.add_argument("--met", action="store_true"); words.add_argument("--once", action="store_true")
  words = words.parse_args()
  folder = pathlib.Path(words.folder).resolve(); session = place(folder)
  if not (session / "main/log").exists(): sys.exit(f"no session stands for {folder}")
  if not words.met: STEPS = opened(session); FURB = kept_build()
  seen, known = {}, set()
  if not words.met: tell("watches", f"the session of {folder}")
  while True:
    ends = {log: end_of(log) for log in [*sorted(session.glob("*/log")), session / "daemon.log"]}
    found = [(log, *one) for log, end in ends.items() if end != seen.get(log, 0) for one in met(log, seen.get(log, 0))]
    seen = ends
    for log, row, key, fault, program in found:
      if key in known: continue
      known.add(key)
      name, where = f"{key[-1]} in {key[1] or 'the top'} of {key[0]}", f"{log.parent.name}, row {row}"
      if words.met: print(f"{where}: {name}", flush=True); continue
      tell("fault", f"{name}\n{where}\n{fault}")
      good, said = repaired(folder, key, fault, program)
      tell("repaired" if good else "left", said)
      if good: ran(FURB, "say", said, cwd=folder)
      else: tell_people(session, said)
      if words.once: return
    if words.met: return
    time.sleep(5)

if __name__ == "__main__": main()

"""Brings what is committed into the furb of this person, as a stranger gets it.

uv run -q --no-project -p 3.14 --with pyte python -B release/ready.py [--open]
HEAD draws the last sessions of this person by check/lives.py, is built and packed in target/ready, plays FIRST as it was packed, and comes by install.sh. With --open that is one still copy of the tree:
once git holds engine, kernel and bound, that word goes out with `lies` and `lost`.
Each kit in $FURB_HOME/kits whose origin is a folder of this machine comes from its HEAD, once its check.py holds, and one that furb ships by now goes. What is red says why and reaches nobody."""
import concurrent.futures, fcntl, os, pathlib, platform, re, shutil, subprocess, sys, tarfile, tomllib

OPEN = "--open" in sys.argv
TREE = pathlib.Path(__file__).resolve().parents[1]
READY, AT = TREE / "target/ready", TREE / "target/ready/tree"
KITS = pathlib.Path(os.environ.get("FURB_HOME") or "~/.furb/home").expanduser() / "kits"
SHIPS = "crates", "kits", "Cargo.*", ".cargo", "rust-toolchain.toml", "LICENSE*", "README.md"
TARGET = platform.machine().replace("arm64", "aarch64") + {"Darwin": "-apple-darwin", "Linux": "-unknown-linux-musl"}[platform.system()]
# For one passage, from 26 December 2026: what left furb for a kit of its own, as a file that the furb before has and HEAD lacks, and the folder of that kit beside this tree. Without it his agents would have no model.
LEFT = {"kits/providers/claude.py": "furb-subscription"}
# Without these he stands before a closed door.
FIRST = "work-day.thin", "work-day.window", "comes-back.place", "comes-back.build", "never-lost.newest", "hands-on.writes", "makes-it-his.tried"
OVER = """daemon real 1 | Who works in the furb of before goes on in this one, and a home of another form stays as it is and says what to do
$ old="env -u FURB_ROOT OLD"; $old begin one; $old run one 'kept = 41; b = bash("sleep 6; echo it ended")'; furb restart; said=$(furb run one 'print("it kept", kept + 1)' 2>&1; furb ask one "What is it?" 2>&1; furb run one 'print(await b)' 2>&1; furb log one 2>&1); case "$said" in *"it kept 42"*"heard: What is it?"*"it ended"*) echo "it went on";; *"Nothing was changed. To begin anew with your settings, move"*) $old run one 'print("it kept", kept + 1)' | grep -q "it kept 42" && echo "it is as it was";; *) echo "neither: $said";; esac
see it
gone neither"""

# In a program of its own, since what plays goes behind the door of check/door.py, from where nothing reaches his furb. Twice: a full machine is slow
PLAYS = """import concurrent.futures, play, sys
those = [one for one in play.stories() if one.name in sys.argv[2:]] + [play.Story("goes-over", sys.argv[1])] * bool(sys.argv[1])
with concurrent.futures.ThreadPoolExecutor(5) as pool: whys = [*pool.map(lambda one: play.play(one) and play.play(one), those)]
sys.exit("\\n".join("\\n".join([f"RED {one.name}", *why]) for one, why in zip(those, whys) if why) or 0)"""

def git(at, *words, fails=False, **env):
  got = subprocess.run(["git", "-C", at, *words], capture_output=True, text=True, env=os.environ | env)
  if got.returncode and not fails: sys.exit(f"git {' '.join(map(str, words))} in {at}: {got.stderr.strip()}")
  return None if got.returncode else got.stdout.strip()

def takes(source, at, what="HEAD"):
  """A clone at what is committed there. What did not change keeps its time, so cargo builds only the rest."""
  if not at.exists(): git(TREE, "clone", "-q", source, at)
  git(at, "fetch", "-q", source, what)
  git(at, "reset", "-q", "--hard", "FETCH_HEAD")

def lies():
  """What lies in the tree, as a commit that no branch names. The index of the others stays as it is."""
  own = {"GIT_INDEX_FILE": str(READY / "index")}
  git(TREE, "add", "-A", **own)
  return git(TREE, "commit-tree", git(TREE, "write-tree", **own), "-p", "HEAD", "-m", "What lay open in the tree")

def changed(*between): return git(AT, "diff", "--name-only", *between, "--", *SHIPS, fails=True)

def newer(at):
  """Whether a kit comes from a folder that has something newer."""
  source = not at.is_symlink() and (at / ".git").exists() and git(at, "config", "remote.origin.url", fails=True) or ""
  if source[:1] != "/": return False
  if not (head := git(source, "rev-parse", "HEAD", fails=True)): print(f"The kit {at.name} stays as it was: nothing is committed in {source}")
  else: takes(source, READY / f"furb-{at.name}")  # each of them, since the check of one may need another beside it
  return head and head != git(at, "rev-parse", "HEAD")

def holds(kit, source=""):
  """A kit as it is committed, where no session reads it, and why it cannot come."""
  new = READY / f"furb-{kit}"
  if source: takes(source, new)
  elif all(one.endswith(".md") for one in (git(new, "diff", "--name-only", git(KITS / kit, "rev-parse", "HEAD"), "HEAD", fails=True) or "?").split()): return 0  # a page alone changes nothing that runs
  got = subprocess.run(["uv", "run", "-q", "--no-project", "-p", "3.14", "--with", "pyte", "--with", "python-minifier", new / "check.py"], cwd=AT, env=os.environ | {"PYTHONPATH": str(AT / "check"), "FURB_ROOT": os.environ["STILL"], "ALL_LAWS": "1"}, capture_output=True, text=True)
  return got.returncode and (got.stderr + got.stdout)[-2000:]

def stays_off(at):
  """Until 26 December 2026 a kit could say of itself that it is off. One of these that he never turned on is off for him by his own settings from here on."""
  page, one = KITS.parent / "furb.toml", at / "kit.toml"
  if not one.exists() or tomllib.loads(one.read_text()).get("default", True): return
  text = page.read_text() if page.exists() else ""
  if "on" in tomllib.loads(text).get("kits", {}).get(at.name, {}): return
  head = f"[kits.{at.name}]\n"
  new = text.replace(head, head + "on = false\n", 1) if head in text else f"{text.rstrip()}\n\n{head}on = false\n".lstrip()
  if tomllib.loads(new)["kits"][at.name]["on"] is False: page.write_text(new); print(f"The kit {at.name} stays off, by {page}")

def goes(at):
  """Takes a kit away that furb ships by now, since the one in his home would stand before it. One with something that its origin lacks stays."""
  if at.is_symlink() or not (at / ".git").exists(): why = "it is no clone"
  elif git(at, "fetch", "-q", "origin", fails=True) is None: why = "its origin does not answer"
  elif own := git(at, "status", "--porcelain") or git(at, "log", "--format=%h %s", "HEAD", "--branches", "--not", "--remotes") or git(at, "stash", "list"): why = f"only there stands {own.splitlines()[0].strip()}"
  else: return shutil.rmtree(at) or print(f"The kit {at.name} comes with furb now, so its clone in {KITS} is gone")
  print(f"The kit {at.name} comes with furb now, and {at} still stands before it: {why}")

def main():
  READY.mkdir(parents=True, exist_ok=True)
  lock = open(READY / "lock", "w")
  try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
  except BlockingIOError: print("Another one is at work. This one goes on after it", flush=True); fcntl.flock(lock, fcntl.LOCK_EX)
  takes(TREE, AT, lies() if OPEN else "HEAD")
  now = (pathlib.Path.home() / ".local/bin/furb").resolve()
  has = now.parent.name if now.parents[1].name == "furb" else ""
  was = has.removesuffix("-open").rpartition("-")[2] or "none"
  core = changed(was, "HEAD") != ""
  if has[-5:] == "-open" and not OPEN and (lost := {one for one in changed(f"{was}^", was).split() if (TREE / one).exists()} - {*git(AT, "log", "--format=", "--name-only", f"{was}^..HEAD").split()}):
    core = print("He has what lay open in the tree, and HEAD would take it from him: commit it, or bring it by --open.", *sorted(lost))
  those = sorted(KITS.glob("*"))
  shipped = [at for at in those if core is not None and (AT / "kits" / at.name / "kit.toml").exists()]
  those = [at for at in those if at not in shipped]
  with concurrent.futures.ThreadPoolExecutor(8) as pool: kits = [at.name for at, new in zip(those, pool.map(newer, those)) if new]
  if not core and not kits and not shipped: return print(f"Nothing new: {has} stays")
  still = READY / "still" if core else now.parent
  left = {name.removeprefix("furb-"): TREE.parent / name for file, name in LEFT.items() if core and (now.parent / file).exists() and not (AT / file).exists() and not (KITS / name.removeprefix("furb-")).exists()}
  if lacks := [str(source) for source in left.values() if not (source / ".git").exists() or git(source, "rev-parse", "HEAD", fails=True) is None]: sys.exit(f"HEAD takes out what {', '.join(lacks)} has to bring from here on, and nothing is committed there. So nothing changed for anybody")
  if core:
    page = subprocess.run([sys.executable, "-B", AT / "check/lives.py"], capture_output=True, text=True)
    print((page.stdout + page.stderr).strip()[-3000:], flush=True)
    if page.returncode: sys.exit("So nothing changed for anybody")
    for one in "parts", "out", "still": shutil.rmtree(READY / one, ignore_errors=True)
    make = "nice", "-n", "19", sys.executable, "-B", AT / "release/make.py"
    for words in ("part", TARGET, READY / "parts" / TARGET), ("join", READY / "parts", READY / "out", f"file://{READY / 'out'}"):
      made = subprocess.run([*make, *words], capture_output=True, text=True)
      if made.returncode: sys.exit(f"{made.stderr[-3000:]}\nIt does not build, so nothing changed for anybody")
    script = READY / "out/install.sh"
    if OPEN: script.write_text(re.sub("(NEW='[^']+)", r"\1-open", script.read_text(), count=1))
    with tarfile.open(READY / f"out/furb-{TARGET}.tar.gz") as tar: tar.extractall(still)
  os.environ |= {"FURB_PLAYED": str(still / "furb"), "STILL": str(still)}
  with concurrent.futures.ThreadPoolExecutor(5) as pool:
    its, new = {kit: pool.submit(holds, kit) for kit in kits}, {kit: pool.submit(lambda *one: holds(*one) and holds(*one), kit, source) for kit, source in left.items()}
    played = core and subprocess.run([sys.executable, "-B", "-c", PLAYS, OVER.replace("OLD", str(now)) if has else "", *FIRST], cwd=AT, env=os.environ | {"PYTHONPATH": str(AT / "check")}, capture_output=True, text=True)
  red = [played.stderr[-9000:]] * bool(played and played.returncode)
  red += [f"RED the kit {kit}, which brings what leaves furb here: {why}" for kit, one in new.items() if (why := one.result())]
  if red: sys.exit("\n".join([*red, "So nothing changed for anybody"]))
  for at in those: stays_off(at)
  for kit, source in left.items():
    git(TREE, "clone", "-q", READY / f"furb-{kit}", KITS / kit)  # what was checked, and no commit since then
    git(KITS / kit, "remote", "set-url", "origin", source)
  if core and subprocess.run(["sh", script]).returncode:
    for kit in left if (pathlib.Path.home() / ".local/bin/furb").resolve() == now else (): shutil.rmtree(KITS / kit)  # once the link leads to the new furb that one needs them
    sys.exit(1)
  for kit in left: print(f"The kit {kit} came with it: {left[kit]} brings what left furb")
  for at in shipped: goes(at)
  for kit, why in its.items():
    if not (why := why.result()):
      git(KITS / kit, "fetch", "-q", READY / f"furb-{kit}", "HEAD")
      if git(KITS / kit, "merge", "-q", "--ff-only", "FETCH_HEAD", fails=True) is None: why = f"somebody changed it in {KITS / kit}, and /upgrade {kit} brings both together"
    print(f"The kit {kit} stays as it was: {why}" if why else f"The kit {kit} is new:\n" + git(KITS / kit, "log", "--format=- %s", "ORIG_HEAD..HEAD"))
  if kits and (size := subprocess.run(["uv", "run", "-q", "check/bounds.py", "--kits", *(KITS / kit for kit in kits)], cwd=AT, capture_output=True, text=True)).returncode: print(size.stderr.strip())
  if core is None: print(f"furb itself stays {has}: the first line says why")

main()

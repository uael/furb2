"""cargo xtask try [PATH|REV]... [--over FOLDER] [--without FILE]... [--plant FILE OLD NEW]... -- COMMAND [--and COMMAND]...
cargo xtask try --since 'TIME' [PATH...] -- COMMAND

Run a command on main with your files over it, and with no open edit of anybody else. The tree in which you and others work stays as it is, so make no clone and no worktree for that.

  cargo xtask try crates/furb-session xtask/check/cases/slow.py -- python3 xtask/check/breaks.py slow
        the last commit with your open edits at these paths alone, as a landing of them would be. A half-written line of another breaks nothing here
  cargo xtask try crates/furb crates/furb-log/src/lib.rs:40-52 -- cargo xtask check slow
        of that file only the open changes that touch these lines, since another has open lines there too. A landing takes the same words
  cargo xtask try --over $TMPDIR/draft -- uv run -q --no-project xtask/check/orders.py 60 7 --plants
        main with the files of a folder of yours over it, each at its path, as draft/crates/furb-agent/text/engine.py: for a file that others play from the shared tree
        while yours is half done, or that holds an open edit of another. What landed since you made the folder is merged in, as the landing does it:
        cargo xtask land 'TITLE' --over $TMPDIR/draft
        A file that the draft takes away: remove it in your tree and name its path before --over, here and at the landing.
  cargo xtask try kits/spending --without kits/spending/agent.py -- uv run -q --no-project xtask/check/orders.py an agent has a ceiling
        the same, but this file as the last commit has it: does the new scene fail without the repair?
  cargo xtask try kits/spending --plant kits/spending/agent.py 'usd and me.spent[0] >= usd' 'usd and me.spent[0] > usd' -- uv run -q --no-project xtask/check/orders.py an agent has a ceiling
        does a check see this fault? OLD must stand once in the file
  cargo xtask try HEAD -- cargo xtask check window:mouse
        is this red mine or that of main? Several revisions are merged in their order first, so it also shows what two branches do together
  cargo xtask try crates/furb-client/widgets/widgets.py -- uv run -q --no-project xtask/check/window.py mouse --and uv run -q --no-project xtask/check/window.py tips
        several commands at once on one copy and one build, with the exit code of each
  cargo xtask try -- COMMAND
        all that is open in your tree, the edits of others too
  cargo xtask try --since '3 hours ago' -- uv run -q --no-project xtask/check/orders.py --walk 766 7
        on which commits a walk breaks. A change of a kit, a program or the engine draws another walk for the same number, so a walk that holds
        now proves no repair. It plays each commit that changed one of the PATHs, by default all that a walk is drawn from

  cargo xtask try [as above] --cloud [--mac] -- 'COMMAND' 'COMMAND'...
        each command, written as one word, in a machine of its own at GitHub, all at once: Linux, or macOS with --mac, with a furb of that commit, and no place here is waited for. For what takes minutes and needs neither macOS nor
        a session of somebody, as `python3 xtask/check/breaks.py` or a criterion. A furb of new Rust takes a minute more.
        Strangers read there the draft, the command and its output. A try that would wait long for a place goes there by itself, and `# here` at its end keeps it here
It finds by itself which furb the command plays: the newest that landed, or one that it builds when the Rust differs from that, always with the texts of the copy. $FURB names another one.
A change with no Rust stands on the newest main whose furb is built, half an hour old at most, so it waits for no build of what others landed. The last line says so, and --new takes main of now.
A copy is a folder try<n> of its own that the next call takes again, so a build after an edit takes seconds. Each call makes it anew from main and your files as they stand then: no work lives in it, and one that rests for hours goes.
It gives the exit code of the command, and 124 when that did not end in 60 s: then it is stopped with all that it started, and a program in Python says where it stood. Split it, or name fewer cases.
One that builds by cargo itself has 300 s more. Only a check whose head says `when = "asked"` has no bound, as one that asks a real model. What a command leaves at work in the copy ends with it."""
import argparse, concurrent.futures, contextlib, faulthandler, fcntl, itertools, os, pathlib, re, shlex, shutil, subprocess, sys, tempfile, time
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "xtask/check"))
import after, cloud, parts

DRAWN = ["xtask/check/orders.py", "crates/furb-agent/text", "crates/furb-agent/interpreter", "kits"]
MOST, BUILD = 60, 300  # seconds for a command, and for a build
RESTS, SOON, SHORT = 12 * 3600, 5400, 60e9  # seconds after which a copy that nobody took goes, with what was built in it, and those while the disk has fewer free bytes than this

def git(*words, at=".", ok=(0,), **env):
  got = subprocess.run(["git", *map(str, words)], cwd=at, capture_output=True, text=True, env={**{k: v for k, v in os.environ.items() if k[:4] != "GIT_"}, **env})
  if got.returncode not in ok: sys.exit(f"git {' '.join(map(str, words[:3]))}: {got.stderr.strip()}")
  return got.stdout

def main_folder(): return pathlib.Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").strip()).parent

def together(revs):
  """The commit that these revisions give when they are merged in this order. It stands on no branch."""
  at = git("rev-parse", "--verify", f"{revs[0]}^{{commit}}").strip()
  for rev in revs[1:]:
    tree, *torn = git("merge-tree", "--write-tree", "--name-only", "--no-messages", at, rev, ok=(0, 1)).splitlines()
    if torn: sys.exit(f"{rev} conflicts with what stands before it in {', '.join(torn)}")
    at = git("commit-tree", tree, "-p", at, "-p", rev, "-m", "to look at").strip()
  return at

def revisions(tree, words):
  """Which of these words name no path there. A file that you took away is a path too."""
  return [word for word in words if not (tree / (name := parts.part(word)[0])).exists() and not git("ls-files", "--", name, at=tree)]

def sooner(at, tree):
  """The same change on the newest main whose furb is built, when it holds no Rust and only the Rust that others landed since asks for a build: that took 284 of the 291 s of such a try. The commit as it came where that saves nothing, or where main changed the same lines since."""
  main = main_folder(); ready, before = (main / "target/ready").resolve().name, f"{at}^"
  same = lambda one, other: not subprocess.run(["git", "diff", "--quiet", one, other, "--", *parts.RUST], cwd=tree, capture_output=True).returncode  # a commit that is none differs too
  if same(ready, before) or not same(before, at) or (main.parent / ".tmp/furbs" / parts.rust(tree, before)).exists(): return at
  if subprocess.run(["git", "merge-base", "--is-ancestor", ready, before], cwd=tree, capture_output=True).returncode: return at
  got = subprocess.run(["git", "merge-tree", "--write-tree", f"--merge-base={before}", ready, at], cwd=tree, capture_output=True, text=True)
  return at if got.returncode else git("commit-tree", got.stdout.split()[0], "-p", ready, "-m", "to look at", at=tree).strip()

def stands(tree, words=(), without=(), over=None):
  """The commit to play: these revisions, or the last one with what is open in this tree, at these paths alone when some are named, and the files of a folder over it. It touches no file and no index there."""
  revs = revisions(tree, words)
  paths = [parts.real(os.path.relpath(pathlib.Path(word).absolute(), tree), tree) for word in words if word not in revs]
  if revs and (paths or without or over): sys.exit(f"name paths or revisions, and not both: {' '.join(revs)} is no path here")
  if revs: return together(revs)
  without = [parts.real(path, tree) for path in without]
  with tempfile.TemporaryDirectory() as own:
    env = {"GIT_INDEX_FILE": f"{own}/index"}
    git("read-tree", "HEAD", at=tree, **env)
    whole = {**{k: v for k, v in os.environ.items() if k[:4] != "GIT_"}, **env}
    if paths or not over: parts.put(paths or ["."], tree, whole)
    if over: parts.over(over, tree, whole)
    open_ = git("diff", "--cached", "--name-only", "--no-renames", "HEAD", at=tree, **env).split("\n")[:-1]
    if same := [path for path in without if path not in open_]: sys.exit(f"nothing is changed in {', '.join(same)}. The open changes are {', '.join(open_) or 'none'}")
    for path in (parts.part(path)[0] for path in paths):
      if path != "." and not any(name == path or name.startswith(path + "/") for name in open_): print(f"{path} has no open edit, so it is as the last commit has it", file=sys.stderr, flush=True)
    if without: git("reset", "-q", "HEAD", "--", *without, at=tree, **env)
    return git("commit-tree", git("write-tree", at=tree, **env).strip(), "-p", "HEAD", "-m", "to look at", at=tree).strip()

@contextlib.contextmanager
def held(home, key):
  """A folder that no other run holds: the one that had this key last, whose build fits best, then the one that rests longest, then a new one. The system frees it when its holder dies."""
  mark = lambda one: home / f"{one.name}.lock"
  since = lambda one: mark(one).stat().st_mtime if mark(one).exists() else 0
  old = sorted((one for one in home.glob("try*") if one.name[3:].isdigit()), key=lambda one: (not mark(one).exists() or mark(one).read_text() != key, since(one)))
  for to in itertools.chain(old, (home / f"try{n}" for n in itertools.count())):
    file = open(mark(to), "a+")
    try: fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError: file.close(); continue
    break
  with file:
    file.truncate(0); file.write(key); file.flush()
    if to.exists() and after.near(to): after.over([str(to)], False)  # of a run that was killed
    try: yield to
    finally:
      if after.near(to): after.over([str(to)], False)  # 21 daemons of tries served on for hours
      os.utime(mark(to))

def rest(home):
  """Takes away each copy that nobody took for hours, and sooner while the disk is short: 17 copies filled it. One goes aside at once, and a process that nobody waits for deletes it, since a busy disk takes ten minutes for that."""
  most, olds = RESTS if shutil.disk_usage(home).free > SHORT else SOON, [*home.glob("gone-*")]  # what a killed one left goes too
  for one in home.glob("try*"):
    lock = home / f"{one.name}.lock"
    if not one.name[3:].isdigit() or not lock.exists() or time.time() - lock.stat().st_mtime < most: continue
    with open(lock, "a+") as file:
      try: fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
      except BlockingIOError: continue
      shutil.rmtree(main_folder() / ".git/tries" / one.name, ignore_errors=True)
      if one.exists(): olds.append(one.rename(home / f"gone-{os.getpid()}-{one.name}"))
  if olds: subprocess.Popen(["rm", "-rf", *olds], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

@contextlib.contextmanager
def copy(words=(), without=(), plants=(), over=None, at=None):
  """A tree of its own that holds this commit with these faults, and nothing that a run before left but what it built. git writes the files that differ and no other, so cargo builds those alone."""
  tree, home = pathlib.Path(git("rev-parse", "--show-toplevel").strip()), main_folder().parent / ".tmp"  # beside the main folder, with a short name: the path of a socket has room for 104 bytes
  at = at or stands(tree, words, without, over)
  home.mkdir(exist_ok=True)
  with held(home, " ".join(sorted([*words, over or ""]))) as to:
    parts.detached(to, at, main_folder())
    git("clean", "-ffdqx", "-e", "/target", at=to)
    for file, old, new in plants:
      text = (to / file).read_text()
      if text.count(old) != 1: sys.exit(f"{file} holds {old[:80]!r} {text.count(old)} times, and a plant needs one")
      (to / file).write_text(text.replace(old, new))
    yield tree, to
  rest(home)

def seeded(target, own, names):
  """Begins with what was built before of the crates from outside. What was built of ours names another folder, and is built again."""
  own.mkdir(exist_ok=True)
  for name in names:
    if (own / name).exists() or not (target / name).exists(): continue
    shutil.rmtree(own / f"{name}.new", ignore_errors=True)  # of a run that was killed
    parts.cloned(target / name, own / f"{name}.new")
    for old in "incremental", "debug/incremental": shutil.rmtree(own / f"{name}.new" / old, ignore_errors=True)
    (own / f"{name}.new").rename(own / name)

READS = {"for", "do", "done", "grep", "cut", "head", "tail", "sort", "wc", "seq", "echo", "true"}  # what stands beside cargo in a line and plays no furb

def cargoes(command):
  """Whether cargo alone does the work here, also behind `env` or in a line of `sh -c`. It builds what it needs, so a furb that is built first costs a minute for nothing. What this cannot read gets one."""
  if command[:1] == ["env"]: return cargoes([*itertools.dropwhile(lambda word: "=" in word, command[1:])])
  if command[:2] not in (["sh", "-c"], ["bash", "-c"]) or len(command) != 3: return command[:1] == ["cargo"]
  line = shlex.shlex(command[2], posix=True, punctuation_chars=True); line.commenters = ""
  words = [";", *line]
  begun = {word for before, word in itertools.pairwise(words) if set(before) <= set(";|&(") or before == "do"}
  return "cargo" in begun and begun <= {"cargo", *READS} and not any(sign in command[2] for sign in "\n`") and not any("$(" in word for word in words)

def named(command):
  """Whether the command says itself which furb it plays, as `env FURB=target/ready/furb python3 ..`: nobody waits for another one."""
  return bool(re.search(r"(?:^|[\s;&|(])FURB=", " ".join(command)))

def built(to, env, main, landed):
  """The furb of the Rust in this copy, with its planted faults. The first copy that holds this Rust builds it, and each other one waits for that and takes it: one of five builds was of a Rust that had been built already."""
  one = parts.shelved(to); shelf = one.parent; shelf.mkdir(exist_ok=True)
  own = to / "target/tried" / one.name / "furb"  # in the tree of the copy, as if it was built there
  with open(f"{one}.lock", "a+") as mine:
    fcntl.flock(mine, fcntl.LOCK_EX)
    if not one.exists():
      began = time.time()
      with open(main / ".git/land.lock", "a+") as file:  # no landing builds there meanwhile
        if landed.exists() and not (to / "target/release").exists(): fcntl.flock(file, fcntl.LOCK_SH); seeded(landed, to / "target", ("release",))
      if code := runs(["nice", "-n", "10", "cargo", "build", "-q", "-j", "8", "--workspace", "--release"], to, env, BUILD).returncode: sys.exit(code)  # as a landing builds it, since another choice of crates builds those from outside again
      print(f"[furb was built in {time.time() - began:.0f} s]", file=sys.stderr, flush=True)
      new = shelf / f"{one.name}.new"; new.unlink(missing_ok=True)  # of a run that was killed
      parts.cloned(to / "target/release/furb", new); new.rename(one)
    os.utime(one); os.utime(mine.name)
    if not own.exists(): shutil.rmtree(own.parents[1], ignore_errors=True); own.parent.mkdir(parents=True); parts.cloned(one, own)
  for old in shelf.iterdir():
    try: late = time.time() - old.stat(follow_symlinks=False).st_mtime > 3600
    except FileNotFoundError: continue  # another try took it away at this moment
    if late: old.unlink(missing_ok=True)  # each is 20 MB, and some hundred come in an hour of many
  return own

def readied(command, to):
  """The environment in which the command plays the right furb. It builds only when the Rust there is not that of the newest that landed."""
  env = {k: v for k, v in os.environ.items() if k[:4] != "GIT_" and k not in ("FURB", "FURB_ROOT", "FURB_BIN")}
  main = main_folder()
  ready, landed = (main / "target/ready").resolve(), main.parent / ".tmp/furb-v2-land/target"
  furb, cargo = os.environ.get("FURB") or str(ready / "furb"), cargoes(command)
  differs = subprocess.run(["git", "diff", "--quiet", ready.name, "--", *parts.RUST], cwd=to, capture_output=True).returncode  # what is no commit here differs too
  if cargo: seeded(main / "target", to / "target", ("debug", "door", "lint")); return env  # it builds what it needs
  if differs and "FURB" not in os.environ and not named(command):
    furb = str(built(to, env, main, landed))
  return env | {"FURB": furb, "FURB_BIN": furb, "FURB_ROOT": str(to)}

def bound(command, at):
  """The seconds that a command may take, or None."""
  heads = [(at / word).read_text() for word in command if word.endswith(".py") and (at / word).is_file()]
  return None if any(re.search('(?m)^# when = "asked"', head) for head in heads) else MOST + BUILD * cargoes(command)

def runs(command, at, env, most=0, **how):
  """Runs a command and ends it with all that it started once it takes too long."""
  if not shutil.which(command[0], path=env.get("PATH")) and not (at / command[0]).exists(): sys.exit(f"{command[0]} is no program: say it as you would in the folder of the repository, such as python3 xtask/check/stories.py")
  most = most or bound(command, at)
  if most == MOST: env = env | {"FURB_MOST": f"{1 - most}", "PYTHONPATH": os.pathsep.join(filter(None, [str(pathlib.Path(after.__file__).with_name("stacks")), env.get("PYTHONPATH")]))}
  run = subprocess.Popen(command, cwd=at, env=env, **how)
  try:
    said = run.communicate(timeout=most)
    return subprocess.CompletedProcess(command, run.returncode, *said)
  except subprocess.TimeoutExpired:
    after.ends(run.pid); said = None, None
    with contextlib.suppress(subprocess.TimeoutExpired): said = run.communicate(timeout=5)
    why = f"FAULT too slow: it did not end in {most} s, so it was stopped with all that it started, at a load of {os.getloadavg()[0]:.0f}: {shlex.join(command)[:300]}"
    if "stdout" not in how: print(why, file=sys.stderr, flush=True)
    return subprocess.CompletedProcess(command, 124, f"{said[0] or ''}\n{why}", said[1] or "")

def beside(commands, to):
  """Runs several commands at once on one copy, and tells what each said once it ended."""
  envs = {cargoes(command): command for command in sorted(commands, key=named, reverse=True)}  # the last one counts, so one that names no furb gets its build
  envs = {cargo: readied(command, to) for cargo, command in envs.items()}  # one build for all. cargo builds what it needs by itself, so it readies nothing for one beside it
  def one(command): return command, runs(command, to, envs[cargoes(command)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, errors="replace")
  with concurrent.futures.ThreadPoolExecutor(len(commands)) as pool:
    codes = []
    for ended in concurrent.futures.as_completed([pool.submit(one, command) for command in commands]):
      command, got = ended.result()
      codes.append(got.returncode)
      print(f"== exit {got.returncode}: {' '.join(command)}\n{got.stdout.rstrip()}", flush=True)
  return max(codes, key=abs)

def since(when, paths, command):
  commits = git("log", f"--since={when}", "--format=%h %cd %s", "--date=format:%H:%M", "--", *(paths or DRAWN)).splitlines()
  if not commits: sys.exit(f"no commit since {when} changed {' '.join(paths or DRAWN)}")
  def one(line):
    with copy(at=line.split()[0]) as (_, to): got = runs(command, to, readied(command, to), capture_output=True, text=True)
    return got.returncode, ((got.stdout + got.stderr).strip().splitlines() or [""])[-1][:200]
  with concurrent.futures.ThreadPoolExecutor(4) as pool: told = [*pool.map(one, commits)]
  for line, (code, last) in zip(commits, told): print(f"{'breaks' if code else 'holds '} {line[:80]}{' | ' + last if code else ''}")
  return any(code for code, _ in told)

def parted(words):
  """The words of each command, here and with --cloud: one written as one word each, or words with --and between them. With a rule for either, one form had waited fifteen minutes here and was no program, and the other sixteen minutes there and was three."""
  return [[word] for word in words] if all(" " in word for word in words) else [[*part] for join, part in itertools.groupby(words, lambda word: word == "--and") if not join]

def lines(words):
  """The commands as lines for a shell."""
  return [part[0] if " " in part[0] else shlex.join(part) for part in parted(words)]

def said(words):
  """The commands to play here."""
  return [part if part[1:] or " " not in part[0] else ["bash", "-c", part[0]] if re.search(r"[;&|<>$`()*#\n]", part[0]) else shlex.split(part[0]) for part in parted(words)]

def main():
  faulthandler.cancel_dump_traceback_later()  # the command that it plays has the minute, and a build before it a bound of its own
  if "--" not in sys.argv or not sys.argv[sys.argv.index("--") + 1:]: sys.exit(__doc__)
  cut = sys.argv.index("--")
  ask = argparse.ArgumentParser(usage=__doc__)
  ask.add_argument("words", nargs="*"); ask.add_argument("--without", action="append", default=[]); ask.add_argument("--plant", nargs=3, action="append", default=[]); ask.add_argument("--over"); ask.add_argument("--since"); ask.add_argument("--cloud", action="store_true"); ask.add_argument("--mac", action="store_true"); ask.add_argument("--new", action="store_true")
  given, command = ask.parse_intermixed_args(sys.argv[1:cut]), sys.argv[cut + 1:]
  if " " in command[0] and "--" in command: sys.exit("nothing was played: one `--` stands before all commands, each as one quoted word: -- 'COMMAND' 'COMMAND'")  # what stood behind a second one never ran, and the try ended with 0
  commands = said(command)
  sent = os.environ.pop("TRY_CLOUD", "")  # cloud.py asks for it, and reads there why nothing ran
  if given.cloud or sent:
    tree = pathlib.Path(git("rev-parse", "--show-toplevel").strip())
    origin = main_folder()
    while (up := pathlib.Path(git("remote", "get-url", "origin", at=origin).strip())).is_dir(): origin = up  # a clone of the shared tree sends by it
    try:
      if given.plant or given.since: raise cloud.Nothing("--plant and --since play here alone")
      return cloud.plays(stands(tree, given.words, given.without, given.over), tree, origin, [*map(shlex.join, commands)] if sent else lines(command), given.mac, bool(sent))
    except cloud.Nothing as why:
      if not sent: sys.exit(str(why))
      pathlib.Path(sent).write_text(str(why)); return 69
  if given.since: return since(given.since, given.words, command)
  if given.plant: os.environ.setdefault("CARGO_BUILD_WARNINGS", "warn")  # what a planted fault leaves unused is no fault of the build
  tree = pathlib.Path(git("rev-parse", "--show-toplevel").strip()); at = now = stands(tree, given.words, given.without, given.over)
  waits = "FURB" not in os.environ and not all(cargoes(command) or named(command) for command in commands)  # for a furb
  if waits and not given.new and not given.plant and not revisions(tree, given.words): at = sooner(now, tree)
  with copy(given.words, given.without, given.plant, given.over, at) as (_, to): code = beside(commands, to) if len(commands) > 1 else runs(commands[0], to, readied(commands[0], to)).returncode
  if at != now: print(f"[your change stood on {git('log', '-1', '--abbrev=9', '--format=%h of %cd', '--date=format:%H:%M', f'{at}^', at=tree).strip()}, the newest main whose furb is built, since it holds no Rust{'. When it needs what landed after that, say --new before the --: it takes main of now, with a build of minutes' if code else ''}]", file=sys.stderr, flush=True)
  return code

if __name__ == "__main__": sys.exit(main())

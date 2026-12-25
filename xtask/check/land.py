"""land.py 'TITLE' PATH... | 'TITLE' --over FOLDER | origin/main | main: the one way into main. It commits these paths of the main folder as they stand at this moment and lands them, and nothing else that is open there: so all who write share that folder. Of `src/a.rs:12-20` it takes only the open changes at these lines, while another has open lines there. With --over it lands the files of a folder of yours, each at its path: merged into main of now by three ways, and the open lines of others in those files stay. It builds them in a folder of its own, or takes the furb that a try built of the same Rust in the last hour, and moves main. The oldest that waits takes along all that wait behind it, with one build. A landing waits for no check but the look at its names beside the build, which refuses a name or a call that is wrong and was right on main. All others play at GitHub after the push.

The program that it built is then target/ready/furb of the main folder: the newest that lives, and whole at each moment. A conflict or a build that fails moves nothing, and says where. When its daemon, its window or
an answer does not come (xtask/check/lives.py), or its window is slower on the session of this folder than the one before (xtask/check/judged.py), main has moved and target/ready stays on the build of before: it says so with the fault and its owner, and exits 1.

No branch lands, since all work stands in one folder. `origin/main` brings in what origin has and main lacks, and `main` builds and tries the main of now once more."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb]  # no check: a person or a program calls it
# ///
import atexit, collections, faulthandler, fcntl, filecmp, io, json, os, pathlib, re, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
import lines, parts, public
from after import below, file, listed, programs
os.environ["FURB_FIRST"] = "1"  # all others wait for a landing, so it and what it starts do not stand behind the checks: at a load of 260 each call of git took half as long again there
from kills import TMP

TEXT = re.compile(r"kits/|crates/furb-agent/text/|crates/furb-window/widgets/|docs/|\.agents/|\.furb/|\.github/|xtask/(?!src/|Cargo\.toml)|(.*/)?(AGENTS|README)\.md$")  # what no build reads
QUIET = re.compile(r"crates/furb-window/widgets/|kits/[^/]+/window\.py$|xtask/|docs/|\.agents/|\.github/|(.*/)?(AGENTS|README)\.md$")  # what keeps no daemon from its start when it is wrong
LANE = os.environ.get("LAND_LANE", "land")  # "text" for a landing of such files alone: a line, a lock and a tree of its own, so it waits for no build of others
ROOT, TREE = pathlib.Path(__file__).resolve().parents[2], TMP / f"furb-v2-{LANE}"
LINE = ROOT / ".git" / {"land": "line"}.get(LANE, f"line-{LANE}")  # the landings that wait. It gets a new name when what says there that one lives changes: a landing of the program before would be taken for a dead one, and wait for ever

def ran(*command, at=TREE, **env):
  """The exit code and the output of a command. While another git holds the index of a folder that many use, it waits for a minute."""
  began = time.monotonic()
  for _ in range(600):
    got = subprocess.run(command, cwd=at, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env={**os.environ, **env})
    if not got.returncode or not re.search("index.lock': File exists|temporary file: Invalid argument", got.stdout): break
    time.sleep(0.1)
  CALLS.append((round(time.monotonic() - began, 1), " ".join(map(str, command))[:80]))
  return got.returncode, got.stdout

def must(*command, at=TREE, **env):
  code, out = ran(*command, at=at, **env)
  if code: sys.exit(f"{' '.join(map(str, command))}: {out.strip()}")
  return out.strip()

def tree(path):
  """A working copy that only this file moves, on main of now, with what the main folder has built."""
  new = not path.exists()
  parts.detached(path, must("git", "rev-parse", "main", at=ROOT), ROOT)  # a build can have written a file here, such as a lock that nobody landed, and a landing that was cut can have left a merge open: this ends both
  if new: parts.cloned(ROOT / "target", path / "target")

def taken(title, paths, draft=""):
  """A commit on main of now that holds these paths as they stand in the main folder and the files of a draft, and nothing else. It touches no file and no index there."""
  names = [os.path.relpath(path, ROOT) for path in paths]
  if away := [path for path, name in zip(paths, names) if name.split("/")[0] in ("..", ".")]: sys.exit(f"{away[0]} is no path below {ROOT}: name each path that you changed there. What stands in another folder lands by --over")
  with tempfile.TemporaryDirectory() as own:
    env, base = {"GIT_INDEX_FILE": f"{own}/index"}, must("git", "rev-parse", "main", at=ROOT)
    must("git", "read-tree", base, at=ROOT, **env)
    if names: parts.put(names, ROOT, {**os.environ, **env})
    if draft: parts.over(draft, ROOT, {**os.environ, **env})
    tree = must("git", "write-tree", at=ROOT, **env)
  if tree == must("git", "rev-parse", f"{base}^{{tree}}", at=ROOT): sys.exit("nothing to land: main holds these paths as they stand")
  return must("git", "commit-tree", tree, "-p", base, "-m", title, at=ROOT)

def hunks(patch):
  """What each hunk of a patch with no lines around it takes out of its file and brings into it, by the name of the file."""
  files = (each.partition("\n") for each in re.split(r"(?m)^diff --git a/.* b/", patch)[1:])
  return {name: [tuple("\n".join(row[1:] for row in hunk.split("\n") if row[:1] == sign) for sign in "-+") for hunk in re.split(r"(?m)^@@ .*$", body)[1:]] for name, _, body in files}

def takes_back(base, now):
  """Each commit of the last day that this one undoes in a file, as a copy from before it does, also once somebody merged that copy: it puts back each hunk of it, or takes out all of its lines while what they replaced stands again. In 900 landings some 15 were so, and one of them by mistake took out three changes of others."""
  mine = hunks(must("git", "diff", "-U0", "--diff-filter=M", "--no-renames", base, now, at=ROOT))
  if not mine: return
  text = lambda one: {row.strip() for row in ran("git", "show", f"{one[0]}:{one[1]}", at=ROOT)[1].splitlines()}
  names = [name for name, own in mine.items() if any(gone.strip() for gone, _ in own)]  # one that loses no line puts nothing back
  with ThreadPoolExecutor(8) as pool:
    # One call for all files: one for each commit and each file took 16 minutes for a line of 21 landings
    past = pool.submit(must, "git", "log", "--first-parent", "--since=1.day", "-p", "-U0", "--no-renames", "--format=%x00%h", base, "--", *mine, at=ROOT)
    texts = pool.map(text, [(at, name) for name in names for at in (base, now)])
    rows = {name: (was, new) for name, was, new in zip(names, texts, texts) if not was <= new}
  for part in past.result().split("\0")[1:]:
    old, _, patch = part.partition("\n")
    for name, theirs in hunks(patch).items():
      large = [hunk for hunk in theirs if len("".join(hunk).strip()) > 25]  # a short one, as a bracket, comes back by chance
      if large and all(hunk[::-1] in mine[name] for hunk in large): yield name, old; continue
      if name not in rows: continue
      was, new = rows[name]
      gone, brought = ({row.strip() for hunk in theirs for row in hunk[side].split("\n") if len(row.strip()) > 8} for side in (0, 1))
      came, went = brought - gone, gone - brought - was
      if len(came) > 1 and came <= was and not came & new and went and went <= new: yield name, old

ROOM = 3  # hours for which a cut of lines is room for others

def fattens(before, now):
  """What to say when these commits add more lines that ship than they take out, of Rust or of the Python outside of the kits, and the tree then stands above the wall of lines.py and above the most that main held in the last ROOM hours: so a cut is room for others until then, and for nobody after. The wall alone was red after each landing, stopped none, and was passed by 5,000 lines in 17 hours before the owner saw it."""
  def ships(commit, name): code, text = ran("git", "show", f"{commit}:{name}", at=ROOT); return {} if code else lines.ships(name, text)
  counted, came = ("--", "crates/*.rs", "crates/*.py"), {kind: {} for kind in lines.ALLOWED}
  for name in must("git", "diff", "--name-only", "--no-renames", before, now, *counted, at=ROOT).splitlines():
    was, new = ships(before, name), ships(now, name)
    for kind in {*was, *new}: came[kind][name] = new.get(kind, 0) - was.get(kind, 0)
  more = {kind: sum(files.values()) for kind, files in came.items() if sum(files.values()) > 0}
  if not more: return ""
  whole = lines.held(now, ROOT)
  since = ran("git", "rev-list", f"--since={ROOM} hours ago", before, *counted, at=ROOT)[1].split()
  old = ran("git", "rev-list", "-1", f"--before={ROOM} hours ago", before, at=ROOT)[1].strip()
  with ThreadPoolExecutor(8) as pool: stood = [*pool.map(lambda commit: lines.held(commit, ROOT), {before, old or before, *since})]
  for kind, n in more.items():
    wall = max(lines.ALLOWED[kind], *(one[kind] for one in stood)); free = wall - whole[kind]
    if free < 0: return f"nothing moved: this adds {n} lines of {kind} that ship, and then main holds {whole[kind]:,}, where it may hold {wall:,} now and the owner allows {lines.ALLOWED[kind]:,}. {max(0, free + n):,} stood free. Find the simpler idea that needs fewer, or wait for a cut that lands: {', '.join(f'{name} {n:+}' for name, n in sorted(came[kind].items(), key=lambda one: -one[1]) if n)}"
  return ""

def torn(base, now):
  """Each file into which this one brings the marks of a conflict that nobody settled."""
  name, found = "", {}
  for row in must("git", "diff", "-U0", "--no-renames", base, now, at=ROOT).splitlines():
    if row[:6] == "+++ b/": name = row[6:]
    elif re.match(r"\+(<{7}|>{7}) ", row): found[name] = row[1:]
  return [f"{name} ({row})" for name, row in found.items()]

def differ(*what): return {name for name in must("git", *what, "-z", at=ROOT).split("\0") if name}

def laid(names, puts=False):
  """What stands at these paths of the main folder once a draft has landed: its lines, and those that others have open there. Where both changed the same lines nothing moves. With puts it is written there file by file, each read again right before its replace, since others save meanwhile."""
  lands, olds = {name: (TREE / name).read_bytes() for name in names if (TREE / name).exists()}, {}
  held = io.BytesIO(subprocess.run(["git", "cat-file", "--batch"], cwd=ROOT, input="".join(f"main:{name}\n" for name in lands).encode(), stdout=subprocess.PIPE, check=True).stdout)  # one git for all of them: one for each took up to 3 s at a load of 300
  for name in lands:
    head = held.readline().split()
    olds[name] = None if head[-1] == b"missing" else held.read(int(head[-1]) + 1)[:-1]
  def now(name): return (ROOT / name).read_bytes() if (ROOT / name).exists() else None
  def both(name, stands): return lands[name] if stands == olds[name] else parts.merged(stands, olds[name] or b"", lands[name])
  here = [name for name in lands if olds[name] is None or (ROOT / name).exists()]  # another took the rest away, and that stays open
  if meets := [name for name in here if both(name, now(name)) is None]: sys.exit(f"nothing moved: others have open edits at the same lines of {' '.join(meets)}. Ask who writes there to land first, then land again")
  for name in here if puts else ():
    one = ROOT / name; one.parent.mkdir(parents=True, exist_ok=True); new = one.with_name(f".{one.name}.new")
    for _ in range(100):
      stands = now(name); text = None if stands is None and olds[name] is not None else both(name, stands)
      if text is None: break
      new.write_bytes(text); new.chmod((TREE / name).stat().st_mode)
      if now(name) == stands: new.replace(one); break
    if text is None or new.exists(): new.unlink(missing_ok=True); print(f"{name} stays as another saved it this moment, at the lines that land too: `git show main:{name}` has those of main", flush=True)

PUSH = 30  # seconds for a push from its begin beside the trial, and for the look at what refused it
HOLD, ALONG, REST = 300 if LANE == "text" else 600, 30, 240  # seconds that a landing may hold the line until main moves, those of them for a look at who waits behind it, and what its trial may take after that, while the next one goes on. One that compiles has twice as long: only those wait for it that need the same crates, and one that was cut in its build at a load of 580 lost the 14 minutes that it had waited
UNTIL = []
CALLS = []  # each command that it started, by its seconds
STEPS = [("", time.monotonic())]  # each step of this landing by the moment at which it ended
BEGAN, MOVED = time.time_ns(), []  # when this command began, and what xtask/check/landed.py judges: main before and after, with the seconds of each landing in it from its command until main moved

def step(name): STEPS.append((name, time.monotonic()))

def took():
  """Says what each step of a landing took and keeps it in .git/took, so the slowest one is known and not guessed."""
  each = [(name, round(at - before, 1)) for (_, before), (name, at) in zip(STEPS, STEPS[1:])]
  print("It took " + ", ".join(f"{name} {seconds:.0f} s" for name, seconds in each), flush=True)
  with open(ROOT / ".git/took", "a") as note: note.write(json.dumps([round(time.time()), round(os.getloadavg()[0]), each, len(CALLS), sorted(CALLS, reverse=True)[:6], MOVED]) + "\n")

def holds(seconds, what="held the line"):
  """Lets this landing hold the line for so many seconds from now. Past them it ends with all that it began, and the next one goes on: 28 once stood for 37 minutes behind a look that had no bound."""
  begins = not UNTIL
  UNTIL[:] = [time.monotonic() + seconds, f"{what} for {seconds} s"]
  if begins: threading.Thread(target=ends, daemon=True).start()

def ends():
  while time.monotonic() < UNTIL[0]: time.sleep(0.2)
  with open(ROOT / ".git/held", "a+") as note:  # whoever owns the tools finds here where each one stood
    began = note.tell()
    print(f"{time.strftime('%F %T')} this landing {UNTIL[1]}, so it ended and the next one goes on. What it built stays, so land again. It stood at:", file=note, flush=True)
    faulthandler.dump_traceback(note)
    note.seek(began); print(note.read(), flush=True)
  for pid in below(listed(), {os.getpid()}) - {os.getpid()}:
    try: os.kill(pid, 15)  # git takes its lock away at this one
    except ProcessLookupError: pass
  os._exit(1)

def onto(own, at, where=TREE):
  """The tree that a commit of taken() makes on that one. A SystemExit names the files in which both changed the same lines."""
  code, out = ran("git", "merge-tree", "--write-tree", "--name-only", "--no-messages", f"--merge-base={own}^", at, own, at=where)
  if code: sys.exit(f"nothing moved: main changed the same lines while this waited, in {' '.join(out.split()[1:])}")
  return out.strip()

def lives(path):
  """Whether the landing of this file still runs: it holds a lock on it, which ends with it, also by a kill or a restart. Its number could be that of another program by then, and all would wait for that one."""
  try:
    with open(path) as file: fcntl.flock(file, fcntl.LOCK_SH | fcntl.LOCK_NB)
  except BlockingIOError: return True
  except FileNotFoundError: return False
  path.unlink(missing_ok=True); return False

def waiting():
  """The landings of a commit of taken() that wait, the oldest first: each has a file that names its commit, and that lives."""
  found = []
  for one in filter(lives, sorted(LINE.glob("*.json"))):
    try: found.append((one, *json.loads(one.read_text())))
    except FileNotFoundError: pass  # it ended just now
  return found

def first(own, draft, lock):
  """Waits until this landing is the oldest and holds the lock, for its file in the line, and says for whom. One that waited longer takes it along, and then it ends here with what that one said. Each time main moves it looks whether it still fits: one stood here for 20 minutes to hear of a conflict of its first."""
  LINE.mkdir(exist_ok=True)
  me = LINE / f"{BEGAN}-{os.getpid()}.json"; done = me.with_suffix(".done")
  mine = open(me.with_suffix(".new"), "w"); fcntl.flock(mine, fcntl.LOCK_EX); mine.write(json.dumps([own, bool(draft)])); mine.flush(); me.with_suffix(".new").rename(me)
  atexit.register(lambda: (me.unlink(missing_ok=True), done.unlink(missing_ok=True), me.with_suffix(".leads").unlink(missing_ok=True), mine.close()))
  since, told, seen, stood = time.monotonic(), None, "", ROOT / ".git/refs/heads/main"
  while not done.exists():
    if led := [*LINE.glob(f"{me.stem}.by-*")]:  # main has it, and the one that took it along tries the build
      if not lives(LINE / f"{led[0].suffix[4:]}.leads"):
        led[0].unlink(missing_ok=True)
        if not done.exists(): sys.exit("main holds it, but the landing that took it along ended before the build was tried: `land.py main` tries it again")
    else:
      if (now := stood.read_text() if stood.exists() else "") != seen:
        seen = now
        try: onto(own, "main", ROOT)
        except SystemExit:
          if must("git", "log", "-1", "--format=%s", own, at=ROOT) not in must("git", "log", "--format=%s", f"{own}^..main", at=ROOT).splitlines(): raise  # else main has it, by one that took it along and says so in a moment
      ahead = [(one, commit) for one, commit, _ in waiting() if one.name < me.name]
      if not ahead:
        try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB); return me
        except BlockingIOError: pass
      whom = ahead[0][1] if ahead else ""
      if whom != told and time.monotonic() - since > 5: told = whom; print(f"waits for {len(ahead)} before it, now for `{must('git', 'log', '-1', '--format=%an: %s', whom, at=ROOT)}`" if whom else "waits for the landing that holds the line", flush=True)
    time.sleep(0.2)
  code, said = json.loads(done.read_text())
  step("went along"); print(said); sys.exit(code)

def added(own, draft, again=False, stands=lambda: None):
  """Puts a commit of taken() on the tree of the landings and gives its files. A SystemExit says why it cannot land, and then the tree stands as before. again: it was judged already, on a main that text alone has moved since. stands is called once its files stand there, before they are judged."""
  before, on = must("git", "rev-parse", "HEAD", f"{own}^").split()
  try:
    new = own  # it was made on this very commit, as most are, so there is nothing to merge
    if on != before:
      new = must("git", "commit-tree", onto(own, "HEAD"), "-p", "HEAD", "-m", must("git", "log", "-1", "--format=%B", own))
    must("git", "checkout", "-q", "--detach", new)
    mine = differ("diff", "--name-only", "--no-renames", f"{own}^", own)
    stands()
    if draft: laid(mine)
    if not again: sound(before)
    return mine
  except SystemExit: must("git", "checkout", "-q", "-f", "--detach", before); raise

def swells(before, now):
  """Each AGENTS.md and each skill that these commits make longer than it may be, or longer still. Told alone, eight of them grew on for an afternoon, and each agent that changes something there reads all of it."""
  for name in must("git", "diff", "--name-only", "--no-renames", "--diff-filter=AM", before, now, "--", *(f":(glob)**/{one}" for one in lines.TEXTS), at=ROOT).splitlines():
    most, (gone, old), (_, text) = lines.TEXTS[name.rsplit("/", 1)[-1]], *(ran("git", "show", f"{at}:{name}", at=ROOT) for at in (before, now))
    was, new = 0 if gone else len(old), len(text)
    if new > max(was, most): yield f"{name} has {new // 4:,} tokens and may hold {most // 4:,}: take out as much as you add"

def sound(before):
  """Refuses what stands on the tree of the landings since that commit when no build would tell its fault. Its looks change nothing and go side by side: one after the other, 11 to 25 calls of git took up to 9 s on a busy machine."""
  now = must("git", "rev-parse", "HEAD")
  with ThreadPoolExecutor(8) as pool:
    shown = pool.submit(public.faults, ROOT, f"{before}..{now}")
    long = pool.submit(lambda: [*swells(before, now)])
    fat, marks, said, undone = pool.submit(fattens, before, now), pool.submit(torn, before, now), pool.submit(must, "git", "log", "--format=%B", f"{before}..{now}"), pool.submit(lambda: [*takes_back(before, now)])
  if shown := shown.result(): sys.exit(f"nothing moved: {public.refusal(shown)}")
  if fat := fat.result(): sys.exit(fat)
  if long := long.result(): sys.exit(f"nothing moved: {'. '.join(long)}")
  if marks := marks.result(): sys.exit(f"nothing moved: the marks of a conflict that nobody settled stand in {', '.join(marks)}")
  if gone := [f"{name} ({old} {must('git', 'log', '-1', '--format=%s', old)})" for name, old in undone.result() if old not in said.result()]: sys.exit(f"nothing moved: this undoes in a file what a commit of the last day changed there, as a copy from before that commit does, also when it was merged since: {', '.join(gone)}. See `git show COMMIT -- FILE` and bring its lines in again. When you mean to take it back, name that commit in your title")

def misnamed():
  """Begins a look of xtask/check/names.py at the tree of the landings, beside its build, and gives what tells the names and calls that are wrong there and not on main. One reached the window of a person two hours before anybody read the check that had found it. What main has already stops nobody, nor does a look that cannot run. It looks at the files that changed and at those that take names from them."""
  changed = must("git", "diff", "--name-only", "--no-renames", "main", "HEAD", "--", "*.py", "kits/*/kit.toml").split()
  if not changed or "xtask/check/names.py" in changed: return str  # another names.py has other rules, so what it finds is no fault of this landing
  look = lambda: subprocess.Popen([sys.executable, "-B", TREE / "xtask/check/names.py", "--json", *changed], cwd=TREE, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
  def heard(run):
    said = run.communicate()[0]
    try: return json.loads(said)
    except ValueError: print(f"the names were not looked at: {said.strip()[-600:]}", flush=True)
  run = look()
  def new():
    if not (after := heard(run)): return ""
    old = must("git", "ls-tree", "-r", "--name-only", "main", "--", *changed).split()
    if old: must("git", "checkout", "-q", "main", "--", *old)
    try: before = heard(look())
    finally: must("git", "reset", "-q", "--hard")
    if before is None: return ""
    bare, fresh = lambda row: re.sub(r":\d+:\d+:", ":", row), {*changed} - {*old}
    left = collections.Counter(bare(row) for row in before if row.split(":")[0] not in fresh); left.subtract(map(bare, after))
    return "\n".join(row for row in after if left[bare(row)] < 0)
  return new

PROGRAM = [TREE / "target/release/furb"]  # what goes to target/ready with the texts

def tried():
  """The furb of this very Rust that a try built in the last hour, or None. The second build of the same files was 147 of the 180 s of a landing. A Cargo.lock that is not as cargo writes it gets its build, which says so."""
  one, own = parts.shelved(TREE), TREE / "target/furb-tried"
  try: os.utime(one)  # so nobody takes it away as an old one meanwhile
  except FileNotFoundError: return None
  if ran("cargo", "metadata", "-q", "--locked", "--offline", "--format-version", "1")[0]: return None
  own.unlink(missing_ok=True); parts.cloned(one, own)
  return own

def built(names=None):
  """What is wrong with the tree of the landings: its build, or a name that main has right. names is a look at these names that began already."""
  names = names or misnamed()
  took = None if LANE == "text" else tried()
  PROGRAM[:] = [took or TREE / "target/release/furb"]
  code, out = (0, "") if LANE == "text" or took else ran("nice", "-n", "5", "cargo", "build", "-q", "--locked", "-j", "8", "--workspace", "--release")
  if code and "--locked" in out: return "nothing moved: Cargo.lock is not as cargo writes it for these crates. `cargo check` writes it: land it with them"
  if code: return f"nothing moved: it does not build\n{out.strip()[-6000:]}"
  return f"nothing moved: these names or calls are wrong, and on main they are not. `cargo xtask check names` tells them too\n{wrong[:3000]}" if (wrong := names()) else ""

def land(own="", draft="", brings=""):
  """Bring one commit of taken() into main with those that wait behind it: one build, one trial and one push serve all of them. Ten had stood in a line for up to 14 minutes. With none, main is built and tried once more, with what it lacks of `brings`."""
  lock = open(ROOT / f".git/{LANE}.lock", "w")  # until this program ends: what one landing built is what it moves main to
  step("commit"); atexit.register(took)
  if own: me = first(own, draft, lock)
  else: fcntl.flock(lock, fcntl.LOCK_EX)
  holds(HOLD); step("line")
  tree(TREE); base = must("git", "rev-parse", "HEAD")
  went, early = [], []  # each landing that goes along: its file in the line, whether it is a draft, its files and its commit. And the look at the names of the first one, which begins beside sound()
  if own:
    went, alone = [(me, bool(draft), added(own, draft, stands=lambda: early.append(misnamed())), own)], must("git", "rev-parse", "HEAD")
    if len({*must("git", "rev-parse", "main^{tree}", "HEAD^{tree}").split()}) == 1: return print("main holds it already")
    looks = time.monotonic()
    for one, commit, over in waiting():
      if one == me: continue
      if time.monotonic() - looks > ALONG: break  # so the length of the line never decides when main moves
      early.clear()  # the tree changes under it
      try: went.append((one, over, added(commit, over), commit))
      except SystemExit: pass  # it hears why in its own turn
  if brings:
    code, out = ran("git", "merge", "-q", "--no-edit", brings)
    if code:
      files = must("git", "diff", "--name-only", "--diff-filter=U")
      ran("git", "merge", "--abort")
      sys.exit(f"{brings} does not merge into main. Land its lines of these files first, as `git show {brings}:FILE` has them, then call this again:\n{files or out.strip()}")
    open_ = differ("diff", "--name-only", "--no-renames", "HEAD") | differ("ls-files", "-o", "--exclude-standard")
    if meets := differ("diff", "--name-only", "--no-renames", "main", must("git", "rev-parse", "HEAD")) & open_: sys.exit(f"nothing moved: these files of the main folder hold edits that did not land yet. Land them first, or ask who writes there: {' '.join(sorted(meets))}")
    sound("main")
  step("looks"); wrong = built(*early)
  while wrong and len(went) > 1:  # the fault may be of one behind it, who hears it in his own turn: of those whose files it names, else of the later half
    out = [row for row in went[1:] if any(name in wrong for name in row[2])] or went[-(len(went) // 2):]
    if time.monotonic() > UNTIL[0] - HOLD / 2: out = went[1:]
    stay = [row for row in went[1:] if row not in out]
    del went[1:]; must("git", "checkout", "-q", "-f", "--detach", alone)
    for one, over, _, commit in stay:
      try: went.append((one, over, added(commit, over), commit))
      except SystemExit: pass  # it stood on one that is out
    wrong = built()
  if wrong: sys.exit(wrong)
  step("build"); holds(REST, "had its build and held the line")  # its time begins anew: two were cut half a minute before main moved, and the build of ten minutes was lost for all who went along
  ready, builds, told = ROOT / "target/ready", ROOT / "target/builds", []
  def tell(text): told.append(text); print(text, flush=True)
  moves = open(ROOT / ".git/main.lock", "w"); fcntl.flock(moves, fcntl.LOCK_EX); step("wait for main")  # main and target/ready move under it alone, so a build of minutes holds up no text
  if must("git", "rev-parse", "main") != base:  # text landed beside this build, which read none of it
    if not own and ran("git", "merge", "-q", "--no-edit", "main")[0]: ran("git", "merge", "--abort"); sys.exit("nothing moved: main changed the same lines while this was built. Call it again")
    if own:
      must("git", "checkout", "-q", "-f", "--detach", "main")
      for one, over, _, commit in [went.pop(0) for _ in went[:]]:
        try: went.append((one, over, added(commit, over, True), commit))
        except SystemExit:
          if one == me: raise
  if drafts := {name for _, over, files, _ in went if over for name in files}: laid(drafts, puts=True)
  mine = {name for _, _, files, _ in went for name in files}
  before, now = must("git", "rev-parse", "main", "HEAD").split()
  if mine: must("git", "reset", "-q", now, "--", *mine, at=ROOT)  # the files stand there already, and what came into them since stays open
  must("git", "merge", "-q", "--ff-only", now, at=ROOT)
  step("main moves"); MOVED[:] = before[:9], now[:9], [round((time.time_ns() - int(one.stem.split("-")[0])) / 1e9, 1) for one, *_ in went] or [round((time.time_ns() - BEGAN) / 1e9, 1)]
  program = newest(ready, builds) if LANE == "text" else PROGRAM[0]
  moves.close()
  tell(f"main is {must('git', 'log', '-1', '--format=%h %s', now, at=ROOT)}")
  if len(went) > 1: tell("landed together:\n" + must("git", "log", "--reverse", "--format=  %h %s", f"{before}..{now}", at=ROOT))
  if own: me.rename(me.with_suffix(".leads"))  # those that it took along see by it that this one lives
  along = [one.with_suffix(f".by-{me.stem}") for one, *_ in went[1:]]
  for (one, *_), by in zip(went[1:], along):
    try: one.rename(by)
    except FileNotFoundError: pass  # its author ended it
  at = placed(program, builds) if program else None  # after main, which waits for no copy of files: a landing that ends here is tried again by the next one, as one that was cut in its trial
  step("placed")
  holds(REST, "was tried, with main moved already,"); lock.close()  # the next one goes on: from here on this one touches no file of TREE
  looks = looked(at, ready) if at else None
  push, until = begun("git", "-C", ROOT, "push", "-q", "origin", "main"), time.monotonic() + PUSH
  fault = looks(tell) if looks else ""
  step("trial")
  if not at: tell("target/ready stays, since no build has the program of this main yet: the next build takes these texts along")
  elif fault: tell(stays(at, ready, before, fault))
  else:
    with open(ROOT / ".git/main.lock", "w") as moves:
      fcntl.flock(moves, fcntl.LOCK_EX)
      if not ready.is_symlink() or ran("git", "merge-base", "--is-ancestor", ready.resolve().name, at.name, at=ROOT)[0] != 1: stand(at, ready)
      else: tell(f"target/ready is {ready.resolve().name} already, which holds this too")
  code, late = pushed(push, until, now); step("push")  # last, so a link that is still keeps no build from anybody
  if late: tell(late)
  for by in along: by.with_suffix(".tell").write_text(json.dumps([int(bool(code or fault)), "\n".join(told)])); by.with_suffix(".tell").rename(by.with_suffix(".done")); by.unlink(missing_ok=True)
  tidy(ready, builds); step("end")
  if code or fault: sys.exit(1)

def pushed(run, until, now):
  """How the push of main ended, and what is wrong with it. A link that is slow is no fault of this landing. What origin has and main lacks stops each push from then on, so somebody must bring it in."""
  code, said = heard(run, until)
  if not code: return 0, ""
  if not said.startswith("it took too long"):
    heard(begun("git", "-C", ROOT, "fetch", "-q", "origin", "main"), time.monotonic() + PUSH)
    if not ran("git", "merge-base", "--is-ancestor", now, "origin/main", at=ROOT)[0]: return 0, ""  # one that landed after it brought it along
    fails, lacks = ran("git", "log", "--format=  %h, %an: %s", "main..origin/main", at=ROOT)
    if lacks and not fails: return 1, f"main moved here, but origin takes no push until main holds these too:\n{lacks.rstrip()}\nBring them in: cargo xtask land origin/main"
  return 0, f"the push did not go, and the next landing brings it: {said}"

def newest(ready, builds):
  """The program of the newest build since which only texts changed, or None while main waits for one."""
  olds = sorted((one for one in builds.glob("*") if re.fullmatch("[0-9a-f]{9}", one.name)), key=lambda one: one.stat().st_mtime, reverse=True)
  for one in sorted(olds, key=lambda one: one != ready.resolve())[:6]:
    code, names = ran("git", "diff", "--name-only", "--no-renames", one.name, "HEAD")
    if not code and all(map(TEXT.match, names.splitlines())): return one / "furb"

def looked(at, ready):
  """Begins what is looked at in a build before others get it: whether its daemon, its window and an answer come, and its window beside the one of before. It gives what waits for them and says what is wrong."""
  last, check = ready.resolve() if ready.is_symlink() else None, at / "xtask/check"
  code, names = ran("git", "diff", "--name-only", "--no-renames", last.name, at.name) if last else (1, "")  # with no such commit any more all is looked at
  quiet = not code and all(map(QUIET.match, names.splitlines())) and filecmp.cmp(last / "furb", at / "furb", shallow=False)
  life = None if quiet else begun(sys.executable, "-B", check / "lives.py", at / "furb")
  judge = begun(sys.executable, "-B", check / "judged.py", at / "furb", last / "furb") if last and (code or re.search(r"(?m)^(crates/furb-window/|kits/[^/]+/window\.py$)", names)) else None
  def said_of(tell):
    end, fault = time.monotonic() + 75, ""  # for all of them together: one after the other they held a line for 300 s
    if life:
      code, said = heard(life, end)
      if code: fault = f"xtask/check/lives.py says of the new program that {said[-3000:]}"
    if judge:
      code, said = heard(judge, end)
      if code == 3 and not fault: fault = f"xtask/check/judged.py says of its window that {said[-3000:]}"
      else: tell(said if code in (0, 3) else f"the window was not judged: {said[-600:]}")
    return fault
  return said_of

def begun(*command, **env): return subprocess.Popen(command, text=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True, env={**os.environ, **env})

def heard(run, end):
  """How a trial ended and what it said. Past that moment it is ended with all that it began, and what it said until then stands."""
  try: said = run.communicate(timeout=max(1, end - time.monotonic()))[0].strip(); return run.returncode, said
  except subprocess.TimeoutExpired: pass
  try: os.killpg(run.pid, 9)
  except OSError: pass
  try: said = run.communicate(timeout=5)[0]
  except subprocess.TimeoutExpired: said = ""  # what left its group still holds the pipe
  return 1, f"it took too long. {said.strip()}"

def placed(built, builds):
  """The folder of target/builds with this program and the texts of its commit."""
  new, at = builds / f"new.{LANE}", builds / must("git", "rev-parse", "--short=9", "HEAD")
  if not at.exists():
    must("rm", "-rf", new)
    new.mkdir(parents=True)
    last, lock = builds.with_name("ready").resolve(), "crates/furb-agent/interpreter/interpreter.lock"
    same = (last / lock).exists() and filecmp.cmp(last / "furb", built, shallow=False)  # cargo links anew what comes out the same
    must("cp", "-cp", last / "furb" if same else built, new / "furb")  # what is open knows another program by its size and its time, and then begins again. Texts alone it reads where it stands
    for name in ("kits", "crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-window/widgets", "xtask/check"): (new / name).parent.mkdir(parents=True, exist_ok=True); parts.cloned(TREE / name, new / name)
    for name, goes in {"text": "furb-agent/text", "interpreter": "furb-agent/interpreter", "window": "furb-window/widgets"}.items(): (new / name).symlink_to(f"crates/{goes}")  # where a furb from before 24 December 2026 looks, when its session opens again
    (new / "snapshots").mkdir()  # so its first memories go with it: 270 of them, 5 GB, stood in the home after two days
    if same and (last / lock).read_bytes() != (new / lock).read_bytes(): (new / "furb").touch()  # a process keeps the interpreter that it began with
    new.rename(at)
  return at

def stays(at, ready, before, fault):
  """Leave target/ready on the last build that lived, and say whose this one is."""
  last = ready.resolve().name if ready.is_symlink() else before
  if last != at.name: clear([at])
  return f"main moved, and target/ready stays on {last[:9]}: {fault}\nNo build reaches the others until the owner of the first of these that breaks it repairs that. `land.py main` tries once more:\n" + must("git", "log", "--first-parent", "--reverse", "--format=  %h %an: %s", f"{last}..{at.name}")

def stand(at, ready):
  """Let target/ready name that folder, by one rename. So no edit in a tree reaches a furb that runs, and one that began on the build of before keeps that whole."""
  builds = at.parent
  if ready.is_dir() and not ready.is_symlink(): ready.rename(builds / "before")  # a folder until furb put the texts there too
  link = ready.with_name("ready.new")
  link.unlink(missing_ok=True)
  link.symlink_to(f"builds/{at.name}")
  link.replace(ready)

def tidy(ready, builds):
  """Takes away the builds of before but two, for who read the name a moment ago, and those that a landing can still try. One at a time, and nobody waits for it."""
  with open(ROOT / ".git/tidy.lock", "w") as lock:
    try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError: return
    if builds.exists(): clear(sorted((one for one in builds.iterdir() if one != ready.resolve() and time.time() - one.stat().st_mtime > REST), key=lambda one: one.stat().st_mtime)[:-2])

def clear(olds):
  """Take away each of these builds that nobody needs. No other line deletes one."""
  # A session goes on with the furb that its note names and, when that one fails, back to the one before, which the note names too. Its commands reach furb by its .build.
  homes = {pathlib.Path.home() / ".furb", pathlib.Path(os.environ.get("FURB_HOME") or "/none")}
  needed = "\n".join([*(note.read_text() for home in homes for note in home.glob("sessions/*/build.json")), *(os.path.realpath(texts) for home in homes for texts in home.glob("sessions/*/.build"))])
  if not (olds := [old for old in olds if str(old) not in needed]): return
  runs = programs()
  for old in olds:
    if file(old / "furb") not in runs:
      gone = old.with_name(f".gone-{old.name}")
      old.rename(gone)  # in one step, since who reads a folder that goes file by file turns off the kits that are gone already
      must("rm", "-rf", gone)

def main():
  words = sys.argv[1:]
  at, draft = words.index("--over") if "--over" in words[:-1] else len(words), ""
  if words[at:]: draft = words[at + 1]
  names = [word for word in words[:at] + words[at + 2:] if word[:2] != "--"]
  if must("git", "branch", "--show-current", at=ROOT) != "main": sys.exit(f"{ROOT} does not stand on main. All work and each landing stands in the main folder, on main")
  if words == ["main"]: return land()
  if words == ["origin/main"]: must("git", "fetch", "-q", "origin", "main", at=ROOT); return land(brings=words[0])
  if not names or names != words[:at] + words[at + 2:] or " " not in names[0] or not (names[1:] or draft): sys.exit(__doc__)
  own = taken(names[0], names[1:], draft)
  if fat := fattens(f"{own}^", own): sys.exit(fat)  # this and the next before the line, where one stood for 12 minutes to hear it
  if long := [*swells(f"{own}^", own)]: sys.exit(f"nothing moved: {'. '.join(long)}")
  lane = "text" if all(map(TEXT.match, differ("diff", "--name-only", "--no-renames", f"{own}^", own))) else "land"
  if lane != LANE: os.environ["LAND_LANE"] = lane; os.execv(sys.executable, [sys.executable, "-B", __file__, *sys.argv[1:]])
  land(own, draft)

if __name__ == "__main__": main()


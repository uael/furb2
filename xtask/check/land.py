"""land.py 'TITLE' [--now='WHAT A PERSON CANNOT DO'] PATH... | 'TITLE' --over FOLDER | origin/main | main: the one way into main. It commits these paths of the main folder as they stand at this moment and lands them, and nothing else that is open there: so all who write share that folder. Of `src/a.rs:12-20` it takes only the open changes at these lines, while another has open lines there. With --over it lands the files of a folder of yours, each at its path: merged into main of now by three ways, and the open lines of others in those files stay.

main moves within seconds, once git and a look at its names found no fault, and no landing waits for another one. Only Rust that no try built in the last hour is asked before that whether it compiles, by `cargo check`. A conflict, a wrong name or a build that fails moves nothing, and says where. All checks play at GitHub after the push.

Then a program that nobody waits for brings the main of now to target/ready of the main folder, for all that landed until then, by one build: the newest that lives, and whole at each moment. It moves once in 30 minutes, since each move stops the session of a person, and at once for a landing with --now, which is for a build that mends what stops people. When its daemon, its window or an answer does not come (xtask/check/lives.py), or its window is slower on the session of this folder than the one before (xtask/check/judged.py), target/ready stays on the build of before. .git/ready.json holds the fault and its owners.

No branch lands, since all work stands in one folder. `origin/main` brings in what origin has and main lacks, and `main` tries the main of now once more and waits for the verdict."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb]  # no check: a person or a program calls it
# ///
import atexit, collections, faulthandler, fcntl, filecmp, fnmatch, functools, io, itertools, json, os, pathlib, re, subprocess, sys, tempfile, threading, time, tomllib
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
import lines, parts, public
from after import below, file, listed, programs
os.environ["FURB_FIRST"] = "1"  # all others wait for a landing, so it and what it starts do not stand behind the checks: at a load of 260 each call of git took half as long again there
from kills import TMP

QUIET = re.compile(r"crates/furb-client/widgets/|kits/[^/]+/window\.py$|xtask/|docs/|\.agents/|\.github/|(.*/)?(AGENTS|README)\.md$")  # what keeps no daemon from its start when it is wrong
ROOT = pathlib.Path(__file__).resolve().parents[2]
TREE, CHECK, READY = TMP / "furb-v2-land", TMP / "furb-v2-check", TMP / "furb-v2-ready"  # where one trial at a time builds, where one landing at a time asks whether its Rust compiles, and whence a trial takes the texts of target/ready
BY = os.environ.get("FURB_BY", "").partition("@")[0]  # the agent who lands, as furb names him to what it starts

def ran(*command, at=ROOT, **env):
  """The exit code and the output of a command. While another git holds the index of a folder that many use, it waits for a minute."""
  began = time.monotonic()
  while True:
    got = subprocess.run(command, cwd=at, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env={**os.environ, **env})
    if not got.returncode or not re.search("index.lock': File exists|temporary file: Invalid argument", got.stdout) or time.monotonic() - began > 60: break
    freed(); time.sleep(0.1)
  CALLS.append((round(time.monotonic() - began, 1), " ".join(map(str, command))[:80]))
  return got.returncode, got.stdout

def freed():
  """Takes away the lock of the index that a git left when it was killed, since no git does. One held main for 28 minutes with 40 landings behind it. A git that lives has the empty file open."""
  one = ROOT / ".git/index.lock"
  if one.exists() and time.time() - one.stat().st_mtime > DEAD and (lock := grabs("freed")):
    with lock:
      if one.exists() and time.time() - one.stat().st_mtime > DEAD and not one.stat().st_size and not subprocess.run(["lsof", "-t", one], stdout=subprocess.PIPE).stdout.strip(): one.unlink(); print("took away .git/index.lock, which a git that was killed had left", flush=True)

def must(*command, at=ROOT, **env):
  code, out = ran(*command, at=at, **env)
  if code: sys.exit(f"{' '.join(map(str, command))}: {out.strip()}")
  return out.strip()

def head():
  """The commit of main, with no git where one can do without: at a load of 270 each call took a second, and all who land wait for those that one makes while it moves main."""
  one = ROOT / ".git/refs/heads/main"
  return one.read_text().strip() if one.exists() else must("git", "rev-parse", "main")

def grabs(name, what=""):
  """The lock .git/NAME.lock, which ends with this program or once it is closed, or None while another holds it. With what it says for what it waits, and gets it in its turn: one that only asked again and again stood for ten minutes behind all who came later."""
  lock = open(ROOT / f".git/{name}.lock", "a")
  try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB); return lock
  except BlockingIOError:
    if not what: return lock.close()
  print(f"waits for {what}", flush=True)
  fcntl.flock(lock, fcntl.LOCK_EX); return lock

def taken(title, paths, draft=""):
  """A commit on main of now that holds these paths as they stand in the main folder and the files of a draft, and nothing else. It touches no file and no index there."""
  names = [os.path.relpath(path, ROOT) for path in paths]
  if away := [path for path, name in zip(paths, names) if name.split("/")[0] in ("..", ".")]: sys.exit(f"{away[0]} is no path below {ROOT}: name each path that you changed there. What stands in another folder lands by --over")
  with tempfile.TemporaryDirectory() as own:
    env, base = {"GIT_INDEX_FILE": f"{own}/index"}, head()
    must("git", "read-tree", base, **env)
    if names: parts.put(names, ROOT, {**os.environ, **env})
    if draft: parts.over(draft, ROOT, {**os.environ, **env})
    tree = must("git", "write-tree", **env)
  if tree == must("git", "rev-parse", f"{base}^{{tree}}"): sys.exit("nothing to land: main holds these paths as they stand")
  return must("git", "commit-tree", tree, "-p", base, "-m", title)

def hunks(patch):
  """What each hunk of a patch with no lines around it takes out of its file and brings into it, by the name of the file."""
  files = (each.partition("\n") for each in re.split(r"(?m)^diff --git a/.* b/", patch)[1:])
  return {name: [tuple("\n".join(row[1:] for row in hunk.split("\n") if row[:1] == sign) for sign in "-+") for hunk in re.split(r"(?m)^@@ .*$", body)[1:]] for name, _, body in files}

def takes_back(base, now):
  """Each commit of the last day that this one undoes in a file, as a copy from before it does, also once somebody merged that copy: it puts back each hunk of it, or takes out all of its lines while what they replaced stands again. In 900 landings some 15 were so, and one of them by mistake took out three changes of others."""
  mine = hunks(must("git", "diff", "-U0", "--diff-filter=M", "--no-renames", base, now))
  if not mine: return
  text = lambda one: {row.strip() for row in ran("git", "show", f"{one[0]}:{one[1]}")[1].splitlines()}
  names = [name for name, own in mine.items() if any(gone.strip() for gone, _ in own)]  # one that loses no line puts nothing back
  with ThreadPoolExecutor(8) as pool:
    # One call for all files: one for each commit and each file took 16 minutes for a line of 21 landings
    past = pool.submit(must, "git", "log", "--first-parent", "--since=1.day", "-p", "-U0", "--no-renames", "--format=%x00%h", base, "--", *mine)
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

def fattens(before, now):
  """What to say when these commits add more lines that ship than they take out, of Rust or of the Python outside of the kits, and the tree then stands above the wall of lines.py. What main held before gives no room: while it did, for three hours, main stood at 15,692 of 15,600 lines, and only a check that stops nobody said so."""
  def ships(commit, name): code, text = ran("git", "show", f"{commit}:{name}"); return {} if code else lines.ships(name, text)
  counted, came = ("--", "crates/*.rs", "crates/*.py"), {kind: {} for kind in lines.ALLOWED}
  for name in must("git", "diff", "--name-only", "--no-renames", before, now, *counted).splitlines():
    was, new = ships(before, name), ships(now, name)
    for kind in {*was, *new}: came[kind][name] = new.get(kind, 0) - was.get(kind, 0)
  more = {kind: sum(files.values()) for kind, files in came.items() if sum(files.values()) > 0}
  whole = lines.held(now, ROOT) if more else {}
  for kind, n in more.items():
    free = lines.ALLOWED[kind] - whole[kind]
    if free < 0: return f"nothing moved: this adds {n} lines of {kind} that ship, and then main holds {whole[kind]:,}, where the owner allows {lines.ALLOWED[kind]:,}. {max(0, free + n):,} stood free. Find the simpler idea that needs fewer, take out as many with this, or wait for a cut that lands: {', '.join(f'{name} {n:+}' for name, n in sorted(came[kind].items(), key=lambda one: -one[1]) if n)}"
  return ""

def owes(before, one):
  """What to say to who broke a check that is red on main, by the note that suite.py keeps, when he lands something else than its repair: a red check that stopped nobody stayed red, and new ones hid behind it. `Mends: NAME` in the body lets a repair pass, that of somebody else too, and frees who broke it until a run that holds this repair is red again. An agent and one that it copied from itself, as window and window-rest, are one here, since a copy ends and its fault stays. Two copies are not."""
  note = ROOT / ".git/cloud/suite.json"; red = json.loads(note.read_text()).get("owes", {}) if BY and note.exists() else {}
  mine = lambda who: who == BY or who.startswith(f"{BY}-") or BY.startswith(f"{who}-")
  mends = lambda text: {name for row in re.findall(r"(?m)^Mends: (.+)$", text) for name in re.findall(r"[\w-]+", row)}
  if mends(must("git", "log", "-1", "--format=%B", one)) & {*red}: return ""
  for name, row in red.items():
    if not row["made"] or not any(map(mine, row["who"])) or name in mends(ran("git", "log", "--format=%B", f"{row['sha']}..{before}")[1]): continue
    return f"nothing moved: the check `{name}` is red on main, and by its fault you broke it: {row['fault']}\nIts repair comes before anything else of yours: land it with a line `Mends: {name}` below the title. See the fault here: `cargo xtask try main -- cargo xtask check {name}`, and at GitHub: `cargo xtask try main --cloud -- 'cargo xtask check {name}'`. When a commit of somebody else broke it, `uv run -q --no-project xtask/check/suite.py gives {name} WHO` hands it to him, with your reason in a word to him"

def torn(base, now):
  """Each file into which this one brings the marks of a conflict that nobody settled."""
  name, found = "", {}
  for row in must("git", "diff", "-U0", "--no-renames", base, now).splitlines():
    if row[:6] == "+++ b/": name = row[6:]
    elif re.match(r"\+(<{7}|>{7}) ", row): found[name] = row[1:]
  return [f"{name} ({row})" for name, row in found.items()]

def unheld(before, now):
  """Each law of lessons.toml whose line these commits take away or name anew, though no place there holds it. The checks said so an hour after a landing, for six laws at once, and each fault could come back unseen until then. A seventh had quoted `> most` from its first landing on, where the code said `<= most`."""
  gone = "\n".join(row[1:] for row in must("git", "diff", "-U0", "--no-renames", before, now, "--", ".", ":!xtask/check/lessons.toml").splitlines() if row[:1] == "-")
  def laws(one):
    if isinstance(one, dict) and "line" in one: yield one
    else:
      for part in one.values() if isinstance(one, dict) else one if isinstance(one, list) else (): yield from laws(part)
  def at(commit): code, text = ran("git", "show", f"{commit}:xtask/check/lessons.toml"); return [] if code else [*laws(tomllib.loads(text))]
  known = {(law["at"], law["line"]) for law in at(before)}
  return [f"{law['line']!r} in {law['at']} ({law['law']})" for law in at(now) if (law["line"] in gone or (law["at"], law["line"]) not in known) and ran("git", "grep", "-qF", "-e", law["line"], now, "--", law["at"])[0] == 1]

def differ(*what): return {name for name in must("git", what[0], "-z", *what[1:]).split("\0") if name}

def laid(now, puts=False):
  """What stands at the paths of a draft in the main folder once this commit of it has landed: its lines, and those that others have open there. Where both changed the same lines nothing moves. With puts it is written there file by file, each read again right before its replace, since others save meanwhile."""
  rows = must("git", "diff", "--raw", "--no-abbrev", "--no-renames", "--diff-filter=AM", "-z", f"{now}^", now).split("\0")
  files = {name: row.split() for row, name in zip(rows[::2], rows[1::2])}
  held = io.BytesIO(subprocess.run(["git", "cat-file", "--batch"], cwd=ROOT, input="".join(f"{row[2]}\n{row[3]}\n" for row in files.values()).encode(), stdout=subprocess.PIPE, check=True).stdout)  # one git for all of them: one for each took up to 3 s at a load of 300
  def blob(): row = held.readline().split(); return None if row[-1] == b"missing" else held.read(int(row[-1]) + 1)[:-1]
  texts = {name: (blob(), blob()) for name in files}  # before this commit and with it
  def open_(name): return (ROOT / name).read_bytes() if (ROOT / name).exists() else None
  def both(name, stands): old, lands = texts[name]; return lands if stands == old else parts.merged(stands, old or b"", lands)
  here = [name for name in files if texts[name][0] is None or (ROOT / name).exists()]  # another took the rest away, and that stays open
  if meets := [name for name in here if both(name, open_(name)) is None]: sys.exit(f"nothing moved: others have open edits at the same lines of {' '.join(meets)}. Ask who writes there to land first, then land again")
  for name in here if puts else ():
    one = ROOT / name; one.parent.mkdir(parents=True, exist_ok=True); new = one.with_name(f".{one.name}.new")
    for _ in range(100):
      stands = open_(name); text = None if stands is None and texts[name][0] is not None else both(name, stands)
      if text is None: break
      new.write_bytes(text); new.chmod(int(files[name][1][-3:], 8))
      if open_(name) == stands: new.replace(one); break
    if text is None or new.exists(): new.unlink(missing_ok=True); print(f"{name} stays as another saved it this moment, at the lines that land too: `git show main:{name}` has those of main", flush=True)

LOOK = 60  # seconds for a look at the names. It takes 5, and one that waited for 300 held main for all
PUSH = 30  # seconds for a push from its begin, and for the look at what refused it
DEAD = 120  # seconds after which an empty lock of the index that no process has open is one that a killed git left
HOLD, REST = 600, 240  # seconds that a landing may build, and that it may take to try a build, while others wait for either
UNTIL = []
CALLS = []  # each command that it started, by its seconds
STEPS = [("", time.monotonic())]  # each step of this landing by the moment at which it ended
BEGAN, MOVED = time.time_ns(), []  # when this command began, and what xtask/check/landed.py judges: main before and after, with the seconds from the command until main moved

def step(name): STEPS.append((name, time.monotonic()))

def took():
  """Says what each step of a landing took and keeps it in .git/took, so the slowest one is known and not guessed."""
  each = [(name, round(at - before, 1)) for (_, before), (name, at) in zip(STEPS, STEPS[1:])]
  print("It took " + ", ".join(f"{name} {seconds:.0f} s" for name, seconds in each), flush=True)
  with open(ROOT / ".git/took", "a") as note: note.write(json.dumps([round(time.time()), round(os.getloadavg()[0]), each, len(CALLS), sorted(CALLS, reverse=True)[:6], MOVED]) + "\n")

def holds(seconds, what=""):
  """Lets this landing hold for so many seconds from now what others wait for. Past them it ends with all that it began, and the next one goes on: 28 once stood for 37 minutes behind a look that had no bound."""
  begins = not UNTIL
  UNTIL[:] = [time.monotonic() + seconds, f"{what} for {seconds} s"]
  if begins: threading.Thread(target=ends, daemon=True).start()

def ends():
  while time.monotonic() < UNTIL[0]: time.sleep(0.2)
  with open(ROOT / ".git/held", "a+") as note:  # whoever owns the tools finds here where each one stood
    began = note.tell()
    print(f"{time.strftime('%F %T')} this landing {UNTIL[1]}, so it ended and the next one goes on. {'main has moved, and the next landing brings it to the others, or `cargo xtask land main` does' if MOVED else 'Nothing moved. What it built stays, so land again'}. It stood at:", file=note, flush=True)
    faulthandler.dump_traceback(note)
    note.seek(began); print(note.read(), flush=True)
  for pid in below(listed(), {os.getpid()}) - {os.getpid()}:
    try: os.kill(pid, 15)  # git takes its lock away at this one
    except ProcessLookupError: pass
  os._exit(1)

@functools.cache
def made(own): return must("git", "log", "-1", "--format=%P%x00%B", own).split("\0")

def joined(own, on, brings=False):
  """The commit that brings this one onto that main: itself when it was made there, as most are. A SystemExit names the files in which both changed the same lines."""
  if not brings and on == made(own)[0]: return own
  code, out = ran("git", "merge-tree", "--write-tree", "--name-only", "--no-messages", *[f"--merge-base={own}^"] * (not brings), on, own)
  if code: sys.exit(f"nothing moved: origin/main does not merge into main. Land its lines of these files first, as `git show origin/main:FILE` has them, then call this again: {' '.join(out.split()[1:])}" if brings else f"nothing moved: main changed the same lines meanwhile, in {' '.join(out.split()[1:])}")
  return must("git", "commit-tree", out.strip(), "-p", on, *["-p", own] * brings, "-m", "Merge remote-tracking branch 'origin/main'" if brings else made(own)[1])

def swells(before, now):
  """What these commits make longer than it may be, or longer still: a file, or the whole repository."""
  for name in must("git", "diff", "--name-only", "--no-renames", "--diff-filter=AM", before, now, "--", *(f":(glob)**/{one}" for one in lines.TEXTS)).splitlines():
    most, (gone, old), (_, text) = next(most for one, most in lines.TEXTS.items() if name.endswith(one)), *(ran("git", "show", f"{at}:{name}") for at in (before, now))
    was, new = 0 if gone else len(old), len(text)
    if new > max(was, most): yield f"{name} has {new // 4:,} tokens and may hold {most // 4:,}: take out as much as you add"
  was, new = (sum(int(row.split()[3]) for row in must("git", "ls-tree", "-r", "-l", at).splitlines() if not row.endswith(lines.NO_TEXT)) / lines.BYTES for at in (before, now))
  if new > max(was, lines.WHOLE): yield f"the repository has {new:,.0f} tokens and may hold {lines.WHOLE:,}: take out as much as you add"

def sound(one):
  """Refuses a commit for what no build would tell. Its looks touch nothing that others use and go side by side: one after the other, 11 to 25 calls of git took up to 9 s on a busy machine."""
  before = f"{one}^"
  with ThreadPoolExecutor(8) as pool:
    names, texts, shown = pool.submit(misnamed, one), pool.submit(judged, one), pool.submit(public.faults, ROOT, f"{before}..{one}")
    long, laws = pool.submit(lambda: [*swells(before, one)]), pool.submit(unheld, before, one)
    owed, fat, marks, said, undone = pool.submit(owes, before, one), pool.submit(fattens, before, one), pool.submit(torn, before, one), pool.submit(must, "git", "log", "--format=%B", f"{before}..{one}"), pool.submit(lambda: [*takes_back(before, one)])
  if shown := shown.result(): sys.exit(f"nothing moved: {public.refusal(shown)}")
  if owed := owed.result(): sys.exit(owed)
  if fat := fat.result(): sys.exit(fat)
  if long := long.result(): sys.exit(f"nothing moved: {'. '.join(long)}")
  if laws := laws.result(): sys.exit(f"nothing moved: xtask/check/lessons.toml rests a law on a line that stands nowhere there with this, so its fault could come back unseen: {'; '.join(laws)}. Name there the line that holds it, or bring it back, and land that file with this")
  if marks := marks.result(): sys.exit(f"nothing moved: the marks of a conflict that nobody settled stand in {', '.join(marks)}")
  if gone := [f"{name} ({old} {must('git', 'log', '-1', '--format=%s', old)})" for name, old in undone.result() if old not in said.result()]: sys.exit(f"nothing moved: this undoes in a file what a commit of the last day changed there, as a copy from before that commit does, also when it was merged since: {', '.join(gone)}. See `git show COMMIT -- FILE` and bring its lines in again. When you mean to take it back, name that commit in your title")
  if wrong := texts.result(): sys.exit(f"nothing moved: a check of texts holds on main and not with this\n{wrong}")
  if wrong := names.result(): sys.exit(f"nothing moved: these names or calls are wrong, and on main they are not. `cargo xtask check names` tells them too\n{wrong[:3000]}")

def spare():
  """A copy of the repository that no other landing uses meanwhile, and its lock."""
  return next((TMP / f"furb-v2-names-{n}", lock) for n in itertools.count() if (lock := grabs(f"names-{n}")))

def judged(one):
  """What the checks of texts say of this commit that they did not say before it. Those play here whose head names in `lands` a file that this commit brings, each within a second or two, and each kit plays its own scenes. A check that is red before it too refuses only a fault that it did not name then, or one red line hides all that come after it. Two landings that each added a line to one story, both right alone, left main red until a machine far away had told it."""
  changed, asked = must("git", "diff", "--name-only", "--no-renames", "--diff-filter=d", f"{one}^", one).splitlines(), {}
  for own in pathlib.Path(__file__).parent.glob("*.py"):
    head = re.search(r"(?ms)^# /// script$(.*?)^# ///$", own.read_text())
    if head and "\n# lands = " in head[1]:
      for name, needs in tomllib.loads(re.sub(r"(?m)^#", "", head[1]))["tool"]["furb"].items():
        if any(fnmatch.fnmatchcase(path, place) for path in changed for place in needs.get("lands", [])): asked[name] = [own.name, *needs.get("args", [])]
  asked |= {f"kit:{kit}": ["kit.py", kit, "--scenes"] for path in changed if (kit := (re.fullmatch(r"kits/([^/]+)/(?:agent|check)\.py", path) or [0, ""])[1])}
  if not asked: return ""
  at, lock = spare(); now, old = must("git", "rev-parse", one, f"{one}^").split()
  def red(commit, names):
    parts.detached(at, commit, ROOT)
    runs, end = {name: begun("uv", "run", "-q", "--no-project", at / "xtask/check" / asked[name][0], *asked[name][1:]) for name in names}, time.monotonic() + LOOK
    return {name: said for name, run in runs.items() for code, said in [heard(run, end)] if code}
  after = red(now, asked); before = red(old, after) if after else {}; lock.close()
  for name, said in after.items():
    if said.startswith("it took too long"): print(f"{name} was not played: {said[-600:]}", flush=True)
  bare = lambda said: {re.sub(r"\d+", "", line) for line in said.splitlines()}
  return "\n".join(f"{name}: {said[:3000]}" for name, said in after.items() if (name not in before or bare(said) - bare(before[name])) and not said.startswith("it took too long"))

def misnamed(one):
  """The names and calls that are wrong in this commit and not in the one before it, by a look of xtask/check/names.py at the files that changed and at those that take names from them. One reached the window of a person two hours before anybody read the check that had found it. What main has already stops nobody, nor does a look that cannot run."""
  changed = must("git", "diff", "--name-only", "--no-renames", f"{one}^", one, "--", "*.py", "kits/*/kit.toml").split()
  if not changed or "xtask/check/names.py" in changed: return ""  # another names.py has other rules, so what it finds is no fault of this landing
  at, lock = spare()
  def look(commit):
    parts.detached(at, commit, ROOT)
    said = heard(begun(sys.executable, "-B", at / "xtask/check/names.py", "--json", *changed), time.monotonic() + LOOK)[1]
    try: return json.loads(said)
    except ValueError: print(f"the names were not looked at: {said.strip()[-600:]}", flush=True)
  now, old = must("git", "rev-parse", one, f"{one}^").split()
  if not (after := look(now)) or (before := look(old)) is None: return ""
  lock.close()
  bare = lambda row: re.sub(r":\d+:\d+:", ":", row)
  left = collections.Counter(map(bare, before)); left.subtract(map(bare, after))
  return "\n".join(row for row in after if left[bare(row)] < 0)

def compiled(at, anew=False, whole=True):
  """The furb of the Rust of a commit, or what is wrong with its build. One that a try or a landing built in the last hour lies in .tmp/furbs: the second build of the same files was 147 of the 180 s of a landing. at() names the commit, again each time that main moves while this waits. anew asks cargo itself, for a Cargo.lock that is not as it writes it. With whole=False it only says whether it compiles, in a tree of its own, which is all that a landing has to know: each once built a whole furb behind the others, 1,084 s in the middle, for a main that nobody then had."""
  tree, how = (TREE, ["build", "--release"]) if whole else (CHECK, ["check"])
  lock, over, seen, main = [], [], None, ROOT / ".git/refs/heads/main"
  def turn():  # who asked first gets it first: one that only asked again and again stood 63 minutes behind all who came later
    lock.append(got := grabs("land" if whole else "check", "the build of another landing"))
    if over: got.close()
  waits = threading.Thread(target=turn, daemon=True)
  while True:
    if seen != (seen := main.stat().st_mtime_ns if main.exists() else 0): one = TMP / "furbs" / parts.rust(ROOT, commit := at())
    if one.exists() and not anew: os.utime(one); over.append(1); [got.close() for got in lock]; return one, ""  # so nobody takes it away as an old one meanwhile
    if lock: break
    if not waits.ident: waits.start()
    waits.join(0.1)
  holds(HOLD, "built"); new = not tree.exists()
  parts.detached(tree, commit, ROOT)  # a build can have written a file here, such as a lock that nobody landed
  if new and whole: parts.cloned(ROOT / "target", TREE / "target")
  code, out = ran("nice", "-n", "5", "cargo", *how, "-q", "--locked", "-j", "8", "--workspace", at=tree)
  holds(float("inf"))
  if whole and not code: one.parent.mkdir(exist_ok=True); mine = one.with_name(f"{one.name}.{os.getpid()}"); parts.cloned(TREE / "target/release/furb", mine); mine.replace(one)
  lock[0].close()
  if code and "--locked" in out: return None, "Cargo.lock is not as cargo writes it for these crates. `cargo check` writes it: land it with them"
  return (None, f"it does not build\n{out.strip()[-6000:]}") if code else (one, "")

def moves(own, brings, draft):
  """Moves main to this commit in the second for which it holds main.lock, and gives main before and after. What it refuses moved nothing."""
  lock = grabs("main", "the landing that moves main now"); step("wait for main"); holds(REST, "held main")
  before = head(); now = joined(own, before, brings)
  if not brings and not (names := differ("diff", "--name-only", "--no-renames", before, now)): print("main holds it already"); sys.exit()
  if draft: laid(now, puts=True)
  if brings: code, out = ran("git", "merge", "-q", "--ff-only", now)
  else:  # the files stand there already, and what came into them since stays open. A merge looks at each file of the folder again, 30 s at a load of 300
    must("git", "reset", "-q", "--no-refresh", now, "--", *names)
    code, out = ran("git", "update-ref", "-m", f"land {BY}".strip(), "refs/heads/main", now, before)
  if code: sys.exit(f"nothing moved: these files of the main folder hold edits that did not land yet. Land them first, or ask who writes there:\n{out.strip()}")
  lock.close(); holds(float("inf"))
  return before, now

def land(own, brings=False, draft=False, urgent=False):
  """Brings one commit into main, and begins what brings that main to who uses furb."""
  atexit.register(took); step("commit")
  one = joined(own, head(), brings); sound(one); step("looks")
  def fits():
    now = joined(own, head(), brings)
    if draft: laid(now)
    return now
  if rust := differ("diff", "--name-only", "--no-renames", f"{one}^", one, "--", *parts.RUST):
    _, fault = compiled(fits, anew=any(name.endswith(("Cargo.toml", "Cargo.lock")) for name in rust), whole=False); step("build")
    if fault: sys.exit(f"nothing moved: {fault}")
  before, now = moves(own, brings, draft); step("main moves")
  MOVED[:] = before[:9], now[:9], [round((time.time_ns() - BEGAN) / 1e9, 1)]
  print(f"main is {must('git', 'log', '-1', '--format=%h %s', now)}", flush=True)
  push, until = begun("git", "-C", ROOT, "push", "-q", "origin", "main"), time.monotonic() + PUSH
  if urgent: NOW.write_text(now)
  subprocess.Popen([sys.executable, "-B", __file__, "follow"], stdin=subprocess.DEVNULL, stdout=open(ROOT / ".git/followed", "a"), stderr=subprocess.STDOUT, start_new_session=True)
  print("target/ready takes it once it held real sessions, " + ("now" if urgent or again() < time.time() else f"from {time.strftime('%H:%M', time.localtime(again()))} on") + ". A fault there goes to who broke it", flush=True)
  code, late = pushed(push, until, now); step("push")  # last, so a link that is still keeps no build from anybody
  if late: print(late)
  if code: sys.exit(1)

NOTE = ROOT / ".git/ready.json"  # which main was tried last, whether it has a fault that the one before had not, and what all hear of it
NOW = ROOT / ".git/ready.now"  # the last commit that mends what stops people: target/ready takes it at once
LOOSE = 3000  # objects of git in files of their own, above which they are packed
EACH = 1800  # seconds between two moves of target/ready: each stops the session in which a person works for up to a minute

def tried(): return json.loads(NOTE.read_text()) if NOTE.exists() else {"main": "", "fault": False}

def again():
  """The moment from which target/ready may move again."""
  try: return (ROOT / "target/ready").lstat().st_mtime + EACH
  except FileNotFoundError: return 0

@functools.cache
def lacks(main, commit): return bool(ran("git", "merge-base", "--is-ancestor", commit, main)[0])

def follow():
  """Brings main to target/ready until that one is tried. Who finds another at it ends, since that one looks again after it let the lock go. All that comes meanwhile is one trial."""
  while tried()["main"] != head() and (lock := grabs("ready")):
    while time.time() < again() and not (NOW.exists() and lacks(tried()["main"], NOW.read_text())): time.sleep(1)
    if tried()["main"] != head(): trial(); tidies()
    lock.close()

def trial():
  """Tries the main of now as a program of its own: one that hangs or breaks is a fault that is told too."""
  now = head(); code, said = ran(sys.executable, "-B", __file__, "tries", now)
  if code: noted(now, f"the trial broke: {said[-3000:]}", [])

def tries(now):
  """Brings that main to target/ready once it lives, and notes how that ended."""
  ready, builds, said = ROOT / "target/ready", ROOT / "target/builds", []
  last = ready.resolve() if ready.is_symlink() else None
  same = last and not ran("git", "diff", "--quiet", last.name, now, "--", *parts.RUST)[0]
  program, fault = (last / "furb", "") if same else compiled(lambda: now)
  holds(REST, "tried a build"); step("program")
  if program:
    at = placed(program, builds, now); step("placed")
    fault = looked(at, last, said.append)
    if not fault: stand(at, ready); said.append(f"target/ready is {at.name}")
  noted(now, fault, said)

def noted(now, fault, said):
  """Notes what became of that main. Its fault is a new one when the main before it had none."""
  ready = ROOT / "target/ready"; last = ready.resolve() if ready.is_symlink() else None
  if fault: said.append(f"target/ready stays on {last.name if last else 'nothing'}: {fault}\nNo build reaches the others until the owner of the first of these that breaks it repairs that. `cargo xtask land main` tries once more:\n" + must("git", "log", "--first-parent", "--reverse", "--format=  %h %an: %s", *[f"{last.name}..{now}"] if last else ["-1", now]))
  note = {"main": now, "fault": bool(fault), "fresh": bool(fault) and not tried()["fault"], "said": "\n".join(filter(None, said))}
  new = NOTE.with_suffix(".new"); new.write_text(json.dumps(note)); new.replace(NOTE)

def pushed(run, until, now):
  """How the push of main ended, and what is wrong with it. A link that is slow is no fault of this landing. What origin has and main lacks stops each push from then on, so somebody must bring it in."""
  for again in range(3):  # two landings at one moment: origin refuses the newer one while it takes the older, and the last of an hour stood here alone
    if again: run, until = begun("git", "-C", ROOT, "push", "-q", "origin", "main"), time.monotonic() + PUSH
    code, said = heard(run, until)
    if not code: return 0, ""
    if said.startswith("it took too long"): break
    heard(begun("git", "-C", ROOT, "fetch", "-q", "origin", "main"), time.monotonic() + PUSH)
    if not ran("git", "merge-base", "--is-ancestor", now, "origin/main")[0]: return 0, ""  # one that landed after it brought it along
    fails, lacks = ran("git", "log", "--format=  %h, %an: %s", "main..origin/main")
    if lacks and not fails: return 1, f"main moved here, but origin takes no push until main holds these too:\n{lacks.rstrip()}\nBring them in: cargo xtask land origin/main"
  return 0, f"the push did not go, and the next landing brings it: {said}"

def looked(at, last, tell):
  """What is wrong with a build before others get it: whether its daemon, its window and an answer come, and its window beside the one of before."""
  check = at / "xtask/check"
  code, names = ran("git", "diff", "--name-only", "--no-renames", last.name, at.name) if last else (1, "")  # with no such commit any more all is looked at
  quiet = not code and all(map(QUIET.match, names.splitlines())) and filecmp.cmp(last / "furb", at / "furb", shallow=False)
  life = None if quiet else begun(sys.executable, "-B", check / "lives.py", at / "furb")
  judge = begun(sys.executable, "-B", check / "judged.py", at / "furb", last / "furb") if last and (code or re.search(r"(?m)^(crates/furb-client/|kits/[^/]+/window\.py$)", names)) else None
  end, fault = time.monotonic() + 75, ""  # for all of them together: one after the other they held a line for 300 s
  if life:
    code, said = heard(life, end)
    if code: fault = f"xtask/check/lives.py says of the new program that {said[-3000:]}"
  if judge:
    code, said = heard(judge, end)
    if code == 3 and not fault: fault = f"xtask/check/judged.py says of its window that {said[-3000:]}"
    else: tell(said if code in (0, 3) else f"the window was not judged: {said[-600:]}")
  return fault

def begun(*command, **env):
  run = subprocess.Popen(command, text=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True, env={**os.environ, **env})
  threading.Thread(target=run.wait, daemon=True).start()  # the push ends minutes before anybody hears it, and lay there as a dead process of each landing
  return run

def heard(run, end):
  """How a trial ended and what it said. Past that moment it is ended with all that it began, and what it said until then stands."""
  try: said = run.communicate(timeout=max(1, end - time.monotonic()))[0].strip(); return run.returncode, said
  except subprocess.TimeoutExpired: pass
  try: os.killpg(run.pid, 9)
  except OSError: pass
  try: said = run.communicate(timeout=5)[0]
  except subprocess.TimeoutExpired: said = ""  # what left its group still holds the pipe
  return 1, f"it took too long. {said.strip()}"

def placed(built, builds, now):
  """The folder of target/builds with this program and the texts of that commit."""
  new, at = builds / "new.ready", builds / must("git", "rev-parse", "--short=9", now)
  if not at.exists():
    parts.detached(READY, now, ROOT)
    must("rm", "-rf", new)
    new.mkdir(parents=True)
    last, lock = builds.with_name("ready").resolve(), "crates/furb-agent/interpreter/interpreter.lock"
    same = (last / lock).exists() and filecmp.cmp(last / "furb", built, shallow=False)  # cargo links anew what comes out the same
    must("cp", "-cp", last / "furb" if same else built, new / "furb")  # what is open knows another program by its size and its time, and then begins again. Texts alone it reads where it stands
    for name in ("kits", "crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-client/widgets", "xtask/check"): (new / name).parent.mkdir(parents=True, exist_ok=True); parts.cloned(READY / name, new / name)
    for name, goes in {"text": "furb-agent/text", "interpreter": "furb-agent/interpreter", "window": "furb-client/widgets"}.items(): (new / name).symlink_to(f"crates/{goes}")  # where a furb from before 24 December 2026 looks, when its session opens again
    (new / "crates/furb-window").symlink_to("furb-client")  # where one from before 25 December 2026, 17:00, looks for its widgets
    (new / "snapshots").mkdir()  # so its first memories go with it: 270 of them, 5 GB, stood in the home after two days
    if same and (last / lock).read_bytes() != (new / lock).read_bytes(): (new / "furb").touch()  # a process keeps the interpreter that it began with
    new.rename(at)
  return at

def stand(at, ready):
  """Let target/ready name that folder, by one rename. So no edit in a tree reaches a furb that runs, and one that began on the build of before keeps that whole."""
  builds = at.parent
  if ready.is_dir() and not ready.is_symlink(): ready.rename(builds / "before")  # a folder until furb put the texts there too
  link = ready.with_name("ready.new")
  link.unlink(missing_ok=True)
  link.symlink_to(f"builds/{at.name}")
  link.replace(ready)

def tidies():
  """Begins a look at the builds of before as a program of its own, one at a time: lsof alone took 7 to 29 s of each landing."""
  if lock := grabs("tidy"): subprocess.Popen([sys.executable, "-B", __file__, "tidy"], stdin=subprocess.DEVNULL, stdout=open(ROOT / ".git/tidied", "w"), stderr=subprocess.STDOUT, pass_fds=[lock.fileno()], start_new_session=True)

def tidy(ready, builds):
  """Takes away the builds of before but two, for who read the name a moment ago, and those that a landing can still try. Then it packs what git wrote loose, as the one program here that may: all.py turns off the maintenance that git begins by itself, of which nine ran side by side, each with -d, and took the commit of main away."""
  clear(sorted((one for one in builds.iterdir() if one != ready.resolve() and time.time() - one.stat().st_mtime > REST), key=lambda one: one.stat().st_mtime)[:-2])
  for at in filter(pathlib.Path.exists, (ROOT / ".git", ROOT / ".git/cloud/verdicts.git")):
    if int(must("git", "--git-dir", at, "count-objects").split()[0]) > LOOSE: must("git", "--git-dir", at, "repack", "-d", "-l", "-q", "--geometric=2", "--write-midx")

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
  now = [word for word in sys.argv[1:] if word.startswith("--now")]; words = [word for word in sys.argv[1:] if word not in now]; urgent = now[-1].partition("=")[2].strip() if now else ""
  at, draft = words.index("--over") if "--over" in words[:-1] else len(words), ""
  if words[at:]: draft = words[at + 1]
  names = [word for word in words[:at] + words[at + 2:] if word[:2] != "--"]
  if words[:1] == ["tries"]: return tries(words[1])
  if words == ["tidy"]: return tidy(ROOT / "target/ready", ROOT / "target/builds")
  if must("git", "branch", "--show-current") != "main": sys.exit(f"{ROOT} does not stand on main. All work and each landing stands in the main folder, on main")
  if words == ["follow"]: return follow()
  if now and len(urgent.split()) < 4: sys.exit("nothing moved: say what a person cannot do without this, as `--now 'no key is taken while a memory is saved'`, since each move of target/ready stops his session for some 20 s. What agents alone meet, or what is slow and stops nobody, comes there within 30 minutes without it")  # three landings in 37 minutes had said --now for what stopped nobody
  if words == ["main"]:
    if urgent: NOW.write_text(head())
    with grabs("ready", "the trial that target/ready waits for, and `--now` begins it"):
      while not urgent and time.time() < again(): time.sleep(1)
      if tried()["fault"] or (lacks(tried()["main"], NOW.read_text()) if urgent else tried()["main"] != head()): trial(); tidies()  # one that waited while another trial brought its commit moves nothing again
    print(tried()["said"]); sys.exit(tried()["fault"])
  if words == ["origin/main"]:
    must("git", "fetch", "-q", "origin", "main")
    return land(must("git", "rev-parse", "origin/main"), brings=True) if ran("git", "merge-base", "--is-ancestor", "origin/main", "main")[0] else print("main holds it already")
  if not names or names != words[:at] + words[at + 2:] or " " not in names[0] or not (names[1:] or draft): sys.exit(__doc__)
  if not re.match(r"[\w/`][^\n]{,299}(\n\n|\nMends: |\n?\Z)", names[0]): sys.exit(f"nothing moved: this is no title: {names[0][:80]!r}. It is one line of 300 signs at most that begins with a word, and what more you say stands below an empty line")  # a slice of a program that cut its own title out by a pattern stands in main for good
  if urgent and not re.match(r"(fix|perf|revert)\b", names[0]): sys.exit("nothing moved: `--now` is for a title that begins with fix, perf or revert, since each move of target/ready stops the session of a person. Without it this comes there within 30 minutes")
  land(taken(names[0] + (f"\n\nAt once, since without it: {urgent}" if urgent else ""), names[1:], draft), draft=bool(draft), urgent=bool(urgent))

if __name__ == "__main__": main()

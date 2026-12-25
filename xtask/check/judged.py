"""judged: does the window stay fast on a life as long as that of the session in which furb is made: a frame at rest, a key, a turn of the wheel, and the first whole frame after a restart?

  python3 xtask/check/judged.py NEW BEFORE [FOLDER]   the programs of two builds, each with its texts beside it, on what the session of this folder tells a window now, or on the made life when none answers. It exits 3 when NEW is too
                                       slow, names the widget that takes the time and the commits that changed it, and exits 2 when it could not judge. land.py asks it before target/ready names a build that changes the window
  python3 xtask/check/judged.py              the control: on a made life of the same shape this tree holds, and each planted fault is seen by its measure and its name
  python3 xtask/check/judged.py shape        the numbers of the session of this folder, for SHAPE below

A real window opens on a socket that says those lines, and what counts is the instructions that its process runs, in millions: a busy Mac does not change them, and 1,000 of them take some 70 ms.
A check on a session that was made up held while a real window took 450 ms for each frame. The lines hold words of people: they stay in memory or below TMP until the end, and no fault text shows one, so of an error it says the kind and the line."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.judged]
# when = "after"
# on = "here"  # a machine at GitHub counts no instructions, and its time says nothing of this bound
# builds = true
# reads = ["crates/furb-client/widgets", "kits", "crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-client", "xtask/check/frame.py"]
# ///
import collections, ctypes, fcntl, hashlib, json, os, pathlib, pty, re, select, shutil, signal, socket, struct, subprocess, sys, termios, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
from kills import FURB, ROOT, TMP, goes, sweep

BOUNDS = {"rest": 300, "key": 200, "wheel": 200, "restart": 7000}  # millions of instructions. 200 is what a core does while a screen of 60 Hz shows one image, and 7,000 are the half second in which a window that begins anew has the whole past of a session
MORE, SAME = 1.25, 1.05  # past half of its bound a measure may grow by a quarter in one landing, and past the bound by no more than chance
MUCH = 3000  # what no turn takes: past it the window is slow, and the rest of that turn says nothing more
END, BASE = time.monotonic() + 90, TMP / f"judged/{os.getpid()}"  # a landing holds the others while it waits for this
SIGN, FRAME = "judged-to-the-end", b"\x1b[?2026l"
SHAPE = {"agents": 35, "open": 195, "programs": 540, "of": [[1, 0, 0], [1, 0, 0], [1, 0, 0], [1, 0, 0], [1, 0, 0], [1, 91, 82], [2, 401, 1427], [1, 1501, 1919], [4, 6268, 2282], [6, 40874, 1031], [9, 36802, 3533], [5, 44323, 13954], [2, 836693, 60700]]}  # `of` samples the programs: how many calls, the letters that these gave, and those that it printed. The last is the dearest one of all, so one program alone is made of it
SAYS = {"rest": "a second at rest", "key": "a key", "wheel": "a turn of the wheel", "restart": "the first whole frame"}
PLANTS = [  # what is wrong, the measure and the function that must be named, the file, what stands there and what takes its place
  ("a turn of the wheel reads each call", "wheel", "receive", "crates/furb-client/widgets/window.py", '    case ["wheel", name, on]:\n', '    case ["wheel", name, on]:\n      [json.dumps([a.words, a.value]) for a in calls.values()]\n'),
  ("a key reads each call", "key", "receive", "crates/furb-client/widgets/window.py", '    case ["type", said]: ', '    case ["type", said]:\n      [json.dumps([a.words, a.value]) for a in calls.values()]\n      '),
  ("a frame reads each call", "rest", "drawn", "crates/furb-client/widgets/window.py", "  if me.tip: tipped()\n", "  if me.tip: tipped()\n  [json.dumps([a.words, a.value]) for a in calls.values()]\n"),
  ("each row that comes reads each call again", "restart", "enters", "crates/furb-client/widgets/window.py", '  own = agents.setdefault(agent, State())\n  own["at"]', '  [json.dumps(a.words) for a in [*calls.values()][-100:]]\n  own = agents.setdefault(agent, State())\n  own["at"]'),
]

class Unjudged(Exception):
  """Why nothing can be said of a window. It stops no landing."""

def begins(line): return "entries" in line or "view" in line and line.get("most") != 0 and not {"before", "look", "key"} & {*line}  # the two ways in which a window asks for its first page. With `most` 0 it only says whom it shows, and nothing comes: each wait for that was 25 s, until the session closed a link that said nothing

LIB = ctypes.CDLL(None)
def work(pid):
  """What a process did so far: millions of instructions on macOS. On Linux the milliseconds of its processor times 14, which other work moves by some percent."""
  if sys.platform != "darwin":
    done = 0
    for one in pathlib.Path(f"/proc/{pid}/task").glob("*/schedstat"):
      try: done += int(one.read_text().split()[0])
      except (ProcessLookupError, FileNotFoundError): pass  # a thread that ended since it was listed
    return done * 14 / 1e6
  got = (ctypes.c_uint64 * 64)()
  if LIB.proc_pid_rusage(pid, 4, ctypes.byref(got)): raise ProcessLookupError(pid)
  return got[31] / 1e6

# Two lives

class Life:
  """What the daemon of the session of a folder answers to a window. It asks each thing once, so each build gets the same lines, and it passes on only what asks and changes nothing."""
  cut, most = False, 25  # seconds for all of its past
  def __init__(self, folder, program, home=None):
    home = pathlib.Path(home or os.environ.get("FURB_HOME") or pathlib.Path.home() / ".furb")
    door = socket.socket(socket.AF_UNIX)
    try: door.connect(str(home / "sessions" / hashlib.sha256(os.fsencode(folder)).hexdigest()[:12] / "socket"))  # `furb socket` would start a daemon where none runs
    except OSError: raise Unjudged("no session of this folder runs")
    finally: door.close()
    self.lock, self.told, self.lines, self.folder = threading.Lock(), {}, [], folder
    self.links = lambda: subprocess.Popen([program, "socket"], cwd=folder, env={**os.environ, "FURB_HOME": str(home)}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    self.begins()
  def begins(self):
    self.link = self.links()
    threading.Thread(target=self.reads, args=[self.link], daemon=True).start()
    at = len(self.lines); self.sends({"open": str(self.folder), "session": None})
    if not self.held(lambda: len(self.lines) > at, 20): self.end(); raise Unjudged("the session of this folder does not answer")
  def sends(self, line): self.link.stdin.write(json.dumps(line).encode() + b"\n"); self.link.stdin.flush()
  def give(self, line):
    if self.link.poll() is not None: self.begins()  # the session closes a link that says nothing for half a minute, and a window says a word more often
    try: self.sends(line)
    except OSError: raise Unjudged("the session of this folder went while it was asked")
  def reads(self, link):
    for line in link.stdout: self.lines.append((time.monotonic(), line))
  def held(self, what, most):
    end = time.monotonic() + most
    while not what():
      if time.monotonic() > end: return False
      time.sleep(.01)
    return True
  def answers(self, line):
    if "key" in line or not begins(line) and not {"look", "before"} & {*line}: return []
    if "entries" in line: line = {what: one for what, one in line.items() if what != "window"}  # so its owner does not count as here
    with self.lock:
      name, at, got = json.dumps(line, sort_keys=True), len(self.lines), []
      if name in self.told: return self.told[name]
      self.give(line)
      if begins(line):  # all until it rests
        begun, seen, old, asked = time.time(), at, [], time.monotonic()
        def whole():
          """No line ends the rows of entries, and those of now come between them, some with a time of before. So the past is here once less than 20 of before the question came in 2 s."""
          nonlocal seen
          for when, said in self.lines[seen:]:
            seen += 1
            if said[:8] == b'{"past":': return True
            if said[:8] == b'{"entry"' and json.loads(said)["entry"]["at"] < begun: old.append(when)
          return len(old) >= 100 and time.monotonic() - max(asked, *old[-20:-19]) > 2
        all_here = self.held(whole, self.most)
        got = [said for _, said in self.lines[at:]]
        self.cut = not all_here
        self.first = got
      else:
        mine = lambda said: b'"seen":' in said and said[:8] != b'{"entry"' and json.loads(said).get("seen") == line["look"] if "look" in line else said[:8] == b'{"past":'
        self.held(lambda: got.extend([said for _, said in self.lines[at:] if mine(said)][:1]) or got, 5)
      self.told[name] = got
      return got
  def end(self): self.link.kill(); self.link.wait()

class Made:
  """A life from SHAPE alone: programs of several agents, with commands that wrote much and programs that printed much."""
  folder, cut = None, False
  def __init__(self, part=1):
    self.told, self.rows, self.open, row, at = {}, [], [], 0, time.time() - 86400
    names = ["main", *(f"agent{n}" for n in range(1, SHAPE["agents"]))]
    self.agents, printed = {name: {"model": "script", "used": 90000, "window": 200000} for name in names}, {}
    text = lambda what, size: "\n".join(f"{what} {n} of a long text, with enough words in it to fill one row of a window" for n in range(size // 75 + 1))[:size]
    def tell(agent, *said, cause=0, line=None):
      nonlocal row, at
      row, at = row + 1, at + 1
      one = {"agent": agent, "row": row, "cause": cause, "at": at, "undone": None, "line": line, "said": [*said]}
      self.rows.append(one)
      return one
    last = (SHAPE["programs"] // part - 6) // 3 * 3  # of main, where the window begins
    for n in range(SHAPE["programs"] // part):
      agent, (many, gave, prints) = names[n % len(names) if n % 3 else 0], SHAPE["of"][-1 if n == last else n * 7 % (len(SHAPE["of"]) - 1)]
      reply = f"reply{row + 1}"
      tell(agent, "reply", "room", "script", 1, [[f"from {printed[agent][0]}", printed[agent][1]]] if agent in printed else [["@ada", "go on"]], cause=1)
      for k in range(many):
        one = tell(agent, "bash", "room", f"echo {n} {k}", "", 600, ".", cause=1, line=f"{reply}:{k + 1}")
        tell(agent, "done", f"bash{one['row']}", [0, text(f"wrote{n}.{k}", gave // many)], None)
      tell(agent, "done", reply, ["\n".join([*(f"a{k} = await bash('echo {n} {k}')" for k in range(many)), f"print(a0, {n})"]), 100, {}], None)
      printed[agent] = reply, text(f"printed{n}", prints)
      tell(agent, "say", "", "", text(f"told{n}", 400), cause=1)  # rows enough for each turn of the wheel to bring some
    for n in range(min(SHAPE["open"], SHAPE["open"] * 2 // part)): self.open.append(tell(names[n % len(names)], "bash", "room", f"sleep {n}", "", 600, ".", cause=1))
  def answers(self, line):
    say = lambda *those: [json.dumps(one).encode() + b"\n" for one in those]
    most = line.get("most") or line.get("last") or 400
    def page(view, before):
      """The rows of a view before a cursor, which names a row of each agent that has more."""
      those = [one for one in self.rows if (view == "main" or one["agent"] == view) and (before is None or one["row"] < before.get(one["agent"], 0))]
      older, those = {one["agent"] for one in those[:-most]}, those[-most:]
      return {"past": those, "view": view, "before": {name: next((one["row"] for one in those if one["agent"] == name), before[name] if before else 1 << 53) for name in older} or None, "rows": {}}
    if begins(line):
      first = [{"you": "@ada", "may": "command", "people": [{"name": "@ada", "may": "command", "owner": True, "here": True, "gone": None}]}, {"open": self.open}, {"agents": self.agents}]
      if "view" in line: return say(*first, page(line["view"], None))
      return say(*first, *({"entry": one} for name in self.agents for one in [r for r in self.rows if r["agent"] == name][-most:]))
    if "before" in line and "view" in line: return say(page(line["view"], line["before"]))
    if "look" in line:  # each gets a value, as from a real session: a window asks anew at its next frame for what comes with none
      what = next(iter(one for one in line if one not in ("look", "to")))
      return say({"seen": line["look"], what: {"context": {"agent": line.get("to"), "system": [["engine", 60000]], "turns": [["bash", 90000], ["from reply", 90000]], "cut": False, "pasts": []},
        "kit": {"why": "a made session has no kit"}, "bytes": {"why": "a made session has no file"}, "past": ""}.get(what, [])})
    return []
  def end(self): pass

def shape(life):
  """The numbers of a life, and no word of it."""
  rows = [json.loads(line) for line in life.answers({"entries": {}, "last": 400})]
  said = [one["entry"] for one in rows if "entry" in one] + [one for row in rows for one in row.get("past", [])]
  printed, calls, gave = collections.Counter(), collections.Counter(), collections.Counter()
  made = {(one["agent"], f"{one['said'][0]}{one['row']}"): (one["agent"], one["line"].partition(":")[0]) for one in said if one["cause"] and one.get("line")}
  programs = {(one["agent"], f"reply{one['row']}") for one in said if one["said"][0] == "reply"}
  calls.update(made.values())
  for one in said:
    if one["said"][0] == "reply":
      for name, text in one["said"][4]: printed[one["agent"], name[5:]] += len(text) if name[:5] == "from " else 0
    if one["said"][0] == "done" and (by := made.get((one["agent"], one["said"][1]))): gave[by] += len(str(one["said"][2]))
  of = sorted(([max(1, calls[k]), gave[k], printed[k]] for k in programs), key=lambda one: one[1] * one[2])
  return {"agents": len({one["agent"] for one in said}), "open": sum(len(row.get("open", ())) for row in rows), "programs": len(programs), "of": [of[(len(of) - 1) * n // 12] for n in range(13)] if of else []}

# A window on it

def serves(path, life):
  """The socket of a session for one window. The past ends with a message that shows when the window has read and drawn it whole."""
  door, asked = socket.socket(socket.AF_UNIX), []
  door.bind(str(path)); door.listen()
  def one(link):
    try:
      with link, link.makefile("rwb") as file:
        for text in file:
          line = json.loads(text); asked.append(" ".join(line))
          if "open" in line: file.write(b'{"opened": "judged"}\n')
          for said in life.answers(line): file.write(said)
          if begins(line): file.write(json.dumps({"entry": {"agent": "main", "row": 10 ** 9, "cause": 0, "at": time.time(), "undone": None, "line": None, "said": ["message", "@judge", "@people", "", SIGN]}}).encode() + b"\n")
          file.flush()
    except (OSError, ValueError, Unjudged): pass  # the window or the session ended
  def all_():
    while True:
      try: link, _ = door.accept()
      except OSError: return
      threading.Thread(target=one, args=(link,), daemon=True).start()
  threading.Thread(target=all_, daemon=True).start()
  return door, asked

def played(program, life, name, root=None, these=(*BOUNDS,)):
  """What each of these costs a window of this program. With none of them it only stands once, for as long as that takes."""
  box = BASE / name
  home, folder, cost = box / "h", box / "w", {}
  place = home / "sessions" / hashlib.sha256(os.fsencode(folder)).hexdigest()[:12]
  for one in (place, folder / ".furb", box / "home/.cache"): one.mkdir(parents=True)
  (box / "home/.cache/furb-v2").symlink_to(pathlib.Path.home() / ".cache/furb-v2")  # the compiled interpreter
  (home / "furb.toml").write_text('kits.claude.command = ["true"]\n')
  if life.folder and (own := pathlib.Path(life.folder) / ".furb/furb.toml").exists(): shutil.copy(own, folder / ".furb/furb.toml")
  door, asked = serves(place / "socket", life)
  env = {one: os.environ[one] for one in ("PATH", "USER", "LANG", "TMPDIR", "FURB_INTERPRETER") if one in os.environ} | {"HOME": str(box / "home"), "FURB_HOME": str(home), "TERM": "xterm-256color", "GIT_CEILING_DIRECTORIES": str(box)} | ({"FURB_ROOT": str(root)} if root else {})
  pid, screen = pty.fork()
  if not pid:
    os.chdir(folder); os.execve(program, ["furb"], env)
  fcntl.ioctl(screen, termios.TIOCSWINSZ, struct.pack("HHHH", 57, 200, 0, 0))
  drawn = b""
  def reads(most):
    nonlocal drawn
    if time.monotonic() > END: raise Unjudged("the time for it is over")
    if not select.select([screen], [], [], most)[0]: return b""
    if not (got := os.read(screen, 1 << 20)): raise OSError  # so macOS says that it ended
    drawn = drawn[-400000:] + got
    return got
  def turn(said=b""):
    """The work from an event to the end of its frame. With none it is the next frame that comes by itself. A window that does nothing for half a second draws none."""
    while reads(0): pass
    before = did = work(pid)
    if said: os.write(screen, said)
    got, still = b"", 0
    while not got.endswith(FRAME) and did - before < MUCH:
      came, was, did = reads(.5), did, work(pid)
      still = 0 if came else still + 1
      if not came and (did - was < 1 or still > 3): break  # its clock alone goes on where a turn of the wheel moves nothing
      got = (got + came)[-100:]
    return work(pid) - before
  def paced(said, times):
    """The work of one frame, over some of them. All that the window does in that time counts, so a frame that this program sees late hides none of it."""
    before, got = work(pid), b""
    for _ in range(times):
      os.write(screen, said); at = len(got)
      while FRAME not in got[max(0, at - len(FRAME) + 1):] and (came := reads(.5)): got += came
    return (work(pid) - before) / max(got.count(FRAME), 1)
  try:
    end = time.monotonic() + 45
    while SIGN not in re.sub(rb"\x1b\[[^a-zA-Z]*[a-zA-Z]|\x1b\][^\x07\x1b]*(\x07|\x1b\\)", b"", drawn).decode(errors="replace"):
      reads(.2)
      if life.cut: raise Unjudged("the session gave no 100 rows of its past in time, or did not come to their end")
      if these and work(pid) > 6 * BOUNDS["restart"]: return {"restart": work(pid)}
      if time.monotonic() > end: raise Unjudged(f"the window did not show the end of the past in 45 s. It asked for: {'; '.join(asked)}")
    cost["restart"] = work(pid)
    many, since, most = 0, time.monotonic(), time.monotonic() + 15
    while time.monotonic() < min(since + 2, most):  # the pages that it asks for once it stands come in here: none belongs to a second at rest
      reads(.5)
      if len(asked) > many: many, since = len(asked), time.monotonic()
    if "rest" in these:
      before, end = work(pid), time.monotonic() + 3
      while (left := end - time.monotonic()) > 0: reads(left)
      cost["rest"] = (work(pid) - before) / 3  # most frames at rest only turn a sign, and one in each second asks the widgets
    if "key" in these: cost["key"] = paced(b"x", 15)
    if "wheel" in these: cost["wheel"] = sorted(turn(b"\x1b[<%d;60;20M" % (64 + n // 15 % 2)) for n in range(50))[45]  # up and down, so none turns at the first row, where nothing moves. One of ten may bring a page of the past
    return cost
  except OSError: raise Unjudged(f"the window of the play `{name}` ended by itself. It drew last: {' '.join(re.sub(rb'\x1b\[[^a-zA-Z]*[a-zA-Z]|\x1b\][^\x07\x1b]*(\x07|\x1b\\)', b'', drawn).decode(errors='replace').split())[-600:]}")
  finally:
    door.close()
    os.kill(pid, signal.SIGKILL); os.waitpid(pid, 0); os.close(screen)
    shutil.rmtree(box, ignore_errors=True)

# The verdict

def slow(new, before):
  """Each measure in which the new one is too slow. One that was past its bound already stops nobody who did not make it worse."""
  return [what for what, most in BOUNDS.items() if what in new and what in before and (new[what] > most and new[what] > SAME * before[what] or new[what] > most / 2 and new[what] > MORE * before[what])]

def named(what, life, new, before, repo=None):
  """The function of a widget that takes more than before, by the same lines in the Python of this machine, and who changed it."""
  lines = BASE / f"{what}{threading.get_ident()}.lines"
  lines.parent.mkdir(parents=True, exist_ok=True); lines.touch(0o600)
  try:
    first = getattr(life, "first", None) or life.answers({"entries": {}, "last": 400})
    lines.write_bytes(b"".join(b"0 " + line for line in first))
    run = subprocess.Popen(["uv", "run", "-q", "--no-project", ROOT / "xtask/check/frame.py", "more", lines, new, before, what], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try: out, wrong = run.communicate(timeout=max(5, END - time.monotonic()))
    except subprocess.TimeoutExpired:
      os.killpg(run.pid, signal.SIGKILL); run.communicate()  # uv is not the one that works
      return "no widget is named, since xtask/check/frame.py found none in time"
  except OSError as why: return f"no widget is named, since xtask/check/frame.py did not start: {type(why).__name__}"
  finally: lines.unlink()
  if run.returncode:
    kind, place = re.findall(r"(?m)^([A-Za-z.]+)(?(?::|$)", wrong) or ["a fault"], re.findall(r'([^/"]+)", line ([0-9]+)', wrong) or [("frame.py", "0")]
    return f"no widget is named, since xtask/check/frame.py ended with {kind[-1]} at {':'.join(place[-1])}"
  if not (most := json.loads(out)): return "no widget takes more, so it is in crates/furb-client"
  said = f"{most['name']} at {most['path']}:{most['line']} takes {most['new']:.1f} ms of it in the Python of this machine, and {most['before']:.1f} before"
  if repo:
    since = subprocess.run(["git", "log", "--format=  %h %s", f"{pathlib.Path(before).name}..HEAD", "--", most["path"]], cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout.rstrip()
    said += f". Since then this file changed in\n{since or '  no commit'}"
  return said

def verdict(new, before, life, where):
  """0 when the new window holds on this life, and 3 when it is too slow."""
  ours, theirs, lowest = {}, {}, lambda kept, one: {what: min(kept.get(what, cost), cost) for what, cost in (kept | one).items()}
  for n in range(4):  # chance only adds work, so the least of several plays counts: two starts in five took twice as much as the others
    try:
      with ThreadPoolExecutor() as pool: got = pool.map(lambda one: played(one[0], life, one[1]), [(new, "new"), (before, "before")])
      ours, theirs = map(lowest, (ours, theirs), got)
    except Unjudged:
      if not n: raise
      break  # what was played has the word
    if not (bad := slow(ours, theirs)) or any(ours[what] > 3 * max(BOUNDS[what], theirs[what]) for what in bad): break  # chance makes no such number
  if not bad: print(f"the window on {where}, in millions of instructions: " + "; ".join(f"{SAYS[what]} {ours[what]:.0f} in place of {theirs[what]:.0f}" for what in ours if what in theirs))
  for what in bad:
    print(f"on {where} {SAYS[what]} costs a window {ours[what]:.0f} million instructions in place of {theirs[what]:.0f}, with a bound of {BOUNDS[what]}:", flush=True)
    print(" ", named(what, life, pathlib.Path(new).parent, pathlib.Path(before).parent, ROOT), flush=True)
  if over := [SAYS[what] for what in ours if what not in bad and ours[what] > BOUNDS[what]]: print(f"past its bound as before: {', '.join(over)}")
  now = shape(life)
  if any(now[what] > 1.5 * SHAPE[what] for what in ("agents", "open", "programs")): print("this session has outgrown the made one: put what `python3 xtask/check/judged.py shape` says into SHAPE of xtask/check/judged.py")
  return 3 if bad else 0

def home():
  """The folder of this repository in which people work, also from a tree beside it."""
  return pathlib.Path(subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=ROOT, stdout=subprocess.PIPE, text=True, check=True).stdout.strip()).parent

def judge(new, before, folder=None):
  """The verdict of a landing, on the session of this folder or on the made one."""
  folder = folder or home()
  for where, begun in ("the session of this folder", lambda: Life(folder, before)), ("a made session", Made):
    life = None
    try:
      life = begun()
      return verdict(new, before, life, where)
    except Unjudged as why: print(f"nothing is said on {where}: {why}", flush=True)
    finally:
      if life: life.end()
  return 2

class Mute:
  """A session that answers and gives no past."""
  def answers(self, line): return []

def relayed(there, name):
  """How many rows the judge takes from the daemon of a session, or none when that gave no whole past."""
  home, folder = BASE / name / "h", BASE / name / "w"
  place = home / "sessions" / hashlib.sha256(os.fsencode(folder)).hexdigest()[:12]
  place.mkdir(parents=True); folder.mkdir()
  door, _ = serves(place / "socket", there)
  life = Life(folder, FURB, home)
  if isinstance(there, Mute): life.most = 3
  try: got = life.answers({"window": True, "entries": {}, "last": 400})
  finally: life.end(); door.close()
  return None if life.cut else sum(said[:8] == b'{"entry"' for said in got)

def control():
  """The whole life is for this tree. The faults play on a quarter of its programs, since a fault on more takes all that one step may compute and the window ends, each for its own measure, since they prove the judge and not the window."""
  whole, life, trees, bad = Made(), Made(4), BASE / "trees", 0
  ready = home() / "target/ready/furb"
  furb = str(ready.resolve()) if "FURB" not in os.environ and ready.exists() else FURB
  used = "/debug/" not in furb  # a program with no optimization takes 2 to 5 times as much, and the bounds are for the one that people use
  def tree(n, *plant):
    at = trees / str(n); at.mkdir(parents=True)
    for name in ("kits", "crates/furb-agent/text", "crates/furb-agent/interpreter"): (at / name).parent.mkdir(parents=True, exist_ok=True); (at / name).symlink_to(ROOT / name)
    shutil.copytree(ROOT / "crates/furb-client/widgets", at / "crates/furb-client/widgets", ignore=shutil.ignore_patterns("__pycache__"))
    for path, old, new in plant:
      if (whole := (at / path).read_text()).count(old) != 1: raise SystemExit(f"FAULT {old!r} stands {whole.count(old)} times in {path}, so nothing was planted")
      (at / path).write_text(whole.replace(old, new))
    return at
  def twice(root, these):
    """On a busy Mac many rows come in one step, and a planted fault can take all that a step may compute. So it has a second try."""
    try: return played(furb, life, root.name, root, these)
    except Unjudged: return played(furb, life, root.name + "again", root, these)
  roots = [tree("right"), *(tree(n, plant[3:]) for n, plant in enumerate(PLANTS, 1))]
  try:
    played(furb, Made(8), "first", roots[0], ())  # a machine on which it never ran compiles its interpreter here, and no measure below holds that
    with ThreadPoolExecutor() as pool:
      rows, none = pool.submit(relayed, life, "whole"), pool.submit(relayed, Mute(), "mute")
      names = [pool.submit(named, plant[1], life, root, roots[0]) for plant, root in zip(PLANTS, roots[1:])]
      own = pool.submit(played, furb, whole, "own", roots[0])
      right, *wrong = pool.map(twice, roots, [(*BOUNDS,), *((plant[1],) for plant in PLANTS)])
      own = own.result()
    print("this tree, in millions of instructions: " + "; ".join(f"{SAYS[what]} {own[what]:.0f} of {BOUNDS[what]}" for what in own) + ". This program has no optimization, so no bound holds for it" * (not used), flush=True)
    told = len([1 for said in life.answers({"entries": {}, "last": 400}) if said[:8] == b'{"entry"'])
    says = [name.result() if plant[1] in slow(cost, right) else "" for name, plant, cost in zip(names, PLANTS, wrong)]
    if (got := rows.result()) != told + 1 or none.result() is not None: bad += 1; print(f"FAULT the judge took {got} of {told + 1} rows from a session, and of one with no past {none.result()}")
    if len(own) < len(BOUNDS): bad += 1; print("FAULT the first whole frame took more than six times its bound, so nothing after it was measured")
    if over := [what for what in own if used and own[what] > BOUNDS[what]]: bad += 1; print(f"FAULT past its bound: {', '.join(SAYS[what] for what in over)}")
    for (fault, what, name, *_), cost, said in zip(PLANTS, wrong, says):
      seen = said.startswith(f"{name} at "); bad += not seen
      print(f"  {'seen' if seen else 'NOT SEEN'}: {fault}: {SAYS[what]} costs {cost.get(what, 0):.0f} in place of {right.get(what, 0):.0f}. {said}", flush=True)
  except Unjudged as why: bad += 1; print(f"FAULT nothing was judged: {why}")
  return bool(bad)

if __name__ == "__main__":
  if sys.argv[1:] == ["shape"]: print(json.dumps(shape(Life(ROOT, os.environ.get("FURB_BIN") or ROOT / "target/ready/furb"))))
  else:
    sweep(BASE.parent); goes(BASE)
    try: end = judge(*sys.argv[1:]) if len(sys.argv) > 2 else control()
    except Exception as why:  # its words can be those of a person
      end = 2; print(f"xtask/check/judged.py ended with {type(why).__name__} at line {traceback.extract_tb(why.__traceback__)[-1].lineno}")
    finally: shutil.rmtree(BASE, ignore_errors=True)
    sys.exit(end)

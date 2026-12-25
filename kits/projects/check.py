"""What the kit projects shows in the real window: his sessions under their projects, and what a right click does there."""
import json, os, pathlib, pwd, re, shutil, signal, sqlite3, struct, subprocess, sys, time, zlib

# What a scene here must wait for:
# - In a scene the row of a question above the input says `Paint the door asks you` too, for 30 s: seek the row of the side with `(?m)` and `$`. A planted fault that took it away held without that. A new session comes in on top, so wait for all rows before the first press.
# - How many rows the side has beside the list differs by machine, such as one with no limits of an account. A scene of a cut list tries one height after the other until it is cut: a fixed one held on macOS and never on Linux.
# - A window that goes to another session shows the last page of that one until the new one is drawn. So a scene waits with `until()` for what is gone from it, and asserts nothing right behind the way.
# - In a scene another agent asks by `furb --in ID say "/run talk('cedar', command='/run await ask(..)')"`: `furb say` names no agent. A pointer that rests where a dialog closed tells nothing new, so point elsewhere first. An empty new session has no name and stands in no list, so count others by what `ctrl+n` leads to and never by how many rows there are.
# - The row of an agent at rest moves while the first programs of the others end late, up to ten seconds on a busy machine: between `find` and `press` another one stood there in five of nine plays. So a scene waits until the order stood for ten seconds, points again until the signs stand on that row, and takes `all` where it does not matter which.
# - The page of the window before stands until the new one has the list of sessions, and a press on it does nothing. So a scene that came from another session points at a row first, waits for its `¶`, and presses then. What he chose, such as a pin and the order, is read after the first rows, up to 4 s later on a busy machine. The input names an agent too, as `Message ash`, so a pattern for a row looks in the side alone, as `at` in `talks` does.


def arranges(w):
  """Two worktrees of one repository stand under its name, each with its branch. A right click keeps one at the top, renames it and puts it into a group, several chosen at once are paused by one press, one whose furb ended offers no pause, and the cross that comes under the pointer archives one."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  git, tree = w.base / "shop/.git", w.base / "shop/.git/worktrees/two"
  tree.mkdir(parents=True); (git / "HEAD").write_text("ref: refs/heads/red\n"); (tree / "HEAD").write_text("ref: refs/heads/blue\n"); (tree / "commondir").write_text("../..\n")
  other = w.base / "two"; other.mkdir(); (other / ".git").write_text(f"gitdir: {tree}\n")
  ids = {}
  for folder, says in ((w.base / "shop", "Paint the door"), (other, "Saw the wood")): furb("sessions", "rename", ids.setdefault(says, furb("sessions", "new", str(folder))), says); furb("--in", ids[says], "say", says)
  w.until("(?s)▪ shop.*(Paint the door( ▴)? +red.*Saw the wood( ▴)? +blue|Saw the wood( ▴)? +blue.*Paint the door( ▴)? +red)"); w.point(9, 9); w.shown("arranges")

  def picks(row, act):
    w.until(row); w.press(*w.find(row), 2); w.until(act); w.press(*w.find(act)); w.point(20, 1)  # on the folder, since a rest that a press ended is told only once the pointer rests again
  last = "Saw the wood" if w.find("Saw the wood( ▴)? +blue")[1] > w.find("Paint the door( ▴)? +red")[1] else "Paint the door"
  picks(last, "Keep it at the top"); w.until(f"▪ shop.*\n.*{last} ▴")
  picks("Saw the wood", "Put it into a group"); w.until("which group"); w.type("Winter\r"); w.until("(?s)▪ Winter.*Saw the wood")
  picks("Saw the wood", "Rename it"); w.until("Name this session"); w.type("\x15Cut\r"); w.until("Cut( ▴)? +blue")
  picks("Cut", "Choose several"); w.until("1 chosen"); w.press(*w.find("Paint the door( ▴)? +red")); w.until("2 chosen"); w.shown("arranges_several")
  w.press(*w.find("pause +stop")); w.point(9, 9)
  w.until("Cut( ▴)? +blue +paused"); w.until("Paint the door( ▴)? +red +paused"); assert "chosen" not in w.text(), w.text(); picks("Cut", "Let it go on"); w.until(r"Cut( ▴)? +blue +(now|\dm|working)")
  os.kill(struct.unpack("<I", (w.base / "home/sessions" / ids["Saw the wood"] / "lock").read_bytes()[:4])[0], signal.SIGKILL)
  for _ in range(20):  # until the list says that it ended
    w.rest(1); w.press(*w.find("Cut( ▴)? +blue"), 2); w.until("Rename it"); offers = "Pause it" in w.text(); w.type("\x1b"); w.until(r"(?s)\A(?!.*Rename it)")
    if not offers: break
  assert not offers, "one that ended offers a pause, which would begin its furb"
  w.resize(68, 50); w.type("\x02"); w.until("Cut( ▴)? +blue"); w.shown("arranges_narrow"); w.type("\x02"); w.until(r"(?s)\A(?!.*esc ×)"); w.resize(198, 50); w.until("Paint the door( ▴)? +red")
  w.point(*w.find("Paint the door( ▴)? +red")); w.until("Paint the door( ▴)? +red +¶ ×"); w.shown("arranges_cross"); w.point(*w.find("×")); w.until("click to archive"); w.press(*w.find("×")); w.until("Paint the door is archived")
  w.point(9, 9); w.until(r"(?s)\A(?!.*Paint the door( ▴)? +red)"); w.type("/sessions\r"); w.until("Search sessions"); w.until("1 archived")


def starts(w):
  """What he keeps at the top stands there from the first rows of a new window on, also while his choices are still being read, as on a busy machine."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  (w.base / "barn").mkdir()
  for says in ("Feed the cat", "Mend the roof"): id = furb("sessions", "new", str(w.base / "barn")); furb("sessions", "rename", id, says); furb("--in", id, "say", says)
  w.until("(?s)▪ barn.*(Feed the cat.*Mend the roof|Mend the roof.*Feed the cat)"); w.point(9, 9)
  last = max(("Feed the cat", "Mend the roof"), key=lambda says: w.find(says)[1])
  w.press(*w.find(last), 2); w.until("Keep it at the top"); w.press(*w.find("Keep it at the top")); w.until(f"▪ barn.*\n.*{last} ▴"); w.rest(2)
  w.kill()
  kept, = w.base.rglob("chosen.json"); text = kept.read_bytes(); hold, pipe = kept.with_name("hold"), kept.with_name("pipe")
  os.mkfifo(pipe); os.link(pipe, hold); pipe.rename(kept)  # who reads his choices waits until this scene writes them
  w.open()
  for _ in range(60):  # the page that the last window left takes no pointer, so the signs under it say that this one drew the rows
    w.point(9, 9); w.rest(0.3)
    if last in w.text(): w.point(*w.find(last)); w.rest(0.7)
    if re.search("(Feed the cat|Mend the roof)( ▴)?.*¶ ×", w.text()): break
  assert re.search(f"▪ barn.*\n.*{last} ▴.*¶ ×", w.text()), f"{last} is not at the top while his choices are read:\n{w.text()}"
  try: file = os.open(hold, os.O_WRONLY | os.O_NONBLOCK)
  except OSError: raise AssertionError("nobody waited for his choices, so this proves nothing") from None
  (kept.with_name("back")).write_bytes(text); kept.with_name("back").rename(kept); os.write(file, text); os.close(file)
  w.point(9, 9); w.rest(2); w.until(f"▪ barn.*\n.*{last} ▴"); w.shown("starts")


def nowhere(w):
  """A session begun with no folder says so in the list and in the top, and bears its first words until it has a name."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  furb("--in", furb("sessions", "new"), "say", "Sew a coat")
  w.until(r"▪ No folder.*\n.* Sew a coat"); w.shown("nowhere_list"); w.press(*w.find(" Sew a coat"))
  w.until(r"(?m)^ +furb +(\S.*)?no folder"); w.until("(?m)^ *┃? *Sew a coat"); w.shown("nowhere")
  w.resize(68, 50); w.until("no folder"); w.shown("nowhere_narrow")


def lists_all(w):
  """/sessions shows who works and at what in plain words, then who is idle, each with its project and its age. Those that he archived are one row, which a press opens, and a word finds each. One whose folder is gone says so and lets this window stay."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  ids = {}
  for folder, says in (("shop", "Paint the door"), ("shop", "Saw the wood"), ("barn", "Feed the cat"), ("barn", "Mend the roof")):
    (w.base / folder).mkdir(exist_ok=True); furb("sessions", "rename", ids.setdefault(says, furb("sessions", "new", str(w.base / folder))), says); furb("--in", ids[says], "say", says)
  furb("sessions", "archive", ids["Mend the roof"])
  subprocess.Popen([w.furb, "--in", ids["Saw the wood"], "say", "/run await bash('sleep 300')"], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # it waits for the end
  try:
    w.until("Saw the wood +working"); w.until(r"(?s)\A(?!.*Mend the roof)"); w.until(r"furb +▪ \S*room"); w.point(9, 9); w.rest(3)  # its first words are over, and what works now goes on
    w.type("/sessions\r"); w.until("Search sessions")
    w.until(r"(?s)Working\b.*\n +Saw the wood +shop +running a command +(now|\dm).*\n +Idle\b.*(Paint the door +shop|Feed the cat +barn) .*\n +1 archived"); assert "Mend the roof" not in w.text(), w.text(); w.shown("lists_all")
    w.press(*w.find("1 archived")); w.until(r"Archived\b.*\n +Mend the roof +barn"); w.shown("lists_all_archived")
    w.type("cat"); w.until(r"Sessions +1 +esc ×"); w.until(r"(?m)^ +Feed the cat +barn"); w.shown("lists_all_found"); w.type("\x1b"); w.until(r"(?s)\A(?!.*Search sessions)"); w.resize(68, 50); w.type("/sessions\r"); w.until(r"Working(.*\n)+ +Saw the wood"); w.shown("lists_all_narrow"); w.press(*w.find("esc ×")); w.until(r"(?s)\A(?!.*Search sessions)")
    new = type(w)(w.base, 68, 45, words=("--in", furb("sessions", "new", str(w.base / "barn")))); new.until("(?s)Or go on with.*▪ Saw the wood"); new.shown("lists_all_first"); new.kill()
    w.resize(198, 50); shutil.rmtree(w.base / "barn"); w.until("Feed the cat +folder gone"); w.press(*w.find("Feed the cat +folder gone")); w.until("Feed the cat cannot open: its folder is gone from"); w.shown("lists_all_gone")  # the window stays
  finally: furb("--in", ids["Saw the wood"], "stop")  # what runs there holds the end of this play


def sorts_all(w):
  """tab sorts /sessions by the time, then by the name, then by the state again, and its heading and its foot say so. Each opening begins by the state."""
  w.resize(150, 45); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome"); (shop := w.base / "shop").mkdir()
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  def rests(id):  # its answer, and what furb does there after it, moves its time
    was, since, end = None, time.monotonic(), time.monotonic() + 40
    while time.monotonic() - since < 2:
      one = next(one for one in json.loads(furb("sessions", "--json"))["sessions"] if one["id"] == id)
      if (now_ := (one["at"], one["said"] and one["state"] != "works")) != was or not now_[1]: was, since = now_, time.monotonic()
      assert time.monotonic() < end, one; w.rest(0.2)
  for says in ("Paint the door", "Feed the cat", "Saw the wood"): furb("sessions", "rename", id := furb("sessions", "new", str(shop)), says); furb("--in", id, "say", says); rests(id)
  w.point(9, 9); w.type("/sessions\r"); w.until("(?s)Idle\\b.*tab sort by time"); w.type("\t"); w.until("(?s)Latest first.*Saw the wood.*Feed the cat.*Paint the door.*tab sort by name"); w.shown("sorts_all_time")
  w.type("\t"); w.until("(?s)By name.*Feed the cat.*Paint the door.*Saw the wood.*tab sort by state"); w.shown("sorts_all_name"); w.type("\t"); w.until("(?s)Idle\\b.*tab sort by time")
  w.type("\t"); w.until("Latest first"); w.type("\x1b"); w.until(r"(?s)\A(?!.*Search sessions)"); w.resize(62, 40); w.type("/sessions\r"); w.until("(?s)Idle\\b.*tab sort by time"); w.shown("sorts_all_narrow")


def seeks(w):
  """ctrl+r lists all that he sent in the sessions of his project, the newest first and each once, with the name of another session and how much more it holds. It begins with what he wrote when something holds that. A few words find one, ctrl+r goes to the next, enter puts it into the input, where the arrow goes on from it, and esc brings his draft."""
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  w.until("to main +script"); w.type("\x12"); w.until("You sent nothing yet")
  (w.base / "shop").mkdir(); furb("sessions", "rename", red := furb("sessions", "new", str(w.base / "shop")), "Red")
  for said in ("Paint the door\nand wait for the\nsecond coat", "Saw the wood"): furb("--in", red, "say", said)
  new = type(w)(w.base, 66, 45, words=("--in", furb("sessions", "new", str(w.base / "shop"))))
  new.until("to main +script"); new.rest(2); new.type("Sand the door\r"); new.until("welcome"); new.rest(1); new.type("half a wo"); new.until("┃ half a wo")
  new.type("\x12"); new.until("Search what you sent in this project"); new.until(r"(?s)Sand the door *\n.*Saw the wood +Red *\n.*Paint the door +Red +\+2 lines"); new.until(r"Messages  3 +esc"); new.shown("seeks")
  new.type("\x12"); new.until("2 of 3"); new.type("coat wait"); new.until(r"  1 +esc"); new.until("and wait for the +Red"); new.shown("seeks_found")
  new.type("\r"); new.until("┃ Paint the door"); new.until("3 of 3  from Red"); new.type("\x1b"); new.until("┃ half a wo"); new.until(r"(?s)\A(?!.*3 of 3)")
  new.type("\x15saw"); new.until("┃ saw"); new.type("\x12"); new.until(r"  1 +esc"); new.type("\r"); new.until("┃ Saw the wood"); new.type("\x1b[B"); new.until("1 of 3"); new.until("┃ Sand the door"); new.kill()


def holds_all(w):
  """A pause from the list holds the whole session, also when he spoke last to another agent there, and one press lets all of it go on. A session that asks him keeps its row where the list has no place for all."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  env = {**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}
  furb = lambda *words: subprocess.run([w.furb, *words], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  ids = {}
  for says in ("Paint the door", "Saw the wood", "Feed the cat", "Mend the roof"): furb("sessions", "rename", ids.setdefault(says, furb("sessions", "new", str(w.base))), says); furb("--in", ids[says], "say", says)
  id, row = ids["Paint the door"], "Paint the door( ▴)?"
  def told_by(agent):  # a pause reaches what an agent began before it holds that agent itself, and each tells its own
    end = time.monotonic() + 20
    whys = lambda: [talk["why"] or "" for one in json.loads(furb("sessions", "--json"))["sessions"] if one["id"] == id for talk in one["talks"]]
    while not any(why.startswith(f"{agent} is paused") for why in whys()): assert time.monotonic() < end, whys(); w.rest(0.2)
  for says in ids: w.until(says + r" +(now|\dm)")  # none comes in above the others any more
  furb("--in", id, "say", "/start_agent ash"); furb("--in", id, "say", "@ash hello"); w.point(9, 9)

  def picks(act): w.press(*w.find(row), 2); w.until(act); w.press(*w.find(act)); w.point(9, 9)
  w.until(row + r" +(now|\dm)"); picks("Pause it"); w.until(row + " +paused"); told_by("main")
  picks("Let it go on"); w.until(row + r" +(now|\dm)")
  asks = subprocess.Popen([w.furb, "--in", id, "say", "/run await ask(bool, 'May I paint it red?', '@people')"], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # it waits for the end
  own_row = "(?m)" + row + " +asks you$"  # the line above the input says it too, for 30 s
  def cut(high): w.resize(198, high); w.rest(1); return "find another" in w.text()  # how many rows the side has beside the list differs by machine
  try: w.until(own_row); assert any(cut(high) for high in range(17, 11, -1)), "no height cuts the list"; w.until("find another"); w.until(own_row); w.shown("holds_all"); assert "Saw the wood" not in w.text(), "all have a place, so this shows nothing"
  finally: furb("--in", id, "stop"); asks.wait()
  # each window that is open on a session tells of a new name there, and what he chose for that agent outlives the second word too
  (own := w.base / "chosen").mkdir(); new = {"act": "renamed", "id": "s/ash", "name": "s/oak"}
  said = subprocess.run([sys.executable, pathlib.Path(holds_all.__code__.co_filename).with_name("chosen.py"), "s"], cwd=own, input="".join(json.dumps(one) + "\n" for one in ({"act": "pin", "id": "s/ash"}, {"act": "group", "id": "s/ash", "name": "Trees"}, new, new)), capture_output=True, text=True, check=True).stdout
  assert json.loads(said.splitlines()[-1])["chosen"] == {"pinned": ["s/oak"], "groups": {"s/oak": "Trees"}, "grouped": ["s/oak"], "aside": []}, said


def trashes(w):
  """A right click removes a session, from the side or from the list of all, after one question: a no keeps it, a yes brings all of it to the trash of this system, and no row of it stays."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  id = furb("sessions", "new"); furb("sessions", "rename", id, "Sew a coat"); furb("--in", id, "say", "Sew a coat"); own = w.base / "home/sessions" / id
  # macOS takes the trash of the one who runs this, whatever HOME says, so what this play put there is taken out again
  bin = pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir, ".Trash") if sys.platform == "darwin" else pathlib.Path(os.environ.get("XDG_DATA_HOME") or pathlib.Path.home() / ".local/share", "Trash/files")

  def asks(row):
    w.until(row); w.press(*w.find(row), 2); w.until("Remove it"); w.press(*w.find("Remove it")); w.until("Move Sew a coat to the trash")
  try:
    asks("Sew a coat +(now|working)"); w.shown("trashes"); w.type("\x1b"); w.until(r"(?s)\A(?!.*Move Sew a coat)"); assert own.exists(), "a no removed it"
    w.resize(68, 50); w.until(r"(?s)\A(?!.*No folder)"); w.type("/sessions\r"); asks("Sew a coat"); w.shown("trashes_narrow"); w.type("\r"); w.until("Sew a coat is in the trash")
    w.resize(198, 50); w.until(r"(?s)to main.*"); w.until(r"(?s)\A(?!.*▪ No folder)"); w.shown("trashes_gone"); assert not own.exists() and (bin / id / "main/log").exists(), "its folder is not in the trash"
  finally: shutil.rmtree(bin / id, ignore_errors=True)


def tends(w):
  """An agent takes the acts of a session, by the second button: he keeps one at the top, puts two into a group that he folds, renames one, pauses two by one press and lets them go on by another, also where the list stands over the room, and retires one after a question. A new name keeps its place, and what he keeps at the top bears a sign."""
  w.resize(198, 50); w.until("to main +script")
  w.type("go\r"); w.until("It is said")
  for name in ("ash", "birch", "cedar", "doug", "elm", "fir", "gorse", "holly", "ivy"): w.type(f"/start_agent {name}\r"); w.until(f"(?m) {name} +idle")
  w.point(9, 9); w.until("9 more idle")

  def picks(row, act):
    w.until(row); w.press(*w.find(row), 2); w.until(act); w.press(*w.find(act)); w.point(20, 1)  # on the folder, since a rest that a press ended is told only once the pointer rests again
  w.press(*w.find("9 more idle")); w.until("show fewer"); w.point(9, 9)
  picks(" ash +idle", "Put it into a group"); w.until("which group"); w.type("Trees\r"); w.until(" Trees.*\n.* ash +idle")
  picks(" birch +idle", "Put it into a group"); w.until("which group"); w.type("Trees\r"); w.until(r"(?s) Trees.*\n.* ash +idle.*\n.* birch +idle")
  picks(" cedar +idle", "Keep it at the top"); w.until(r" main .*\n.* cedar ▴ +idle")
  picks(" cedar ▴ +idle", "Rename it"); w.until("Name this agent"); w.type("\x15oak\r"); w.until(r" main .*\n.* oak ▴ +idle")
  picks(" ash +idle", "Rename it"); w.until("Name this agent"); w.type("\x15yew\r"); w.until(r"(?s) Trees.*\n.* yew +idle"); w.shown("tends")
  w.press(*w.find("show fewer")); w.until(r"\d more idle"); w.point(9, 9)
  w.until("(?s) oak ▴ +idle.* Trees.* yew +idle.* birch +idle")
  picks(" yew +idle", "Choose several"); w.until("1 chosen"); w.press(*w.find(" birch +idle")); w.until("2 chosen"); w.shown("tends_several"); w.resize(68, 50); w.type("\x02"); w.until("pause  stop  archive  retire"); w.shown("tends_narrow"); w.type("\x02"); w.until(r"(?s)\A(?!.*esc ×)"); w.resize(198, 50); w.until("2 chosen"); w.press(*w.find("pause +stop +archive +retire")); w.point(9, 9)
  w.until(" yew +paused"); w.until(" birch +paused"); assert "chosen" not in w.text(), w.text()
  w.type("\x10"); w.until("Search commands"); w.type("birch"); w.until("Go to birch"); w.type("\x1b"); w.until("Message main")  # what a paused agent offers in its row broke the list of ctrl+p
  # over the room of a narrow window the list stays while he arranges it, and those that are all paused go on by one press
  w.resize(68, 50); w.type("\x02"); w.until("esc ×"); picks(" yew +paused", "Choose several"); w.until("go on  stop"); w.press(*w.find(" birch +paused")); w.until("2 chosen"); w.until("go on  stop  archive  retire"); w.shown("tends_resume")
  w.press(*w.find("go on  stop")); w.until(" yew +idle"); w.until(" birch +idle"); w.type("\x02"); w.until(r"(?s)\A(?!.*esc ×)"); w.resize(198, 50); w.until(" yew +idle")
  w.rest(1); w.press(*w.find("Trees")); w.point(9, 9); w.until(r" Trees +2 ▸"); w.shown("tends_folded"); w.press(*w.find(" Trees")); w.until(" yew +idle")
  picks(" birch +idle", "Retire it"); w.until("Retire birch"); w.type("\r"); w.until(r"(?s)\A(?!.* birch +idle)"); w.until(" yew +idle")


def unread(w):
  """A session in which something came since he last looked has a dot, also in a window that began after that, and it stays until he goes there."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  id = furb("sessions", "new", str(w.base)); furb("sessions", "rename", id, "Paint the door"); furb("--in", id, "say", "Paint the door")
  row, home = r"Paint the door +(now|\dm)", f"▪ {w.room.name}"
  w.until(row); assert "● Paint" not in w.text(), "one that he never saw is told as unread"
  def looks():
    since = time.time()
    while not any(json.loads(file.read_text()).get("seen", {}).get(id, 0) > since - 3 for file in w.base.rglob("chosen.json")): w.rest(0.2); assert time.time() - since < 30, "his look was not kept"
  def there(): w.press(*w.find(row)); w.until("(?s)┃ Paint the door.*to main +script"); looks(); w.rest(1); w.press(*w.find(home)); w.until("(?s)┃ Wash the car.*to main +script"); w.point(9, 9); w.until(row)
  there(); w.rest(2); assert "● Paint" not in w.text(), w.text()
  for file in w.base.rglob("chosen.json"): file.write_text(json.dumps({**(kept := json.loads(file.read_text())), "seen": {**kept["seen"], id: time.time() - 20}}))  # he was there a moment ago
  furb("sessions", "rename", id, "Paint the doors"); furb("sessions", "rename", id, "Paint the door"); w.rest(3); assert "● Paint" not in w.text(), "a new name alone is told as something to read:\n" + w.text()
  furb("--in", id, "say", "Saw the wood"); w.until("● " + row); w.shown("unread")
  w.kill(); w.open(); w.until("● " + row); w.type("/sessions\r"); w.until(r"(?s)Waits for you[^\n]*\n[^\n]*● Paint the door[^\n]* new answer"); w.shown("unread_list"); w.type("\x1b"); w.until(r"(?s)\A(?!.*Search sessions)")
  there(); w.until(r"(?s)\A(?!.*● Paint)")


def differ(w):
  """A session that asks him, one that cannot go on and one that is paused each have a sign and words of their own, in the side and in /sessions, and the one that cannot go on another ink than the one that asks. So he sees which one an answer helps."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  env = {**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}
  furb = lambda *words, check=True: subprocess.run([w.furb, *words], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=check).stdout.strip()
  ids = {}
  for says in ("Paint the door", "Saw the wood", "Feed the cat"): furb("sessions", "rename", ids.setdefault(says, furb("sessions", "new", str(w.base))), says); furb("--in", ids[says], "say", says)
  furb("--in", ids["Feed the cat"], "say", "/pause main")
  asks = subprocess.Popen([w.furb, "--in", ids["Paint the door"], "say", "/run await ask(bool, 'May I paint it red?', '@people')"], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # it waits for the end
  broken = w.base / "home/sessions" / ids["Saw the wood"]; furb("--in", ids["Saw the wood"], "say", "/run await bash('echo one')")
  os.kill(struct.unpack("<I", (broken / "lock").read_bytes()[:4])[0], signal.SIGKILL)
  with sqlite3.connect(broken / "main/log") as db: assert db.execute("update log set said = replace(said, 'echo one', 'echo two') where kind = 'bash' and said like '%echo one%'").rowcount, "its past was not changed, so this proves nothing"
  db.close(); (broken / "main/pages").unlink(missing_ok=True); furb("--in", ids["Saw the wood"], "say", "go on", check=False)
  try:
    w.point(9, 9); w.until("(?m)■ Saw the wood +cannot go on$"); w.until("(?m)\\? Paint the door +asks you$"); w.until("(?m)‖ Feed the cat +paused$"); w.shown("differ")
    ink = lambda words: (lambda x, y: w.inks(y)[x - 1])(*w.find(words))
    assert ink("■ Saw the wood") != ink("\\? Paint the door {2,}asks you"), "one ink tells both"
    w.type("/sessions\r"); w.until("Search sessions"); w.until("(?m)^ +\\? Paint the door.*May I paint it red"); w.until("(?m)^ +■ Saw the wood.*cannot go on"); w.until("(?m)^ +‖ Feed the cat.*paused"); w.shown("differ_list")
  finally: furb("--in", ids["Paint the door"], "stop"); asks.wait()


def asks_there(w):
  """The first page of a new session shows in the color of a question which others ask him, and says how many when they are more than its rows. A press goes there."""
  env = {**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}
  furb = lambda *words: subprocess.run([w.furb, *words], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  w.resize(150, 50); w.until("to main +script"); ids, asks = {}, []
  def asked(says):
    furb("sessions", "rename", ids.setdefault(says, furb("sessions", "new", str(w.base))), says)
    asks.append(subprocess.Popen([w.furb, "--in", ids[says], "say", "/run await ask(bool, 'May I paint it red?', '@people')"], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))  # it waits for the end
  try:
    asked("Paint the door"); w.until("(?s)Or go on with.*Paint the door +asks you"); x, y = w.find("asks you +now"); inks = w.inks(y); assert inks[x] != inks[w.find("Or go on with")[0]], "it has the color of all others"; assert "sessions ask you" not in w.text(), w.text(); w.shown("asks_there_one")
    for says in ("Saw the wood", "Feed the cat", "Mend the roof"): asked(says)
    w.until(r"(?s)What shall we do.*\b4 sessions ask you.*Or go on with"); w.shown("asks_there"); w.press(*w.find("4 sessions ask you")); w.until("Search sessions"); w.until(r"(?s)\A(?!.*(What shall we do|Or go on with))"); w.shown("asks_there_list"); w.type("\x1b"); w.until(r"(?s)\A(?!.*Search sessions)")
    w.press(*w.find("Mend the roof +\\? asks you")); w.until("(?s)May I paint it red.*yes")
  finally: [furb("--in", id, "stop") for id in ids.values()]; [one.wait() for one in asks]


def new_talk(w):
  """ctrl+n begins a new talk in this folder and leads back from one with no word yet, and each draft stays where he wrote it. Before the first words the row of the input says the project, a press on it lists all of them, and what he wrote goes along to the one that he picks. A folder that is not there leaves him where he is, with the reason."""
  w.resize(150, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  all_ = lambda: {one["id"]: one["folder"] for one in json.loads(furb("sessions", "--json"))["sessions"]}
  had = all_(); w.type("\x0e"); w.until("What shall we do in"); w.until("⌃N back"); w.shown("new_talk_back"); w.type("\x0e"); w.until("You are welcome")  # the empty one has no row of its own yet
  (shop := w.base / "shop").mkdir(); furb("--in", id_ := furb("sessions", "new", str(shop)), "say", "Saw the wood"); w.until("▪ shop +(now|\\dm)"); had[id_] = ""

  def project(): _, y = w.find("to main +script.*▪ "); line = w.screen.display[y - 1]; return line.index("▪ ", line.index("to main")) + 3, y
  w.type("a draft"); w.until("┃ a draft"); w.type("\x0e"); w.until("What shall we do in"); w.until("to main +script.*▪ " + w.room.name); assert "a draft" not in w.text(), w.text(); w.shown("new_talk")
  assert len(new := {*all_()} - {*had}) == 1, new
  w.type("Paint"); w.until("┃ Paint"); w.type("\x0e"); w.until("┃ a draft"); w.type("\x0e"); w.until("┃ Paint"); assert {*all_()} - {*had} == new, "a second press began one more"
  def opens():
    for _ in range(9):  # a row that comes into the page moves the input
      w.press(*project()); w.rest(1.5)
      if re.search("Search your projects", w.text()): return
    raise AssertionError(w.text())
  opens(); w.until("▪ +shop"); w.shown("new_talk_list")
  w.type(str(w.base / "none") + "\r"); w.until("No session began: .*No such file"); w.until("┃ Paint")
  opens(); w.type("shop\r"); w.until("What shall we do in shop"); w.until("┃ Paint"); w.shown("new_talk_shop"); assert str(shop.resolve()) in {folder for id, folder in all_().items() if id not in had}, all_()
  w.type(" the door\r"); w.until("┃ Paint the door"); w.until("You are welcome"); w.resize(68, 50); w.type("/new\r"); w.until("What shall we do in shop"); w.shown("new_talk_narrow")


def asides(w):
  """While he points at an agent a sign for a new name and one to archive it stand at the end of its row. The second asks nothing, and the work goes on. It stands in a folded row below the others, the key to the next agent goes past it, and a press on it opens it and brings it back. Several go at once, the menu brings one back, and one that asks him shows all the same."""
  w.resize(198, 50); w.until("to main +script"); w.type("go\r"); w.until("It is said")
  for name in ("ash", "birch", "cedar"): w.type(f"/start_agent {name}\r"); w.until(f"(?m) {name} +idle")
  def picks(row, act): w.press(*w.find(row), 2); w.until(act); w.press(*w.find(act)); w.point(20, 1)
  was, since = [], time.monotonic()
  while time.monotonic() - since < 10:  # who ended last stands first, and on a busy machine the first work of each ends late
    if (now := re.findall(r" (ash|birch|cedar) +idle", w.text())) != was or len(now) < 3: was, since = now, time.monotonic()
    w.rest(0.3)
  def points():
    for _ in range(20):  # until the row stands still below the pointer
      w.point(9, 9); w.point(*w.find("ash +idle")); w.rest(1)
      if re.search("ash +idle +¶ ×", w.text()): return
    raise AssertionError(w.text())
  points(); w.shown("asides_cross"); w.press(*w.find("¶ ×")); w.until("Name this agent"); w.type("\x1b"); w.until(r"(?s)\A(?!.*Name this agent)"); points(); w.press(*w.find("×")); w.until("ash is archived"); w.until(r"Archived +1 ▸"); w.until(r"(?s)\A(?!.*ash +idle)")
  w.press(*w.find("Archived +1")); w.until(r"Archived\b.*\n.* ash +idle"); w.point(9, 9); w.shown("asides")
  at, seen = "main", set()
  for _ in range(9):  # the one that spoke last stands first, so on a busy machine the order can change between two keys
    w.type("\x1b[Z"); w.until(rf"to (?!{at} )\w+ +script"); at = re.search(r"to (\w+) +script", w.text())[1]; seen.add(at)
    if seen == {"cedar", "birch", "main"}: break
  assert seen == {"cedar", "birch", "main"}, seen
  w.until(r"Archived\b.*\n.* ash +idle"); w.press(*w.find("ash +idle")); w.until("to ash +"); w.until(r"(?s)\A(?!.*Archived)")
  picks("ash +idle", "Archive it"); w.until("to main +script"); w.until(r"Archived\b.*\n.* ash +idle"); w.press(*w.find("Archived")); w.until(r"Archived +1 ▸")
  picks("birch +idle", "Choose several"); w.until("1 chosen"); w.press(*w.find("all  cancel")); w.until("3 chosen"); w.shown("asides_several"); w.press(*w.find("archive +retire")); w.point(9, 9); w.until(r"Archived +3 ▸"); w.shown("asides_folded")
  w.press(*w.find("Archived")); w.until("birch +idle"); picks("birch +idle", "Bring it back"); w.until(r"(?s) birch +idle.*Archived"); w.press(*w.find("Archived")); w.until(r"Archived +2 ▸")
  env = {**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}
  id = json.loads(subprocess.run([w.furb, "sessions", "--json"], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout)["sessions"][0]["id"]
  asks = subprocess.Popen([w.furb, "--in", id, "say", """/run talk('cedar', command="/run await ask(bool, 'May I paint it red?', '@people')")"""], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  try: w.until(r"(?s) cedar +asks you.*Archived +1 ▸"); w.shown("asides_asks")
  finally: subprocess.run([w.furb, "--in", id, "stop"], env=env, stdin=subprocess.DEVNULL, capture_output=True); asks.wait()


def talks(w):
  """A session of several agents is one row in the list of another one, with how many work. He finds one of them by its name in the list of all, and what he keeps at the top, or what asks him, has a row: he names it, goes there, comes back, and puts it away after a question."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  (shop := w.base / "shop").mkdir(); id = furb("sessions", "new", str(shop)); furb("sessions", "rename", id, "Paint the door")
  furb("--in", id, "say", "Paint the door"); furb("--in", id, "say", "/start_agent ash"); furb("--in", id, "say", "@ash saw the wood")
  time = "( +(now|\\dm( ago)?|working|idle))* *$"; at = lambda name: "(?m)(?<=.{145}) " + name + time  # in the side alone, since the input names an agent too
  w.until(at("Paint the door")); w.point(9, 9); w.type("/sessions\r"); w.until("Search sessions"); w.type("ash"); w.until("ash .*(now|idle)", 60); w.shown("talks")
  assert not any("ash" in row[150:] for row in w.text().split("\n")), w.text()

  def picks(row, act):
    w.rest(1); w.until(row); w.rest(0.5); w.press(*w.find(row), 2); w.until(act); w.press(*w.find(act)); w.point(20, 1)  # the side of the window before stands for a moment, and what he chose is read after the first rows
  w.press(*w.find("ash .*(now|idle)")); w.until("to ash +script")
  picks(at("ash"), "Keep it at the top"); w.until("ash ▴"); w.press(*w.find(f"▪ {w.room.name}")); w.until("(?s)┃ Wash the car.*to main +script"); time = "( ▴)?" + time
  picks(at("ash"), "Rename it"); w.until("Name this agent"); w.type("\x15oak\r"); w.until(at("oak")); w.until(r"(?s)\A(?!.* ash )")
  w.press(*w.find(at("oak"))); w.until("(?s)┃ saw the wood.*to oak +script"); w.point(9, 9); w.shown("talks_there")
  w.press(*w.find(f"▪ {w.room.name}")); w.until("(?s)┃ Wash the car.*to main +script")
  picks(at("oak"), "Archive it"); w.until("oak is archived"); w.until(r"(?s)\A(?!.* oak +(now|\dm|idle))"); w.point(9, 9); w.type("/sessions\r"); w.until("Search sessions"); w.type("oak"); w.until("(?m)^ +oak +shop"); w.shown("talks_aside"); w.press(*w.find("oak +shop"), 2); w.until("Go there"); w.press(*w.find("Go there")); w.until("to oak +script"); w.until(r"(?s)\A(?!.*Search sessions)")
  w.press(*w.find(f"▪ {w.room.name}")); w.until("(?s)┃ Wash the car.*to main +script")
  picks(at("oak"), "Retire it"); w.until("Retire oak"); w.type("\r"); w.until(r"(?s)\A(?!.* oak )"); w.until(at("Paint the door"))
  for name in "elm", "fir": furb("--in", id, "say", f"/start_agent {name}"); furb("--in", id, "say", f"@{name} hello"); furb("--in", id, "say", f"""/run talk('{name}', command="/run await bash('sleep 99')")""")
  w.until("Paint the door +2 at work"); w.point(9, 9); w.shown("talks_work")
  new = type(w)(w.base, 68, 45, words=("--in", furb("sessions", "new", str(shop)))); new.until("(?s)Or go on with.*Paint the door +2 at work"); assert not re.search("(?m) (elm|fir) +(now|working|idle)", new.text()), new.text(); new.shown("talks_first"); new.kill()
  subprocess.Popen([w.furb, "--in", id, "say", """/run talk('elm', command="/run await ask(bool, 'May I paint it red?', '@people')")"""], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  w.until("elm +asks you"); assert not re.search("(?m) fir +(now|working|idle)", w.text()), w.text(); w.shown("talks_asks")

def goes_back(w):
  """He goes to another session and one step back leads to the one before, with its page, its side and the draft that he left there: by alt+left, by the side button of a mouse, also over a draft, and by the list, which names it. In a draft alt+left goes by a word."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  (shop := w.base / "shop").mkdir(); id = furb("sessions", "new", str(shop)); furb("sessions", "rename", id, "Paint the door"); furb("--in", id, "say", "Saw the wood")
  row = r"(?m) Paint the door +(now|\dm|working)"
  def there(shows="back to"):
    w.until(row); at = w.find(row); w.point(*at); w.until("Paint the door +¶"); w.press(*at)  # the page of before stands until this window has the list, and takes no press
    w.until("(?s)┃ Saw the wood.*to main +script"); w.until(shows)
  def back(): w.until("(?s)┃ Wash the car.*┃ half a draft.*to main +script"); w.until(row)
  w.type("half a draft"); w.until("┃ half a draft"); there(); w.point(9, 9); w.shown("goes_back"); w.type("\x1b[1;3D"); back(); w.shown("goes_back_there")
  there(); w.type("two words"); w.until("┃ two words"); w.type("\x1b[1;3D"); w.rest(1); assert "two words" in w.text(), w.text(); w.type("\x1b[<128;9;9M\x1b[<128;9;9m"); back()
  there("┃ two words"); w.type("\x15"); w.until(r"(?s)\A(?!.*two words)"); w.type("\x10go back"); w.until(way := f"Go back to {w.room.name}"); w.shown("goes_back_list"); w.press(*w.find(way)); back()


def opens(w):
  """A press on a project opens it: an empty input, the project in its row, and the sessions of that project below. None of them opens or wakes. Its sign folds it, as the arrow says that comes there under the pointer."""
  w.resize(198, 55); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  (shop := w.base / "shop").mkdir(); ids = {}
  for says in ("Paint the door", "Saw the wood", "Feed the cat"): furb("sessions", "rename", ids.setdefault(says, furb("sessions", "new", str(shop))), says); furb("--in", ids[says], "say", says)
  for says in ids: w.until(rf"(?m) {says} +(now|\dm)")
  for id in ids.values(): os.kill(struct.unpack("<I", (w.base / "home/sessions" / id / "lock").read_bytes()[:4])[0], signal.SIGKILL)
  how = lambda: {one["id"]: one["state"] for one in json.loads(furb("sessions", "--json"))["sessions"] if one["id"] in ids.values()}
  head = r"(?m)▪ shop *$"; w.until(head); end = time.monotonic() + 20
  while {*how().values()} != {"ended"}: assert time.monotonic() < end, how(); w.rest(0.2)
  x, y = w.find(head); w.point(x + 3, y); w.until("▾ shop"); w.until("click to begin in it"); w.shown("opens_points"); w.press(x, y); w.until("shop +3 ▸"); w.point(9, 9); w.until("▪ shop +3 ▸"); w.press(*w.find("3 ▸")); w.point(9, 9); w.until("(?m) Feed the cat +"); w.until(head)
  w.press(*(lambda x, y: (x + 3, y))(*w.find(head))); w.until("What shall we do in shop"); w.until("to main +script.*▪ shop"); w.point(9, 9)
  for says in ids: w.until(f"(?s)Or go on with.*{says}.*┃ Describe a task")
  w.shown("opens"); assert {*how().values()} == {"ended"}, how(); w.resize(68, 50); w.until("What shall we do in shop"); w.shown("opens_narrow")


def carried(w):
  """Words of an agent here to one in another session say at their own row that they wait there, and then that they were read."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  (shop := w.base / "shop").mkdir(); id = furb("sessions", "new", str(shop)); furb("--in", id, "say", "Paint the door"); furb("--in", id, "say", "/pause main")
  w.type(f"/run say('Is the barn red?', 'main@{id}')\r"); w.until("main to main@.*Is the barn red.* queued"); w.shown("carried"); assert " read " not in w.text(), w.text()
  furb("--in", id, "say", "/resume main"); w.until("main to main@.*Is the barn red.* read "); w.shown("carried_read")


def logo(w):
  """A project whose repository holds a logo stands with it, small, before its name, and one that has none with a mark. A terminal that draws nothing shows the mark for both."""
  part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
  image = b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", 40, 40, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress((b"\0" + b"\xff\x80\x10" * 40) * 40)) + part(b"IEND", b"")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  for name in "shop", "barn":
    (w.base / name / ".git").mkdir(parents=True); (w.base / name / ".git/HEAD").write_text("ref: refs/heads/red\n"); (w.base / name / "docs").mkdir()
    furb("sessions", "rename", furb("sessions", "new", str(w.base / name)), f"Paint the {name}")
  (w.base / "shop/docs/Logo.png").write_bytes(image)
  w.until("▪ shop"); w.until("▪ barn"); assert not w.images(), w.images()
  w.rest(1); w.kill(); w.size, w.raw, w.terminal = (198, 50), b"", "kitty(0.41.1)"; w.open()
  w.until("(?m)\U0010eeee[^ \n]*\U0010eeee[^ \n]*shop"); w.until("▪ barn"); w.shown("logo")
  assert [one[:2] for one in w.images().values()] == [(2, 1)], w.images().keys()

WINDOWS = {
  "logo": ('say("You are welcome.")', logo),
  "differ": ('say("You are welcome.")', differ),
  "arranges": ('say("You are welcome.")', arranges),
  "starts": ('say("You are welcome.")', starts),
  "nowhere": ('say("You are welcome.")', nowhere),
  "tends": ('say("It is said.")', tends),
  "asides": ('say("It is said.")', asides),
  "holds_all": ('say("You are welcome.")', holds_all),
  "trashes": ('say("You are welcome.")', trashes),
  "lists_all": ('say("You are welcome.")', lists_all),
  "sorts_all": ('say("You are welcome.")', sorts_all),
  "seeks": ('say("You are welcome.")', seeks),
  "unread": ('await bash("sleep 2")\nsay("You are welcome.")', unread),
  "new_talk": ('say("You are welcome.")', new_talk),
  "asks_there": ('say("You are welcome.")', asks_there),
  "carried": ('say("You are welcome.")', carried),
  "talks": ('say("You are welcome.")', talks),
  "goes_back": ('say("You are welcome.")', goes_back),
  "opens": ('say("You are welcome.")', opens),
}
WINDOW_PLANTS = {
  "logo": ("titled(path) == title), None) if me.cell", "titled(path) == title), None) if False"),
  "differ": ("elif sign_: lead = icon(sign_, look_)", "elif sign_: pass"),
  "asides": ("def apart(agent, rank): return rank != 0 and", "def apart(agent, rank): return False and"),
  "seeks": ('@key("ctrl+r")', '@key("alt+f9")'),
  "holds_all": ('one.get("state") == "asks" or one["id"] ==', 'one["id"] =='),
  "lists_all": ('"bash": "running a command"', '"bash": ""'),
  "sorts_all": ('a.name.lower() if by == "name" else', '0 if by == "name" else'),
  "trashes": ("'its files go along'}\"): does", "'its files go along'}\") and not id: does"),
  "nowhere": ('one["project"] or "No folder"', 'one["project"] or one["folder"]'),
  "tends": ('  for agent in living():', '  groups = {}\n  for agent in living():'),
  "arranges": ('or not one["archived"] and one["id"] not in told.away and has_row(one)]', "or True]"),
  "starts": ("return told.chosen or own.chose", "return told.chosen"),
  "unread": ("return bool(seen) and one[", "return False and one["),
  "asks_there": ('""] * (asks > 3)', '""] * (asks > 9)'),
  "carried": ('if got == "read": reads.rows', 'if False: reads.rows'),
  "new_talk": ('(text_ := told.chosen.get("carried", {}).get(self_))', '(text_ := "")'),
  "talks": ('return not of_agent(one["id"]) or one.get("state")', 'return True or one.get("state")'),
  "goes_back": ('if not back: tell(act="came"', 'if False: tell(act="came"'),
  "opens": ("on=opens if placed(whose) else folds", "on=folds"),
}

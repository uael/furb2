"""What the kit projects shows in the real window: his sessions under their projects, those of his other machines, his repositories on GitHub and what a right click does there. The first words of a person that name some work name the session once, beside the reply to them, and nothing that goes wrong there is told to the agent."""
import contextlib, json, math, os, pathlib, pwd, re, shutil, signal, sqlite3, struct, subprocess, sys, time, zlib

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
  picks("Cut", "Choose several"); w.until("1 chosen"); w.press(*w.find("Paint the door( ▴)? +shop")); w.until("2 chosen"); w.shown("arranges_several")
  w.press(*w.find("pause +stop")); w.point(9, 9)
  w.until("Cut( ▴)? +blue +paused"); w.until("Paint the door( ▴)? +shop +paused"); assert "chosen" not in w.text(), w.text(); picks("Cut", "Let it go on"); w.until(r"Cut( ▴)? +blue +(now|\dm|working)")
  os.kill(struct.unpack("<I", (w.base / "home/sessions" / ids["Saw the wood"] / "lock").read_bytes()[:4])[0], signal.SIGKILL)
  for _ in range(20):  # until the list says that it ended
    w.rest(1); w.press(*w.find("Cut( ▴)? +blue"), 2); w.until("Rename it"); offers = "Pause it" in w.text(); w.type("\x1b"); w.until(r"(?s)\A(?!.*Rename it)")
    if not offers: break
  assert not offers, "one that ended offers a pause, which would begin its furb"
  # the same acts by a word, on the session that he looks at
  w.type("/pin\r"); w.until("▪ room ▴"); w.type("/pin no\r"); w.until(r"(?s)▪ room(?! ▴)(?!.*▪ room ▴)")
  w.type("/group Winter\r"); w.until(r"(?s)\A(?=.*▪ Winter)(?!.*▪ room)"); w.shown("arranges_words"); w.type("/group\r"); w.until("▪ room")
  w.resize(68, 50); w.type("\x02"); w.until("Cut( ▴)? +blue"); w.shown("arranges_narrow"); w.type("\x02"); w.until(r"(?s)\A(?!.*esc ×)"); w.resize(198, 50); w.until("Paint the door( ▴)? +shop")
  w.point(*w.find("Paint the door( ▴)? +shop")); w.until("Paint the door( ▴)? +shop +¶ ×"); w.shown("arranges_cross"); w.point(*w.find("×")); w.until("click to archive"); w.press(*w.find("×")); w.until("Paint the door is archived")
  w.point(9, 9); w.until(r"(?s)\A(?!.*Paint the door( ▴)? +shop)"); w.type("/sessions\r"); w.until("Search sessions"); w.until("1 archived")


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
    w.type("cat"); w.until(r"Sessions +1 found +esc ×"); w.until(r"(?m)^ +Feed the cat +barn"); w.shown("lists_all_found"); w.type("\x1b"); w.until(r"(?s)\A(?!.*Search sessions)"); w.resize(68, 50); w.type("/sessions\r"); w.until(r"Working(.*\n)+ +Saw the wood"); w.shown("lists_all_narrow"); w.press(*w.find("esc ×")); w.until(r"(?s)\A(?!.*Search sessions)")
    new = type(w)(w.base, 68, 45, words=("--in", furb("sessions", "new", str(w.base / "barn")))); new.until("(?s)Or go on with.*▪ Saw the wood"); new.shown("lists_all_first"); new.kill()
    w.resize(198, 50); shutil.rmtree(w.base / "barn"); w.until("Feed the cat +barn +folder gone"); w.press(*w.find("Feed the cat +barn +folder gone")); w.until("Feed the cat cannot open: its folder is gone from"); w.shown("lists_all_gone")  # the window stays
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
  new.type("\x12"); new.until("Search what you sent in this project"); new.until(r"(?s)Sand the door *\n.*Saw the wood +Red *\n.*Paint the door +Red +\+2 lines"); new.until(r"Messages +esc"); new.shown("seeks")
  new.type("\x12"); new.rest(0.5); new.type("coat wait"); new.until("1 found +esc"); new.until("and wait for the +Red"); new.shown("seeks_found")
  new.type("\r"); new.until("┃ Paint the door"); new.until("3 of 3  from Red"); new.type("\x1b"); new.until("┃ half a wo"); new.until(r"(?s)\A(?!.*3 of 3)")
  new.type("\x15saw"); new.until("┃ saw"); new.type("\x12"); new.until("1 found +esc"); new.type("\r"); new.until("┃ Saw the wood"); new.type("\x1b[B"); new.until("1 of 3"); new.until("┃ Sand the door"); new.kill()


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
    asks("Sew a coat +(now|working)"); w.shown("trashes"); w.type("\r"); w.until(r"(?s)\A(?!.*Move Sew a coat)"); w.rest(0.5); assert own.exists(), "enter alone removed it"
    w.resize(68, 50); w.until(r"(?s)\A(?!.*No folder)"); w.type("/sessions\r"); asks("Sew a coat"); w.shown("trashes_narrow"); w.type("yes\r"); w.until("Sew a coat is in the trash")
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
  picks(" birch +idle", "Retire it"); w.until("Retire birch"); w.type("yes\r"); w.until(r"(?s)\A(?!.* birch +idle)"); w.until(" yew +idle")
  # the same acts by a word, on the agent that he looks at
  w.press(*w.find(" yew +idle")); w.until("to yew +"); w.type("/group\r"); w.until("yew stands in no group"); w.until(r"(?s)\A(?!.* Trees)"); w.type("/pin\r"); w.until(" yew ▴ +idle"); w.type("/pin no\r"); w.until("yew is no longer kept"); w.until(r"(?s)\A(?!.* yew ▴)")


def unread(w):
  """A session in which something came since he last looked has a dot, also in a window that began after that, and it stays until he goes there."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  id = furb("sessions", "new", str(w.base)); furb("sessions", "rename", id, "Paint the door"); furb("--in", id, "say", "Paint the door")
  row, home = r"Paint the door( +\S+)? +(now|\dm)", f"▪ {w.room.name}"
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
  time = "( +(shop|now|\\dm( ago)?|working|idle))* *$"; at = lambda name: "(?m)(?<=.{145}) " + name + time  # in the side alone, since the input names an agent too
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
  picks(at("oak"), "Retire it"); w.until("Retire oak"); w.type("yes\r"); w.until(r"(?s)\A(?!.* oak )"); w.until(at("Paint the door"))
  for name in "elm", "fir": furb("--in", id, "say", f"/start_agent {name}"); furb("--in", id, "say", f"@{name} hello"); furb("--in", id, "say", f"""/run talk('{name}', command="/run await bash('sleep 99')")""")
  w.until("Paint the door( +\\S+)? +2 (agents )?working"); w.point(9, 9); w.shown("talks_work")
  new = type(w)(w.base, 68, 45, words=("--in", furb("sessions", "new", str(shop)))); new.until("(?s)Or go on with.*Paint the door( +\\S+)? +2 (agents )?working"); assert not re.search("(?m) (elm|fir) +(now|working|idle)", new.text()), new.text(); new.shown("talks_first"); new.kill()
  subprocess.Popen([w.furb, "--in", id, "say", """/run talk('elm', command="/run await ask(bool, 'May I paint it red?', '@people')")"""], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  w.until("elm +asks you"); assert not re.search("(?m) fir +(now|working|idle)", w.text()), w.text(); w.shown("talks_asks")

def goes_back(w):
  """He goes to another session and one step back leads to the one before, with its page, its side and the draft that he left there: by alt+left, by the side button of a mouse, also over a draft, and by the list, which names it. In a draft alt+left goes by a word."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  (shop := w.base / "shop").mkdir(); id = furb("sessions", "new", str(shop)); furb("sessions", "rename", id, "Paint the door"); furb("--in", id, "say", "Saw the wood")
  row = r"(?m) Paint the door( +\S+)? +(now|\dm|working)"
  def there(shows="back to"):
    w.until(row); at = w.find(row); w.point(*at); w.until("Paint the door( +\\S+)? +¶"); w.press(*at)  # the page of before stands until this window has the list, and takes no press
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
  """A project whose repository holds a logo stands with it, small, before its name, and one that has none with a mark. On each paper it is one that is seen there: the file named for that paper, or a logo of one ink in the ink of that paper, with no box behind it. It changes with the paper while the window stands. A terminal that draws nothing shows the mark for each."""
  part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
  image = lambda color: b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", 40, 40, 8, 6, 0, 0, 0)) + part(b"IDAT", zlib.compress(b"".join(b"\0" + b"".join(bytes(color) if 14 <= math.dist((x, y), (19.5, 19.5)) <= 20 else bytes(4) for x in range(40)) for y in range(40)))) + part(b"IEND", b"")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  black, white, orange, blue = (0, 0, 0, 255), (255, 255, 255, 255), (255, 128, 16, 255), (128, 192, 255, 255)
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  for name, files in {"shop": {"Logo.png": orange}, "barn": {}, "mill": {"logo.png": black}, "pond": {"mark.png": black, "mark-dark.png": blue}, "gate": {"icon_dark.png": black, "icon_light.png": white}}.items():
    (w.base / name / ".git").mkdir(parents=True); (w.base / name / ".git/HEAD").write_text("ref: refs/heads/red\n"); (w.base / name / "docs").mkdir()
    for file, color in files.items(): (w.base / name / "docs" / file).write_bytes(image(color))
    furb("sessions", "rename", furb("sessions", "new", str(w.base / name)), f"Paint the {name}")
  for name in "shop", "barn", "mill", "pond", "gate": w.until(f"▪ Paint the {name}")
  assert not w.images(), w.images()

  def inks():
    """The colors of the logo before each name, as the terminal holds it."""
    made = {}
    for row in w.screen.buffer.values():
      line = [row[x] for x in range(w.screen.columns)]
      if not (name := re.search("Paint the (shop|mill|pond|gate)", "".join(one.data[:1] for one in line))) or not (cell := next((one for one in line if one.data[:1] == "\U0010eeee"), None)): continue
      wide, high, data, _ = w.images()[int(cell.fg, 16)]
      at, across = data.index(b"IDAT"), int.from_bytes(data[16:20], "big")
      raw = zlib.decompress(data[at + 4:at + 4 + int.from_bytes(data[at - 4:at], "big")])
      assert (wide, high) == (2, 1), (wide, high)
      made[name[1]] = {tuple(raw[y * (4 * across + 1) + 1 + x:][:3]) for y in range(len(raw) // (4 * across + 1)) for x in range(0, 4 * across, 4) if raw[y * (4 * across + 1) + 4 + x] > 128}
    return made
  dark = {"shop": {orange[:3]}, "mill": {(232, 230, 227)}, "pond": {blue[:3]}, "gate": {white[:3]}}
  light = {"shop": {orange[:3]}, "mill": {black[:3]}, "pond": {black[:3]}, "gate": {black[:3]}}
  def stand(those):
    end = time.monotonic() + 60
    while (got := inks()) != those: assert time.monotonic() < end, f"{got}, and not {those}"; w.rest(0.2)
  w.rest(1); w.kill(); w.size, w.raw, w.terminal, w.paper = (198, 50), b"", "kitty(0.41.1)", "#16161c"; w.open()
  w.until("(?m)\U0010eeee[^ \n]*\U0010eeee[^ \n]*Paint the shop"); w.until("▪ Paint the barn"); stand(dark); w.shown("logo")
  for paper, those in ("#ffffff", light), ("#16161c", dark): w.paper = paper; w.type(f"\x1b[?997;{1 + (those is light)}n"); stand(those)
  w.resize(68, 50); w.until(r"(?s)\A(?!.*Paint the)"); w.type("\x02"); w.until("Paint the barn"); stand(dark); w.shown("logo_narrow")

# Sessions of other machines.

SSH = """#!/bin/sh
# In place of ssh: mini is a home beside this one, and each other machine sleeps.
while [ "$1" != -- ]; do shift; done
name=$2; shift 2
[ "$name" = mini ] || {{ echo "ssh: connect to host $name port 22: Operation timed out" >&2; exit 255; }}
cd "{base}" && exec env FURB_HOME="{base}/mini" PATH="{base}/there:$PATH" sh -c "$*"
"""

def lists_far(w):
  """He names two machines in the setting while the window is open. The session of the one that runs comes into the list with its state, a question there shows, the one that sleeps is told as away, and a press goes on in that session, where his next word arrives. A new name that he gives it from here is its name there."""
  tools, there, mini, shop = (w.base / name for name in ("tools", "there", "mini", "shop"))
  w.until("to main +script"); w.kill(); w.daemon()
  for one in tools, there, shop: one.mkdir()
  shutil.copytree(w.base / "home", mini, symlinks=True, ignore=shutil.ignore_patterns("sessions", "state"))
  (tools / "ssh").write_text(SSH.format(base=w.base)); (tools / "ssh").chmod(0o755); (there / "furb").symlink_to(w.furb)
  env = {**os.environ, "FURB_HOME": str(mini), "FURB_AGENT": ""}
  furb = lambda *words: subprocess.run([w.furb, *words], cwd=shop, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True, timeout=120).stdout.strip()
  try:
    furb("say", "Wash the car"); id = json.loads(furb("sessions", "--json"))["sessions"][0]["id"]; furb("sessions", "rename", id, "Clean car")
    w.size, w.env = (198, 50), {"PATH": f"{tools}:{os.environ['PATH']}"}; w.open(); w.until("to main +script")
    settings = w.base / "home/furb.toml"; settings.write_text((settings.read_text() if settings.exists() else "") + '\nkits.projects.machines = ["mini", "asleep"]\n')
    w.until("Clean car on mini"); w.type("go\r"); w.until("You are welcome")
    w.until(r"▪ mini *\n.*Clean car +shop"); w.shown("lists_far")
    w.press(*w.find("Clean car +shop"), 2); w.until("Rename it"); assert "Pause it" not in w.text(), w.text(); w.shown("lists_far_menu"); w.press(*w.find("Rename it")); w.until("Name this session"); assert "Clean car on mini" not in w.text(), w.text()
    w.type("\x15Red door\r"); w.until("Red door +shop"); assert json.loads(furb("sessions", "--json"))["sessions"][0]["name"] == "Red door"
    asks = subprocess.Popen([w.furb, "say", "/run await ask(bool, 'May I wax it?', '@people')"], cwd=shop, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try: w.until("(?m)Red door +shop.* asks")
    finally: asks.kill(); asks.wait()
    w.type("/sessions\r"); w.until("Search sessions"); w.until("asleep.* away"); w.until(r"\? Red door +mini +May I wax it"); w.shown("lists_far_all"); w.type("\x1b"); w.until(r"(?s)\A(?!.*Search sessions)")
    w.press(*w.find("Red door +shop")); w.until("Wash the car"); w.until("answers main"); w.type("\r"); w.until("to main +script"); w.type("And the wheels\r"); w.until("And the wheels")
    for _ in range(200):
      if any("And the wheels" in said for said in _said(mini, id)): break
      w.rest(0.1)
    else: raise AssertionError(f"his word did not reach the other machine: {_said(mini, id)}")
  finally:
    subprocess.run(["pkill", "-KILL", "-f", f"serve {shop}"])

def on_machine(w):
  """Before the first words the row of the input says on which machine they go to work, and a press there lists those that his ssh knows and no host of git. One that sleeps leaves him where he is and says why. On mini a session begins with what he wrote, in no folder or in a project that he has there, the same press leads back to the session that he left, and that machine stands in his list from then on."""
  tools, there, mini, shop = (w.base / name for name in ("tools", "there", "mini", "shop"))
  w.until("to main +script"); w.kill(); w.daemon()
  for one in tools, there, shop: one.mkdir()
  shutil.copytree(w.base / "home", mini, symlinks=True, ignore=shutil.ignore_patterns("sessions", "state"))
  (tools / "ssh").write_text(SSH.format(base=w.base)); (tools / "ssh").chmod(0o755); (there / "furb").symlink_to(w.furb)
  furb = lambda *words: subprocess.run([w.furb, *words], cwd=shop, env={**os.environ, "FURB_HOME": str(mini), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True, timeout=120).stdout.strip()
  def opens(at): w.rest(1); w.press(*w.find(rf"(?<=   ){at}(?=   | *$)")); w.until("Search your machines")
  try:
    furb("say", "Wash the car")
    w.size, w.env = (150, 40), {"PATH": f"{tools}:{os.environ['PATH']}"}; w.open(); w.until("to main +script.*   here   ▪ " + w.room.name); w.type("Paint it"); w.until("┃ Paint it")
    opens("here"); w.until("this machine +you are here"); w.until("(?m)^ +mini "); assert "github.com" not in w.text() and "corp" not in w.text(), w.text(); w.shown("on_machine")
    w.type("asleep\r"); w.until("No session began on asleep: Operation timed out", 30); w.until("┃ Paint it"); w.shown("on_machine_away")
    opens("here"); w.press(*w.find("(?<=  )mini(?= )")); w.until("to main +script.*   mini", 60); w.until("┃ Paint it"); w.shown("on_machine_there")
    opens("mini"); w.until("mini +you are here"); w.shown("on_machine_back"); w.press(*w.find("this machine")); w.until("to main +script.*   here   ▪ " + w.room.name, 60); w.until("┃ Paint it")
    opens("here"); w.until("shop on mini +1 session", 60); w.shown("on_machine_places"); w.press(*w.find("shop on mini")); w.until("What shall we do in shop", 60); w.until("to main +script.*   mini"); w.until("┃ Paint it"); w.shown("on_machine_shop")
    w.type("\r"); w.until("You are welcome")
    assert "asleep" not in (w.base / "home/state/projects/been.json").read_text(), "one that he never reached stands in his list"
    assert any("Paint it" in said for one in json.loads(furb("sessions", "--json"))["sessions"] if one["folder"] == str(shop.resolve()) for said in _said(mini, one["id"])), "his words did not reach a session of shop there"
  finally:
    subprocess.run(["pkill", "-KILL", "-f", f"serve (/private)?({shop}|{mini})"])

def _said(home, id):
  with contextlib.closing(sqlite3.connect(f"file:{home / 'sessions' / id / 'main/log'}?mode=ro", uri=True)) as log: return [json.loads(one)[4] for one, in log.execute("select said from entry where kind = 'message'")]

WAY = """#!{python}
# In place of the program of another kit that leads to mini with no ssh: its first line says what it is for.
import json, os, subprocess, sys
line = sys.stdin.buffer.raw.readline(); words = json.loads(line).get("sessions")
env = {{**os.environ, "FURB_HOME": "{base}/mini", "FURB_AGENT": ""}}
if words is not None: sys.exit(subprocess.run(["{furb}", "sessions", *(["--json", "--watch"] if words is True else [one.replace("~", "{base}") for one in words])], cwd="{base}", env=env).returncode)
run = subprocess.Popen(["{furb}", "socket"], cwd="{base}", env=env, stdin=subprocess.PIPE)
while line: run.stdin.write(line); run.stdin.flush(); line = sys.stdin.buffer.raw.readline()
run.stdin.close(); run.wait()
"""

def leads_far(w):
  """He names no machine and has no ssh. A program that comes into the folder ways while the window is open brings the sessions of mini, and a press goes on there. What he archives there from here leaves his list, and comes back with it."""
  mini, shop, ways, tools = w.base / "mini", w.base / "shop", w.base / "home/ways", w.base / "tools"
  w.until("to main +script"); w.kill(); w.daemon()
  for one in shop, ways, tools: one.mkdir()
  shutil.copytree(w.base / "home", mini, symlinks=True, ignore=shutil.ignore_patterns("sessions", "state", "ways"))
  (tools / "ssh").write_text("#!/bin/sh\necho no ssh here >&2; exit 255\n"); (tools / "ssh").chmod(0o755)
  furb = lambda *words: subprocess.run([w.furb, *words], cwd=shop, env={**os.environ, "FURB_HOME": str(mini), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True, timeout=120).stdout.strip()
  try:
    furb("say", "Wash the car"); id = json.loads(furb("sessions", "--json"))["sessions"][0]["id"]; furb("sessions", "rename", id, "Clean car")
    w.size, w.env = (198, 50), {"PATH": f"{tools}:{os.environ['PATH']}"}; w.open(); w.until("to main +script"); assert "Clean car" not in w.text(), w.text()
    way = ways / "mini"; (ways / ".mini").write_text(WAY.format(python=sys.executable, base=w.base, furb=w.furb)); (ways / ".mini").chmod(0o755); (ways / ".mini").rename(way)
    w.until("Clean car on mini", 60); w.type("go\r"); w.until("You are welcome"); w.until(r"▪ mini *\n.*Clean car +shop"); w.shown("leads_far")
    w.press(*w.find("Clean car +shop"), 2); w.until("Archive it"); w.press(*w.find("Archive it")); w.until("Clean car on mini is archived"); w.point(9, 9); w.until(r"(?s)\A(?!.*Clean car +shop)"); mine = lambda: json.loads(furb("sessions", "--json"))["sessions"][0]
    for _ in range(100):
      if mine()["archived"]: break
      w.rest(0.1)
    else: raise AssertionError(f"it is not archived there: {mine()}")
    w.rest(3); furb("sessions", "archive", "--off", id); w.until("Clean car +shop")
    w.press(*w.find("Clean car +shop")); w.until("Wash the car"); w.until("to main +script"); w.type("And the wheels\r"); w.until("And the wheels")
    for _ in range(200):
      if any("And the wheels" in said for said in _said(mini, id)): break
      w.rest(0.1)
    else: raise AssertionError(f"his word did not reach the other machine: {_said(mini, id)}")
  finally:
    subprocess.run(["pkill", "-KILL", "-f", f"serve (/private)?({shop}|{mini})"])

# His repositories on GitHub.

GH = '''#!/bin/sh
echo "$@" >> "$0.said"
[ -e "$0.out" ] && { echo "To get started with GitHub CLI, please run:  gh auth login" >&2; exit 4; }
case "$1 $2" in
  "api "*) echo '[["ada/shop", "Sells cats"], ["ada/red-door", "A door that opens by itself"], ["ada/hall", null]]' ;;
  "repo clone") while [ ! -e "$0.go" ]; do sleep 0.1; done
    [ "$3" = ada/hall ] && { echo "fatal: the hall is locked" >&2; exit 1; }
    mkdir "$4" && cd "$4" && git init -q && git remote add origin "https://github.com/$3.git" ;;
esac
'''

def fetches(w):
  """A press on the project shows his repositories on GitHub below his projects, without the one that stands here, each with the folder in which it goes. One that fails says why. One that he picks says that it comes, and once it stands a press begins a session there with what he wrote. With no sign-in one row says what is missing."""
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  code = w.base / "code/github.com/ada"; shop = code / "shop"; shop.mkdir(parents=True)
  subprocess.run("git init -q && git remote add origin git@github.com:ada/shop.git", shell=True, cwd=shop, check=True)
  other = furb("sessions", "new", str(shop)); furb("--in", other, "say", "Feed the cat"); furb("sessions", "rename", other, "Feed the cat")
  bin_ = w.base / "bin"; bin_.mkdir(exist_ok=True); gh = bin_ / "gh"; gh.write_text(GH); gh.chmod(0o755); out = pathlib.Path(f"{gh}.out"); out.touch()
  gone = lambda words: w.until(rf"(?s)\A(?!.*{words})")
  w.kill(); settings = w.base / "home/furb.toml"; settings.write_text(settings.read_text() + "\nkits.projects.github = true\n"); w.size = 150, 40; w.env["PATH"] = f"{bin_}:{os.environ['PATH']}"; w.open(); w.until(r"to main +script.*▪ ", 60); w.until("Or go on with"); w.type("Paint it"); w.until("┃ Paint it")
  lists = lambda: (w.press(*w.find(r"(?<=▪ )" + w.room.name + r"(?=\b.*\d+ ki)")), w.until("Search your projects"))
  lists(); w.until("Your repositories on GitHub +.*not here", 30); w.type("your rep"); w.until("Run gh auth login"); w.shown("fetches_signed_out"); w.type("\x1b"); gone("Search your projects"); out.unlink()
  w.kill()
  for one in w.base.rglob("left.*.json"): one.unlink()  # the next window begins with the page of before, and a press there meets another place once its own stands
  w.open(); w.until(r"to main +script.*▪ ", 60); w.rest(1); lists(); w.until("ada/red-door.*on GitHub", 90); assert not re.search("(?m)^ +ada/shop", w.text()), f"one that stands here is offered again:\n{w.text()}"
  w.shown("fetches"); w.type("red"); w.until("goes into .*/code/"); w.shown("fetches_where"); w.rest(1); w.press(*w.find("ada/red-door")); w.until("Fetching ada/red-door into"); w.shown("fetches_comes")
  assert not (code / "red-door").exists(), "half of it stands in its place"
  pathlib.Path(f"{gh}.go").touch(); w.until("ada/red-door is in .*begin there", 30); assert "Fetching" not in w.text(), w.text(); w.shown("fetches_there")
  lists(); w.type("hall"); w.until("ada/hall"); w.press(*w.find("ada/hall")); w.until("ada/hall was not fetched: fatal: the hall is locked", 30); assert not (code / "hall").exists()
  w.press(*w.find("begin there")); w.until("What shall we do in red-door", 60); w.until("┃ Paint it"); w.shown("fetches_begun")

# The name of a session.

PROGRAMS = ["await rename_session('Red door')"]
COMMANDS = ["/rename_session Red door"]
LINES = {"/rename_session Red door": {"name": "Red door"}}
PLANTS = [
  ("a name is asked of the model that does the hard work", 'now.get("model") or settings["name_model"], ', ""),
  ("a model at its limit leaves the session with no name", ', re.sub("/(max|xhigh|high|medium)$", "/low", me.model)]', "]"),
  ("a model at its limit is asked again at each message", 'now.get("model") or settings', "settings"),
  ("a name that he gives ends with a line end", "(await _writes(name)).strip()", "await _writes(name)"),
  ("an agent names the session by its words", 'who[:1] != "@" or ', ""),
  ("what people say to each other names it", 'to[:1] == "@" or ', ""),
  ("each agent names the session", ' or "by" in getattr(me, "given", {})', ""),
  ("a name is asked though he wants none", ' or not settings["names"]', ""),
  ("a session that has a name asks for one", ".code == 0:", ".code == 9:"),
  ("the name that a person gave meanwhile is lost", '_writes(name, "--made")', "_writes(name)"),
  ("a greeting is the end of it", 'elif now["last"] == text: return', 'else: now["tries"] = TRIES'),
  ("what he said meanwhile is never looked at", 'elif now["last"] == text: return', "else: return"),
  ("it asks for ever", '      now["tries"] += 1\n', ""),
  ("two are asked at once", ' and not now["asks"]', ""),
  ("a sentence is a name", "len(name) <= 48 and len(name.split()) <= 4 and ", ""),
  ("a number is a name", ' and re.search(r"[^\\W\\d_]", name)', ""),
  ("a model that fails is told as a fault", "except (Refused, TimeoutError)", "except TimeoutError"),
  ("a model that never answers holds it for good", "timeout(28)", "timeout(90000)"),
  ("a bad name is asked again with no word of why", "more + _BRIEF", "_BRIEF"),
  ("a bad name is the end of it", 'for more in "", "The last answer was no title of two to four words. ":', 'for more in [""]:'),
]

def _open(w, kind): return [name for name, call in w.open.items() if call[0] == kind]
def _hears(w, text, who="@ada", to=""): w.step("message", who, to, "", text)
def _begun(texts, Walk, *words, named=1):
  """A session whose person said these words, and whether it has a name already: 0 is yes."""
  w = Walk(texts, ["projects", "agents"])
  for text in words[:1]: _hears(w, text)
  if looks := _open(w, "bash"): w.give(looks[0], [named, ""])
  for text in words[1:]: _hears(w, text)
  return w
def _answers(w, name, error=None):
  """The agent that is asked for a name begins, answers and ends. This gives what it was asked, and the commands that came of it."""
  w.give(_open(w, "talk")[0], "naming"); [one] = _open(w, "ask"); asked = str(w.open[one][2])
  w.give(one, name, error)
  for end in [one for one in _open(w, "talk") if "end" in w.open[one][2][1]]: w.give(end, True)
  return asked, [w.open[one][2][0] for one in _open(w, "bash")]
def _asks(w): return _open(w, "talk") + _open(w, "ask") + _open(w, "bash")
def _reads(w): return [t for t in w.furb.history + w.furb.inbox if t[0][:1] != "@" and t[0] != "turn"]

def names(texts, Walk):
  w = _begun(texts, Walk, "Repair the login of the tracker")
  if not _open(w, "reply"): return "the reply to him waits for the name"
  if '"model": "cheap"' not in (one := json.dumps(w.open[_open(w, "talk")[0]][2])): return f"the name is asked by {one}"
  asked, made = _answers(w, ' "Red door." ')
  if "Repair the login" not in asked or "cheap" in asked: return f"the model is asked {asked}"
  if made != ["furb sessions rename --made \"${FURB_BY#*@}\" 'Red door'"]: return f"the name is written by {made}"
  w.give(_open(w, "bash")[0], [0, "ok"]); _hears(w, "And now the logout")
  if _asks(w) or _reads(w): return f"later words open {_asks(w)}, and the agent reads {_reads(w)}"

def greeted(texts, Walk):
  """A greeting names no work, and the next words do. Those said while it is asked count too, and it is asked five times at most."""
  w = _begun(texts, Walk, "Hello"); _, made = _answers(w, "")
  if made: return f"a greeting is named by {made}"
  _hears(w, "Repair the login"); w.give(_open(w, "bash")[0], [1, ""])
  _hears(w, "of the tracker")
  if len(_open(w, "talk")) != 1 or _open(w, "bash"): return f"two are asked at once: {_asks(w)}"
  asked, made = _answers(w, "")
  if made or len(_open(w, "talk")) != 1: return f"words that came meanwhile open {_asks(w)}"
  if "of the tracker" not in _answers(w, "")[0]: return "they are not what is asked"
  for n in range(9):
    _hears(w, f"Thanks {n}")
    for look in _open(w, "bash"): w.give(look, [1, ""])
    if _open(w, "talk"): _answers(w, "")
    elif n != 2: return f"it is asked {n + 3} times"
    else: return
  return "it is asked for ever"

def others(texts, Walk):
  for who, to in ("main@1", ""), ("@ada", "@bob"):
    w = Walk(texts, ["projects", "agents"]); _hears(w, "Repair the login", who, to)
    if _asks(w): return f"words of {who} to {to or 'the agent'} open {_asks(w)}"
  w = _begun(texts, Walk, "Repair the login", named=0)
  if _asks(w): return f"a session with a name opens {_asks(w)}"
  w = Walk(texts, ["projects", "agents"]); w.copy({"by": "agent1"}); _hears(w, "Repair the login")
  if _asks(w): return f"an agent that another one began opens {_asks(w)}"

def wrong(texts, Walk):
  """What is no title of two to four words is asked once more, and for a model that fails the one that answers him is asked."""
  for name, error in ("The person wants to repair the login of the tracker", None), ("Repair the big tracker login", None), ("42", None), (None, "no model answers"):
    w = _begun(texts, Walk, "Repair the login"); _, made = _answers(w, name, error)
    if made or _reads(w): return f"{name or error} is written by {made}, and the agent reads {_reads(w)}"
    if not _open(w, "talk"): return f"after {name or error} there is open {_asks(w)}"
    if error:
      if (one := w.open[_open(w, "talk")[0]][2][1]["begin"]["model"]) != "script": return f"after {error} {one} is asked"
      if len(_answers(w, "Tracker login")[1]) != 1: return "the model that answers him names nothing"
    if name == "42":
      asked, made = _answers(w, "Tracker login")
      if "no title of two to four words" not in asked or len(made) != 1: return f"after a number it is asked {asked!r}, and the name is written by {made}"
    elif name and (_answers(w, name)[1] or _asks(w)): return f"after {name} twice there is open {_asks(w)}"

def unasked(texts, Walk):
  """Who wants no names has none asked, and his own command still names the session."""
  w = Walk(texts, ["projects", "agents"]); w.kits["projects"][2] = {**w.kits["projects"][2], "names": False}; w.step("kit", *w.kits["projects"]); _hears(w, "Repair the login")
  if _asks(w): return f"with names off there is open {_asks(w)}"
  w.command("/rename_session Red door")
  if not any("sessions rename \"" in w.open[one][2][0] for one in _open(w, "bash")): return f"his own name opens {w.open}"

def slow(texts, Walk):
  """One that never answers, as at its limit, has half a minute, and so has the model that answers him. The next words begin with that one."""
  w = _begun(texts, Walk, "Repair the login")
  for model in "cheap", "script":
    if [w.open[one][2][1]["begin"]["model"] for one in _open(w, "talk") if "begin" in w.open[one][2][1]] != [model]: return f"{model} is not asked: {_asks(w)}"
    for one in _open(w, "talk"): w.give(one, "naming")
    w.now += 29; w.step("tick")
    if _open(w, "ask"): return f"after 29 s of {model} there is open {_asks(w)}"
    for one in [one for one in _open(w, "talk") if "end" in w.open[one][2][1]]: w.give(one, True)
  if _asks(w): return f"after both there is open {_asks(w)}"
  _hears(w, "and the logout"); w.give(_open(w, "bash")[0], [1, ""])
  if '"model": "script"' not in (one := json.dumps(w.open[_open(w, "talk")[0]][2])): return f"the next words ask {one}"

def given(texts, Walk):
  """A person asks for a name: it is written as his, and the agent reads what the session is called now."""
  w = _begun(texts, Walk, "Call this Red door", named=0)
  w.give(_open(w, "reply")[0], ["print([await rename_session('Red door')])", 100])
  if (made := [w.open[one][2][0] for one in _open(w, "bash")]) != ["furb sessions rename \"${FURB_BY#*@}\" 'Red door'"]: return f"the name is written by {made}"
  w.give(_open(w, "bash")[0], [0, "Red door\n"])
  if not any("['Red door']" in t[1] for t in _reads(w)): return f"the agent reads {_reads(w)}"

SCENES = {"a person gives the name": given, "the first work of a person names the session": names, "a greeting names nothing": greeted, "who else speaks names nothing": others, "a model that names badly": wrong, "a model that never answers": slow, "no names wanted": unasked}

def _asked_by(w, does):
  """The session names itself by a script that does this. Gives how one changes what it does, and how many were asked."""
  toml, script = w.base / "home/furb.toml", w.base / "home/kits/script/script.py"
  w.until("to main +script"); w.kill()
  toml.write_text(toml.read_text().replace('kits.projects.names = false\n', "") + 'kits.projects.name_model = "script"\n')
  code = script.read_text(); assert code.count("print(json.dumps") > 2 and code.count("words = open(") == 1
  plays = lambda does: script.write_text(code.replace("words = open(", f'if "you are naming" in str(ask["history"]): {does}\nwords = open('))
  plays(does); w.daemon(); w.open()
  asked = lambda: len([*w.base.glob("home/sessions/*/naming*/log")])
  w.until("to main +script"); w.type("/run [await asyncio.sleep(0.1) for _ in iter(lambda: kits['projects'].settings['name_model'] == 'scr' + 'ipt', True)]; print('It is', 'there')\r"); w.until("It is there")  # a kit hears no words from before it came
  return plays, asked

def unnamed(w):
  """A model that never answers, and one that fails, give no name, and nothing of them stands in his talk or stops the reply to him."""
  plays, asked = _asked_by(w, 'print(json.dumps({"text": "print(1)"})); print(json.dumps({"done": {"used": 1000}})); sys.exit()')
  for says in "Repair the login", "Now the logout":
    before, end = asked(), time.monotonic() + 60
    w.type(says + "\r"); w.until(f"(?s){says}.*You are welcome")
    while asked() == before: assert time.monotonic() < end, "no model is asked for a name"; w.rest(0.2)
    w.rest(15); w.shown("unnamed"); assert not re.search("naming|stopped|Stopped|cannot go on", w.text()), w.text()
    plays('raise KeyError("no name")')

def limited(w):
  """The model that names a session is at its limit for days: he reads nothing of it, and nobody counts as working."""
  _, asked = _asked_by(w, 'print(json.dumps({"waits": "limit: the week is used up", "until": __import__("time").time() + 370000, "down": 9000000000}), flush=True); __import__("time").sleep(90)')
  end = time.monotonic() + 60
  w.type("Repair the login\r"); w.until("(?s)Repair the login.*You are welcome")
  while not asked(): assert time.monotonic() < end, "no model is asked for a name"; w.rest(0.2)
  for _ in range(20): w.rest(0.5); assert not re.search("naming|the week is used up|1 working", w.text()), w.text()
  w.shown("limited")

WINDOWS = {
  "lists_far": ('say("You are welcome.")', lists_far),
  "leads_far": ('say("You are welcome.")', leads_far),
  "on_machine": ('say("You are welcome.")', on_machine, {".ssh/config": "Host mini asleep\n  HostName 10.0.0.7\nHost *.corp\n  User ada\nHost github.com\n  User git\n"}),
  "fetches": ('say("Begun.")', fetches),
  "unnamed": ('say("You are welcome.")', unnamed),
  "limited": ('say("You are welcome.")', limited),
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
  "lists_far": ('line["sessions"], line["wrong"], line["ways"]) if line', '[], line["wrong"], line["ways"]) if line'),
  "leads_far": ("  if away:\n    _, why", "  if False:\n    _, why", "chosen.py"),
  "on_machine": ('if rest == "git":', "if False:", "hosts.py"),
  "fetches": ("if name.lower() in stand: continue", "if False: continue", "hub.py"),
  "unnamed": ('model, [_ALONE], bare=True', 'model, bare=True', "agent.py"),
  "limited": ('model, [_ALONE], bare=True', 'model, [_ALONE]', "agent.py"),
  "logo": ("shot[int(me.paper[3:5], 16) > 118]", "shot[0]"),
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

"""What the kit projects shows in the real window: his sessions under their projects, and what a right click does there."""
import os, pathlib, pwd, shutil, signal, struct, subprocess, sys


def arranges(w):
  """Two worktrees of one repository stand under its name, each with its branch. A right click keeps one at the top, renames it and puts it into a group, several chosen at once are paused by one press, one whose furb ended offers no pause, and the cross that comes under the pointer archives one."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  git, tree = w.base / "shop/.git", w.base / "shop/.git/worktrees/two"
  tree.mkdir(parents=True); (git / "HEAD").write_text("ref: refs/heads/red\n"); (tree / "HEAD").write_text("ref: refs/heads/blue\n"); (tree / "commondir").write_text("../..\n")
  other = w.base / "two"; other.mkdir(); (other / ".git").write_text(f"gitdir: {tree}\n")
  ids = {}
  for folder, says in ((w.base / "shop", "Paint the door"), (other, "Saw the wood")): furb("sessions", "rename", ids.setdefault(says, furb("sessions", "new", str(folder))), says); furb("--in", ids[says], "say", says)
  w.until("(?s)▪ shop.*(Paint the door( ★)? +red.*Saw the wood( ★)? +blue|Saw the wood( ★)? +blue.*Paint the door( ★)? +red)"); w.point(9, 9); w.shown("arranges")

  def picks(row, act):
    w.press(*w.find(row), 2); w.until(act); w.press(*w.find(act)); w.point(20, 1)  # on the folder, since a rest that a press ended is told only once the pointer rests again
  last = "Saw the wood" if w.find("Saw the wood( ★)? +blue")[1] > w.find("Paint the door( ★)? +red")[1] else "Paint the door"
  picks(last, "keep it at the top"); w.until(f"▪ shop.*\n.*{last} ★")
  picks("Saw the wood", "put it into a group"); w.until("which group"); w.type("Winter\r"); w.until("(?s)▪ Winter.*Saw the wood")
  picks("Saw the wood", "rename it"); w.until("Name this session"); w.type("\x15Cut\r"); w.until("Cut( ★)? +blue")
  picks("Cut", "choose several"); w.until("1 chosen"); w.press(*w.find("Paint the door( ★)? +red")); w.until("2 chosen"); w.shown("arranges_several")
  w.press(*w.find("pause +stop")); w.point(9, 9)
  w.until("Cut( ★)? +blue +paused"); w.until("Paint the door( ★)? +red +paused"); assert "chosen" not in w.text(), w.text(); picks("Cut", "(?<!you )let it go on"); w.until(r"Cut( ★)? +blue +(now|\dm|working)")
  os.kill(struct.unpack("<I", (w.base / "home/sessions" / ids["Saw the wood"] / "lock").read_bytes()[:4])[0], signal.SIGKILL)
  for _ in range(20):  # until the list says that it ended
    w.rest(1); w.press(*w.find("Cut( ★)? +blue"), 2); w.until("rename it"); offers = "pause it" in w.text(); w.type("\x1b"); w.until(r"(?s)\A(?!.*rename it)")
    if not offers: break
  assert not offers, "one that ended offers a pause, which would begin its furb"
  w.resize(68, 50); w.type("\x02"); w.until("Cut( ★)? +blue"); w.shown("arranges_narrow"); w.type("\x02"); w.until(r"(?s)\A(?!.*⌃B)"); w.resize(198, 50); w.until("Paint the door( ★)? +red")
  w.point(*w.find("Paint the door( ★)? +red")); w.until("Paint the door( ★)? +red +×"); w.shown("arranges_cross"); w.point(*w.find("×")); w.until("click to archive"); w.press(*w.find("×")); w.until("Paint the door is archived")
  w.point(9, 9); w.until(r"(?s)\A(?!.*Paint the door( ★)? +red)"); w.type("/sessions\r"); w.until("Search sessions"); w.until("Paint the door")


def nowhere(w):
  """A session begun with no folder says so in the list and in the top, and bears its first words until it has a name."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  furb("--in", furb("sessions", "new"), "say", "Sew a coat")
  w.until(r"▪ No folder.*\n.* Sew a coat"); w.shown("nowhere_list"); w.press(*w.find(" Sew a coat"))
  w.until(r"(?m)^ +furb +(\S.*)?no folder"); w.until("(?m)^ *┃? *Sew a coat"); w.shown("nowhere")
  w.resize(68, 50); w.until("no folder"); w.shown("nowhere_narrow")


def trashes(w):
  """A right click removes a session, from the side or from the list of all, after one question: a no keeps it, a yes brings all of it to the trash of this system, and no row of it stays."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  id = furb("sessions", "new"); furb("sessions", "rename", id, "Sew a coat"); furb("--in", id, "say", "Sew a coat"); own = w.base / "home/sessions" / id
  # macOS takes the trash of the one who runs this, whatever HOME says, so what this play put there is taken out again
  bin = pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir, ".Trash") if sys.platform == "darwin" else pathlib.Path(os.environ.get("XDG_DATA_HOME") or pathlib.Path.home() / ".local/share", "Trash/files")

  def asks(row):
    w.until(row); w.press(*w.find(row), 2); w.until("remove it"); w.press(*w.find("remove it")); w.until("Move Sew a coat to the trash")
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
  w.point(9, 9); w.until("5 more idle")

  def picks(row, act):
    w.press(*w.find(row), 2); w.until(act); w.press(*w.find(act)); w.point(20, 1)  # on the folder, since a rest that a press ended is told only once the pointer rests again
  w.press(*w.find("5 more idle")); w.until("show fewer"); w.point(9, 9)
  picks(" ash +idle", "put it into a group"); w.until("which group"); w.type("Trees\r"); w.until(" Trees.*\n.* ash +idle")
  picks(" birch +idle", "put it into a group"); w.until("which group"); w.type("Trees\r"); w.until(r"(?s) Trees.*\n.* ash +idle.*\n.* birch +idle")
  picks(" cedar +idle", "keep it at the top"); w.until(r" main .*\n.* cedar ★ +idle")
  picks(" cedar ★ +idle", "rename it"); w.until("Name this agent"); w.type("\x15oak\r"); w.until(r" main .*\n.* oak ★ +idle")
  picks(" ash +idle", "rename it"); w.until("Name this agent"); w.type("\x15yew\r"); w.until(r"(?s) Trees.*\n.* yew +idle"); w.shown("tends")
  w.press(*w.find("show fewer")); w.until(r"\d more idle"); w.point(9, 9)
  w.until("(?s) oak ★ +idle.* Trees.* yew +idle.* birch +idle")
  picks(" yew +idle", "choose several"); w.until("1 chosen"); w.press(*w.find(" birch +idle")); w.until("2 chosen"); w.shown("tends_several"); w.resize(68, 50); w.type("\x02"); w.until("2  pause  stop  retire  ×"); w.shown("tends_narrow"); w.type("\x02"); w.until(r"(?s)\A(?!.*⌃B)"); w.resize(198, 50); w.until("2 chosen"); w.press(*w.find("pause +stop +retire")); w.point(9, 9)
  w.until(" yew +paused"); w.until(" birch +paused"); assert "chosen" not in w.text(), w.text()
  w.type("\x10"); w.until("Search commands"); w.type("birch"); w.until("Go to birch"); w.type("\x1b"); w.until("Message main")  # what a paused agent offers in its row broke the list of ctrl+p
  # over the room of a narrow window the list stays while he arranges it, and those that are all paused go on by one press
  w.resize(68, 50); w.type("\x02"); w.until("⌃B"); picks(" yew +paused", "choose several"); w.until("1  resume  stop"); w.press(*w.find(" birch +paused")); w.until("2  resume  stop  retire  ×"); w.shown("tends_resume")
  w.press(*w.find("resume  stop")); w.until(" yew +idle"); w.until(" birch +idle"); w.type("\x02"); w.until(r"(?s)\A(?!.*⌃B)"); w.resize(198, 50); w.until(" yew +idle")
  w.rest(1); w.press(*w.find("Trees")); w.point(9, 9); w.until(r" Trees +2 ▸"); w.shown("tends_folded"); w.press(*w.find(" Trees")); w.until(" yew +idle")
  picks(" birch +idle", "retire it"); w.until("Retire birch"); w.type("\r"); w.until(r"(?s)\A(?!.* birch +idle)"); w.until(" yew +idle")


WINDOWS = {"arranges": ('say("You are welcome.")', arranges), "nowhere": ('say("You are welcome.")', nowhere), "tends": ('say("It is said.")', tends), "trashes": ('say("You are welcome.")', trashes)}
WINDOW_PLANTS = {"trashes": ("'its files go along'}\"): does", "'its files go along'}\") and not id: does"), "nowhere": ('one["project"] or "No folder"', 'one["project"] or one["folder"]'), "tends": ('  for agent in living():', '  groups = {}\n  for agent in living():'), "arranges": ('or not one["archived"] and one["id"] not in told.away or', "or True or")}

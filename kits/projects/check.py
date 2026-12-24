"""What the kit projects shows in the real window: his sessions under their projects, and what a right click does there."""
import os, subprocess


def arranges(w):
  """Two worktrees of one repository stand under its name, each with its branch. A right click keeps one at the top, renames it and puts it into a group, several chosen at once are paused by one press, and the cross that comes under the pointer archives one."""
  w.resize(198, 50); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  git, tree = w.base / "shop/.git", w.base / "shop/.git/worktrees/two"
  tree.mkdir(parents=True); (git / "HEAD").write_text("ref: refs/heads/red\n"); (tree / "HEAD").write_text("ref: refs/heads/blue\n"); (tree / "commondir").write_text("../..\n")
  other = w.base / "two"; other.mkdir(); (other / ".git").write_text(f"gitdir: {tree}\n")
  for folder, says in ((w.base / "shop", "Paint the door"), (other, "Saw the wood")): furb("sessions", "rename", at := furb("sessions", "new", str(folder)), says); furb("--in", at, "say", says)
  w.until("(?s)▪ shop.*(Paint the door +red.*Saw the wood +blue|Saw the wood +blue.*Paint the door +red)"); w.point(9, 9); w.shown("arranges")

  def picks(row, act):
    w.press(*w.find(row), 2); w.until(act); w.press(*w.find(act)); w.point(9, 9)
  last = "Saw the wood" if w.find("Saw the wood +blue")[1] > w.find("Paint the door +red")[1] else "Paint the door"
  picks(last, "keep it at the top"); w.until(f"▪ shop.*\n.*{last}")
  picks("Saw the wood", "put it into a group"); w.until("which group"); w.type("Winter\r"); w.until("(?s)▪ Winter.*Saw the wood")
  picks("Saw the wood", "rename it"); w.until("Name this session"); w.type("\x15Cut\r"); w.until("Cut +blue")
  picks("Cut", "choose several"); w.until("1 chosen"); w.press(*w.find("Paint the door +red")); w.until("2 chosen"); w.shown("arranges_several"); w.press(*w.find("pause +stop")); w.point(9, 9)
  w.until("Cut +blue +paused"); w.until("Paint the door +red +paused"); assert "chosen" not in w.text(), w.text(); picks("Cut", "let it go on"); w.until(r"Cut +blue +(now|\dm|working)")
  w.point(*w.find("Paint the door +red")); w.until("Paint the door +red +×"); w.shown("arranges_cross"); w.point(*w.find("×")); w.until("click to archive"); w.press(*w.find("×")); w.until("Paint the door is archived")
  w.point(9, 9); w.until(r"(?s)\A(?!.*Paint the door +red)"); w.type("/sessions\r"); w.until("Search sessions"); w.until("Paint the door")


WINDOWS = {"arranges": ('say("You are welcome.")', arranges)}
WINDOW_PLANTS = {"arranges": ('or not one["archived"] and one["id"] not in told.away or', "or True or")}

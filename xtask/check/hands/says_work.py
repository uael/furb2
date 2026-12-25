"""What the foot and the list of agents say of work: from the very key on that begins it, never before he asked, and with keys that keep their place."""
from hands import Hand, W
import json, re

SIDE = "crates/furb-client/widgets/side.py"
def plain(node): return "".join(re.findall(r'\["((?:[^"\\]|\\.)*)", "', json.dumps(node, ensure_ascii=False)))
def opens(change, *before):
  h = Hand(change); own = h.own; own["me"].whole = own["me"].known = True
  h.line(agents={"main": {"model": "opus/high", "used": 10, "window": 1000}})
  for text in before: h.entry("message", "@ada", "", "", text, cause="")
  h.step(["size", 170, 40], far=60)
  return h, lambda: plain(own["show"]("foot")), lambda: own["stands"]("main")

def at_enter(change):
  """The frame of enter says in the foot and in the list that the agent works. It goes on so until its answer comes, and ends when the session refuses or stays silent."""
  h, foot, card = opens(change, "Paint the door"); assert "Working" not in foot() and card()[0] == 3, foot()
  h.types("Oil it too"); h.key("enter"); assert "Working" in foot() and "esc esc stop" in foot().replace("  ", " ") and card()[0] == 1, (foot(), card())
  key = h.sent[-1]["key"] if not callable(h.sent) else h.sent()[-1]["key"]
  h.line(kept=key); h.entry("message", "@ada", "", "", "Oil it too", cause=""); h.step(); assert "Working" in foot(), foot()
  name = f"reply{h.entry('reply', 'room', 'opus/high', 0, [], [])}"; h.step(); assert "Working" in foot(), foot()
  h.entry("done", name, ["pass", 100, {}], None, cause=""); h.step(far=2); h.step(); assert "Working" not in foot(), foot()
  h.types("And then"); h.key("enter"); assert "Working" in foot(), foot()
  h.step(far=7); h.step(); assert "Working" not in foot() and card()[0] == 3, f"nothing came for 7 s, and it says {foot()}"
  h.types("Once more"); h.key("enter"); h.line(refused=(h.sent[-1] if not callable(h.sent) else h.sent()[-1])["key"], why="no"); h.step(); assert "Working" not in foot(), foot()

def unasked(change):
  """On the first page what the kits begin is no work of his. A foot that says how long work takes keeps its keys in place as the number gets wider."""
  h, foot, _ = opens(change); h.entry("bash", None, "git status", "", 600, "/home/ada/room", cause="created"); h.step(far=1.5); h.step(); h.step(far=9); h.step(); assert "Working" not in foot() and "stop" not in foot(), foot()
  h, foot, _ = opens(change, "Paint the door"); place = lambda: h.own["show"]("foot")[2][0][1]["w"]; h.entry("reply", "room", "opus/high", 0, [], []); h.step(far=2); h.step(far=2); h.step(far=2); one, at = foot(), place(); h.step(far=20); two, then = foot(), place()
  assert re.search(r"Working \ds ", one) and re.search(r"Working \d\ds ", two) and at == then > len("  Working 10s"), (one, two, at, then)

def grows(change):
  """The number behind Working only grows from the key on that began the work, however many steps follow, and begins anew with the next work."""
  h, foot, _ = opens(change, "Paint the door"); seen = lambda: int((re.search(r"Working (\d+)s", foot()) or [0, 0])[1])
  h.types("Oil it too"); h.key("enter"); h.line(kept=h.sent[-1]["key"]); h.entry("message", "@ada", "", "", "Oil it too", cause=""); was = 0
  for _ in range(3):
    name = f"reply{h.entry('reply', 'room', 'opus/high', 0, [], [])}"
    for _ in range(3): h.step(far=1); now = seen(); assert now >= was, f"it fell from {was} to {now}"; was = now
    h.entry("done", name, ["pass", 100, {}], None, cause="")
  assert was >= 8, was
  h.step(far=2); h.step(far=2); h.types("And then"); h.key("enter"); h.step(far=1); assert seen() <= 2, f"new work begins at {seen()}"

def holds_still(change):
  """The first letter moves no key of the foot, at rest and while the agent works: enter takes the place of the slash, and what a draft adds stands behind."""
  h, foot, _ = opens(change, "Paint the door"); places = lambda: [foot().find(word) for word in ("files", "palette")]
  was = places(); h.types("O"); assert -1 not in was and places() == was and "send" in foot(), (was, places(), foot())
  h.types("il"); h.key("enter"); h.step(far=0.5); was = places(); h.types("O"); assert -1 not in was and places() == was and "new line" in foot(), (was, places(), foot())

LAWS = [(grows, None, {W: [("over_.since if over_.who == view.agent and me.now - over_.last < 3 else me.now", "me.now")]}), (holds_still, None, {W: [("[*first_, *signs, *offered_[at:at + 1]]", "[*first_, *signs[:not draft.text], *offered_[at:at + 1]]")]}), (at_enter, None, {SIDE: [("if not (works or on) and agent in (n := spoken_to())", "if 0")]}), (unasked, None, {W: [("not works() or not begun()", "not works()")]}), (unasked, None, {"crates/furb-client/widgets/window.py": [("(6 if me.width >= 80 else 3)", "0")]})]

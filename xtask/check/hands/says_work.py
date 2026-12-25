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

LAWS = [(at_enter, None, {SIDE: [("if not (works or on) and agent in (n := spoken_to())", "if 0")]}), (unasked, None, {W: [("not works() or not begun()", "not works()")]}), (unasked, None, {"crates/furb-client/widgets/window.py": [("(6 if me.width >= 80 else 3)", "0")]})]

import json
from hands import Hand

class Keeper:
  """The daemon for the drafts of one person: it compares, takes, tells his other windows, and lets go of what a log holds."""
  def __init__(self, change, n=2):
    self.things, self.over, self.count, self.hands = {}, set(), 0, []
    for name in "abcd"[:n]:
      h = Hand(change, ("shortcuts",)); h.furb.me.id = name
      h.line(seen='{"agents": true}', agents=[{"name": "main", "model": "opus/high", "ended": False}]); self.joins(h)
    self.rests()
  def joins(self, h): self.hands.append([h, len(h.out)]); h.line(keeps=dict(self.things))
  def leaves(self, h): self.hands = [pair for pair in self.hands if pair[0] is not h]; h.step(["lost"])
  def back(self, h): h.step(["linked"]); self.joins(h)
  def tells(self, name, but=None):
    for h, _ in self.hands:
      if h is not but: h.line(keeps={name: self.things.get(name)})
  def hears(self, h, said):
    if "keep" in said:
      name, now = said["keep"], self.things.get(said["keep"])
      if said["was"] != (now or {"is": 0})["is"] or said.get("until") in self.over: h.line(keeps={name: now}); h.line(refused=said["key"], why="another window was first"); return
      self.count += 1; self.things.pop(name, None)
      if said["value"]: self.things[name] = {"value": said["value"], "is": self.count, "until": said.get("until")}
      h.line(kept=said["key"], **{"is": self.count}); self.tells(name, h)
    elif "command" in said: h.line(kept=said["key"], text="done")  # no log holds the key of such a one
    elif "say" in said:
      self.over.add(said["key"]); h.line(kept=said["key"], agent="main", row=99)
      for name in [name for name, one in self.things.items() if one["until"] == said["key"]]: del self.things[name]; self.tells(name)
  def rests(self, n=16):
    for _ in range(n):
      for h, _ in self.hands: h.step(far=0.15)  # both speak before either is heard, so they can meet
      for pair in self.hands:
        new, pair[1] = pair[0].out[pair[1]:], len(pair[0].out)
        for kind, *said in new:
          if kind == "send": self.hears(pair[0], said[0])
  def shows(self): return [(h.draft, h.own["by"].text) for h, _ in self.hands]

def goes_with_him(change):
  """What he types in one window stands in his other one, where he types on and sends it, and then both are empty, also after another draft that he put aside and a long paste."""
  k = Keeper(change); (a, _), (b, _) = k.hands
  a.types("look at "); k.rests(); b.types("it"); k.rests(); assert k.shows() == [("look at it", "")] * 2, k.shows()
  b.key("enter"); k.rests(); assert k.shows() == [("", "")] * 2 and not k.things and [s["say"] for s in b.sent] == ["look at it"], (k.shows(), k.things)
  a.step(["paste", "\n".join(f"row {n}" for n in range(9))]); k.rests(); a.key("ctrl+s"); a.types("first"); k.rests(); assert b.draft == "first" and "row 8" in b.own["by"].text, k.shows()
  a.key("enter"); k.rests(); assert "row 8" not in b.draft and "9" in b.draft, k.shows()
  b.key("enter"); k.rests(); assert "row 8" in b.sent[-1]["say"] and k.shows() == [("", "")] * 2, (b.sent, k.shows())

def no_word_lost(change):
  """Where he wrote in both windows at once, or in one with no link, one draft stands in both and the other waits in both."""
  k = Keeper(change); (a, _), (b, _) = k.hands
  a.types("one"); b.types("two"); k.rests(); assert k.shows() == [("two", "one")] * 2, k.shows()
  k = Keeper(change); (a, _), (b, _) = k.hands; a.types("plan "); k.rests()
  k.leaves(a); a.types("a door"); b.types("ned"); k.rests(); k.back(a); k.rests(); assert k.shows() == [("plan ned", "plan a door")] * 2 or k.shows() == [("plan a door", "plan ned")] * 2, k.shows()

def ends_with_it(change):
  """A draft that went out while his other window had no link is gone there too, and so is a command, which no log holds. A window whose daemon keeps nothing says nothing."""
  k = Keeper(change); (a, _), (b, _) = k.hands; a.types("the plan"); k.rests(); k.leaves(b); a.key("enter"); k.rests(); k.back(b); k.rests(); assert k.shows() == [("", "")] * 2, k.shows()
  a.types("/effort low"); k.rests(); assert b.draft == "/effort low", k.shows()
  a.key("enter"); k.rests(); assert k.shows() == [("", "")] * 2 and not k.things, (k.shows(), k.things)
  h = Hand(change, ("shortcuts",)); h.line(seen='{"agents": true}', agents=[{"name": "main", "model": "opus/high", "ended": False}]); h.types("words"); h.rests(); assert "\"keep\": \"draft" not in json.dumps(h.out)

def stays_empty(change):
  """What he takes away before the link stands stays away, in his other window too, as right after a start."""
  k = Keeper(change); (a, _), _ = k.hands; a.types("the plan"); k.rests()
  k.leaves(a); a.key("ctrl+u"); k.back(a); k.rests(); assert k.shows() == [("", "")] * 2 and not k.things, (k.shows(), k.things)

F = "kits/shortcuts/window.py"
LAWS = [
  (goes_with_him, None, {F: [("elif mine == had or not mine:", "elif not mine:")]}), (goes_with_him, None, {F: [('  return {**now_, "key": key}', "  return below")]}),
  (no_word_lost, None, {F: [("link.refused.get(name) == (value, link.numbers.get(name, 0), until_(name))", "name in link.refused")]}), (no_word_lost, None, {F: [(": puts_by(theirs)", ": pass")]}),
  (ends_with_it, None, {F: [('"row" not in said and', "0 and")]}), (ends_with_it, None, {F: [("not link.told or link.waits or", "link.waits or")]}),
  (stays_empty, None, {F: [("if theirs == had: pass", "if False: pass")]}),
]

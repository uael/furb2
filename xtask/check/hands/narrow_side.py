from hands import Hand, W
import json, re

SIDE, DOORS = "crates/furb-client/widgets/side.py", "crates/furb-client/widgets/window.py"

def begins(h):
  """A program of two lines whose second one runs a command."""
  reply = h.entry("reply", "room", "opus/high", 0, [], []); h.step(far=1)
  h.entry("done", f"reply{reply}", ["a = 1\nawait bash('cargo build')", 1000, {}], None, cause=""); h.row += 1
  h.line(entry={"agent": "main", "row": h.row, "cause": f"reply{reply}", "at": h.now[0], "line": f"reply{reply}:2", "said": ["bash", "room", "cargo build", "", 600, "."]}); h.step(far=7)

def narrow_side(change):
  """In a window as narrow as a phone the list of agents opens as a sheet over the whole width and says how it closes, since of the page beside it nothing could be read."""
  h = Hand(change); h.line(agents={"kid": {"model": "opus/high"}}); h.step(["size", 68, 40]); h.key("ctrl+b"); h.rests()
  assert h.own["breadth"]() == 60 and re.search(r"esc\W+×", h.page), (h.own["breadth"](), h.page[:600])

def led_side(change):
  """The arrows light one row of the sheet of sessions, enter opens what it names, and at the end of the agents that have a place the list goes on."""
  h = Hand(change); lit = lambda: [on for on in re.findall(r'"on": "([^"]+)"', h.page) if h.own["Side"].shown() and on == h.own["Side"].shown().at]
  h.line(agents={f"kid{n:02}": {"model": "opus/high"} for n in range(40)}); h.step(["size", 68, 30]); h.key("ctrl+b"); h.rests()
  marks = lambda: len(re.findall(r'"fill": "mark"', h.page)); assert lit() == ["agent main"] and marks() == 1, (lit(), marks())
  [h.key("down") for _ in range(9)]; assert lit() == ["idle all"] and marks() == 1, (lit(), marks())
  h.key("enter"); [h.key("up") for _ in range(60)]; assert lit() == ["agent main"], lit()
  [h.key("down") for _ in range(35)]; assert lit() == ["agent kid34"] and marks() == 1, (lit(), marks())
  h.key("enter"); assert h.own["view"].agent == "kid34" and not h.own["Side"].shown(), h.own["view"].agent

def one_step(change):
  """The agents stand the same step in from the name of their session, whether a square or a logo stands before it."""
  h = Hand(change); below = h.own["show"]; h.line(agents={"kid": {"model": "opus/high"}}); deep = []
  for sign in "▪ ", h.own["seats"](2, 1)[0]:
    h.own["show"] = lambda name, *x: ([], [(sign, ""), ("shop", "bold")], []) if name == "near" else below(name, *x)
    h.own["parts"](40); deep.append(h.own["over"].deep)
  assert deep == ["  ", "  "], deep

def tip_beside(change):
  """What the foot says of the thing under the pointer stands behind what the agent does, and never in its place."""
  h = Hand(change); begins(h); h.own["me"].known = True; h.rests(); h.own["me"].tip = "All of a long name"
  said = json.dumps(h.own["show"]("foot"), ensure_ascii=False); plain = "".join(re.findall(r'\["([^"]*)"', said))
  assert "All of a long name" in said and re.search("(?i)working|running|cargo", plain), said[:900]

def names_program(change):
  """The row of an agent whose command has no room beside a long name says the program that runs."""
  h = Hand(change); h.line(agents={"reads-the-log": {"model": "opus/high"}}); h.rests()
  said = json.dumps(h.own["show"]("card", "reads-the-log", (1, ("  ", ""), h.now[0] - 15, [("running ", "dim"), ("echo 3 files; sleep 60", "")])), ensure_ascii=False)
  assert '"echo"' in said and "15s" in said, said

def one_length(change, kits=("spending",)):
  """Each account of the side has a bar of one full length, so he compares them by eye, and the time at which a limit opens has a column of its own."""
  h = Hand(change, kits); own = next(m[3].__globals__ for m in h.furb.made if m[0] == "spending"); far = [("main", "", "week", 0.53, "a"), ("second", "", "week", 0.0, "a"), ("fallback", "resets 17:40", "5h", 1, "a"), ("Codex", "resets Tue 23:13", "week", 1, "a"), ("spare", "", "", None, "a")]
  own["show"] = lambda name, *x: far
  for wide in 58, 44, 36, 30:
    bars = [json.dumps(row, ensure_ascii=False).count("━") for row in own["paid_rows"](wide, "main")[2][2][1:]]
    assert len({*bars}) == 1 and len(bars) == 5 and (bars[0] >= 9 or wide == 30), (wide, bars)
    assert "Tue 23:13" in json.dumps(own["paid_rows"](wide, "main")), wide

LAWS = [(one_step, None, {SIDE: [('"  " * bool(own_ and own_[0][0])', '" " * len(own_[0][0])')]}), (led_side, None, {SIDE: [("over.first += by; self.at, self.edge", "self.at, self.edge")]}), (one_length, ("spending",), {"kits/spending/window.py": [("wide - names - 2 - tail", "wide - names - 8 - len(note)")]}),
  (names_program, None, {SIDE: [("len(ran_) > 12 and", "0 and")]}), (narrow_side, None, {DOORS: [("else me.width - 2 * edge() - 4", "else min(34, me.width - 4)")]}),
  (tip_beside, None, {W: [("standing()[1:] if works() else []", "[]")]})]

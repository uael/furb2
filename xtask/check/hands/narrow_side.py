from hands import Hand, W
import json, re

SIDE, DOORS = "crates/furb-window/widgets/side.py", "crates/furb-window/widgets/window.py"

def begins(h):
  """A program of two lines whose second one runs a command."""
  reply = h.entry("reply", "room", "opus/high", 0, [], []); h.step(far=1)
  h.entry("done", f"reply{reply}", ["a = 1\nawait bash('cargo build')", 1000, {}], None, cause=""); h.row += 1
  h.line(entry={"agent": "main", "row": h.row, "cause": f"reply{reply}", "at": h.now[0], "line": f"reply{reply}:2", "said": ["bash", "room", "cargo build", "", 600, "."]}); h.step(far=7)

def narrow_side(change):
  """In a window as narrow as a phone the list of agents opens as a sheet over the whole width and says how it closes, since of the page beside it nothing could be read."""
  h = Hand(change); h.line(agents={"kid": {"model": "opus/high"}}); h.step(["size", 68, 40]); h.key("ctrl+b"); h.rests()
  assert h.own["breadth"]() == 60 and re.search(r"esc\W+×", h.page), (h.own["breadth"](), h.page[:600])

def keeps_number(change):
  """The line that runs keeps its number beside the sign, so what is told of line 2 is found."""
  h = Hand(change); begins(h)
  said = "".join(json.dumps(node, ensure_ascii=False) for i in h.own["items"] if i.sort == "program" and (node := h.own["show"]("program", i)))
  assert re.search(r'"\s*2\S "', said), said[-900:]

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

def one_length(change):
  """Each account of the side has a bar of one full length, so he compares them by eye, and the time at which a limit opens has a column of its own."""
  h = Hand(change); far = [("main", "", "week", 0.53, "a"), ("second", "", "week", 0.0, "a"), ("fallback", "resets 17:40", "5h", 1, "a"), ("Codex", "resets Tue 23:13", "week", 1, "a"), ("spare", "", "", None, "a")]
  h.own["show"] = lambda name, *x: far
  for wide in 58, 44, 36, 30:
    bars = [json.dumps(row, ensure_ascii=False).count("━") for row in h.own["paid_rows"](wide)[2][2][1:]]
    assert len({*bars}) == 1 and len(bars) == 5 and (bars[0] >= 9 or wide == 30), (wide, bars)
    assert "Tue 23:13" in json.dumps(h.own["paid_rows"](wide)), wide

LAWS = [(one_length, None, {SIDE: [("wide - names - 2 - tail", "wide - names - 8 - len(note)")]}),
  (names_program, None, {SIDE: [("len(ran_) > 12 and", "0 and")]}), (narrow_side, None, {DOORS: [("else me.width - 2 * edge() - 4", "else min(34, me.width - 4)")]}),
  (keeps_number, None, {W: [("[(num_ + (s := sign(", "[(\" \" * wide + (s := sign(")]}),
  (tip_beside, None, {W: [("standing()[1:] if works() else []", "[]")]})]

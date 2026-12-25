import re
from hands import Hand, W

def keeps_place(change):
  """Two agents at rest keep their places in the list, whatever a kit notes in the log of one, and one that worked again stands above."""
  h = Hand(change); row = {"ann": 0, "bob": 0}; h.own["me"].whole = True
  def says(who, *said, cause="room"): row[who] += 1; h.line(entry={"agent": who, "row": row[who], "cause": cause, "at": h.now[0], "said": [*said]}); return row[who]
  def works(who): n = says(who, "reply", "room", "opus/high", 0, [], []); h.step(); says(who, "done", f"reply{n}", ["pass", 100, {}], None, cause=""); h.step()
  h.line(agents={who: {"model": "opus/high", "used": 10, "window": 1000} for who in ("main", "ann", "bob")})
  order = lambda: [name for name, _ in h.own["ordered"]() if name in row]
  works("ann"); works("bob"); h.step(far=5); was = order(); assert was == ["bob", "ann"], was
  says("ann", "note", "of a kit", cause=""); h.step(far=5); assert order() == was, f"nobody worked, and {was} became {order()}"
  works("ann"); assert order() == ["ann", "bob"], order()

def one_order(change):
  """A message that waited for the end of the work and the answer before it come in one moment. They stand in that order while he watches, and in a window that he opens later."""
  gave = {"state": "queue", "goes": True, "held": False, "those": [], "gave": {"id": 1, "who": "@ada", "text": "Bring the umbrella"}}
  def order(h): return [i.text for i in h.own["items"] if i.sort == "talk"]
  live, later = Hand(change, ["shortcuts"]), Hand(change, ["shortcuts"])
  rows = [{"agent": "main", "row": n, "cause": cause, "at": live.now[0], "said": said} for n, (cause, *said) in enumerate([("room", "say", "room", "", "", "It counts money now."), ("room", "ask", "room", "@people", "None", "main got a message", [gave]), ("room", "say", "room", "", "", "An umbrella it is.")], 1)]
  for one in rows: live.line(entry=one)
  later.line(past=rows, view="main", before=None)
  assert order(live) == order(later) == ["It counts money now.", "Bring the umbrella", "An umbrella it is."], (order(live), order(later))

def no_rows_of_another(change):
  """A window that opens on another page than the one that stood there has none of the empty rows of that one, also when a kit held its first frames back."""
  h = Hand(change); me = h.furb.me; me.began, me.back, me.whole, me.held = h.now[0], True, False, {}
  h.step(["kit", "tide", "@wrap('side')\ndef _(side):\n  look(files=['tide.md'])\n  return side\n"]); was = h.page
  h.line(past=[{"agent": "main", "row": 1, "cause": "room", "at": h.now[0], "said": ["say", "room", "", "", "The tide is low."]}], view="main", before=None); me.paged = me.known = True; h.furb.stands_whole()
  h.step(); assert h.page == was, "no frame was held back, so this shows nothing"
  h.step(far=1.1); found = re.search(r'"full": ?(\w+)', h.page)
  assert "The tide is low." in h.page and found and found[1].lower() == "true", (found, h.page[:2000])

def stays_at_its_size(change):
  """The page of the window before stands on when the terminal tells the size that it had, as it does once the size of a cell is known. Another size ends it."""
  h = Hand(change); me = h.furb.me; me.began, me.whole, me.held = h.now[0], False, {"room": h.furb.text("The page of before.")}
  h.step(["size", me.wide, me.height]); assert "The page of before." in h.page, h.page[:1500]
  h.step(["size", me.wide - 9, me.height]); assert "The page of before." not in h.page, h.page[:1500]

LAWS = [(stays_at_its_size, None, {"crates/furb-client/widgets/window.py": [("me.held if [wide, high] == [me.wide, me.height] else {}", "{}")]}), (no_rows_of_another, None, {W: [("bool(me.back) and not me.held and me.now - me.began < 1", "False")]}), (one_order, None, {"crates/furb-client/widgets/window.py": [("[0, 0])[1])", "[0, 0])[1]) * (me.clock[0] == at and key.endswith(f'.{me.clock[1]}'))")]}), (keeps_place, None, {"crates/furb-client/widgets/side.py": [("if how[0] != 3 or not me.whole", "if 1")]})]

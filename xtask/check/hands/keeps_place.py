from hands import Hand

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

LAWS = [(keeps_place, None, {"crates/furb-window/widgets/side.py": [("if how[0] != 3 or not me.whole", "if 1")]})]

"""The scenes of the kit roaming."""
def goes_along(w):
  """What he types in one window of a session stands in his other one, which types on and sends it, and what he wrote while one was closed is there as it opens."""
  w.until("to main +script"); w.type("go\r"); w.until("Done")
  two = type(w)(w.base); two.until("Message main")
  try:
    w.type("look at the"); two.until("┃ look at the"); two.type(" door"); w.until("┃ look at the door")
    two.type("\r"); w.until("(?m)^ +It heard look at the door"); w.until("Message main"); two.until("Message main")
    two.kill(); w.type("a second thought"); w.rest(2)
    two.open(); two.until("┃ a second thought"); w.type("\x15"); two.until("Message main")
  finally: two.kill()

WINDOWS = {"goes_along": ('''say("It is " + "here.")
---
say("It heard " + ("look at the door" if any("look at the door" in t for _, t in history) else "nothing"))''', goes_along)}
WINDOW_PLANTS = {"goes_along": ('  return {**now_, "key": key}', "  return below")}

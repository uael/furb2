WORDS = """said = [text for who, text in history if who[0] == "@"]
if said[-1][:4] == "make": await talk("kid", begin={"model": me.model, "given": {"by": me.name}, "source": "", "row": 0})
if said[-1][:4] == "work": await bash("sleep 99")
say("I know the walrus." if any("walrus" in text for text in said[:-1]) else "I know of no animal." if "what do you" in said[-1] else "Noted.")"""
PLANT = '@wrap("top")\ndef raw(below): return column(below, text("the walrus"))\n'
BARE = True

def empties(w):
  """/clear leaves the feed as in a new session, also with no kit: one quiet line says what was set aside, and a press shows it or brings it back."""
  def empty(when, *words):
    text = w.rest(0.5)
    left = [word for word in ("walrus", "Noted", "received", *words) if word in text]
    assert not left, f"{left} stands there {when}:\n{w.brief()}"
  w.until("to main +script"); w.type("remember the walrus\r"); w.until("Noted"); w.rest(1)
  w.type("/clear\r"); w.until("1 message set aside +bring it back"); empty("after /clear")
  for _ in range(9): w.point(40, 9, 64)
  empty("after the wheel")
  w.rest(1.5); w.kill(); w.open(); w.until("1 message set aside"); w.until("to main +script"); empty("in a window that began again")
  for size in (60, 24), (200, 50), (100, 30): w.resize(*size); w.until("1 message set aside"); empty(f"at {size}")
  w.type("what do you know of ?\r"); w.until("I know of no animal"); w.rest(1)
  w.press(*w.find("1 message set aside")); w.until("remember the walrus"); w.press(*w.find("1 message set aside")); empty("once it is shut")
  w.press(*w.find("bring it back")); w.until("remember the walrus"); w.until("what was said since is set aside"); assert "no animal" not in w.rest(), w.brief()
  w.type("work\r"); w.until("sleep 99"); w.type("/clear\r"); w.until("still works"); w.until("/clear stop"); assert "walrus" in w.text(), w.brief()
  w.type(" stop\r"); w.until("messages set aside +bring them back"); empty("after /clear stop", "sleep 99", "still works")
  w.type("/clear x\r"); w.until("say /clear, /clear stop"); w.type("\x15"); w.until("Say what comes next")
  w.type("make a kid\r"); w.until("Noted"); w.rest(1); w.type("@kid\r"); w.until("to kid"); w.type("hello there\r"); w.until("hello there"); w.until("Noted"); w.rest(1)
  w.type("/clear\r"); w.until("1 message set aside"); empty("in the view of another agent", "hello there")

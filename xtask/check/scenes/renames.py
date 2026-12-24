import re
WORDS = """said = [text for who, text in history if who[0] == "@"]
if said[-1][:4] == "make": await talk("kid", begin={"model": me.model, "given": {"by": me.name}, "source": "", "row": 0})
if said[-1][:4] == "name": await talk("kid", rename="child")
if said[-1][:4] == "lead": await talk("main", rename="lead")
if said[-1][:4] == "work": await bash("sleep 99")
say(f"{me.name} heard {len(said)}.")"""
PLANT = '@wrap("top")\ndef raw(below): return column(below, text("← kid"))\n'
BARE = True

def renames(w):
  """An agent that takes another name while he looks at it stays before him with all that it said and does, also in a window that begins again."""
  w.resize(130, 34); w.until("to main +script"); w.type("make a kid\r"); w.until("main heard 1"); w.rest(1)
  w.type("@kid\r"); w.until("← kid"); w.type("hello there\r"); w.until("kid heard 1"); w.type("work\r"); w.until("sleep 99"); w.rest(0.5)
  w.type("@main name it\r"); w.until("← child")
  def stands(when, *more):
    text = w.rest(0.8)
    assert "← kid" not in text and text.count("hello there") == 1 and "uael to kid" not in text and all(word in text for word in ("kid heard 1", *more)), f"{when} stands there:\n{w.brief()}"
  stands("after the new name", "sleep 99")
  w.type("/stop\r"); w.rest(1); w.type("and now\r"); w.until("child heard 3"); stands("after its next words", "and now")
  w.kill(); w.open(); w.until("← child"); w.until("child heard 3"); stands("in a window that began again", "and now")
  w.type("@main lead us\r"); w.until("lead us"); w.rest(1); w.type("\x1b"); w.until("Message lead")
  for when in "after its new name", "in a window that began again":
    w.type("are you there\r"); w.until("lead heard"); text = w.rest(0.8)
    assert not re.search(r"← |Message main|to main +script", text), f"the first agent is not the first one {when}:\n{w.brief()}"
    w.kill(); [past.unlink() for past in w.base.rglob("window.*.past")]; w.open(); w.until("Message lead")  # with no memory it knows the first agent by the name of its birth alone

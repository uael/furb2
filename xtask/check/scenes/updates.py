WORDS = 'say("heard")'
PLANT = '@on("open")\ndef raw(*x): view.agent = home()\n'

def updates(w):
  """A window goes on where he was under each newer build, however many came. From the second one on it did not know its own place on the disk: one opened on an agent jumped back to that agent, and another window could take its draft. A paste that is under way ends first: the rest of it went out as messages."""
  import os, shutil, sys, time
  main = sys.modules["__main__"]
  w.until("to main +script"); w.type("/start_agent writer\r"); w.until("2 agents")
  build = w.base / "furb"; shutil.copy2(main.FURB, build)
  one = main.Window(w.base, words=["--agent", "writer"]); one.until("to writer +script")
  one.type("\x1b[Z"); one.until("back to writer")
  for n in range(3):
    one.rest(0.8); before = one.raw.count(b"\x1b[>3u")
    new = build.with_name("new"); shutil.copy2(main.FURB, new); os.utime(new, (time.time() - 5,) * 2); new.replace(build)
    while one.raw.count(b"\x1b[>3u") == before: one.read(0.05)  # the bound of the check ends it
    one.until("to (main|writer) +script"); one.rest(0.5); one.until("back to writer")
  before = one.raw.count(b"\x1b[>3u"); one.type("\x1b[200~half a text\rand more")
  new = build.with_name("new"); shutil.copy2(main.FURB, new); os.utime(new, (time.time() - 5,) * 2); new.replace(build)
  one.rest(6); assert one.raw.count(b"\x1b[>3u") == before, f"a window began anew in the middle of a paste:\n{one.brief()}"
  one.type("\rto its end\x1b[201~")
  while one.raw.count(b"\x1b[>3u") == before: one.read(0.05)
  one.until("half a text"); one.until("to its end"); assert "heard" not in one.text(), f"a part of the paste went out:\n{one.brief()}"

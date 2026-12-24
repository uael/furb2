WORDS = 'say("heard")'
PLANT = '@on("woken", "open")\ndef raw(*x): view.agent = home()\n'

def updates(w):
  """A window goes on where he was under each newer build, however many came. From the second one on it did not know its own place on the disk: one opened on an agent jumped back to that agent, and another window could take its draft."""
  import os, shutil, sys, time
  main = sys.modules["__main__"]
  w.until("to main +script"); w.type("/start_agent writer\r"); w.until("2 agents")
  build = w.base / "furb"; shutil.copy2(main.FURB, build)
  one = main.Window(w.base, words=["--agent", "writer"]); one.until("to writer +script")
  one.type("\x1b[Z"); one.until("back to writer")
  for n in range(3):
    one.rest(0.8); before = one.raw.count(b"\x1b[?1049h")
    new = build.with_name("new"); shutil.copy2(main.FURB, new); os.utime(new, (time.time() - 5,) * 2); new.replace(build)
    while one.raw.count(b"\x1b[?1049h") == before: one.read(0.05)  # the bound of the check ends it
    one.until("to (main|writer) +script"); one.rest(0.5)
    assert "back to writer" in one.text(), f"after build {n + 1} the window left his view:\n{one.brief()}"

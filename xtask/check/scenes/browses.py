WORDS = 'say("Read https://example.org/a first.")'
PLANT = '@click("link")\ndef _(where): pass\n'

def browses(w):
  """A link that he presses goes to the program that his terminal names for it, since he may sit at another machine. When that one cannot open it, this machine does."""
  import os, sys, time
  w.until("to main +script"); w.kill()
  tools = w.base / "tools"; tools.mkdir()
  for name, ends in ("named", 0), ("fails", 1), ("open", 0), ("xdg-open", 0):
    (tools / name).write_text(f'#!/bin/sh\necho "{name.replace("xdg-", "")} $1" >> {tools}/opened\nexit {ends}\n'); (tools / name).chmod(0o755)
  def opens(browser, *rows):
    w.env = {**w.env, "PATH": f"{tools}:{os.environ['PATH']}", "BROWSER": browser}; (tools / "opened").write_text("")
    w.open(); w.until("(?m)^ +Read https://example.org/a"); w.press(*w.find("example.org/a")); late = time.monotonic() + sys.modules["__main__"].LAST
    while (tools / "opened").read_text().splitlines() != [f"{row} https://example.org/a" for row in rows]: assert time.monotonic() < late, (browser, (tools / "opened").read_text()); w.read(0.05)
    w.kill()
  w.open(); w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +Read https://example.org/a"); w.kill()
  opens(str(tools / "named"), "named"); opens(str(tools / "fails"), "fails", "open"); opens("no such program", "open"); w.open(); w.until("to main +script")

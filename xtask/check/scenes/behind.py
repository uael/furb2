WORDS = """say("heard")
---
for n in range(3000): say(f"thing {n} of many")
say("all came")"""
PLANT = """@on("grown")
def _(*_):  # as a window that computes each row that ever came
  for _ in items: sum(range(20_000))
"""

def behind(w):
  """A window opened after a night of work stood at `loading the session` for over a minute: it went on from what the last one had kept and computed each row since, those of all agents. It takes one page, however much came."""
  import resource, subprocess, sys
  main = sys.modules["__main__"]
  def opens(newest):
    """The seconds of the processor that a window takes until the newest words stand there, and it says no more that it loads."""
    w.open(); w.until(r"(?s)\A(?!.*(loading the session|starting)).*" + newest); before = used(); w.kill(); return used() - before
  def used(): return sum(resource.getrusage(resource.RUSAGE_CHILDREN)[:2])  # of the windows that ended
  w.until("to main +script"); w.type("hello\r"); w.until(r"(?m)^ +heard"); w.until("Done"); w.rest(2); w.kill()
  few = opens("heard")
  subprocess.run([main.FURB, "say", "go"], cwd=w.room, env={**main.around(w.base), "FURB_ROOT": str(main.ROOT)}, stdin=subprocess.DEVNULL, capture_output=True, timeout=120, check=True)
  many = opens("all came")
  assert many < few + 0.6, f"a window took {few:.2f} s of the processor for a page, and {many:.2f} s once 3000 rows had come"

WORDS = """say("heard")
---
for n in range(3000): say(f"thing {n} of many")
say("all came")"""
BARE = True  # what the programs of kits compute is counted with the window that waits for them
PLANT = """once_ = []
@wrap("room")
def _(below):  # as a window that computes each row that ever came: a fixed sum, below the bound of a step, since one that went over it was turned off and took nothing
  if len(items) > 20 and not once_: once_.append(1); [sum(range(400_000)) for _ in range(400)]
  return below
"""

def behind(w):
  """A window opened after a night of work stood at `loading the session` for over a minute: it went on from what the last one had kept and computed each row since, those of all agents. It takes one page, however much came."""
  import resource, subprocess, sys, time
  main = sys.modules["__main__"]
  def opens(newest):
    """The seconds of the processor that a window takes until the newest words stand there, and it says no more that it loads."""
    w.open(); w.until(r"(?s)\A(?!.*(loading the session|starting)).*" + newest); before = used(); w.kill(); return used() - before
  def used(): return sum(resource.getrusage(resource.RUSAGE_CHILDREN)[:2])  # of the windows that ended
  w.until("to main +script"); w.type("hello\r"); w.until(r"(?m)^ +heard"); w.until("Done"); w.rest(2); w.kill()
  few = opens("heard")
  subprocess.run([main.FURB, "say", "go"], cwd=w.room, env={**main.around(w.base), "FURB_ROOT": str(main.ROOT)}, stdin=subprocess.DEVNULL, capture_output=True, timeout=120, check=True)
  late = time.monotonic() + main.LAST  # `furb say` waits for no end of what it began, and a window that opens before it draws each row as it comes
  while not any(b'"all came"' in one.read_bytes() for one in w.session().glob("*/log*")): assert time.monotonic() < late, "the rows never came"; time.sleep(0.2)
  many = opens(r"\n +all came")  # its program holds the words too
  assert many < few + 0.6, f"a window took {few:.2f} s of the processor for a page, and {many:.2f} s once 3000 rows had come"

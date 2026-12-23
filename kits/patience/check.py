"""A wait on what runs is asked about after a while, each time later, and a wait on a person never."""
PROGRAMS = ["await bash('a listener')", "await asyncio.sleep(9000)"]
PLANTS = [
  ("a long wait is told to nobody", "    p.news, p.asked = True, now\n", "    p.asked = now\n"),
  ("a person who thinks is no reason to wait", ' or a.id.startswith("prompt")', ""),
  ("a wait that is right is asked about for ever", "* 2 ** min(max(p.idle - 1, 0), 3)", ""),
  ("a program that sleeps for hours is no wait", "if on or any(not one[2].cancelled() for one in loop().timers)", "if on"),
  ("two acts at once leave two timers", "  old, me.watch = getattr(me, \"watch\", None), asyncio.current_task()", "  old = getattr(me, \"watch\", None); await asyncio.sleep(0); me.watch = asyncio.current_task()"),
]

def waits(texts, Walk):
  """A listener that wakes in hours: the mind is asked after 15 minutes, then 30, 60 and 120, and a new act begins the count again."""
  for program in "await bash('a listener')", "await asyncio.sleep(90_000)":
    w = Walk(texts, ["patience"]); w.step("prompt", "prompt9", "int", "work", [])
    reply = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
    w.give(reply(), [program, 100]); began, seen = w.now, []
    for _ in range(4):
      while not reply():
        if w.clock is None or w.clock - began > 90_000: return f"{program}: after {seen} minutes nobody asks"
        w.tick()
      seen.append((w.now - began) / 60); w.give(reply(), ["pass", 100])
    if seen != [15, 45, 105, 225]: return f"{program}: the questions come after {seen} minutes"

def person(texts, Walk):
  w = Walk(texts, ["patience"]); w.step("prompt", "prompt9", "int", "work", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await prompt(int, 'which?', '@people')", 100])
  if w.clock is not None: return f"who waits for a person is asked at {w.clock}"

def single(texts, Walk):
  """A timer that nobody cancels keeps furb from ending a program that nothing can wake."""
  w = Walk(texts, ["patience"]); w.step("prompt", "prompt9", "int", "work", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await asyncio.gather(bash('one'), bash('two'))", 100])
  live = sum(not one[2].cancelled() for one in w.kernel.loop.timers)
  if live != 1: return f"{live} timers run after two acts at once"

SCENES = {"a listener": waits, "a person thinks": person, "two acts at once": single}

"""A wait on what runs is asked about after a while, each time later, and a wait on a person never."""
import json
PROGRAMS = ["await bash('a listener')", "await asyncio.sleep(9000)"]
PLANTS = [
  ("while the one that goes on lacks a login, the model before stays away", "return _back()\n", "return\n"),
  ("the model before never comes back", "if (loop().time() > one[1] if", "if (False if"),
  ("the model that a person took is taken away again", "if gone and me.model != gone[-1][2]: gone.clear()", "pass"),
  ("two that name each other ask in turn for ever", " or full[4] in (me.model, *(one[0] for one in gone))", ""),
  ("the second of three comes back and never the first", "gone[open_[0]][0], []", "gone[open_[-1]][0], []"),
  ("a reply that was refused leaves the other model there for good", 'id.startswith("reply") and not error', "False"),
  ("any call that ends brings the model back that refuses", 'id.startswith("reply") and not error', "True"),
  ("a person is asked though another model can answer", 'if p.why.startswith("refused"): p.why = ""', "pass"),
  ("a long wait is told to nobody", "    p.unread, p.now, p.asked = True, True, now\n", "    p.asked = now\n"),
  ("a person who thinks is no reason to wait", 'any(a.what[0] != "ask" for a in on)', "on"),
  ("what nobody works on waits as long as the rest", " / (5 if _idle() else 1)", ""),
  ("a wait that is right is asked about for ever", "* 2 ** min(max(p.idle - 1, 0), 3)", ""),
  ("a program that sleeps for hours is no wait", " or any(one[2].get_context().get(program) in running and not one[2].cancelled() for one in loop().timers)", ""),
  ("the timer of a kit makes a wait on another agent one to ask about", "one[2].get_context().get(program) in running and ", ""),
  ("a command of minutes holds the work", "  a.by.unread = a.by.now = True\n", "  pass\n"),
  ("a command of a kit is told", "a.kit not in kits and ", ""),
  ("a command is named by the program that a kit put before it", 'getattr(a, "command", a.what[1][0]))[:100]', "a.what[1][0])[:100]"),
  ("a command with a timeout of its own holds the work", "a.kit not in kits and ", "a.what[1][2] == 600 and a.kit not in kits and "),
  ("a tail that holds back the output is not named", "if held else", "if 0 else"),
  ("a silent command says nothing of what it used", " if used else \"\")", " if 0 else \"\")"),
  ("a command that no program awaits is told", 'a.by.state == "works" and ', ""),
  ("who asked an agent whose model is full hears nothing", 'send("say", who, ""', 'str((who, ""'),
  ("a host that fails for a minute is told as a limit", 'or not one.get("waits", "").startswith("limit")', ""),
  ("two calls at once leave two timers", "  old, me.watch = getattr(me, \"watch\", None), asyncio.current_task()", "  old = getattr(me, \"watch\", None); await asyncio.sleep(0); me.watch = asyncio.current_task()"),
]

def waits(texts, Walk):
  """A listener that wakes in hours: the agent is asked after 15 minutes, then 30, 60 and 120, and a new call begins the count again."""
  for program in "await bash('a listener', timeout=90_000)", "await asyncio.sleep(90_000)":
    w = Walk(texts, ["patience"]); w.step("ask", "ask9", "int", "work", [])
    reply = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
    w.give(reply(), [program, 100]); began, seen = w.now, []
    for _ in range(4):
      while not reply():
        if w.clock is None or w.clock - began > 90_000: return f"{program}: after {seen} minutes nobody asks"
        w.tick()
      seen.append((w.now - began) / 60); w.give(reply(), ["pass", 100])
    if seen != [15, 45, 105, 225]: return f"{program}: the questions come after {seen} minutes"

def looks(texts, Walk):
  """A command that a program awaits gives one turn after a minute with what it wrote, also when it has a timeout of its own, and none when its agent knows already that it runs, when a kit began it, or once it ended."""
  def play(program, wrote="3 of 90 tests"):
    w = Walk(texts, ["patience"]); w.step("kit", "lent", "async def checks(): return await bash('npm test')", {}); w.step("ask", "ask9", "int", "work", []); began = w.now
    open_ = lambda kind: [n for n, a in w.open.items() if a[0] == kind]
    w.give(open_("reply")[0], [program, 100])
    while not (more := [n for n in open_("bash") if "/out" in w.open[n][2][0]]) and w.clock is not None and w.clock - began < 800: w.tick()
    if not more: return w, None
    w.give(more[0], [0, wrote])
    if not wrote: w.give(next(n for n in open_("bash") if "ps -" in w.open[n][2][0]), [0, "7 201.36 12"])
    return w, w.now - began
  for program in "print(await bash('npm test', timeout=1200))", "print(await bash('npm test'))":
    w, at = play(program)
    if at is None or not 59 < at < 62: return f"{program} is looked at after {at} s"
  if "3 of 90 tests" not in str([a[2] for a in w.open.values() if a[0] == "reply"]): return "its agent gets no turn with what it wrote"
  if "`| tail` holds it back" not in str([a[2] for a in play("print(await bash('npm test 2>&1 | tail -80'))", "")[0].open.values() if a[0] == "reply"]): return "nobody says why nothing is seen of a command behind a tail"
  if "nothing yet. What runs of it used 7 s of the processor, and the load of the machine is 201 on 12 cores." not in str([a[2] for a in play("print(await bash('npm test'))", "")[0].open.values() if a[0] == "reply"]): return "nobody says whether a silent command works or waits"
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["pass", 100])
  if (at := w.clock) is not None and at - w.now < 600: return f"after pass it is asked again in {at - w.now} s"
  w, _ = play("a = bash('TEAM_WHO=x heavy'); a.command = 'npm test'; print(await a)")
  if "goes on: npm test\\n" not in (said := str([a[2] for a in w.open.values() if a[0] == "reply"])): return f"a command that a kit runs in a way of its own is named {said[-400:]}"
  for program in "await checks()", "bash('npm test')":
    if (at := play(program)[1]) is not None: return f"{program} is looked at after {at} s"

def unworked(texts, Walk):
  """While a long command runs for one ask, another one that nothing works on is told after a fifth of the time."""
  w = Walk(texts, ["patience"]); reply = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
  w.step("ask", "ask9", "int", "work", []); w.give(reply(), ["await bash('long', timeout=7200)", 100])
  w.step("ask", "ask10", "int", "more", []); w.give(reply(), ["pass", 100]); began = w.now
  while not reply() and w.clock is not None and w.clock - began < 3600: w.tick()
  if not reply() or not 170 < w.now - began < 190: return f"what nothing runs for is told after {w.now - began} s"
  if "Nothing runs for ask10" not in str(w.furb.history): return "it does not say which one"

def person(texts, Walk):
  w = Walk(texts, ["patience"]); w.step("ask", "ask9", "int", "work", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await ask(int, 'which?', '@people')", 100])
  if w.clock is not None: return f"who waits for a person is asked at {w.clock}"
  w = Walk(texts, ["patience"]); w.step("kit", "clock", "async def _ticks(): await asyncio.sleep(9000)\nstart(_ticks)", {}); w.step("ask", "ask9", "int", "work", []); began = w.now
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await ask(int, 'which?', 'other')", 100])
  while w.clock is not None and w.clock - began < 8000: w.tick()
  if any(a[0] == "reply" for a in w.open.values()): return f"who waits for another agent is asked after {w.now - began} s, since a kit sleeps"

def full(texts, Walk):
  """A model at its limit for days: each agent that asked this one hears it once, a person not, and of a host that fails nobody hears here."""
  def told(line):
    w = Walk(texts, ["patience"]); said, step = [], w.kernel.step
    def hears(data): got = step(data); said.extend((c[2], c[4]) for c in json.loads(got)["calls"] if c[0] == "say"); return got
    w.kernel.step = hears
    w.step("ask", "ask8", "int", "of a person", []); w.step("ask", "ask9", "int", "work", [], "boss"); w.step("ask", "ask10", "int", "more", [], "boss"); began = w.now
    while w.clock is not None and w.now - began < 600:
      w.tick()
      for name in [n for n, a in w.open.items() if a[0] == "bash"]: w.give(name, [0, line])
    return [one for one in said if one[0]]
  got = told('{"waits": "limit: full until Tue 23:13", "until": 9e9, "down": 9e9}\n')
  if [one[0] for one in got] != ["boss"] or "full until Tue 23:13" not in got[0][1]: return f"of a limit of days these hear: {got}"
  for line in '{"waits": "busy: 529", "until": 9e9, "down": 5}\n', '{"waits": "limit: a minute", "until": 9}\n', '{"text": "x = 1"', "":
    if got := told(line): return f"after {line} these hear: {got}"

def single(texts, Walk):
  """A timer that nobody cancels keeps furb from ending a program that nothing can wake."""
  w = Walk(texts, ["patience"]); w.step("ask", "ask9", "int", "work", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await asyncio.gather(bash('one'), bash('two'))", 100])
  live = sum(not one[2].cancelled() for one in w.kernel.loop.timers)
  if live != 1: return f"{live} timers run after two calls at once"

def gives_way(texts, Walk):
  """At its limit each model gives way to the one that its provider names, a second time too, and the most wanted one that is open again comes back, unless somebody took another."""
  def play(*events):
    w = Walk(texts, ["patience"]); w.step("ask", "ask99", "int", "work", []); seen = []
    for at, error in events:
      w.now = at
      if error == "third": w.step("set", "model", "third", None, None, None); continue
      if error == "ends": w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, "x"]); continue
      if not any(a[0] == "reply" for a in w.open.values()): return seen + ["nobody"]
      name, model = next((n, a[2][0]) for n, a in w.open.items() if a[0] == "reply"); seen.append(model)
      if error == "bash": w.give(name, ["a = bash('x')\nprint(1)", 100]); continue
      w.give(name, *([None, error] if error else [[f"print({len(seen)})", 100]]))
    return seen
  one, two = "limit: the first is full until 14:00 [500 codex/a]", "limit: the second is full too [300 openrouter/b]"
  for events, want in (
    [(1, one), (2, None), (501, None), (502, None)], ["script", "codex/a", "codex/a", "script"]), (
    [(1, one), (2, two), (3, None), (301, None), (302, None), (501, None), (502, None)], ["script", "codex/a", "openrouter/b", "openrouter/b", "codex/a", "codex/a", "script"]), (
    [(1, one), (2, two), (600, None), (601, None)], ["script", "codex/a", "openrouter/b", "script"]), (
    [(1, one), (2, "third"), (501, None), (502, None)], ["script", "third", "third"]), (
    [(1, one), (2, "limit: full [900 script]"), (3, None)], ["script", "codex/a", "codex/a"]), (
    [(1, "refused: stopped by a safety check [0 codex/a]"), (2, None), (3, None)], ["script", "codex/a", "script"]), (
    [(1, "bash"), (2, "refused: stopped by a safety check [0 codex/a]"), (3, "ends"), (4, None), (5, None)], ["script", "script", "codex/a", "script"]):
    if (seen := play(*events)) != want: return f"after {events} the models that were asked are {seen}"

def lacks(texts, Walk):
  """The model that goes on lacks a login: the first one comes back when its limit is over, though nothing runs that could end."""
  w = Walk(texts, ["patience"]); w.step("ask", "ask99", "int", "work", []); w.now = 1
  reply = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
  for error in "limit: the first is full until 14:00 [500 codex/a]", "needs a person: ChatGPT is signed out": w.give(reply(), None, error)
  if reply(): return "a model that nobody signed in is asked again"
  while not reply() and w.clock is not None and w.clock < 5000: w.tick()
  if not reply() or w.open[reply()][2][0] != "script" or not 500 < w.now < 510: return f"at {w.now} s nobody asks the model whose limit was over at 500, and there stand {w.open}"
  if any(a[0] == "ask" and a[1] == "@people" for a in w.open.values()) or "signed out" in str([a for a in w.open.values() if a[0] == "ask"]): return f"it still says that a login is missing: {w.open}"

SCENES = {"a limit of days": full, "a limit moves the work on": gives_way, "the model that goes on lacks a login": lacks, "a listener": waits, "a person thinks": person, "a command of minutes": looks, "two calls at once": single, "an ask that nothing runs for": unworked}

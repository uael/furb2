"""Work that begins at a time: once, on days of the week, or after a span, with a model or with a def alone. try.py plays when.py, which knows the clock on the wall."""
import json

PROGRAMS = ["await schedule('look', after='20m')", "def looks(): return 'a thing'\nawait schedule(looks, after='1h')", "print(await schedule())", "try: await schedule('look', every='day', at='9')\nexcept Refused: pass"]
COMMANDS = ["/schedule", "/schedule after=20m look at it"]
LINES = {"/schedule every=weekdays at=09:00 Read the new issues": {"every": "weekdays", "at": "09:00", "what": "Read the new issues"}, "/schedule off=job1": {"off": "job1"}}
WORDS = {("schedule", "after"): ("20m", "20m"), ("schedule", "every"): ("20m", "20m"), ("schedule", "at"): ("9", "9"), ("schedule", "off"): ("job1", "job1")}
PLANTS = [
  ("a job runs and wakes nobody", '  p.unread, p.idle, p.why = True, 0, ""\n', ""),
  ("a job that comes again comes once", 'if job["span"] or job["days"]: job["last"], job["due"] = due, None', "if False: pass"),
  ("each run that was missed comes", "* (math.floor((now - job[\"last\"]) / job[\"span\"]) + 1), \"\"", ', ""'),
  ("a span drifts by what a run was late", 'job["last"], job["due"] = due, None\n  else: del _own["jobs"][id]\n  late', 'job["last"], job["due"] = now, None\n  else: del _own["jobs"][id]\n  late'),
  ("nobody hears that a run is late", "* (now - due > 90)", "* False"),
  ("a copy runs the jobs of its source too", '_own["of"] = me.name; _own["jobs"].clear()', '_own["of"] = me.name'),
  ("runs that nobody read stand there twice", 'if any(who == "schedule" and re.match(rf"{id}\\b", was) for who, was in inbox): return', "pass"),
  ("two jobs leave two timers", "  if old: old.cancel(); await asyncio.sleep(0)\n", ""),
  ("a def that found nothing wakes a model", "if got and (not raised or raised != was)", "if not raised or raised != was"),
  ("a def that fails in the same way wakes a model each time", "if got and (not raised or raised != was)", "if got"),
  ("a def begins again while it runs", "if (old := _tasks_.get(id)) and not old.done(): return", "pass"),
  ("a time that is not known ends the job in silence", 'job["due"], job["why"] = loop().time() + 600, str(x)', 'del _own["jobs"][id]'),
  ("the same fault of the clock is told each time", '    if not job["why"]: _wakes(id, f"{id} does', '    _wakes(id, f"{id} does'),
  ("what ran before he went back runs again", 'if job["due"] is None or job["due"] > now: continue', "continue"),
  ("a job of an agent is known to no person", 'if by[:1] != "@": send(', "if False: send("),
  ("a job that is over goes on", "    del jobs[off]\n", ""),
]

def _begin(texts, Walk, code):
  """An agent whom a person asked in the room, and who answered with this program."""
  w = Walk(texts, ["schedule"]); w.now = 1.8e9; w.say("")
  w.give(_open(w, "reply")[0], [code + "\nsay('done')", 100])
  return w

def _open(w, kind): return [n for n, a in w.open.items() if a[0] == kind]
def _clock(w, seconds): w.give(_open(w, "bash")[0], [0, json.dumps([w.now + seconds, "Thu 24 December at 09:00 CET"])])
def _read(w, word): return [text for who, text in w.furb.history + w.furb.inbox if who == "schedule" and word in text]
def _rests(w): w.give(_open(w, "reply")[0], ["say('read')", 100])

def _turn(w, on):
  if on: w.on.add("schedule"); w.step("kit", *w.kits["schedule"])
  else: w.on.remove("schedule"); w.step("kit", "schedule", None)

def days(texts, Walk):
  """Each weekday at nine: the agent is woken then, reads the words, and the next day comes from the machine, asked with the time of now."""
  w = _begin(texts, Walk, "print(await schedule('read the issues', every='weekdays', at='09:00'))")
  asked = json.loads(w.open[_open(w, "bash")[0]][2][1])
  if asked["days"] != [0, 1, 2, 3, 4] or asked["clock"] != [9, 0, 0] or asked["after"] != w.now: return f"the machine is asked {asked}"
  _clock(w, 3600)
  if _open(w, "reply"): _rests(w)
  for n in 1, 2:
    if _open(w, "reply"): return f"before run {n} a model is asked"
    due = w.clock; w.tick()
    if w.now != due or not _open(w, "reply") or len(got := _read(w, "read the issues")) != n: return f"run {n} at {w.now}: {got} with {w.open}"
    _rests(w)
    if json.loads(w.open[_open(w, "bash")[0]][2][1])["after"] < due: return "the next day is asked from before this one"
    _clock(w, 86400)

def spans(texts, Walk):
  """Every 20 minutes counts from the run that was due. After hours with the machine off it comes once, says how late, and goes on in its old steps."""
  w = _begin(texts, Walk, "await schedule('look', every='20 minutes')"); began = w.now
  if w.clock != began + 1200: return f"the first run is at {w.clock - began} s"
  w.now = w.clock + 5; w.step("tick"); _rests(w)
  if w.clock != began + 2400: return f"the second run is at {w.clock - began} s"
  w.now = began + 9000; w.step("tick")
  if len(got := _read(w, "look")) != 2 or "2 hours late" not in got[1] or "late" in got[0]: return f"after a night the agent reads {got}"
  _rests(w)
  if w.clock != began + 9600: return f"after a night the next run is at {w.clock - began} s"

def once(texts, Walk):
  w = _begin(texts, Walk, "await schedule('call the doctor', after='2h')"); began = w.now; w.tick()
  if w.now != began + 7200 or len(_read(w, "call the doctor")) != 1: return f"at {w.now - began} s the agent reads {w.furb.history[-3:]}"
  _rests(w)
  if w.clock is not None or w.furb.me.schedule["jobs"]: return "what comes once comes again"

def unread(texts, Walk):
  """Three runs come while the agent writes one long reply: they stand in its next turn once."""
  w = _begin(texts, Walk, "await schedule('look', every='20m')"); w.tick()
  for _ in range(3): w.tick()
  if len(got := [t for who, t in w.furb.inbox if who == "schedule"]) != 1: return f"three runs wait as {got}"

def defs(texts, Walk):
  """A def runs with no model, and wakes one only by what it returns or by a fault that is new. One that still runs is not begun again."""
  w = _begin(texts, Walk, """found, runs = [], []
async def looks():
  runs.append(1)
  if found == ['slow']: await bash('slow')
  if found == ['bad']: raise ValueError('no net')
  return found and found[0]
await schedule(looks, every='20m')""")
  found, runs = w.kernel.names["found"], w.kernel.names["runs"]
  w.tick(); w.tick()
  if len(runs) != 2 or _open(w, "reply"): return f"{len(runs)} runs that found nothing, and open is {w.open}"
  found[:] = ["bad"]; w.tick()
  if not _open(w, "reply") or len(_read(w, "ValueError: no net")) != 1: return "a def that raised wakes nobody"
  _rests(w); w.tick()
  if _open(w, "reply"): return "the same fault wakes a model again"
  found[:] = ["an issue"]; w.tick()
  if not _open(w, "reply") or len(_read(w, "an issue")) != 1: return "what a def found wakes nobody"
  _rests(w); found[:] = ["slow"]; was = len(runs); w.tick(); w.tick(); w.tick()
  if len(runs) != was + 1: return f"a def that still runs was begun {len(runs) - was} times"

def copied(texts, Walk):
  w = _begin(texts, Walk, "await schedule('look', every='20m')"); w.copy()
  if w.clock is not None or w.furb.me.schedule["jobs"]: return "a copy has the jobs of its source"

def ends(texts, Walk):
  """Two jobs have one timer, and with the last job it goes. A kit that comes back goes on with the jobs."""
  w = _begin(texts, Walk, "await schedule('one', every='20m'); await schedule('two', every='30m')")
  live = lambda: sum(not one[2].cancelled() for one in w.kernel.loop.timers)
  if live() != 1: return f"two jobs have {live()} timers"
  w.command("/schedule off=job1"); w.command("/schedule off=job9")
  if [*w.furb.me.schedule["jobs"]] != ["job2"]: return f"after off=job1 stand {w.furb.me.schedule['jobs']}"
  _turn(w, False)
  if live(): return "a kit that is off has a timer"
  _turn(w, True)
  if live() != 1: return "a kit that came back runs no job"
  w.command("/schedule off=job2")
  if live(): return "with no job a timer stays"

def unknown(texts, Walk):
  """The machine gives no time after a run: the agent hears it once, and the job is asked about again until it has one."""
  w = _begin(texts, Walk, "await schedule('look', every='day', at='9')"); _clock(w, 3600)
  w.tick(); _rests(w)
  for _ in range(3):
    w.give(_open(w, "bash")[0], [127, "no python3"])
    if _open(w, "reply"): _rests(w)
    if w.clock != w.now + 600: return f"after a fault it is asked again at {w.clock}"
    w.tick()
  if len(got := _read(w, "no python3")) != 1: return f"the fault is told as {got}"
  _clock(w, 60); w.tick()
  if len(_read(w, ": look")) != 2: return "a job whose time was not known for a while is lost"

def went_back(texts, Walk):
  """What ran after the moment to which he went back is no reason to run it again: once is over, and what comes again goes on."""
  w = Walk(texts, ["schedule"], keeps=True); w.now = 1.8e9; w.say("")
  w.give(_open(w, "reply")[0], ["await schedule('one', after='20m'); await schedule('two', every='20m')\nsay('done')", 100])
  began, at = w.now, w.marks[-1]; w.tick(); _rests(w); w.now = began + 6000
  w.back(type("", (), {"choice": lambda _, marks: at})())
  if _open(w, "reply") or [*w.furb.me.schedule["jobs"]] != ["job2"] or w.clock != began + 7200: return f"after he went back stand {w.furb.me.schedule['jobs']}, open is {w.open} and the clock is {w.clock and w.clock - began}"

def told(texts, Walk):
  """What an agent sets, and that it begins, is said to people. What a person sets is told to him alone."""
  w = Walk(texts, ["schedule"]); w.now = 1.8e9; w.say(""); said, step = [], w.kernel.step
  def hears(data): got = step(data); said.extend(c[4] for c in json.loads(got)["calls"] if c[0] == "say" and c[2] == ""); return got
  w.kernel.step = hears
  w.give(_open(w, "reply")[0], ["await schedule('look', every='20m')\nsay('done')", 100])
  w.command("/schedule after=5h call him"); w.tick()
  if (got := [one for one in said if "job" in one]) != ["I set job1, every 20m, next in 20 minutes: look", "job1 begins: look"]: return f"people read {got}"

def refused(texts, Walk):
  """What cannot be says what can."""
  w = _begin(texts, Walk, """told = []
def quick(): pass
for how in dict(), dict(every='month', at='9'), dict(every='day'), dict(every='20m', at='9'), dict(every='5s'), dict(at='25:00'), dict(at='2026-02-31 09:00'), dict(after='soon'), dict(after='5m', at='9'), dict(every='mon', at='2026-12-28 09:00'):
  try: await schedule('look', **how); told.append(how)
  except Refused as x: assert '=' in str(x) or 'take' in str(x), x
await schedule(quick, every='5s')""")
  if (got := w.kernel.names["told"]) or not w.furb.me.schedule["jobs"]: return f"these were taken: {got}"

SCENES = {"each weekday at nine": days, "every 20 minutes": spans, "once in two hours": once, "runs that nobody read": unread, "a def with no model": defs, "a copy of an agent with jobs": copied, "jobs end": ends, "the machine gives no time": unknown, "he went back": went_back, "people hear of a job": told, "refusals of schedule": refused}

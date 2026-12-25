"""Work that begins at a time: once, on days of the week, or after a span, with a model or with a def alone. try.py plays when.py, which knows the clock on the wall."""
import json, re

PROGRAMS = ["await schedule('look', after='20m')", "def looks(): return 'a thing'\nawait schedule(looks, after='1h')", "print(await schedule())", "try: await schedule('look', every='day', at='9')\nexcept Refused: pass"]
COMMANDS = ["/schedule", "/schedule after=20m look at it"]
LINES = {"/schedule every=weekdays at=09:00 Read the new issues": {"every": "weekdays", "at": "09:00", "task": "Read the new issues"}, "/schedule off=job1": {"off": "job1"}, "/schedule pause=job1": {"pause": "job1"}, "/schedule resume=job1": {"resume": "job1"}, "/schedule now=job1": {"now": "job1"}}
WAKES = ("/schedule now=",)
WORDS = {("schedule", "after"): ("20m", "20m"), ("schedule", "every"): ("20m", "20m"), ("schedule", "at"): ("9", "9"), **{("schedule", word): ("job1", "job1") for word in ("off", "now", "pause", "resume")}}
PLANTS = [
  ("a job runs and wakes nobody", '  p.unread, p.idle, p.why = True, 0, ""\n', ""),
  ("a job that comes again comes once", 'if job["span"] or job["days"]: job["last"], job["due"] = due, None', "if False: pass"),
  ("each run that was missed comes", "* (math.floor((now - job[\"last\"]) / job[\"span\"]) + 1), \"\"", ', ""'),
  ("a span drifts by what a run was late", 'job["last"], job["due"] = due, None\n  else: _over_now(id, job)\n', 'job["last"], job["due"] = now, None\n  else: _over_now(id, job)\n'),
  ("nobody hears that a run is late", "* (now - due > 90)", "* False"),
  ("a copy runs the jobs of its source too", '_own["of"] = me.name; _own["jobs"].clear()', '_own["of"] = me.name'),
  ("runs that nobody read stand there twice", "was = next((t for t in inbox", "was = 0 and next((t for t in inbox"),
  ("what a def found is lost while the agent did not read the last", "if was and (not found or", "if was and (1 or"),
  ("the same finding stands there twice", ' or f"\\n{text}\\n" in f"\\n{was[1]}\\n")', ")"),
  ("two jobs leave two timers", "    for one in old: one.cancel()\n", ""),
  ("the timer of an older text of the kit goes on", "    for one in old: one.cancel()\n", "    old, _tasks_[\"timer\"] = _tasks_.get(\"timer\"), asyncio.current_task()\n    if old: old.cancel()\n"),
  ("a def that found nothing wakes a model", "if got and (not raised or raised != was)", "if not raised or raised != was"),
  ("a def that fails in the same way wakes a model each time", "if got and (not raised or raised != was)", "if got"),
  ("a def begins again while it runs", "if (old := _tasks_.get(id)) and not old.done(): return", "pass"),
  ("a time that is not known ends the job in silence", 'job["due"], job["why"] = loop().time() + 600, str(x)', 'del _own["jobs"][id]'),
  ("the same fault of the clock is told each time", '    if not job["why"]: _wakes(id, job, f"{id} does', '    _wakes(id, job, f"{id} does'),
  ("what ran before he went back runs again", 'if job["due"] is None or job["due"] > now: continue', "continue"),
  ("a job that he asked for is known to no person", "if by and not typed: send(", "if False: send("),
  ("what he asked for some replies ago is work of the agent", " and not p.words: break", ": break"),
  ("a job of the agent itself is told to people", 'if job["by"]: send(', "if True: send("),
  ("a job that nobody repairs is told to no person", "  one[\"told\"] = True\n", "  return\n"),
  ("a job that nobody repairs is told each time", "  one[\"told\"] = True\n", ""),
  ("the first failure is told to people", 'one["times"] < 3 or now - one["since"] < 1800', "False"),
  ("people read the raw words that a def found", "looks at it{_aim(job)}", "looks at it: {got}"),
  ("a sentence is cut where the row ends", "(?:[.!?](?=\\s|$)|$)", ".{0,90}"),
  ("half of a long sentence stands there", 'if row and len(row) <= 240 else "."', "if row else '.'"),
  ("a job that is over goes on", 'def _ends(id, job):\n  del _own["jobs"][id]\n', "def _ends(id, job):\n"),
  ("a window hears of no job", "  a = me.jobs = call(", "  if 0: call("),
  ("how a run ended is told to no window", 'job["run"]["end"] = loop().time()', "pass"),
  ("what the agent said of a run is lost", 'job["run"]["said"] = _first(text)', "pass"),
  ("what it says to one agent is what came of the run", 'if not to or to[:1] == "@":', "if True:"),
  ("a def that raised looks as one that went well", "bad=bool(raised))", "bad=False)"),
  ("a stop of a run looks as its end", 'id.startswith("reply"): job["run"].update(end=loop().time(), said="stopped", bad=True', 'id.startswith("reply"): job["run"].update(end=loop().time(), said="", bad=False'),
  ("a job that is paused begins", ' and not job.get("paused"): _begins(id, job)', ": _begins(id, job)"),
  ("what was due while it was paused comes at once", 'job["last"], job["due"] = max(job["last"], job["due"] or 0), None', "pass"),
  ("a run that he asks for moves the next one", '  _run(id, job, "")\n', '  _begins(id, job)\n'),
  ("what came once comes again after he began it", 'if not (job["span"] or job["days"]): _over_now(id, job)\n  _run', "_run"),
  ("each run of a def in vain is one more line of the log", "[] if _quick(job) else ", ""),
  ("a def that looks each second says each time that it runs", "if not _quick(job) and (", "if ("),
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
  """Three runs come while the agent writes one long reply: they stand in its next turn once. Of a def each thing that it found stands there, and the same one once."""
  w = _begin(texts, Walk, "await schedule('look', every='20m')"); w.tick()
  for _ in range(3): w.tick()
  if len(got := [t for who, t in w.furb.inbox if who == "schedule"]) != 1: return f"three runs wait as {got}"
  w = _begin(texts, Walk, "found = [1, 2, 2, 23]\ndef looks(): return f'issue {found.pop(0)}' if found else ''\nawait schedule(looks, every='20m')")
  for _ in range(5): w.tick()
  got = "\n".join(_read(w, "gave")); seen = re.findall(r"gave: issue (\d+)", got)
  if seen != ["1", "2", "23"]: return f"of what a def found while nobody read it stands {got!r}"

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

def renewed(texts, Walk):
  """The kit comes with a newer text, twice: the older timers end, so each run comes once, by the newest text."""
  w = _begin(texts, Walk, "runs = []\ndef looks(): runs.append(1); return f'thing {len(runs)}'\nawait schedule(looks, every='20m')"); runs = w.kernel.names["runs"]
  name, code, *given = w.kits["schedule"]
  for n in 1, 2: w.step("kit", name, f"{code}\n# text {n}\n", *given)
  if (live := sum(not one[2].cancelled() for one in w.kernel.loop.timers)) != 1: return f"after two newer texts {live} timers wait"
  w.tick()
  if len(runs) != 1 or len(_read(w, "thing")) != 1: return f"one time brings {len(runs)} runs, and the agent reads {_read(w, 'thing')}"
  if said := [a for a in w.open.values() if a[0] == "say"]: return f"people read {said}"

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

def _hears(texts, Walk):
  """An agent whom a person asked in the room, and all that the room reads from now on."""
  w = Walk(texts, ["schedule"]); w.now = 1.8e9; w.say(""); said, step = [], w.kernel.step
  def hears(data): got = step(data); said.extend(c[4] for c in json.loads(got)["calls"] if c[0] == "say" and c[2] == ""); return got
  w.kernel.step = hears
  return w, said

def own(texts, Walk):
  """What an agent sets for its own work tells people nothing, until it failed three times and nobody repaired it. That stands there once. What he asked for some replies ago is still his."""
  w, said = _hears(texts, Walk)
  w.give(_open(w, "reply")[0], ["print('I look first')", 100])
  w.give(_open(w, "reply")[0], ["await schedule('look', every='20m')\nsay('done')", 100])
  if not any("I set job1" in one for one in said): return f"of what he asked for people read {said}"
  w.tick(); said.clear()
  w.give(_open(w, "reply")[0], ["found = ['an issue']\ndef looks():\n  if found == ['bad']: raise ValueError('no net')\n  return found[0]\nawait schedule(off='job1')\nawait schedule(looks, every='20m')\nsay('read')", 100])
  w.tick()
  if len(_read(w, "an issue")) != 1: return "what a def of the agent found wakes nobody"
  w.kernel.names["found"][:] = ["bad"]; reads = []
  for _ in range(5):
    if _open(w, "reply"): _rests(w)
    w.tick(); reads.append([one for one in said if "job" in one])
  row = "job2 of agent1 failed 3 times in 40 minutes, and nobody repaired it: looks"
  if reads != [[], [], [row], [row], [row]]: return f"of a job of the agent people read {reads}"
  if len(_read(w, "nobody repaired it")) != 1: return "the agent does not hear that nobody repaired it"

def told(texts, Walk):
  """What a person asks an agent to set, and that it begins, is said to people. What he sets himself is told to him alone."""
  w, said = _hears(texts, Walk)
  w.give(_open(w, "reply")[0], ["await schedule('look', every='20m')\nsay('done')", 100])
  w.command("/schedule after=5h call him"); w.tick()
  if (got := [one for one in said if "job" in one]) != ["I set job1, every 20m, next in 20 minutes: look", "job1 begins: look"]: return f"people read {got}"
  _rests(w); w.say(""); said.clear()
  w.give(_open(w, "reply")[0], ["def landings():\n  '''What `main` got since the last look.'''\n  return '105 stand, `a1b2c3d..' + 'x' * 900\nawait schedule(off='job1')\nawait schedule(landings, every='3m')\nsay('done')", 100]); w.tick()
  if (got := [one for one in said if "found" in one]) != ["job3 found something, and agent1 looks at it: What main got since the last look."] or "x" * 900 not in str(_read(w, "job3")): return f"of what a def found people read {got}, and the agent {_read(w, 'job3')}"
  whole = "Read what came in since the last look at the shop,\nput the orders beside each other by the day on which they are due, and say which one is late."
  for words, wants in (whole + " Leave out the rest.", ": " + whole.replace("\n", " ")), ("look " * 60, "."):
    _rests(w); w.say(""); said.clear()
    w.give(_open(w, "reply")[0], [f"for one in [*me.schedule['jobs']]: await schedule(off=one)\nawait schedule({words!r}, every='20m')\nsay('done')", 100]); w.tick()
    if (got := [one.partition(" begins")[2] for one in said if " begins" in one]) != [wants]: return f"people read {got} of what a job is for, and not {wants!r}"

def _seen(w, of="jobs"):
  """What a window reads of the jobs, or nothing."""
  got = [a[2][3][0] for a in w.open.values() if a[0] == "ask" and "'state': 'jobs'" in str(a[2])]
  if len(got) > 1: raise AssertionError(f"{len(got)} calls say how the jobs are")
  return got[0][of] if got else {}

def outcomes(texts, Walk):
  """A window reads of each job when it comes next and how its last run ended: the last words of the agent to all before it rests, what a def gave, or its fault. One that he stops says so. What came once stays with its end."""
  w = _begin(texts, Walk, """found = []
def looks():
  if found == ['bad']: raise ValueError('no net')
  return found and found[0]
await schedule('read the news', every='20m'); await schedule(looks, every='30m'); await schedule('call him', after='2h')""")
  if (now := _seen(w)) and (now["job1"]["in"], now["job1"]["run"], now["job1"]["what"]) != (1200, None, "read the news") or len(now) != 3: return f"before a run a window reads {now}"
  w.tick()
  if (run := _seen(w)["job1"]["run"]) != [0, None, "", False]: return f"while it runs a window reads {run}"
  w.give(_open(w, "reply")[0], ["say('I look')\nsay('Two things are new.\\nMore below')\nsay('to you', 'agent9')", 100])
  if (run := _seen(w)["job1"]["run"]) != [0, 0, "Two things are new.", False]: return f"after it a window reads {run}"
  w.tick(); found, one = w.kernel.names["found"], _seen(w)["job2"]["run"]
  if one != [0, 0, "found nothing", False]: return f"a def in vain is told as {one}"
  found[:] = ["bad"]; w.command("/schedule now=job2")
  if (one := _seen(w)["job2"]["run"])[2:] != ["it raised ValueError: no net", True]: return f"a def that raised is told as {one}"
  _rests(w); found[:] = []; w.tick(); w.step("stop", _open(w, "reply")[0], "@ada")
  if (one := _seen(w)["job1"]["run"])[1:] != [0, "stopped", True]: return f"a run that he stopped is told as {one}"
  while "job3" in _seen(w):
    w.tick()
    if _open(w, "reply"): w.give(_open(w, "reply")[0], ["say('He comes.')", 100])
  if (run := _seen(w, "over")["job3"]["run"])[2:] != ["He comes.", False]: return f"what came once is told as {run}"

def holds(texts, Walk):
  """A job that is paused begins nothing. Once it goes on, what was due meanwhile is not made up for. One that he begins himself leaves the next run where it was, and what comes once has come then."""
  w = _begin(texts, Walk, "await schedule('look', every='20m')"); began = w.now; w.command("/schedule pause=job1")
  if w.clock is not None or not _seen(w)["job1"]["paused"]: return f"a job that is paused has its timer at {w.clock}, and a window reads {_seen(w)}"
  w.command("/schedule every=30m call him"); w.tick()
  if _read(w, "look") or not _read(w, "call him"): return "a paused job begins beside another one"
  _rests(w); w.command("/schedule off=job2")
  w.now = began + 3000; w.step("tick"); w.command("/schedule resume=job1")
  if _open(w, "reply") or w.clock != began + 3600 or _seen(w)["job1"]["paused"]: return f"after it goes on open is {w.open}, and the next run at {w.clock and w.clock - began}"
  w.command("/schedule now=job1")
  if not _open(w, "reply") or w.clock != began + 3600: return f"begun by him, open is {w.open}, and the next run at {w.clock and w.clock - began}"
  _rests(w); w.command("/schedule after=2h ring her"); w.command("/schedule now=job3")
  if len(_read(w, "ring her")) != 1 or [*_seen(w)] != ["job1"] or [*_seen(w, "over")] != ["job3"]: return f"what comes once, begun by him, leaves {_seen(w)}"
  _rests(w); w.command("/schedule pause=job7")
  if not any("job7 is no job" in t[1] for t in w.furb.history + w.furb.inbox): return "a job that is not there is paused"

def quiet(texts, Walk):
  """A def that looks each second and finds nothing makes no new call for each window, and the jobs of a memory from before a run was kept go on."""
  w = _begin(texts, Walk, "def looks(): pass\nawait schedule(looks, every='2s')\nawait schedule('look', every='20m')"); w.tick()
  at = lambda: [n for n, a in w.open.items() if "'state': 'jobs'" in str(a[2])]
  was = at(); w.tick(); w.tick(); w.tick()
  if at() != was: return "each look of a def in vain tells each window anew"
  for job in w.furb.me.schedule["jobs"].values(): job.pop("run", None)
  w.furb.me.schedule.pop("over", None); _turn(w, False); _turn(w, True); w.tick()
  if not _seen(w) or "look" not in str(w.furb.me.schedule["jobs"]): return "the jobs of an older memory are gone"

def refused(texts, Walk):
  """What cannot be says what can."""
  w = _begin(texts, Walk, """told = []
def quick(): pass
for how in dict(), dict(every='month', at='9'), dict(every='day'), dict(every='20m', at='9'), dict(every='5s'), dict(at='25:00'), dict(at='2026-02-31 09:00'), dict(after='soon'), dict(after='5m', at='9'), dict(every='mon', at='2026-12-28 09:00'):
  try: await schedule('look', **how); told.append(how)
  except Refused as x: assert '=' in str(x) or 'take' in str(x), x
await schedule(quick, every='5s')""")
  if (got := w.kernel.names["told"]) or not w.furb.me.schedule["jobs"]: return f"these were taken: {got}"

SCENES = {"each weekday at nine": days, "every 20 minutes": spans, "once in two hours": once, "runs that nobody read": unread, "a def with no model": defs, "a copy of an agent with jobs": copied, "jobs end": ends, "a newer text of the kit": renewed, "the machine gives no time": unknown, "he went back": went_back, "people hear of a job": told, "a job of the agent itself": own, "how a run ended": outcomes, "a job is paused and begun by hand": holds, "a def that looks each second": quiet, "refusals of schedule": refused}

def ends_job(w):
  """In a narrow window two jobs begin with the same words: the chosen one shows all of its own. An end asks once more, and the foot then says the keys of that question."""
  w.resize(66, 30); w.until("to main"); w.type("go\r"); w.until("2 are planned"); w.rest()
  whole = lambda which: rf"{which}\s+and\s+flag\s+each\s+one\s+with\s+no\s+date\s+weekdays"
  w.type("/schedule\r"); w.until(r"Schedule  2\b"); w.until(whole("hotels")); assert not re.search(whole("crates"), w.text()), w.brief()
  w.until(r"(?m)  in \d.*[ms]$"); w.resize(60, 30); w.until(r"(?m)^ +weekdays at 09:00  not run yet"); w.until(r"(?m)  in \d.*[ms]$"); w.resize(66, 30)
  w.type("\x1b[B"); w.until(whole("crates")); assert not re.search(whole("hotels"), w.text()), w.brief()
  w.type("x"); w.until("never runs again"); w.until("enter select"); w.rest(0.5); assert "enter select" in w.text() and "enter run now" not in w.text(), w.brief()
  w.type("\x1b"); w.until("enter run now"); w.type("x"); w.until("never runs again"); w.type("yes\r"); w.until(r"Schedule  1\b"); w.until(whole("hotels"))

WINDOWS = {"ends_job": ("""for which in "hotels", "crates": await schedule(f"Check the sum of all the receipts in the {which} and flag each one with no date", every="weekdays", at="09:00")
say("2 are planned")""", ends_job)}
WINDOW_PLANTS = {"ends_job": ('if does == "off" and not await sure(', 'if does == "off" and 0 and not await sure(')}

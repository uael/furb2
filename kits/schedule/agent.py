"""schedule: `await schedule("Read news", every="weekdays", at="09:00")` wakes you then."""

# What follows is in no text that you read at your start. await read("furb://kits/schedule/agent.py", span()) shows it.
COMMANDS = {"schedule": "See or plan what begins later. The agent wakes at that time, once or again and again"}
WORDS = {"schedule": {"task": "", "every": ["day", "weekdays", "1h"], "at": "", "after": ["20m", "1h", "3h"], "off": "job", "now": "job", "pause": "job that goes on", "resume": "paused job"}}
import datetime as _datetime, json, math

_own = vars(me).setdefault("schedule", {"of": me.name, "count": 0, "jobs": {}})  # the jobs of this agent. Its copy has another name and none of them
_tasks_ = {}  # each def that runs
_DAYS = "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"
_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}
_FORMS = "every=weekdays at=09:00, every=mon,thu at=9, every=20m, at=17:30, at=2026-12-28T09:00 or after=20m"

async def schedule(task="", every="", at="", after="", off="", now="", pause="", resume="") -> str:
  """Begin work at a time with no word from anybody: schedule("Read the new issues and say what is urgent", every="weekdays", at="09:00"), or every="mon,thu", every="20m", and once by at="17:30", at="2026-12-28 09:00" or after="20m". You are woken with these words then, so wait for nothing. at is the time on the clock of the machine.
  What needs no judgment is a def of yours in place of the words: it runs with no model, and wakes you only with what it returns. schedule() lists the jobs with how each last run ended, and off="job1" ends one, now="job1" runs it at once, pause="job1" holds it until resume="job1". What was missed, as while the machine was off, comes once, as soon as furb runs again."""
  jobs = _mine()
  for id, does in (off, _ends), (now, _at_once), (pause, _holds), (resume, _goes_on):
    if not id: continue
    if id not in jobs: raise Refused(f"{id} is no job. {_list(jobs)}")
    told = does(id, jobs[id])
    start(_watch)
    _shows()
    return told
  if not task: return _list(jobs)
  began, typed, own = loop().time(), getattr(asking.get(), "who", ""), callable(task)
  by = typed or _asked()
  span, days = _every(every)
  if not (every or at or after): raise Refused(f"say when it begins: {_FORMS}")
  if after and (every or at): raise Refused("after=20m comes once and stands alone: leave out every and at")
  if span and at: raise Refused(f"every={every} counts from now, so leave out at, or name days: every=day at={at}")
  if days and not at: raise Refused(f"every={every} needs a time, as at=09:00")
  if span and span < 60 and not own: raise Refused("each run asks a model and is paid: take a minute or more, or give a def, which asks none")
  date, clock = _clock_of(at)
  if date and every: raise Refused("a day of the calendar comes once: leave out every, or the day as in at=09:00")
  job = {"what": task, "by": by, "span": span, "days": days, "date": date, "clock": clock, "last": began, "due": None, "why": "", "said": "",
         "form": f"every {every.removeprefix('every ')}{f' at {at}' * bool(at)}" if every else "once"}
  if after: job["due"], job["text"] = began + _span(after), ""
  else: job["due"], job["text"] = await _next(job)
  _own["count"] += 1
  id = f"job{_own['count']}"
  jobs[id] = job
  start(_watch)
  _shows()
  told = _line(id, job)
  if by and not typed: send("say", "", "", f"I set {told}")  # who types the command reads what it gives, and nobody reads of what an agent sets for its own work
  return told

def _asked():
  """The person whose words this program follows: they wait for an answer, or came since the last reply. "" is work of the agent itself."""
  p = asking.get()
  if not p or p.id != "room": return ""
  for name, _ in reversed(history):
    if name[:1] == "@": return name.split()[0]
    if name.startswith("reply") and name != program.get() and not p.words: break
  return ""

def _ends(id, job):
  del _own["jobs"][id]
  return f"{id} is over."

def _at_once(id, job):
  """A run that somebody asks for. The next one stays as it was, and what comes once has come."""
  if not (job["span"] or job["days"]): _over_now(id, job)
  _run(id, job, "")
  return f"{id} begins now."

def _holds(id, job):
  job["paused"] = True
  return f"{id} is paused: it begins no run until resume={id}."

def _goes_on(id, job):
  """What was due meanwhile is not made up for: who paused it wanted no run. What comes once still comes."""
  job.pop("paused", None)
  if (job["span"] or job["days"]) and (job["due"] or 0) <= loop().time(): job["last"], job["due"] = max(job["last"], job["due"] or 0), None
  return f"{id} goes on."

def _over_now(id, job):
  """A job that came once is over. The last five of these stay in sight with how they ended."""
  del _own["jobs"][id]
  _own["over"] = {**dict([*_own.get("over", {}).items()][-4:]), id: job}

def _mine():
  if _own["of"] != me.name: _own["of"] = me.name; _own["jobs"].clear(); _own.pop("over", None)
  return _own["jobs"]

def _named(what): return f"{what.__name__}()" if callable(what) else what

def _long(seconds):
  """A span in words, in its largest whole unit."""
  size, name = next(((n, name) for n, name in ((86400, "day"), (3600, "hour"), (60, "minute")) if seconds >= n), (1, "second"))
  count = round(seconds / size)
  return f"{count} {name}{'s' * (count != 1)}"

def _line(id, job):
  when = f"its next time is not known yet: {job['why']}" if job["why"] else f"next {job['text']}" if job["text"] else f"next in {_long(max(1, (job['due'] or loop().time()) - loop().time()))}"
  if job.get("paused"): when = "paused"
  return f"{id}, {job['form']}, {when}: {_named(job['what'])}{_ended(job)}"

def _ended(job):
  """How its last run ended, in the words of the list."""
  if not (run := job.get("run")): return ""
  return f"\n  last run {_long(max(1, loop().time() - run['at']))} ago, " + ("not over yet" if run["end"] is None else run["said"] or "it said nothing")

def _list(jobs): return "\n".join(_line(*one) for one in jobs.items()) + f"\noff={[*jobs][0]} ends {'it' if len(jobs) == 1 else 'that one'}." if jobs else f"No job is set. Give what to do and when: {_FORMS}"

def _span(text):
  """The seconds of 20m or 2 hours, or None."""
  found = re.fullmatch(r"(\d*)\s*(s|sec|seconds?|m|min|minutes?|h|hours?|d|days?)", text.strip().lower())
  if not found or not (count := int(found[1] or 1)): raise Refused(f"{text!r} is no span: take one as 20m, 2h or 3d")
  return count * _UNITS[found[2][0]]

def _every(text):
  """The seconds between two runs, or the days of the week."""
  text = text.strip().lower().removeprefix("every ")
  if not text: return 0, None
  if text in ("day", "daily"): return 0, [*range(7)]
  if text in ("weekday", "weekdays"): return 0, [*range(5)]
  words = [word.rstrip("s") for word in re.split(r"[\s,]+", text)]
  days = [n for n, day in enumerate(_DAYS) if any(len(word) > 2 and day.startswith(word) for word in words)]
  if len(days) == len(words): return 0, days
  try: return _span(text), None
  except Refused: raise Refused(f"every takes day, weekdays, days as mon,thu or a span as 20m, 2h or 3d, and not {text!r}")

def _clock_of(text):
  """The date, if one is named, and the hour, minute and second."""
  if not text: return None, None
  found = re.fullmatch(r"(?:(\d{4})-(\d\d)-(\d\d)[T ])?(\d\d?)(?::(\d\d))?(?::(\d\d))?", text.strip())
  try:
    y, m, d, *clock = [int(one or 0) for one in found.groups()]
    _datetime.time(*clock)
    return [y, m, d] if y and _datetime.date(y, m, d) else None, clock
  except (ValueError, AttributeError): raise Refused(f"at takes a time as 09:00, or a day with it as 2026-12-28T09:00, and not {text!r}")

async def _next(job):
  """When it runs next, and how people say that. A span counts from the run that was due, so it never drifts. Only the machine knows its zone and its summer time."""
  now = loop().time()
  if job["span"]: return job["last"] + job["span"] * (math.floor((now - job["last"]) / job["span"]) + 1), ""
  got = await bash(f"python3 -B {settings['folder']}/when.py", json.dumps({"after": now, "date": job["date"], "clock": job["clock"], "days": job["days"]}), timeout=60)
  try: due, text = json.loads(got)
  except ValueError: raise Refused(f"python3 gives no time: {got[:200]}")
  return due, text

def _timers():
  """Each task that waits as the timer of this agent. That of an older text of this kit is among them: it goes on beside the new one, with globals of its own, so no name here leads to it."""
  def inner(at):
    while at: yield getattr(at, "cr_code", None); at = getattr(at, "cr_await", None)
  return {t for t in asyncio.all_tasks() if any(code and (code.co_filename, code.co_name) == (_watch.__code__.co_filename, "_watch") for code in inner(t.get_coro()))}

@on("created", "kit", "undone")
async def _watch(*_):
  """One timer, for the job that comes first. A job with no time is one whose run began: what ended before it got the next one, such as a stop, leaves it to this."""
  if old := _timers() - {asyncio.current_task()}:
    for one in old: one.cancel()
    await asyncio.sleep(0)
  jobs = _mine()
  for id, job in jobs.items():  # a def goes with the kit that ran it
    if callable(job["what"]) and (run := job.get("run")) and run["end"] is None and (not (task := _tasks_.get(id)) or task.done()): run.update(end=loop().time(), said="stopped", bad=True)
  if not jobs: _shows()
  while jobs:
    for id, job in [*jobs.items()]:
      if job["due"] is None and not job.get("paused"): await _times(id, job)
    _shows()
    now, runs = loop().time(), [job["due"] for job in jobs.values() if not job.get("paused") and job["due"]]
    if not runs: return
    if min(runs) > now: await asyncio.sleep(min(runs) - now)
    for id, job in [*jobs.items()]:
      if job["due"] and job["due"] <= loop().time() and not job.get("paused"): _begins(id, job)

async def _times(id, job):
  try:
    (job["due"], job["text"]), job["why"] = await _next(job), ""
    job.pop("blind", None)
  except Refused as x:
    if not job["why"]: _wakes(id, job, f"{id} does not run now, since its next time is not known. It is asked again every 10 minutes. {x}", f"{id} does not run now, since its next time is not known. It is asked again every 10 minutes{_aim(job)}")
    job["due"], job["why"] = loop().time() + 600, str(x)
    _fails(id, job, "blind", x)

def _begins(id, job):
  now, due = loop().time(), job["due"]
  if job["why"]: job["due"] = None; return  # that was the time to ask again
  if job["span"] or job["days"]: job["last"], job["due"] = due, None
  else: _over_now(id, job)
  _run(id, job, f", {_long(now - due)} late" * (now - due > 90))

def _quick(job): return callable(job["what"]) and 0 < job["span"] < 60  # it is told once it ended, and not that it runs

def _run(id, job, late):
  if not _quick(job) and (not (old := _tasks_.get(id)) or old.done()): job["run"] = {"at": loop().time(), "end": None, "said": "", "bad": False}
  if callable(job["what"]): start(_runs, id, job, late)
  else: _wakes(id, job, f"{id}, {job['form']}{late}{f', by {job['by']}' * bool(job['by'])}: {job['what']}", f"{id} begins{late}{_aim(job)}")

async def _runs(id, job, late):
  """A def of the agent. One that still runs is not begun again, and the same fault is told once."""
  if (old := _tasks_.get(id)) and not old.done(): return
  _tasks_[id], raised, began = asyncio.current_task(), "", loop().time()
  try:
    got = job["what"]()
    if inspect.isawaitable(got): got = await got
  except Exception as x: got = raised = f"it raised {type(x).__name__}: {x}"
  was, job["said"] = job["said"], raised
  job["run"] = dict(at=began, end=loop().time(), said=_first(got) if got else "found nothing", bad=bool(raised))
  _shows()
  if got and (not raised or raised != was): _wakes(id, job, f"{id}, {job['form']}{late}: {_named(job['what'])} gave: {shorten(str(got), 9000)}", f"{id} {'failed' if raised else 'found something'}, and {me.name} looks at it{_aim(job)}", True)
  if raised: _fails(id, job, "fails", raised)
  else: job.pop("fails", None)

def _fails(id, job, key, why):
  """A job of the agent itself that failed three times in a row, over half an hour, is repaired by nobody: people read that once, and the agent is woken for it."""
  now = loop().time()
  one = job.setdefault(key, {"since": now, "times": 0, "told": False})
  one["times"] += 1
  if job["by"] or one["told"] or one["times"] < 3 or now - one["since"] < 1800: return
  one["told"] = True
  said = f"{id} of {me.name} failed {one['times']} times in {_long(now - one['since'])}, and nobody repaired it"
  _wakes(id, job, f"{said}. Repair it, or end it by off={id}. People read this too. {why}", "")
  send("say", "", "", said + _aim(job))

def _wakes(id, job, text, people, found=False):
  """Wake the agent in the room. Of a job that a person asked for people read one plain row, and never what a run gave: that is for the agent. A run that it did not read yet says the same, so it stands there once, but what a def found is known to nobody else: each finding stands there, in one text that has a bound."""
  p = asks["room"]
  p.unread, p.idle, p.why = True, 0, ""
  was = next((t for t in inbox if t[0] == "schedule" and re.match(rf"{id}\b", t[1])), None)
  if was and (not found or f"\n{text}\n" in f"\n{was[1]}\n"): return
  if was: inbox.remove(was); return to_inbox("schedule", f"{was[1]}\n{text}")
  to_inbox("schedule", text)
  if job["by"]: send("say", "", "", people)

def _aim(job):
  """What a job is for, as one whole sentence behind a colon: the first of its words, or the first that its def says of itself, else its name. One that is too long for a row is left out, since half of a sentence says nothing."""
  what = job["what"]
  said = " ".join(((inspect.getdoc(what) or what.__name__.replace("_", " ")) if callable(what) else what).replace("`", "").split("\n\n")[0].split())
  row = re.match(r".*?(?:[.!?](?=\s|$)|$)", said)[0]
  return f": {row}" if row and len(row) <= 240 else "."

def _first(said): return next((row if len(row) <= 200 else row[:199] + "…" for line in str(said).split("\n") if (row := line.strip())), "")

def _under_way(): return [job for job in [*_own["jobs"].values(), *_own.get("over", {}).values()] if (run := job.get("run")) and run["end"] is None and not callable(job["what"])]

@on("say")
def _says(to="", about="", text=""):
  """What the agent says to all while a run goes on is what came of it, the last of it once it rests."""
  if not to or to[:1] == "@":
    for job in _under_way(): job["run"]["said"] = _first(text)

@on("stop")
def _stopped(id="", *_):
  for job in _under_way():
    if id == "room" or id.startswith("reply"): job["run"].update(end=loop().time(), said="stopped", bad=True)
  _shows()

@on("done", "stop")
async def _rested(*_):
  """A run with words is over once the room rests. A program ends with no event, so it is looked at again while one runs."""
  if _own["of"] != me.name or not _under_way(): return
  if (old := _tasks_.get("rest")) and not old.done(): return
  _tasks_["rest"] = asyncio.current_task()
  await asyncio.sleep(0)
  while (room := asks["room"]).live(running) and not room.live(calls): await asyncio.sleep(1)
  if room.state != "rests" or not (those := _under_way()): return
  for job in those: job["run"]["end"] = loop().time()
  _shows()

def _shows():
  """The jobs as one open call that each window reads, with each time as seconds before or after this call. It is no question and belongs to no ask, so none waits for it. A def that looks each second makes a new one only when what it finds is another thing."""
  old, now = getattr(me, "jobs", None), loop().time()
  if old not in calls.values(): old = None
  jobs, over = _mine(), _own.get("over", {})
  told = lambda job: [_named(job["what"]), job["form"], bool(job.get("paused")), job["why"], (run := job.get("run") or {}).get("said", ""), run.get("bad", False), bool(run) and run["end"] is None]
  key = [{id: told(job) + [job["by"], job["text"]] for id, job in those.items()} for those in (jobs, over)]
  key[0] = {id: one + ([] if _quick(job) else [job["due"], (job.get("run") or {}).get("at")]) for (id, one), job in zip(key[0].items(), jobs.values())}
  if old and old.of == key: return
  if not jobs and not over:
    if old: old.cancel()
    return
  one = lambda job: {"what": _named(job["what"]), "form": job["form"], "by": job["by"], "text": job["text"], "why": job["why"], "in": job["due"] and round(job["due"] - now), "paused": bool(job.get("paused")),
    "run": (run := job.get("run")) and [round(now - run["at"]), None if run["end"] is None else round(run["end"] - run["at"]), run["said"], run["bad"]]}
  if old: old.cancel()
  a = me.jobs = call("ask", "@people", "None", f"{me.name} begins work by itself: {', '.join(jobs) or 'no more'}", [{"state": "jobs", "goes": True, "jobs": {id: one(job) for id, job in jobs.items()}, "over": {id: one(job) for id, job in over.items()}}])
  a.by, a.of = None, key

@on("back")
async def _came(*_):
  """The agent went back to before a run, and that run is no reason to begin it again."""
  now = loop().time()
  for id, job in [*_mine().items()]:
    if job["due"] is None or job["due"] > now: continue
    if job["span"] or job["days"]: job["last"], job["due"] = job["due"], None
    else: _over_now(id, job); to_inbox("schedule", f"{id} ran already before you went back, so it is over: {_named(job['what'])}")
  await _watch()

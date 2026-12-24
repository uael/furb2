"""schedule: `await schedule("Read news", every="weekdays", at="09:00")` wakes you then."""

# What follows is in no text that you read at your start. await read("furb://kits/schedule/agent.py", span()) shows it.
COMMANDS = {"schedule": "See or plan what begins later"}
WORDS = {"schedule": {"what": "", "every": ["day", "weekdays", "1h"], "at": "", "after": ["20m", "1h", "3h"], "off": ""}}
import datetime as _datetime, json, math

_own = vars(me).setdefault("schedule", {"of": me.name, "count": 0, "jobs": {}})  # the jobs of this agent. Its copy has another name and none of them
_tasks_ = {}  # the timer, and each def that runs
_DAYS = "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"
_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}
_FORMS = "every=weekdays at=09:00, every=mon,thu at=9, every=20m, at=17:30, at=2026-12-28T09:00 or after=20m"

async def schedule(what="", every="", at="", after="", off="") -> str:
  """Begin work at a time with no word from anybody: schedule("Read the new issues and say what is urgent", every="weekdays", at="09:00"), or every="mon,thu", every="20m", and once by at="17:30", at="2026-12-28 09:00" or after="20m". You are woken with these words then, so wait for nothing. at is the time on the clock of the machine.
  What needs no judgment is a def of yours in place of the words: it runs with no model, and wakes you only with what it returns. schedule() lists the jobs, and off="job1" ends one. What was missed, as while the machine was off, comes once, as soon as furb runs again."""
  jobs = _mine()
  if off:
    if off not in jobs: raise Refused(f"{off} is no job. {_list(jobs)}")
    del jobs[off]
    start(_watch)
    return f"{off} is over."
  if not what: return _list(jobs)
  now, by, own = loop().time(), getattr(asking.get(), "who", ""), callable(what)
  span, days = _every(every)
  if not (every or at or after): raise Refused(f"say when it begins: {_FORMS}")
  if after and (every or at): raise Refused("after=20m comes once and stands alone: leave out every and at")
  if span and at: raise Refused(f"every={every} counts from now, so leave out at, or name days: every=day at={at}")
  if days and not at: raise Refused(f"every={every} needs a time, as at=09:00")
  if span and span < 60 and not own: raise Refused("each run asks a model and is paid: take a minute or more, or give a def, which asks none")
  date, clock = _clock_of(at)
  if date and every: raise Refused("a day of the calendar comes once: leave out every, or the day as in at=09:00")
  job = {"what": what, "by": by, "span": span, "days": days, "date": date, "clock": clock, "last": now, "due": None, "why": "", "said": "",
         "form": f"every {every.removeprefix('every ')}{f' at {at}' * bool(at)}" if every else "once"}
  if after: job["due"], job["text"] = now + _span(after), ""
  else: job["due"], job["text"] = await _next(job)
  _own["count"] += 1
  id = f"job{_own['count']}"
  jobs[id] = job
  start(_watch)
  told = _line(id, job)
  if by[:1] != "@": send("say", "", "", f"I set {told}")  # who types the command reads what it gives, and of any other job people hear here
  return told

def _mine():
  if _own["of"] != me.name: _own["of"] = me.name; _own["jobs"].clear()
  return _own["jobs"]

def _named(what): return f"{what.__name__}()" if callable(what) else what

def _long(seconds):
  """A span in words, in its largest whole unit."""
  size, name = next(((n, name) for n, name in ((86400, "day"), (3600, "hour"), (60, "minute")) if seconds >= n), (1, "second"))
  count = round(seconds / size)
  return f"{count} {name}{'s' * (count != 1)}"

def _line(id, job):
  when = f"its next time is not known yet: {job['why']}" if job["why"] else f"next {job['text']}" if job["text"] else f"next in {_long(max(1, (job['due'] or loop().time()) - loop().time()))}"
  return f"{id}, {job['form']}, {when}: {_named(job['what'])}"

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

@on("created", "kit", "undone")
async def _watch(*_):
  """One timer, for the job that comes first. A job with no time is one whose run began: what ended before it got the next one, such as a stop, leaves it to this."""
  old, _tasks_["timer"] = _tasks_.get("timer"), asyncio.current_task()
  if old: old.cancel(); await asyncio.sleep(0)
  jobs = _mine()
  while jobs:
    for id, job in [*jobs.items()]:
      if job["due"] is None: await _times(id, job)
    now = loop().time()
    if (due := min((job["due"] for job in jobs.values()), default=now)) > now: await asyncio.sleep(due - now)
    for id, job in [*jobs.items()]:
      if job["due"] and job["due"] <= loop().time(): _begins(id, job)

async def _times(id, job):
  try: (job["due"], job["text"]), job["why"] = await _next(job), ""
  except Refused as x:
    if not job["why"]: _wakes(id, f"{id} does not run now, since its next time is not known. It is asked again every 10 minutes. {x}")
    job["due"], job["why"] = loop().time() + 600, str(x)

def _begins(id, job):
  now, due = loop().time(), job["due"]
  if job["why"]: job["due"] = None; return  # that was the time to ask again
  if job["span"] or job["days"]: job["last"], job["due"] = due, None
  else: del _own["jobs"][id]
  late = f", {_long(now - due)} late" * (now - due > 90)
  if callable(job["what"]): start(_runs, id, job, late)
  else: _wakes(id, f"{id}, {job['form']}{late}{f', by {job['by']}' * bool(job['by'])}: {job['what']}", f"{id} begins{late}: {job['what']}")

async def _runs(id, job, late):
  """A def of the agent. One that still runs is not begun again, and the same fault is told once."""
  if (old := _tasks_.get(id)) and not old.done(): return
  _tasks_[id], raised = asyncio.current_task(), ""
  try:
    got = job["what"]()
    if inspect.isawaitable(got): got = await got
  except Exception as x: got = raised = f"it raised {type(x).__name__}: {x}"
  was, job["said"] = job["said"], raised
  if got and (not raised or raised != was): _wakes(id, f"{id}, {job['form']}{late}: {_named(job['what'])} gave: {shorten(str(got), 9000)}", f"{id} found something: {got}")

def _wakes(id, text, people=""):
  """Wake the agent in the room. A run that it did not read yet says the same, so it stands there once."""
  p = asks["room"]
  p.unread, p.idle, p.why = True, 0, ""
  if any(who == "schedule" and re.match(rf"{id}\b", was) for who, was in inbox): return
  to_inbox("schedule", text)
  send("say", "", "", shorten(people or text, 300))

@on("back")
async def _came(*_):
  """The agent went back to before a run, and that run is no reason to begin it again."""
  now = loop().time()
  for id, job in [*_mine().items()]:
    if job["due"] is None or job["due"] > now: continue
    if job["span"] or job["days"]: job["last"], job["due"] = job["due"], None
    else: del _own["jobs"][id]; to_inbox("schedule", f"{id} ran already before you went back, so it is over: {_named(job['what'])}")
  await _watch()

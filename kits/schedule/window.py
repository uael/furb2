"""schedule in the window: what begins by itself, how its last run ended, and what a person does about it."""
own = state("schedule", on="", first=0)


def those():
  """Each job of each agent, what comes next first, then what came once and is over. An agent tells them by one open call, with times as seconds from it."""
  rows = []
  for a in asked_here():
    if (how := posture(a.words) or {}).get("state") != "jobs": continue
    for over, jobs in (False, how["jobs"]), (True, how["over"]):
      for id, job in jobs.items():
        run = job["run"]
        rows.append(types.SimpleNamespace(agent=a.agent, id=id, over=over and not (run and run[1] is None), once=over, job=job, what=short(job["what"], 400), due=None if over or job["in"] is None else a.at + job["in"], began=a.at - run[0] if run else None, lasted=run and run[1], said=run[2] if run else "", bad=bool(run and run[3])))
  return sorted(rows, key=lambda r: (r.over, r.job["paused"], r.due or 0) if not r.over else (True, False, -(r.began or 0)))

def name(r): return f"{r.agent} {r.id}"
def at(rows): return next((n for n, r in enumerate(rows) if name(r) == own.on), 0)
def runs(r): return r.began is not None and r.lasted is None
def quick(r): return bool(re.fullmatch(r"every \d*\s*s.*", r.job["form"]))  # it looks so often that no time of it is worth a word

def when(r):
  """The plan in words that he would say, then the time that is left."""
  form = re.sub("^every (?=weekdays|(mon|tue|wed|thu|fri|sat|sun))", "", r.job["form"]).replace(",", ", ")
  form = re.sub(r"^every (\d+)m$", lambda m: f"every {h}h" if (h := int(m[1]) // 60) and int(m[1]) % 60 == 0 else m[0], form)
  if r.once: left = ""
  elif r.job["paused"]: left = "paused"
  elif r.job["why"]: left = "next time unknown"
  elif quick(r): left = ""
  else: left = "" if not r.due else f"in {(r.due - me.now) / 86400:.0f} days" if r.due - me.now > 172800 else f"in {seconds(max(1, int(r.due - me.now)))}"
  return form, left

def bare(said): return said.replace("**", "")  # one row shows no weight

def ended(r):
  """What came of the last run, as text and style, and when that was."""
  if r.job["why"] and not r.over: return (short(r.job["why"], 300), "warn"), ""
  if r.began is None: return ("not run yet", "faint"), ""
  ago = f"{seconds(max(1, int(me.now - r.began)))}"
  if runs(r): return (bare(r.said) or "running", "dim"), ago
  return (bare(r.said) or "it said nothing", "bad" if r.bad else "dim"), "" if quick(r) else f"{ago} ago"

def acts(r):
  """What he can do with a job, each as its key, its word and the command."""
  if r.once: return []
  held = r.job["paused"]
  return [("enter", "run now", "now"), ("p", "resume" if held else "pause", "resume" if held else "pause"), ("x", "end", "off")]

def one(r, on):
  form, left = when(r)
  (said, style), ago = ended(r)
  sign = (spin() + " ", "accent turns") if runs(r) else ("‖ ", "dim") if r.job["paused"] else ("✗ ", "bad") if r.bad else "  "
  who = [(f"  {r.agent}", "dim")] * (len({x.agent for x in those()}) > 1 and me.width > 80)
  name_, whole = f"job {name(r)}", {"most": 3} if on else {"cut": True}  # two that begin with the same words are told apart by the keys alone
  far = 4 + len(form + left) > (me.width - 4) // 2  # what stands at the right is cut at half of the row, and that is the time that is left
  return column(
    text((r.what, "" if r.over else "bold"), lead=sign, right=[*who, (f"  {form}" * (not far), "dim"), (f"  {left}" if left else "", "warn" if r.job["why"] else ""), "  "], **whole),
    text((f"{form}  " * far, "dim"), (said, style), lead="  ", right=[("  " + ago if ago and (not on or me.width > 80) else "", "faint"), *[piece for _, word, does in on * acts(r) for piece in ("  ", (f" {word} ", "pick", f"dojob {does} {name(r)}"))], "  "], **{"most": 6} if on else {"cut": True}),
    fill="mark" if on else "", on=name_)

@wrap("room")
def planned(room):
  if panel not in dialogs: return room
  rows = those()
  if not rows: return middle(column(text(("Nothing is planned", "bold")), "", text(("Say what you want and when, such as: read the new issues each weekday at nine.", "dim"), measure=READS)))
  here = at(rows)
  tall = lambda said, wide, most: min(most, -(-len(said) // max(20, wide)) or 1)
  high = max(1, (me.height - 8 - tall(rows[here].what, me.width - 30, 3) - tall(ended(rows[here])[0][0], me.width - 12, 6)) // 3)  # the chosen one is told whole
  if not all(r.over for r in rows): again(1 - me.now % 1)
  own.first = max(0, min(max(own.first, here - high + 1), here, len(rows) - high))
  plans = sum(not r.over for r in rows)
  head = text(("Schedule  ", "bold"), (str(plans), "dim"), lead="  ", right=(f"{here + 1} of {len(rows)}  ", "faint"), cut=True)
  shown, last = [], own.first and rows[own.first - 1].over
  for n, r in enumerate(rows[own.first:own.first + high], own.first):
    shown += ["", *[text(("Over", "dim"), lead="  ")] * (r.over and not last), one(r, n == here)]
    last = r.over
  return column(paged(column(head, *shown)), middle(""))

@wrap("input")
def waits(box):
  if panel not in dialogs: return box
  said = state("draft").text
  return text(("your message waits  ", "faint"), (short(said), "dim"), lead="  ", cut=True) if said else None

@wrap("foot")
def keys(foot):
  if dialogs[-1:] != [panel] or me.tip: return foot  # what is asked over the list has keys of its own
  rows = those()
  does = [(key_, word, key_ if key_ == "enter" else f"type {key_}") for key_, word, _ in (acts(rows[at(rows)]) if rows else [])]
  return hints(*[("↑ ↓", "move", "")] * (len(rows) > 1), *does, last=[("esc", "close", "esc")])

def panel(key, *x):
  rows = those()
  if key == "type": key = x[0][:1]
  step = {"up": -1, "wheelup": -1, "pageup": -5, "down": 1, "wheeldown": 1, "pagedown": 5}.get(key)
  if step and rows: own.on = name(rows[max(0, min(at(rows) + step, len(rows) - 1))])
  if key in ("esc", "ctrl+c"): dialogs.remove(panel)
  elif rows and (does := next((does for key_, _, does in acts(rows[at(rows)]) if key_ == key), None)): return act(does, rows[at(rows)])

async def act(does, r):
  """His word goes to the agent whose job it is. An end takes the job away for good, so that one is asked."""
  if does == "off" and not await sure(f"End “{short(r.what, 60)}”? It never runs again."): return
  send(command=f"/schedule {does}={r.id}", to=r.agent)

@click("dojob")
def _(which):
  does, _, of = which.partition(" ")
  if r := next((r for r in those() if name(r) == of), None): return act(does, r)
@click("job")
def _(which): own.on = which
@wheel("job")
def _(rows): panel("wheelup" if rows < 0 else "wheeldown")
@menu("job")
def _(which):
  r = next((r for r in those() if name(r) == which), None)
  return [[word, lambda does=does: call("schedule", lambda: act(does, r))] for _, word, does in acts(r)] if r else []
@tip("job")
def _(which):
  r = next((r for r in those() if name(r) == which), None)
  return [(short(r.what, 200), ""), (f"   {r.job['text']}" if r.job["text"] else "", "dim"), (f"   by {r.job['by'].lstrip('@') or r.agent}", "faint")] if r else ""

@on("told")
def says(line, said):
  if panel in dialogs and str(line).startswith("/schedule"): notice(said, "", 6)

@command
def schedule(*what, every="", at="", after="", off="", now="", pause="", resume=""):
  """See what begins by itself, or plan it"""
  given = {"every": every, "at": at, "after": after, "off": off, "now": now, "pause": pause, "resume": resume}
  if line := " ".join([*(f"{k}={v}" for k, v in given.items() if v), *what]): return send(command=f"/schedule {line}", to=view.agent)
  if panel not in dialogs: own.on, own.first = "", 0; dialogs.append(panel)
known_as("schedule", "jobs", "cron", "loop", "routines")

def kind(fits): return lambda _: [[r.id, r.what[:100]] for r in those() if r.agent == view.agent and not r.once and fits(r)]
complete("job")(kind(lambda r: True))
complete("job that goes on")(kind(lambda r: not r.job["paused"]))
complete("paused job")(kind(lambda r: r.job["paused"]))

"""patience: asks you about a long wait."""

# What follows is in no text that you read at your start. await read("furb://kits/patience/agent.py", span()) shows it.
import json

def _idle():
  """What you owe and nothing runs for."""
  return [p.id for p in asks.values() if p.id != "room" and not any(x.ask is p for x in (calls | running).values())]

def _next():
  """The time at which a wait is asked about, sooner while you owe what nothing runs for, and the command that is shown then. A wait on a person or on another agent is theirs, and one that nothing can end is not armed, since furb ends it. A timer counts only when a program of yours sleeps by it: that of a kit had agents asked every 15 minutes about a wait on another one.
  Or the time at which a model that gave way is open again, while no reply runs whose end would bring it back."""
  p, found = asks.get("room"), [] if any(a.id.startswith("reply") for a in calls.values()) else [(one[1] + 1, "opens") for one in vars(me).get("gave_way", []) if one[1]]
  found += [(a.since + 60 * settings["look"], a) for a in calls.values() if settings["look"] > 0 and a.id.startswith("reply") and a.by and not hasattr(a, "seen")]
  if not p or p.state not in ("works", "waits"): return min(found, key=lambda one: one[0], default=None)
  on = [a for a in calls.values() if a.by is p]
  if not any(a.before_reply for a in on) and (any(a.what[0] != "ask" for a in on) or any(one[2].get_context().get(program) in running and not one[2].cancelled() for one in loop().timers)):
    found.append((getattr(p, "asked", loop().time()) + 60 * settings["minutes"] * 2 ** min(max(p.idle - 1, 0), 3) / (5 if _idle() else 1), None))
  for a in calls.values():  # its timeout says how long it may take, and not that nothing else can be done: one run lost its task by two waits of 11 minutes that had one. What a kit runs tells of itself
    if settings["look"] > 0 and a.what[0] == "bash" and a.kit not in kits and not hasattr(a, "seen") and _awaited(a): found.append((a.since + 60 * settings["look"], a))
  return min(found, key=lambda one: one[0], default=None)

def _runs(a): return str(getattr(a, "command", a.what[1][0]))[:100]  # a kit that runs it in a way of its own says which command it is

def _awaited(a): return a.id in calls and a.by and not a.by.who and a.by.state == "works" and getattr(a.by, "asked", 0) <= a.since

@on("created", "kit", "call", "done", "stop")
async def _watch(*_):
  """One timer. Each reply that brings nothing new doubles the time to the next question."""
  for a in calls.values():
    if a.id.startswith("reply") and a.by: a.by.asked = a.since
  old, me.watch = getattr(me, "watch", None), asyncio.current_task()  # before it waits, so of two that begin at once one stays
  if old: old.cancel(); await asyncio.sleep(0)
  while due := _next():
    if due[0] > loop().time(): await asyncio.sleep(due[0] - loop().time()); continue
    if due[1] == "opens": return _back()
    if a := due[1]:
      a.seen = start(_tells_limit if a.id.startswith("reply") else _shows_long, a)
      continue
    p, now, idle = asks["room"], loop().time(), _idle()
    runs = [f"{x.id} ({(now - x.since) / 60:.0f} min{': ' + _runs(x) if hasattr(x, 'what') and x.what[1] else ''})" for x in (calls | running).values() if x.by is p]
    to_inbox("patience", f"You have waited {(now - p.asked) / 60:.0f} minutes on {', '.join(runs)}. " + (f"Nothing runs for {', '.join(idle)}: go on with it now, ask() the agent that must act first, or write pass to wait on." if idle else "Is that right? Do now what needs none of it, stop what will not come, or write pass to wait on."))
    p.unread, p.now, p.asked = True, True, now
    return

_USED = r'''export LC_ALL=C; ps -wwaxo pid=,ppid=,time=,command= | awk -v id=%s -v load="$(uptime | sed 's/.*averages*: *//; s/[, ].*//')" -v cores="$(getconf _NPROCESSORS_ONLN)" '
  { n = split($3, t, /[-:]/); s = 0; for (i = 1; i <= n; i++) s = s * (i == 2 && $3 ~ /-/ ? 24 : 60) + t[i]; up[$1] = $2; took[$1] = s; if ($0 ~ "/jobs/" id "$") top = $1 }
  END { if (top) { for (p in up) { for (q = p; q in up && q != top; q = up[q]); if (q == top && p != top) all += took[p] } printf "%%d %%s %%s", all, load, cores } }' '''  # the time of all that its supervisor started and that still runs

async def _tells_limit(a):
  """Six agents waited for a limit that ended four days later, and who waited for them saw them at work. Its provider marks such a wait by `down`, and each agent that asked this one hears it once for this reply."""
  said = (await bash(f'tail -n 1 "$TMPDIR/../jobs/{a.id}/out"', ok=None)).strip()
  one = json.loads(said) if said[:1] == "{" and said[-1:] == "}" else {}
  if a.id not in calls or not one.get("down") or not one.get("waits", "").startswith("limit"): return
  for who in sorted({p.asker for p in asks.values() if p.asker and "@" not in p.asker and p.asker != me.name}): send("say", who, "", f"{me.name} cannot go on with what you asked of it: {one['waits']}. Another model for it alone: talk({me.name!r}, command=\"/model NAME\")")

async def _shows_long(a):
  """A test of four minutes held the work where others read and wrote on meanwhile: its agent gets one turn with what it wrote so far."""
  wrote = (await a.so_far()).strip()
  used = None if wrote else re.fullmatch(r"(\d+) ([\d.]+) (\d+)", (await bash(_USED % a.id, ok=None)).strip())  # one that waits and one that gets no turn are both silent
  if not _awaited(a): return
  held = re.search(r"\|\s*(tail|sort|wc)\b[^|;&]*$", str(getattr(a, "command", a.what[1][0])))  # a run lost 900 s so, with a turn every four minutes that had nothing to show
  to_inbox("patience", f"{a.id} runs for {round((loop().time() - a.since) / 60)} min and goes on: {_runs(a)}\n" + (f"Its last lines:\n{wrote[-600:]}" if wrote else "It wrote nothing yet." + (f" What runs of it used {used[1]} s of the processor, and the load of the machine is {float(used[2]):.0f} on {used[3]} cores." if used else "")) + (f" What it writes shows only at its end, since `| {held[1]}` holds it back: to follow it, stop it and run it without that, with show=span(-80)." if held else "") + "\nDo now what needs none of it, stop it when it will not end, or write pass to wait on.")
  a.by.unread = a.by.now = True

def _back(ended=False):
  """The most wanted model that is open again answers from now on."""
  gone = vars(me).setdefault("gave_way", [])  # [model, when it opens, who went on], the most wanted first
  if gone and me.model != gone[-1][2]: gone.clear()  # somebody took another model since
  if open_ := [n for n, one in enumerate(gone) if (loop().time() > one[1] if one[1] else ended)]:
    model, gone[open_[0]:] = gone[open_[0]][0], []
    return _take(model)

@on("done")
def _gives_way(id, value=None, error=None):
  """A provider at its limit ends with `limit: why [when it opens, the model that goes on]`. That one may meet a limit too, so each that gave way is kept, and the first that is open again comes back.
  A reply that a safety check stopped ends with `refused: why [0 model]`: that model gives this one reply, and then the one before goes on, since the same words would be stopped again."""
  if _back(id.startswith("reply") and not error): return
  gone, full = me.gave_way, re.search(r"^(limit|refused): (.*) \[(\d+) (\S+)\]\s*$", error or "", re.S)
  if not full or full[4] in (me.model, *(one[0] for one in gone)): return  # two that name each other would ask in turn for ever
  gone.append([me.model, float(full[3]), full[4]])
  to_inbox("patience", f"{me.model} is at its limit: {full[2]}. {full[4]} goes on in its place until then." if full[1] == "limit" else f"A reply of {me.model} was {full[2]}. {full[4]} gives this one in its place.")
  for p in asks.values():
    if p.why.startswith("refused"): p.why = ""  # no person has to say what now
  _take(full[4])

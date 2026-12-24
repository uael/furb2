"""kinds: what a word of a command can be. A kit names the kind of each word in WORDS, so each command completes with no code of its own, and a window.py brings a kind by @complete("job"). What he most likely means stands first."""

def argued(before):
  """What completes the word of a command that he writes, with its letters so far and the place of them, or None where he writes what he likes."""
  m = re.match(r"/((?:\w+:)?\w+) (.*)$", before)
  if not m or not (one := command_of(m[1])): return None
  takes, (*done, so) = {w["name"]: w for w in one[0]}, m[2].split(" ")
  key, sets, _ = so.partition("=")
  if sets and key in takes: now_, so = takes[key], so[len(key) + 1:]
  else:
    given = {key for d in done if "=" in d and (key := d.partition("=")[0]) in takes}
    plain, n = [w for w in takes.values() if w["name"] not in given], sum(bool(d) and d.partition("=")[0] not in given for d in done)
    now_ = plain[n] if n < len(plain) and all(answers_for(w) for w in plain[:n]) else None
    if so and not (now_ and answers_for(now_)):  # his own words, which can still begin the name of another word
      keys = [w["name"] + "=" for w in plain if answers_for(w) and w["name"].startswith(so)]
      return keys and (lambda _: [[key, "one of these words"] for key in keys], so, len(before) - len(so)) or None
  so = so.removeprefix("@")  # behind /see an image is named by @ too, and the sign stays before what is chosen
  return (f, so, len(before) - len(so)) if now_ and (f := answers_for(now_)) else None

def answers_for(w):
  """What gives the answers of a word: its kind, its few values, or yes and no. None for a word that can be anything."""
  of, usual_ = w.get("of"), w.get("default")
  if isinstance(of, str): return sorts("complete").get(of)
  few = of or (["no", "yes"] if usual_ is True else ["yes", "no"]) * (w.get("type") == "yes or no" or isinstance(usual_, bool))
  return (lambda _: [[str(v), "default" if v == ({True: "yes", False: "no"}.get(usual_, usual_)) else ""] for v in few]) if few else None

def agents_by_work():
  """Each agent that lives with how it stands: those at work first, then those that wait, then those at rest."""
  does = {}
  for a in going(): does.setdefault(a.agent, a)
  rows = []
  for name in living():
    how, a = states(name), does.get(name)
    if how: rows.append((3, name, "paused") if any(one["state"] == "paused" for one, *_ in how) else (4, name, "cannot go on"))
    elif a: rows.append((0, name, "working: " + short("".join(p if isinstance(p, str) else p[0] for p in label(a)), max(60, me.width))))
    elif waits.get(name): rows.append((1, name, "waiting for an answer"))
    else: rows.append((2, name, "idle"))
  return sorted(rows, key=lambda r: (r[0], r[1] != view.agent))

@complete("agent")
def _(_): return [[name, how] for _, name, how in agents_by_work()]
@complete("agent that goes on")
def _(so):
  """Those at work and those that wait. One at rest comes only for its letters, or when nobody works."""
  rows = [r for r in agents_by_work() if r[0] < 3]
  return [[name, how] for n, name, how in rows if n < 2 or so or rows[0][0] == 2]
@complete("paused agent")
def paused_(_): return [[name, how] for n, name, how in agents_by_work() if n == 3]
paused_.none = "No agent is paused"
@complete("agent that stands still")
def still_(_):
  """Those that are paused or cannot go on, and those whose work he stopped a moment ago."""
  rows = [[name, how] for n, name, how in agents_by_work() if n > 2]
  return rows + [[name, "stopped"] for name in dict.fromkeys(one[0] for one in halts.those) if name not in [row_[0] for row_ in rows]]
still_.none = "No agent is paused or stopped"
@complete("what runs")
def _(_):
  """Programs and calls of the agent that he looks at, the newest first."""
  return [[a.name, "".join(p if isinstance(p, str) else p[0] for p in label(a))] for a in reversed(seen_running()) if a.agent == view.agent]
@complete("question")
def _(_):
  """The questions to people of the agent that he looks at, those that are put off last, since only /later on=no wants them."""
  open_ = questions()
  rows = [(a not in open_, a) for a in asked_here() if a.agent == view.agent and not posture(a.words)]
  return [[a.name, "put off: " * off + short(str(a.words[2]).split("\n")[0], 70)] for off, a in sorted(rows, key=lambda r: r[0])]
@complete("person")
def _(_): return [[p["name"][1:], "here" if p["here"] else "not here"] for p in others()]
@complete("file")
def _(so): return [[p, ""] for p in look(paths=so)]
@complete("model")
def every_of(so): return models(so)
every_of.sorts = True
@complete("folder")
def folders_of(so):
  """The folders that the session finds, best first, counted from the one of the agent, outside of it too. With no letters the ways out stand behind them."""
  def fits(name): rest = iter(name.lower()); return all(sign in rest for sign in so.lower())  # what came for the word before stands there until this one is answered
  got = [p for p in look(paths=so, to=view.agent, folders=True) if fits(p) and p != so]
  if not so: got += [p for p in ("../", "~/") if p not in got]
  whole_ = so[-1:] == "/" and got or so + "/" in got  # the first row is where he wrote, so that enter sends him there and not one further
  return [[so, "go to this folder"]] * bool(so and whole_) + [[p, ""] for p in got]
folders_of.sorts = True

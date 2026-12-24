"""discussions in the window: /discussions shows what people and agents say at a line, a file or a call, with the line as it stands now. An answer goes there. In the talk each discussion is one row, at its last comment."""
FILE = ".furb/discussions/discussions.jsonl"  # as in agent.py
SETTLES = "/discussions done=yes "
own = state("discussions", on="", first=0, up=0, open=[], at=None)  # at is the place at which he begins to speak, with the text of its line
cache = types.SimpleNamespace(text=None, held={}, words={}, ends={}, last={}, key=None, rows=[], page=None, said=[])  # only for speed, so a reload may lose it

def split(at):
  found = re.fullmatch(r"(.+?):(\d+)(?:[:-]\d+)?", at)
  return (found[1], int(found[2])) if found else (at, 0)

def more(at):
  """How many lines a place has beside its first."""
  found = re.fullmatch(r".+?:(\d+)-(\d+)", at)
  return max(0, int(found[2]) - int(found[1])) if found else 0

def held():
  """The rows of each open discussion, as agent.py wrote them. Of the settled ones stays which words were said in them, since the talk still shows these."""
  text = {path.removeprefix("./"): said for path, said in look(files=[FILE])}.get(FILE, "")
  if text != cache.text:
    cache.text, cache.held, cache.words, cache.ends, cache.last = text, {}, {}, {}, {}
    for line in text.split("\n"):
      try: one = json.loads(line)
      except ValueError: continue
      of = one["of"]
      if one.get("done"): cache.held.pop(of, None); cache.ends[of] = cache.ends.get(of, 0) + 1; continue
      cache.held.setdefault(of, []).append(one)
      turn = of, cache.ends.get(of, 0)  # a later comment at a place that was settled begins anew under the same name
      cache.last[turn] = one["at"]
      cache.words.setdefault((one["who"], one["said"]), []).append((one["time"], None if one.get("call") else turn, one["at"]))
  return cache.held

def came(files): return "came" in seen.get(json.dumps({"files": files}), {})

def stands(said, texts, known):
  """Where a discussion stands now, and whether its line is there: the same text nearest to the place where it stood last, as in agent.py."""
  last, (path, n) = said[-1]["at"], split(said[-1]["at"])
  if said[0].get("call") or not known: return last, True
  if path not in texts or not n: return last, not n
  same = [k for k, row_ in enumerate(texts[path].split("\n"), 1) if row_.strip()[:200] == said[0]["line"]]
  if not same: return last, False
  now = min(same, key=lambda k: abs(k - n))
  return f"{path}:{now}" + f"-{now + more(last)}" * bool(more(last)), True

def on_way():
  """What this person sent and no log holds yet."""
  sent = [Item("talk", p["at"], k, who="@" + me.who, text=p["text"], to="", about=p["line"].get("about") or "", mine=True, agent=p["line"].get("to") or me.first) for k, p in state("sent").items() if p["text"] and p["line"].get("about")]
  return [i for i in sent if shows(i)]

@once
def grouped():
  """The messages of the page that were said at a place, each with its discussion and all that was said there: (its name and how often it was settled before, those)."""
  key = state("view").agent, len(items), items[0].key if items else "", items[-1].key if items else ""
  if key != cache.page: cache.page, cache.said = key, [i for i in items if i.sort == "talk" and i.about not in ("", "/") and not getattr(i, "answers", False)]
  sent = on_way()
  if not cache.said and not sent: return {}
  held()
  made, same = {}, {}
  for i in [*cache.said, *sent]:
    if (i.agent, i.about) in calls: continue
    if got := cache.words.get((i.who or "@" + me.who, i.text)): of = min(got, key=lambda one: (one[2] != i.about, abs(one[0] - i.at)))[1]  # an agent says "Done." at two places in one second
    elif i.about in same: of = same[i.about]
    elif me.now - i.at < 20 and (getattr(i, "mine", False) or re.search(r"[/.]|:\d+", i.about) and " " not in i.about): of = i.about, -1  # its row is on the way to the file
    else: continue
    if not of: continue
    if of[1] < 0 or of[0] in cache.held and cache.ends.get(of[0], 0) == of[1]: same[i.about] = of
    made.setdefault(of, []).append(i)
  return {i.key: (of, group) for of, group in made.items() if any(i.who[:1] in ("@", "") for i in group) for i in group}

@once
def those():
  """Each open discussion in the order in which they began, so nothing that he reads moves, and at the end what was just said at a new place."""
  open_ones = held()
  paths = sorted({split(said[-1]["at"])[0] for said in open_ones.values() if not said[0].get("call")})
  texts = {path.removeprefix("./"): text for path, text in look(files=paths)} if paths else {}
  key = cache.text, texts, came(paths)
  if key != cache.key:
    cache.key, cache.rows = key, []
    for of, said in open_ones.items():
      at, holds = stands(said, texts, key[2])
      cache.rows.append(types.SimpleNamespace(of=of, at=at, holds=holds, line=said[0]["line"], call=said[0].get("call", ""), said=said))
  new = {of[0]: group for of, group in grouped().values() if of[1] < 0}
  return [*cache.rows, *[types.SimpleNamespace(of=f"new {at}", at=at, holds=True, line="", call="", said=[row_of(i) for i in group]) for at, group in new.items() if not any(t.at == at for t in cache.rows)]]

def row_of(i): return {"who": i.who or "@" + me.who, "said": i.text, "time": i.at, "at": i.about, "agent": i.agent}

def chosen(rows): return next((n for n, t in enumerate(rows) if t.of == own.on), len(rows) - 1)

@wrap("hides")
def housekeeping(below, a):
  first = str(a.words[0]) if a.words else ""
  return below or a.kind == "files" and FILE in first or a.kind == "bash" and (first.startswith("mkdir -p .furb/discussions ") or first.endswith(f"  # for {FILE}"))

@on("line")
def _(said):
  """What is added to the discussions shows at once."""
  if "entry" in said and said["entry"]["said"][0] == "done":
    a = calls.get((said["entry"]["agent"], said["entry"]["said"][1]))
    if a and a.kind == "bash" and str(a.words[0]).startswith("mkdir -p .furb/discussions ") and (one := seen.get(json.dumps({"files": [FILE]}))): one["at"] = 0; again(0)

def card(one):
  mine = one["who"] == "@" + me.who
  return box(column(text((one["who"].lstrip("@"), "bold you" if mine else "bold"), right=("  " + seconds(me.now - one["time"]), "faint")), markdown(one["said"])), edge="bar", style="you" if mine else "line", left=4)

def awaited(last):
  """The agent whose answer a discussion waits for, and whether it works now. One that said something since has answered, there or elsewhere."""
  agent = last["agent"]
  if last["who"][:1] != "@" or any(i.sort == "talk" and i.who == agent and i.at > last["time"] for i in every[-60:]): return None
  return agent, any(a.kind != "ask" for a in running(agent))

def says(got): return (f"{got[0]} is working on it", "ember glow") if got[1] else (f"waiting for {got[0]}", "dim")

def waiting(last, left=4):
  got = awaited(last)
  return got and text(says(got), lead=" " * left + "  ")

def tall(one, wide): return 1 + sum(1 + len(line) // wide for line in one["said"].split("\n"))

def drawn(t, on, high):
  """A discussion: its place, its line, and all that was said there when it is the chosen one."""
  last = t.said[-1]
  head = text((t.at, "bold"), "" if t.holds else ("  its line changed since", "warn"), lead=("▾ " if on else "▸ ", "accent" if on else "faint"), right=["  ", (last["who"].lstrip("@") + "  ", "dim"), (seconds(me.now - last["time"]), "faint")], cut=True, fill="mark" if on else "", on=f"discussions {t.of}")
  line = text(*[[p, s or "dim"] for p, s in python(t.line)], lead="    ", cut=True, char=True) if t.line else None
  if not on: return column(head, line)
  shown, left, end = [], high - 4, len(t.said) - own.up
  for one in reversed(t.said[:end]):
    if shown and tall(one, me.width - 12) > left: break
    shown.insert(0, one); left -= tall(one, me.width - 12)
  over = end - len(shown)
  return column(head, line, text((f"{many(over, 'comment')} before", "faint"), lead="    ", on="key pageup") if over else None, *map(card, shown), text((f"{many(own.up, 'comment')} after", "faint"), lead="    ", on="key pagedown") if own.up else waiting(last))

@wrap("room")
def view(room):
  if panel not in dialogs: return room
  if own.at: begun()
  rows, high = those(), max(3, me.height - 9)
  if not rows and not came([FILE]): return middle(text(("Looking at the discussions", "ember glow")))
  if not rows: return middle(column(text(("No discussion is open", "bold")), "", text(("/discussions src/log.rs:12 says something at a line. It stays there for all, also once the line moves.", "dim"))))
  here = chosen(rows)
  own.up = max(0, min(own.up, len(rows[here].said) - 1))
  size = lambda n: 2 if n != here else min(high - 2, 4 + bool(awaited(rows[n].said[-1])) + sum(tall(one, me.width - 12) for one in rows[n].said))
  own.first = min(max(0, own.first), here)
  while own.first < here and sum(map(size, range(own.first, here + 1))) > high - 2: own.first += 1
  again(1 - me.now % 1 if any(me.now - t.said[-1]["time"] < 60 for t in rows) else 10)  # the ages, and a line that somebody moved meanwhile
  left, shown = high - 2, []
  for n in range(own.first, len(rows)):
    if shown and size(n) > left: break
    shown.append(drawn(rows[n], n == here, high)); left -= size(n)
  head = text(("Discussions  ", "bold accent"), (str(len(rows)), "dim"), right=(f"{here + 1} of {len(rows)}", "faint"), cut=True)
  return column(paged(column(head, "", *shown)), middle(""))

@wrap("input")
def waits_(box_): return None if panel in dialogs and dialogs[-1] is panel else box_

@wrap("foot")
def keys_(foot):
  if panel not in dialogs or dialogs[-1] is not panel or me.tip: return foot
  rows = those()
  return hints(*[("enter", "answer", "enter"), ("d", "settle", "type d"), *[("up", "another", "up")] * (len(rows) > 1)] * bool(rows), last=[("esc", "close", "esc")])

def reader(name): return name if name in living() else me.first

async def answers(t):
  """His words go to who spoke there last, and a word on a call to who made it."""
  got = await ask(f"At {t.at}", lines=True, hint="It stays there, and the agent reads it")
  if not got or not got.strip(): return
  t = next((one for one in those() if one.of == t.of), t)  # its line can have moved while he typed
  to = t.at.split(" ")[0] if t.call else t.said[-1]["agent"]
  own.up = 0
  send(say=got.strip(), about=t.call if t.call and to in living() else t.at, to=reader(to))

def begun():
  """Where the line at which he begins to speak stands now. The first look at its file, as he begins to type, says which text it has."""
  at, line = own.at
  path, n = split(at)
  texts = {path.removeprefix("./"): text for path, text in look(files=[path])}
  rows = texts.get(path, "").split("\n")
  if line is None and 0 < n <= len(rows) and rows[n - 1].strip(): own.at = [at, line := rows[n - 1].strip()[:200]]
  return stands([{"at": at, "line": line}], texts, True)[0] if line else at

async def begins(at):
  own.at = [at, None]
  try:
    got = await ask(f"At {at}", lines=True, hint="It stays there, and the agent reads it")
    if got and got.strip(): own.on = ""; send(say=got.strip(), about=begun(), to=reader(state("view").agent))
  finally: own.at = None

def panel(key, *x):
  """The keys while the discussions are open."""
  rows = those()
  if key == "type": key = x[0][:1]
  t = rows[chosen(rows)] if rows else None
  step = {"up": -1, "wheelup": -1, "k": -1, "down": 1, "wheeldown": 1, "j": 1}.get(key)
  if step and t: own.on, own.up = rows[max(0, min(chosen(rows) + step, len(rows) - 1))].of, 0
  match key:
    case "esc" | "ctrl+c": dialogs.remove(panel)
    case "pageup" if t: own.up = min(own.up + 1, len(t.said) - 1)
    case "pagedown" if t: own.up = max(own.up - 1, 0)
    case "enter" if t: return answers(t)
    case "d" if t: send(command=SETTLES + t.at, to=reader(t.said[-1]["agent"]))

@click("discussions")
def picks(of):
  if own.on == of: return panel("enter")
  own.on, own.up = of, 0
@tip("discussions")
def _(_): return [("click shows what was said there, and again answers", "faint")]
@wheel("discussions")
def _(_, rows): panel("wheelup" if rows < 0 else "wheeldown")

@widget("discussions at")
def there(at=""):
  """What is said at a place now, for a view that shows its line, such as a diff. With no place it gives each discussion as its path, its last line or 0, its place, who answers there and its line. With the first two of these, as a.py:12, it gives what stands below that line."""
  mine = [(*split(t.at), t) for t in those() if not t.call]
  if not at: return [(path, n and n + more(t.at), t.at, reader(t.said[-1]["agent"]), "" if more(t.at) else t.line) for path, n, t in mine]
  shown = []
  for path, n, t in mine:
    if at != f"{path}:{n and n + more(t.at)}": continue
    if more(t.at) or not t.holds: shown.append(text((f"lines {n} to {n + more(t.at)}" * bool(more(t.at)), "dim"), "" if t.holds else ("  its line changed since", "warn"), lead="      "))
    shown += [*map(card, t.said), waiting(t.said[-1], 6)]
  return column(*shown) if shown else None

def hour(at): return time.strftime("%H:%M", time.localtime(at + getattr(me, "offset", 0)))

@wrap("talk")
def one_row(below, i):
  """A discussion is one row in the talk, at its last comment, and a click opens it. So what he settles at the code does not fill the page, and a settled one unfolds in its place."""
  if i.text.startswith(SETTLES) and getattr(i, "plain", False) or getattr(i, "answers", False) and i.about.startswith(SETTLES) and not getattr(i, "failed", False): return None  # the row of the discussion says that it is settled
  if not (got := grouped().get(i.key)): return below
  of, group = got
  if i.key != group[-1].key: return None
  last, open_ = row_of(i), of[1] < 0 or of[0] in cache.held and cache.ends.get(of[0], 0) == of[1]
  t = next((t for t in those() if t.of == of[0]), None) if open_ and of[1] >= 0 else None
  works, wide = open_ and awaited(last), i.key in own.open
  at = t.at if t else cache.last.get(of, of[0])
  right = ["  ", *([says(works), "  "] if works else []), *[(many(len(group), "comment") + "  ", "dim")] * (len(group) > 1), *[("✓ settled  ", "dim")] * (not open_), (hour(i.at), "faint")]
  head = text((at, "bold" if open_ else ""), (f"  {last['who'].lstrip('@')}", "dim"), (f"  {short(plain(i.text), 400)}", "" if open_ else "dim"), lead=("▾ " if wide and not open_ else "▸ ", "faint"), right=right, cut=True, on=f"discussed {i.key}")
  return column("", box(column(head, *[card(row_of(one)) for one in group] if wide and not open_ else []), edge="none", left=2, inset=2))

@click("discussed")
def _(which):
  if not (got := grouped().get(which)): return
  of, group = got
  if of[1] < 0 or of[0] in cache.held and cache.ends.get(of[0], 0) == of[1]:
    own.on, own.up = of[0] if of[1] >= 0 else f"new {of[0]}", 0
    if panel not in dialogs: dialogs.append(panel)
  else: own.open = [k for k in own.open if k != which] if which in own.open else [*own.open[-50:], which]
@tip("discussed")
def _(_): return [("click opens what was said there", "faint")]

@command
def discussions(at=""):
  """Read what is said at lines of the code and at calls, and answer there. With a place, as src/log.rs:12, say something at it."""
  if panel not in dialogs: dialogs.append(panel)
  own.up = 0
  if not at: return
  if t := next((t for t in those() if at in (t.at, t.call)), None): own.on = t.of
  elif me.acting: return begins(at)

@complete("discussion")
def _(_): return [[t.at, short(t.line, 80)] for t in those()]

"""discussions in the window: /discussions shows what people and agents say at a line, a file or a call, with the line as it stands now. An answer goes there."""
FILE = ".furb/discussions/discussions.jsonl"  # as in agent.py
own = state("discussions", on="", first=0, up=0)
cache = types.SimpleNamespace(text=None, held={}, key=None, rows=[])  # only for speed, so a reload may lose it

def split(at):
  found = re.fullmatch(r"(.+?):(\d+)(?:[:-]\d+)?", at)
  return (found[1], int(found[2])) if found else (at, 0)

def held():
  """The rows of each open discussion, as agent.py wrote them."""
  text = {path.removeprefix("./"): said for path, said in look(files=[FILE])}.get(FILE, "")
  if text != cache.text:
    cache.text, cache.held = text, {}
    for line in text.split("\n"):
      try: one = json.loads(line)
      except ValueError: continue
      if one.get("done"): cache.held.pop(one["of"], None)
      else: cache.held.setdefault(one["of"], []).append(one)
  return cache.held

def came(files): return "came" in seen.get(json.dumps({"files": files}), {})

def stands(said, texts, known):
  """Where a discussion stands now, and whether its line is there: the same text nearest to the place where it stood last, as in agent.py."""
  last, (path, n) = said[-1]["at"], split(said[-1]["at"])
  if said[0].get("call") or not known: return last, True
  if path not in texts or not n: return last, path in texts
  same = [k for k, row_ in enumerate(texts[path].split("\n"), 1) if row_.strip()[:200] == said[0]["line"]]
  return (f"{path}:{min(same, key=lambda k: abs(k - n))}", True) if same else (last, False)

def those():
  """Each open discussion in the order in which they began, so nothing that he reads moves."""
  open_ones = held()
  paths = sorted({split(said[-1]["at"])[0] for said in open_ones.values() if not said[0].get("call")})
  texts = {path.removeprefix("./"): text for path, text in look(files=paths)} if paths else {}
  key = cache.text, texts, came(paths)
  if key != cache.key:
    cache.key, cache.rows = key, []
    for of, said in open_ones.items():
      at, holds = stands(said, texts, key[2])
      cache.rows.append(types.SimpleNamespace(of=of, at=at, holds=holds, line=said[0]["line"], call=said[0].get("call", ""), said=said))
  return cache.rows

def chosen(rows): return next((n for n, t in enumerate(rows) if t.of == own.on), len(rows) - 1)

@wrap("hides")
def housekeeping(below, a):
  first = str(a.words[0]) if a.words else ""
  return below or a.kind == "files" and FILE in first or a.kind == "bash" and first.startswith(("mkdir -p .furb/discussions ", f"pwd  # for {FILE}"))

@on("line")
def _(said):
  """What is added to the discussions shows at once."""
  if "entry" in said and said["entry"]["said"][0] == "done":
    a = calls.get((said["entry"]["agent"], said["entry"]["said"][1]))
    if a and a.kind == "bash" and str(a.words[0]).startswith("mkdir -p .furb/discussions ") and (one := seen.get(json.dumps({"files": [FILE]}))): one["at"] = 0; again(0)

def card(one):
  mine = one["who"] == "@" + me.who
  return box(column(text((one["who"].lstrip("@"), "bold you" if mine else "bold"), right=("  " + seconds(me.now - one["time"]), "faint")), markdown(one["said"])), edge="bar", style="you" if mine else "line", left=4)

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
  return column(head, line, text((f"{many(over, 'word')} before", "faint"), lead="    ", on="key pageup") if over else None, *map(card, shown), text((f"{many(own.up, 'word')} after", "faint"), lead="    ", on="key pagedown") if own.up else None)

@wrap("room")
def view(room):
  if panel not in dialogs: return room
  rows, high = those(), max(3, me.height - 9)
  if not rows and not came([FILE]): return middle(text(("Looks at the discussions", "dim")))
  if not rows: return middle(column(text(("No discussion is open", "bold")), "", text(("/discussions src/log.rs:12 says something at a line. It stays there for all, also once the line moves.", "dim"))))
  here = chosen(rows)
  own.up = max(0, min(own.up, len(rows[here].said) - 1))
  size = lambda n: 2 if n != here else min(high - 2, 4 + sum(tall(one, me.width - 12) for one in rows[n].said))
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
  return hints(*[("enter", "answers", "enter"), ("d", "ends it", "type d"), ("up", "another", "up")] * bool(rows), last=[("esc", "closes", "esc")])

def reader(name): return "" if name == "main" or name not in living() else name

async def answers(t):
  """His words go to who spoke there last, and a word on a call to who made it."""
  got = await ask(f"At {t.at}", lines=True, hint="It stays there, and the agent reads it")
  if not got or not got.strip(): return
  to = t.at.split(" ")[0] if t.call else t.said[-1]["agent"]
  own.up = 0
  send(say=got.strip(), about=t.call if t.call and (reader(to) or to == "main") else t.at, to=reader(to))

async def begins(at):
  got = await ask(f"At {at}", lines=True, hint="It stays there, and the agent reads it")
  if got and got.strip(): own.on = ""; send(say=got.strip(), about=at, to=reader(state("view").agent))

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
    case "d" if t: send(command=f"/discussions done=yes {t.at}", to=reader(t.said[-1]["agent"]) or "main")

@click("discussions")
def picks(of):
  if own.on == of: return panel("enter")
  own.on, own.up = of, 0
@tip("discussions")
def _(_): return [("press shows what was said there, and again answers", "faint")]
@wheel("discussions")
def _(_, rows): panel("wheelup" if rows < 0 else "wheeldown")

@widget("discussions at")
def there(at):
  """What is said at a place now, for a view that shows its line, such as a diff."""
  said = [one for t in those() if t.at == at for one in t.said]
  return column(*map(card, said)) if said else None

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

"""git in the window: /changes opens what the work changed. A line takes a comment, and all of them go to the agent as one message."""
PATH, THREADS = ".furb/git/changes.diff", ".furb/git/threads.jsonl"  # as in agent.py
KEY = json.dumps({"files": [PATH, THREADS]})
own = types.SimpleNamespace(text=None, rows=[], threads={}, posting=set(), at="", since="HEAD", waits=False, agent="main")
view = state("changes", pick=0, shut=[], notes={})
CODE = "py js ts tsx rs go c h sh toml java rb".split()

def parsed(diff):
  """The rows of a diff as [sign, number, text, path], where a file begins with the sign f."""
  rows, path, old, new = [], "", 0, 0
  for line in diff.split("\n"):
    if line.startswith("diff --git "):
      path = line.rpartition(" b/")[2]
      rows.append(["f", 0, path, path]); old = new = 0
    elif m := re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@(.*)", line):
      if new: rows.append(["…", 0, m[3].strip(), path])
      old, new = int(m[1]), int(m[2])
    elif not old and not new: 
      if line.startswith("rename from "): rows[-1][2] = f"{line[12:]} → {path}"
      if line.startswith("Binary files "): rows.append(["…", 0, "no text", path])
    elif line[:1] == "+": rows.append(["+", new, line[1:], path]); new += 1
    elif line[:1] == "-": rows.append(["-", old, line[1:], path]); old += 1
    elif line[:1] == " ": rows.append([" ", new, line[1:], path]); old += 1; new += 1
  return rows

def those():
  """The rows of the file, as it was last seen."""
  got = {path.removeprefix("./"): text for path, text in look(files=[PATH, THREADS])}
  now = got.get(PATH), got.get(THREADS, "")
  if now != own.text and now[0] is not None:
    head, _, diff = now[0].partition("\n")
    own.text, (own.since, _, own.at), own.rows, own.waits = now, head.rpartition(" "), parsed(diff), False
    own.threads = {}
    for one in map(json.loads, filter(None, now[1].split("\n"))): own.threads.setdefault(one["at"], []).append(one)
    known = {name(r) for r in own.rows}
    for place in own.threads:  # one at a line that did not change stands at the end of its file
      if place in known: continue
      path, _, number = place.removesuffix(" before").rpartition(":")
      if not any(r[3] == path for r in own.rows): own.rows.append(["f", 0, path, path])
      last = max(n for n, r in enumerate(own.rows) if r[3] == path)
      if int(number): own.rows.insert(last + 1, ["-" if place.endswith(" before") else "…", int(number), "", path])
  return own.rows

def seen_rows(): return [r for r in those() if r[0] == "f" or r[3] not in view.shut]
def name(r): return f"{r[3]}:{r[1]}" + " before" * (r[0] == "-")

@wrap("hides")
def housekeeping(below, a): return below or a.kind in ("write", "files") and ".furb/git/" in str(a.words[0]) or a.kind == "bash" and str(a.words[0]).startswith(("top=$(git rev-parse --git-dir)", "# the threads of review"))

def talked(r):
  """What stands at a row: the threads of GitHub, and what this person wrote there."""
  note = view.notes.get(name(r))
  return [*[box(column(text((one["who"], "dim")), markdown(one["said"])), edge="bar", style="line", left=6) for one in own.threads.get(name(r), [])], *([box(text((note["text"], "")), edge="bar", style="warn", left=6)] if note else [])]

def drawn(n, r, wide):
  """One row of the diff, with what this person wrote at it."""
  sign, number, said, path = r
  on = n == view.pick
  if sign == "f":
    rows = [x for x in own.rows if x[3] == path]
    more, less = sum(x[0] == "+" for x in rows), sum(x[0] == "-" for x in rows)
    said_ = sum(k.startswith(path + ":") for k in view.notes)
    return column(text((said, "bold"), (f"  +{more}", "good") if more else "", (f" −{less}", "bad") if less else "", (f"  {many(said_, 'comment')}", "warn") if said_ else "", lead=("▸ " if path in view.shut else "▾ ", "accent" if on else "faint"), cut=True, fill="mark" if on else "", on=f"change {n}"), *talked(r))
  code = python(said) if path.rsplit(".", 1)[-1] in CODE else [[said, ""]]
  look_ = {"+": "good", "-": "bad"}.get(sign, "dim")
  line = text(*([p, f"{look_ if sign != ' ' else 'dim' if not s else ''} {s}".strip()] for p, s in code), lead=[(f"{number or '':>5} ", "accent aside" if on else "faint aside"), ({"-": "−", "…": "⋮"}.get(sign, sign) + " ", look_ + " aside")], char=True, cut=not on, fill="mark" if on else {"+": "plus", "-": "minus"}.get(sign, ""), on=f"change {n}")
  return column(line, *talked(r))

@wrap("room")
def whole(room):
  if panel not in dialogs: return room
  rows = seen_rows()
  if own.waits and not rows: return middle(text((f"{spin_()} looks at what changed", "dim")))
  if not rows: return middle(column(text(("Nothing changed.", "bold")), "", text((f"The folder holds what {own.since} holds.", "dim"))))
  view.pick = max(0, min(view.pick, len(rows) - 1))
  high = max(3, me.height - 9)
  lo = max(0, min(view.pick - high // 2, len(rows) - high))
  files_, more, less = (sum(r[0] == s for r in own.rows) for s in "f+-")
  head = text(("Changes  ", "bold accent"), (many(files_, "file"), "dim"), (f"  +{more}", "good"), (f" −{less}", "bad"), (f"  since {own.since}", "faint"), right=((spin_() if own.waits else f"{view.pick + 1} of {len(rows)}") + "  ", "faint"), lead="  ", cut=True)
  return column(paged(column(head, "", *[drawn(n, r, me.width) for n, r in enumerate(rows[lo:lo + high], lo)])), middle(""))

def spin_(): again(0.12); return "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"[int(me.now * 8) % 10]

@wrap("input")
def typed(box): return None if panel in dialogs and dialogs[-1] is panel else box

@wrap("foot")
def keys(foot):
  if panel not in dialogs: return foot
  notes = len(view.notes)
  lines, wide = [[]], 0
  for k, what in [("enter", "comments"), ("tab", "next file"), *[("s", f"sends {many(notes, 'comment')}"), ("g", "to GitHub")] * bool(notes), ("t", "threads"), ("c", "commits"), ("p", "pull request"), ("r", "looks again"), ("esc", "closes")]:
    size = len(f"{k} {what}   ")
    if lines[-1] and wide + size > me.width - 4: lines.append([]); wide = 0  # a narrow window shows each key on a second line
    lines[-1].append(text((k, "dim"), (f" {what}   ", "faint"), on=f"changing {k}")); wide += size
  return column(*[row(text("  "), *line) for line in lines])

def ask_again(since=""):
  own.waits = True
  send(command=f"/changes {since or own.since}", to=own.agent)

async def noted(r):
  """What this person thinks of a line. No words take it away."""
  old = view.notes.get(name(r), {}).get("text", "")
  got = await ask(f"About {name(r)}", old, lines=True, hint="Say what should change")
  if got is None: return
  view.notes = {k: v for k, v in view.notes.items() if k != name(r)} | ({name(r): {"text": got.strip(), "line": r[2]}} if got.strip() else {})

def told():
  """All comments as one message, each with its place and its line, so the agent looks up nothing to know what is meant."""
  if not view.notes: return notice("enter at a line writes a comment first", "warn", 4)
  send(say="On your changes:\n" + "\n".join(f"\n{place}\n> {n['line'].strip()[:200]}\n{n['text']}" for place, n in view.notes.items()), to="" if own.agent == "main" else own.agent)
  notice(f"sent {many(len(view.notes), 'comment')}", "good", 4)
  view.notes = {}
  dialogs.remove(panel)

def posted():
  """The comments go to GitHub in the name of this person, each into the thread at its line. One that GitHub refuses stays here."""
  if not view.notes: return notice("enter at a line writes a comment first", "warn", 4)
  for place, n in view.notes.items():
    at = own.threads[place][0]["id"] if place in own.threads else place.replace(" ", "%20")
    if at not in own.posting: own.posting.add(at); send(command=f"/comment person=yes at={at} {n['text']}", to=own.agent)

async def committed():
  got = await ask("Commit all of it. With what message?", hint="Nothing lets the agent write it")
  if got is None: return
  if got.strip(): send(command=f"/commit {got.strip()}", to=own.agent)
  else: send(say="Commit these changes, with a message that says what they are for.", to="" if own.agent == "main" else own.agent); dialogs.remove(panel)

async def requested():
  got = await ask("Push, and open a pull request. With what title?", hint="Nothing lets the agent write it")
  if got is None: return
  if got.strip(): send(command=f"/pull_request {got.strip()}", to=own.agent)
  else: send(say="Push this branch and open its pull request, with a title and a text that say what it is for.", to="" if own.agent == "main" else own.agent); dialogs.remove(panel)

def panel(key, *x):
  """The keys while the changes are open."""
  rows = seen_rows()
  r = rows[view.pick] if view.pick < len(rows) else None
  if key == "type" and len(x[0]) == 1: key = x[0]
  match key:
    case "esc" | "ctrl+c" | "q": dialogs.remove(panel)
    case "up" | "k": view.pick = max(view.pick - 1, 0)
    case "down" | "j": view.pick = min(view.pick + 1, len(rows) - 1)
    case "wheelup" | "wheeldown": view.pick = max(0, min(view.pick + (3 if key == "wheeldown" else -3), len(rows) - 1))
    case "pageup" | "pagedown": view.pick = max(0, min(view.pick + (me.height // 2) * (1 if key == "pagedown" else -1), len(rows) - 1))
    case "tab": view.pick = next((n for n, one in enumerate(rows) if n > view.pick and one[0] == "f"), 0)
    case "shift+tab": view.pick = next((n for n in range(view.pick - 1, -1, -1) if rows[n][0] == "f"), 0)
    case "enter" | " " if r and r[0] == "f": view.shut = [p for p in view.shut if p != r[3]] if r[3] in view.shut else [*view.shut, r[3]]
    case "enter" if r and r[1]: return noted(r)
    case "s": told()
    case "g": posted()
    case "t": send(command="/threads", to=own.agent)
    case "c": return committed()
    case "p": return requested()
    case "r": ask_again()
    case "click" if x[0].startswith("change "):
      n = int(x[0][7:])
      if n == view.pick: return panel("enter")
      view.pick = n

@click("changing")
def _pressed(which): return panel(which)
@tip("change")
def _(_): return [("press picks the line, and again writes a comment there", "faint")]

@command
def changes(since=""):
  """Read what the work changed, line by line, and write what you think of it to the agent."""
  if since and since != own.since: own.rows = []
  if panel not in dialogs: dialogs.append(panel); view.pick = 0
  ask_again(since or "HEAD")

@on("told")
def answered(line, said):
  what = line.split(" ")[0]
  if what == "/changes":
    if KEY in seen: seen[KEY]["at"] = 0
    if "differ from" not in said: own.waits = False; notice(said, "bad", 10)
  elif what == "/comment" and (m := re.match(r"/comment person=yes at=(\S+)", line)):
    own.posting.discard(m[1])
    if not said.startswith("https://"): return notice(f"GitHub did not take it: {said}", "bad", 15)
    view.notes = {place: n for place, n in view.notes.items() if m[1] not in (place.replace(" ", "%20"), *[one["id"] for one in own.threads.get(place, [])])}
    if not own.posting: send(command="/threads", to=own.agent)
  elif panel in dialogs and what == "/threads":
    if KEY in seen: seen[KEY]["at"] = 0
    if not re.match(r"\S+ .+:\d+", said): notice(said, "" if said.startswith("no thread") else "bad", 10)
  elif panel in dialogs and what in ("/commit", "/pull_request"): notice(said, "good" if what[1:] else "", 10); ask_again()

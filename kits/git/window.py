"""git in the window: /changes opens what the work changed. A line takes a comment, and all of them go to the agent as one message. What he asks there goes at once, and its answer stands at the line."""
import difflib, functools, itertools
PATH, THREADS = ".furb/git/changes.diff", ".furb/git/threads.jsonl"  # as in agent.py
KEY = json.dumps({"files": [PATH, THREADS]})
own = types.SimpleNamespace(text=None, rows=[], threads={}, posting=set(), at="", since="HEAD", waits=False, agent="main", fault="", due=0, sent=-999, mates={}, base="", prefix="", talks=None, stood=None, first=0)
view = state("changes", pick=0, shut=[], notes={}, mark=None)
CODE = "py js ts tsx rs go c h sh toml java rb".split()

def parsed(diff):
  """The rows of a diff as [sign, number, text, path], where a file begins with the sign f."""
  rows, path, old, new, gone = [], "", 0, 0, False
  for line in diff.split("\n"):
    if line.startswith("diff --git "):
      path = line.rpartition(" b/")[2]
      rows.append(["f", 0, path, path]); old = new = 0; gone = False
    elif m := re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@(.*)", line):
      if new: rows.append(["…", 0, m[3].strip(), path])
      old, new = int(m[1]), int(m[2])
    elif not old and not new: 
      if line.startswith("rename from "): rows[-1][2] = f"{line[12:]} → {path}"
      if line.startswith("deleted file mode "): gone = True
      if line.startswith("Binary files "): rows.append(["…", 0, "image" if re.search(r"(?i)\.(png|jpe?g|gif|webp|svg)$", path) and not gone else "no text", path])
    elif line[:1] == "+": rows.append(["+", new, line[1:], path]); new += 1
    elif line[:1] == "-": rows.append(["-", old, line[1:], path]); old += 1
    elif line[:1] == " ": rows.append([" ", new, line[1:], path]); old += 1; new += 1
  return rows

def mated(rows):
  """The other text of each line that was only changed, by the name of the row: lines that went and as many that came in their place."""
  mates, went, came = {}, [], []
  for r in [*rows, [" ", 0, "", ""]]:
    if r[0] == "-" and not came: went.append(r); continue
    if r[0] == "+" and went: came.append(r); continue
    if len(went) == len(came):
      for old, new in zip(went, came): mates[name(old)], mates[name(new)] = new[2], old[2]
    went, came = [r] if r[0] == "-" else [], []
  return mates

@functools.lru_cache(400)
def changed(said, mate):
  """The places of the signs that the other text has not, or None when the two have little in common."""
  mine, other = (re.findall(r"\w+|\s+|[^\w\s]", x[:400]) for x in (said, mate))
  one, at, found = difflib.SequenceMatcher(None, mine, other, False), 0, set()
  if one.ratio() < 0.5: return None
  for op, a, b, _, _ in one.get_opcodes():
    size = len("".join(mine[a:b]))
    if op != "equal": found |= {*range(at, at + size)}
    at += size
  return found

def inked(code, ink, new):
  """The pieces of a line in the ink of its sign, all of it or, where new holds places, these alone."""
  if new is None: return [[p, f"{ink} {s}".strip()] for p, s in code]
  made, at = [], 0
  for p, s in code:
    for on, those_ in itertools.groupby(range(len(p)), lambda n: at + n in new):
      made.append(["".join(p[n] for n in those_), f"{ink} bold" if on else s])
    at += len(p)
  return made

def those():
  """The rows of the file, as it was last seen, with a row for each thread and each discussion that has none. The chosen row stays the same one when others come."""
  got = {path.removeprefix("./"): text for path, text in look(files=[PATH, THREADS])}
  now = got.get(PATH), got.get(THREADS, "")
  if now[0] is None: return own.rows
  talks = show("discussions at")  # None when nothing here keeps what is said at a line
  own.talks = talks if isinstance(talks, list) else None
  if (now, own.talks) == own.stood: return own.rows
  chosen = next((name(r) for r in shown_of(own.rows)[view.pick:view.pick + 1]), None)
  if own.text is None or own.text[0] != now[0]:
    own.waits, view.mark = False, None
    head, _, diff = now[0].partition("\n")
    own.since, _, own.at = head.rpartition(" ")
    where, _, diff = diff.partition("\n")
    cwd, own.prefix = json.loads(where)
    cwd = f"{cwd}/".removeprefix(f"{me.folder}/").removeprefix("./")
    own.base = cwd
    own.plain = parsed(diff)
    own.mates = mated(own.plain)
  own.text, own.stood, own.rows, own.threads = now, (now, own.talks), [*own.plain], {}
  for one in map(json.loads, filter(None, now[1].split("\n"))): own.threads.setdefault(one["at"], []).append(one)
  known = {name(r) for r in own.rows}
  for place in own.threads:  # one at a line that did not change stands between those that did
    if place in known: continue
    path, _, number = place.removesuffix(" before").rpartition(":")
    if not any(r[3] == path for r in own.rows): own.rows.append(["f", 0, path, path])
    if int(number): between_rows(["-" if place.endswith(" before") else "…", int(number), "", path])
  for whole_, n, _, _, line in own.talks or []:
    path = here(whole_)
    if path is None or f"{path}:{n}" in known: continue
    known.add(f"{path}:{n}")
    if n and any(r[3] == path for r in own.rows): between_rows(["…", n, line, path])
    elif not n and (first := next((k for k, r in enumerate(own.rows) if r[0] == "f" and r[3].startswith(path + "/")), None)) is not None: own.rows.insert(first, ["d", 0, path, path])
  if chosen: view.pick = next((k for k, r in enumerate(shown_of(own.rows)) if name(r) == chosen), view.pick)
  return own.rows

def between_rows(r):
  """Put a line that the diff leaves out where its number says, before the gap that hides it."""
  at = next((k for k, one in enumerate(own.rows) if one[3] == r[3] and one[0] in " +" and one[1] > r[1]), None)
  if at is None: at = 1 + max(k for k, one in enumerate(own.rows) if one[3] == r[3])
  while own.rows[at - 1][0] == "-" and own.rows[at - 1][3] == r[3]: at -= 1
  if own.rows[at - 1][0] == "…" and not own.rows[at - 1][1]: at -= 1
  own.rows.insert(at, r)

def here(path):
  """The name in the diff of a path as a discussion has it, or None when it stands elsewhere."""
  return own.prefix + path[len(own.base):] if path.startswith(own.base) else None
def there(path): return own.base + path.removeprefix(own.prefix)

def since(): return "the last commit" if own.since == "HEAD" else own.since
def shown_of(rows): return [r for r in rows if r[0] in "fd" or r[3] not in view.shut]
def seen_rows(): return shown_of(those())
def name(r): return f"{r[3]}:{r[1]}" + " before" * (r[0] == "-") + "/" * (r[0] == "d") + " gap" * (r[0] == "…" and not r[1])

def picked(rows):
  """The rows that the next word is about: the chosen one, or all from the mark to it."""
  if view.pick >= len(rows): return []
  mark = next((k for k, r in enumerate(rows) if name(r) == view.mark), view.pick) if view.mark else view.pick
  return rows[min(mark, view.pick):max(mark, view.pick) + 1]

def placed(those_):
  """The place of these rows in the file as it is now, or as it was when all of them went."""
  now = [r[1] for r in those_ if r[0] != "-" and r[1]]
  lines = now or [r[1] for r in those_ if r[1]]
  if not lines: return those_[0][3]
  return f"{those_[0][3]}:{lines[0]}" + f"-{lines[-1]}" * (lines[-1] > lines[0]) + " before" * (not now)

def last_line(place):
  """The name of the row below which a comment stands: that of the last line of its place."""
  found = re.fullmatch(r"(.+):(?:\d+-)?(\d+)( before)?", place)
  return f"{found[1]}:{found[2]}{found[3] or ''}" if found else place + ":0"

def talk_at(r):
  """The discussion that stands at a row, as its place and who answers there."""
  return next(((at, to) for path, n, at, to, _ in own.talks or [] if here(path) == r[3] and n == r[1]), None) if r[0] != "-" and (r[1] or r[0] in "fd") else None

@wrap("hides")
def housekeeping(below, a): return below or a.kind in ("write", "files") and ".furb/git/" in str(a.words[0]) or a.kind == "bash" and str(a.words[0]).startswith(("top=$(git rev-parse --git-dir)", "# the threads of review", "# the issues on GitHub", "# where git stands"))

def talked(r):
  """What stands below a row: the threads of GitHub, what is said there, and what this person wrote and did not send."""
  notes = [n["text"] for place, n in view.notes.items() if last_line(place) == name(r)]
  said = talk_at(r) and show("discussions at", f"{there(r[3])}:{r[1]}")
  return [*[box(column(text((one["who"], "dim")), markdown(one["said"])), edge="bar", style="line", left=6) for one in own.threads.get(name(r), [])], *[said] * bool(said), *[box(text((one, "")), edge="bar", style="warn", left=6) for one in notes]]

def drawn(n, r, wide, lit):
  """One row of the diff, with what is said at it."""
  sign, number, said, path = r
  on = n == view.pick
  if sign == "d": return column(text(("▰ " + path, "bold"), ("  all of the folder", "faint"), lead=("  ", ""), cut=True, fill="mark" if on else "", on=f"change {n}"), *talked(r))
  if sign == "f":
    rows, shut = [x for x in own.rows if x[3] == path], path in view.shut
    more, less = sum(x[0] == "+" for x in rows), sum(x[0] == "-" for x in rows)
    written, open_ = sum(last_line(k).startswith(path + ":") for k in view.notes), sum(here(x[0]) == path for x in own.talks or [])
    folder, _, file = path.rpartition("/") if said == path else ("", "", said)
    counts = [(f"  {many(open_, 'discussion')}", "dim")] * bool(open_ and shut) + [(f"  {many(written, 'comment')}", "warn")] * bool(written)
    return column(text(*[(folder + "/", "dim", f"changed folder {folder}")] * bool(folder), (file, "bold"), (f"  +{more}", "good") if more else "", (f"  −{less}", "bad") if less else "", *counts, lead=("▸ " if shut else "▾ ", "accent" if on else "faint"), cut=True, fill="mark" if on else "", on=f"change {n}"), *([] if shut else talked(r)))
  if sign == "…" and not number and said == "image": return row(text(" " * 6 + "⋮ ", w=8, on=f"change {n}", fill="mark" if on else ""), box(picture(there(path), "open the image"), edge="none", grow=True))
  code = python(said) if path.rsplit(".", 1)[-1] in CODE else [[said, ""]]
  look_ = {"+": "good", "-": "bad"}.get(sign, "dim")
  mate = own.mates.get(name(r)) if sign in "+-" else None
  inks = [[p, s or "dim"] for p, s in code] if sign == " " else inked(code, look_, None if mate is None else changed(said, mate))
  line = text(*inks, lead=[(f"{number or '':>5} ", "accent aside" if on or lit else "faint aside"), ({"-": "−", "…": "⋮"}.get(sign, sign) + " ", look_ + " aside")], char=True, cut=not on, fill="mark" if on or lit else {"+": "plus", "-": "minus"}.get(sign, ""), on=f"change {n}")
  return column(line, *talked(r))

def tall(node, wide):
  """About how many rows a node takes, so that the chosen row never leaves the screen for what is said above it."""
  if not node or isinstance(node, str): return 1
  match node[0]:
    case "t": return 1 if node[1].get("cut") else sum(1 + len(line) // max(wide, 1) for line in "".join(p[0] for p in node[2]).split("\n"))
    case "c": return sum(tall(one, wide) for one in node[2])
    case "r": return max([tall(one, wide) for one in node[2]] or [1])
    case "b": return tall(node[2], wide - 4)
  return 1

def stands():
  """Where git stands in the folder in which the agent of the page works, and the pull request of its branch, which GitHub is asked for once in five minutes, and twice in a minute while its checks run or are about to begin."""
  folder = {"cwd": agents.get(state("view").agent, {}).get("folder") or "."}
  now = look(kit="git", said=folder) or {}
  if not now.get("branch") or not now["upstream"]: return now, {}
  asks = {**folder, "pull": now["branch"]}
  pull = look(kit="git", said=asks) or {}
  if (one := seen.get(json.dumps({"kit": "git", "said": asks}))) and one["at"] == me.now: one["at"] += 20 if (pull.get("checks") or {}).get("run") or me.now - own.sent < 120 else 290
  return now, pull

def checked(pull):
  """The checks of the pull request: a sign with what a person must know, and the page behind it."""
  got = pull.get("checks") or {}
  if not got.get("all") or pull.get("state") != "OPEN": return []
  page = f"link {pull['url']}/checks"
  if bad := got["bad"]: return [(f"  ✗ {bad[0][0][:24]}" + f" +{len(bad) - 1}" * (len(bad) > 1), "bad", f"link {bad[0][1]}" if len(bad) == 1 and bad[0][1] else page)]
  if got["run"]: return [("  ◌", "accent", page), (f" {got['all'] - got['run']}/{got['all']}", "dim", page)]
  return [("  ✓", "dim", page)]

@wrap("top")
def branch(top):
  """The branch after the folder, with its changed lines and its pull request. A narrow window leaves them out."""
  if not top or top[0] != "t" or me.width < 80: return top
  if own.due > me.now: again(own.due - me.now)
  now, pull = stands()
  if "why" in now or not now: return top
  last = max((n for n, one in enumerate(top[2]) if one[-1] == "folder"), default=len(top[2]) - 1)
  lines = [(f"  +{now['more']:,}" * bool(now["more"]), "good", "git"), (f"  −{now['less']:,}" * bool(now["less"]), "bad", "git")]
  if now["files"] and not now["more"] and not now["less"]: lines = [(f"  {many(now['files'], 'file')}", "dim", "git")]
  state = {"OPEN": " draft" * bool(pull.get("isDraft"))}.get(pull.get("state"), f" {pull.get('state', '').lower()}")
  named = [(f"  #{pull['number']}{state}", "dim", f"link {pull['url']}")] if "number" in pull else []
  return [*top[:2], [*top[2][:last + 1], *pieces(["   ", ((now["branch"] or f"at {now['at']}"), "dim", "git"), *[one for one in (*lines, *named, *checked(pull)) if one[0]]]), *top[2][last + 1:]]]

@click("git")
def _(_): changes()
@tip("git")
def _(_): return [("press shows what changed", "faint")]

@on("line")
def _(said):
  """Where an agent works, by its last command. What ended may have changed what git holds, so it is looked at again, once in two seconds at most."""
  for f in [said["entry"]] if "entry" in said else said.get("older") or said.get("open") or []:
    match f["said"]:
      case ["done", id, *_] if "entry" in said and re.match("bash|write", id):
        a = calls.get((f["agent"], id))
        sent = a and a.kind == "bash" and re.search(r"\bgit push\b|\bgh pr\b", str(a.words[0]))
        if sent: own.sent = me.now
        for key, one in seen.items():
          if key.startswith('{"kit": "git"') and ("pull" not in key or sent): one["at"], own.due = min(one["at"], me.now - 8), me.now + 2.1

@wrap("room")
def whole(room):
  if panel not in dialogs: return room
  rows = seen_rows()
  if own.waits and not rows: return middle(text(*shine("Looking at what changed")))
  if own.fault: return middle(column(text(("The changes do not show.", "bold")), "", text((own.fault, "dim"))))
  if own.text is None: return middle(column(text(("Nobody looked at the changes here yet.", "bold")), "", text(("Press r to look.", "dim")), on="changing r"))
  if not rows: return middle(column(text(("Nothing changed.", "bold")), "", text((f"The folder holds what {since()} holds.", "dim"))))
  view.pick = max(0, min(view.pick, len(rows) - 1))
  high = max(3, me.height - 10)  # what the top, the head, the two rows of the foot and the least of middle() leave
  marked = {name(r) for r in picked(rows)} if view.mark else ()
  nodes_ = {}
  def node(n):
    if n not in nodes_: nodes_[n] = drawn(n, rows[n], me.width, name(rows[n]) in marked)
    return nodes_[n]
  size = lambda n: tall(node(n), me.width - 10)
  n, left = min(view.pick + 2, len(rows) - 1), high  # two rows of what follows stay in sight, where there is room
  if sum(map(size, range(view.pick, n + 1))) > high: n = view.pick
  while n >= 0 and (left := left - size(n)) >= 0: n -= 1
  own.first = max(0, min(max(own.first, n + 1), view.pick))
  shown, left, n = [], high, own.first
  while n < len(rows) and (left > 0): shown.append(node(n)); left -= size(n); n += 1
  files_, more, less = (sum(r[0] == s for r in own.rows) for s in "f+-")
  head = text(("Changes  ", "bold"), (many(files_, "file"), "dim"), (f"  +{more}", "good"), (f"  −{less}", "bad"), (f"  since {since()}", "faint"), right=[*shine("refreshing"), "  "] if own.waits else [(f"{view.pick + 1} of {len(rows)}  ", "faint")], lead="  ", cut=True)
  return column(paged(column(head, "", *shown)), middle(""))

@wrap("input")
def typed(box): return None if panel in dialogs and dialogs[-1] is panel else box

@wrap("foot")
def keys(foot):
  if panel not in dialogs: return foot
  notes, rows = len(view.notes), seen_rows()
  r = rows[view.pick] if view.pick < len(rows) else None
  sort, said = r[0] if r else "", r and talk_at(r)
  does = [("enter", {"f": "open" if r[3] in view.shut else "fold", "d": "answer"}.get(sort, "comment")), ("a", "answer" if said else "ask here"), *[("d", "settle")] * bool(said), *[("shift+down", "more lines")] * (sort not in "fd"), *[("f", "ask about the folder")] * (sort == "f" and "/" in r[3])] if r else []
  lines, wide = [[]], 0
  for k, what in [*does, *[("s", f"send {many(notes, 'comment')}"), ("g", "to GitHub")] * bool(notes), ("tab", "next file"), ("t", "review"), ("c", "commit"), ("p", "pull request"), ("r", "refresh"), ("esc", "clear" if view.mark else "close")]:
    size = len(f"{keyed(k)} {what}   ")
    if lines[-1] and wide + size > me.width - 6: lines.append([]); wide = 0  # a narrow window shows each key on a second line
    lines[-1].append(text((keyed(k), ""), (f" {what}   ", "dim"), on=f"changing {k}")); wide += size
  return column(*[row(text("  "), *line) for line in lines])

def ask_again(since=""):
  own.waits = True
  send(command=f"/changes {since or own.since}", to=own.agent)

async def noted(those_):
  """What this person thinks of these lines. It waits until he sends all of it, and no words take it away."""
  place = placed(those_)
  lines = [r[2] for r in those_ if r[0] != "-"] or [r[2] for r in those_]
  got = await ask(f"About {place}", view.notes.get(place, {}).get("text", ""), lines=True, hint="Say what should change")
  if got is None: return
  view.mark = None
  view.notes = {k: v for k, v in view.notes.items() if k != place} | ({place: {"text": got.strip(), "line": "\n".join(lines)}} if got.strip() else {})

async def asks(those_, folder=""):
  """His words go to the agent at once, and what it answers stands here, below the last of these lines, until he settles it."""
  if own.talks is None: return notice("Nothing keeps what is said at a line: the kit discussions is off", "warn", 8)
  r, quote = ["d", 0, folder, folder] if folder else those_[-1], ""
  said = talk_at(r) if len(those_) == 1 or folder else None
  at, to = said or (there(folder or placed(those_)), "" if own.agent == "main" else own.agent)
  if at.endswith(" before"):  # the file has these lines no more, so it stands at the line that came in their place and bears what went
    rows = [one for one in own.rows if one[3] == r[3]]
    n = next((one[1] for one in rows[rows.index(r):] if one[0] in " +"), 0) or next((one[1] for one in reversed(rows[:rows.index(r)]) if one[0] in " +"), 0)
    at = there(f"{r[3]}:{n}" if n else r[3])
    quote = "\n".join(f"> − {one[2].strip()[:200]}" for one in those_ if one[0] == "-") + "\n\n"
  got = await ask(f"{'Answer' if said else 'Ask'} at {at}", lines=True, hint="It is sent at once, and the answer stands here")
  if not got or not got.strip(): return
  view.mark = None
  send(say=quote + got.strip(), about=at, to=to)

def told():
  """All comments as one message, each with its place and its lines, so the agent looks up nothing to know what is meant."""
  if not view.notes: return notice("enter at a line writes a comment first", "warn", 4)
  quoted = lambda lines: "\n".join(f"> {line.strip() if len(lines) == 1 else line[:200]}"[:202] for line in lines[:12]) + "\n> …" * (len(lines) > 12)
  send(say="On your changes:\n" + "\n".join(f"\n{place}\n{quoted(n['line'].split(chr(10)))}\n{n['text']}" for place, n in view.notes.items()), to="" if own.agent == "main" else own.agent)
  notice(f"sent {many(len(view.notes), 'comment')}", "good", 4)
  view.notes = {}
  dialogs.remove(panel)

def posted():
  """The comments go to GitHub in the name of this person, each into the thread at its line. One that GitHub refuses stays here."""
  if not view.notes: return notice("enter at a line writes a comment first", "warn", 4)
  for place, n in view.notes.items():
    at = own.threads[place][0]["id"] if place in own.threads else place.replace(" ", "%20")
    if at not in own.posting: own.posting.add(at); send(command=f"/pr_comment person=yes at={at} {n['text']}", to=own.agent)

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
  elif key == "type" and not x[0].strip("jkJK"):  # a held key can bring several in one step
    for one in x[0]: panel("type", one)
    return
  if key in ("up", "down", "k", "j", "wheelup", "wheeldown", "pageup", "pagedown", "tab", "shift+tab", "click"): view.mark = None
  match key:
    case "esc" if view.mark: view.mark = None
    case "esc" | "ctrl+c" | "q": dialogs.remove(panel)
    case "shift+up" | "shift+down" | "K" | "J" if r and r[1]:
      n = view.pick + (1 if key in ("shift+down", "J") else -1)
      if 0 <= n < len(rows) and rows[n][1] and rows[n][3] == r[3]: view.mark, view.pick = view.mark or name(r), n
    case "up" | "k": view.pick = max(view.pick - 1, 0)
    case "down" | "j": view.pick = min(view.pick + 1, len(rows) - 1)
    case "wheelup" | "wheeldown": view.pick = max(0, min(view.pick + (3 if key == "wheeldown" else -3), len(rows) - 1))
    case "pageup" | "pagedown": view.pick = max(0, min(view.pick + (me.height // 2) * (1 if key == "pagedown" else -1), len(rows) - 1))
    case "tab": view.pick = next((n for n, one in enumerate(rows) if n > view.pick and one[0] == "f"), 0)
    case "shift+tab": view.pick = next((n for n in range(view.pick - 1, -1, -1) if rows[n][0] == "f"), 0)
    case "enter" | " " if r and r[0] == "f": view.shut = [p for p in view.shut if p != r[3]] if r[3] in view.shut else [*view.shut, r[3]]
    case "enter" if r and r[1]: return noted(picked(rows))
    case "a" | "enter" if r and (key == "a" or r[0] == "d"): return asks(picked(rows))
    case "f" if r and "/" in r[3]: return asks([], r[3].rpartition("/")[0])
    case "d" if r and (said := talk_at(r)): send(command=f"/discussions done=yes {said[0]}", to=said[1] or "main")
    case "d" if r: notice("no discussion is open here", "warn", 4)
    case "s": told()
    case "g": posted()
    case "t": send(command="/pr_threads", to=own.agent)
    case "c": return committed()
    case "p": return requested()
    case "r": ask_again()
    case "click" if x[0].startswith("change "):
      n = int(x[0][7:])
      if n == view.pick: return panel("enter")
      view.pick = n
    case "click" if x[0].startswith("changed folder "): return asks([], x[0][15:])

@click("changing")
def _pressed(which): return panel(which)
@tip("change")
def _(_): return [("click picks the line, and again writes a comment there", "faint")]
@tip("changed")
def _(which): return [(f"click asks about all of {which[7:]}", "faint")]

known_as("changes", "diff")
@command
def changes(since=""):
  """Read what the work changed, line by line, and write what you think of it to the agent."""
  own.agent, own.fault = state("view").agent, ""
  if since and since != own.since: own.rows = []
  if panel not in dialogs: dialogs.append(panel); view.pick = 0
  if me.acting: ask_again(since or "HEAD")
  # An agent opened it, and nothing speaks for a person without a key of his: so it shows what was looked up last.
  elif KEY in seen: seen[KEY]["at"] = 0

@on("told")
def answered(line, said):
  what = line.split(" ")[0]
  if what == "/changes":
    if KEY in seen: seen[KEY]["at"] = 0
    if "differ" not in said: own.waits, own.fault = False, "This folder is no repository of git." if "not a git repository" in said else said
  elif what == "/pr_comment" and (m := re.match(r"/pr_comment person=yes at=(\S+)", line)):
    own.posting.discard(m[1])
    if not said.startswith("https://"): return notice(f"GitHub did not take it: {said}", "bad", 15)
    view.notes = {place: n for place, n in view.notes.items() if m[1] not in (place.replace(" ", "%20"), *[one["id"] for one in own.threads.get(place, [])])}
    if not own.posting: send(command="/pr_threads", to=own.agent)
  elif panel in dialogs and what == "/pr_threads":
    if KEY in seen: seen[KEY]["at"] = 0
    if not re.match(r"\S+ .+:\d+", said): notice(said, "" if said.startswith("no thread") else "bad", 10)
  elif panel in dialogs and what in ("/commit", "/pull_request"): notice(said, "good" if what[1:] else "", 10); ask_again()

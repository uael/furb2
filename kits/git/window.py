"""git in the window: /changes opens what the work changed. A line takes a comment, and all of them go to the agent as one message. What he asks there goes at once, and its answer stands at the line."""
import functools, itertools
ICONS["runs"] = "◌", "accent"
PATH, THREADS = ".furb/git/changes.diff", ".furb/git/threads.jsonl"  # as in agent.py
KEY = json.dumps({"files": [PATH, THREADS]})
own = types.SimpleNamespace(text=None, rows=[], threads={}, posting=set(), at="", since="HEAD", waits=False, agent="main", fault="", due=0, sent=-999, files={}, known={}, kinds={}, sums={}, laid=(None, [], {}), shown=(None, [], []), heads=0, box=None, boxed="", base="", prefix="", talks=None, stood=None, first=0, leaps=False)
view = state("changes", pick=0, shut=[], notes={}, mark=None, knew=[], chosen=[])
FEW = 10  # so many files stand open. Of more each is one row, which a click or enter opens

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

def kinds_of(diff):
  """The letter of each file, as git status writes it: one that is new, went, has another name or only changed."""
  got = {}
  for one in re.split(r"(?m)^(?=diff --git )", diff)[1:]:
    head = one.partition("\n@@")[0]
    got[head.partition("\n")[0].rpartition(" b/")[2]] = next((letter for letter, words_ in (("A", "\nnew file mode "), ("D", "\ndeleted file mode "), ("R", "\nrename from ")) if words_ in head), "M")
  return got

def numbers_before(rows):
  """The number that each line which stayed had before the change."""
  got, more = {}, 0
  for r in rows:
    if r[0] == "f": more = 0
    elif r[0] in "+-": more += 1 if r[0] == "+" else -1
    elif r[0] == " ": got[name(r)] = r[1] - more
  return got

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

def sides_of(rows):
  """Each line with the whole text of its side of the hunk and its place there, since a comment or a string can hold several lines."""
  found, old, new = {}, [], []
  for r in [*rows, "f"]:
    if r[0] in " -": old.append(r)
    if r[0] in " +": new.append(r)
    if r[0] in " +-": continue
    for side in old, new:
      said = "\n".join(one[2] for one in side)
      found.update({name(one): (said, at) for at, one in enumerate(side)})
    old, new = [], []
  return found

def of_file(path):
  """The mates, the older numbers and the sides of the lines of a file, worked out when the first of them shows: of 200 files most stay folded."""
  if path not in own.known: rows = own.files.get(path, []); own.known[path] = mated(rows), numbers_before(rows), sides_of(rows)
  return own.known[path]

def begun(said, lang):
  """What opened the comment or the text in whose middle a hunk begins: its end stands there with no beginning."""
  shut = re.search(r"(?m)^[^\"'`\n]*?\*/", said)
  if shut and "/*" not in said[:shut.end()]: return "/*"
  for quote in ('"""', "'''") if lang in ("py", "pyi", "toml") else ():
    if said.count(quote) % 2:
      before, _, after = next(one for one in said.split("\n") if quote in one).partition(quote)
      if not after.strip(" )],.") and not re.search(r"[=(\[{,]\s*\w{0,2}$", before): return quote
  return ""

@functools.lru_cache(60)
def in_lines(said, lang):
  """The pieces of each line, in the colors of its language."""
  lines, begins = [[]], begun(said, lang)
  parts, over = code(begins + said, lang), len(begins)
  for part, ink in parts:
    part, over = part[over:], max(0, over - len(part))
    first, *rest = part.split("\n")
    lines[-1].append([first, ink]); lines += [[[one, ink]] for one in rest]
  return [[one for one in line if one[0]] for line in lines]

@functools.lru_cache(400)
def changed(said, mate):
  """The places of the signs that the other text has not, or None when the two have little in common."""
  pieces_, at, found = words_changed(said, mate)[0], 0, set()
  if said != mate and pieces_ == [(said, "")]: return None
  for one, look_ in pieces_:
    if look_: found |= {*range(at, at + len(one))}
    at += len(one)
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

def part(inks, new, most):
  """Of a line of more signs than most the part around what changed first, so that he sees it in the old and in the new one. It says so when more changed behind it."""
  if sum(len(p) for p, _ in inks) <= most: return inks
  at = min(new or [0])
  first = max(0, at - most // 3) if at > most - 20 else 0
  more = "… changed again" if new and max(new) >= first + most - 16 else "…"
  made, n, end = [["…", "faint"]] * bool(first), 0, first + most - len(more)
  for p, ink in inks:
    if one := p[max(0, first + bool(first) - n):max(0, end - n)]: made.append([one, ink])
    n += len(p)
  return [*made, [more, "warn" if more[1:] else "faint"]]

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
    own.kinds, own.files, own.known = kinds_of(diff), {}, {}
    for r in own.plain: own.files.setdefault(r[3], []).append(r)
    if len(own.kinds) > FEW: view.shut = [*view.shut, *(path for path in own.kinds if path not in view.knew)]  # what he opened stays open
    elif len(view.knew) > FEW: view.shut = []
    view.knew, own.sums = [*own.kinds], {path: tuple(sum(r[0] == sign for r in rows) for sign in "+-") for path, rows in own.files.items()}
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
  own.heads = sum(r[0] == "f" for r in own.rows)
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
def shown_of(rows):
  """The rows that no folded file hides, worked out once for each list and what is folded there."""
  key = id(rows), len(rows), tuple(view.shut)
  if own.shown[0] != key: shut = {*view.shut}; own.shown = key, rows, [r for r in rows if r[0] in "fd" or r[3] not in shut]  # it holds the list, so no other one gets its id
  return own.shown[2]
def seen_rows(): return shown_of(those())
def name(r): return f"{r[3]}:{r[1]}" + " before" * (r[0] == "-") + "/" * (r[0] == "d") + " gap" * (r[0] == "…" and not r[1])

LIST, HALF = 32, 60  # the columns of the list of files, and the least of each of two sides
def across(): return me.width - 2 * edge()
def listed(): return LIST if across() >= LIST + 80 and len(own.kinds) > 1 else 0
def two_sides(): return across() - listed() >= 2 * HALF

def laid_out(rows):
  """The lines of the page as the places of their rows, and the line of each row. With two sides what went stands beside what came in its place."""
  key = own.stood, tuple(view.shut), two_sides()
  if own.laid[0] == key: return own.laid[1:]
  lines, n = [], 0
  while n < len(rows):
    came = went = next((k for k in range(n, len(rows)) if rows[k][0] != "-"), len(rows)) if key[2] else n
    while key[2] and came < len(rows) and rows[came][0] == "+": came += 1
    lines += itertools.zip_longest(range(n, went), range(went, came)) if came > n else [(n,)]
    n = max(came, n + 1)
  own.laid = key, lines, {n: k for k, line in enumerate(lines) for n in line if n is not None}
  return own.laid[1:]

def goes(rows, by):
  """Go so many lines on, on the side on which he is."""
  if view.pick >= len(rows): return
  lines, line_of = laid_out(rows)
  line = lines[max(0, min(line_of[view.pick] + by, len(lines) - 1))]
  view.pick = next(n for n in (line if rows[view.pick][0] == "-" else line[::-1]) if n is not None)

def picked(rows):
  """The rows that the next word is about: the chosen one, or all from the mark to it."""
  if view.pick >= len(rows): return []
  mark = next((k for k, r in enumerate(rows) if name(r) == view.mark), view.pick) if view.mark else view.pick
  return rows[min(mark, view.pick):max(mark, view.pick) + 1]

def chosen():
  """The files that he chose for one act, in their order."""
  return [path for path in own.kinds if path in view.chosen]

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

@wrap("talk")
def looked_only(below, i, on=False, high=0):
  """To look at what changed leaves no row in the talk, neither his command nor the count that it gives, since the view shows both. What went wrong stays."""
  if i.text.startswith("/changes") and getattr(i, "plain", False) or getattr(i, "answers", False) and i.about.startswith("/changes") and not getattr(i, "failed", False): return None
  return below

def talked(r):
  """What stands below a row: the threads of GitHub, what is said there, and what this person wrote and did not send."""
  notes = [n["text"] for place, n in view.notes.items() if last_line(place) == name(r)]
  if own.box in dialogs and own.boxed == name(r): notes = [n for n in notes if n != view.notes.get(own.box.title.removeprefix("About "), {}).get("text")]
  said = talk_at(r) and show("discussions at", f"{there(r[3])}:{r[1]}")
  return [*[box(column(text((one["who"], "dim")), markdown(one["said"])), edge="bar", style="line", left=6) for one in own.threads.get(name(r), [])], *[said] * bool(said), *[box(text((one, "")), edge="bar", style="warn", left=6) for one in notes],
    *(box(column(text((box_.title, "bold")), edit(box_.value, box_.caret, hint=box_.hint, most=max(3, me.height // 3))), edge="bar", style="accent", left=6) for box_ in [own.box] if box_ in dialogs and own.boxed == name(r))]

def code_line(n, r, lit, number, wide, **more):
  """A line of the code with its number, which takes a comment at once."""
  sign, _, said, path = r
  on = n == view.pick
  mates, _, sides = of_file(path)
  whole_, at = sides.get(name(r), (said, 0))
  pieces = in_lines(whole_, path.rpartition(".")[2])[at] or [[said, ""]]
  look_ = {"+": "good", "-": "bad"}.get(sign, "dim")
  mate = mates.get(name(r)) if sign in "+-" else None
  new = None if mate is None else changed(said, mate)
  inks = part([[p, s or "dim"] for p, s in pieces] if sign == " " else inked(pieces, look_, new), new, (wide - 8) * (max(3, me.height // 4) if on else 1))
  return text(*inks, lead=[(f"{number or '':>5} ", "accent aside" if on or lit else "faint aside", f"noting {n}"), ({"-": "−", "…": "┆"}.get(sign, sign) + " ", look_ + " aside")], role="code", cut=not on, fill="mark" if on or lit else {"+": "plus", "-": "minus"}.get(sign, ""), on=f"change {n}", **more)

def drawn(n, r, wide, lit):
  """One row of the diff, with what is said at it."""
  sign, number, said, path = r
  on = n == view.pick
  if sign == "d": return column(text(icon("folder", "bold"), (path, "bold"), ("  all of the folder", "faint"), lead=("  ", ""), cut=True, fill="mark" if on else "", on=f"change {n}"), *talked(r))
  if sign == "f":
    shut, (more, less) = path in view.shut, own.sums.get(path, (0, 0))
    written, open_ = sum(last_line(k).startswith(path + ":") for k in view.notes), sum(here(x[0]) == path for x in own.talks or []) + sum(last_line(k).startswith(path + ":") for k in own.threads)
    folder, _, file = path.rpartition("/") if said == path else ("", "", said)
    sign_ = icon("picked" if path in chosen() else "unpicked") if chosen() else icon("folded" if shut else "open", "accent" if on else "faint")
    counts = [(f"  {many(open_, 'discussion')}", "dim")] * bool(open_ and shut) + [(f"  {many(written, 'comment')}", "warn")] * bool(written)
    return column(text(*[(folder + "/", "dim", f"changed folder {folder}")] * bool(folder), (file, "bold"), (f"  +{more}", "good") if more else "", (f"  −{less}", "bad") if less else "", *counts, lead=sign_, cut=True, fill="mark" if on else "", on=f"change {n}"), *([] if shut else talked(r)))
  if sign == "…" and not number and said == "image": return row(text(" " * 6 + "┆ ", w=8, on=f"change {n}", fill="mark" if on else ""), box(picture(there(path), "open the image"), edge="none", grow=True))
  return column(code_line(n, r, lit, number, wide), *talked(r))

def beside(line, rows, wide, marked):
  """A line of two sides: as it was at the left, and as it is at the right."""
  if len(line) == 1 and rows[line[0]][0] != " ": return drawn(line[0], rows[line[0]], wide, name(rows[line[0]]) in marked)
  half, sides = (wide - 2) // 2, []
  for n, old in zip(line * 2 if len(line) == 1 else line, (True, False)):
    if n is None: sides.append(text("", w=half)); continue
    r = rows[n]
    sides.append(code_line(n, r, name(r) in marked, of_file(r[3])[1].get(name(r), "") if old and r[0] == " " else r[1], half, w=half))
  return column(row(sides[0], text("", w=2), sides[1]), *[one for n in dict.fromkeys(line) if n is not None for one in talked(rows[n])])

def all_files(rows, high):
  """Each file that changed, with its letter and its lines, and the one on which he is. A press goes there."""
  here_, paths = rows[view.pick][3] if view.pick < len(rows) else "", [*own.kinds]
  first = max(0, min((paths.index(here_) if here_ in paths else 0) - high // 2, len(paths) - high))
  made = []
  for path in paths[first:first + high]:
    folder, _, file = path.rpartition("/")
    more, less = own.sums.get(path, (0, 0))
    room_ = LIST - 7 - len(file) - len(f"  +{more}" * bool(more) + f" −{less}" * bool(less))  # its end names the folder: ten rows of one file name all read the same without it
    if len(folder) > room_ > 1: folder = own_ if "/" not in (end := folder[1 - room_:]) and len(own_ := folder.rpartition("/")[2]) <= room_ else "…" + end[max(0, end.find("/")):]
    made.append(text((file, "bold" if path == here_ else ""), (f"  {folder}" * bool(folder), "faint"), lead=(own.kinds[path] + " ", LETTERS[own.kinds[path]]), right=[(f"  +{more}" * bool(more), "good"), (f" −{less}" * bool(less), "bad")], cut=True, fill="mark" if path == here_ else "", on=f"changed file {path}"))
  return column(*made, w=LIST - 2)
LETTERS = {"A": "good", "D": "bad", "R": "accent", "M": "dim"}

def goes_to(path):
  """To the head of a file, wherever it stands, which opens it."""
  view.shut = [p for p in view.shut if p != path]
  view.mark, own.leaps, view.pick = None, True, next((n for n, r in enumerate(seen_rows()) if r[0] == "f" and r[3] == path), view.pick)

async def seeks():
  """Any file by a part of its name, also where no list stands beside the page."""
  names_ = {f"{letter} {path}": path for path, letter in own.kinds.items()}
  if (got := await choose(f"{many(len(names_), 'file')} changed", names_)) is not None: goes_to(names_[got])

def tall(node, wide):
  """About how many rows a node takes, so that the chosen row never leaves the screen for what is said above it."""
  if not node or isinstance(node, str): return 1
  match node[0]:
    case "t": return 1 if node[1].get("cut") else sum(1 + len(line) // max(wide, 1) for line in "".join(p[0] for p in node[2]).split("\n"))
    case "c": return sum(tall(one, wide) for one in node[2])
    case "r": return max([tall(one, one[1].get("w", wide) if isinstance(one, list) else wide) for one in node[2]] or [1])
    case "e": return max(1, min(node[2].count("\n") + 1, node[1].get("most") or 99))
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

@widget("uncommitted")
def uncommitted():
  """What git holds in the folder of the agent of this page beside its last commit. The calls that a window has seen are others for each page, so a count of these read as work that was lost."""
  now, folder = stands()[0], agents.get(state("view").agent, {}).get("folder") or "."
  return None if "why" in now else ({f"{folder}/{path}": how for path, how in now.get("each", {}).items()}, now.get("files", 0), now.get("more", 0), now.get("less", 0))

def checked(pull):
  """The checks of the pull request: a sign with what a person must know, and the page behind it."""
  got = pull.get("checks") or {}
  if not got.get("all") or pull.get("state") != "OPEN": return []
  page = f"link {pull['url']}/checks"
  if bad := got["bad"]: return [("  ", ""), (*icon("failed"), on := f"link {bad[0][1]}" if len(bad) == 1 and bad[0][1] else page), (bad[0][0][:24] + f" +{len(bad) - 1}" * (len(bad) > 1), "bad", on)]
  if got["run"]: return [("  ", ""), (*icon("runs"), page), (f"{got['all'] - got['run']}/{got['all']}", "dim", page)]
  return [(" ", ""), (*icon(" done"), page)]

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
  if me.beside: lines = []  # the side counts what changed
  state = {"OPEN": " draft" * bool(pull.get("isDraft"))}.get(pull.get("state"), f" {pull.get('state', '').lower()}")
  named = [(f"  #{pull['number']}{state}", "dim", f"link {pull['url']}")] if "number" in pull else []
  front, told = top[2][:last + 1], pieces(["   ", ((now["branch"] or f"at {now['at']}"), "dim", "git"), *[one for one in (*lines, *named, *checked(pull)) if one[0]]])
  sides = [one for key in ("lead", "right") for one in top[1].get(key) or []]
  if len(front) > 1 and front[-2][1:] == ["faint", "folder"] and measured([*sides, *front, *told]) > me.width - 6: front.pop(-2)  # the way to the folder goes before a number is cut
  return [*top[:2], [*front, *told, *top[2][last + 1:]]]

@click("git")
def _(_): changes()
@tip("git")
def _(_): return [("press shows what changed", "faint")]

@on("line")
def _(said):
  """What ended may have changed what git holds, so it is looked at again, once in two seconds at most."""
  match said.get("entry"):
    case {"agent": agent, "said": ["done", id, *_]} if re.match("bash|write", id):
      a = calls.get((agent, id))
      sent = a and a.kind == "bash" and re.search(r"\bgit push\b|\bgh pr\b", str(a.words[0]))
      if sent: own.sent = me.now
      for key, one in seen.items():
        if key.startswith('{"kit": "git"') and ("pull" not in key or sent): one["at"], own.due = min(one["at"], me.now - 8), me.now + 2.1

@wrap("changed")
def request(below, wide, most):
  """The pull request of the branch with its title, over the files that changed: with four sessions open its number alone tells nobody which one it is."""
  _, pull = stands()
  if "title" not in pull or pull.get("state") != "OPEN" or (len(below[2]) if below else 0) + 3 > most: return below
  link = f"link {pull['url']}"
  card = [text(("Pull request", "dim"), (f"  #{pull['number']}" + " draft" * bool(pull.get("isDraft")), "dim"), right=pieces(checked(pull)), cut=True, on=link), text(pull["title"], cut=True, on=link)]
  return ["c", below[1], [*card, text(""), *below[2]]] if below else column(*card)

def ask_again(since=""):
  own.waits = True
  send(command=f"/changes {since or own.since}", to=own.agent)

async def writes(title, value="", hint=""):
  """What he writes, in a field right below the chosen line, so the line stays in sight."""
  rows = seen_rows()
  own.box, own.boxed = Field(title, None, value, True, hint), name(rows[view.pick]) if view.pick < len(rows) else ""
  got, own.box = await own.box.done, None
  return got

class Field(Dialog):
  """It stands below its line and needs no sheet, as long as that line is there."""
  @property
  def sheet(self): return None if Changes.shown() and any(name(r) == own.boxed for r in seen_rows()) else super().sheet

async def noted(those_):
  """What this person thinks of these lines. It waits until he sends all of it, and no words take it away."""
  place = placed(those_)
  lines = [r[2] for r in those_ if r[0] != "-"] or [r[2] for r in those_]
  got = await writes(f"About {place}", view.notes.get(place, {}).get("text", ""), "Say what should change")
  if got is None: return
  view.mark = None
  view.notes = {k: v for k, v in view.notes.items() if k != place} | ({place: {"text": got.strip(), "line": "\n".join(lines)}} if got.strip() else {})

async def asks(those_, folder=""):
  """His words go to the agent at once, and what it answers stands here, below the last of these lines, until he settles it."""
  if own.talks is None: return notice("Nothing keeps what is said at a line: the kit discussions is off", "warn", 8)
  r, quote = ["d", 0, folder, folder] if folder else those_[-1], ""
  said = talk_at(r) if len(those_) == 1 or folder else None
  at, to = said or (there(folder or placed(those_)), own.agent)
  if len(those_) > 1 and r[0] == "f": quote = f"About {', '.join(there(one[3]) for one in those_)}:\n\n"
  if at.endswith(" before"):  # the file has these lines no more, so it stands at the line that came in their place and bears what went
    rows = [one for one in own.rows if one[3] == r[3]]
    n = next((one[1] for one in rows[rows.index(r):] if one[0] in " +"), 0) or next((one[1] for one in reversed(rows[:rows.index(r)]) if one[0] in " +"), 0)
    at = there(f"{r[3]}:{n}" if n else r[3])
    quote = "\n".join(f"> − {one[2].strip()[:200]}" for one in those_ if one[0] == "-") + "\n\n"
  got = await writes(f"Ask about {many(len(those_), 'file')}" if quote[:5] == "About" else f"{'Answer' if said else 'Ask'} at {at}", hint="It is sent at once, and the answer stands here")
  if not got or not got.strip(): return
  view.mark, view.chosen = None, []
  send(say=quote + got.strip(), about=at, to=to)

def told():
  """All comments as one message, each with its place and its lines, so the agent looks up nothing to know what is meant."""
  if not view.notes: return notice("enter at a line writes a comment first", "warn", 4)
  quoted = lambda lines: "\n".join(f"> {line.strip() if len(lines) == 1 else line[:200]}"[:202] for line in lines[:12]) + "\n> …" * (len(lines) > 12)
  send(say="On your changes:\n" + "\n".join(f"\n{place}\n{quoted(n['line'].split(chr(10)))}\n{n['text']}" for place, n in view.notes.items()), to=own.agent)
  notice(f"sent {many(len(view.notes), 'comment')}", "good", 4)
  view.notes = {}
  View.end(Changes.shown())

def posted():
  """The comments go to GitHub in the name of this person, each into the thread at its line. One that GitHub refuses stays here."""
  if not view.notes: return notice("enter at a line writes a comment first", "warn", 4)
  for place, n in view.notes.items():
    at = own.threads[place][0]["id"] if place in own.threads else place.replace(" ", "%20")
    if at not in own.posting: own.posting.add(at); send(command=f"/pr_comment person=yes at={at} {n['text']}", to=own.agent)

async def committed():
  paths = [*map(there, chosen())]
  got = await ask(f"Commit {'these ' + many(len(paths), 'file') if len(paths) > 1 else paths[0] if paths else 'all of it'}. With what message?", lines=True, hint="Nothing lets the agent write it")
  if got is None: return
  view.chosen, one_word = [], json.dumps(paths, separators=(",", ":")).replace(" ", "\\u0020")  # a command parts its words at a blank
  if got.strip(): send(command=f"/commit {f'paths={one_word} ' * bool(paths)}{got.strip()}", to=own.agent)
  else: send(say=f"Commit {', '.join(paths) or 'these changes'}, with a message that says what they are for.", to=own.agent); View.end(Changes.shown())

async def requested():
  got = await ask("Push, and open a pull request. With what title?", hint="Nothing lets the agent write it")
  if got is None: return
  if got.strip(): send(command=f"/pull_request {got.strip()}", to=own.agent)
  else: send(say="Push this branch and open its pull request, with a title and a text that say what it is for.", to=own.agent); View.end(Changes.shown())

def folds(path):
  """Fold this file or open it, and with it all that he chose when it is one of them."""
  those_ = chosen() if path in chosen() else [path]
  view.shut = [p for p in view.shut if p not in those_] + those_ * (path not in view.shut)
  view.pick = next(n for n, one in enumerate(seen_rows()) if one[0] == "f" and one[3] == path)  # those above it can have opened too
def chooses(path): view.chosen = [*{*chosen()} ^ {path}]
def heads(rows, by): return (n for n in range(view.pick + by, len(rows) if by > 0 else -1, by) if rows[n][0] == "f")
def leaps(rows, by): view.mark, own.leaps, view.pick = None, True, next(heads(rows, by), 0)
def widens(rows, by):
  """One more line of the same file, or one more file."""
  r, n = rows[view.pick], view.pick + by
  if r[0] == "f": view.pick = next(heads(rows, by), view.pick); view.chosen = [*{*chosen(), r[3], rows[view.pick][3]}]
  elif r[1] and 0 <= n < len(rows) and rows[n][1] and rows[n][3] == r[3]: view.mark, view.pick = view.mark or name(r), n
def crosses(rows, by):
  """To the other side, where two stand beside each other."""
  lines, line_of = laid_out(rows)
  view.pick = next((n for n in lines[line_of[view.pick]][::by] if n is not None), view.pick)
def finds(by):
  """To the next change, also into a file that is folded."""
  rows = seen_rows()
  starts = [n for n, one in enumerate(rows) if one[0] in "+-" and (not n or rows[n - 1][0] not in "+-")]
  if two_sides(): lines, line_of = laid_out(rows); starts = [next(m for m in lines[line_of[n]][::-1] if m is not None) for n in starts]  # beside each other he means the new one
  n = next((n for n in starts[::by] if (n - view.pick) * by > 0), None)
  closed = next((m for m in range(view.pick - (by < 0), len(rows) if by > 0 else -1, by) if rows[m][3] in view.shut), None)
  if closed is not None and (n is None or (n - closed) * by > 0): view.shut = [p for p in view.shut if p != rows[closed][3]]; return finds(by)
  if n is None: notice(f"no change {'below' if by > 0 else 'above'} this one", "dim", 3)
  else: view.mark, view.pick = None, n

MOST = "enter", "a", "d", "s", "g", "t", "c", "p", "ctrl+p"
class Changes(View):
  """What the work changed, line by line, with what is said there and what he writes to it."""
  back = property(lambda self: "clear" if view.mark or chosen() else "close")
  def room(self):
    rows = seen_rows()
    if own.waits and not rows: return middle(text(*shine("Looking at what changed")))
    if own.fault: return middle(column(text(("The changes do not show.", "bold")), "", text((own.fault, "dim"))))
    if own.text is None: return middle(column(text(("Nobody looked at the changes here yet.", "bold")), "", text(("Press r to look." if self.on else "Click here to look.", "dim")), on="type r"))
    if not rows: return middle(column(text(("Nothing changed.", "bold")), "", text((f"The folder holds what {since()} holds.", "dim"))))
    view.pick = max(0, min(view.pick, len(rows) - 1))
    pull = stands()[1]
    high = max(3, me.height - 8 - 2 * bool(state("draft").text) - (len(foot[2]) if (foot := self.foot())[0] == "c" else 1) - ("title" in pull))  # what the top, the head, the foot and the least of middle() leave
    wide, (lines, line_of) = across() - listed(), laid_out(rows)
    at = line_of[view.pick]
    marked = {name(r) for r in picked(rows)} if view.mark else ()
    nodes_ = {}
    def node(n):
      if n in nodes_: return nodes_[n]
      nodes_[n] = beside(lines[n], rows, wide, marked) if two_sides() else drawn(n, rows[n], wide, name(rows[n]) in marked)
      end_ = max(k for k in lines[n] if k is not None)
      if rows[end_][0] not in ("f", "d") and rows[end_ + 1:] and rows[end_ + 1][0] in ("f", "d"): nodes_[n] = column(nodes_[n], "")  # air between two files
      return nodes_[n]
    size = lambda n: tall(node(n), wide - 6)
    n, left = min(at + 2, len(lines) - 1), high  # two lines of what follows stay in sight, where there is room
    if sum(map(size, range(at, n + 1))) > high: n = at
    while n >= 0 and (left := left - size(n)) >= 0: n -= 1
    own.first = max(0, min(max(at if own.leaps else own.first, n + 1), at)); own.leaps = False  # a file to which he went begins at the top
    while own.first and sum(map(size, range(own.first - 1, min(len(lines), own.first + high)))) <= high: own.first -= 1  # and nothing stays empty below the last one
    shown, left, n = [], high, own.first
    while n < len(lines) and left > 0: shown.append(node(n)); left -= size(n); n += 1
    more, less = (sum(two[n] for two in own.sums.values()) for n in (0, 1))
    head = text(("Changes  ", "bold"), (many(own.heads, "file"), "dim"), (f"  +{more}", "good"), (f"  −{less}", "bad"), (f"  since {since()}" * (me.width >= 80), "faint"), right=[*(shine("refreshing") if own.waits else [(f"{view.pick + 1} of {len(rows)}", "faint")]), ("      esc", "faint", "key esc"), (" ×  ", "dim", "key esc")], lead="  ", cut=True)
    named = [text((f"#{pull['number']}  ", "dim", f"link {pull['url']}"), (pull["title"], "", f"link {pull['url']}"), lead="  ", right=pieces(checked(pull)), cut=True)] if "title" in pull else []
    body = row(all_files(rows, high), text("", w=2), column(*shown, grow=True)) if listed() else column(*shown)
    return column(paged(column(head, *named, "", body)), middle(""))
  def end(self):
    if view.mark or chosen(): view.mark, view.chosen = None, []
    else: super().end()
  def move(self, by): view.mark = None; goes(seen_rows(), by)
  def keys(self):
    """All that he can do, and in a narrow window the few that he needs most, so that the foot has two rows. ctrl+p lists the others."""
    return self.all() if me.width >= 90 else [(key_, word if key_ in MOST else "", does) for key_, word, does in self.all()]
  def all(self):
    rows, picks_, notes, page = seen_rows(), chosen(), len(view.notes), me.height // 2
    r = rows[view.pick] if view.pick < len(rows) else None
    head, said, files_ = bool(r) and r[0] == "f", r and talk_at(r), f" {many(len(picks_), 'file')}" if picks_ else ""
    word = lambda says, when=True: says if when and not picks_ else ""  # a key with no word works too, and the foot leaves it out
    here_ = [("enter", ("open" if r[3] in view.shut else "fold") + files_ * (r[3] in picks_), lambda: folds(r[3])) if head else ("enter", "comment", lambda: noted(picked(rows))) if r[1] else ("enter", "answer" if r[0] == "d" else "", lambda: asks(picked(rows))),
      *[("space", "take out" if r[3] in picks_ else "choose", lambda: chooses(r[3]))] * head,
      ("a", f"ask about{files_}" if picks_ else "answer" if said else "ask here", lambda: asks([["f", 0, path, path] for path in picks_] or picked(rows))),
      ("d", "settle" if said else "", lambda: send(command=f"/discussions done=yes {said[0]}", to=said[1]) if said else notice("no discussion is open here", "warn", 4)),
      ("shift+down", word("more files" if head else "more lines" if r[1] else ""), lambda: widens(rows, 1)), ("J", "", lambda: widens(rows, 1)), ("shift+up", "", lambda: widens(rows, -1)), ("K", "", lambda: widens(rows, -1)),
      ("f", word("ask about the folder", head and "/" in r[3]), lambda: asks([], r[3].rpartition("/")[0]) if "/" in r[3] else None), ("m", word("where it was made", "maker" in sorts("click")), lambda: pressed(f"maker {r[3]}")),
      ("left", "", lambda: crosses(rows, 1)), ("right", "", lambda: crosses(rows, -1))] if r else []
    return [*here_, ("s", f"send {many(notes, 'comment')}" if notes else "", told), ("g", "to GitHub" if notes else "", posted), ("l", word("files", len(own.kinds) > 1), seeks), ("tab", word("next file", len(own.kinds) > 1), lambda: leaps(rows, 1)), ("shift+tab", "", lambda: leaps(rows, -1)),
      ("]", word("next change"), lambda: finds(1)), ("[", "", lambda: finds(-1)), ("t", word("review"), lambda: send(command="/pr_threads", to=own.agent)), ("c", f"commit{files_}", committed), ("p", word("pull request"), requested), ("ctrl+p", "more" if me.width < 90 else "", lambda: show("lists", "Changes", "Search what you can do with the changes")), ("r", word("refresh"), ask_again),
      *[(key_, "", lambda by=by: self.move(by)) for key_, by in (("wheelup", -3), ("wheeldown", 3), ("pageup", -page), ("pagedown", page))]]
  def __call__(self, name, *x):
    if name == "click": return self.presses(*x[0].partition(" ")[::2])
    for one in x[0][1:] if name == "type" and not x[0].strip("jkJK[]") else "": super().__call__("type", one)  # a held key can bring several in one step
    return super().__call__(name, *x)
  def presses(self, what, of):
    rows = seen_rows()
    if what == "changed": return goes_to(of[5:]) if of[:5] == "file " else asks([], of[7:])
    if what not in ("change", "noting") or int(of) >= len(rows): return
    view.mark, was, view.pick = None, view.pick, int(of)
    r = rows[view.pick]
    if what == "noting": return noted([r])
    if r[0] == "f": return chooses(r[3]) if chosen() else folds(r[3])
    if was == view.pick: return self("enter")

@wrap("deeds")
def _(below):
  one = Changes.shown()
  return [*below, *[deed(word[0].upper() + word[1:], does, key=key_, group="Changes") for key_, word, does in one.all() if word and key_ != "ctrl+p"]] if one and isinstance(below, list) else below
@menu("changed")
def _(which): return [pair for one in brought["menu", "file"] for pair in one[3](which[5:])] if which[:5] == "file " else []
@menu("change")
def _(n):
  """What the second button offers at the head of a file: with one chosen, a click on each other head chooses that too."""
  rows, n = seen_rows(), int(n)
  if n >= len(rows) or rows[n][0] != "f": return []
  path, chooses = rows[n][3], lambda those_: lambda: setattr(view, "chosen", those_)
  def turns(): view.pick = n; folds(path)
  return [["open it" if path in view.shut else "fold it", turns], ["copy its path", lambda: copy(there(path))], ["take it out", chooses([p for p in chosen() if p != path])] if path in chosen() else ["choose it too" if chosen() else "choose several", chooses([*chosen(), path])], ["choose all files", chooses([*own.kinds])], *[["choose none", chooses([])]] * bool(chosen())]
@tip("change")
def _(n):
  rows = seen_rows()
  if int(n) < len(rows) and rows[int(n)][0] == "f" and chosen(): return [("click to " + ("take it out" if rows[int(n)][3] in chosen() else "choose it too"), "faint")]
  if int(n) < len(rows) and rows[int(n)][0] == "f": return [("click to " + ("show what changed in it" if rows[int(n)][3] in view.shut else "fold it"), "faint")]
  return [("click picks the line, and again writes a comment there", "faint")]
@tip("noting")
def _(_): return [("click writes a comment at this line", "faint")]
@tip("changed")
def _(which): return [(f"click asks about all of {which[7:]}" if which.startswith("folder ") else f"click goes to {which[5:]}", "faint")]

known_as("changes", "diff")
@command
def changes(since=""):
  """Read what the work changed, line by line, and write what you think of it to the agent."""
  own.agent, own.fault = state("view").agent, ""
  if since and since != own.since: own.rows = []
  if not Changes.shown(): Changes.open(); view.pick = 0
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
    if KEY in seen: seen[KEY]["at"] = 0
  elif Changes.shown() and what == "/pr_threads":
    if KEY in seen: seen[KEY]["at"] = 0
    if not re.match(r"\S+ .+:\d+", said): notice(said, "" if said.startswith("no thread") else "bad", 10)
  elif Changes.shown() and what in ("/commit", "/pull_request"):
    notice(said, "good", 10)
    if KEY in seen: seen[KEY]["at"] = 0

@lasting
def _commits(a):
  """The title of what a command committed. One word, such as `Work`, tells nothing, and a merge brings the work of others."""
  got = re.search(r"""\bgit\b[^\n;&|]* commit\b[^\n;&|]*? -\w*m\s*(['"])(.+?)(?:\1|\n)""", str(a.words[0])) if a.kind == "bash" and a.value and a.value[0] == 0 else None
  return got[2] if got and " " in got[2] and got[2][:6] != "Merge " else ""

@wrap("served")
def _(below, acts, before): return [title for a in acts if (title := _commits(a))] or below

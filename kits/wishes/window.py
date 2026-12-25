"""wishes in the window: what ended, once, in the talk, a mark at the message that asked for it, one quiet line over the input for what is open and stands in no message or in several, and the whole list in /wishes."""
import hashlib, tomllib
PATH, RULES = ".furb/wishes/list.toml", "$FURB_HOME/wishes/rules.toml"  # as in agent.py
SIGNS = {"open": ("todo", ""), "rule": ("rule", "you"), "done": ("done", "dim"), "dropped": ("failed", "faint"), "refused": ("failed", "dim")}
HEADS = {"open": "Open", "rule": "Always", "done": "Done", "dropped": "Dropped", "refused": "Dropped"}
ICONS["rule"] = "∞", "you"
own = types.SimpleNamespace(top=None, before=None, text=None, rows=[], under={}, wrong="", at=None, since=0, drew={}, put={i.key for i in every if i.sort == "ended"})

def flat(said): return " ".join(said.split())

def paths():
  """The list in the project, the one of this project in the home of furb, as _find() of agent.py names it, what holds everywhere, and the list at the place that the project had before it moved, which its next agent takes along. One stands at most, but for the third."""
  whole = (own.top or me.folder).rstrip("/")
  name = re.sub(r"[^A-Za-z0-9.-]", "-", whole.rpartition("/")[2])[:40]
  return [(own.top or "") + PATH, f"$FURB_HOME/wishes/at/{name}-{hashlib.sha256(whole.encode()).hexdigest()[:8]}/list.toml", RULES, *[own.before] * bool(own.before)]

def quotes(r): return [r["words"], *r.get("also", [])]

def rows_of(text):
  """The wishes of a file. What the agents refuse in it, as _rows() of agent.py, is said here too."""
  rows = (got := tomllib.loads(text)).pop("wish", [])
  if got: raise TypeError(f"`{next(iter(got))}` is no [[wish]]")
  for n, r in enumerate(rows, 1):
    if not isinstance(r.get("words"), str) or not r["words"].strip(): raise TypeError(f"{r.get('id') or f'[[wish]] number {n}'} has no `words`")
  return rows

def those():
  """The wishes of the file, as it was last seen."""
  link = re.match(r"gitdir: (/.+/)\.git/worktrees/", dict(look(files=[".git"], most=1000)).get(".git", ""))
  if link: own.top = link[1]
  got = dict(look(files=paths()))
  if own.before is None and not any(path in got for path in paths()[:2]) and "came" in seen[json.dumps({"files": paths()})]:
    found = look(kit="wishes", said=(own.top or me.folder).rstrip("/"))
    if found is not None:
      own.before = found.get("list", "")
      if own.before: got = dict(look(files=paths()))
  here, apart, rules, *before = (got.get(path, "") for path in paths())
  text = [here or apart or "".join(before), rules]
  if text != own.text:
    own.text, own.under = text, {}
    try: own.rows, own.wrong = [{"state": state, "who": "", "agent": "main", "id": "", **r, **({"state": "refused"} if r.get("refused") else {})} for one, state in zip(text, ("open", "rule")) for r in rows_of(one)], ""
    except (ValueError, AttributeError, TypeError) as why: own.wrong = f"{' or '.join(paths())} cannot be read: {why}"
  return own.rows

@on("line")
def written(said):
  """An agent wrote the list, so it is looked at now and not at the next turn of the clock."""
  match said:
    case {"entry": {"agent": agent, "said": ["done", id, *_]}} if (a := calls.get((agent, id))) and a.kind == "write" and a.words[0] in paths() and (key := json.dumps({"files": paths()})) in seen: seen[key]["at"] = 0

@wrap("hides")
def housekeeping(below, a):
  """The files of the list, and the question whether a wish is done, which he saw as a question and sees the end of under his words."""
  return below or a.kind in ("write", "files") and any(path.rpartition("/")[0] in str(a.words[0]) for path in (PATH, RULES)) or a.kind == "trusts" or a.kind == "bash" and str(a.words[0]).endswith("# for $FURB_HOME/wishes/commands") or a.kind == "ask" and any(str(said).startswith("Is this done? ") for said in a.words)

@wrap("program")
def sorts(node, i):
  """A program that only asked whether a wish is done has nothing to show: he saw the question."""
  a = i.call
  return None if a.value and not a.error and not programs.get((a.agent, a.name)) and re.fullmatch(r"\s*(\w+ = )?(await )?prove\([^\n]*\)\s*", str(a.value[0])) else node

def holders(r): return r.get("with") or [r["agent"]]

def works_(name): return name in living() and bool(running(name) or any((name, id) in asked for id in waits.get(name, {})))

def does_(name, r):
  """What who has a wish does with it. A goal goes on by itself, so one that stands still says what it waits for."""
  if any(a.agent == name for a in questions()): return "waits for your answer"
  return "works on it" if works_(name) else "has ended" if name not in living() else "stopped, and goes on once you write" if r.get("until") else "rests"

def nobody(r):
  """Whether an open wish has nobody: each agent that had it ended or rests. main hears of all that comes back, so what stands with it is not lost."""
  return r["state"] == "open" and not any(name in ("main", me.first) or works_(name) for name in holders(r))

def has(r):
  """Who has an open wish, at the right of its row."""
  start = f", after {short(r['after'], 30)}" if r.get("after") else ""
  return (f"  nobody{start}", "") if nobody(r) else (f"  {', '.join(holders(r))}{start}", "dim")

def round_(r):
  """How far a goal is: how often its command ran after a turn of the agent, when it ran last, and the last line that it wrote. Nothing when its agent says none."""
  got = next(((a.at, *how["goals"][r["id"]]) for a in asked_here() if (how := posture(a.words) or {}).get("state") == "goal" and r["id"] in how["goals"]), None)
  if not got: return None
  again(5)
  at, rounds, before, last = got
  ago = int(me.now - at + before)
  return many(rounds, "round"), f"the last {seconds(ago)} ago" if ago > 0 else "the last just now", last

def of(state): return [r for r in those() if r["state"] == state]

def tally(report):
  """What became of the points of a report that he handed over, as `2 open, 3 done, 1 refused`."""
  return ", ".join(f"{n} {s}" for s in SIGNS if (n := sum(r.get("report") == report for r in of(s))))

def handed(i, r): return bool(r.get("source") and r.get("report")) and i.who[:1] == "@" and i.at <= r.get("at", 0) + 1 and r["source"].rpartition("/")[2] in i.text

def says(i, r): return i.who[:1] == "@" and not getattr(i, "plain", False) and any(all(p.strip() in flat(i.text) for p in re.split(r"…|\.\.\.", flat(words))) for words in quotes(r))

@wrap("requests")
def line(below):
  """What is wrong with the file of the list. How much is open stands in the foot."""
  return column(below, text((own.wrong, "bad"), lead=" ", most=3)) if own.wrong else below

def to_look():
  """What ended since he follows it here and he has not opened yet, the newest first. What he ended himself he knows."""
  placed, looked = ends.placed or {}, {*ends.looked}
  return sorted((r for r in of("done") + of("refused") if placed.get(key := f"{r['id']} {r.get('ended')}") and key not in looked and r.get("by", "")[:1] != "@"), key=lambda r: -r["ended"])

def looks(r):
  """He sees this one whole now, so it waits for his look no more."""
  if r["state"] in ("done", "refused") and (key := f"{r['id']} {r.get('ended')}") not in ends.looked: ends.looked = [*ends.looked, key][-400:]

def steps_(r):
  """The steps of the work on it, each with how it stands. The first that is not done is in work while its agent works."""
  done = r.get("reached", 0)
  return [(short(flat(words), 200), "done" if n < done else "works" if n == done and any(works_(name) for name in holders(r)) else "left") for n, words in enumerate(r.get("steps", []))]

def name_(r): return r.get("title") or flat(r["words"])

def has_(r):
  """Whether what he uses holds by now what ended here, when a setting says how to know."""
  return f"In use since {clock(r['used'])}" if r.get("used") else "Not in use yet" if r.get("unused") else ""

def due_(r):
  """When the work on it should be done, reckoned anew at each step by the middle time of those before. A step that takes longer than that counts double, then double again, so the time stands still between two looks, and a night in which nobody worked counts once."""
  left, paced = len(r.get("steps", [])) - r.get("reached", 0), r.get("paced", [])
  if left < 1 or len(paced) < 2 or r["state"] != "open" or not any(works_(name) for name in holders(r)): return ""
  again(60)
  each = over = max(1, sorted(b - a for a, b in zip(paced, paced[1:]))[(len(paced) - 1) // 2])
  while over < me.now - paced[-1]: over *= 2
  end = paced[-1] + over + each * (left - 1)
  part = 300 if end - me.now > 1800 else 60  # a time to the minute would claim more than it knows
  return clock(-(-end // part) * part)

LEFT = "Its steps are done. It ends once a run proves it, or once you say so"
def to_check(r): return r["state"] == "open" and 0 < len(r.get("steps", [])) <= r.get("reached", 0)
def far_(r): return "to be checked" if to_check(r) else f"{r.get('reached', 0)} of {many(len(r['steps']), 'step')}" if r.get("steps") else ""

def asks_(r): return any(a.words and any(str(said).startswith(f"Is this done? {r['words']}") for said in a.words) for a in questions())

# What he asked for and how far each thing is, a few rows at the top of the side. When no agent works, one row says why.

seen_ = types.SimpleNamespace(first=0, rested=0)  # the first row that shows, and since when no agent works
STANDS = ("asks", "look", "works", "left", "done")  # what waits for him first, and what is over last

@once
def asked_for():
  """What waits for his look, what is in work, what is left, and what he has seen. A row is (one of STANDS, his words, how far it is, the name of its press, what the pointer tells, its steps as (words, one of STANDS), when all of it should be done)."""
  look_, rows = to_look(), []
  ids = {r["id"] for r in look_}
  for r in look_ + sorted(of("open"), key=lambda r: -r.get("changed", r.get("at", 0))) + [r for r in reversed(of("done")) if r["id"] not in ids]:
    how = "asks" if asks_(r) else "look" if r["id"] in ids else "done" if r["state"] == "done" else "works" if any(works_(name) for name in (holders(r) if r.get("steps") else r.get("with", []))) else "left"
    far = clock(r["ended"]) if how == "look" else "" if how == "done" else far_(r) or "nobody" * nobody(r)  # how far it is and no more: who works on it stands in the tip and in the list
    who = f"   {', '.join(holders(r))}" if how in ("works", "left") and len(living()) > 1 else ""
    now_ = LEFT if to_check(r) else next((words for words, one in steps_(r) if one != "done"), "") if how in ("works", "left") else ""
    due = due_(r) if how == "works" else ""
    rows.append((how, name_(r), far, f"ended {r['id']}", [(f"{now_}   " * bool(now_), ""), (f"done about {due}   " if due else "", ""), (short(flat(r.get("result") or r.get("why") or " … and: ".join(quotes(r))), 300), "dim" if now_ else ""), (f"   {has_(r)}" * bool(has_(r)), "dim"), (who, "dim")], steps_(r), due))
  return sorted(rows, key=lambda r: STANDS.index(r[0]))

def at_rest():
  """Whether no agent works, for two seconds at least, since nothing runs for a moment between two steps."""
  if any(a.kind == "reply" or a.kind != "ask" and not show("hides", a) for a in running()): seen_.rested = 0; return False
  seen_.rested = seen_.rested or me.now
  if (left := seen_.rested + 2 - me.now) > 0: again(left)
  return left <= 0

def why_rest():
  """Why no agent works, as pieces: whose answer is awaited, who is paused or cannot go on, that all of them rest, or that all is done. Nothing while one works, or where nobody asked for anything."""
  rows = asked_for()
  if not rows or not at_rest(): return []
  if n := len(questions()): return [("Waiting for your answer" + f" to {n} questions" * (n > 1), "warn")]
  open_ = any(r[0] in ("works", "left", "asks") for r in rows)
  if open_ and (held_ := [(name, states(name)[0][0]["state"]) for name in living() if states(name)]):
    return [(f"{held_[0][0]} " + ("cannot go on" if held_[0][1] == "stuck" else f"is {held_[0][1]}") if len(held_) == 1 else f"{len(held_)} agents are held", "warn", f"agent {held_[0][0]}")]
  return [("Nobody works" if open_ else "All is done", "warn" if open_ else "dim", "work wishes")]

@wrap("work")
def work(below, wide, most):
  """The list with its head: what waits for his look stands first, and past its height it scrolls."""
  all_ = rows = asked_for()
  if not rows: return below
  most, new = min(5, max(1, most)), [r for r in rows if r[0] == "look"]
  if len(new) > 3 and most > 3:  # many that wait for his look hide nothing that is in work
    rows = [*(r for r in rows if r[0] == "asks"), *new[:2], *(r for r in rows if r[0] not in ("asks", "look"))]
  seen_.first = max(0, min(seen_.first, len(rows) - most))
  count = lambda *those: sum(r[0] in those for r in all_)
  told = [(f"  {n} {word}", look_) for n, word, look_ in ((count("asks"), "asks you" if count("asks") == 1 else "ask you", "warn"), (count("look"), "to review", ""), (count("works", "left"), "open", "faint")) if n][:3 if wide >= 34 else 1]
  sign = lambda how: {"asks": icon("asks"), "look": icon("new"), "done": icon("done")}.get(how, "  ")
  def whole_(r):
    """His words up to the last whole one that fits: half a word at the end says nothing."""
    room = wide - 2 - (len(r[2]) + 2 if r[2] else 0)
    return r[1] if len(r[1]) <= room or not me.beside else (r[1][:room - 1].rpartition(" ")[0].rstrip(" ,;:") or r[1][:room - 2]) + " …"
  one = lambda r: text((whole_(r), "" if r[0] in ("asks", "look", "works") else "dim"), lead=sign(r[0]), right=(f"  {r[2]}" if r[2] else "", "faint"), cut=True, on=f"work {r[3]}")
  under = ["done" if r[0] == "done" else "more open" for r in rows[seen_.first + most:]]
  head = text(("Wishes", "dim"), *told, cut=True, on="work wishes")
  why, shown = why_rest(), []
  room_ = 9 - min(len(rows), most) if most > 3 else 0  # steps of what is in work stand below it while the list is short, else that of now
  for r in rows[seen_.first:seen_.first + most]:
    shown.append(one(r))
    steps = [s for s in r[5] if s[1] != "done" or len(r[5]) <= room_] if r[0] == "works" else []
    steps = steps if len(steps) <= room_ else steps[:min(1, room_)]
    room_ -= len(steps)
    shown += [text((words, "" if how == "works" else "dim"), lead=["  ", {"done": icon("done"), "works": ("› ", "dim")}.get(how, "  ")], right=(f"  all done ~{r[6]}" if r[6] and not n and wide >= 36 else "", "faint"), cut=True, on=f"work {r[3]}") for n, (words, how) in enumerate(steps)]
  return column(head, *[text(*why, lead="  ", cut=True)] * bool(why), *shown, *[text(icon("more") if under else "", (", ".join(f"{under.count(one)} {one}" for one in dict.fromkeys(under)), "faint"), lead="  ", cut=True)] * (len(rows) > most > 1), *[below] * bool(below))

@wheel("work")
def _(rows): seen_.first += 1 if rows > 0 else -1
@click("work")
def _(what): pressed(what)
@tip("work")
def _(what): return next((r[4] for r in asked_for() if r[3] == what), [("click to open the list", "faint")])

@wrap("counts")
def waits_(below):
  """What waits for his look, or how much of what he asked for is open. A press opens the list. A wide window has room for both, and one whose side shows the list needs neither."""
  if Wishes.shown() or me.beside: return below
  n, new = len(of("open")), len(to_look())
  far = next((r for r in sorted(of("open"), key=lambda r: -r.get("changed", 0)) if r.get("steps") and view.agent in holders(r)), None)
  told = [(f"{new} to review", "", "wishes")] * bool(new) + ([(f"{short(name_(far), 20)}  {far_(far)}", "faint", f"ended {far['id']}")] if far else []) + [(many(n, "wish") if n == 1 else f"{n} wishes", "faint", "wishes")] * bool(n)
  told = told[:1] if me.width < 90 else told
  return [*(below or []), *[("   ", "")] * bool(below and told), *[x for one in told for x in (("   ", ""), one)][1:]]

@wrap("talk")
def became(node, i):
  """Before the time of what a person said stands what became of it: how much of it is done, was dropped or holds from now on, and of a report also what is open or refused."""
  if getattr(i, "plain", False) and (m := re.fullmatch(r"/progress id=(\w+) (\[.*\])", i.text)) and (r := of_id(m[1])):
    return column("", text(("Changed the steps  ", "dim"), (short(name_(r), 30), ""), (f"  {', then '.join(ast.literal_eval(m[2]))}", "dim"), left=2, cut=True, on=f"ended {m[1]}"))  # he changed them by a press, and wrote no such line
  if i.who[:1] != "@" or getattr(i, "plain", False): return node
  rows = those()
  if i.key not in own.under: own.under[i.key] = [r["state"] for r in rows if (r["state"] != "open" or r.get("report")) and r["who"] == i.who and (says(i, r) or handed(i, r))]
  if not own.under[i.key]: return node
  words = {"open": "open", "done": "done", "dropped": "dropped", "refused": "refused", "rule": "holds always"}
  return headed(node, [one for s in words if (n := own.under[i.key].count(s)) for one in ((*icon(SIGNS[s][0], "faint"), "wishes"), (f"{n if n > 1 else ''}{(' ' * (n > 1) + words[s]) * (me.width >= 80)}  ", "faint", "wishes"))]) or node

# A number such as wish3 is for commands and between agents: a person reads the title there, and a press opens it.

NUMBER = re.compile(r"(?<![\w=/])wish\d+\b")
def called(m): return short(name_(r), 48) if (r := of_id(m[0])) else m[0]
@widget("by name")
def _(said): return re.sub(NUMBER.pattern + "(?=[^`…])", called, said) if "wish" in said else said  # one at the end can still grow

def titled_(x):
  """A node of a message with the titles in it. What stands on a plate, as a block of code, stays as it was written, and so does a command. A cell of a table has no room for more than the number."""
  if not isinstance(x, list) or len(x) < 3 or isinstance(x[1], dict) and "fill" in x[1]: return x
  if x[0] != "t": return [*x[:2], *([titled_(y) if y[:1] not in ([], [[]]) and isinstance(y[0], str) else [*map(titled_, y)] for y in x[2:]])]
  made_ = []
  for one in x[2]:
    said, look_, at = one[0], one[1] or "", 0
    for m in NUMBER.finditer(said) if len(one) < 3 and ("code" not in look_ or NUMBER.fullmatch(said)) else ():
      if of_id(m[0]): made_ += [[said[at:m.start()], look_], [called(m) if "w" not in x[1] else m[0], look_ if "code" in look_ else f"{look_} code".strip(), f"ended {m[0]}"]]; at = m.end()
    made_.append([said[at:], *one[1:]])
  return [*x[:2], [one for one in made_ if one[0]] or x[2], *x[3:]]
@wrap("talk")
def _(node, i):
  if not node or i.who[:1] in ("@", ""): return node
  if not hasattr(i, "numbers"): i.numbers = bool(NUMBER.search(i.text))
  return titled_(node) if i.numbers else node

def headed(node, said):
  """A copy of a message with these pieces before what stands at the end of its first row, or None where nothing stands."""
  if node[:1] == ["t"] and isinstance(node[1], dict) and node[1].get("right"): return [node[0], {**node[1], "right": [*pieces(said), *pieces(node[1]["right"])]}, *node[2:]]
  return next(([*node[:n], got, *node[n + 1:]] for n, one in enumerate(node) if isinstance(one, list) and one and (got := headed(one, said))), None)

# What ended is told once in the talk, at the moment when it happened, or together when he comes back.

ends = state("ends of wishes", placed=None, looked=[], on="", new=[], whole="")  # of each end where it stands on the page of each agent, with which others, and whether he saw it. One that is older than this window has no place. on is the chosen wish of the list, and new what waited for his look when he opened it

def doers(r): return r.get("with") or [r.get("by") or r["agent"]]

def news():
  """Each wish that ended or opened again, by its name and that time. What a person did himself is none to him, but for what he took back."""
  return {f"{r['id']} {r['ended']}": r for r in those() if r.get("ended") and r["state"] != "rule" and (r["state"] == "dropped" or r.get("by", "")[:1] != "@")}

def spot(page, at):
  """The time that puts a line above what still lives at the end of that page, an answer that is written or a program that runs, so that this stays last."""
  runs, place = {a.name for a in running(page)}, at
  for i in reversed(every):
    if i.agent != page or i.at > at: continue
    if i.sort != "program" or not runs & {i.call.name, *(a.name for a in programs.get((page, i.call.name), ()))}: break
    place = i.at - 1e-6
  return place

@on("focused")
def back(value):
  if value: own.since = me.now

@on("drawn")
def comes(*_):
  """Give each end its place, once: at its own time while he looks, and at the end of the talk when he comes back. Nothing is placed while he looks elsewhere."""
  if not me.whole or own.wrong or not any(own.text or ()): return
  if me.focused and (known := [k for k, at in own.drew.items() if me.now - at >= 2]):
    for k in known: del own.drew[k]
    ends.placed = {k: {**v, "seen": True} if k in known else v for k, v in ends.placed.items()}
    again(0)
  now_ = own.text, me.focused, view.agent, items[0].key if items else "", len(agents)
  if own.at == now_: return
  own.at, all_ = now_, news()
  if ends.placed is None: ends.placed = {k: {} for k, r in all_.items() if r["ended"] < int(me.began)}  # the first look can come after the first end, and that one is told in whole seconds
  if me.focused and items and (new := [k for k in all_ if k not in ends.placed]):
    late = [k for k in new if all_[k]["ended"] < (own.since or me.began) - 2]
    placed = {k: {"at": {page: spot(page, me.now if k in late else min(me.now, all_[k]["ended"] + 1)) for page in {me.first, *doers(all_[k])} if page in agents}, "with": f"back {int(me.now)}" if k in late and len(late) > 1 else f"report {all_[k]['report']} {all_[k]['ended']}" if all_[k]["state"] == "refused" else k, "seen": False} for k in new}
    ends.placed = {k: v for k, v in {**ends.placed, **placed}.items() if k in all_}
  groups = {}
  for k, v in ends.placed.items():
    if k in all_ and view.agent in v.get("at", {}): groups.setdefault((v["with"], v["at"][view.agent]), []).append(k)
  for (which, at), keys in groups.items():
    key = f"ended {which} {view.agent}"
    if key in own.put or items and at < items[0].at and behind(): continue
    own.put.add(key)
    put("ended", at, key, who="", ends=[(k, all_[k]) for k in keys], text="\n".join(f"{all_[k]['words']}\n{all_[k].get('result', '')}" for k in keys))
    again(0)

@widget("ended")
def tells(i):
  """What ended, in his words, with what he can try now, who did it and when. What is open again comes first, then the newest."""
  # What opened or ended again since is told there, so one wish never stands twice.
  those_, rows = sorted((one for one in i.ends if (of_id(one[1]["id"]) or one[1]).get("ended", 0) <= one[1]["ended"]), key=lambda one: (one[1]["state"] != "open", -one[1]["ended"])), []
  if not those_: return None
  # The large results stand first and whole. Small ones beside them, or more than four, are one row with their count.
  heavy = lambda r: r["state"] == "open" or bool(r.get("steps")) or len(flat(r.get("result") or "")) > 100
  large, small = ([one for one in those_ if heavy(one[1]) == how] for how in (True, False))
  shown, folded = ([*large, *small], []) if len(those_) < 4 + (not large) else ((large or small)[:4], [*(large[4:] or ()), *(small if large else small[4:])])
  names = {k: short(", ".join(doers(r)), 20) for k, r in shown}
  wide = max(map(len, names.values())) if me.width >= 80 and any(name != me.first for name in names.values()) else 0  # one agent alone needs no name
  report = {r.get("report") if r["state"] == "refused" else None for _, r in those_}
  if len(report) == 1 and None not in report: rows.append(text((f"Of {(name := report.pop()).rpartition('/')[2]}: ", "dim"), (tally(name), ""), cut=True, on="wishes"))
  elif len(those_) > 1: rows.append(text(("While you were away", "dim"), cut=True))
  for k, r in shown:
    on, said = f"ended {r['id']}", inline(flat(r["words"]), "dim")
    right = [("  ", ""), (f"{names[k]:<{wide}}  " * bool(wide), "faint"), (clock(r["ended"]), "faint")]
    if r["state"] == "dropped": rows.append(text(("Dropped: ", "dim"), *said, lead="  ", right=right, cut=True, on=on)); continue
    if r["state"] == "refused": rows += [text(("Refused: ", "dim"), *said, lead="  ", right=right, cut=True, on=on), text(*inline(flat(r.get("why", ""))), lead="  ", most=2, measure=READS, on=on)]; continue
    now_ = of_id(r["id"]) or r
    fresh_ = not (ends.placed or {}).get(k, {}).get("seen", True)
    if fresh_ and me.focused: own.drew.setdefault(k, me.now); again(2)
    rows.append(text(*said, lead=icon("todo" if r["state"] == "open" else "new" if fresh_ else "done"), right=right, cut=True, on=on))
    what = f"Reopened: {short(r.get('why') or 'it does not hold', 200)}" if r["state"] == "open" else flat(r.get("result", ""))
    if r["state"] == "done" and now_.get("unused"): what = f"{has_(now_)}. {what}"
    if what: rows.append(text(*inline(what), lead="  ", most=2, measure=READS, on=on))
  if folded: rows.append(text((f"{len(folded)} more  ", ""), (", ".join(name_(r) for _, r in folded), "dim"), lead="  ", right=("  all that you asked for", "faint"), cut=True, on="wishes"))
  # A program that runs or fell is a plate, which alone brings no empty row above it.
  next_ = next((items[n + 1] for n in range(len(items) - 1) if items[n] is i), None)
  plate_ = next_ and next_.sort == "program" and next_.key not in state("folds") and getattr(next_, "how", "shut" if next_.call.end else "short") != "shut"
  return column("", box(column(*rows), edge="none", left=2, inset=2), *[""] * bool(plate_))

def of_id(id): return next((r for r in those() if r["id"] == id), None)
@widget("titled")
def _(name): return (f"“{short(r['title'], 36)}”" if r.get("title") else "") if (r := of_id(name)) else None  # a piece of his words names nothing

@click("ended")
def _(id): open_list(id)
@tip("ended")
def _(id): return [(f"{when(r['at'])}  " if r.get("at") else "", "dim"), (short(flat(" … and: ".join(quotes(r))), 400), ""), ("   click to see it in the list", "faint")] if (r := of_id(id)) else []
@menu("ended")
def _(id):
  r = of_id(id)
  return [[flat(r["words"]), None], ["show it in the list", lambda: pressed(f"ended {id}")], ["copy it", lambda: copy("\n".join([*quotes(r), r.get("result", "")]).strip())]] + [["reopen it", lambda: send(command=f"/reopen_wish {id}", to=me.first)]] * (r["state"] != "open") if r else []

def order_():
  """What waited for his look when he opened the list, then what is open, what holds always, and what is over. No row moves while he reads."""
  new = [r for id in ends.new for r in those() if r["id"] == id and r["state"] in ("done", "refused")]
  return new + of("open") + of("rule") + [r for state in ("done", "refused", "dropped") for r in of(state)[::-1] if r not in new]

def day_(at): return clock(at) if at else ""

def at_(rows): return next((n for n, r in enumerate(rows) if r["id"] == ends.on), 0)

class Wishes(View):
  """What he asked for, in his words. The chosen one tells all that is known of it."""
  def sheet(self):
    rows = order_()
    if not rows: return sheet("Wishes", text("No wishes yet"), text(("What you ask for appears here in your own words, and stays until a check proves it done. Type /wish and your words to add one.", "dim"), measure=READS))
    pick = at_(rows)
    r = one = rows[pick]
    def line(r):
      on, (sign, look_) = r is one, SIGNS[r["state"]]
      if r["id"] in ends.new and f"{r['id']} {r.get('ended')}" not in ends.looked: sign, look_ = "new", ""
      how = day_(r.get("ended")) if r["state"] in ("done", "dropped", "refused") else ""
      return text(*inline(flat(r["words"]), "bold" if on else "faint" if r["state"] in ("dropped", "refused") else ""), lead=icon(sign, look_), right=has(r) if r["state"] == "open" else (f"  {how}" * bool(how), "" if on else "faint"), cut=not on, most=8, fill="mark" if on else "", on=f"wish {r['id']}")
    whole, over_ = ends.whole == r["id"], r["state"] in ("done", "refused", "dropped")
    shown = [text(*inline(short(flat(words), 2000 if whole else 120), "dim"), lead=("  and ", "faint")) for words in (quotes(r)[1:] if whole else quotes(r)[1:][-2:])]
    if r["state"] == "done" and r.get("result"): shown.append(text(*inline(short(flat(r["result"]), 2000 if whole else 360)), lead="  "))
    if due := due_(r): shown.append(text((f"done about {due}", ""), (", by the time that its steps took so far", "faint"), lead="  "))
    shown += [text((words, "" if how == "works" else "dim"), lead=["  ", {"done": icon("done"), "works": ("› ", "dim")}.get(how, "  ")], cut=True, on=f"step {r['id']} {n}" if how == "left" and r["state"] == "open" else None) for n, (words, how) in enumerate(steps_(r))]
    if to_check(r): shown.append(text(LEFT, lead="  "))
    if r["state"] == "open": shown.append(text((f"until {short(r.get('until', ''), 60)} ends well, " * bool(r.get("until")) + ", ".join(f"{name} {does_(name, r)}" for name in holders(r)) + f", and it begins after {r.get('after')}" * bool(r.get("after")), "dim"), lead="  "))
    if r["state"] == "open" and (far := round_(r)): shown.append(text((f"{far[0]}, {far[1]}", ""), (f"  {far[2]}", "dim"), lead="  "))
    if r.get("why"): shown.append(text((short(r["why"], 2000 if whole else 240), "warn"), lead="  "))
    stood = f"{'Proved' if r.get('saw') else 'Done'} {day_(r.get('ended'))}{f', {inner}' if (inner := has_(r).lower()) else ''}   " if r["state"] == "done" else ""
    shown.append(text((f"{stood}Asked {day_(r.get('at'))}", "dim"), icon(" open" if whole else " folded"), lead="  ", on=f"proof {r['id']}"))
    if whole:
      shown.append(text((f"{r['id']}, {r['who'].strip('@')} to {r['agent']}{', done by ' * bool(over_ and r.get('with'))}{' and '.join(r.get('with', [])) * over_}{', from ' * bool(r.get('source'))}", "faint"), (r.get("source", ""), "dim" if r.get("writer") else "faint", f"link {r['source']}" if r.get("writer") else None), (f": {tally(r['report'])}" * bool(r.get("source")) if r.get("report") else "", "faint"), lead="  "))
      if r.get("saw"): shown.append(text(("proof ", "faint"), (r.get("proof") or "", "code"), (f"  {short(r['saw'], 160)}", "dim"), (f"  {day_(r.get('changed'))}", "faint"), lead="  "))
    tall = lambda node: 1 if node[1].get("cut") else -(-sum(len(piece[0]) for piece in node[2]) // max(20, me.width - 12 - 2 * edge())) or 1
    room, new, lines, group = me.height - 13, to_look(), [], None  # each wish counts once: what he has opened is no more to review
    lo = max(0, min(pick - max(3, room - 3 - sum(map(tall, [line(one), *shown]))) // 2, len(rows) - room))
    kind = lambda r: "To review" if r["id"] in ends.new and r["state"] in ("done", "refused") else HEADS[r["state"]]
    for n, r in enumerate(rows[lo:], lo):
      made = [line(r), *(shown if r is one else [])]
      if kind(r) != group:
        group = kind(r)
        made = [*[""] * bool(lines), text((group, "dim"), (f"  {len(new) if group == 'To review' else sum(kind(o) == group for o in rows)}", "faint")), *made]
      elif n == pick + 1: made = ["", *made]  # air between what he reads and the rows below it
      room -= sum(1 if type(node) is str else tall(node) for node in made)
      if n > pick and room < 0: break
      lines += made
    return sheet("Wishes", *lines, under=text(icon("more"), (f"{len(rows) - n} more", "faint")) if room < 0 else "")
  def move(self, by):
    if rows := order_(): ends.on = rows[max(0, min(at_(rows) + by, len(rows) - 1))]["id"]
    chosen()
  def keys(self):
    if not (rows := order_()): return []
    r = rows[at_(rows)]
    return [*[MOVES] * (len(rows) > 1), ("enter", "change it" if r["state"] in ("open", "rule") else "reopen it", lambda: decide(r)), ("o", "less" if ends.whole == r["id"] else "proof" if r.get("saw") else "more", lambda: unfolds(r["id"])), *[("s", "change its steps", lambda: pick_step(r))] * bool(coming(r)), ("p", "run all checks again", check_all)]

def unfolds(id): ends.whole = "" if ends.whole == id else id
click("proof")(unfolds)
@tip("proof")
def _(id): return [("click to show less" if ends.whole == id else "click to show who asked, who did it and what proved it", "faint")]

def check_all(): send(command="/prove_wish", to=me.first); notice("running all checks again", "dim", 4)

async def decide(r):
  """Ask what to do with one wish, and say it as the command that an agent has too."""
  can = {"It is done": "/prove_wish", "Drop it": "/drop_wish"} if r["state"] in ("open", "rule") else {"Reopen it": "/reopen_wish"}
  if r["state"] == "rule": can = {"Drop it": "/drop_wish"}
  got = await choose(short(flat(r["words"]), 60), [*can, "Cancel"])
  if got in can: send(command=f"{can[got]} {r['id']}", to=r["agent"] if r["agent"] in agents else me.first)

def coming(r):
  """The numbers of the steps that have not come yet, which are his to change."""
  return [n for n, (_, how) in enumerate(steps_(r)) if how == "left"] if r["state"] == "open" else []

async def pick_step(r):
  words = [short(one, 80) for one in r["steps"]]
  those_ = {words[n] if words.count(words[n]) == 1 else f"{words[n]}, step {n + 1}": n for n in coming(r)}
  got = await choose("Which step?", [*those_])
  if got in those_: await replan(r, those_[got])

async def replan(r, n):
  """Change, move or drop a step, and say it as the command that an agent has too. Who works on it reads that before its next step."""
  words, those_ = r["steps"][n], coming(r)
  got = await choose(short(words, 80), ["Change it", *["Do it sooner"] * (n - 1 in those_), *["Do it later"] * (n + 1 in those_), "Add a step after it", *["Drop it"] * (len(r["steps"]) > 1), "Cancel"])
  if got in (None, "Cancel"): return
  writes = got in ("Change it", "Add a step after it")
  new = flat(await ask("What shall the step say?", words if got == "Change it" else "", True) or "") if writes else ""
  if writes and not new: return
  r = of_id(r["id"]) or r
  steps = [*r["steps"]]
  # The list can have moved while he chose: of two steps with one name his is the nearest, and only what has not come changes places.
  n = min((k for k in coming(r) if steps[k] == words), key=lambda k: abs(k - n), default=None)
  k = None if n is None else n + {"Do it later": 1, "Do it sooner": -1}.get(got, 0)
  if k not in coming(r): return notice("this step has begun, or its agent changed the steps meanwhile", "warn", 8)
  match got:
    case "Change it": steps[n] = new
    case "Add a step after it": steps.insert(n + 1, new)
    case "Drop it": del steps[n]
    case _: steps[n], steps[k] = steps[k], steps[n]
  send(command=f"/progress id={r['id']} {steps!r}", to=next((name for name in holders(r) if name in living()), me.first))

@click("wish")
def _(id):
  if id == ends.on: return decide(of_id(id))
  ends.on = id; chosen()
@click("step")
def _(which):
  id, n = which.split()
  if (r := of_id(id)) and int(n) in coming(r): return replan(r, int(n))
@tip("step")
def _(_): return [("click to change, move or drop this step", "faint")]

def open_list(id=""):
  if not Wishes.shown(): ends.on, ends.new = "", [r["id"] for r in to_look()]; Wishes.open()
  if id: ends.on = id
  chosen()

def chosen():
  """The row that he stands on is open, so he has seen it."""
  if rows := order_(): r = rows[at_(rows)]; ends.on = r["id"]; looks(r)

@command
def wishes():
  """Show what you asked for, in your words: what is open, what holds always, and what was done, with its proof."""
  open_list()

@click("wishes")
def opens(_): open_list()
@tip("wishes")
def _(_): return [("click to open the list", "faint")]

@on("told")
def answered(line, said):
  if Wishes.shown(): notice(said, "", 8)

@complete("open wish")
def _(_): return [[r["id"], short(flat(r["words"]), 100)] for r in reversed(of("open"))]
@complete("wish that is over")
def _(_): return [[r["id"], short(flat(r["words"]), 100)] for r in reversed(those()) if r["state"] in ("done", "dropped", "refused")]
@complete("wish that stands")
def _(_): return [[r["id"], short(flat(r["words"]), 100)] for state in ("open", "rule") for r in reversed(of(state))]

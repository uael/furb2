"""wishes in the window: what a message led to under it once it ended, one quiet line over the input for what is open and stands in no message or in several, and the whole list in /wishes."""
import tomllib
PATH, RULES = ".furb/wishes/list.toml", "$FURB_HOME/wishes/rules.toml"  # as in agent.py
SIGNS = {"open": ("☐", "accent"), "rule": ("∞", "you"), "done": ("✓", "dim"), "dropped": ("✗", "faint")}
own = types.SimpleNamespace(top=None, text=None, rows=[], under={}, pick=0, wrong="", heard=((), False))

def flat(said): return " ".join(said.split())

def paths(): return [(own.top or "") + PATH, RULES]

def quotes(r): return [r["words"], *r.get("also", [])]

def those():
  """The wishes of the file, as it was last seen."""
  link = re.match(r"gitdir: (/.+/)\.git/worktrees/", dict(look(files=[".git"], most=1000)).get(".git", ""))
  if link: own.top = link[1]
  got = dict(look(files=paths()))
  text = [got.get(path, "") for path in paths()]
  if text != own.text:
    own.text, own.under = text, {}
    try: own.rows, own.wrong = [{"state": state, "who": "", "agent": "main", "id": "", **r} for one, state in zip(text, ("open", "rule")) for r in tomllib.loads(one).get("wish", []) if r.get("words")], ""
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
  return below or a.kind in ("write", "files") and any(path.rpartition("/")[0] in str(a.words[0]) for path in (PATH, RULES)) or a.kind == "ask" and any(str(said).startswith("Is this done? ") for said in a.words)

@wrap("program")
def sorts(node, i):
  """A program that only asked whether a wish is done has nothing to show: he saw the question."""
  a = i.call
  return None if a.value and not a.error and not programs.get((a.agent, a.name)) and re.fullmatch(r"\s*(\w+ = )?(await )?prove\([^\n]*\)\s*", str(a.value[0])) else node

def holders(r): return r.get("with") or [r["agent"]]

def works_(name): return name in living() and bool(running(name) or any((name, id) in asked for id in waits.get(name, {})))

def nobody(r):
  """Whether an open wish has nobody: each agent that had it ended or rests. main hears of all that comes back, so what stands with it is not lost."""
  return r["state"] == "open" and not any(name == "main" or works_(name) for name in holders(r))

def has(r):
  """Who has an open wish, at the right of its row."""
  start = f", after {short(r['after'], 30)}" if r.get("after") else ""
  return (f"  nobody{start}  ", "") if nobody(r) else (f"  {', '.join(holders(r))}{start}  ", "dim")

def of(state): return [r for r in those() if r["state"] == state]

def says(i, r): return i.who[:1] == "@" and not getattr(i, "plain", False) and any(all(p.strip() in flat(i.text) for p in re.split(r"…|\.\.\.", flat(words))) for words in quotes(r))

def heard(r):
  """Whether his words for it stand in the room, so that no line has to say them again."""
  if own.heard[0] != (now := (r["id"], own.text, len(items))): own.heard = now, any(says(i, r) for i in items if hasattr(i, "who") and hasattr(i, "text"))
  return own.heard[1]

@wrap("requests")
def line(below):
  """What is open, over the input, when it is more than his last words above it say. A click opens the list."""
  open_ = of("open")
  if own.wrong: return column(below, text((own.wrong, "bad"), lead=" ", most=3))
  if not open_ or panel in dialogs or len(open_) == 1 and heard(open_[0]): return below
  alone = sum(map(nobody, open_)) if me.width >= 80 else 0
  return column(below, "", text((f"{len(open_)} open" + f", {alone} with nobody" * bool(alone) + "  ", "dim"), *inline(flat(open_[-1]["words"]), "faint"), lead=("  ☐ ", "accent"), right=("/wishes  ", "faint"), cut=True, on="wishes"))

@wrap("talk")
def became(node, i):
  """Under what a person said stands what became of it: what is done, was dropped or holds from now on. What is open is there in his own words already."""
  if i.who[:1] != "@" or getattr(i, "plain", False): return node
  rows = those()
  if i.key not in own.under: own.under[i.key] = [r for r in rows if r["state"] != "open" and r["who"] == i.who and says(i, r)]
  if not own.under[i.key]: return node
  return column(node, *[text(*inline(flat(r["words"]), "faint" if r["state"] in ("done", "dropped") else "dim"), lead=["  ", (SIGNS[r["state"]][0] + " ", SIGNS[r["state"]][1])], cut=True, on="wishes") for r in own.under[i.key]])

def order_(): return of("open") + of("rule") + of("done")[::-1] + of("dropped")[::-1]

def when(at): return time.strftime("%d %b %H:%M", time.localtime(at + me.offset)) if at else ""

@wrap("room")
def whole(room):
  if panel not in dialogs: return room
  rows = order_()
  if not rows: return middle(column(text(("Nothing is on the list.", "bold")), "", text(("What you ask for comes here in your own words, and stays until a proof ends it. /wish and your words put it here yourself.", "dim"))))
  own.pick %= len(rows)
  high = max(3, me.height - 14)
  lo = max(0, min(own.pick - high // 2, len(rows) - high))
  shown = []
  for n, r in enumerate(rows[lo:lo + high], lo):
    on, (sign, look_) = n == own.pick, SIGNS[r["state"]]
    how = r.get("proof") or r.get("saw") or ""
    shown.append(text(*inline(flat(r["words"]), "bold" if on else "faint" if r["state"] == "dropped" else ""), lead=(f" {sign} ", look_), right=has(r) if r["state"] == "open" else ("" if on else short(how, 40) + "  ", "faint"), cut=not on, most=8, fill="mark" if on else "", on=f"wish {n}"))
    if not on: continue
    shown += [text(*inline(flat(words), "dim"), lead=("   and ", "faint"), most=4) for words in quotes(r)[1:]]
    shown.append(text((f"{r['id']}, {r['who'].strip('@')} to {r['agent']}, {when(r.get('at'))}{', done by ' * bool(r['state'] == 'done' and r.get('with'))}{' and '.join(r.get('with', [])) * (r['state'] == 'done')}{', from ' * bool(r.get('source'))}{r.get('source', '')}", "faint"), lead="   "))
    if r["state"] == "open": shown.append(text((", ".join(f"{name} {'works on it' if works_(name) else 'rests' if name in living() else 'has ended'}" for name in holders(r)) + f", and it begins after {r.get('after')}" * bool(r.get("after")) + f", until {short(r.get('until', ''), 60)} ends well" * bool(r.get("until")), "dim"), lead="   ", most=2))
    if r.get("saw"): shown.append(text(("proof ", "faint"), (r.get("proof") or "", "code"), (f"  {short(r['saw'], 160)}", "dim"), (f"  {when(r.get('changed'))}", "faint"), lead="   ", most=4))
    if r.get("why"): shown.append(text((r["why"], "warn"), lead="   ", most=4))
  return column(paged(column(text(("Wishes  ", "bold"), ("  ".join(many(len(of(s)), s) if s == "rule" else f"{len(of(s))} {s}" for s in SIGNS if of(s)), "dim"), right=(f"{own.pick + 1} of {len(rows)}  ", "faint"), lead="  ", cut=True), "", *shown)), middle(""))

@wrap("input")
def typed(box): return None if panel in dialogs and dialogs[-1] is panel else box

@wrap("foot")
def keys(foot):
  if panel not in dialogs: return foot
  return hints(*[("enter", "ends, drops or opens it again", "enter"), ("p", "runs each proof again", "")] * bool(order_()), ("esc", "closes the list", "esc"))

async def decide(r):
  """Ask what to do with one wish, and say it as the command that an agent has too."""
  can = {"It is done, I say so": "/prove", "Drop it": "/drop"} if r["state"] in ("open", "rule") else {"Open it again": "/reopen"}
  if r["state"] == "rule": can = {"Drop it": "/drop"}
  got = await choose(short(flat(r["words"]), 60), [*can, "Leave it"])
  if got in can: send(command=f"{can[got]} {r['id']}", to=r["agent"] if r["agent"] in agents else "main")

def panel(name, *x):
  """The keys while the list is open."""
  rows = order_()
  match name:
    case "esc" | "ctrl+c" | "q": dialogs.remove(panel)
    case "up" | "wheelup": own.pick -= 1
    case "down" | "wheeldown": own.pick += 1
    case "pageup" | "pagedown": own.pick = min(max(own.pick + (10 if name == "pagedown" else -10), 0), max(len(rows) - 1, 0))
    case "type" if x[0] == "p": send(command="/prove", to="main"); notice("each proof runs again", "dim", 4)
    case "enter" if rows: return decide(rows[own.pick % len(rows)])
    case "click" if x[0].startswith("wish "):
      n = int(x[0][5:])
      if n == own.pick and rows: return decide(rows[n % len(rows)])
      own.pick = n

def open_list():
  if panel not in dialogs: own.pick = 0; dialogs.append(panel)

@command
def wishes():
  """Show what you asked for, in your words: what is open, what holds always, and what was done, with its proof."""
  open_list()

@click("wishes")
def opens(_): open_list()
@tip("wishes")
def _(_): return [("press opens the list", "faint")]

@on("told")
def answered(line, said):
  if panel in dialogs: notice(said, "", 8)

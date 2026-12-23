"""wishes in the window: the open ones in one line over the input, what became of each message under it, and the whole list in /wishes."""
import tomllib
PATH, RULES = ".furb/wishes/list.toml", "$FURB_HOME/wishes/rules.toml"  # as in agent.py
SIGNS = {"open": ("☐", "accent"), "rule": ("∞", "you"), "done": ("✓", "good"), "dropped": ("✗", "faint")}
own = types.SimpleNamespace(top=None, text=None, rows=[], under={}, pick=0, wrong="")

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
def housekeeping(below, a): return below or a.kind in ("write", "files") and any(path.rpartition("/")[0] in str(a.words[0]) for path in (PATH, RULES))

def of(state): return [r for r in those() if r["state"] == state]

@wrap("requests")
def line(below):
  """What is open, over the input. A click opens the list."""
  open_, rules, done = of("open"), of("rule"), of("done")
  if own.wrong: return column(below, text((own.wrong, "bad"), lead=" ", most=3))
  if not open_ and not rules or panel in dialogs: return below
  count = [(f"{len(open_)} open", "accent")] * bool(open_) + [("  " * bool(open_) + many(len(rules), "rule"), "dim")] * bool(rules) + [(f"  {len(done)} done", "good")] * bool(done)
  return column(below, "", text(*count, (f"  {flat(open_[-1]['words'])}" if open_ else "", "faint"), lead=("  ☐ ", "accent") if open_ else ("  ∞ ", "you"), right=("/wishes  ", "faint"), cut=True, on="wishes"))

@wrap("talk")
def became(node, i):
  """Under what a person said stands what became of it."""
  if i.who[:1] != "@" or getattr(i, "plain", False): return node
  rows = those()
  if i.key not in own.under:
    said = flat(i.text)
    own.under[i.key] = [r for r in rows if r["who"] == i.who and any(all(p.strip() in said for p in re.split(r"…|\.\.\.", flat(words))) for words in quotes(r))]
  if not own.under[i.key]: return node
  return column(node, *[text((f"{r['id']} ", "faint"), (flat(r["words"]), "faint" if r["state"] in ("done", "dropped") else "dim"), lead=["  ", (SIGNS[r["state"]][0] + " ", SIGNS[r["state"]][1])], cut=True, on="wishes") for r in own.under[i.key]])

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
    shown.append(text((flat(r["words"]), "bold" if on else "faint" if r["state"] == "dropped" else ""), lead=(f" {sign} ", look_), right=[("" if on else short(how, 40) + "  ", "faint"), (r["id"] + " ", "dim")], cut=not on, most=8, fill="mark" if on else "", on=f"wish {n}"))
    if not on: continue
    shown += [text((flat(words), "dim"), lead=("   and ", "faint"), most=4) for words in quotes(r)[1:]]
    shown.append(text((f"{r['who'].strip('@')} to {r['agent']}, {when(r.get('at'))}{', from ' * bool(r.get('source'))}{r.get('source', '')}", "faint"), lead="   "))
    if r.get("saw"): shown.append(text(("proof ", "faint"), (r.get("proof") or "", "code"), (f"  {short(r['saw'], 160)}", "dim"), (f"  {when(r.get('changed'))}", "faint"), lead="   ", most=4))
    if r.get("why"): shown.append(text((r["why"], "warn"), lead="   ", most=4))
  return column(paged(column(text(("Wishes  ", "bold accent"), ("  ".join(many(len(of(s)), s) if s == "rule" else f"{len(of(s))} {s}" for s in SIGNS if of(s)), "dim"), right=(f"{own.pick + 1} of {len(rows)}  ", "faint"), lead="  ", cut=True), "", *shown)), middle(""))

@wrap("input")
def typed(box): return None if panel in dialogs and dialogs[-1] is panel else box

@wrap("foot")
def keys(foot):
  if panel not in dialogs: return foot
  return text(("enter", "dim"), (" ends, drops or opens it again  ", "faint"), ("p", "dim"), (" runs each proof again  ", "faint"), ("esc", "dim"), (" closes the list", "faint"), lead="  ", cut=True)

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
  if panel in dialogs: notice(said, "good", 8)

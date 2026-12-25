"""mcp in the window: /mcp shows each server of MCP, how it stands, and what a person does about it, such as a sign-in on a page of his browser."""
own = state("mcp", on="", first=0, open=False)
cache = types.SimpleNamespace(key=None, count=None, mine=[], rows={}, note="", pressed={})
DOES = re.compile(r"/mcp\.py'? (states|sign-in|sign-out|anew|tools|last|brought|end|call|about|ask)(?: ('[^']+'|\S+))?(?: ('[^']+'|\S+))?$")
LOOKS = "states", "last", "brought", "end"  # what the kit asks for itself
USES = "call", "about", "ask"  # what an agent does with a server, which says nothing of how it stands

def does(a):
  """What a command asks of a server, and of which one."""
  if not hasattr(a, "mcp"):
    found = DOES.search(a.words[0]) if a.kind == "bash" else None
    a.mcp, a.tool = (found[1], (found[2] or "").strip("'")) if found else None, (found and found[3] or "").strip("'")
  return a.mcp

@on("line")
def _spoken(said):
  """A call stands in the talk by its server and tool with what it was given, and not by the program that brings it."""
  for f in [said["entry"]] if "entry" in said else said.get("past") or said.get("open") or []:
    a = calls.get((f["agent"], f"bash{f['row']}")) if f["said"][0] == "bash" else None
    if not a or not does(a): continue
    what, name = a.mcp
    if what in ("call", "about", "ask"):
      try: given = json.loads(a.words[1]).get("given") or {}
      except ValueError: given = {}  # a long one is cut
      a.words[0] = " ".join([f"{name}.{a.tool}" if what == "call" else f"{name} {what} {a.tool}", *(f"{key}={json.dumps(value, ensure_ascii=False)}" for key, value in given.items())])
    else: a.words[0] = f"/mcp {name}{dict([('sign-in', ' sign_in=yes'), ('sign-out', ' sign_in=no'), ('anew', ' anew=yes')]).get(what, '')}"

def wrote(a): return a.value[1] if a.value else live[a.agent, a.name].text if (a.agent, a.name) in live else ""

def turned_off(): return next((one["value"] for one in me.config["keys"] if one["key"] == "kits.mcp.off"), None) or []

def server(name, where="", state="looks", tools=(), why="", by="", signed=False): return types.SimpleNamespace(name=name, where=where, state=state, tools=[*tools], why=why, by=by, signed=signed, busy=None, no="", page="")

def told():
  """Each server as the last look tells it, and as each sign-in and each new start after that left it. While a look runs, what the one before saw stays until the new word comes."""
  rows = {}
  for a in cache.mine:
    what, name = a.mcp
    if what == "states":
      names = []
      for line in wrote(a).split("\n"):
        try: got = json.loads(line) if line[:1] == "{" else {}
        except ValueError: continue  # it is still being written
        if "note" in got: cache.note = got["note"]
        if "name" not in got: continue
        names += [got["name"]] * (got["name"] not in names)
        if got["state"] != "looks" or got["name"] not in rows: rows[got["name"]] = server(**got)
        rows[got["name"]].busy = a if got["state"] == "looks" and a.end is None else None
      rows = {name: rows[name] for name in [*names, *[one for one in rows if one not in names] * (a.end is None)]}
      continue
    if what in LOOKS or what in USES: continue
    r = rows.setdefault(name, server(name, state="on"))
    r.busy, r.no = a if a.end is None else None, ""
    if a.end is None: r.page = next((row for row in wrote(a).split("\n") if row.startswith("http")), "") if what == "sign-in" else ""; continue
    if a.error or not a.value: r.no = "" if a.error == "stopped" else str(a.error or ""); continue
    code, said = a.value[:2]
    if not code and what == "sign-out": r.state, r.tools, r.signed = "sign-in", [], False
    elif not code: r.state, r.tools, r.why, r.signed = "ready", re.findall(r"(?m)^([\w./-]+)\(", said), "", r.signed or what == "sign-in" and "Claude Code signs you in" not in said
    else:
      why = said.strip().split("\n")[-1].removeprefix(name + ": ")
      if what in ("sign-in", "sign-out"): r.no = why
      else: r.state, r.why = "sign-in" if "wants a sign-in" in why else "failed", why.partition(". It wants a sign-in")[0]
  return rows

def those():
  count = view.agent, len(calls), len(running())
  if count != cache.count: cache.count, cache.mine = count, sorted((a for a in calls.values() if a.agent == view.agent and does(a)), key=lambda a: a.at)
  key = count, *[len(wrote(a)) for a in cache.mine if a.end is None]
  if key != cache.key: cache.key, cache.rows = key, told()
  return [*cache.rows.values()]
def at(rows): return next((n for n, r in enumerate(rows) if r.name == own.on), 0)
def looking(): return any(a.end is None and a.mcp[0] == "states" for a in cache.mine) or pressed("")

def pressed(name):
  """What he asked for a moment ago and the session has not begun yet."""
  what, when = cache.pressed.get(name, ("", -99))
  if me.now - when > 20 or any(a.at > when - 0.5 and a.mcp[1] == name and a.mcp[0] == what for a in cache.mine): return ""
  again(1)
  return what

def stands(r):
  """How a server stands: a word, its ink, a sentence, and what he can do, each as its key, its words and its name."""
  off, asked = ("t", "turn off", "off"), pressed(r.name)
  if r.name in turned_off(): return "off", "faint", "No agent uses it here.", [("enter", "turn on", "on")]
  if r.busy and r.busy.mcp[0] == "sign-in" or asked == "sign-in":
    if not r.page: return "signing in", "accent", "Your browser opens its page.", [("x", "stop", "stop")] * bool(r.busy)
    return "signing in", "accent", "Say yes on the page in your browser. The rest happens by itself.", [("enter", "open the page again", "page"), ("c", "copy its address", "copy"), ("x", "stop", "stop")]
  if r.busy or asked: return "connecting", "accent", "", []
  if r.state == "ready": return many(len(r.tools), "tool"), "dim", ", ".join(r.tools), [("enter", "all its tools", "tools"), ("r", "start again", "anew"), *[("o", "sign out", "out")] * r.signed, off]
  if r.state == "sign-in": return "wants a sign-in", "warn", r.no or "Your browser opens its page. furb keeps what you allow there on this machine alone.", [("enter", "sign in", "in"), ("r", "try again", "anew"), off]
  if r.state == "waits": return "waits for your yes", "warn", f"This folder brings it, so nothing of it runs before you said yes. It would run {r.why}", [("enter", "look at it", "trust")]
  if r.state == "failed": return "does not answer", "bad", r.no or r.why, [("enter", "try again", "anew"), off]
  return "on", "dim", r.no or "It starts when an agent uses it.", [("enter", "connect", "anew"), off]

def place(where):
  """Who names a server, in his words."""
  plugin = re.search(r"the plugin ([^@ ]+)", where)
  if plugin: return f"{'Codex' if where.endswith('of Codex') else 'Claude Code'} plugin {plugin[1]}"
  return {"kits.mcp.servers": "your settings", "~/.claude.json": "Claude Code", "for you alone": "your editor"}.get(where) or ("Codex" if where.startswith("~/.codex") else where.rpartition(" of ")[2])

def one(r, on, wide):
  word, ink, *_ = stands(r)
  sign = (spun(), "accent") if ink == "accent" else ("? ", "warn") if ink == "warn" else ("✗ ", "bad") if ink == "bad" else "  "
  return text((r.name.ljust(wide), "faint" if word == "off" else "bold" if on else ""), "  ", *(shine(word) if ink == "accent" else [(word, ink)]), (f", through {r.by}" if r.by and word[:1].isdigit() else "", "faint"), lead=sign, right=("  " + place(r.where) + "  " if me.width > 70 else "", "faint"), cut=True, fill="mark" if on else "", on=f"mcp {r.name}")

def spun():
  again(0.12)
  return "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"[int(me.now * 10) % 10] + " "

@wrap("room")
def listed(room):
  if panel not in dialogs: return room
  rows = those()
  if not rows and (looking() or not cache.mine): return middle(column(text(*shine("Looking for your servers"))))
  if not rows: return middle(column(text(("No MCP server yet", "bold")), "", text(("Those of Claude Code, of Codex and of this folder stand here by themselves. For another one say what you want, such as: add the MCP server of sentry.", "dim"), measure=READS)))
  here, high = at(rows), max(3, me.height - 16)
  r = rows[here]
  word, ink, said, acts = stands(r)
  if own.open: return column(paged(column(text((r.name + "  ", "bold"), (word, "dim"), lead="  ", right=("  " + place(r.where) + "  ", "faint"), cut=True), "", text(said, most=max(3, me.height - 9), measure=READS))), middle(""))
  own.first = max(0, min(max(own.first, here - high + 1), here, len(rows) - high))
  wants = sum(stands(one)[1] == "warn" for one in rows)
  head = text(("MCP servers  ", "bold"), (str(len(rows)), "dim"), (f"  {wants} wait for you" if wants > 1 else "  1 waits for you" if wants else "", "warn"), lead="  ", right=(f"  {here + 1} of {len(rows)}  " * (len(rows) > high), "faint"), cut=True)
  wide = min(max(len(one.name) for one in rows), max(12, me.width // 3))
  buttons = [piece for _, words, what in acts for piece in ((f" {words} ", "pick", f"domcp {what} {r.name}"), "  ")]
  below = [text((said, "bad" if r.no and said == r.no or ink == "bad" else "dim"), lead="  ", most=3, measure=READS), "", text(*buttons, lead="  ", cut=True)]
  return column(paged(column(head, "", *[one(r, n == here, wide) for n, r in enumerate(rows[own.first:own.first + high], own.first)], "", *below, *["", text((cache.note, "faint"), lead="  ", measure=READS)] * bool(cache.note and me.height > 24))), middle(""))

@wrap("input")
def waits(box):
  if panel not in dialogs: return box
  said = state("draft").text
  return text(("your message waits  ", "faint"), (short(said), "dim"), lead="  ", cut=True) if said else None

@wrap("foot")
def keys(foot):
  if dialogs[-1:] != [panel] or me.tip: return foot
  if own.open: return hints(last=[("esc", "all servers", "esc")])
  rows = those()
  acts = stands(rows[at(rows)])[3] if rows else []
  return hints(*[("↑ ↓", "move", "")] * (len(rows) > 1), *[(key_, words, key_ if key_ == "enter" else f"type {key_}") for key_, words, _ in acts], last=[("esc", "close", "esc")])

def panel(key, *x):
  """The keys while the view is open. esc goes back one step at each press."""
  rows = those()
  if key == "type": key = x[0][:1]
  if key in ("esc", "ctrl+c"):
    if own.open: own.open = False
    else: dialogs.remove(panel)
    return
  if own.open or not rows: return
  if step := {"up": -1, "wheelup": -1, "pageup": -9, "down": 1, "wheeldown": 1, "pagedown": 9}.get(key): own.on = rows[max(0, min(at(rows) + step, len(rows) - 1))].name
  r = rows[at(rows)]
  if what := next((what for key_, _, what in stands(r)[3] if key_ == key), None): return act(what, r)

def tells(name, line, what):
  """Send a word of his about a server. The view says so with the press."""
  cache.pressed[name] = what, me.now
  send(command=f"/mcp {name} {line}".rstrip(), to=view.agent)

def act(what, r):
  off = turned_off()
  match what:
    case "in": tells(r.name, "sign_in=yes", "sign-in")
    case "out": tells(r.name, "sign_in=no", "sign-out")
    case "anew": tells(r.name, "anew=yes", "anew")
    case "stop" if r.busy: send(stop=r.busy.name, to=r.busy.agent)
    case "page": do("open", r.page)
    case "copy": copy(r.page); notice("the address of the page is copied")
    case "tools": own.open = True
    case "trust": order("/config trust")
    case "off": order("/config kits.mcp.off " + json.dumps([*off, r.name], ensure_ascii=False))
    case "on": order("/config kits.mcp.off " + json.dumps([one for one in off if one != r.name], ensure_ascii=False))

@click("domcp")
def _(which):
  what, _, name = which.partition(" ")
  if r := next((r for r in those() if r.name == name), None): own.on = name; return act(what, r)
@click("mcp")
def _(name): own.on = name
@wheel("mcp")
def _(rows): panel("wheelup" if rows < 0 else "wheeldown")
@menu("mcp")
def _(name):
  r = next((r for r in those() if r.name == name), None)
  return [[words, lambda what=what: act(what, r)] for _, words, what in stands(r)[3]] if r else []
@tip("mcp")
def _(name):
  r = next((r for r in those() if r.name == name), None)
  return [(short(stands(r)[2], 160) or "furb connects to it", "dim"), (f"   {place(r.where)}", "faint")] if r else ""

@wrap("hides")
def _(below, a): return below or bool(does(a)) and a.mcp[0] in LOOKS

@command
def mcp(server="", sign_in="", anew=""):
  """List MCP servers and sign in"""
  line = " ".join(f"{name}={value}" for name, value in (("sign_in", sign_in), ("anew", anew)) if value)
  if panel not in dialogs: own.open = False; dialogs.append(panel)
  if server: own.on = server
  if not me.acting: return
  if server and line: return tells(server, line, "sign-out" if sign_in in ("no", "off", "False") else "sign-in" if sign_in else "anew")
  if not looking() and not any(a.mcp[0] == "states" and me.now - a.at < 60 for a in cache.mine): those(); tells("", "", "states")
known_as("mcp", "mcps", "connectors", "servers")

@complete("server")
def _(_): return [[r.name, stands(r)[0]] for r in those()]

@wrap("deeds")
def named(below):
  """What ctrl+p calls it."""
  for one_ in below or []:
    if one_.slash == "/mcp": one_.name = "MCP servers"
  return below

@wrap("turn kinds")
def _(below): return {**below, "mcp": ("Servers", "call", "the servers of MCP that it can use", "Servers of MCP")}

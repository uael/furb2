"""The widgets of furb in its window. Each has a name that a kit can wrap, replace or hide, as window.py says."""

SPIN = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
def spin(): again(0.12); return SPIN[int(me.now * 8) % len(SPIN)]
def clock(at): return time.strftime("%H:%M", time.localtime(at + me.offset))

def mix(one, two, share):
  """A color between two others, so each shade follows the paper of the terminal."""
  a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (one, two))
  return "#" + "".join(f"{round(x + (y - x) * share):02x}" for x, y in zip(a, b))

@widget("theme")
def theme():
  dark = sum(int(me.paper[i:i + 2], 16) for i in (1, 3, 5)) < 384
  ink = "#e6e6ea" if dark else "#1c1c22"
  colors = dict(accent="#e5a35b", you="#7fb4ff", good="#8fce7a", bad="#ff7b85", warn="#e8c062", keyword="#c39bff", string="#9fd08a", number="#f0a06a", call="#7fb4ff", link="#6fc3df") if dark else \
    dict(accent="#b05a00", you="#1f5fbf", good="#2f7d1f", bad="#c02437", warn="#8a6100", keyword="#7a3fc0", string="#3a7d22", number="#b04a10", call="#1f5fbf", link="#0f6f8f")
  return colors | {"dim": mix(me.paper, ink, 0.66 if dark else 0.76), "faint": mix(me.paper, ink, 0.46 if dark else 0.6), "line": mix(me.paper, ink, 0.2), "fill": "on:" + mix(me.paper, ink, 0.07), "mark": "on:" + mix(me.paper, ink, 0.16), "found": f"{me.paper} on:{colors['warn']}", "code": colors["string"], "link": colors["link"] + " under"}

@widget("screen")
def screen():
  return column(show("top"), *[show("settings"), middle("")] if now.form else [show("room")], "", show("requests"), show("runs"), show("questions"), show("notices"), show("list"), show("dialog"), show("input"), show("foot"))

@widget("top")
def top():
  agent = agents.get("main", {})
  right = [("● ", "good"), (agent.get("model", ""), "dim")] if me.linked else [(spin() + " ", "warn"), (me.why or "starting", "warn")]
  here = [p["name"][1:] for p in others() if p["here"]]
  if me.linked and here: right = [("● ", "good"), (short(", ".join(here), 40) + "  ", "you"), *right]
  if me.linked and agent.get("used"): right.append((f"  {agent['used'] / 1000:.0f}k read", "faint"))
  return column(text(("furb ", "bold accent"), (me.folder, "dim"), lead=" ", right=[*right, " "], cut=True), text(("─" * me.width, "line"), cut=True))

# The room.

where = types.SimpleNamespace(at=None, skip=0)  # the last item that is seen and how many of its rows are below, or None at the end

@widget("room")
def room():
  sent = [Item("talk", p["at"], k, who="@" + me.who, text=p["text"], to="", about="", mine=True, got=p["got"]) for k, p in state("sent").items() if p["text"]]
  if not items and not sent and me.first <= 1: return show("welcome")
  if where.at is None: seen, skip = [*items, *sent], 0
  else: seen, skip = items[:where.at + 1], where.skip
  if len(seen) < 2 * me.height: more()
  old = [["old", text(("… older messages are on their way" if me.asking else "… older messages", "faint"), lead="  ")]] if len(seen) < 2 * me.height and me.first > 1 else []
  return feed(old + [[i.key, node] for i in seen[-2 * me.height:] if (node := show(i.sort, i))], skip, seek=now.seek or "")

@on("grown")
def grown(many):
  if where.at is not None: where.at += many
  if now.seek and now.looks: find(1)

def scroll(rows):
  """Move by rows, up when it is above zero."""
  last = len(items) - 1
  if last < 0: return
  if where.at is None: where.at, where.skip = last, 0
  where.skip += rows
  tall = lambda i: me.laid.get(items[i].key, 3)  # what was never drawn has no height yet
  while where.skip >= tall(where.at) and where.at > 0: where.skip -= tall(where.at); where.at -= 1
  while where.skip < 0 and where.at < last: where.at += 1; where.skip += tall(where.at)
  if where.skip <= 0 and where.at == last: where.at, where.skip = None, 0

@on("laid")
def drawn(*_):
  """The top of all stops a scroll."""
  if where.at is not None: where.skip = min(where.skip, me.skip)

@key("pageup")
def _(): scroll(me.height // 2)
@key("pagedown")
def _(): scroll(-(me.height // 2))
@key("wheelup")
def _(): scroll(3)
@key("wheeldown")
def _(): scroll(-3)
@key("ctrl+end")
def _(): where.at, where.skip = None, 0

@widget("welcome")
def welcome():
  model = agents.get("main", {}).get("model") or ""
  shut = next((f"{model} is not ready. {m['why']}" for m in look(models=True) if fnmatch.fnmatch(model, m["name"]) and not m["ready"]), "")
  return middle(column(text(("furb", "bold accent")), "", text((shut, "bad")) if shut else None, text("Say what you want done, and press enter."), text(("What you start goes on when you close this window.", "dim"))), align=True)

@widget("talk")
def talked(i):
  mine = i.who == "@" + me.who or not i.who
  name = me.who if mine else i.who
  got = getattr(i, "got", True)
  mark = [("sending ", "warn"), (spin(), "warn")] if not got else [("✓ received", "good")] if hasattr(i, "got") else [(clock(i.at), "faint")]
  to = [(f" to {i.to}", "dim")] if i.to and i.to != "@" + me.who else []
  about = [(f" about {i.about}", "dim")] if i.about else []
  head = text((name, "bold you" if i.who[:1] == "@" or mine else "bold accent"), *to, *about, right=mark, cut=True)
  if getattr(i, "answers", False): return box(markdown(i.text), edge="bar", style="accent")
  said, rest, wide = i.text, i.text.count("\n") - 11, folds.get(i.key)
  if rest < 30 or i.who[:1] != "@" and not mine: more = None  # what an agent says is there to be read
  else:
    more = text(("show less" if wide else f"… {rest:,} more lines", "dim"), on=f"open {i.key}", cut=True)
    if not wide: said = "\n".join(said.split("\n", 12)[:12])
  body = text((said, "bold")) if getattr(i, "plain", False) else markdown(said)
  return column("", box(column(head, body, more), edge="bar", style="you" if mine else "good" if i.who[:1] == "@" else "accent"))

folds = state("folds")

@widget("hides")
def hides(a):
  """Whether a call is housekeeping, such as a file that a kit keeps for itself, so that nobody needs to see it."""
  return False

@widget("work")
def worked(i):
  """What an agent did between two things that it said: one line once it is over, and each call while it runs or when it is opened."""
  did = [a for a in i.calls if not show("hides", a)]
  if not did: return None
  over = all(a.end is not None for a in did)
  shown = [a for a in did if a.end is not None]  # what still runs stands above the input
  wide = folds.get(i.key, not over)
  bad = sum(raised(a) or bool(a.error) and a.error != "stopped" or a.kind == "bash" and bool(a.value) and a.value[0] != 0 for a in did)
  lasted = max(a.end or me.now for a in did) - i.at
  count = [many(n, w) for k, w in (("reply", "program"), ("bash", "command"), ("read", "read"), ("write", "write"), ("edit", "edit"), ("agent", "agent"), ("ask", "question")) if (n := sum(a.kind == k for a in did))]
  if over and not count: return None
  said = " · ".join(count)
  who = [] if i.agent == "main" else [(i.agent + " ", "dim bold")]
  head = text(*who, ("Works" if not over else "Worked", "dim"), (f" for {seconds(lasted)}", "dim"), (f" · {said}" * bool(said), "faint"), *([(f" · {bad} failed", "bad")] if bad else []), lead=("▾ " if wide else "▸ ", "faint"), right=(clock(i.at), "faint"), cut=True, on=f"fold {i.key}")
  if not over: again(1 - me.now % 1)
  files = {}
  if not wide:
    for a in shown:
      if a.kind == "write" and not a.error:
        rows, had = changes(a), files.get(a.words[0], (0, 0))
        files[a.words[0]] = had[0] + sum(r[0] == "+" for r in rows), had[1] + sum(r[0] == "-" for r in rows)
  wrote = [text((path, "dim"), (f"  +{more}", "good"), (f" -{less}" if less else "", "bad"), lead="  ", cut=True, on=f"fold {i.key}") for path, (more, less) in files.items()]
  return column("", box(column(head, *wrote, *[show("call " + a.kind if has("call " + a.kind) else "call", a) for a in shown] if wide else []), edge="none", left=2))

def sign(a):
  if a.end is None: return (spin() + " ", "accent")
  if a.error or a.kind == "bash" and a.value and a.value[0]: return ("✗ ", "bad")
  return ("✓ ", "good")

def label(a):
  """A call in one line of words."""
  match a.kind, a.words:
    case "bash", [run, *_]: return [("$ ", "faint"), short(run)]
    case ("read" | "write" | "edit"), [path, *_]: return [(a.kind + " ", "dim"), path]
    case "files", [paths, *_]: return [("look at ", "dim"), short(", ".join(paths))]
    case "reply", [model, *_]: return [f"{a.agent} writes", (f" with {model}", "dim")]
    case "ask", [to, answer_type, asked, *_]: return [(f"ask {'itself' if to == a.agent else to} ", "dim"), short(asked)]
    case "agent", [name, *_]: return [("start ", "dim"), name]
  return [(a.kind + " ", "dim"), short(" ".join(map(str, a.words)))]

def opened(a): return folds.get(f"{a.agent} {a.name}", False)

@widget("call")
def acted(a):
  why = plain(str(a.error)) if a.error else ""
  return column(text(*label(a), lead=[sign(a)], right=(seconds(a.lasted), "faint"), cut=True), text((why, "bad"), lead="  ", most=6) if why and why != "stopped" else None)

@widget("call bash")
def ran(a):
  wrote = plain(a.value[1] if a.value else str(a.error or "")).rstrip()
  head = text(*label(a), lead=[sign(a)], right=(seconds(a.lasted), "faint"), cut=True, on=f"open {a.agent} {a.name}")
  if opened(a): return column(head, text((a.words[0], ""), lead="  ", char=True) if "\n" in a.words[0] else None, text((wrote, "dim"), lead="  ", char=True, most=400, tail=True))
  return column(head, text((wrote, "dim"), lead="  ", char=True, most=4, tail=True) if wrote else None)

seen_diffs = {}

def before(a):
  """The text of a file as its agent last held it before a write, or None when nobody read it here."""
  old = None
  for b in calls.values():
    if b is a: break
    if b.agent == a.agent and b.words[:1] == a.words[:1] and b.end is not None and not b.error: old = b.value if b.kind == "read" else b.words[1] if b.kind == "write" else old
  return old if isinstance(old, str) else None

def changes(a):
  """The rows of a change as [sign, number, text], with two rows around each."""
  if (a.agent, a.name) in seen_diffs: return seen_diffs[a.agent, a.name]
  old, new, rows = before(a), str(a.words[1]).splitlines(), []
  if old is None: rows = [["+", n, row] for n, row in enumerate(new, 1)]
  else:
    old = old.splitlines()
    for group in difflib.SequenceMatcher(None, old, new, autojunk=False).get_grouped_opcodes(2):
      if rows: rows.append(["…", 0, ""])
      for op, i, j, k, l in group:
        if op == "equal": rows += [[" ", n + 1, new[n]] for n in range(k, l)]
        else: rows += [["-", n + 1, old[n]] for n in range(i, j)] + [["+", n + 1, new[n]] for n in range(k, l)]
  seen_diffs[a.agent, a.name] = rows
  return rows

@widget("call write")
def wrote_file(a):
  """A change of a file: how many lines came and went, and the first of them. A click opens it whole."""
  if a.error: return show("call", a)
  rows = changes(a)
  more, less = sum(r[0] == "+" for r in rows), sum(r[0] == "-" for r in rows)
  head = text(*label(a), (f"  +{more}", "good"), (f" -{less}", "bad") if less else "", lead=[sign(a)], right=(seconds(a.lasted), "faint"), cut=True, on=f"open {a.agent} {a.name}")
  looks = {"+": "good", "-": "bad"}
  return column(head, column(*[text((row, looks.get(s, "dim")), lead=(f"{n or '':>6} {s} ", looks.get(s, "faint")), cut=not opened(a), char=True) for s, n, row in rows], most=400 if opened(a) else 8))

def raised(a): return "Traceback (most recent call last)" in a.printed or bool(re.search(r"^\w*(Error|Refused)\b.*$", a.printed.strip().split("\n")[-1]))

@widget("call reply")
def wrote(a):
  """A program that an agent wrote, by its first line, and its fault when it had one. A click opens it with what it printed."""
  if a.error: return show("call", a)
  code = str(a.value[0]) if a.value else ""
  bad = raised(a)
  first = next((l for l in code.split("\n") if l.strip()), "")
  head = text(*[(s, look or "dim") for s, look in python(short(first))], (f"  {many(code.count(chr(10)) + 1, 'line')}", "faint"), lead=("▾ " if opened(a) else "▸ ", "bad" if bad else "faint"), right=(seconds(a.lasted), "faint"), cut=True, on=f"open {a.agent} {a.name}")
  if not opened(a): return column(head, text((a.printed.strip().split("\n")[-1], "bad"), lead="  ", cut=True) if bad else None)
  return column(head, box(text(*python(code), char=True), edge="none", fill="fill", pad=1, left=2), text((plain(a.printed).rstrip(), "bad" if bad else "dim"), lead="  ", char=True, most=60, tail=True) if a.printed else None)

@widget("ask")
def asking(i):
  """A question that was answered. An open one stands above the input."""
  if i.call.end is None: return None
  to, answer_type, asked, *_ = i.call.words
  return column("", box(column(text((i.call.agent, "bold accent"), (f" asks {to}", "dim"), right=(clock(i.at), "faint"), cut=True), markdown(asked), text((f"{(i.call.answered or '').strip('@') or 'answered'}: {chosen(i.call, i.call.value)}" if not i.call.error else str(i.call.error), "good" if not i.call.error else "dim"))), edge="bar", style="warn"))

@widget("note")
def noted(i): return text((i.text, i.style), lead="  ")

# What goes on now.

def going(): return [a for a in running() if a.kind != "ask" and not show("hides", a)]

def named(agent, name):
  if name == "clock": return "a timer"
  return short("".join(s for s, _ in pieces(label(calls[agent, name]))), 40) if (agent, name) in calls else name

@widget("requests")
def open_():
  """Each open request, with what it waits on."""
  rows = []
  for agent, id, on in requests():
    r = asked.get((agent, id)) or State(text=id, at=me.now)
    rows.append(text((short(r.text, 60), ""), (f"  waits on {', '.join(named(agent, n) for n in on)}" if on else "  is next", "dim"), lead=(" ◆ ", "accent"), right=(seconds(me.now - r.at).split(".")[0].rstrip("s") + "s ", "dim"), cut=True))
  rows += [text((f"{agent} stands still: {why}", "bad"), lead=(" ■ ", "bad")) for agent, why in halted]
  if rows: again(1 - me.now % 1)
  return column(*rows, most=6) if rows else None

@widget("runs")
def runs():
  """Each call that runs, by its name with its own seconds, and the end of what it wrote."""
  open = going()
  if not open: return None
  again(1 - me.now % 1)
  return column(*[show("run", a) for a in open], most=max(6, me.height // 3))

@widget("run")
def run_(a):
  flow = live.get((a.agent, a.name))
  why = [(f"  {flow.waits}", "warn")] if flow and flow.waits else []
  head = text(*label(a), *why, lead=[(" " + spin() + " ", "accent")], right=[(a.name + "  ", "faint"), (f"{int(a.lasted)}s " if a.lasted < 60 else seconds(a.lasted) + " ", "dim")], cut=True)
  if not flow or not flow.text.strip(): return head
  if a.kind == "reply": return column(head, text(*python(flow.text.rstrip()), lead="   ", char=True, most=8, tail=True))
  return column(head, text((plain(flow.text).rstrip(), "dim"), lead="   ", char=True, most=4, tail=True))

# A question to people, answered in its place. It never takes a key by itself: tab or a click turns the input to it.

def picks(a):
  """What a question lets choose from, as [text, value]."""
  answer_type = a.words[1]
  if answer_type == "bool": return [["yes", True], ["no", False]]
  if m := re.fullmatch(r"(?:typing\.)?Literal\[(.*)\]", answer_type): return [[str(v), v] for v in ast.literal_eval(f"[{m[1]}]")]
  return []

def chosen(a, value): return next((t for t, v in picks(a) if v == value), short(value))

def meant(a, said):
  """The value that an answer means, in the type that was asked for."""
  answer_type, said, those = a.words[1], said.strip(), picks(a)
  if those:
    near = [v for i, (t, v) in enumerate(those) if said == str(i + 1) or t.lower() == said.lower()] or [v for t, v in those if said and t.lower().startswith(said.lower())]
    if len(near) != 1: raise ValueError("choose " + ", ".join(t for t, _ in those))
    return near[0]
  if answer_type == "str": return said
  if answer_type == "None": return None
  try: return {"int": int, "float": float}.get(answer_type, ast.literal_eval)(said)
  except Exception: raise ValueError(f"it asks for {answer_type}")

def answer(a, value):
  send(answer=a.name, to=a.agent, value=value)
  now.answers, now.pick = None, 0
  notice(f"answered {a.agent}: {chosen(a, value)}", "good", 4)

def turned():
  """The question that the input answers now, or None."""
  return next((a for a in questions() if (a.agent, a.name) == now.answers), None)

@widget("questions")
def asks():
  rows = []
  for a in questions():
    on = a is turned()
    those = [text((f"{i + 1} ", "bold warn" if on and i == now.pick else "faint"), (t, "bold" if on and i == now.pick else ""), on=f"pick {i} {a.agent} {a.name}", fill="mark" if on and i == now.pick else "") for i, (t, _) in enumerate(picks(a))]
    how = "enter answers, esc leaves it" if on else "tab or a click answers"
    rows.append(box(column(text((a.agent, "bold warn"), (" asks", "dim"), right=(f"since {seconds(int(a.lasted))} ", "dim"), cut=True), markdown(a.words[2]), *those, text((how, "faint"))), edge="bar", style="warn", on=f"answer {a.agent} {a.name}"))
  if rows: again(1 - me.now % 1)
  return column("" if going() else None, *rows) if rows else None

@widget("notices")
def told(): return column(*[text((said, style), lead="  ", most=6) for said, style, _ in notices]) if notices else None

@widget("dialog")
def dialog():
  """The questions of this window, the newest last. The one that has the keys stands in place of the input."""
  shown = []
  for d in dialogs:
    if not isinstance(d, Dialog): continue
    if not d.on: shown.append(text((d.title, "warn"), ("  tab or a click answers", "faint"), lead="  ", on="dialog")); continue
    those = d.found() if d.options else []
    lo = max(0, min(d.pick % len(those) - 4, len(those) - 9)) if those else 0
    rows = [text((str(o), "bold accent" if i == d.pick % len(those) else ""), lead="  ", fill="mark" if i == d.pick % len(those) else "", on=f"choose {i}", cut=True) for i, o in enumerate(those[lo:lo + 9], lo)]
    shown.append(box(column(*rows, edit(d.value, d.caret, hint=d.hint or ("Type to find one" if d.options else "Type it, then enter"), most=me.height // 3, lead=("› ", "accent"))), title=(f" {d.title} ", "bold accent"), edge="round", style="accent"))
  return column(*shown) if shown else None

@widget("status")
def status():
  """What the tab of this terminal shows: whether this person is needed, else whether something runs."""
  if questions(): return ["blocked", short(questions()[0].words[2], 80)]
  return ["working", short("".join(s for s, _ in pieces(label(going()[0]))), 80)] if going() else ["idle", ""]

# The input.

draft = state("draft", text="", caret=0)
past = state("past", said=[])
now = types.SimpleNamespace(back=0, held="", pick=0, shut="", quit=0.0, halt=0.0, answers=None, seek=None, looks=False, form=None)

def joined(c): return c in "\u200d\ufe0f\u20e3" or "\u0300" <= c <= "\u036f" or "\U0001f3fb" <= c <= "\U0001f3ff"
def beside(text, at, step):
  """The place one sign before or after another. A sign can hold several characters, as some emoji do."""
  at += step
  while 0 < at < len(text) and (joined(text[at]) or text[at - 1] == "\u200d"): at += step
  return min(max(at, 0), len(text))
def jump(text, at, step):
  """The place one word before or after another."""
  while 0 <= at - (step < 0) < len(text) and not text[at - (step < 0)].isalnum(): at += step
  while 0 <= at - (step < 0) < len(text) and text[at - (step < 0)].isalnum(): at += step
  return at

def change(lo, hi, new=""):
  """Put a text in the place of a part of the draft, with the caret after it."""
  draft.text, draft.caret = draft.text[:lo] + new + draft.text[hi:], lo + len(new)
  now.pick, now.shut = 0, ""
def fill(text): draft.text, draft.caret, now.pick, now.shut = text, len(text), 0, ""

def word():
  """The sign and the word that the caret stands after, with the place of the word. The words of a command have its name as their sign."""
  before = draft.text[:draft.caret]
  if (m := re.match(r"(/\w+) (.*)$", before)) and m[1] in sorts("complete"): pass
  else: m = re.search(rf"(?:^|(?<=\s))([{re.escape(''.join(s for s in sorts('complete') if len(s) == 1))}])([^\s]*)$", before)
  if not m or m[1] == "/" and m.start() or m[0] == now.shut: return None
  return m[1], m[2], m.start(2)

def found():
  """What completes that word: names that start with it, or whose last part does, before those that hold it."""
  at = word()
  f = at and sorts("complete").get(at[0])
  got = f and call("complete", f, at[1]) or []
  low = at[1].lower() if at else ""
  return sorted([g for g in got if low in g[0].lower()], key=lambda g: not (g[0].lower().startswith(low) or g[0].lower().rsplit("/", 1)[-1].startswith(low)))[:200]

def usage():
  """Each command by its name, with its words and what it does: what was used last, then those of this window, then those of the session."""
  of = {c["name"]: (c["words"], c["about"].split("\n")[0]) for c in me.commands.get("main", [])}
  for n, f in sorts("command").items():
    of[n] = [{"name": p.name, "must": p.default is p.empty and p.kind is not p.VAR_POSITIONAL, "default": "" if p.default is p.empty else p.default} for p in inspect.signature(f).parameters.values()], (inspect.getdoc(f) or "").split("\n")[0]
  used = [*dict.fromkeys(p[1:].split(" ")[0] for p in reversed(past.said) if p[:1] == "/")]
  own = {*sorts("command"), "model"}
  return dict(sorted(of.items(), key=lambda c: (used.index(c[0]) if c[0] in used else len(used), c[0] not in own, c[0])))

@complete("/")
def commands(_): return [[n, about] for n, (_, about) in usage().items()]

def people(): return sorted({p["name"][1:] for p in others()})

@complete("@")
def names(so):
  """Whom a message can go to, then the files that it can speak of."""
  return [["people", "everyone here, and no agent"], *([p["name"][1:], "is here" if p["here"] else "is away"] for p in others()), *([m, f"an agent, {s.get('model') or 'no model'}"] for m, s in agents.items()), *([p, ""] for p in look(paths=so))]

@complete("/model")
def models(_):
  """The models of the kits: what is ready to use comes first."""
  has = agents.get("main", {}).get("model") or ""
  return [[m["name"].rstrip("*"), ("it answers now" if m["name"] == has else "ready") + f", {m['kit']}" + ", and any name that begins so" * m["name"].endswith("*") if m["ready"] else f"not ready: {m['why']}"] for m in sorted(look(models=True), key=lambda m: (m["name"] != has, not m["ready"], m["name"].endswith("*")))]

@complete("/config")
def keys(so):
  key, space, _ = so.partition(" ")
  one = next((k for k in me.config["keys"] if k["key"] == key), None)
  if space: return [[f"{key} {c}", ""] for c in choices(one)] if one else []
  return [[k["key"], f"{valued(k)}  {k['about'].split(chr(10))[0]}"] for k in me.config["keys"]]

def aimed(said):
  """Whom a message goes to by its first word, as @people or @lint, and what is said to them. Any other @ is a part of what is said."""
  m = re.match(r"@([\w.-]+)\s+(?=\S)", said)
  if m and m[1] in agents: return {"to": m[1]}, said[m.end():]
  if m and m[1] in ("people", *people()): return {"to": "", "for": "@" + m[1]}, said[m.end():]
  return {"to": ""}, said

@widget("list")
def listed():
  got = found()
  if not got:
    name = draft.text[1:].split(" ")[0] if draft.text[:1] == "/" and " " in draft.text else ""
    if name not in usage(): return None
    takes, about = usage()[name]
    return text((f"/{name} ", "bold"), *((w["name"] + " " if w["must"] else f"{w['name']}={w.get('default') or ''} ", "accent" if w["must"] else "dim") for w in takes), (about, "faint"), lead="  ", cut=True)
  now.pick %= len(got)
  lo = max(0, min(now.pick - 3, len(got) - 8))
  wide = max(len(g[0]) for g in got) + 3
  of = word()[0] if len(word()[0]) == 1 else ""
  wide = min(wide, me.width * 2 // 3)
  rows = [row(text((of + name, "bold accent" if i == now.pick else ""), w=wide, cut=True), text((about, "dim"), grow=True, cut=True), fill="mark" if i == now.pick else "", left=1) for i, (name, about) in enumerate(got[lo:lo + 8], lo)]
  return column(*rows, text((f" {now.pick + 1} of {len(got)}", "faint")) if len(got) > 8 else None)

@widget("input")
def typed():
  if now.form or any(isinstance(d, Dialog) and d.on for d in dialogs): return None
  a, to = turned(), aimed(draft.text)[0]
  goes = to.get("for") or to["to"]
  if now.seek is not None: return box(edit(now.seek, len(now.seek), hint="Find in this session"), title=(" find ", "warn"), edge="round", style="warn", lead=("› ", "warn"))
  return box(edit(draft.text, draft.caret, hint=("You read along here" if me.may == "read" else "Say what you want done") if not a else "Choose, or type a number" if picks(a) else "Type your answer", most=max(3, me.height // 3), lead=("› ", "warn" if a else "accent")), title=(f" answer {a.agent} ", "warn") if a else (f" to {goes} ", "accent") if goes else None, edge="round", style="warn" if a else "accent" if me.focused else "line")

@widget("foot")
def foot():
  if now.quit > me.now: again(now.quit - me.now); return text(("ctrl+c again closes the window. What runs goes on.", "warn"), lead="  ")
  left = [("enter", "dim"), (" send  ", "faint"), ("shift+enter", "dim"), (" new line  ", "faint"), ("/", "dim"), (" commands  ", "faint"), ("$", "dim"), (" skills  ", "faint"), ("@", "dim"), (" people and files", "faint")]
  if now.halt > me.now: again(now.halt - me.now); return text(("esc again stops all that runs", "warn"), lead="  ")
  if now.seek is not None: left = [("enter ↑", "dim"), (" older  ", "faint"), ("↓", "dim"), (" newer  ", "faint"), ("esc", "dim"), (" ends", "faint"), ("   looks further back " + spin() if now.looks else "", "warn")]
  elif now.form: left = [("enter", "dim"), (" changes  ", "faint"), ("delete", "dim"), (" takes it back  ", "faint"), ("esc", "dim"), (" ends", "faint")] if now.form.edit is None else [("enter", "dim"), (" keeps it  ", "faint"), ("esc", "dim"), (" leaves it", "faint")]
  elif going() and not draft.text: left = [("esc esc", "dim"), (" stop  ", "faint"), ("ctrl+f", "dim"), (" find  ", "faint"), ("/", "dim"), (" commands", "faint")]
  if where.at is not None and now.seek is None: left = [("↓ more below  ", "warn"), ("ctrl+end", "dim"), (" to the end", "faint")]
  return text(*left, lead="  ", right=[(f"{len(going())} running " if going() else "", "faint")], cut=True)

def rows():
  """The row of the caret, and where each row of the input begins, as they were last drawn."""
  starts = [r for r in me.rows if r <= len(draft.text)] or [0]
  return max(i for i, r in enumerate(starts) if r <= draft.caret), starts

@key("type", "paste")
def types_(said):
  a = turned()
  if a and not draft.text and said.isdecimal() and 0 < int(said) <= len(picks(a)): return answer(a, picks(a)[int(said) - 1][1])
  change(draft.caret, draft.caret, said)
  now.back = 0

@key("enter")
def enter():
  if a := turned():
    try: answer(a, picks(a)[now.pick][1] if picks(a) and not draft.text else meant(a, draft.text))
    except ValueError as why: return notice(str(why), "warn")
    return fill("")
  got, at = found(), word()
  if got and at[1] != got[now.pick % len(got)][0]:
    name = got[now.pick % len(got)][0]
    tab()
    if at[0] != "/" or any(w["must"] for w in usage()[name][0]): return
  said = draft.text.strip()
  if not said: return
  if draft.text[:draft.caret].endswith("\\"): return change(draft.caret - 1, draft.caret, "\n")
  if said[0] == "/" and re.match(r"/\w*(\s|$)", said):
    if not order(said): return
  else:
    where.at, where.skip = None, 0
    to, words = aimed(said)
    send(say=words, **to)
  past.said = [p for p in past.said if p != said][-499:] + [said]
  now.back = 0
  fill("")
  save()

@key("tab")
def tab():
  got, at = found(), word()
  if got:
    name = got[now.pick % len(got)][0]
    return change(at[2], draft.caret, name + " " * (name[-1:] not in "-/"))
  if quiet := next((d for d in dialogs if not getattr(d, "on", True)), None): quiet.on = True; return
  those = [(a.agent, a.name) for a in questions()] + [None]
  now.answers, now.pick = those[(those.index(now.answers) + 1) % len(those) if now.answers in those and now.answers else 0], 0

@key("shift+enter", "alt+enter", "ctrl+j")
def newline(): change(draft.caret, draft.caret, "\n")
@key("left")
def _(): draft.caret = beside(draft.text, draft.caret, -1)
@key("right")
def _(): draft.caret = beside(draft.text, draft.caret, 1)
@key("alt+left", "ctrl+left", "alt+b")
def _(): draft.caret = jump(draft.text, draft.caret, -1)
@key("alt+right", "ctrl+right", "alt+f")
def _(): draft.caret = jump(draft.text, draft.caret, 1)
@key("home", "ctrl+a", "super+left")
def _(): draft.caret = draft.text.rfind("\n", 0, draft.caret) + 1
@key("end", "ctrl+e", "super+right")
def _(): draft.caret = (draft.text + "\n").find("\n", draft.caret)
@key("backspace", "shift+backspace")
def _(): change(beside(draft.text, draft.caret, -1), draft.caret)
@key("delete")
def _(): change(draft.caret, beside(draft.text, draft.caret, 1))
@key("alt+backspace", "ctrl+w", "ctrl+backspace")
def _(): change(jump(draft.text, draft.caret, -1), draft.caret)
@key("alt+delete", "alt+d")
def _(): change(draft.caret, jump(draft.text, draft.caret, 1))
@key("ctrl+u", "super+backspace")
def _(): change(draft.text.rfind("\n", 0, draft.caret) + 1, draft.caret)
@key("ctrl+k")
def _(): change(draft.caret, (draft.text + "\n").find("\n", draft.caret))

def older(step):
  """Go through what was said before. What was being typed waits at its end."""
  if not now.back: now.held = draft.text
  back = min(max(now.back + step, 0), len(past.said))
  if back != now.back: fill(past.said[-back] if back else now.held)
  now.back = back

@key("*")
def moves(name, *x):
  if name not in ("up", "down"): return False
  step = -1 if name == "up" else 1
  if (a := turned()) and picks(a): now.pick = (now.pick + step) % len(picks(a)); return
  if found(): now.pick += step; return
  at, starts = rows()
  if not 0 <= at + step < len(starts): return older(-step)
  end = starts[at + step + 1] - 1 if at + step + 1 < len(starts) else len(draft.text)
  draft.caret = min(starts[at + step] + draft.caret - starts[at], end)

@key("esc")
def escape():
  at = word()
  if at and found(): now.shut = at[0] + at[1]; return
  if turned(): now.answers = None; return
  held = next((k for k, one in state("sent").items() if one["text"] and not one["got"] and not me.linked), None)
  if held and not draft.text: fill(state("sent").pop(held)["text"]); return notice("not sent: it is yours again")
  if where.at is not None and not draft.text and now.halt <= me.now and not going(): where.at, where.skip = None, 0
  if draft.text or not going(): return
  if now.halt > me.now: now.halt = 0.0; return halt(going())
  now.halt = me.now + 2

def halt(those):
  """Stop calls. A reply that belongs to a request takes the request with it, since its agent would ask again at once."""
  names = {(a.agent, a.by if a.kind == "reply" and a.by != "room" else a.name) for a in those}
  for agent, name in names: send(stop=name, to=agent)
  notice("stopped " + ", ".join(f"{short(''.join(s for s, _ in pieces(label(a))), 40)} after {seconds(a.lasted)}" for a in those), "warn")

# Search.

def words_of(i):
  if i.sort == "work": return " ".join(f"{' '.join(map(str, a.words))} {a.value}" for a in i.calls if a.kind != "reply")
  return i.call.words[2] if i.sort == "ask" else i.text

def find(step):
  """Go to the next item that holds what is sought, back in time when step is 1. Where none is left, older entries are asked for."""
  sought = (now.seek or "").lower()
  at = where.at if where.at is not None else len(items)
  if not sought: return
  while 0 <= (at := at - step) < len(items):
    if sought in words_of(items[at]).lower():
      where.at, where.skip, now.looks = at, 0, False
      if items[at].sort == "work": folds[items[at].key] = True
      return
  now.looks = step > 0 and me.first > 1
  if now.looks: more()
  else: notice(f"nothing {'older' if step > 0 else 'newer'} holds {now.seek}", "warn", 3)

@key("ctrl+f")
def search():
  now.seek = ""
  def dialog(name, *x):
    match name:
      case "type" | "paste": now.seek += x[0]; where.at, where.skip = None, 0; find(1)
      case "backspace": now.seek = now.seek[:-1]
      case "enter" | "up" | "ctrl+f": find(1)
      case "down" | "shift+enter": find(-1)
      case "esc" | "ctrl+c": now.seek, now.looks = None, False; dialogs.remove(dialog)
      case "wheelup" | "pageup": scroll(3)
      case "wheeldown" | "pagedown": scroll(-3)
  dialogs.append(dialog)

@on("marked")
def marked(said): copy(said)

@key("ctrl+c")
def interrupt():
  if draft.text: past.said = past.said + [draft.text]; return fill("")
  if now.quit > me.now: return quit()
  now.quit = me.now + 2

@key("ctrl+d")
def leave():
  if draft.text: return change(draft.caret, beside(draft.text, draft.caret, 1))
  quit()

@key("click")
def clicked(name):
  what, _, which = name.partition(" ")
  if what == "dialog": return tab()
  if what == "answered": now.answers, now.pick = tuple(which.split(" ")), 0; return
  if what == "pick":
    i, agent, name = which.split(" ")
    return answer(calls[agent, name], picks(calls[agent, name])[int(i)][1])
  if what == "open": folds[which] = not folds.get(which); me.dirty = True; return
  if what != "fold": return False
  item = next(i for i in items if i.key == which)
  folds[which] = not folds.get(which, not all(a.end is not None for a in item.calls))
  me.dirty = True

@on("refused")
def back(one, why):
  to = (one or {}).get("line", {})
  if one and one["text"] and not draft.text: fill((to.get("for") or "@" * bool(to.get("to")) + to.get("to", "")) + " " * bool(to.get("for") or to.get("to")) + one["text"] if "say" in to else one["text"])

@command
def quit():
  """Close this window. The session goes on without it."""
  save()
  do("quit")

@command
def stop(name="", agent="main"):
  """End what runs: one call by its name, or all that an agent does."""
  which = [a for a in running() if a.name == name] if name else [a for a in running(agent) if a.kind != "ask"]
  if not which: return notice(f"nothing named {name} runs" if name else "nothing runs", "warn")
  halt(which)

@command
def find_(said=""):
  """Find a text in this session, back in time. ctrl+f does the same."""
  search()
  if said: press("type", said)

@command
def copy_():
  """Copy the last thing that an agent said. A drag of the mouse copies any part."""
  last = next((i for i in reversed(items) if i.sort == "talk" and i.who in agents), None)
  if not last: return notice("no agent said anything yet", "warn")
  copy(last.text)

@command
def help():
  """Say what each command does."""
  put("talk", me.now, who="furb", mine=False, to="", about="", text="\n".join(f"- `/{n}` {about}" for n, (_, about) in usage().items()))


RIGHTS = {"read": "reads along", "speak": "speaks to people and agents", "command": "gives commands too"}

@command
def people_():
  """Say who takes widget, who is here, since when each other one is gone, and what each may do."""
  gone = lambda p: "is here" if p["here"] else f"is gone for {seconds(me.now - p['gone'])}" if p["gone"] else "never came"
  put("talk", me.now, who="furb", mine=False, to="", about="", text="\n".join(f"- **{p['name']}** {gone(p)}, {RIGHTS[p['may']]}" + ", owns this machine" * p["owner"] for p in me.people))

@complete("/allow")
def rights(so):
  name, space, _ = so.partition(" ")
  if space: return [[f"{name} {r}", about] for r, about in {**RIGHTS, "nothing": "ends his invitation and closes his windows"}.items()]
  return [[p["name"][1:], RIGHTS[p["may"]]] for p in others() if not p["owner"]]

# The settings: every key with its value, where it comes from, and a change of it in its place.

def valued(k):
  """The value of a setting in words. Of a secret there is only the place where it stands."""
  v = k["value"]
  if k["type"] == "secret" and isinstance(v, dict): return next((f"in {dict(env='the variable', file='the file', keychain='the keychain as').get(w, w)} {at}" for w, at in v.items()), "nowhere")
  if isinstance(v, bool): return "yes" if v else "no"
  return v if isinstance(v, str) and v else json.dumps(v, ensure_ascii=False)

def choices(k):
  """What a setting can be, when that is one of a few words."""
  if k["type"] == "yes or no": return ["true", "false"]
  return k["type"].split(" or ") if " or " in k["type"] else []

def put_setting(key, value):
  """Ask the session to change a setting. A secret itself is never sent, since the log would hold it."""
  one = next((k for k in me.config["keys"] if k["key"] == key), None)
  if one and one["type"] == "secret" and value != "default" and value[:1] != "{":
    return notice('say where the secret stands, as { env = "NAME" }, { file = "~/a.key" } or { keychain = "service" }: the secret itself never goes here', "warn", 15)
  send(command=f"/config {key} {value}", to="main")
  return True

@command
def config(change=""):
  """Show every setting and change it in its place, or change one: /config key value."""
  key, _, value = change.partition(" ")
  if value: return put_setting(key, value.strip())
  now.form = types.SimpleNamespace(so=key, pick=0, edit=None, caret=0, sure=None)
  dialogs.append(settle)

def formed():
  """The settings that hold what is sought."""
  so = now.form.so.lower().split()
  return [k for k in me.config["keys"] if all(w in f"{k['key']} {k['about']}".lower() for w in so)]

def settle(name, *x):
  """The keys while the settings are open."""
  f, those = now.form, formed()
  k = those[f.pick % len(those)] if those else None
  if name in ("esc", "ctrl+c") and f.edit is None: now.form = None; dialogs.remove(settle); return
  if f.edit is not None:
    match name:
      case "esc" | "ctrl+c": f.edit = None
      case "type" | "paste": f.edit, f.caret = f.edit[:f.caret] + x[0] + f.edit[f.caret:], f.caret + len(x[0])
      case "backspace": lo = beside(f.edit, f.caret, -1); f.edit, f.caret = f.edit[:lo] + f.edit[f.caret:], lo
      case "left" | "right": f.caret = beside(f.edit, f.caret, -1 if name == "left" else 1)
      case "home" | "end": f.caret = 0 if name == "home" else len(f.edit)
      case "ctrl+u": f.edit, f.caret = f.edit[f.caret:], 0
      case "enter":
        if f.edit.strip() and put_setting(k["key"], f.edit.strip()): f.edit = None
    return
  match name:
    case "up" | "wheelup": f.pick -= 1; f.sure = None
    case "down" | "wheeldown": f.pick += 1; f.sure = None
    case "pageup" | "pagedown": f.pick = min(max(f.pick + (10 if name == "pagedown" else -10), 0), max(len(those) - 1, 0))
    case "type" | "paste": f.so, f.pick = f.so + x[0], 0
    case "backspace": f.so, f.pick = f.so[:beside(f.so, len(f.so), -1)], 0
    case "ctrl+u": f.so, f.pick = "", 0
    case "click" if x[0].startswith("set "): f.pick = int(x[0][4:]); return settle("enter")
    case "delete" | "ctrl+d" if k: put_setting(k["key"], "default")
    case "enter" | "left" | "right" if k:
      those, value = choices(k), k["value"]
      if those:
        at = those.index(json.dumps(value) if isinstance(value, bool) else value) if (json.dumps(value) if isinstance(value, bool) else value) in those else -1
        if value is True and k.get("with") and f.sure != k["key"]: f.sure = k["key"]; return
        f.sure = None
        put_setting(k["key"], those[(at + (-1 if name == "left" else 1)) % len(those)])
      elif name == "enter": f.edit = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False); f.caret = len(f.edit)

@widget("settings")
def settings():
  f, those = now.form, formed()
  if not me.config["keys"]: return middle(text(("this session tells no settings", "dim")))
  if those: f.pick %= len(those)
  high = max(3, me.height - 13)
  lo = max(0, min(f.pick - high // 2, len(those) - high))
  heads = {k["key"][:-2] for k in those if re.fullmatch(r"kits\.[^.]+\.on", k["key"])}
  names = [k["key"][5:-3] if k["key"][:-2] in heads and k["key"].endswith(".on") else "  " + k["key"].rsplit(".", 1)[1] if k["key"].rpartition(".")[0] + "." in heads else k["key"] for k in those]
  wide = min(max(map(len, names), default=0) + 3, me.width // 2)
  rows = []
  for i, k in enumerate(those[lo:lo + high], lo):
    on, own = i == f.pick, k["file"] is not None
    from_ = f"{k['file'].rsplit('/', 1)[-1]}:{k['line']}" if own else ""
    value = edit(f.edit, f.caret, grow=True) if on and f.edit is not None else text((valued(k), "accent" if own else "dim"), (f"   {k['about'].split(chr(10))[0]}" if names[i][:1] != " " and "." in k["key"] and not on else "", "faint"), right=(from_ + " ", "faint"), grow=True, cut=True)
    rows.append(row(text((names[i], "bold" if on or names[i][:1] != " " else ""), w=wide, cut=True), value, fill="mark" if on else "", left=2, on=f"set {i}"))
    if on:
      rows.append(text((k["about"], "dim"), lead="    ", most=5))
      rows.append(text((f"{k['type']}, {valued({**k, 'value': k['default']})} when nobody sets it", "faint"), lead="    ", cut=True))
      if f.sure == k["key"]: rows.append(text((f"With it go: {', '.join(k['with'])}. Enter again turns all of them off.", "warn"), lead="    "))
  wrong = [text((f"{w['file']}:{w['line']} {w['key']}: {w['why']}", "bad"), lead="  ", most=3) for w in me.config["wrong"]]
  return column("", text(("Settings ", "bold accent"), (f.so or "type to find one", "" if f.so else "faint"), right=(f"{f.pick % len(those) + 1} of {len(those)}  " if those else "none holds that  ", "faint"), lead="  ", cut=True), *wrong, "", *rows)

@on("told")
def settled(line, said):
  if now.form: notice(said, "good", 6)

"""The parts of furb in its window. Each has a name that a kit can wrap, replace or hide, as window.py says."""

SPIN = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
def spin(): again(0.12); return SPIN[int(me.now * 8) % len(SPIN)]
def clock(at): return time.strftime("%H:%M", time.localtime(at + me.offset))

def mix(one, two, share):
  """A color between two others, so each shade follows the paper of the terminal."""
  a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (one, two))
  return "#" + "".join(f"{round(x + (y - x) * share):02x}" for x, y in zip(a, b))

@part("theme")
def theme():
  dark = sum(int(me.paper[i:i + 2], 16) for i in (1, 3, 5)) < 384
  ink = "#e6e6ea" if dark else "#1c1c22"
  colors = dict(accent="#e5a35b", you="#7fb4ff", good="#8fce7a", bad="#ff7b85", warn="#e8c062", keyword="#c39bff", string="#9fd08a", number="#f0a06a", call="#7fb4ff", link="#6fc3df") if dark else \
    dict(accent="#b05a00", you="#1f5fbf", good="#2f7d1f", bad="#c02437", warn="#8a6100", keyword="#7a3fc0", string="#3a7d22", number="#b04a10", call="#1f5fbf", link="#0f6f8f")
  return colors | {"dim": mix(me.paper, ink, 0.62), "faint": mix(me.paper, ink, 0.38), "line": mix(me.paper, ink, 0.2), "fill": "on:" + mix(me.paper, ink, 0.07), "mark": "on:" + mix(me.paper, ink, 0.16), "found": f"{me.paper} on:{colors['warn']}", "code": colors["string"], "link": colors["link"] + " under"}

@part("screen")
def screen():
  return column(show("top"), show("room"), "", show("requests"), show("runs"), show("questions"), show("notices"), show("list"), show("input"), show("foot"))

@part("top")
def top():
  mind = minds.get("main", {})
  right = [("● ", "good"), (mind.get("model", ""), "dim")] if me.linked else [(spin() + " ", "warn"), (me.why or "starting", "warn")]
  if me.linked and mind.get("used"): right.append((f"  {mind['used'] / 1000:.0f}k read", "faint"))
  return column(text(("furb ", "bold accent"), (me.folder, "dim"), lead=" ", right=[*right, " "], cut=True), text(("─" * me.width, "line"), cut=True))

# The room.

where = types.SimpleNamespace(at=None, skip=0)  # the last item that is seen and how many of its rows are below, or None at the end

@part("room")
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
  else: where.skip = min(where.skip, me.skip)
  where.skip += rows
  tall = lambda i: me.laid.get(items[i].key, 1)
  while where.skip >= tall(where.at) and where.at > 0: where.skip -= tall(where.at); where.at -= 1
  while where.skip < 0 and where.at < last: where.at += 1; where.skip += tall(where.at)
  if where.skip <= 0 and where.at == last: where.at, where.skip = None, 0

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

@part("welcome")
def welcome():
  return middle(column(text(("furb", "bold accent")), "", text("Say what you want done, and press enter."), text(("What you start goes on when you close this window.", "dim"))), align=True)

@part("talk")
def talked(i):
  mine = i.who == "@" + me.who or not i.who
  name = me.who if mine else i.who
  got = getattr(i, "got", True)
  mark = [("sending ", "warn"), (spin(), "warn")] if not got else [("✓ received", "good")] if hasattr(i, "got") else [(clock(i.at), "faint")]
  to = [(f" to {i.to}", "dim")] if i.to else []
  about = [(f" about {i.about}", "dim")] if i.about else []
  head = text((name, "bold you" if i.who[:1] == "@" or mine else "bold accent"), *to, *about, right=mark, cut=True)
  body = markdown(i.text)
  return column("", box(column(head, body), edge="bar", style="you" if mine else "good" if i.who[:1] == "@" else "accent"))

folds = state("folds")

@part("work")
def worked(i):
  """What a mind did between two things that it said: one line once it is over, and each act while it runs or when it is opened."""
  over = all(a.end is not None for a in i.acts)
  shown = [a for a in i.acts if a.end is not None]  # what still runs stands above the input
  wide = folds.get(i.key, not over)
  bad = sum(bool(a.error) and a.error != "stopped" or a.kind == "bash" and bool(a.value) and a.value[0] != 0 for a in i.acts)
  lasted = max(a.end or me.now for a in i.acts) - i.at
  count = [many(n, w) for k, w in (("reply", "program"), ("bash", "command"), ("read", "read"), ("write", "write"), ("edit", "edit"), ("mind", "mind"), ("prompt", "question")) if (n := sum(a.kind == k for a in i.acts))]
  said = " · ".join(count)
  who = [] if i.mind == "main" else [(i.mind + " ", "dim bold")]
  head = text(*who, ("Works" if not over else "Worked", "dim"), (f" for {seconds(lasted)}", "dim"), (f" · {said}" * bool(said), "faint"), *([(f" · {bad} failed", "bad")] if bad else []), lead=("▾ " if wide else "▸ ", "faint"), right=(clock(i.at), "faint"), cut=True, on=f"fold {i.key}")
  if not over: again(1 - me.now % 1)
  return column("", box(column(head, *[show("act " + a.kind if has("act " + a.kind) else "act", a) for a in shown] if wide else []), edge="none", left=2))

def sign(a):
  if a.end is None: return (spin() + " ", "accent")
  if a.error or a.kind == "bash" and a.value and a.value[0]: return ("✗ ", "bad")
  return ("✓ ", "good")

def label(a):
  """An act in one line of words."""
  match a.kind, a.words:
    case "bash", [run, *_]: return [("$ ", "faint"), short(run)]
    case ("read" | "write" | "edit"), [path, *_]: return [(a.kind + " ", "dim"), path]
    case "files", [paths, *_]: return [("look at ", "dim"), short(", ".join(paths))]
    case "reply", [model, *_]: return [f"{a.mind} writes", (f" with {model}", "dim")]
    case "prompt", [to, shape, asked, *_]: return [(f"ask {'itself' if to == a.mind else to} ", "dim"), short(asked)]
    case "mind", [name, *_]: return [("start ", "dim"), name]
  return [(a.kind + " ", "dim"), short(" ".join(map(str, a.words)))]

def opened(a): return folds.get(f"{a.mind} {a.name}", False)

@part("act")
def acted(a):
  why = plain(str(a.error)) if a.error else ""
  return column(text(*label(a), lead=[sign(a)], right=(seconds(a.lasted), "faint"), cut=True), text((why, "bad"), lead="  ", most=6) if why and why != "stopped" else None)

@part("act bash")
def ran(a):
  wrote = plain(a.value[1] if a.value else str(a.error or "")).rstrip()
  head = text(*label(a), lead=[sign(a)], right=(seconds(a.lasted), "faint"), cut=True, on=f"open {a.mind} {a.name}")
  if opened(a): return column(head, text((a.words[0], ""), lead="  ", char=True) if "\n" in a.words[0] else None, text((wrote, "dim"), lead="  ", char=True, most=400, tail=True))
  return column(head, text((wrote, "dim"), lead="  ", char=True, most=4, tail=True) if wrote else None)

@part("act reply")
def wrote(a):
  """A program that a mind wrote. A click opens it."""
  if a.error: return show("act", a)
  code = str(a.value[0]) if a.value else ""
  head = text(("program", "dim"), (f", {many(code.count(chr(10)) + 1, 'line')}", "faint"), lead=("▾ " if opened(a) else "▸ ", "faint"), right=(seconds(a.lasted), "faint"), cut=True, on=f"open {a.mind} {a.name}")
  return column(head, box(text(*python(code), char=True), edge="none", fill="fill", pad=1, left=2)) if opened(a) else head

@part("ask")
def asking(i):
  """A question that was answered. An open one stands above the input."""
  if i.act.end is None: return None
  to, shape, asked, *_ = i.act.words
  return column("", box(column(text((i.act.mind, "bold accent"), (f" asks {to}", "dim"), right=(clock(i.at), "faint"), cut=True), markdown(asked), text((f"answered: {chosen(i.act, i.act.value)}" if not i.act.error else str(i.act.error), "good" if not i.act.error else "dim"))), edge="bar", style="warn"))

@part("note")
def noted(i): return text((i.text, i.style), lead="  ")

# What goes on now.

def going(): return [a for a in running() if a.kind != "prompt"]

def named(mind, name):
  if name == "clock": return "a timer"
  return short("".join(s for s, _ in pieces(label(acts[mind, name]))), 40) if (mind, name) in acts else name

@part("requests")
def open_():
  """Each open request, with what it waits on."""
  rows = []
  for mind, id, on in requests():
    r = asked.get((mind, id)) or State(text=id, at=me.now)
    rows.append(text((short(r.text, 60), ""), (f"  waits on {', '.join(named(mind, n) for n in on)}" if on else "  is next", "dim"), lead=(" ◆ ", "accent"), right=(seconds(me.now - r.at).split(".")[0].rstrip("s") + "s ", "dim"), cut=True))
  rows += [text((f"{mind} stands still: {why}", "bad"), lead=(" ■ ", "bad")) for mind, why in halted]
  if rows: again(1 - me.now % 1)
  return column(*rows, most=6) if rows else None

@part("runs")
def runs():
  """Each act that runs, by its name with its own seconds, and the end of what it wrote."""
  open = going()
  if not open: return None
  again(1 - me.now % 1)
  return column(*[show("run", a) for a in open], most=max(6, me.height // 3))

@part("run")
def run_(a):
  flow = live.get((a.mind, a.name))
  why = [(f"  {flow.waits}", "warn")] if flow and flow.waits else []
  head = text(*label(a), *why, lead=[(" " + spin() + " ", "accent")], right=[(a.name + "  ", "faint"), (f"{int(a.lasted)}s " if a.lasted < 60 else seconds(a.lasted) + " ", "dim")], cut=True)
  if not flow or not flow.text.strip(): return head
  if a.kind == "reply": return column(head, text(*python(flow.text.rstrip()), lead="   ", char=True, most=8, tail=True))
  return column(head, text((plain(flow.text).rstrip(), "dim"), lead="   ", char=True, most=4, tail=True))

# A question to people, answered in its place. It never takes a key by itself: tab or a click turns the input to it.

def picks(a):
  """What a question lets choose from, as [text, value]."""
  shape = a.words[1]
  if shape == "bool": return [["yes", True], ["no", False]]
  if m := re.fullmatch(r"(?:typing\.)?Literal\[(.*)\]", shape): return [[str(v), v] for v in ast.literal_eval(f"[{m[1]}]")]
  return []

def chosen(a, value): return next((t for t, v in picks(a) if v == value), short(value))

def meant(a, said):
  """The value that an answer means, in the shape that was asked for."""
  shape, said, those = a.words[1], said.strip(), picks(a)
  if those:
    near = [v for i, (t, v) in enumerate(those) if said == str(i + 1) or t.lower() == said.lower()] or [v for t, v in those if said and t.lower().startswith(said.lower())]
    if len(near) != 1: raise ValueError("choose " + ", ".join(t for t, _ in those))
    return near[0]
  if shape == "str": return said
  if shape == "None": return None
  try: return {"int": int, "float": float}.get(shape, ast.literal_eval)(said)
  except Exception: raise ValueError(f"it asks for {shape}")

def answer(a, value):
  send(answer=a.name, to=a.mind, value=value)
  now.answers, now.pick = None, 0
  notice(f"answered {a.mind}: {chosen(a, value)}", "good", 4)

def turned():
  """The question that the input answers now, or None."""
  return next((a for a in questions() if (a.mind, a.name) == now.answers), None)

@part("questions")
def asks():
  rows = []
  for a in questions():
    on = a is turned()
    those = [text((f"{i + 1} ", "bold warn" if on and i == now.pick else "faint"), (t, "bold" if on and i == now.pick else ""), on=f"pick {i} {a.mind} {a.name}", fill="mark" if on and i == now.pick else "") for i, (t, _) in enumerate(picks(a))]
    how = "enter answers, esc leaves it" if on else "tab or a click answers"
    rows.append(box(column(text((a.mind, "bold warn"), (" asks", "dim"), right=(f"since {seconds(int(a.lasted))} ", "dim"), cut=True), markdown(a.words[2]), *those, text((how, "faint"))), edge="bar", style="warn", on=f"answer {a.mind} {a.name}"))
  if rows: again(1 - me.now % 1)
  return column("" if going() else None, *rows) if rows else None

@part("notices")
def told(): return column(*[text((said, style), lead=" ", most=6) for said, style, _ in notices]) if notices else None

# The input.

draft = state("draft", text="", caret=0)
past = state("past", said=[])
now = types.SimpleNamespace(back=0, held="", pick=0, shut="", quit=0.0, halt=0.0, answers=None, seek=None, looks=False)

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
  """The sign and the word that the caret stands after, when a sign began it."""
  m = re.search(r"(?:^|(?<=\s))([/$@])([^\s]*)$", draft.text[:draft.caret])
  if not m or m[1] == "/" and m.start() or m[0] == now.shut: return None
  return m[1], m[2], m.start()

def found():
  """What completes that word: names that start with it before those that hold it."""
  at = word()
  f = at and sorts("complete").get(at[0])
  got = f and call("complete", f, at[1]) or []
  low = at[1].lower() if at else ""
  return sorted([g for g in got if low in g[0].lower()], key=lambda g: (not g[0].lower().startswith(low), g[0]))[:200]

@complete("/")
def commands(_): return [[n, (inspect.getdoc(f) or "").split("\n")[0]] for n, f in sorts("command").items()]

@part("list")
def listed():
  got = found()
  if not got: return None
  now.pick %= len(got)
  lo = max(0, min(now.pick - 3, len(got) - 8))
  wide = max(len(g[0]) for g in got) + 3
  rows = [row(text((word()[0] + name, "bold accent" if i == now.pick else ""), w=wide, cut=True), text((about, "dim"), grow=True, cut=True), fill="mark" if i == now.pick else "", left=1) for i, (name, about) in enumerate(got[lo:lo + 8], lo)]
  return column(*rows, text((f" {now.pick + 1} of {len(got)}", "faint")) if len(got) > 8 else None)

@part("input")
def typed():
  a = turned()
  if now.seek is not None: return box(edit(now.seek, len(now.seek), hint="Find in this session"), title=(" find ", "warn"), edge="round", style="warn", lead=("› ", "warn"))
  return box(edit(draft.text, draft.caret, hint="Say what you want done" if not a else "Choose, or type a number" if picks(a) else "Type your answer", most=max(3, me.height // 3), lead=("› ", "warn" if a else "accent")), title=(f" answer {a.mind} ", "warn") if a else None, edge="round", style="warn" if a else "accent" if me.focused else "line")

@part("foot")
def foot():
  if now.quit > me.now: again(now.quit - me.now); return text(("ctrl+c again closes the window. What runs goes on.", "warn"), lead="  ")
  left = [("enter", "dim"), (" send  ", "faint"), ("shift+enter", "dim"), (" new line  ", "faint"), ("/", "dim"), (" commands", "faint")]
  if now.halt > me.now: again(now.halt - me.now); return text(("esc again stops all that runs", "warn"), lead="  ")
  if now.seek is not None: left = [("enter ↑", "dim"), (" older  ", "faint"), ("↓", "dim"), (" newer  ", "faint"), ("esc", "dim"), (" ends", "faint"), ("   looks further back " + spin() if now.looks else "", "warn")]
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
  if got and at[1] != got[now.pick % len(got)][0]: return tab()
  said = draft.text.strip()
  if not said: return
  if draft.text[:draft.caret].endswith("\\"): return change(draft.caret - 1, draft.caret, "\n")
  if said[0] == "/" and re.match(r"/\w*( |$)", said):
    if not order(said): return
  else:
    where.at, where.skip = None, 0
    send(say=said, to="")
  past.said = [p for p in past.said if p != said][-499:] + [said]
  now.back = 0
  fill("")
  save()

@key("tab")
def tab():
  got, at = found(), word()
  if got: return change(at[2] + 1, draft.caret, got[now.pick % len(got)][0] + " ")
  those = [(a.mind, a.name) for a in questions()] + [None]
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
  """Stop acts. A reply that belongs to a request takes the request with it, since its mind would ask again at once."""
  names = {(a.mind, a.by if a.kind == "reply" and a.by != "room" else a.name) for a in those}
  for mind, name in names: send(stop=name, to=mind)
  notice("stopped " + ", ".join(f"{short(''.join(s for s, _ in pieces(label(a))), 40)} after {seconds(a.lasted)}" for a in those), "warn")

# Search.

def words_of(i):
  if i.sort == "work": return " ".join(f"{' '.join(map(str, a.words))} {a.value}" for a in i.acts if a.kind != "reply")
  return i.act.words[2] if i.sort == "ask" else i.text

def find(step):
  """Go to the next item that holds what is sought, back in time when step is 1. Where none is left, older facts are asked for."""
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
  if what == "answer": now.answers, now.pick = tuple(which.split(" ")), 0; return
  if what == "pick":
    i, mind, name = which.split(" ")
    return answer(acts[mind, name], picks(acts[mind, name])[int(i)][1])
  if what == "open": folds[which] = not folds.get(which); me.dirty = True; return
  if what != "fold": return False
  item = next(i for i in items if i.key == which)
  folds[which] = not folds.get(which, not all(a.end is not None for a in item.acts))
  me.dirty = True

@on("refused")
def back(one, why):
  if one and one.get("text") and not draft.text: fill(one["text"])

@command
def quit():
  """Close this window. The session goes on without it."""
  save()
  do("quit")

@command
def stop(name="", mind="main"):
  """End what runs: one act by its name, or all that a mind does."""
  which = [a for a in running() if a.name == name] if name else [a for a in running(mind) if a.kind != "prompt"]
  if not which: return notice(f"nothing named {name} runs" if name else "nothing runs", "warn")
  halt(which)

@command
def help():
  """Say what each command does."""
  put("talk", me.now, who="furb", mine=False, to="", about="", text="\n".join(f"- `/{n}` {(inspect.getdoc(f) or '').split(chr(10))[0]}" for n, f in sorts("command").items()))

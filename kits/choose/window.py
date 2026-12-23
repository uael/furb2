"""choose in the window: what an agent asks people is a card with what each answer does and shows. It takes no key before tab or a press, so a message that is typed stays one, and what is chosen or typed in it outlives a restart."""

which = state("choice", at="")

def first_programs(a): return next((x for x in a.words[3] if isinstance(x, dict)), {}) if len(a.words) > 3 else {}

def form(a):
  """What a question takes: its answers with their values, whether several count, whether his own words do, and what the agent says of each."""
  answer_type, said, parts, step = a.words[1], first_programs(a), [], 0
  if answer_type[:1] == "{":
    its = ast.parse(answer_type, mode="eval").body
    parts, step = [k.value for k in its.keys], kept.get(f"choice {name(a)}", {}).get("step", 0)
    if parts: answer_type = ast.get_source_segment(answer_type, its.values[step])
  many = bool(re.match(r"list\[(typing\.)?Literal\[", answer_type))
  found = re.fullmatch(r"(?:typing\.)?Literal(\[.*\])( \| str)?", answer_type[5:-1] if many else answer_type, re.S)
  values = {str(v): v for v in ast.literal_eval(found[1])} if found else {"yes": True, "no": False} if answer_type == "bool" else {"done": None} if answer_type == "None" else {}
  return types.SimpleNamespace(parts=parts, step=step, answer_type=answer_type, many=many, values=values, names=[*values], own=not values or bool(found and found[2]), looks=said.get("looks", {}), best=said.get("best", []), until=said.get("until"))

def held(a, f):
  """What this person did with a question so far: the answer that he stands on, those that he marked, and his own words."""
  return state(f"choice {name(a)}", **begun(f), step=0, given={})

def begun(f):
  first = [i for i, name in enumerate(f.names) if name in f.best]
  return {"at": (first or [0])[0], "marks": first if f.many else [], "text": "", "caret": 0}

def goes(a, s, step):
  """To another part of an answer that has several."""
  s.step = step
  for k, v in begun(form(a)).items(): setattr(s, k, v)

def sent(): return {(p["line"].get("to"), p["line"].get("answered")): p for p in state("sent").values()}
def waiting(): return [a for a in questions() if (a.agent, a.name) not in sent()]
def name(a): return f"{a.agent} {a.name}"
def asker(a): return (a.agent if a.agent != "main" else agents.get("main", {}).get("model") or "furb", "bold warn")
def width(): return me.width - 2 * edge() - 4

def current(those):
  """The question of the card. One that ended under the hands of this person stays until he goes on, so what he types then goes nowhere else."""
  last = calls.get(tuple(which.at.split(" "))) if which.at else None
  if takes.on and last and last.end is not None: return last
  return next((a for a in those if name(a) == which.at), those[0] if those else None)

def turn(step, wrap=True):
  """Go to another open question. Past the last one the keys go back to the message."""
  those = waiting()
  at = next((i for i, a in enumerate(those) if name(a) == which.at), -1) + step
  takes.on = bool(those) and (wrap or 0 <= at < len(those))
  which.at = name(those[at % len(those)]) if those else ""

def leave(a):
  """Go on from a question that somebody else answered. His own words become his message, when he has none."""
  words, draft = (kept.pop(f"choice {name(a)}", None) or {}).get("text"), state("draft")
  if words and not draft.text: draft.text, draft.caret = words, len(words)
  which.at = ""
  turn(1, wrap=False)

def answer(a, f, s):
  words = s.text.strip()
  if f.many:
    value = [f.values[f.names[i]] for i in sorted(s.marks)] + [words] * bool(words)
    if not value: return notice("space marks an answer first", "warn", 4)
  elif s.at < len(f.names): value = f.values[f.names[s.at]]
  elif not words: return notice("type your answer first", "warn", 4)
  elif f.values or f.answer_type == "str": value = words
  else:
    try: value = {"int": int, "float": float}.get(f.answer_type, ast.literal_eval)(words)
    except (ValueError, SyntaxError): return notice(f"it asks for {f.answer_type}", "warn", 4)
  if f.parts:
    s.given = {**s.given, f.parts[f.step]: value}
    if f.step + 1 < len(f.parts): return goes(a, s, f.step + 1)
    value = s.given
  before = [name(b) for b in waiting()]
  send(answer=a.name, to=a.agent, value=value)
  notice(f"answered {a.agent}: {told(value)}", "", 4)
  rest = [b for b in before[before.index(name(a)) + 1:] + before if b != name(a)]
  which.at, takes.on = rest[0] if rest else "", bool(rest)

def told(value): return short(", ".join(f"{k}: {told(v)}" for k, v in value.items()) if isinstance(value, dict) else ", ".join(map(str, value)) if isinstance(value, list) else {True: "yes", False: "no"}.get(value, value) if isinstance(value, bool) else value)

def pick(a, f, s, i):
  s.at = i
  if f.many and i < len(f.names): s.marks = sorted({*s.marks} ^ {i})

def takes(key, *x):
  """The keys while this person answers."""
  a = current(waiting())
  if not a: takes.on = False; return press(key, *x)
  if a.end is not None: return leave(a) if key in ("enter", "esc", "tab", "ctrl+c") else below(key, *x) if key != "type" else None
  f = form(a); s = held(a, f); n = len(f.names)
  own, lo, hi = f.own and s.at == n, s.text[:s.caret], s.text[s.caret:]
  if key == "type" and not own and len(x[0]) > 1:  # fast keys come as one text, and each has its own meaning
    for sign in x[0]: takes(key, sign)
    return
  match key:
    case "enter": answer(a, f, s)
    case "esc" | "ctrl+c": takes.on = False
    case "tab": turn(1, wrap=False)
    case "shift+tab": turn(-1, wrap=False)
    case "up" | "down": s.at = (s.at + (1 if key == "down" else -1)) % (n + f.own)
    case "left" | "right" if not own or not s.text: turn(1 if key == "right" else -1)
    case "type" if not own and x[0] == " ": pick(a, f, s, s.at) if f.many else None
    case "type" if not own and x[0].isdecimal() and 0 < int(x[0]) <= n + f.own: pick(a, f, s, int(x[0]) - 1)
    case "type" | "paste" if not f.own: s.at = next((i for i, one in enumerate(f.names) if one.lower().startswith(x[0].lower())), s.at)
    case "type" | "paste": s.text, s.caret, s.at = lo + x[0] + hi, s.caret + len(x[0]), n
    case "backspace" if own and lo: s.text, s.caret = lo[:-1] + hi, s.caret - 1
    case "backspace" if f.step and not (own and hi): goes(a, s, f.step - 1)
    case "delete" if own: s.text = lo + hi[1:]
    case "left" | "right": s.caret = min(max(s.caret + (1 if key == "right" else -1), 0), len(s.text))
    case "home" | "ctrl+a": s.caret = 0
    case "end" | "ctrl+e": s.caret = len(s.text)
    case "ctrl+u": s.text, s.caret = hi, 0
    case "shift+enter" | "alt+enter" | "ctrl+j" if f.own: s.text, s.caret, s.at = lo + "\n" + hi, s.caret + 1, n
    case _: below(key, *x)
takes.on = False

def below(key, *x):
  """What the card has no use for goes where it goes without it, such as the wheel."""
  takes.on = False
  press(key, *x)
  takes.on = True

@click("choice")
def presses(on):
  what, _, rest = on.partition(" ")
  a = current(waiting())
  if not a: return
  was, takes.on, which.at = takes.on, True, rest if what == "turn" else name(a)
  if what == "key": return takes(*rest.split("="))
  if what == "step" and a.end is None: goes(a, held(a, form(a)), int(rest))
  if what == "pick" and a.end is None:
    f = form(a); s = held(a, f); i = int(rest)
    if was and not f.many and s.at == i < len(f.names): return answer(a, f, s)
    pick(a, f, s, i)

@tip("choice")
def _(on): return {"pick": "press chooses it, and a second press answers", "turn": "press shows this question", "step": "press changes this part", "on": "press to answer"}.get(on.split(" ")[0])

def one(i, f, s, on):
  """An answer: its number, its name, whether the agent recommends it, and what it does."""
  here, label = on and s.at == i, f.names[i]
  mark = ("[✓] " if i in s.marks else "[ ] ") if f.many else ""
  about = f.looks.get(label, ["", ""])[0]
  return text((re.sub(rf"^{i + 1}[.)] ", "", label), "bold"), ("  recommended" if label in f.best else "", "accent"), (f"  {about}" if about else "", "dim"), lead=(f"{'›' if here else ' '} {i + 1}  {mark}", "bold warn" if here else "good" if i in s.marks else "dim"), fill="mark" if here else "", on=f"choice pick {i}")

def tall(node, wide):
  """About how many rows a widget takes."""
  kind, _, inside, *_ = node
  if kind == "t": return 1 + sum(len(piece[0]) for piece in inside) // wide
  rows = [tall(one, wide) for one in (inside if kind in "cr" else [inside])]
  return max(rows, default=0) if kind == "r" else sum(rows)

def body(a, f, s, on):
  """The answers with the preview of the one that he stands on: beside them where the window is wide, else below."""
  n = len(f.names)
  fit = max(2, me.height // 3)
  first = max(0, min(min(s.at, n - 1) - fit // 2, n - fit))
  rows = [one(i, f, s, on) for i in range(first, min(first + fit, n))]
  if n > fit: rows.append(text((f"{first + 1} to {min(first + fit, n)} of {n}", "faint"), lead="     "))
  if f.own and on and s.at == n: rows.append(edit(s.text, s.caret, hint="Type your own answer", most=max(3, me.height // 4), lead=pieces((f"› {n + 1}  ", "bold warn"))))
  elif f.own: rows.append(text((short(s.text) or "Type your own answer", "" if s.text else "faint"), lead=(f"  {n + 1}  ", "dim"), cut=True, on=f"choice pick {n}"))
  narrow, beside = width() < 82, width() * 2 // 5
  inner, most = (width() if narrow else width() - beside - 2) - 5, max(4, me.height // 3)
  looks = {label: markdown(look[1], inner) for label, look in f.looks.items() if look[1]}
  if not looks: return rows
  high = min(most, max(tall(one, inner) for one in looks.values()))
  shown = looks.get(f.names[s.at]) if s.at < n else None
  # The tallest preview gives the card its height, so no answer moves away under a second press.
  shown = column(*[""] * (high + 2)) if not shown else box(row(column(shown, most=most, grow=True), column(*[""] * high, w=1)), title=(f" {short(f.names[s.at], 40)} ", "dim"), edge="round", style="line")
  if narrow: return [*rows, shown]
  return [row(column(*rows, w=beside), text(" ", w=2), column(shown, grow=True))]

@widget("questions")
def cards():
  """The open questions as one card, with a tab for each when there are several."""
  for k in [k for k in kept if k.startswith("choice ") and (a := calls.get(tuple(k.split(" ")[1:]))) and a.end is not None and not (takes.on and k[7:] == which.at)]: del kept[k]; me.dirty = True
  those = waiting()
  a = current(those)
  late = [text((f"your answer goes out once the session is back: {told(p['line']['value'])}", "warn"), lead="  ", cut=True) for (_, id), p in sent().items() if id and not p["got"] and not me.linked]
  if a and takes not in dialogs: dialogs.append(takes)
  if not a:
    takes.on = False
    if takes in dialogs: dialogs.remove(takes)
    return column(*late) if late else None
  again(1 - me.now % 1)
  f, on = form(a), takes.on
  if on: which.at = name(a)
  if a.end is not None:
    why = f"{a.answered} answered first: {told(a.value)}" if a.answered else f"it is over: {a.error or told(a.value)}"
    return column(*late, plate(column(text(asker(a), (" asked", "dim")), markdown(a.words[2]), "", text((why, "dim"))), "fill", edge="bar", style="warn"))
  s = held(a, f)
  wide = max(6, min(24, width() // len(those) - 5))
  title = lambda b: short(re.sub(r"[*`#]", "", str(b.words[2])).strip().split("\n")[0], wide)
  tabs = [row(*[text(("● " if b is a else "○ ", "warn" if b is a else "faint"), (title(b) + "   ", "bold" if b is a else "dim"), cut=True, on=f"choice turn {name(b)}") for b in those]), ""] if len(those) > 1 else []
  left = [] if on else [("tab or a press answers it   ", "faint")]  # in the head, so the card keeps its height when it takes the keys
  left += [(f"{told(f.best)} holds in {seconds(int(f.until - me.now))}", "warn") if f.until else (seconds(int(a.lasted)) if a.lasted >= 1 else "", "dim")]
  parts = [text((f"{part}  ", "dim"), told(s.given[part]), lead="  ", cut=True, on=f"choice step {i}") for i, part in enumerate(f.parts[:f.step])]
  if f.parts: parts.append(text((f.parts[f.step], "bold"), (f"  {f.step + 1} of {len(f.parts)}", "faint"), lead="  "))
  return column(*late, "", plate(column(text(asker(a), (" asks", "dim"), right=left, cut=True), *tabs, markdown(a.words[2]), "", *parts, *body(a, f, s, on)), "fill", edge="bar", style="warn", on="choice on"))

@wrap("input")
def rests(below):
  """While he answers, his message waits. Its place stays, so no choice moves away between two presses."""
  if not takes.on: return below
  draft = state("draft").text
  a = current(waiting())
  return plate(column(text(*[("your message waits: ", "faint"), (short(draft), "dim")] if draft else [("Choose above, or type its number", "faint")], cut=True), *(["", text(("answers ", "dim"), (a.agent if a else "", "warn"))] * (me.height >= 20))), "fill", edge="bar", style="warn")

@wrap("foot")
def presses(below):
  if not takes.on: return below
  a = current(waiting())
  if not a: return below
  if a.end is not None: keys = [("enter", "goes on", "enter")]
  else:
    f = form(a)
    keys = [("enter", "goes on" if f.step + 1 < len(f.parts) else "answers", "enter"), *[("↑ ↓", "choose", "down")] * (len(f.names) > 1), *[("space", "marks", "type= ")] * f.many, *[("tab", "next", "tab")] * (len(waiting()) > 1), *[("backspace", "the part before", "backspace")] * bool(f.step), ("esc", "to your message", "esc")]
  return hints(*keys, on="choice key")

@on("refused")
def first(one, why):
  """Somebody else was faster."""
  line = (one or {}).get("line", {})
  a = calls.get((line.get("to"), line.get("answered")))
  if a and a.answered: notice(f"{a.answered} answered first: {told(a.value)}", "warn", 10)

@on("line")
def ended(said):
  """The room says several answers in words, and that a time ran out."""
  f = said.get("entry") or {}
  kind, *w = f.get("said") or [""]
  a = calls.get((f["agent"], w[-1 if kind == "stop" else 1])) if kind in ("answered", "stop") else None
  if a and kind == "answered" and isinstance(a.value, (list, dict)): a.value = told({k: a.value[k] for k in form(a).parts or a.value} if isinstance(a.value, dict) else a.value)
  if a and kind == "stop" and a.kind == "ask" and (until := first_programs(a).get("until")) and (a.end or 0) >= until: a.error = f"nobody answered in time, so {told(first_programs(a)['best'])} holds"

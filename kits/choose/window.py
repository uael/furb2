"""choose in the window: what an agent asks people is a card with what each answer does and shows. While the input is empty its keys choose there, a first letter makes a message as always, and what is chosen or typed in it outlives a restart."""

which = state("choice", at="", lent=False)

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
  return types.SimpleNamespace(parts=parts, step=step, answer_type=answer_type, many=many, values=values, names=[*values], own=not values or bool(found and found[2]), looks=said.get("looks", {}), best=said.get("best", []), weights=said.get("weights", {}), until=said.get("until"), final=said.get("final") if values else None)

def sends(f):
  """Whether a card has a button that sends. A press on an answer gives it at once where that is all there is to give, and chooses alone where he has more to give or to see first."""
  return bool(f.many or f.parts or f.final is not None or any(look[1] for look in f.looks.values()))

def submits(f, s):
  """The word on that button, and why it cannot be pressed yet."""
  words, lit = s.text.strip(), s.at
  n = len(s.marks) + bool(words)
  why = "" if n or lit < len(f.names) and not f.many else "mark an answer first" if f.many and f.names else "choose an answer first" if lit > len(f.names) else "type your answer first"
  if not f.many and lit == len(f.names) and not words: why = "type your answer first"
  return "Next" if f.step + 1 < len(f.parts) else f"Submit {n} answer{'s' * (n > 1)}" if f.many and n else "Submit", why

def button(f, s, on):
  """What sends, for who has a mouse or a finger, with its key beside it while the card has the keys."""
  word, why = submits(f, s)
  return [(f"  {word}  ", "dim mark" if why else "bold pick", "choice submit"), (f"  {why}" if why else f"  {keyed('enter')}" * on, "faint")]

def held(a, f):
  """What this person did with a question so far: the answer that he stands on, those that he marked, and his own words."""
  return state(f"choice {name(a)}", **begun(f), step=0, given={}, read=0, look=[0, 0], open=False, all=0)

def begun(f):
  first = [i for i, name in enumerate(f.names) if name in f.best and f.final is None]
  return {"at": len(f.names) + 1 if f.final is not None else (first or [0])[0],  # what nobody can undo is chosen by him alone, so no answer is lit
    "marks": first if f.many else [], "text": "", "caret": 0}

def goes(a, s, step):
  """To another part of an answer that has several."""
  s.step = step
  for k, v in begun(form(a)).items(): setattr(s, k, v)

def sent(): return {(p["line"].get("to"), p["line"].get("answer")): p for p in state("sent").values()}
def put_off():
  """The questions that he put off, with those whose word is still on its way. The one that has the keys is none: its agent says so a moment after the press that took it up."""
  goes_ = {(p["line"].get("to"), p["line"].get("command")) for p in state("sent").values()}
  off = {(a.agent, id) for a in asked_here() for id in (posture(a.words) or {}).get("leaves", ())}
  return [a for a in asked_here() if not posture(a.words) and not (takes.on and name(a) == which.at) and (a.agent, f"/later on=no {a.name}") not in goes_ and ((a.agent, a.name) in off or (a.agent, f"/later {a.name}") in goes_)]
def numbers():
  """The number of each open question. It keeps it while it is open, and one that comes again takes its old one, so an answer by a number never goes to another question."""
  own, those = state("choice numbers", of={}), [a for a in asked_here() if not posture(a.words)]
  if not those: return {}  # as in the first frame after a restart, before the session has told what is open
  of = {**own.of} if any(name(a) in own.of for a in those) else {}
  for a in those:
    held_, before = [of[name(b)] for b in those if name(b) in of], of.get(f"{a.agent} {first_programs(a).get('again')}")
    if name(a) not in of: of[name(a)] = before if before and before not in held_ else max(held_, default=0) + 1
  if of != own.of: own.of = of
  return of
def in_order():
  of = numbers()
  return sorted((a for a in asked_here() if not posture(a.words)), key=lambda a: of[name(a)])
def waiting():
  off = [name(a) for a in put_off()]
  return [a for a in in_order() if (a.agent, a.name) not in sent() and name(a) not in off]
def name(a): return f"{a.agent} {a.name}"
def asker(a): return (a.agent, "bold warn")
def width(): return me.width - 2 * edge() - 4
@once
def under():
  """How many rows above the input a list hides, one that stands open behind `/` or `@`. The card ends above them, and leaves these rows empty, so the page stands as high as before."""
  return tall(column(show("list")), me.width)
def room_(): return me.height - under()
def spare(n): return room_() - n - (me.width < 88) - (me.width < 56)  # the rows that n others leave: the keys at the foot take a second one there, and a third
def reach(f): return width() * 2 // 5 if width() >= 82 and any(look[1] for look in f.looks.values()) else width()  # how wide an answer is: a preview has the rest
def stacked(f):
  """Whether what is said of an answer stands below its name: one that has no room beside it puts all of them there, so they read alike."""
  return any(said and 9 + 4 * bool(f.many) + len(label + said) + 13 * (label in f.best) + 6 * (label in f.weights) > reach(f) for label, (said, *_) in f.looks.items())

def current(those):
  """The question of the card. One that ended under the hands of this person stays until he goes on, so what he types then goes nowhere else."""
  last = calls.get(tuple(which.at.split(" "))) if which.at else None
  if takes.on and last and last.end is not None and not idle(last): return last
  return next((a for a in those if name(a) == which.at), those[0] if those else None)

def idle(a):
  """Whether a question took the keys by itself and he said nothing in it. When its time runs out then, it goes, and he is asked for no press."""
  return which.lent and not held(a, form(a)).text

def turn(step, wrap=True):
  """Go to another open question, or first back to the one in the card while the message has the keys. Past the last one the keys go back to the message."""
  those = waiting()
  here = next((i for i, a in enumerate(those) if name(a) == which.at), None)
  at = -1 + step if here is None else here + step * bool(takes.on)
  takes.on = bool(those) and (wrap or 0 <= at < len(those))
  which.at, which.lent = name(those[at % len(those)]) if those else "", False

def saves(key):
  """What he typed for a question that closed becomes his message, or is put by when he has begun another one."""
  words, (agent, id) = (kept.pop(key, None) or {}).get("text"), key[7:].split(" ")
  if which.at == key[7:]: which.at = ""
  if not words: return
  emit("refused", {"text": "", "line": {"to": agent, "answer": id, "value": words}}, "")  # as an answer that came too late
  if state("draft").text != words: notice(f"the question closed, and your words for it are kept: {'ctrl+s' if state('put by').text == words else keyed('up') + ' in an empty input'} brings them back", "warn", 20)

def leave(a):
  """Go on from a question that somebody else answered."""
  saves(f"choice {name(a)}")
  which.at = ""
  turn(1, wrap=False)

def shows(those):
  """An empty input lends its keys to the first question of this page that he did not put aside, and takes them back when he goes to another page. It waits a second, for who was about to press enter."""
  gone = which.lent and calls.get(tuple(which.at.split(" ")))
  if takes.on and which.lent and (not show("lends", takes) or gone and (gone.agent != view.agent or gone.end is not None and idle(gone))): takes.on = which.lent = False
  if takes.on or not show("lends", takes): return
  a = next((a for a in those if a.agent == view.agent and name(a) not in takes.aside), None)
  if a and a.lasted < 1: return again(1.02 - a.lasted)
  if a: which.at, takes.on, which.lent = name(a), True, True

def aside():
  """The keys go back to the message, until he turns to a question himself."""
  takes.on = which.lent = False
  takes.aside |= {name(a) for a in waiting()}

def answer(a, f, s):
  words = s.text.strip()
  if why := submits(f, s)[1]: return notice(why, "warn", 4)
  if f.many: value = [f.values[f.names[i]] for i in sorted(s.marks)] + [words] * bool(words)
  elif s.at < len(f.names): value = f.values[f.names[s.at]]
  elif f.values or f.answer_type == "str": value = words
  else:
    try: value = {"int": int, "float": float}.get(f.answer_type, ast.literal_eval)(words)
    except (ValueError, SyntaxError): return notice(f"it needs {SORTS.get(f.answer_type, f.answer_type)}", "warn", 4)
  if f.parts:
    s.given = {**s.given, f.parts[f.step]: value}
    if f.step + 1 < len(f.parts): takes.since = me.now; return goes(a, s, f.step + 1)
    value = s.given
  send(answer=a.name, to=a.agent, value=value)
  kept.pop(f"choice {name(a)}", None)
  back = words and words == (value[-1] if f.many else value) and re.search(r"[?？]\W*$", words)
  notice(f"asked {a.agent} back, and the question returns with the reply: {told(words)}" if back else f"answered {a.agent}: {told(value)}", "", 8 if back else 4)
  onward(a)

def onward(a):
  """The next question has the keys once one left the card."""
  before = [name(b) for b in in_order()]
  at, still = before.index(name(a)) if name(a) in before else 0, [name(b) for b in waiting() if b is not a]
  rest = [b for b in before[at + 1:] + before[:at] if b in still]
  which.at, takes.on, takes.since = rest[0] if rest else "", bool(rest), me.now

def puts_off(a):
  send(command=f"/later {a.name}", to=a.agent)
  onward(a)

def meant(a, said):
  """What some words of a message answer to a question: its value, and whether the question offers it. None when it takes no such words."""
  f = form(a)
  if f.parts: return None
  low_ = {n.casefold(): n for n in f.names}
  def one_(said):
    word = said.strip().casefold().rstrip(".!")
    if word.isdecimal() and 0 < int(word) <= len(f.names): return f.names[int(word) - 1]
    near = [n for k, n in low_.items() if word and k.startswith(word)]
    return low_.get(word) or (near[0] if len(near) == 1 else None)
  if f.many:
    those = [one_(x) for x in re.split(r"\s*(?:,|\+|&|\band\b)\s*", said) if x]
    if those and all(those): return [f.values[x] for x in dict.fromkeys(those)], True
  elif hit := one_(said): return f.values[hit], True
  if not f.own or f.answer_type not in ("str",) and not f.values: return None
  return [said] if f.many else said, False

def elsewhere(a):
  """Whether this page is that of another agent, so the question of `a` stands there as one row until he opens it: whole, it took half of the page of each agent."""
  return a and a.end is None and not takes.on and view.agent != me.first and not any(b.agent == view.agent for b in waiting())

def numbered(words):
  """The open questions that one message answers by their numbers, each with its value. Two at least, and one of them by an answer that it offers: a list of other things stays a message, and so does one with a blank in front."""
  of = numbers()
  those = {of[name(a)]: a for a in waiting()}
  if len(those) < 2 or not words[:1].isdecimal() or elsewhere(current(waiting())): return []
  found = [re.fullmatch(r"(\d+)(?:\s*[.):=]\s*|\s+)(\S.*)", part.strip(), re.S) for part in re.split(r"(?:\n+|[,;.]\s+|\s+and\s+)(?=\d+\s*[.):=\s])", words)]
  if len(found) < 2 or not all(found) or len({m[1] for m in found}) < len(found) or not all(int(m[1]) in those for m in found): return []
  got = [(those[int(m[1])], meant(those[int(m[1])], m[2].strip())) for m in found]
  return [(a, one[0]) for a, one in got] if all(one for _, one in got) and any(one[1] for _, one in got) else []

@key("enter")
def several():
  """One message with the numbers of several questions answers each of them."""
  draft = state("draft")
  if not (got := numbered(draft.text)): return False
  for a, value in got: send(answer=a.name, to=a.agent, value=value)
  notice(f"answered {len(got)} questions: {', '.join(told(value) for _, value in got)}", "", 6)
  state("past").said = [*state("past").said, draft.text]
  draft.text, draft.caret = "", 0

def bare(words): return re.sub(r"`([^`]+)`", r"\1", str(words))  # where a name stands in a row of one ink
def told(value): return bare(short(", ".join(f"{k}: {told(v)}" for k, v in value.items()) if isinstance(value, dict) else ", ".join(map(str, value)) if isinstance(value, list) else {True: "yes", False: "no"}.get(value, value) if isinstance(value, bool) else value))

def pick(a, f, s, i):
  s.at = i
  if f.many and i < len(f.names): s.marks = sorted({*s.marks} ^ {i})

def edited(key, words, at):
  """These words and the caret after a key that edits, by the keys of the input itself. None for any other key."""
  return edit_by(words, at, key) if edits(words, at, key) else None

def takes(key, *x):
  """The keys while this person answers."""
  a = current(waiting())
  if not a: takes.on = False; return press(key, *x)
  if key in ("enter", "ctrl+c", "ctrl+l") and me.now - takes.since < 0.5: takes.since = me.now; return  # a second press on the question before, or one that is held, never answers this one
  was, takes.since, takes.typed = takes.typed, 0, None
  if which.lent and key in ("type", "paste"):  # what no choice takes begins a message, unless he stands on his own answer
    f = form(a); s = held(a, f)
    if not (f.own and s.at == len(f.names)):
      _, typed, _, *stood = was if was and was[0] == name(a) and me.now - was[2] < 2 else (name(a), "", 0, s.at, s.marks)
      if key == "type" and (x[0].isdecimal() and 0 < int(x[0]) <= len(f.names) + f.own or f.many and x[0] == " "): takes.typed = name(a), typed + x[0], me.now, *stood
      else:  # a digit that more follows at once chose nothing: it begins his message
        s.at, s.marks = stood
        takes.on = which.lent = False
        return press(key, typed + x[0])
  if a.end is not None: return leave(a) if key in ("enter", "esc", "tab", "ctrl+c") else below(key, *x) if key != "type" and not edited(key, "", 0) else None
  f = form(a); s = held(a, f); n = len(f.names)
  own, lo, hi = f.own and s.at == n, s.text[:s.caret], s.text[s.caret:]
  if key == "type" and not own and len(x[0]) > 1:  # fast keys come as one text, and each has its own meaning
    for sign in x[0]: takes(key, sign)
    return
  if s.open and "all" in cuts:  # he reads, and only a key that chooses or goes back leads to the answers
    if key in ("pageup", "pagedown") and reads(s, 9 if key == "pagedown" else -9) or key == "pagedown": return
    s.open = False
    if key in ("enter", "esc", "pageup"): return
  match key:
    case "enter": answer(a, f, s)
    case "esc": aside()
    case "ctrl+c" if s.text: s.text, s.caret = "", 0
    case "ctrl+c": send(stop=a.name, to=a.agent); onward(a)  # its program ends there, and its agent waits for his words
    case "ctrl+l": puts_off(a)
    case "tab" | "shift+tab":
      if which.lent and len(waiting()) == 1: which.lent = False; return  # it has the keys already, and tab was always the way to them
      turn(1 if key == "tab" else -1, wrap=False)
      if not takes.on: aside()
    case "pageup" | "pagedown" if reads(s, 9 if key == "pagedown" else -9): return
    case "up" | "down": s.at = ((s.at if s.at <= n else -(key == "down")) + (1 if key == "down" else -1)) % (n + f.own)
    case "left" | "right" if not own or not s.text: turn(1 if key == "right" else -1)
    case "type" if not own and x[0] == " ": pick(a, f, s, s.at) if f.many else None
    case "type" if not own and x[0].isdecimal() and 0 < int(x[0]) <= n + f.own: pick(a, f, s, int(x[0]) - 1)
    case "type" | "paste" if not f.own: s.at = next((i for i, one in enumerate(f.names) if one.lower().startswith(x[0].lower())), s.at)
    case "type" | "paste": s.text, s.caret, s.at = lo + x[0] + hi, s.caret + len(x[0]), n
    case "backspace" if f.step and not (own and s.text): goes(a, s, f.step - 1)
    case "shift+enter" | "alt+enter" | "ctrl+j" if f.own: s.text, s.caret, s.at = lo + "\n" + hi, s.caret + 1, n
    case _ if got := edited(key, s.text, s.caret):  # his message below never changes under the keys of the card
      if own: s.text, s.caret = got
    case _: below(key, *x)
takes.lasts = True  # it stands again after a restart
takes.on, takes.aside, takes.since, takes.typed = False, set(), 0, None

def below(key, *x):
  """What the card has no use for goes where it goes without it, such as the wheel."""
  takes.on = False
  press(key, *x)
  takes.on = True

@click("choice")
def presses(on):
  what, _, rest = on.partition(" ")
  if what == "take":
    a = next((a for a in put_off() if name(a) == rest), None)
    if a: send(command=f"/later on=no {a.name}", to=a.agent); which.at, takes.on, which.lent = rest, True, False
    return
  a = current(waiting())
  if not a: return
  dialogs[:] = [*(d for d in dialogs if d is not takes), takes]
  takes.on, which.lent, which.at = True, False, rest if what == "turn" else name(a)
  if what == "key": return takes(*rest.split("="))
  if what == "step" and a.end is None: goes(a, held(a, form(a)), int(rest))
  if what not in ("pick", "submit") or a.end is not None: return
  f = form(a); s = held(a, f)
  early = a.lasted < 0.7 or me.now - takes.since < 0.5  # a press that was meant for what stood here before gives no answer
  if what == "submit":
    if early and not submits(f, s)[1]: takes.since = me.now
    else: answer(a, f, s)
  elif sends(f) or early or int(rest) == len(f.names): pick(a, f, s, int(rest))
  else: s.at = int(rest); answer(a, f, s)

@tip("choice")
def _(on):
  what, _, rest = on.partition(" ")
  if what in ("pick", "on", "submit") and (a := current(waiting())) and a.end is None:
    f = form(a)
    if what == "submit": return submits(f, held(a, f))[1] or "click to answer"
    if what == "pick" and int(rest) == len(f.names): return "click to type your own answer"
    if f.many: return "click an answer to mark it"
    return f"click an answer to {'choose' if sends(f) else 'give'} it" if f.names else "click to answer"
  return {"turn": "click to see this question", "step": "click to change this part", "take": "click to answer it now"}.get(what)

SORTS = {"int": "a whole number", "float": "a number"}

def wanted_word(f):
  """What the empty field asks for: a number is wanted before he typed a word, and not after."""
  return "Type your own answer" if f.values or f.answer_type == "str" else f"Type {SORTS.get(f.answer_type) or f'an answer, as {f.answer_type}'}"

def one(i, f, s, on, how=2):
  """An answer: its number, its name, whether the agent recommends it, what speaks for and against it, and its weight at the right, below those of the others. With how=1 it has its name alone, and with 0 one row."""
  here, label = on and s.at == i, f.names[i]
  ink = "bold warn" if here else "good" if i in s.marks else "dim"
  about, best, side = f.looks.get(label, ["", ""])[0], "  recommended" if label in f.best else "", f"  {f.weights.get(label, 0):g} " * (label in f.weights)
  name_, lead_ = re.sub(rf"^{i + 1}[.)] ", "", label), 5 + 4 * bool(f.many)
  below_ = about and stacked(f)
  first_ = text(*map(tuple, inline(name_, "bold", f"choice pick {i}")), (best, "accent"), *[("  ", ""), *map(tuple, inline(about, "dim"))] * bool(about and not below_), lead=[(f"{'›' if here else ' '} {i + 1}  ", ink), *[icon("ticked" if i in s.marks else "unticked", ink)] * bool(f.many)], right=(side, "dim"), cut=not how)
  return column(first_, *[row(text("", w=lead_), text(*map(tuple, inline(about, "dim")), grow=True))] * bool(below_ and how > 1), fill="mark" if here else "fill", on=f"choice pick {i}")  # its ground is that of the card, so the whole of its rows lights under the pointer

rows_at = {}  # how many rows a part takes at a width, as [part, rows]: the parts of a text stay the same from frame to frame
def tall(node, wide):
  """How many rows a widget takes, as the window lays it out."""
  if (had := rows_at.get((id(node), wide))) and had[0] is node: return had[1]
  if len(rows_at) > 6000: rows_at.clear()
  kind, how, inside, *_ = node
  in_ = inner(how, wide)
  match kind:
    case "t": rows = len(broken(*lines_of(node, in_)))
    case "c": rows = sum(tall(one, in_) for one in inside)
    case "r": rows = max((tall(one, w) for one, w in zip(inside, widths(inside, in_))), default=0)
    case "b" | "m": rows = tall(inside, in_)
    case "e": rows = min(len(broken((inside or how.get("hint") or "") + " ", *[max(2, in_ - across(how.get("lead")))] * 2, True)), how.get("most") or 1)  # the caret stands behind the last letter
    case _: rows = 0
  rows = min(rows, how.get("most") or rows)
  rows_at[id(node), wide] = node, rows
  return rows

def across(those): return sum(len(piece[0]) for piece in pieces(those or ""))
def inner(how, wide): return max(1, wide - (how.get("left") or 0) - (how.get("inset") or 0) - across(how.get("before")) - across(how.get("after")))
def widths(those, wide):
  """How wide each widget of a row is. The widest gives first, of two the last, and what grows takes the rest."""
  has = [one[1].get("w") or 0 for one in those]
  while sum(has) > max(wide, 4 * len(has)): has[max(range(len(has)), key=lambda n: (has[n], n))] -= 1
  grows = [bool(one[1].get("grow")) for one in those]
  return [max(1, (wide - sum(has)) // sum(grows) if grow else w or wide) for w, grow in zip(has, grows)]
def lines_of(node, wide):
  """The words of a paragraph with the width of its first row and of the others."""
  _, how, inside = node
  most, right = max(2, min(how.get("measure") or wide, wide) - across(how.get("lead"))), min(across(how.get("right")), wide // 2)
  return "".join(piece[0] for piece in inside) if not how.get("cut") else "", max(2, min(most, wide - across(how.get("lead")) - right - 1)) if right else most, most

@functools.lru_cache(4000)
def broken(said, first, others, keep=False):
  """The rows of a paragraph as the places where each begins and ends. A row ends after a space, and inside of a word that is longer than a row. With keep, as in what he types, a word goes down with a space that has no room behind it."""
  rows, at, used, room = [], 0, 0, first
  for m in re.finditer(r"\n|[^ \n]* |[^ \n]+" if keep else r"\n| |[^ \n]+", said):
    n = m.end() - m.start()
    if m[0] == "\n" or m[0] == " " and used + 1 > room and not keep: rows.append((at, m.start())); at, used, room = m.end(), 0, others; continue
    if used and used + n > room: rows.append((at, m.start())); at, used, room = m.start(), 0, others
    while used + n > room: rows.append((at, at + room)); at += room; n -= room; room = others
    used += n
  return [*rows, (at, len(said))]

def between(node, wide, lo, hi):
  """A widget with its rows from lo to hi alone, so a text goes up row by row, also inside of a table or a plate."""
  kind, how, inside, *more = node
  in_ = inner(how, wide)
  match kind:
    case "c":
      at, some = 0, []
      for one in inside:
        n = tall(one, in_)
        if n and at < hi and at + n > lo: some.append(one if lo <= at and at + n <= hi else between(one, in_, lo - at, hi - at))
        at += n
      return [kind, how, some, *more]
    case "r": return [kind, how, [between(one, w, lo, hi) for one, w in zip(inside, widths(inside, in_))], *more]
    case "b": return [kind, how, between(inside, in_, lo, hi), *more]
    case "t" if not how.get("cut"):
      rows, indent = broken(*lines_of(node, in_))[max(0, lo):hi], across(how.get("lead"))
      if not rows: return [kind, {k: v for k, v in how.items() if k == "w"}, []]
      cut, at = [], 0
      for piece in inside:
        if said := piece[0][max(0, rows[0][0] - at):max(0, rows[-1][1] - at)]: cut.append([said, *piece[1:]])
        at += len(piece[0])
      return [kind, how if lo <= 0 else {**{k: v for k, v in how.items() if k not in ("lead", "right", "rest")}, "left": (how.get("left") or 0) + indent}, cut]
  return node

@widget("heights")
def _(those, wide): return [tall(one, wide) for one in those]  # how many rows each of them takes, for a kit that shows a part of a long text
@widget("part of")
def _(node, wide, lo, hi): return between(node, wide, lo, hi)

cuts = {}  # what of the card did not fit in this frame, and which of its rows stand there
def folded(node):
  """This part with one row in place of each image. That row opens it: an image that is cut to a strip shows nothing."""
  kind, how, inside, *more = node
  if kind not in ("c", "r", "b"): return node
  if kind == "b": return [kind, how, folded(inside), *more]
  if kind == "c" and len(inside) > 1 and inside[0][0] == inside[-1][0] == "t" and inside[0][2] and inside[0][2][0][1][:1] == "#":
    return text(tuple(inside[-1][2][0]), ("   press to see it", "faint", *inside[-1][2][0][2:]), cut=True)
  return [kind, how, [folded(one) for one in inside], *more]

def fitted(what, node, first, wide, high):
  """What has its own height in the card, and the words that say how to read the rest of it. It never takes more, or it would push the answers off the screen."""
  count = tall(node, wide)
  if count > high and me.cell and shots: node = folded(node); count = tall(node, wide)
  if count <= high: return column(node, most=high), None
  last = count - high
  first = min(first, last)
  cuts[what] = first, last, high
  way = [(f"{keyed(key)} {does}  ", "dim", f"choice key {key}") for key, does, more in (("pagedown", "more", first < last and not takes.on), ("pageup", "back", first)) if more]  # the foot has the first one while the card has the keys
  return level(between(node, wide, first, first + high), wide, high), [(f"{first + 1} to {first + high} of {count} lines   ", "faint"), *way]

def level(node, wide, high): return column(node, *[text("")] * (high - tall(node, wide)), most=high)

LINKED = re.compile(r"(?<!!)\[([^\]]+)\]\((?:file://)?((?![a-z]+://)[^)\s]+\.(md|markdown|txt|diff|patch))(?::\d+)*\)")
def linked(a):
  """The texts that a question links to, as [name, text], so he reads them where he answers."""
  those = {path: (name, kind) for name, path, kind in LINKED.findall(a.words[2])}
  return [(name, f"```diff\n{got[0][1]}\n```" if kind in ("diff", "patch") else got[0][1]) for path, (name, kind) in those.items() if (got := look(files=[path], most=400_000)) and got[0][1].strip()]
def asked(a):
  """What asks, and below it each text that it links to, whole."""
  made = [markdown(asks_first(str(a.words[2]).removesuffix(form(a).final or "").rstrip()), width())]  # why nobody can undo it stands at the answers
  for name_, said in linked(a): made += ["", text((name_, "dim")), *([] if said.startswith("# ") else [parted()]), markdown(said, width())]  # a title has a line of its own
  return column(*made)

def reads(s, by):
  """Move what did not fit: the question first, then the preview, and back the other way. It says whether anything moved."""
  if by > 0 and "shut" in cuts: s.open, s.all = True, 0; cuts.clear(); cuts["all"] = 0, 0, 0; return True
  for what in ("all", "read", "look") if by > 0 else ("look", "read", "all"):
    if what not in cuts: continue
    first, last, page = cuts[what]
    to = max(0, min(last, first + (by if abs(by) < 9 else max(1, page - 1) * (1 if by > 0 else -1))))
    if to != first:
      cuts[what] = to, last, page  # one step can hold many turns of the wheel
      setattr(s, what, [s.at, to] if what == "look" else to)
      return True

@wheel("choice")
def _(rows):
  a = current(waiting())
  if not a or a.end is not None or not reads(held(a, form(a)), rows): press("wheeldown" if rows > 0 else "wheelup")

def choices(f, s, on, how=2, most=0):
  """The answers, as many as a third of the window holds or as most says, the place for his own, and the button. The row above them says what the numbers at their right are, and how to read what stands in none of them."""
  n = len(f.names)
  fit = most or max(2, room_() // 3)
  first = max(0, min(min(s.at % (n + 1), n - 1) - fit // 2, n - fit))
  rows = [one(i, f, s, on, how) for i in range(first, min(first + fit, n))]
  if how > 1 and room_() >= 40 and n <= fit and any(len(one_[2]) > 1 for one_ in rows): rows = [x for one_ in rows for x in (one_, text(""))]  # names with a text below each are told apart by air
  counted = f"{first + 1} to {min(first + fit, n)} of {n}" * (n > fit)
  if counted and not most: rows.append(text((counted, "faint"), lead="     "))
  aside_ = lambda node: row(column(node, grow=True), text(*button(f, s, False)[:1], w=len(submits(f, s)[0]) + 4))  # at the right end of his own words the button takes no row
  if f.own and on and s.at == n:
    types_ = edit(s.text, s.caret, hint=wanted_word(f), most=max(3, me.height // 4), lead=pieces((f"› {f'{n + 1}  ' * bool(n)}", "bold warn")))
    rows.append(types_ if sends(f) and how > 1 else aside_(types_))
  elif f.own:
    words = text((short(s.text) or wanted_word(f), "" if s.text else "faint"), lead=(f"  {f'{n + 1}  ' * bool(n)}", "dim"), cut=True, fill="fill", on=f"choice pick {n}")
    rows.append(aside_(words) if sends(f) and how < 2 else words)
  if sends(f) and (how > 1 or not f.own): rows += [*[text("")] * (how > 1), text(*button(f, s, on), lead="  ", cut=True)]
  more = how < 2 and not on and any(look[0] for look in f.looks.values())
  why = [*[text("")] * (how > 1), text((f.final, "warn"), lead=icon("notice", "warn"))] if f.final else []  # at the answers at each size, since below a cut nobody reads it
  return [*why, text(*[(f"{counted}   ", "faint")] * bool(counted and most), (f"{keyed('pagedown')} what speaks for each" if more else "", "dim", "choice key pagedown"), right=("  weight of 100 " if f.weights else "", "faint"), lead="     " if more or counted and most else None, cut=True), *rows]

def low(a, f, s, rows, room):
  """The card of a window that is too low for all of it, or in which a list takes the place. The names of all answers stand first, then as much of what asks as fits. What speaks for each answer and the
  preview give way, and pagedown reads them there. None where all has room."""
  shown = f.looks.get(f.names[s.at], ["", ""])[1] if s.at < len(f.names) else ""
  size = lambda those: sum(tall(one, width()) for one in those)
  asks, picks, sees = tall(asked(a), width()), sum(tall(one, reach(f)) for one in rows), 6 * bool(shown)
  if min(asks, 6) + (picks + sees if width() < 82 else max(picks, sees)) <= room: return
  picks = size(rows)  # here nothing stands beside them
  if min(asks, 5) + picks > room and size(names := choices(f, s, takes.on, 1)) < picks: rows = names
  if size(rows) >= room: rows = choices(f, s, takes.on, 0)
  if size(rows) > room and len(f.names) > 2: rows = choices(f, s, takes.on, 0, max(2, len(f.names) - (size(rows) - room)))  # fewer answers at a time, so what sends stays in sight
  short_ = size(rows) < picks
  if s.open:
    answers = [f"**{name}**  {f.looks[name][0]}" for name in f.names if short_ and f.looks.get(name, [""])[0]]
    said, more = fitted("all", column(asked(a), *[x for one in [*answers, *[shown] * bool(shown)] for x in ("", markdown(one, width()))]), s.all, width(), max(3, room - 1))
    cuts.setdefault("all", (0, 0, 0))
    return [said, text(*(more or [(" end of the text", "faint")]), cut=True)]
  left = room - size(rows)
  if left < 0: cuts["shut"] = 1, 2, 1; return rows  # the head says what is asked
  said, more = fitted("shut", asked(a), 0, width(), max(1, left))
  if more and left < 5: said, more = text(*inline(next((line for line in a.words[2].split("\n") if line.strip()), "")), cut=True), None
  elif more: said, more = fitted("shut", asked(a), 0, width(), left - 1)
  cuts["shut"] = 0, 1, 1
  return [said, *([text(*more, cut=True)] if more else []), *[text("")] * (left > tall(said, width()) + bool(more)), *rows]

def evened(looks, wide, most):
  """How wide the image of each preview is, so that all have one height: he compares them, whatever the shape of each. It leaves room for the words beside an image, since one that is cut shows nothing."""
  sizes = {label: tuple(shot.size) for label, said in looks.items() if me.cell and (m := re.search(r"^\s*!\[[^\]]*\]\(([^)\s]+)\)", said, re.M)) and (shot := shots.get(m[1])) and shot.size}
  most -= max((1 + tall(markdown(re.sub(r"(?m)^\s*!\[[^\]]*\]\([^)]+\)\s*$", "", looks[label]), wide), wide) for label in sizes), default=0)
  return {**dict.fromkeys(looks, wide), **(dict(zip(sizes, alike(tuple(sizes.values()), wide, max(4, min(most, me.height // 3 - 2)), tuple(me.cell)))) if sizes else {})}

@functools.lru_cache(20)
def alike(sizes, wide, most, cell):
  """The columns at which images of these sizes have the most rows that each of them can have."""
  rows = [{max(1, round(min(1, n * cell[0] / across) * down / cell[1])): n for n in range(1, wide + 1)} for across, down in sizes]
  high = max((n for n in set.intersection(*map(set, rows)) if n <= most), default=0)
  return [one.get(high, wide) for one in rows]

def body(a, f, s, rows, used):
  """The answers with the preview of the one that he stands on: beside them where the window is wide, else above them. The card stands on the input and grows upwards, so there no answer moves under a second press.
  A preview that does not show keeps no rows: empty ones took the place of the question."""
  narrow, beside = width() < 82, reach(f)
  looks = {label: look[1] for label, look in f.looks.items() if look[1]}
  here = f.names[s.at] if s.at < len(f.names) else ""
  if here not in looks: return rows if narrow or not looks else [row(column(*rows, w=beside), text("", grow=True))]
  inner_, free, asks = (width() if narrow else width() - beside - 2) - 4, spare(21) - used - (sum(tall(one, width()) for one in rows) if narrow else 0), tall(asked(a), width())
  most = max(3, min(room_() // 2, free - asks if free - asks >= 3 else free // 2 - 1))  # all of what asks goes before the rest of a preview
  drawn = evened(looks, inner_, most)
  high = min(most, max(tall(markdown(looks[label], drawn[label]), inner_) for label in ([here] if narrow else looks)))  # beside the answers the tallest one gives the card its height, so none of them moves
  seen, more = fitted("look", markdown(looks[here], drawn[here] or inner_), s.look[1] if s.look[0] == s.at else 0, inner_, high)
  shown = box(seen if more else level(seen, inner_, high), title=(f" {short(here, 40)} ", "dim"), foot=more, edge="round", style="line")
  if narrow: return [text(""), shown, *rows]
  return [row(column(*rows, w=beside), text(" ", w=2), column("", shown, grow=True))]

def asks_first(said):
  """What asks stands bold in the first line, and what is known below it, unless that line has marks of its own or is a whole paragraph."""
  first, _, rest = said.strip().partition("\n")
  if len(first) > 160 or re.match(r"[#>|\-+!]|\d+[.)] ", first) or re.search(r"[*_`\[]", first): return said
  return f"**{first}**" + f"\n\n{rest.lstrip()}" * bool(rest.strip())

def title(a, wide): return short(re.sub(r"[*`#]", "", str(a.words[2])).strip().split("\n")[0], wide)

@widget("questions")
def cards():
  """The open questions as one card, with a tab for each when there are several."""
  for k in [k for k in kept if k.startswith("choice ") and (a := calls.get(tuple(k.split(" ")[1:]))) and a.end is not None and not (takes.on and k[7:] == which.at)]: saves(k); me.dirty = True; again(0)
  those = waiting()
  shows(those)
  a = current(those)
  late = [text((f"your answer will be sent once the session is back: {told(p['line']['value'])}", "warn"), lead="  ", cut=True) for (_, id), p in sent().items() if id and not p["got"] and not me.linked]
  if off := put_off(): late.append(text(("for later  ", "faint"), *[(title(b, 30) + "   ", "dim", f"choice take {name(b)}") for b in off], right=(f"  click{' one' * bool(off[1:])} to take it up", "faint"), lead="  ", cut=True, on="" if off[1:] else f"choice take {name(off[0])}"))
  if a and not (takes.on and takes in dialogs): dialogs[:] = [takes, *(d for d in dialogs if d is not takes)]  # below a view that is open, which keeps its keys and its foot
  if not a:
    takes.on = False
    if takes in dialogs: dialogs.remove(takes)
    return column(*late) if late else None
  again(1 - me.now % 1)
  f, on = form(a), takes.on
  # What his silence decides stands whole at the right. How he answers gets the room that is left, in the head, so the card keeps its height when it takes the keys.
  left = (f.until or 0) - me.now
  ends = (f"{short(told(f.best), 24)} is taken {time.strftime('at %H:%M', time.localtime(f.until + me.offset)) if left >= 60 else f'in {seconds(int(left))}'}", "warn") if left > 0 else (f"waits {seconds(int(a.lasted))}" if a.lasted >= 1 else "", "dim")
  plated = lies("sheet")
  seen_ = not on and dialogs[1:] and (plated or (me.shown.get("room") or " ")[0] in "cm")  # a view is open
  over = seen_ and taker()  # it has the place of his input too. One that an agent opened leaves the input to him, and then the row stands above that
  if seen_ or elsewhere(a):
    more = f"  and {len(those) - 1} more" * (len(those) > 1)
    room = width() - len(a.agent) - len(" asks you  ") - len(more) - len(ends[0]) - 4
    fits = lambda how: how if len(title(a, 400)) + len(how) + 3 <= room else ""  # the question goes before the way to answer it
    line = lambda how, **look: text(asker(a), (" asks you  ", "dim"), title(a, max(12, room - len(fits(how)))), (more, "dim"), right=[(f"  {fits(how)}   ", "faint"), ends, "  " * bool(over)], cut=True, **look)
    # one row over the free ones of the view, so that it keeps all of its own. A sheet carries it on its head
    foot_ = over.foot() if isinstance(over, View) else None
    if over and not plated: return column(*late, above(edge(), me.height - 1 - max(2, len(foot_[2]) if foot_ and foot_[0] == "c" else 1), line("click to answer", lead=("? ", "warn"), on=f"choice turn {name(a)}"), me.width - 2 * edge()))
    return column(*late, plate(line("click to answer" if seen_ else "tab or click to answer"), "fill", edge="bar", style="warn", on=f"choice turn {name(a)}"), *[""] * (me.height >= 30 and not plated))  # apart from the input, which is a box of its own
  if on: which.at = name(a)
  if a.end is not None:
    why = f"{a.answered} answered first: {told(a.value)}" if a.answered else f"the question is closed: {a.error or told(a.value)}"
    return column(*late, plate(column(text(asker(a), (" asked", "dim")), fitted("over", markdown(asks_first(a.words[2]), width()), 0, width(), max(4, me.height - 18))[0], "", text((why, "dim"))), "fill", edge="bar", style="warn"))
  s = held(a, f)
  wide = max(6, min(24, width() // len(those) - 5))
  of = numbers()
  tabs = [row(*[text((f"{of[name(b)]} ", "warn" if b is a else "dim"), (title(b, wide) + "   ", "bold" if b is a else "dim"), cut=True, on=f"choice turn {name(b)}") for b in those]), ""] if len(those) > 1 else []
  free = width() - len(asker(a)[0]) - len(" asks  ") - len(ends[0])
  ways = [*(f"tab to choose, or type {of[name(those[0])]} … , {of[name(those[1])]} …" for _ in [0] if those[1:]), f"tab to choose, or click an answer{' to mark it' * f.many}", "tab to choose"]
  how = "" if on else next((f"{one}   " for one in ways if len(one) + 3 <= free), "")
  parts = [text((f"{part}  ", "dim"), told(s.given[part]), lead="  ", cut=True, on=f"choice step {i}") for i, part in enumerate(f.parts[:f.step])]
  if f.parts: parts.append(text((f.parts[f.step], "bold"), (f"  {f.step + 1} of {len(f.parts)}", "faint"), lead="  "))
  cuts.clear()
  head = lambda *inside, air=True: column(*late, "", plate(column(row(text(asker(a), (" asks", "dim"), (f"  {title(a, 60)}" if (cuts.get("read") or cuts.get("shut") or (0,))[0] else "", "bold"), cut=True, grow=True), text((how, "faint"), ends, cut=True, w=max(1, len(how + ends[0])))), *tabs, *inside, *[""] * (on and air)), "fill", edge="bar", style="warn", on="tell choice on"), *[""] * ((not on and air) + under()))  # apart from the input until its keys answer it, and as high then
  used, rows = len(late) + sum(tall(one, width()) for one in nodes([*tabs, *parts])), choices(f, s, on)
  if small := low(a, f, s, rows, free_ := spare(18) - used): return head(*parts, *small, air=sum(tall(one, width()) for one in small) <= free_)  # its last row of air goes before an answer does
  used += bool(parts)
  answers = body(a, f, s, rows, used)
  # What asks can be longer than the screen, and its answers stand in sight all the same: the page leaves a card `spare(13)` rows, and of these 7 are its air, its head, and the row that counts.
  room = spare(20) - used - sum(tall(one, width()) for one in answers)
  said, more = fitted("read", asked(a), s.read, width(), max(4, room + 2 * (tall(asked(a), width()) <= room + 2)))  # one that is whole needs no row that counts
  if more and (texts := linked(a)): more.insert(1, (f"with {short(', '.join(name_ for name_, _ in texts), 40)}   ", "dim"))
  return head(said, *(["", text(*more, cut=True)] if more else []), *["", *parts] * bool(parts), *answers)

@wrap("talk")
def quiet(below, i):
  """What a key or a press here says to the session shows as the row of what is put off, and not as a message with an id. One that was refused shows."""
  if i.sort == "talk" and re.fullmatch(r"/later (on=no )?ask\d+", str(i.about if getattr(i, "answers", False) else i.text)) and (not getattr(i, "answers", False) or i.text[:3] in ("Put", "Ask")): return None
  return below

@wrap("input")
def rests(below):
  """While he answers, his message waits. Its place stays, so no choice moves away between two presses."""
  if not takes.on: return below
  draft = state("draft").text
  a = current(waiting())
  if which.lent and a and a.end is None: return plate(column(edit("", 0, hint=f"{'Press enter to ' + ('submit' if sends(form(a)) else 'answer') if held(a, form(a)).at <= len(form(a).names) else 'Choose above'}, or write your own words") if not (form(a).own and held(a, form(a)).at == len(form(a).names)) else text(("Type your answer above", "faint")), *(["", text(("answers ", "dim"), (a.agent, "warn"))] * (me.height >= 20))), "fill", edge="bar", style="warn")
  return plate(column(text(*[("your draft: ", "faint"), (short(draft), "dim")] if draft else [("Choose above, or type its number" if a and form(a).names else "Type your answer above", "faint")], cut=True), *(["", text(("answers ", "dim"), (a.agent if a else "", "warn"))] * (me.height >= 20))), "fill", edge="bar", style="warn")

@wrap("foot")
def keys_wait(below):
  if not takes.on:
    if me.tip or not (got := numbered(state("draft").text)): return below
    return row(text((keyed("enter"), ""), (" answer   ", "dim"), *[piece for a, value in got for piece in ((f"{numbers()[name(a)]} ", "warn"), (f"{told(value)}   ", ""))], cut=True, grow=True), text(("start with a space to send it as a message" if width() > 70 else "", "faint"), w=40 if width() > 70 else 1))
  a = current(waiting())
  if not a: return below
  if a.end is not None: keys = [("enter", "go on", "enter")]
  else:
    f = form(a)
    if held(a, f).open and "all" in cuts: return hints(("enter", "back to the answers", "enter"), *[("pagedown", "read on", "pagedown")] * (cuts["all"][0] < cuts["all"][1]), ("pageup", "back", "pageup"), on="choice key")
    keys = [*[("enter", "next" if f.step + 1 < len(f.parts) else "submit" if sends(f) else "answer", "enter")] * (f.many or held(a, f).at <= len(f.names)), *[("pagedown", "read on", "pagedown")] * any(first < last for first, last, _ in cuts.values()), *[("up down", "move", "down")] * (len(f.names) > 1), *[("space", "mark", "type= ")] * f.many, *[("tab", "next question", "tab")] * (len(waiting()) > 1), *[("backspace", "previous part", "backspace")] * bool(f.step), ("ctrl+c", "refuse", "ctrl+c"), ("ctrl+l", "later", "ctrl+l"), ("esc", "write your own words" if which.lent else "back", "esc")]
  return hints(*keys[:-1], last=keys[-1:], left=[], on="choice key")  # its card says that it waits, and each key of it must stand here

@on("refused")
def first(one, why):
  """Somebody else was faster."""
  line = (one or {}).get("line", {})
  a = calls.get((line.get("to"), line.get("answer")))
  if a and a.answered: notice(f"{a.answered} answered first: {told(a.value)}", "warn", 10)

@on("line")
def ended(said):
  """The room says several answers in words, and that a time ran out."""
  f = said.get("entry") or {}
  kind, *w = f.get("said") or [""]
  a = calls.get((f["agent"], w[1] if kind == "answered" else next((x for x in w[::-1] if x and x[:1] != "@"), ""))) if kind in ("answered", "stop") else None  # behind a stop can stand who did it
  if a and kind == "answered" and isinstance(a.value, (list, dict)): a.value = told({k: a.value[k] for k in form(a).parts or a.value} if isinstance(a.value, dict) else a.value)
  if a and kind == "stop" and a.kind == "ask" and (how := first_programs(a)).get("alone"): a.error = f"took {told(how['best'])}, {how['led']} ahead of the next" if how.get("led") else f"nobody was asked, so {told(how['best'])} was chosen"
  elif a and kind == "stop" and a.kind == "ask" and (how := first_programs(a)).get("best") and how.get("until") and (a.end or 0) >= how["until"]: a.error = f"nobody answered in time, so {told(how['best'])} was chosen"

# Each decision, also one that nobody was asked for: what was taken, the other ways, and a way to take another one

own = state("decisions", on="", open=False, first=0, way="", came=0)
def decided():
  """Each choice of this session, the oldest first. What this window knows itself is newer than what the logs were last seen to hold."""
  got = look(kit="choose", said={}) or {}
  rows = {f"{one[0]} {one[1]}": types.SimpleNamespace(**dict(zip(("agent", "id", "at", "asked", "weights", "looks", "taken", "who", "over"), one))) for one in got.get("rows", [])}
  for a in calls.values():
    if a.kind != "ask" or a.end is None or not (said := first_programs(a)).get("looks") or name(a) in rows and rows[name(a)].taken: continue
    if taken := its(a): rows[name(a)] = types.SimpleNamespace(agent=a.agent, id=a.name, at=a.end, asked=str(a.words[2]), weights=said.get("weights") or {}, looks=said["looks"], taken=taken, who=a.answered or ("led" if said.get("led") else "" if said.get("alone") else "late"), over=None)
  return sorted((one for one in rows.values() if one.taken), key=lambda one: one.at), got.get("why") or ("" if got else "late")

def its(a):
  """What was taken of a choice that is over, or nothing when its agent took it back."""
  said = first_programs(a)
  if a.error or a.value is None: return said["best"] if said.get("alone") or said.get("until") and a.end >= said["until"] else []
  value = str(a.value)
  parts = value.split(", ")  # several answers stand there as one text
  return parts if value not in said["looks"] and all(x in said["looks"] for x in parts) else [value]

def by(one): return {"": "nobody was asked", "led": "it led clearly", "late": "nobody answered"}.get(one.who, f"{one.who.strip('@')} chose")
def named_by(one): return f"{one.agent} {one.id}"
def stands(rows): return next((n for n, one in enumerate(rows) if named_by(one) == own.on), len(rows) - 1)

def in_row(one, on):
  """What was asked, then what holds. Who took it stands at the right, since one that nobody was asked for is what he looks for."""
  asked, taken = title(types.SimpleNamespace(words=["", "", one.asked]), 400), ", ".join(one.taken)
  who = [(f"{one.agent}  ", "dim")] * (me.width > 90) + [(by(one) if me.width > 70 else "", "faint" if one.who[:1] == "@" else "dim"), (f"  {time.strftime('%H:%M', time.localtime(one.at + me.offset)):>5}  ", "faint")]
  return text((short(bare(taken), 60), "bold"), (f"  {asked}", "dim"), lead="  ", right=["  ", *who], cut=True, fill="mark" if on else "", on=f"decision {named_by(one)}")

def of_one(one, high):
  """The question whole, then each way with its weight, the heaviest first, and what speaks for and against it."""
  order = [*[x for x in one.taken if x in one.looks], *sorted((x for x in one.looks if x not in one.taken), key=lambda x: -one.weights.get(x, 0))]
  head = [text((by(one)[:1].upper() + by(one)[1:], "dim"), ("" if one.over is None else f", and {one.agent} {'has done' if one.over else 'still does'} the task that needed it", "dim"), right=(time.strftime("%H:%M", time.localtime(one.at + me.offset)), "faint"), cut=True), "", markdown(one.asked), text("", right=("  weight of 100  " if one.weights else "", "faint"))]
  rows = [text(*map(tuple, inline(x, "bold")), lead=("› ", "dim")) for x in one.taken if x not in one.looks]
  for way in order:
    said, preview = [*one.looks[way], "", ""][:2]
    held_ = way in one.taken
    rows.append(column(text(*map(tuple, inline(way, "bold" if held_ else "", f"way {way}")), ("   holds" if held_ else "", "dim"), lead="  ", right=(f"  {one.weights[way]:g}  " if way in one.weights else "", "" if held_ else "dim"), cut=True), *([text(*map(tuple, inline(said, "dim", f"way {way}")), lead="  ")] if said else []), *([markdown(preview)] if preview and own.way == way else []), fill="mark" if own.way == way else "", on=f"way {way}"))
    rows.append("")
  return column(*head, *rows[:-1], most=high)

class Decisions(View):
  """Each choice with what holds, and of an open one the ways that there were. Taking another way tells its agent."""
  back = property(lambda self: "all decisions" if own.open and own.came != 1 else "close")
  def sheet(self):
    rows, why = decided()
    if not rows: return sheet("Decisions", text(*shine("Looking for the decisions") if why == "late" else ["The decisions cannot be read" if why else "No decision yet"]), *[text((f"{why}. furb tries again every 10 seconds." if why else "What an agent weighs by choose() stands here, with the ways that it did not take.", "dim"), measure=READS)] * (why != "late"))
    here, high = stands(rows), max(3, me.height - 13)
    if own.open: return sheet("Decisions", of_one(rows[here], high), told=f"{here + 1} of {len(rows)}")
    own.first = max(0, min(max(own.first, here - high + 1), here, len(rows) - high))
    return sheet("Decisions", *[in_row(one, n == here) for n, one in enumerate(rows[own.first:own.first + high], own.first)], told=len(rows))
  def end(self):
    if self.back == "close": super().end()
    else: own.open = False
  def move(self, by):
    if not (rows := decided()[0]): return
    if not own.open: own.on = named_by(rows[max(0, min(stands(rows) + by, len(rows) - 1))]); return
    those = [*rows[stands(rows)].looks]
    own.way = those[max(0, min((those.index(own.way) if own.way in those else -1) + (1 if by > 0 else -1), len(those) - 1))]
  def keys(self):
    if not (rows := decided()[0]): return []
    one = rows[stands(rows)]
    if not own.open: return [MOVES, ("enter", "the other ways", lambda: opens_ways(named_by(one)))]
    return [("up down", "choose a way", ""), *[("enter", f"take {short(own.way, 24)}", lambda: self.takes(one))] * (own.way in one.looks and own.way not in one.taken)]
  def takes(self, one):
    """It closes the view too, so he sees his message leave."""
    send(say=f"On your decision “{title(types.SimpleNamespace(words=['', '', one.asked]), 100)}”: take {own.way} in place of {', '.join(one.taken)}. Change what rests on it, and say what that was.", to=one.agent if one.agent in agents else me.first)
    super().end()

def opens_ways(which_, came=0):
  own.on, own.open, own.way, own.came = which_, True, "", came
  Decisions.open()
@click("decision")
def _(which_): opens_ways(which_, own.came if Decisions.shown() else 1)
@click("way")
def _(way):
  """A press chooses, and a second one takes, as at a question."""
  if own.way == way: press("enter")
  own.way = way
@wheel("decision")
def _(rows): press("wheelup" if rows < 0 else "wheeldown")
@tip("decision")
def _(_): return "click shows the ways that there were"
@tip("way")
def _(_): return "click chooses it, and a second click takes it"

@command
def decisions():
  """Look at what was decided, and take another way."""
  own.on, own.open, own.came = "", False, 0
  Decisions.open()

@wrap("call ask")
def was_choice(below, a, named=False, whole=False):
  """A choice that is over leads to the ways that there were."""
  if a.end is None or a.words[0][:1] != "@" or not first_programs(a).get("looks") or not its(a): return below
  one = types.SimpleNamespace(weights=first_programs(a).get("weights") or {})
  held_ = its(a)
  others = [text(*map(tuple, inline(way, "bold" if way in held_ else "")), ("  holds" if way in held_ else "", "dim"), ("  ", ""), *map(tuple, inline(short(said[0], 200), "dim")), lead="  ", right=(f"  weight {one.weights[way]:g}" * (way in one.weights), "dim"), cut=True) for way, said in sorted(first_programs(a)["looks"].items(), key=lambda x: -one.weights.get(x[0], 0))]
  return column(below, *others, text(("Press here to take another way. /decisions has all of them", "faint"), lead="  "), on=f"decision {name(a)}")

@widget("heard")
def queued_(b):
  """Some words behind an answer that he gave, or none once they are no news. A program that waited for it shows that by the next thing that it does, and else the next reply of its agent reads it."""
  if b.kind != "ask" or b.end is None or b.error or str(b.words[0])[:1] != "@": return []
  if "heard" not in b.known:
    made = next((those for (agent, _), those in programs.items() if agent == b.agent and b in those), [])
    later = [a.at for a in calls.values() if a.agent == b.agent and a.at >= b.end and (a.kind == "reply" or a in made)]
    if not later:  # nothing tells that a program came to its end, so only what stands in the way of the next reply is known
      if (soon := b.end + 0.3 - me.now) > 0: again(soon); return []  # what is read at once was never queued
      return [("  queued", "dim")] if states(b.agent) or any(a.kind == "reply" and a.agent == b.agent for a in running()) else []
    b.known["heard"] = min(later)
  left = b.known["heard"] + 20 - me.now
  if left <= 0 or not any(a.agent == b.agent and a.by and a.kind != "ask" for a in running()): return []
  again(left)
  return [(f"  {b.agent} read it and goes on" if me.width >= 90 else "  read", "dim")]

@complete("question")
def offered_(_):
  """The questions to people of the agent that he looks at, those that are put off last, since only /later on=no wants them."""
  rows = [(a not in questions(), a) for a in asked_here() if a.agent == view.agent and not posture(a.words)]
  return [[a.name, "put off: " * off + title(a, 70)] for off, a in sorted(rows, key=lambda r: r[0])]
offered_.none = "No question is open"

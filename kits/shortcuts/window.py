"""shortcuts in the window: the keys, and what the input takes besides words. `!` runs a command at once and `:` finds an emoji. /quote takes points of an answer, and alt+enter leaves a message for after
the work. alt+pageup and alt+pagedown go from one message of a person to the next, ctrl+l opens what the last command wrote, /keys shows what each key does, a draft of one window stands in his next one, and /help on
one screen what he does most and what each sign says."""
import ast, itertools, unicodedata
ICONS["edit"], ICONS["enters"] = ("↑", "faint"), ("›", "accent")
view, folds, places, draft, sent = state("view"), state("folds"), state("places"), state("draft", text="", caret=0, start=None, back=0, held="", python=False, other=""), state("sent")
aim = types.SimpleNamespace(key="", tries=0, step=0)  # the message that goes to the top, how often it was put there, and the way when an older page is asked for
own = state("shortcuts", open="", was=None)  # the program and the line whose output ctrl+l opened, and how that program was folded before
picks = state("excerpts", of="", ticks=[], on=0, first=0, was=None)  # the answer that shows, the points that he ticked in any answer as [answer, number], the lit one, the first that shows, and where the page stood before
waiting = state("followups", last={}, who="")  # what waited at the last frame, by agent, and who he is: a window that begins shows it until the session told what is open
its = types.SimpleNamespace(on=False, gone=set(), given=set())  # whether what leaves now waits for the end of the work, what he took back, and what stands in the talk

# A command from the input. It goes the way of /run, so he sees what it wrote, it ends as each command does, and the agent reads it with its next turn.

def line_of(said):
  """The command behind `!`, or "" for words. A message that begins with an image is no command."""
  return "" if me.may != "command" or getattr(draft, "python", False) or re.match(r"!\[[^\]\n]*\]\(", said) else said[1:].strip() if said[:1] == "!" else ""

@widget("as typed")
def _(): return bool(line_of(draft.text))  # `$HOME` and `@scope/name` are words of the shell behind it, so no list opens

@wrap("input")
def _(below):
  """The sign stands in the ink of what acts."""
  if not line_of(draft.text): return below
  def put(x):
    if not isinstance(x, list): return x
    return ["e", {**x[1], "inks": [[0, 1, "bold accent"], *(x[1].get("inks") or [])]}, *x[2:]] if len(x) == 4 and x[0] == "e" and x[2][:1] == "!" else [put(y) for y in x]
  return put(below)

def runs_(i):
  """The commands that his own line runs, also one of Python."""
  return [b for b in programs.get((i.agent, "command" + i.key.rpartition(".")[2]), ()) if b.kind == "bash"] if getattr(i, "plain", False) else []
def given_(b):
  """Whether the answer to his command stands on the page, which shows what this one wrote."""
  b.given = getattr(b, "given", False) or b.end is not None and any(getattr(x, "of", "") == b.under for x in reversed(items))
  return b.given
def wrote_(b): return show("call bash", b, True, True)  # as below the line of a program
def below_(x): return box(x, edge="none", left=2, inset=2)

@widget("his line")
def _(i):
  """The loader, the time and the way to stop stand at the end of his line, as at that of a program."""
  one = next((b for b in runs_(i) if b.end is None and (b.lasted >= 0.3 or again(0.3))), None)
  return one and [(spin() + " ", "accent aside turns"), (seconds(int(one.lasted)) if one.lasted >= 1 else "", "accent aside"), *stopping(f"halt {i.agent} {one.under}"), ("  ", "")]

@wrap("talk")
def _(below, i):
  """What his command writes stands below his line until the answer brings it, and after a stop for good."""
  said = [wrote_(b) for b in runs_(i) if (cut_off(b) if b.error else not given_(b))] if below else []
  return column(below, *[y for x in said if x for y in ("", below_(x))]) if any(said) else below

@wrap("talk")
def _(below, i):
  """His line stands in the talk as he wrote it, and not as the Python that ran it. Its answer is what the command wrote, as below the line of a program."""
  gives = getattr(i, "answers", False)
  if not below or not (m := re.fullmatch(r"/run await bash\((['\"].*), ok=None, show=span\(\)\)", str(i.about if gives else i.text))): return below
  if gives:
    b = next(iter(programs.get((i.agent, i.of), ())), None)
    return column("", below_(wrote_(b) or text(("no output", "faint")))) if b and b.value and not i.failed else below
  first = [True]
  def put(x):
    if not isinstance(x, (list, tuple)): return x
    if len(x) > 2 and x[0] == "t" and isinstance(x[1], dict) and x[1].get("role") == "code" and first: first.clear(); return ["t", {k: v for k, v in x[1].items() if k != "role"}, [["!", "bold accent"], [ast.literal_eval(m[1]), ""]], *x[3:]]
    return [put(y) for y in x]
  return put(below)

@wrap("foot")
def _(below):
  """Enter runs it, so its key says that, and no sign that means nothing in a command stands there."""
  if me.tip or taker() or not line_of(draft.text): return below
  def means(x): return not (isinstance(x, list) and x[:1] == ["t"] and x[1].get("on") in ("key type @", "key type !"))
  def put(x): return x.replace(" send ", " run it ") if isinstance(x, str) else type(x)(put(y) for y in x if means(y)) if isinstance(x, (list, tuple)) else x
  return put(below)

# An emoji by its name, as :rocket. The names are those of Unicode, with the short ones that people know from chats.

SHORT = {"+1": "thumbs up sign", "-1": "thumbs down sign", "tada": "party popper", "heart": "heavy black heart", "smile": "smiling face with open mouth and smiling eyes", "joy": "face with tears of joy", "sob": "loudly crying face",
         "pray": "person with folded hands", "check": "white heavy check mark", "x": "cross mark", "warning": "warning sign", "lol": "rolling on the floor laughing", "idea": "electric light bulb", "clap": "clapping hands sign", "wave": "waving hand sign", "ok": "ok hand sign"}

@functools.lru_cache(1)
def emojis():
  """Each emoji by its name, made at the first word that asks for one."""
  signs = (sign_ for sign_ in map(chr, range(0x20000)) if unicodedata.extended_pictographic(sign_))  # what Unicode says is drawn as a picture, by itself when it is wide, else with the sign that asks for one
  return {name.lower(): sign_ if unicodedata.east_asian_width(sign_) == "W" else sign_ + "\ufe0f" for sign_ in signs if (name := unicodedata.name(sign_, ""))}

@complete(":")
def emoji(so):
  """Those whose name begins with these letters, then those with such a word. One letter offers nothing: `:D` and a list are no name."""
  low, all_ = so.lower(), emojis()
  if len(low) < 2 or not re.search(r"\w", low): return []
  short_ = [[all_[name], word_] for word_, name in SHORT.items() if word_.startswith(low) and name in all_]
  got = sorted((n for n in all_ if re.search(rf"\b{re.escape(low.replace('_', ' '))}", n)), key=lambda n: (not n.startswith(low), len(n)))
  made = {}
  for sign_, name in short_ + [[all_[n], n] for n in got]: made.setdefault(sign_, name)
  return [[sign_, name] for sign_, name in made.items()][:40]
emoji.sorts = emoji.whole = True  # whole: what is taken stands in place of the sign too

# Points of an answer.

@functools.lru_cache(20)
def points(said):
  """The points of an answer: each entry of a list and each paragraph, as it was written. Code, tables and headings are none."""
  made, code, open_ = [], False, False
  for row_ in said.split("\n"):
    if row_.lstrip()[:3] == "```": code, open_ = not code, False; continue
    if code or not row_.strip() or re.match(r"\s*(#{1,6} |\||---)", row_): open_ = False; continue
    entry = re.match(r"\s*(?:[-*+]|\d+[.)])\s+(?:\[[ x]\] )?(.+)", row_)
    if entry or not open_: made.append(entry[1] if entry else row_.strip().removeprefix("> ")); open_ = True
    else: made[-1] += " " + row_.strip()
  return made

def answers():
  """What agents said to him. What his own command gave is none."""
  return [i for i in items if i.sort == "talk" and i.who in agents and not getattr(i, "answers", False) and i.to in ("", "@people", "@" + me.who) and points(i.text)]
def answer_(): return next((i for i in items if str(i.key) == picks.of), None)
def sees():
  """The answer whose points show stands on the first row of the page, above the list."""
  if i := answer_(): aim.key, aim.tries, aim.step = i.key, 4, 0; leads()
def unmarked(said): return re.sub(r"\*\*|__|`", "", re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", said))

class Quote(View):
  """The points of one answer. Space or a press ticks one, and enter takes those that are ticked."""
  def sheet(self):
    i = answer_()
    if not i: return sheet("Quote", text(("The answer is gone", "dim")))
    those, high = points(i.text), max(3, me.height - 15)
    picks.on = min(picks.on, len(those) - 1)
    picks.first = max(0, min(max(picks.first, picks.on - high + 1), picks.on, len(those) - high))
    def one(n): return text((unmarked(those[n]), "bold" if n == picks.on else ""), lead=icon("ticked" if [picks.of, n] in picks.ticks else "unticked"), fill="mark" if n == picks.on else "", on=f"point {n}", **({"most": 5} if n == picks.on else {"cut": True}))
    return sheet("Quote", *map(one, range(picks.first, min(len(those), picks.first + high))), told=f"points of {i.who}, {clock(i.at)}", count=f"{len(picks.ticks)} chosen" if picks.ticks else f"{picks.on + 1} of {len(those)}")
  def move(self, by): picks.on = max(0, min(picks.on + by, many_() - 1))
  def end(self):
    """The page goes back to where he read."""
    super().end()
    aim.key, places[view.agent] = "", picks.was
    emit("shows", view.agent)
  def keys(self):
    if not many_(): return []
    return [("space", "tick", lambda: ticks(picks.on)), ("enter", "quote", puts), *[("left right", "answers", lambda: turns(-1))] * (len(answers()) > 1), MOVES, ("a", "all", all_), ("left", "", lambda: turns(-1)), ("right", "", lambda: turns(1))]

def many_(): return len(points(i.text)) if (i := answer_()) else 0
def all_():
  here = [[picks.of, n] for n in range(many_())]
  picks.ticks = [x for x in picks.ticks if x not in here] + here * (not all(x in picks.ticks for x in here))
def ticks(n): picks.on, picks.ticks = n, [x for x in picks.ticks if x != [picks.of, n]] + [[picks.of, n]] * ([picks.of, n] not in picks.ticks)
def turns(by):
  """The answer before this one, or the next. What he ticked in it stays."""
  those = [str(i.key) for i in answers()]
  n = those.index(picks.of) + by if picks.of in those else -1
  if 0 <= n < len(those): picks.of, picks.on, picks.first = those[n], 0, 0; sees()
def puts():
  """The chosen points, or the lit one, go into his message, and the caret stands below the first."""
  i = answer_()
  if shown := Quote.shown(): shown.end()
  if not i: return
  before = draft.text.rstrip() + "\n\n" if draft.text.strip() else ""
  chosen_ = picks.ticks or [[picks.of, picks.on]]
  quoted_ = [f"> {point}\n" for a in answers() for n, point in enumerate(points(a.text)) if [str(a.key), n] in chosen_]
  if not quoted_: return
  emit("fill", before + "\n\n".join(quoted_))
  draft.caret, picks.ticks = len(before) + len(quoted_[0]), []

@click("point")
def _(n): ticks(int(n))
@wheel("point")
def _(rows): Quote().move(rows)

@command
def quote():
  """Quote points of the last answer, in your message with room for your words below each."""
  if Quote.shown(): return
  if not (those := answers()): return notice("no answer has a point to quote yet", "warn", 4)
  one = next((i for i in reversed(those) if i.who == view.agent), those[-1])
  picks.of, picks.ticks, picks.on, picks.first, picks.was = str(one.key), [], 0, 0, places.get(view.agent)
  Quote.open()
  sees()

# After the work.

def can(agent): return me.may == "command" and (any(one["name"] == "queue" for one in me.commands.get(agent) or []) or not me.whole and agent in waiting.last)
def he(): return "@" + (me.who or waiting.who)
def works(agent): return any(a.by for a in running(agent))

def all_waits(): return {a.agent: {"those": how["those"], "held": how["held"]} for a in asked_here() if (how := posture(a.words) or {}).get("state") == "queue"}
def waits_for(agent):
  """What waits for the end of the work of an agent, and whether a stop holds it."""
  how = all_waits().get(agent) or ({} if me.whole else waiting.last.get(agent, {}))
  return [one for one in how.get("those", ()) if (agent, one["id"]) not in its.gone], how.get("held", False)

def named(words): return [one[:2] for one in show("chipped", [plainly(words), ""]) or [[plainly(words), ""]]]  # each name by its sign and ink, and a press on the row edits it
def plainly(words): return " ".join(re.sub(r"!\[([^\]\n]*)\]\([^)\n]*\)", r"\1", re.sub(r"(?s)<pasted lines=\"(\d+)\">.*?</pasted>", r"\1 pasted lines", words)).split())

@key("alt+enter")
def leaves():
  """Leave it for after the work. It waits above the input"""
  if not draft.text.strip() or getattr(draft, "python", False) or not can(view.agent): return False
  its.on = True
  try: press("enter")
  finally: its.on = False

@wrap("says")
def _(below, said):
  """A line behind `!` and what waits leave as commands, by the same way out as his words, so what he sees and what is kept of them is the same."""
  now_ = below or said
  line = line_of(now_.get("say", ""))
  if "say" not in now_ or not line and not its.on: return below
  rest = {k: v for k, v in now_.items() if k != "say"}
  if line: return {**rest, "command": f"/run await bash({line!r}, ok=None, show=span())"}
  to, words = fronted(now_["say"])
  if to not in agents: to, words = now_.get("to") or view.agent, now_["say"]
  return {**rest, "command": f"/queue {words}", "to": to}

@wrap("input")
def stands(below):
  agent = view.agent
  those, held = waits_for(agent)
  fresh = [p["text"][7:] for p in sent.values() if p["text"][:7] == "/queue " and p["line"].get("to") == agent]
  if not below or not those and not fresh: return below
  wide, last = me.width >= 80, those[-1]["id"] if those else 0
  def one_(one):
    mine, on_ = one["who"] == he(), f"{agent} {one['id']}"
    ways = [("   ", ""), (*icon("edit"), f"queue edit {on_}"), ("edit", "faint", f"queue edit {on_}")] * (wide and one["id"] == last) + [("   send now", "faint", f"queue now {on_}")] * wide + [("  ", ""), (*icon(" drop"), f"queue drop {on_}")] if mine and can(agent) else []
    return text(*named(one["text"]), lead=[("queued  " if mine else f"queued by {one['who'][1:]}  ", "dim")], right=ways or None, cut=True, left=2, inset=2, **({"on": f"queue edit {on_}"} if mine and can(agent) else {}))
  rows = [one_(one) for one in those] + [text(*named(words), lead=[("queued  ", "dim")], cut=True, left=2, inset=2) for words in fresh]
  more = [text((f"{len(rows) - 3} more", "faint"), lead="  ", left=2)] if len(rows) > 3 else []
  why = [text(("They wait for your next message, since you stopped the work" if len(rows) > 1 else "It waits for your next message, since you stopped the work", "faint"), cut=True, left=2, inset=2)] if held and those else []
  return column(*rows[-3:], *more, *why, "", below)

def takes(agent, id, words="", now=False):
  """Take one out of the queue. With words they stand in the input again. now gives it to the agent in the same step, so one that it has by then never comes twice."""
  its.gone.add((agent, id))
  send(command=f"/unqueue {'now=yes ' * now}{id}", to=agent)
  if words: emit("fill", f"@{agent} " * (agent != view.agent) + words)
  me.dirty = True

@on("drawn")
def _(*_):
  if me.whole and (now_ := all_waits()) != waiting.last: waiting.last, waiting.who = now_, me.who

@key("up")
def back():
  if draft.text or getattr(draft, "python", False) or getattr(draft, "back", 0) or any(a.agent == view.agent for a in questions()) or not can(view.agent): return False
  mine = [one for one in waits_for(view.agent)[0] if one["who"] == he()]
  if not mine: return False
  takes(view.agent, mine[-1]["id"], mine[-1]["text"])

@click("queue")
def _(rest):
  what, agent, id = rest.split(" ")
  one = next((one for one in waits_for(agent)[0] if one["id"] == int(id)), None)
  if not one: return
  if what == "edit" and draft.text: return notice("send or save what you write first", "warn", 4)
  takes(agent, one["id"], one["text"] if what == "edit" else "", what == "now")
@tip("queue")
def _(rest): return {"edit": f"The agent gets this once its work is done. Click or press {keyed('up')} to take it back into the input", "now": "Send it now, while the agent works", "drop": f"Take it out of the queue. {keyed('up')} in the input finds its words again"}[rest.split(" ")[0]]

@on("told")
def late(line, said):
  if line[:9] == "/unqueue " and said[:8] == "Too late": notice("the agent has this message already" if " now=" in line else "too late to take it back, so what you send now is a new message", "warn")

@on("line")
def heard(said):
  """What was given after the work stands in the talk as the message of who wrote it, at the moment when the agent got it."""
  for f in [said["entry"]] if "entry" in said else said.get("past") or said.get("open") or []:
    how = posture(f["said"][2:]) if f["said"][0] == "ask" and f["said"][2] == "@people" else None
    if not how or how["state"] != "queue" or not (gave := how.get("gave")) or f.get("undone") or (key := f"{f['agent']}.{f['row']}") in its.given: continue
    its.given.add(key)
    put("talk", f["at"], f"{key}.gave", f["agent"], who=gave["who"], text=gave["text"], to=f["agent"] if f["agent"] != me.first else "", about="", mine=gave["who"] == he())

@wrap("talk")
def quiet(below, i):
  """The rows above the input say what these two did, so the talk has no line of them. A refusal stands there."""
  line = str(i.about if getattr(i, "answers", False) else i.text)
  if not line.startswith(("/queue ", "/unqueue ")) or getattr(i, "failed", False) and "Too late" not in i.text: return below
  me.laid[i.key] = 0

@wrap("offers")
def _(below): return [("alt+enter", "after the work", "alt+enter"), *(below or [])] if draft.text and not getattr(draft, "python", False) and draft.text[:1] != "/" and works(view.agent) and can(view.agent) else below
known_as("queue", "followup", "follow-up")

# From message to message.

def his(i): return i.sort == "talk" and i.who[:1] == "@" and not getattr(i, "answers", False) and not getattr(i, "plain", False)
def rows_of(i): return me.laid.get(i.key, round(sum(me.laid.values()) / max(len(me.laid), 1)) or 4)

def top():
  """The first thing on the screen, by its place, and how many of its rows are above it."""
  key, skip = places.get(view.agent) or ("", 0)
  at = next((n for n, i in enumerate(items) if i.key == key), len(items) - 1) if key else len(items) - 1
  full = -skip if key else 0
  while at >= 0:
    full += rows_of(items[at])
    if full >= me.room: return at, full - me.room
    at -= 1
  return 0, 0

def leads():
  """Put the message that he goes to on the first row. How tall a thing is that was never drawn is a guess, so it is put there again once that is known."""
  at = next((n for n, i in enumerate(items) if i.key == aim.key), None)
  if at is None: aim.key = ""; return
  aim.tries -= 1
  places[view.agent] = [aim.key, rows_of(items[at]) - me.room]
  emit("shows", view.agent)
  me.dirty = True

def goes(step):
  if view.read or not items: return False
  at, above = top()
  if step < 0: to = next((n for n in range(at if above else at - 1, -1, -1) if his(items[n]) and me.laid.get(items[n].key) != 0), None)
  else: to = next((n for n in range(at + 1, len(items)) if his(items[n]) and me.laid.get(items[n].key) != 0), None)
  if to is None and step > 0: aim.key = ""; press("ctrl+end"); return
  if to is None and behind(): aim.step = step; more(); return
  if to is None: return notice("this is the first message", stay=3)
  aim.key, aim.tries, aim.step = items[to].key, 4, 0
  leads()

@key("alt+pageup")
def before():
  """Go to the message before"""
  return goes(-1)
@key("alt+pagedown")
def after():
  """Go to the next message. Behind the last one, to the newest row"""
  return goes(1)
@on("grown")
def _(many_, place):
  if not many_ and aim.step: step, aim.step = aim.step, 0; goes(step)
@on("laid")
def _(*_):
  if not aim.key: return
  at, above = top()
  if aim.tries <= 0 or (items[at].key == aim.key and not above): aim.key = ""
  else: leads()
@on("key", "type", "wheel", "click")
def _(name="", *_):
  if name[:4] != "alt+": aim.key, aim.step = "", 0  # he goes on by himself

# What the last command wrote.

@key("ctrl+l")
def opens():
  """Open the last output. The same key folds it"""
  if own.open:
    key, line = own.open.rsplit(" ", 1)
    a, was = next((i.call for i in items if i.key == key), None), own.was
    own.open, own.was = "", None
    if a and folds.get(f"{a.agent} {a.name} {line}"):
      pressed(f"more {key}"); folds[key] = was; folds[f"{a.agent} {a.name} {line}"] = False
      return
  for i in reversed(items):
    those = [b for b in programs.get((i.call.agent, i.call.name), ()) if b.kind == "bash" and b.value and str(b.value[1]).count("\n") > 3 and getattr(b, "line", None)] if i.sort == "program" else ()
    if those:
      own.open, own.was = f"{i.key} {those[-1].line}", folds.get(i.key)
      return pressed(f"came {own.open}")
  notice("no command here wrote more than three rows yet", stay=4)

# All keys.

KEYS = {
  "Write": {"enter": "Send. Or take the lit row", "shift+enter": "Begin a new line", "up": "Your message before. Or the row above", "tab": "Take what is offered. Or go to the question", "ctrl+r": "Search what you sent. Enter puts it into the input", "ctrl+y": "Write Python. The same key goes back to words", "ctrl+s": "Save the draft. The same key brings it back", "ctrl+g": "Write in your own editor"},
  "Read": {"pageup": "Half a screen up", "pagedown": "Half a screen down", "alt+pageup": "", "alt+pagedown": "", "ctrl+end": "Go to the newest row", "ctrl+f": "Find in this session", "ctrl+l": ""},
  "Go": {"ctrl+p": "Find all that you can do", "f1": "See what you do most, and what each sign says", "f2": "Choose the model", "f3": "Choose the effort", "f4": "Show what fills the context", "f6": "Change the settings", "ctrl+b": "Show or hide the sidebar", "shift+tab": "Go to the next agent", "f8": "", "ctrl+n": "Begin a new talk. From an empty one, back to the one before", "alt+left": "Go to the view before. In a draft one word back", "alt+right": "Go to the view after. In a draft one word on", "f7": "Begin this window anew. Your draft stays"},
  "Stop": {"esc": "Go one step back. Twice stops the work, or rewinds at rest", "ctrl+c": "Empty the input. Or close what is open", "ctrl+d": "Close the window. Work goes on"},
  "Edit": {"left": "One character back", "right": "One character on. Or take the grey rest", "home": "To the start of the row", "end": "To the end of the row. While you write nothing to the newest row", "ctrl+e": "To the end of the row", "backspace": "Delete the character before", "delete": "Delete the character behind", "alt+backspace": "Delete the word before", "alt+delete": "Delete the word behind", "ctrl+u": "Delete to the start of the row", "ctrl+k": "Delete to the end of the row", "shift+left": "Select with the arrows", "ctrl+x": "Cut what is selected"},
}
NONE = {"type", "paste", "click", "*", "wheelup", "wheeldown", "back", "forward"}  # these are no keys, and the last two are the side buttons of a mouse

def keys_():
  """Each key that does something now, by its group. Those of one function are one row, and a kit says in the first line of its docstring what its key does."""
  those, by = {**sorts("over"), **{one: TAKES.get(one) or REACHES[one] for one in {**REACHES, **TAKES}}, **sorts("key")}, {}
  known = {one: (group, words) for group, all_ in KEYS.items() for one, words in all_.items()}
  for one, f in those.items():
    if one not in NONE and one not in known: by.setdefault(f, []).append(one)
  made, theirs = [], []
  for one, (group, words) in known.items():
    if not (f := those.get(one)): continue
    also = [k for k in by.pop(f, [])]
    made.append((group, one, also, words or said_by(f)))
  for f, (one, *also) in by.items(): theirs.append(("Of your kits", one, also, said_by(f)))
  return [one for one in made if one[0] == "Write"] + theirs + [one for one in made if one[0] != "Write"]
def said_by(f): return (inspect.getdoc(f) or "").split("\n")[0].rstrip(".") or "It says nothing of itself"

@wrap("deeds")
def _(below):
  d = dialogs[-1] if dialogs else None
  if getattr(d, "only", "") == "Keys":
    rows = []
    for group, one, also, words in keys_():
      name, _, about = words.partition(". ")  # a name has 30 columns, and a function can have ten more keys
      about = ". ".join([about] * bool(about) + ["Also " + "  ".join(map(keyed, also))] * bool(also))
      rows.append(deed(name, lambda one=one: press(one, over=True), key=one, about=about, group="Keys", tells=("", keyed(one)), says=("press it", "")))
      rows[-1].under = group
    return [*(below or []), *rows]
  if not isinstance(below, list): return below
  had = {one.key for one in below}
  if not any(map(his, items)): return below
  return below + [deed(name, lambda one=one: press(one), key=one, about=about, group="Here") for one, name, about in (("alt+pageup", "Go to the message before", "Up through what people said here"), ("alt+pagedown", "Go to the next message", "Down through what people said here"), ("ctrl+l", "Open the last output", "All that the last command wrote. The same key folds it")) if one not in had]

@command
def keys():
  """Show what each key does, find one by its words, and press it."""
  show("lists", "Keys", "Search keys")
known_as("keys", "hotkeys", "keybindings", "shortcuts")

# The help: what he does most, by what he wants, and what each sign says.

SIGNS = {"": "Runs now", "asks": "Asks you", "paused": "Paused", "failed": "Failed", "stuck": "Cannot go on", "stop": "Press it to stop the work", "new done": "Done: the dot until you saw it", "unread": "Wrote to you, not read yet",
         "folded open": "Press it to open or fold a row", "enters": "The row that enter takes", "swaps": "Another one is used from now on", "close": "Press it to close"}  # by the names of ICONS, so each stands here as it stands on the page
SHOWN = {"Write": "enter shift+enter up ctrl+r ctrl+y / @ $", "Look back": "pageup alt+pageup ctrl+end ctrl+f ctrl+l", "Go": "ctrl+p shift+tab alt+left ctrl+n ctrl+b", "Steer the work": "f2 f3 f4 f6 esc"}
TYPED = {"/": "Give a command", "@": "Name a file or an agent", "$": "Name a skill", "esc": "Go back. Twice stops the work"}
reads = state("help", first=0)  # the first row that shows, in a window too low for all

def helps(key_):
  """What a key of the help does, once the help is gone."""
  Help.shown().end()
  press("type", key_) if len(key_) == 1 else press(key_, over=True)
click("helps")(helps)

class Help(View):
  """What he does most, on one screen. A key that stands there does its act from there too."""
  def groups(self):
    said = {one: words.partition(". ")[0] for _, one, _, words in keys_()} | TYPED
    return {group: [one for one in those.split() if one in said] for group, those in SHOWN.items()}, said
  def sheet(self):
    those, said = self.groups()
    line = lambda sign_, words, **o: row(text(*sign_, w=13), text((words, "dim"), cut=True, grow=True), **o)
    parts = [[text((group, "bold")), *[line([keyed(one)], said[one], on="" if one[-5:] == "enter" else f"helps {one}") for one in ones]] for group, ones in those.items()]
    parts.append([text(("Signs", "bold")), *[line([icon(one) for one in those_.split()] or [(SPIN[0], "accent")], words) for those_, words in SIGNS.items()]])
    more = show("help more") or []  # parts of other kits, each a list of rows with its name first
    under = lambda some: [x for part in some for x in ["", *part]][1:]
    rows, wide, high = under(parts + more), (me.width - 2 * edge() - 7) // 2, max(3, me.height - 11)
    if me.width >= 90: rows = [row(column(left, w=wide), text("", w=3), column(right, w=wide)) for left, right in itertools.zip_longest(under(parts[:2] + more), under(parts[2:]), fillvalue="")]
    reads.first = max(0, min(reads.first, len(rows) - high))
    return sheet("Help", *rows[reads.first:reads.first + high], told=f"rows {reads.first + 1} to {reads.first + high} of {len(rows)}" if len(rows) > high else "")
  def move(self, by): reads.first += by
  def keys(self): return [("k", "all keys", lambda: (self.end(), keys())), ("ctrl+p", "all commands", lambda: helps("ctrl+p"))]
  def __call__(self, name, *x):
    one = x[0][:1] if name == "type" else name
    if one == "f1": return self.end()
    return helps(one) if one not in ("esc", "up", "pageup", "enter") and any(one in ones for ones in self.groups()[0].values()) else super().__call__(name, *x)

@command
def help():
  """See what you do most, with its key, and what each sign says."""
  if not Help.shown(): reads.first = 0; Help.open()

@wrap("offers")
def _(below):
  mine = [("alt+pageup", "message before", "alt+pageup"), ("alt+pagedown", "next one", "alt+pagedown")] if places.get(view.agent) and any(map(his, items)) else []
  return [*(below or []), *mine] if where.at is None else [*mine, *(below or [])]  # while he reads further up they are what he wants

# What he began to write stands in each window of his on this session. The daemon keeps it for him alone, by the line `keep`, and gives it a number, so a client that has not read the newest one never writes over it.

aside, earlier = state("put by", text="", python=False), state("past", said=[])
roams = state("roaming", base={}, until="", gone=[])  # base: what the daemon held as this window last agreed with it. until: the key that the message of this draft will bear. gone: such keys of messages that went out here
link = types.SimpleNamespace(told=False, numbers={}, waits=None, heard="", refused={}, seen={}, at={}, since={})  # what holds for one link alone. heard: the last until that another window said. at and since: when a value changed last, and since when it is not told
QUIET, SPEAKS = 0.4, 2  # seconds after his last key, and while he types on

def next_key(): me.count += 1; return f"{me.id}.{me.count}"
def place_of_draft(): return f"draft@{me.opened}" if me.opened else "draft"
def of_now(name):
  """What stands here, or None. While he goes through what he sent, his draft is the one that waits for him."""
  if name == "aside": return {"text": aside.text, "python": aside.python} if aside.text else None
  one = {"text": draft.held if draft.back else show("as sent", draft.text), "python": bool(draft.python), "other": draft.other}
  return one if one["text"] or one["other"] else None
def bare_(one): return one and {k: v for k, v in one.items() if k != "at"}

def fills(name, one):
  one = one or {}
  if name == "aside": aside.text, aside.python = one.get("text", ""), one.get("python", False); return
  old, at = draft.text, draft.caret
  draft.python, draft.other, draft.back, draft.start = one.get("python", False), one.get("other", ""), 0, None
  emit("fill", one.get("text", ""))
  if at < len(old) and draft.text[:at] == old[:at]: draft.caret = at
def puts_by(one):
  """Words that lost their place wait where ctrl+s finds them, and what waited there goes where the arrows do."""
  if not one["text"].strip(): return
  if aside.text and aside.text != one["text"]: earlier.said = [*earlier.said, "/run " * aside.python + aside.text]
  aside.text, aside.python = one["text"], one["python"]

def agrees(name, one):
  """What another window of his said, or None once it was sent or dropped."""
  mine, had, theirs, left = of_now(name), roams.base.get(name), bare_(one["value"]) if one else None, None
  link.numbers[name] = one["is"] if one else 0
  if one and one.get("until") in roams.gone: theirs, left = None, None if one["until"] in state("sent") else {}  # it went out here, and the log does not hold it yet, or never will
  elif name != "aside" and one: roams.until = link.heard = one.get("until") or roams.until
  elif name != "aside" and roams.until == link.heard: roams.until = ""  # over, so what he writes next is another message
  if theirs == had: pass  # only he changed it, such as before this link stood, also when he took it all away
  elif mine == had or not mine: fills(name, theirs) if mine != theirs else None
  elif theirs and mine["python"] == theirs["python"] and theirs["text"].startswith(mine["text"]): fills(name, theirs)
  elif theirs and name == "aside": earlier.said = [*earlier.said, "/run " * theirs["python"] + theirs["text"]]
  elif theirs and not (mine["python"] == theirs["python"] and mine["text"].startswith(theirs["text"])): puts_by(theirs)
  roams.base = {**roams.base, name: theirs or left}

@on("line")
def _(said):
  match said:
    case {"keeps": those}:
      if not link.told: link.told, roams.until, those = True, "", {**dict.fromkeys([place_of_draft(), "aside"]), **those}  # the first one is whole, so what it lacks is over
      for name in (place_of_draft(), "aside"):
        if name in those: agrees(name, those[name])
    case {"kept": key, "is": number} if link.waits and link.waits[0] == key:
      _, name, value, _, until = link.waits
      link.waits, link.numbers[name], roams.base = None, number if value else 0, {**roams.base, name: None if until in roams.gone else value}
    case {"kept": key} if key in roams.gone and "row" not in said and link.numbers.get(place_of_draft()): roams.base = {**roams.base, place_of_draft(): {}}  # as /allow: no log holds this key, so the daemon learns from here alone that the draft is over
    case {"refused": key} if link.waits and link.waits[0] == key:
      link.refused[link.waits[1]], link.waits = link.waits[2:], None  # said again once one of the three is another

@on("linked", "lost")
def _(*_): link.told, link.waits, link.heard, link.numbers, link.refused = False, None, "", {}, {}

def until_(name): return "" if name == "aside" else roams.until
def due(name):
  """When this one is to be told, or None."""
  value = of_now(name)
  if value != link.seen.get(name): link.seen[name], link.at[name] = value, me.now
  if value == roams.base.get(name): link.since.pop(name, None); return None
  since = link.since.setdefault(name, me.now)
  if not link.told or link.waits or link.refused.get(name) == (value, link.numbers.get(name, 0), until_(name)): return None
  return min(link.at.get(name, 0) + QUIET, since + SPEAKS)

@wrap("side")
def _(below):
  for at in filter(None, map(due, (place_of_draft(), "aside"))): again(max(0.1, at - me.now))
  return below
@on("drawn")
def _(*_):
  for name in (place_of_draft(), "aside"):
    if (at := due(name)) is None or at > me.now: continue
    value, key = of_now(name), f"{next_key()}.keep"
    if name != "aside" and not roams.until: roams.until = next_key()
    link.waits = key, name, value, link.numbers.get(name, 0), until_(name)
    link.since.pop(name, None)
    do("send", {"key": key, "keep": name, "value": value and {**value, "at": me.now}, "was": link.waits[3], **({"until": link.waits[4]} if value and link.waits[4] else {})})

@wrap("says")
def _(below, said):
  """The message that he wrote bears the key of its draft, so it ends that draft in each window as the log holds it."""
  now_ = below or said
  words = next((str(now_[k]) for k in ("say", "command", "value") if k in now_), None)
  if words is None or not me.acting or draft.text and show("as sent", draft.text).strip() not in words or not roams.until: return below
  key, roams.until = roams.until, next_key()
  roams.gone, roams.base = [*roams.gone[-20:], key], {**roams.base, place_of_draft(): None}
  return {**now_, "key": key}

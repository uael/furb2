"""furb: you, with a living Python. This is the code that runs under you."""
import ast, asyncio, contextvars, difflib, hashlib, inspect, linecache, random, re, traceback, types, typing
from collections import ChainMap, defaultdict

me = types.SimpleNamespace(name="", model="", cwd=".", used=0)
history, inbox, sent = [], [], []  # what you read, as [name, text]: a reply is yours, a name with @ is a person
calls, asks, hooks, kits, running = {}, {}, defaultdict(list), {}, {}
stays = {}  # what outlives a forget(): a text of a kit, or a name with its use
asking, program = contextvars.ContextVar("asking", default=None), contextvars.ContextVar("program", default="")
loop = asyncio.get_running_loop

class Refused(Exception):
  """What you asked cannot be, and why."""

class Text(str):
  """A file as you hold it: a str with its path. Each change gives a new Text for write()."""
  base, at = "", "."
  def __new__(cls, path, text="", before=None):
    self = super().__new__(cls, text)
    self.path, self.before, self.at = path, before, getattr(before, "at", me.cwd)
    return self
  @property
  def lines(self): return _Lines(self)
  def replace(self, old, new, count=1):
    """old must stand there exactly count times. count=0 takes each."""
    seen = self.count(old)
    if not seen or count and seen != count: raise Refused(f"{self.path}: this stands there {seen} times: {old[:200]!r}{_nearest(self, old)}")
    return Text(self.path, str.replace(self, old, new), self)
  def edit(self, lo, hi, text):
    """Put text in place of the lines lo to hi."""
    rows = self.lines
    if not 1 <= lo <= hi + 1 <= len(rows) + 1: raise Refused(f"{self.path} has {len(rows)} lines, and not {lo} to {hi}")
    rows[lo - 1:hi] = Text("", text).lines
    return Text(self.path, _ended(self, "\n".join([*rows, ""])), self)
  def insert(self, line, text): return self.edit(line, line - 1, text)
  def delete(self, lo, hi): return self.edit(lo, hi, "")
  def append(self, text): return self.insert(len(self.lines) + 1, text)
  def __str__(self): return self  # so print knows what you read already
  def undo(self): return self if self.before is None else self.before
  def show(self, how):
    """Print the lines whose numbers how gives, or that it finds as a pattern. @12 says that the next line is line 12. One output holds 40,000 characters: a longer one begins with A PART and the call for the rest."""
    _show(self, how)

def span(lo=1, hi=-1):
  """Show the lines lo to hi, or -40 to the end."""
  return lambda rows: range(1, len(rows) + 1)[lo - (lo > 0):hi if hi > 0 else hi + 1 or None]

def grep(pattern, around=0):
  """Show the lines that a regular expression finds, with so many around each."""
  find = re.compile(pattern).search
  return lambda rows: {m for n, row in enumerate(rows, 1) if find(row) for m in range(n - around, n + around + 1)}

def defined(*names):
  """Show each named definition whole, in any language that indents, or each section of Markdown. With no name: the first line of each."""
  return lambda rows: _defined(rows, names)

class Out(Text):
  """What a command wrote, with its exit code."""
  code, kept_at = 0, ""

class Call(asyncio.Future):
  """What runs outside. It ends awaited or not, and no restart cuts it. Its name is bound with no assignment: await bash12 works in each later reply, also after its end."""
  heard, show, what, said = False, None, None, None
  def __await__(self): return _awaits(self)
  def so_far(self, show=None): return bash(f'cat "$TMPDIR/../jobs/{self.id}/out"', ok=None, show=show)
  def cancel(self, msg=None):
    if calls.pop(self.id, None): send("stop", self.id)
    if own := running.get(self.id): own.cancel(msg)
    return super().cancel(msg)

class Ask:
  """What you were asked, until you answer it. asks["room"] is your one talk, which never closes and alone says when you are asked next."""
  why = who = last = now = ""
  words, first, on, row, known = (), False, None, 0, {}  # words is what people said in the room that no say() answered
  def __init__(self, id, answer_type, first_programs=(), asker=""):
    self.asker, self.id, self.answer_type, self.first_programs, self.ended = asker, id, answer_type, [*first_programs], []
    self.unread, self.called, self.loud, self.idle = False, False, set(), 0
  def live(self, those): return [x.id for x in [*those.values()] if x.by is self]
  @property
  def state(self):
    """You are asked for what is new, and while you owe an answer and nothing runs that can wake you."""
    if _begins_still(self): return "works"
    if self.unread and (self.now or self.last not in running) or self.last not in running and any(p.first for p in asks.values()): return "asks"
    if _can_wake(self): return "works" if self.live(running) else "waits"
    return "asks" if len(asks) > 1 else "rests"

def hearer(p):
  """Who hears what comes of a program: your talk. A command of a person is his to its end, and wakes nobody."""
  return p and (p if p.who else asks["room"])

def call(kind, *words, made=None, show=None, before_reply=False):
  """Start something outside: each verb is one, and a kit makes its own. made turns the raw value into the result, and no model is asked while one with before_reply runs, or for its first two seconds with before_reply=2."""
  _paths_fit(kind, *words)
  a, p = Call(), hearer(asking.get())
  a.id, a.by, a.made, a.show, a.space, a.before_reply, a.since = send(kind, *words), p, made, show, contextvars.copy_context(), before_reply, loop().time()
  a.what, a.kit, a.program, a.ask = (kind, words), _maker(), program.get(), asking.get()
  calls[a.id] = a
  if before_reply and before_reply is not True: _let_go(a, before_reply)
  if p: names[a.id] = a
  for f in hooks["call"]: start(f, kind, *words)
  return a

def bash(command, stdin="", timeout=600, ok=(0,), show=None):
  """Run a shell command in me.cwd, for its Out, stderr included. A code that ok lacks raises with the output, also inside a pipe, but for a search that finds nothing. ok=None takes each."""
  def made(got):
    out = Out(f"$ {command[:80]}" + f", exit {got[0]}" * (got[0] not in (0, 141)), got[1])
    out.code, out.kept_at = got[0], "".join(got[2:3])
    if out.kept_at: to_inbox(out.path, f"Over 1 MB: your program has its two ends, and {out.kept_at} all of it")
    for told in got[3:]: to_inbox(out.path, told)
    if ok is not None and out.code not in (*ok, 141) and not (out.code == 1 and _unfound(command, out)):
      why = Refused(f"exit {out.code}: {command[:200]}\n{shorten(out, 8000)}")
      why.out = out
      raise why
    return out
  return call("bash", command, stdin, timeout, me.cwd, made=made, show=show)

def read(path, show=None):
  """The Text of a file, or the names in a folder. Your program holds it whole, and you read the lines that show picks: none without one."""
  return call("read", path, me.cwd, made=_held(path, me.cwd), show=show)
def write(path, text: str = None):
  """write(text) puts a changed Text in place, gives it as it stands then, and shows what changed, as numbers where your program spells it. write(path, text) makes a file. It replaces only what you wrote there or read() gave, and changes of others at other lines stay."""
  path, text, at, old, base = _origin(path, text)
  return call("write", path, text, at, base, made=_held(path, at, text), show=None if old is text else _changes(old))

def files(paths: list, known=None, most=0, before_reply=False):
  """The files at these paths, where * fits any name, as [path, text]. known maps a path to the sha256 of what you have, left out. most cuts each text."""
  return call("files", paths, known or {}, most, me.cwd, made=_none(paths, known), before_reply=before_reply)

def ask(answer_type, message, to="", first_programs=()):
  """Ask an agent for a plain value of answer_type: str, bool, list[str], typing.Literal["a", "b"], {"ok": bool, "why": str}. With no to, you answer it yourself later.
  first_programs run first, so it starts with the work under way."""
  return call("ask", to or me.name, typed(answer_type), message, [*first_programs])

def answer(value=None, id=""):
  """Answer what you owe: with no id a question of your own, else the only one. answer(Refused(why)) raises why in who asked. It ends no work: what runs goes on."""
  p, owed = asks.get(id or (asking.get().id if program.get()[:5] == "first" else _meant(value))), [*asks][1:]
  if not p or p.id == "room":
    names["kept"] = value
    raise Refused(f"{id or 'this'} names nothing that you owe. " + (f"answer(kept, id) takes one of {', '.join(owed)}: kept holds your value" if owed else "say() speaks in the room"))
  if not fits(value, p.answer_type): raise Refused(f"{value!r:.200} is no {p.answer_type}")
  send("answer", p.id, value)
  del asks[p.id]
  if len(asks) == 1: asks["room"].loud.discard(program.get())

def stop(name):
  """End a program, a call, or an ask with all that runs for it, by name."""
  if (name := getattr(name, "id", name)) in asks and name not in calls:
    send("stop", name)
    _halt(asks[name])
  elif not _force(name): raise Refused(f"nothing named {name} runs")

def say(text, to="", about=""):
  """Speak to the room, or to one in it, about a call or a place like "src/log.rs:12". Nobody reads what you print.
  In the room it is your answer: only a later print asks you again."""
  if not str(text).strip(): raise Refused("the text is empty")
  _new(p := hearer(asking.get()), text)
  if to == "room": to = ""
  if p and to[:1] in "@":
    p.loud.discard(program.get())
    p.words = _unheard(program.get())
  send("say", to, about, text)
  for f in hooks["say"]: start(f, to, about, text)
  if not any(t[0] == program.get() and str(text) in t[1] for t in history): to_inbox("told", str(text))

def forget(keep: list, text):
  """Your past changes only here: the parts that keep names, or that a function picks from history, stay, and text stands for the rest. What people said, what you must answer and what is in stays stays by itself, and your names, programs and calls go on."""
  own = {id(t) for t in _picked(keep)}
  _leave([t for t in history if id(t) in own or _lasts(t)], text)

def shorten(text, most=40000, row=0):
  half, text = most // 2, _plain(text)
  return text if len(text) <= most else f"[A PART: the first and last {half} of {len(text)} characters]\n{text[:half]}\n[more characters hidden{f'. read() gives all of it at agent://{me.name}/{row}' * bool(row)}]\n{text[-half:]}"

def to_inbox(who, text, most=40000, row=0):
  """Put a text in your next turn."""
  inbox.append(_Part(who, shorten(text, most, row)))

def in_history(name):
  """Whether you read a part of that name."""
  return any(t[0] == name for t in history + inbox)

def print(*x, sep=" ", end=""):
  text = sep.join(map(_printed, x)) + end
  if p := hearer(asking.get()): p.loud.add(program.get())
  _new(p, re.sub(r"\d+", "", text))
  who = f"from {program.get() or me.name}"
  if inbox and inbox[-1][0] == who and len(inbox[-1][1]) < 9000: inbox[-1][1] += "\n" + shorten(text)
  else: to_inbox(who, text)

def on(*kinds):
  """Run a function after each event of these kinds, or at each "call" or "say" of yours."""
  def put(f):
    for k in kinds: hooks[k].append(f)
    return f
  return put

def receive(kind, *words):
  """The one way in: the same events always make the same you."""
  match [kind, *words]:
    case ["created", *how]: _created(*how)
    case ["ask", id, answer_type, text, first_programs, who]:
      p = asks[id] = Ask(id, eval(typed(answer_type), {"typing": typing}), first_programs, who)
      p.first, p.row = id == "setup" or id in calls and bool(calls[id].ask and calls[id].ask.first), loop().row  # all else but a person waits for a setup, and for what one that is first asks of its own agent
      id == "setup" or _comes()
      to_inbox(id, text if id == "setup" else f"{text}\n[{who} asks: answer with {answer_type}]", row=loop().row)
    case ["message", who, to, about, text]:
      if to[:1] == "@": who += f" to {to}"
      else:
        p = _comes()
        if who[0] == "@":
          p.called, p.words = True, (*p.words, text) if to not in asks else p.words
          _again(True)
          _goes_on()
      to_inbox(who + (about and f" about {about}"), text, row=loop().row)
    case ["kit", name, code, *given]: _change(name, code, *given); _looks()
    case ["set", key, value, *_]: _set(key, value)
    case ["command", who, line, *why]: _order(who, line, *why)
    case ["stop", id, *who]: _halt(asks[id], *who) if id in asks else _force(id, *who)
    case ["wrote", id, at, text] if id in calls and calls[id].by: _write(calls[id], at, text)
    case ["done", id, value, error] if id in calls: finish(calls.pop(id), value, error)
  for f in _own.get(kind, []) + hooks[kind] + hooks["look"] * (kind in ("created", "back")): start(f, *words)
  _offer()

def kit(name):
  """Load a kit: code that runs under you and stays. You read its verbs."""
  return call("kit", name)

def config(key="", value="", *, place=""):
  """Each setting of furb and its kits with what it does and the file that gives it, or one of them. With a value it is set at once: place="session" sets it here alone."""
  return call("config", key, value, place)

def model(name):
  """Take another model from your next reply on, such as "opus/high"."""
  return call("model", name, made=_take)

def effort(level):
  """Think more or less from your next reply on, such as "high". "default" leaves it to the model."""
  return call("model", "", level, made=_take)

def reload():
  """Take furb and its kits as their files are now. Work goes on."""
  return call("reload")

def ask_model():
  """One reply at a time for all that you owe, and one beside it for the words of a person. The first programs of an ask run before it."""
  if not (p := _due()): return
  on = p.on = _on(p)
  back, idle, p.unread, p.called, p.now, p.loud = asking.set(on), p.idle + 1, (early := p.now and on.id == "setup"), False, early, set()  # what came during the setup is asked for after it
  if not _stuck(p, idle):
    history.extend([*_read_now(on), ["turn", _turn(p)]])
    if on.first_programs and on.last not in running: a = call("first_programs", on.first_programs.pop(0), before_reply=True)
    else:
      same = _same()
      sent[:] = _asked()
      a = call("reply", me.model, same, history[same:], before_reply=True)
      p.idle = idle
    a.made = lambda got: _run_reply(a, *got)
  asking.reset(back)
  return True

async def run(p, name, parts):
  """One program of yours. A raise ends it alone, with what you still write, and your turn holds what ran."""
  asking.set(p)
  program.set(name)
  mine, code = hearer(p), ""
  try:
    while (part := await parts.get()) is not None:
      line, code = code.count("\n"), code + part
      _source(name, code)
      await _statement("\n" * line + part, name)
  except asyncio.CancelledError as x: to_inbox(f"from {name}", f"stopped {x}")
  except BaseException as x:
    mine.loud.add(name)
    to_inbox(f"from {name}", _fault(x))
  del running[name]
  if a := calls.get(name):
    a.said[1] = code
    a.cancel()
  if name in mine.loud or _left(mine) and ("(" in code or not code) and not mine.live(calls): mine.unread, mine.now = True, mine.now or p is not mine.on
  _wake(mine)

# What follows is in no text that you read at your start. await read("furb://crates/furb-agent/text/engine.py", defined()) names it.
import bisect as _bisect, collections as _collections, posixpath as _paths, reprlib as _reprlib, time as _time, weakref as _weakref

_unread = {}  # by path the lines that a show had to leave out and that none has shown since

_most = 4000  # so many pairs of rows that are the same are searched by difflib

def _matcher(a, b, junk=True):
  """What stands in both. The search of difflib takes the product of all that comes again, such as empty lines: one write of a table of 9,000 rows used up what a step may compute, and its agent stood still. So past _most of them the blocks come from _aligned()."""
  found = difflib.SequenceMatcher(None, a, b, junk)
  if sum(len(found.b2j.get(row, ())) for row in a) > _most: found.matching_blocks = _aligned(a, b)
  return found

def _aligned(a, b):
  """The blocks of difflib, [place in a, place in b, how many]: what each side holds once leads, by the longest chain that keeps the order of both. A small gap between two of these is searched, and a large one is held row by row from both ends."""
  one, two = _collections.Counter(a), _collections.Counter(b)
  place, ends, before = {row: j for j, row in enumerate(b) if two[row] == 1}, [], {}
  for i, row in enumerate(a):  # ends holds the last pair of the best chain for each length
    if one[row] != 1 or row not in place: continue
    at = _bisect.bisect_left(ends, j := place[row], key=lambda pair: pair[1])
    before[i, j] = ends[at - 1] if at else None
    ends[at:at + 1] = [(i, j)]
  chain, pair, blocks = [(len(a), len(b))], ends[-1] if ends else None, [(0, 0, 0)]
  while pair: chain.append(pair); pair = before[pair]
  for i, j in reversed(chain):
    x, y = blocks[-1][0] + blocks[-1][2], blocks[-1][1] + blocks[-1][2]
    ours, theirs = a[x:i], b[y:j]
    if sum(map(_collections.Counter(theirs).__getitem__, ours)) <= _most: same = difflib.SequenceMatcher(None, ours, theirs, False).get_matching_blocks()
    else:
      most = min(len(ours), len(theirs))
      low = next((n for n in range(most) if ours[-1 - n] != theirs[-1 - n]), most)
      same = [*((k, k, 1) for k in range(most - low) if ours[k] == theirs[k]), (len(ours) - low, len(theirs) - low, low)]
    for x, y, size in [*((x + k, y + l, size) for k, l, size in same if size), (i, j, int(i < len(a)))]:
      if (last := blocks[-1])[0] + last[2] == x and last[1] + last[2] == y: blocks[-1] = (*last[:2], last[2] + size)
      elif size: blocks.append((x, y, size))
  return [*(block for block in blocks if block[2]), (len(a), len(b), 0)]

def _changes(old):
  """What a write shows: the first three lines of each change, and where lines went, the one that stands there now. A change that your program spells word for word, a long one that an earlier program of yours did, or one that stands above already, gives its numbers alone: to read it again said nothing, and was up to a tenth of all that an agent read."""
  spelled, seen, before = "".join(linecache.cache.get(program.get(), (0, 0, ()))[2]), set(), "\n".join(t for who, t in history if who[:5] == "reply")
  def how(rows):
    shown, how.known = [], []
    for op, _, _, a, b in _matcher(old.lines, rows).get_opcodes():
      new = "\n".join(rows[a:b])
      if op == "equal": continue
      if len(new.strip()) > 8 and (new in spelled or new in seen) or len(new) > 80 and new in before: how.known.append(f"{a + 1}-{b}" if b > a + 1 else f"{b}")
      else: shown += [min(n + 1, len(rows)) for n in range(a, min(max(a + 1, b), a + 3))]
      seen.add(new)
    how.broke, around = _broke(old, rows)
    return [*shown, *around]
  how.old = old
  return how

def _broke(old, rows):
  """Why a file of Python is none any more after a change, and the lines around that place. A program spelled the wrong lines itself, so it read their numbers alone, and learned of the fault from the next run. A file that was none before is let be: it can be a part, or of another Python."""
  if old.path[-3:] == ".py":
    try: ast.parse("\n".join(rows))
    except SyntaxError as why:
      try: ast.parse(old)
      except SyntaxError: return "", ()
      return f"{type(why).__name__} at line {why.lineno}: {why.msg}", range(why.lineno - 4, why.lineno + 5)
  return "", ()

def _joined(old, mine, now):
  """The text of now with your change on it, and the lines of now at which both changed. Lines that touch are one place, and the same change on both sides is none."""
  was, new, rows = (t.split("\n") for t in (old, mine, now))
  ops = lambda to: [(i, j, to[a:b], a) for op, i, j, a, b in _matcher(was, to).get_opcodes() if op != "equal"]
  theirs = ops(rows)
  ours = [o for o in ops(new) if o[:3] not in [t[:3] for t in theirs]]
  meet = {a + n for i, j, put, a in theirs if any(i <= o[1] and o[0] <= j for o in ours) for n in range(not not put, max(len(put), 1) + 1)}
  for i, j, put, _ in sorted(ours + theirs, key=lambda o: o[:2], reverse=True): was[i:j] = put
  return "\n".join(was) if ours else "", {n: rows[n - 1] for n in sorted(meet) if n and (n < len(rows) or rows[n - 1])}

async def _rewrite(a, error):
  """A write that was refused, once more. Over a file that you read by a command, as `cat`, it replaces that, when all of it stands in what you read. A text whose file changed since it was read goes onto the file as it stands, unless both changed the same lines. Agents lost a reply to each of these refusals."""
  path, text, at = a.what[1][:3]
  old, got, meet = getattr(a.show, "old", None) if _MOVED in error else None, None, {}
  if old is None: error += f", by await read({path!r}, span())"
  else: a.show.old = None  # so it is tried once
  try:
    now = await call("read", path, at)
    if old is not None: text, meet = _joined(old, text, now)
    known = text if old is not None else len(now.strip()) > 20 and any(f"\n{now.strip()}\n" in f"\n{t}\n" for who, t in history + inbox if who[:5] == "from ")
    if not known or meet: raise Refused(error + ". You both changed what now stands so:\n" * bool(meet) + "\n".join(f"@{n}\n{row}" for n, row in [*meet.items()][:20]))
    if a.done(): return
    if old is not None: a.made, a.show = _held(path, at, text), _changes(old)
    got, error = await call("write", path, text, at, hashlib.sha256(now.encode()).hexdigest()), None
    if old is not None: print(f"{path} changed at other lines since you read it, so your change went onto it as it stands now")
  except asyncio.CancelledError: return a.cancel()
  except Exception as why: error = str(why)
  if not a.done(): finish(a, got, error)

_MOVED = "holds another text"

def _plain(text):
  """A text without the codes by which a terminal colors it, moves or links. One test log had 20,148 tokens with them and 2,152 without. The value in the program keeps them."""
  return (re.sub(r"\x1b(\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(\x07|\x1b\\))", "", text) if "\x1b" in text else text).encode(errors="replace").decode()

def _shown(text, how, most=38000):
  """The lines that how picks. When they are too long for one output, whole lines of them from the first on, and of a command from both ends, since its verdict stands last. The head says so, for a mark in the middle was read over, and a file of which a tenth was read passed for read."""
  rows = text.lines
  picked = sorted((got := {*(grep(how) if isinstance(how, str) else how)(rows)}) & {*range(1, len(rows) + 1)})
  size, here, ends = 0, set(picked), type(text) is Out
  if sum(len(rows[n - 1]) + 9 for n in picked) > most:
    here = set()
    for n in ([n for pair in zip(picked, picked[::-1]) for n in pair] if ends else picked):
      if n not in here and (size := size + len(rows[n - 1]) + 9) > most: break
      here.add(n)
  left = [n for n in picked if n not in here]
  key = _place(text.path, text.at)
  if key in _unread or left and not ends: _unread[key] = _unread.get(key, set()) - here | {*left}
  head = f"{text.path}, {len(here)} of {len(rows)} lines" + "".join(f", no definition of {n}" for n in sorted(n for n in got if type(n) is str))
  if hasattr(how, "old"):  # a write: "0 of 44 lines" was read as if nothing had changed
    known = ", ".join(how.known)
    head = f"{text.path}, {len(rows)} lines. " + ("It held this text already, so nothing changed" if text == how.old else f"Changed at {known}, as your program spells it" + ", and as here:" * bool(here) if known else "Changed as here:")
  if broke := getattr(how, "broke", ""): head += f". Before this change it was Python, and now it is none. {broke}"
  out = "\n".join(f"@{n}\n" * (n > 1 and n - 1 not in here) + rows[n - 1] for n in sorted(here))
  if not left: return f"{head}\n{out}"
  lo, hi = left[0], left[-1]
  get = f"await read({text.path!r}, span({lo}, {hi}))" if key in _bases else f"(await {text.call}).show(span({lo}, {hi}))" if getattr(text, "call", "") else f"{text.path}.show(span({lo}, {hi}))" if text.path in names else f"show(span({lo}, {hi})) of it"
  if not here or len(rows[lo - 1]) > most:
    whole = f"(await read({text.path!r}))" if key in _bases else text.path if text.path in names else "it"
    get = f"print({whole}.lines[{lo - 1}][:{most}]) and then its [{most}:{2 * most}], since line {lo} alone has {len(rows[lo - 1])} characters"
  return f"A PART of {head}. {len(left)} that you picked are not here, from line {lo} to {hi}. You have not read them. The next part: {get}\n{out}"

def _none(paths, known):
  """A program reads which of its patterns no file fits, since an empty list looks like an empty folder. A kit seeks what may not be there."""
  def made(got):
    names = [path for path, _ in got] + [*(known or ())]
    for p in paths if not kit else ():
      if not any(re.fullmatch(re.escape(p).replace(r"\*", "[^/]*"), n) for n in names) and not (names and ".." in p): to_inbox("files", f"no file that is a text stands at {p}{_from(at)}")
    return got
  kit, at = _maker() in kits, me.cwd
  return made

def _from(at):
  """From where a path was sought: an agent that moved me.cwd for one task took the folder of the other for empty."""
  return f", seen from me.cwd = {at!r}" if at != "." else ""

def _ended(old, text):
  """A text with the line ends of the file that takes it: a program writes each as \\n, and a file of Windows has \\r\\n."""
  return re.sub(r"(?<!\r)\n", "\r\n", text) if 0 < old.count("\n") == old.count("\r\n") else text

_exact = Text.replace  # it holds no super(): a new text in an open agent gives this body a class of which no older Text is one

def _replace(self, old, new, *count, **named):
  """The library takes a Text for any str, so there it replaces as a str does. What a program or a kit names must stand in it."""
  own = inspect.currentframe().f_back.f_globals
  if own is not names and own.get("__name__") not in kits: return str.replace(self, old, new, *count, **named)
  if "\r" not in old: old, new = _ended(self, old), _ended(self, new)  # one that names a \r changes the line ends themselves
  if old[:1] in (" ", "\t") and count in ((), (1,)) and not named and str.count(self, old) > 1 and len(at := [m.start() for m in re.finditer("(?m)^" + re.escape(old), self)]) == 1:  # the indent of a line, and not the end of a deeper one
    return Text(self.path, self[:at[0]] + new + self[at[0] + len(old):], self)
  return _exact(self, old, new, *count, **named)

_replace.__wrapped__, _replace.__doc__, Text.replace = _exact, _exact.__doc__, _replace

def _unfound(command, out):
  """Whether exit 1 says only that a search found nothing. The last step of a command alone gives its code, so that one must be a search, and nothing in it can have failed instead: a file that is read into it, or a step before &&, would say so in what it wrote."""
  bare = re.sub(r"\\(.|\n)|'[^']*'|\"(\\.|[^\"\\])*\"", "x", command)
  if "cd: " not in out: bare = re.sub(r"\bcd \S+ *(&&|\|\| *exit\b( \d+)?)", "\n", bare)
  *_, step = ["", *[s for s in re.split(r"[;\n]|(?<![&>|])&(?![&>\d])", re.sub(r"([;\s]+(done|\})|[\s;)])+$", "", bare)) if s.strip()]]
  if "||" in step or re.search(r"\b(exit|return|set -\w*e)\b", bare): return False
  runs = [run.split("|") for run in re.sub(r"^\s*((do|!|time|\{|\w+=\S*)\s+|\(\s*)*", "", step).split("&&")]
  finds, asks = r"\s*(git (-C \S+ |-\S+ )*)?([efz]?grep|rg)\b", r"\s*((git (-C \S+ |-\S+ )*)?(diff|cmp)\b|(test|\[) |xargs (-\S+ )*([efz]?grep|rg)\b)"
  reads = r"\s*((git (-C \S+ |-\S+ )*(log|show|ls-files|ls-tree|status|branch)|cat|ls|find|echo|printf|head|tail|cut|sort|uniq|wc|sed|awk|tr|jq|ps)\b|$)"
  return any(re.match(f"{finds}|{asks}", c) for run in runs for c in run) and all(re.match(finds if out and not i else f"{finds}|{asks}|{reads}", c) for run in runs for i, c in enumerate(run))

_signed = _weakref.WeakKeyDictionary()

def _signature(f):
  """What a function takes, read once for each: a hook is asked at every event, which took a quarter of all the time of an agent."""
  if f not in _signed: _signed[f] = inspect.signature(f)
  return _signed[f]

def start(f, *x):
  """Run a hook: its calls belong to no ask, and its fault stops nothing. It gets as many words as it takes, so an event that gets one more breaks no kit that was written before."""
  async def safe():
    try:
      takes, rest = [p.kind for p in _signature(f).parameters.values()], inspect.Parameter.VAR_POSITIONAL
      got = f(*x[:None if rest in takes else sum(k < rest for k in takes)])
      if asyncio.iscoroutine(got): await got
    except Exception as e:
      if [f.__name__, why := _fault(e)] not in history + inbox: to_inbox(f.__name__, why)  # one that fails at each event is told once
  back = asking.set(None)
  loop().create_task(safe()).kit = f.__module__
  asking.reset(back)

def _ready(x):
  """A verb that gives its value at once can be awaited too, as each call of the world: a model cannot see which is which, and a raise would follow work that is done."""
  async def given(): return x
  return x if inspect.isawaitable(x) or callable(x) else given()

def _outer(node):
  """What a program runs itself, without the bodies of what it defines."""
  for one in ast.iter_child_nodes(node):
    if not isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
      yield one
      yield from _outer(one)

_rut = {}  # by program that runs, how many statements in a row did nothing, and the last twenty

def _goes_nowhere(name, tree):
  """A model that finds no end writes hundreds of `pass` or `print("end")`, or one statement again and again, each of them paid. Its reply ends at the twentieth, and once up to four statements came five times in a row: of 8,138 programs no useful one wrote anything three times, and each that did went on for 39 or more."""
  def nothing(one):
    value = getattr(one, "value", None)
    return isinstance(one, ast.Pass) or isinstance(one, ast.Expr) and (isinstance(value, ast.Constant) or isinstance(value, ast.Call) and getattr(value.func, "id", "") == "print" and all(isinstance(x, ast.Constant) for x in value.args))
  idle, past = _rut.get(name, (0, []))
  idle, past = idle + 1 if all(map(nothing, tree.body)) else 0, [*past, ast.dump(tree)][-20:]
  for one in [*_rut]: one in running or _rut.pop(one)
  _rut[name] = idle, past
  if idle >= 20 or any(len(past) >= 5 * k and past[-5 * k:-k] == past[-4 * k:] for k in range(1, 5)): raise Refused("the same statements came five times in a row, or twenty that did nothing, so the reply ended there. A step that comes again is a loop, and a reply ends with its last useful statement")

def _verb_of(name):
  """The line that gives a verb of furb or of a kit back to who bound its name to something else, or "". The last three are no verb that a program calls, and usual names of values."""
  if name[0] != "_" and isinstance(globals().get(name), types.FunctionType): return f"from furb import {name}" * (name not in ("start", "end", "run"))
  return next((f"{name} = kits[{k!r}].{name}" for k, kit in kits.items() if name in _verbs(kit)), "")

async def _statement(text, name):
  """Run one statement of a program. One that only binds what it awaits binds also what came of a failure, and then it raises: who reads the output of a command that failed takes its name for bound."""
  await _in_turn(name, text)
  tree, late = ast.parse(text, name), []
  _goes_nowhere(name, tree)
  row, before, single = loop().row, {*calls}, len(tree.body) == 1 and not hasattr(tree.body[0], "body")
  async def _taken(x):
    try: got = await _ready(x)
    except Exception as why:
      if not binds or (got := _came(x)) is None: raise
      late.append(why)
      each = getattr(x, "_children", ())
      ended = [c for c in each if c.done()]
      whole = f": {sum(not c.cancelled() and not c.exception() for c in ended)} of {len(each)} came and stand in it" if each else ", to what it wrote"
      why.add_note(f"{ast.unparse(first.targets[0])} is bound all the same{whole}. Write anew only what failed{', and await there what still runs' * (len(ended) < len(each))}")
    for one in (got if isinstance(got, list) else [got]) * (not binds):
      if type(one) is Out and not getattr(one, "told", 1): to_inbox(f"from {name}", f"{one.path}{', exit 0' * (not one.code)}, it wrote nothing" if not one.strip() else _shown(one, span()) if len(one) < 500 else f"{one.path}, 0 of {len(one.lines)} lines, since you printed none: {one.call} holds them")
    return got
  def _fails():
    if late: raise late[0]
  first = tree.body[0] if len(tree.body) == 1 else None
  binds, whole = isinstance(first, ast.Assign), first.value if isinstance(first, (ast.Assign, ast.Expr)) else None
  if binds: tree.body.append(ast.copy_location(ast.Expr(ast.Call(ast.Name("fails by furb", ast.Load()), [], [])), first))
  for one in _outer(tree):
    if isinstance(one, ast.Await): one.value = ast.Call(ast.Name("taken by furb" if one is whole else "ready by furb", ast.Load()), [one.value], [])
  ast.fix_missing_locations(tree)
  try:
    if got := eval(compile(tree, name, "exec", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT), names, ChainMap(names, {"taken by furb": _taken, "ready by furb": _ready, "fails by furb": _fails})): await got
  except Exception as why:
    _fails()  # also when what came does not fit the names
    if single and loop().row == row and (began := [a for a in calls.values() if a.id not in before and a.program == name]):  # the host starts nothing before this step is over. What several statements made stays, as the names that they bound
      for a in began: a.cancel()
      why.add_note(f"No call of this statement ran, so write it whole again: {', '.join(a.id for a in began)}")
    raise
  for one in {n.id for n in _outer(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}:
    if (back := _verb_of(one)) and not callable(names.get(one)): to_inbox(f"from {name}", f"{one} is a value of yours now, so {one}() is gone. This brings it back: {back}")

def _came(x):
  """What came of something that failed: what a command wrote, or a list of all that a gather waited for, each once it ended."""
  if isinstance(x, Call): return getattr(x.exception(), "out", None)
  if not hasattr(x, "_children"): return None
  def came(c):
    if not c.done() or c.cancelled(): return c
    why, call = c.exception(), getattr(c.get_coro(), "__name__", "") == "_wrap_awaitable"
    return c.result() if not why else getattr(why, "out", why) if call else why
  got = [came(c) for c in x._children]
  for n, c in enumerate(x._children):
    if not c.done(): c.add_done_callback(lambda c, n=n: got.__setitem__(n, came(c)))
  return got

def finish(a, value, error=None):
  a.heard, a.row = a.heard or bool(a._callbacks), loop().row
  if a.late: a.late.cancel()
  if a.what[0] == "write" and error and (_MOVED in error and a.what[1][3] and getattr(getattr(a.show, "old", None), "base", "") == a.what[1][3] or error.endswith("you never read it: read it first")): return a.space.run(loop().create_task, _rewrite(a, error)) and None
  try:
    if error: raise Refused(f"{error}{_from(a.what[1][1])}" if a.what[0] == "read" and "no file stands there" in str(error) else error)
    seen = value = a.made(value) if a.made else value
    if isinstance(value, Text): value.told, value.call = a.what[0] == "write", a.id
    a.set_result(value)
  except Exception as why:
    seen = getattr(why, "out", None)
    if seen: seen.how, seen.call = a.show, a.id  # and its fault tells the rest alone
    a.set_exception(why)
  if a.show and seen is not None:
    try: seen.told = a.space.run(seen.show, a.show) is None  # so a print of it adds nothing
    except Exception as why: a.space.run(print, f"{a.id} ran, and what it gave stands in your program. Its show failed: {why!r}")
  if a.parts: a.parts.put_nowait(None)
  if a.by and a.before_reply: a.by.why = "" if a.by.called else error or ""
  else: _new(a.by, a.what, "failed" if a.exception() else value)
  if (a.exception() or not a.before_reply) and a.by:
    a.by.ended.append(a)
    _wake(a.by)
  elif a.exception() and not a.heard: to_inbox(a.id, str(a.exception()))

def talk(to, made=None, **line):
  """Say a line to an agent by its name, as each client of the session does, for what comes of it. The head of furb-protocol lists the lines: talk("judge", look="", past=0)."""
  return call("talk", to, line, made=made)

def outside():
  """The calls that the world ends, which an ask to yourself is not, nor what only tells how you stand."""
  return [a for a in calls.values() if a.id not in asks and not (a.what[0] == "ask" and a.what[1][3:] and any(isinstance(one, dict) and one.get("goes") for one in a.what[1][3]))]

def waits(p):
  """What can wake you: each call that the world ends, and the clock."""
  far = min((at for at, _, h in loop().timers if h._context.get(program) in running and "_set_r" in repr(h._callback)), default=0)
  return [a.id for a in outside()] + ["clock" + f" {far:.0f}" * (far - loop().time() > 60)] * bool(running and loop().timers)

def _run_reply(a, code, used, *_):
  me.used = used or me.used
  _write(a, len(a.got), code[len(a.got):], True)

def _write(a, at, text, last=False):
  """You wrote more. Each statement runs once it is whole, while you write the next. What comes after a part that was lost waits for the end, which brings all."""
  if at != len(a.got): return
  a.got += text
  found, a.rest = pieces(a.rest + text, last, a.ask, bool(a.parts))
  if found and not a.parts:
    asked = a.what[1][-1][-1:]  # its turn: what came after that, as new words of a person, stands behind it
    history.insert(next((n for n, t in enumerate(history, 1) if any(t is one for one in asked)), len(history)), said := _Part(a.id, ""))
    a.said, a.parts = said, _begin(a.ask, a.id)
  for one in found:
    a.said[1] += one
    a.parts.put_nowait(one)

def _begin(p, name):
  """A program begins, and takes its statements from the queue that this gives, up to a None."""
  parts = asyncio.Queue()
  p.last = hearer(p).last = name
  running[name] = task = loop().create_task(run(p, name, parts))
  task.id, task.by, task.ask, task.since = name, hearer(p), p, loop().time()
  return parts

_bases, _news = {}, {}  # by file the digest of the text that you hold, and which program brought it, and when

Text.__add__ = lambda self, more: Text(self.path, str.__add__(self, more), self)  # a draft made with + still knows what it was made from
Text.__radd__ = lambda self, more: Text(self.path, str.__add__(more, self), self)

def _place(path, at):
  """The one name of a file, from whichever folder it was read and in whichever way its path was written."""
  if re.match(r"\$|\w+:", path): return path
  here, home = getattr(me, "places", ("", "~"))
  whole = _paths.normpath(_paths.join(here, *(re.sub("^~(?=/|$)", lambda _: home, one) for one in (at, path))))
  return next((name + whole[len(top) + 1:] or "." for top, name in ((here, ""), (home, "~/")) if f"{whole}/".startswith(f"{top}/") and top), whole)

def _held(path, at, wrote=None):
  """What makes the Text of a file as it stands after a read or a write. A text that a program makes for this path, in any way, replaces this one alone."""
  who, maker = program.get(), _maker()
  def made(got):
    own, text, key = wrote, Text(path, got if wrote is None else wrote), _place(path, at)
    text.at, text.base = at, hashlib.sha256(text.encode()).hexdigest()
    if _bases.get(key) != text.base: _unread.pop(key, None); _news[key] = who, loop().time()
    elif own is not None and who and not isinstance(own, Text): to_inbox(path, "It held this very text already, so nothing changed")
    _bases[key] = text.base
    if own is not None and maker not in kits: _give(who, f"lines {key}", f"{text}", path=path)  # its program says how the file stands now
    if getattr(own, "path", None) == path and own.at == at: own.base = text.base  # a program goes on from what it wrote, with or without what write() gave
    return text
  return made

def _origin(path, text):
  """What a write takes: its path, its text and the folder of both, then the text that this one was made from, as a file last held it, with its digest."""
  if text is None and not isinstance(path, Text): raise Refused("write(text) takes the Text that read() gave, as you changed it. A str knows no path: write(path, text)")
  path, text, at = (path.path, path, path.at) if text is None else (path, text, me.cwd)
  old = text
  while not getattr(old, "base", "") and getattr(old, "before", None) is not None: old = old.before
  key = _place(path, at)
  own = isinstance(old, Text) and _place(old.path, old.at) == key and old.base
  if not own and key in _bases and (left := _unread.get(key)): raise Refused(f"{path}: you read a part of it alone, and {len(left)} lines from {min(left)} to {max(left)} never, so this text would drop what you do not know. Read them: await read({path!r}, span({min(left)}, {max(left)})). Or change what read() gave, or write(Text({path!r}, text, that))")
  who, since = _news.get(key, ("", 0))
  if (old is text or not own) and program.get() in running and who != program.get() and since > running[program.get()].since: raise Refused(f"{path}: {who or 'another program'} brought a newer text of it while this program ran, which yours may not hold. Read it again: await read({path!r})")
  return path, text, at, old, None if old is text else own or None  # a text that is no change of another one, or an older one as it stood, goes over what the log has seen there, or makes the file anew when that is gone

class _Lines(list):
  """The lines of a Text. They keep its path, which alone tells a heading of Markdown from a comment."""
  def __init__(self, text):
    super().__init__(text.removesuffix("\n").split("\n") if text else [])
    self.path = text.path

def _nearest(text, old):
  """Where a text stands that is there too often. Of one that stands nowhere, where it may be meant: the line most like that one of its lines which stands there least."""
  if old in text: return ", in the lines " + ", ".join(f"{text.count(chr(10), 0, at.start()) + 1}" for at in [*re.finditer(re.escape(old), text)][:9]) + ". count=0 takes each"
  rows, line = text.lines, min(old.split("\n"), key=text.count).strip()
  at, best, like = next((n for n, row in enumerate(rows) if line and line in row), None), 0.6, difflib.SequenceMatcher(None, "", line)
  for n, row in enumerate(rows if at is None else ()):
    like.set_seq1(row.strip())
    if like.real_quick_ratio() > best and like.quick_ratio() > best and like.ratio() > best: at, best = n, like.ratio()
  return "" if at is None else f". The nearest is line {at + 1}: {rows[at][:200]!r}"

def _defined(rows, names):  # a name that begins nothing stands among the lines as itself: 1 of 9 was found, and nobody said which
  seek = lambda *those: re.search(r"\.(md|mdx|markdown)$", getattr(rows, "path", "")) and _sections(rows, those) or _definitions(rows, those)
  return {n for name in names for n in seek(name) or [name]} if names else seek()

def _sections(rows, names):
  """The headings of Markdown, or each named one with all that stands under it. A fence of code holds none."""
  which, found, inner, fence = "|".join(map(re.escape, names)) or r"\w+", set(), 0, ""
  for n, row in enumerate(rows, 1):
    mark, head = re.match(r"\s*(`{3,}|~{3,})", row), re.match(r"(#{1,6})\s", row)
    if mark and (not fence or mark[1].startswith(fence)): fence = "" if fence else mark[1]
    elif head and not fence:
      if len(head[1]) <= inner: inner = 0
      if not inner and re.search(rf"(?<!\w)({which})(?!\w)", row):
        found.add(n)
        inner = len(head[1]) if names else 0
    if inner: found.add(n)
  return found

def _definitions(rows, names):
  which, depth, found = "|".join(map(re.escape, names)) or r"\w+", lambda row: len(row) - len(row.lstrip()), set()
  begins = re.compile(r"((pub(\([\w ]+\))?|async|export|default|unsafe|public|private|final|abstract)\s+)*(def|class|type|fn|struct|enum|trait|impl|mod|const|static|function|interface|func)\b"
    rf"(\s*\([^()]*\))?[^=(]*?\b({which})\b" + rf"|({which})\b[^=(]*=(?!=)" * bool(names)
    # a method that no word such as def begins: its name, its parameters and a brace
    + r"|(?!(pub|if|for|while|until|switch|catch|match|with|else|elif|return|do|new|await|case|guard|when|go|defer|throw|yield)\b)([\w<>\[\],.:*&?@]+\s+)*[*&#]*(?!func(tion)?\b)"
    rf"({which})(<[^()]*>)?\(([^()]|\([^()]*\))*\)(?!,)[^()=;?]*\{{")
  for n, row in enumerate(rows):
    head = row.strip()
    if head.endswith("("): head += next((r.strip() for r in rows[n + 1:] if r.strip() and depth(r) <= depth(row)), "")  # its parameters stand on lines of their own
    if not begins.match(head): continue
    first = last = n
    while names and first and depth(rows[first - 1]) == depth(row) and re.match(r"\s*(@|#\[|///)", rows[first - 1]): first -= 1
    for m in range(n + 1, len(rows) if names else 0):
      if not rows[m].strip(): continue
      if depth(rows[m]) < depth(row) + (rows[m].lstrip()[0] not in ")]}"): break
      last = m
    found |= {*range(first + 1, last + 2)}
  return found or {*range(1, 41 * (not names))}  # a small script with none has a shape too: "0 of 8 lines" cost a model one more reply

def cancel_deadlocked():
  """Stop each program that nothing can wake, and give them. The kernel asks until none is left, since one can wait again as it stops."""
  if outside() or loop().timers or _waits: return []
  stuck = [t for t in running.values() if not hearer(t.by).live(calls)]
  for t in stuck:
    hearer(t.by).unread = True
    t.cancel("since nothing that runs can wake it")
  return stuck

def _awaits(a):
  """Each await has a future of its own, so a stop of one leaves the others. The call belongs to the program that began it, then to one that still awaits it, and the last of these takes it along when it is stopped."""
  if a.lost and not a.done(): raise Refused(f"{a.id} went on in {a.lost}, of which you are a copy, and its end is told there alone. Ask {a.lost} what came of it, or begin a copy once it has ended")
  own = loop().create_future()
  go = lambda _: own.done() or own.set_result(None)
  a.add_done_callback(go)
  try: yield from own
  except asyncio.CancelledError:
    a.remove_done_callback(go)
    if a.program == program.get():
      a.program = next((c.get(program) for _, c in a._callbacks or ()), None)
      if a.program is None: a.cancel()
    raise
  a.heard = True
  return a.result()

def _wake(p):
  """A call that ended is told once the program that began it is over, for that one may still await it. An ask whose first programs are over is told too, for its model has not answered it."""
  if any(x.last[:5] == "first" and x.last == program.get() and not x.first_programs and x.id not in ("setup", "room") for x in asks.values()): p.unread = True
  for a in [a for a in p.ended if a.heard or a.program not in running]:
    p.ended.remove(a)
    if a.heard: continue
    p.unread, p.now = True, p.now or a.ask is not p.on
    got = a.exception() or a.result()
    told = (shorten(str(*a.what[1][2:3]), 400) + "\n") * (a.what[0] == "ask") + (f"{got.path} is done" if type(got) is Text else f"{got.path}\n{got}" if type(got) is Out else str(got))
    if a.exception() or not a.show: to_inbox(a.id, told, 9000, a.row)
    if p.who: a.space.run(send, "say", p.who, p.id, shorten(f"{a.id}: {told}".strip()))

def _by(who):
  """Which person stops something, as the reason that its program reads."""
  return f"by {who}" if (who := who or getattr(asking.get(), "who", "")) else None

def _force(name, who=""):
  """Stop by name. A program that went on after a stop is let go at the next one, also when that names its ask, which is over by then."""
  a = calls.get(name) or names.get(name)  # a kit can let another call run in the place of one, which then stands in names alone
  if isinstance(a, Call) and a.id == name and not a.done(): return a.cancel(_by(who)) or True
  for t in (those := [t for t in running.values() if name in (t.id, t.ask.id)]):
    if t.cancelling() and t is not asyncio.current_task(): leave(f"{t.id} went on after it was stopped", lambda context, id=t.id: context.get(program) == id)
    else: t.cancel(_by(who))
  left = [x for x in calls.values() if x.ask and x.ask.id == name and not _foreign(x, x.ask)]  # a command of a person left these at work
  for x in left: x.cancel(_by(who))
  return those or left

def _owed(x):
  """The ask for which something runs, or your talk once that one is answered."""
  return x.ask if not x.ask or x.ask.who or x.ask.id in asks else asks["room"]

def _halt(p, who=""):
  """Stop all that was begun for an ask, but no call that another one awaits."""
  for one in [x for x in (running | calls).values() if _owed(x) is p and not (x.id in calls and _foreign(x, p))]: one.cancel(_by(who))
  if p.id != "room": asks.pop(p.id, None)
  p.words, p.unread, p.loud = (), False, set()  # here a person speaks next

def _untaken(path, why):
  """A text that furb refused is repaired by the first agent, who alone hears of it, unless a kit finds a better one."""
  if hooks["untaken"]: return
  _comes()
  to_inbox("untaken", f"{path} is not taken, and the text before it runs on, so what changed there is not in use. Repair it, and see it run:\n{why}")
  send("say", "@people", "", f"The last change of {path} has a fault and is not in use. The version before it runs on, and {me.name} repairs it.")

def _takes_name(new, who=""):
  """An agent goes on under another name, which can come twice after a way back. What a kit keeps for it alone names it as `of`."""
  was, me.name = me.name, new
  if new == was: return
  for p in asks.values():
    if p.asker == was: p.asker = new
  for one in [*vars(me).values()]:
    if isinstance(one, dict) and one.get("of") == was: one["of"] = new
    elif getattr(one, "of", None) == was: one.of = new
  to_inbox("named", f"Your name is {new} from here on{f', by {who}' * bool(who)}. You are the same agent: what you owe, what runs and what you know stay, and a word to {was} still reaches you.")

_own = {"untaken": [_untaken], "named": [_takes_name]}  # what furb does at an event before each kit

def _named(x):
  """A call or an ask as a program prints it."""
  if isinstance(x, Ask): return f"<{x.id}: {x.asker or me.name} asks for {typed(x.answer_type)}>"
  how = "runs" if not x.done() else "was stopped" if x.cancelled() else "failed" if x.exception() else "is done"
  return f"<{getattr(x, 'id', 'a call')}: {how}>"

Call.__repr__ = Ask.__repr__ = _named
Call.got = Call.rest = Call.lost = Call.late = ""
Call.kit = Call.ask = Call.parts = Call.needs = Call._asyncio_future_blocking = None  # the last, so gather and wait_for go by __await__

def _foreign(a, p):
  """Whether a program that is not of this ask awaits a call."""
  return any(c.get(asking) is not p for _, c in a._callbacks or ())

def _comes():
  """Something came that you are asked for at once, beside all that runs."""
  p = asks["room"]
  p.unread, p.now, p.idle, p.why = True, True, 0, ""
  return p

def _begins():
  """The ask whose next first program can start, since none before it still runs. One that waits for a person holds back none."""
  return next((x for x in asks.values() if x.first_programs and x.last not in running), None)

def _on(p):
  """The ask of the next program, which its stop ends: one that begins, the talk for words of a person that nobody answered yet, the newest that came, the last, or the newest that is open."""
  if on := _opens() or not p.called and _begins(): return on
  came = [asks[name] for name, _ in inbox if name in asks]
  if p.called or _left(p) and not came: return p
  return (_firsts() or came or [p.on if p.on and p.on is not p and asks.get(p.on.id) is p.on else [*asks.values()][-1]])[-1]

def _begins_still(p):
  """Whether a program of the setup runs and others of it are left, which come before the next ask, but not before the words of a person."""
  return not (p.called or p.words) and any(x.first_programs and x.last in running for x in _firsts()[-1:]) and _can_wake(p)

def _firsts():
  """What comes before all but a person: the setup, and what it asks of its own agent."""
  return [x for x in asks.values() if x.first]

def _due():
  """Your talk, when you are asked now."""
  if not (p := asks.get("room")): return None  # no agent is born yet
  if _opens(): return p if p.last not in running and not any(name.startswith("first_programs") for name in calls) else None
  if _begins_still(p): return None
  on = [a.id for a in calls.values() if a.before_reply]  # new words of a person are asked for at once, beside one reply that is under way
  return p if (p.state == "asks" or _begins()) and len(on) <= bool(p.called and p.now and on[:1] and on[0] in _older) else None

def _meant(value=None, turn=False):
  """The ask that an answer with no id ends: a question of your own, for the rest waits for it, else the only one. Three of four agents of a small model gave up a feature in 40 s since it was large, and nobody can take a Refused back, so a person gets it the second time. An ask that came after the reply began is not meant, since no model read it."""
  owed = [p for p in asks.values() if p.id not in ("room", "setup") and (turn or p.row <= int(re.sub(r"\D", "", program.get()) or p.row))]
  those = [p.id for p in owed if p.asker == me.name] or [p.id for p in owed]
  p = asks[those[0]] if len(those) == 1 else None
  if isinstance(value, Refused) and p and p.asker[:1] == "@" and program.get()[:5] == "reply" and not hasattr(p, "gave"):
    p.gave, names["kept"] = True, value
    raise Refused(f"this would end {p.id}, and nobody goes on with it. That it is large, or that you wait for a yes to begin it, blocks nothing: do it now, part by part, and answer once it is done. When something outside of you does block it, answer(kept) ends it")
  return p.id if p else ""

def _turn(p):
  """The line that gives a turn: what you owe, what people wait to hear, and what runs. While an agent begins it is the same for all."""
  if p.on.id == "setup" and not running: return "Your turn"
  now, owed = loop().time(), [id for id in asks if id != "room"]
  runs = [x.id + f" of {x.ask.id}" * (x.ask is not p) + f" ({now - x.since:.0f} s)" for x in (running | calls).values() if x.by is p and x.id not in asks and x.id not in _older]
  words = " and ".join(repr(" ".join(x.split())[:90]) for x in _left(p))
  return "".join([f"Your turn{_clock(p.on)}", f": say() answers {words}" * bool(words), f". You owe {', '.join(owed[:9])}{f' and {len(owed) - 9} more, as asks tells' * (len(owed) > 9)}: {f'answer() ends {_meant(turn=True)}' if _meant(turn=True) else 'answer(value, id) ends one'}" * bool(owed), f". What runs: {', '.join(runs)}" * bool(runs), _beside()])

def _unheard(name):
  """What people said in the room after a program began, which it cannot know, so its words answer none of it."""
  since = [t[1] for t in [*history[next((n for n, t in enumerate(history) if t[0] == name), len(history)):], *inbox] if t[0][0] == "@"]
  return tuple(x for x in asks["room"].words if x in since + _knew(one for one in asks["room"].known if one != name))

def _can_wake(p):
  """Whether what runs can wake the agent. An answer of one that asked you meanwhile never comes before yours."""
  never = lambda a: a.what[0] == "ask" and any(a.what[1][:1] == (one.asker,) != (me.name,) and one.row > int(re.sub(r"\D", "", a.id) or 0) for one in asks.values())  # he asked after you did, so his work stands and yours is next
  return any(a.by is p and a.id not in asks and not never(a) for a in calls.values()) or any(t.by is p and t.get_loop().timers for t in running.values())

def _let_go(a, most):
  """A look holds a reply for so many seconds, or fewer by me.hold_most. One whose kit sets True meanwhile holds to its end."""
  a.late = loop().call_later(min(most, getattr(me, "hold_most", most)), lambda: a.before_reply is True or setattr(a, "before_reply", False))

def _paths_fit(kind, first="", *_):
  """No disk takes a path of over 1,024 bytes. A text in the place of one went through each kit that looks at folders, until the step had no fuel left."""
  for path in first if kind == "files" else [first] * (kind in ("read", "write")):
    if (size := len(str(path).encode(errors="replace"))) > 1024: raise Refused(f"a text stands in the place of a path: it has {size} bytes, a path has 1024 at most, and it begins {str(path)[:80]!r}")

def _printed(v):
  """A Text that was shown already. A short one stands there again, since a model took the note in its place for a text that is hidden from it. A list that holds one, as gather() gives it, prints each as by itself."""
  if type(v) in (list, tuple) and any(isinstance(x, Text) for x in v): return "\n".join(map(_printed, v))
  return f"{v.path}: you read it already, since the lines that you picked or changed stand above. .show(span()) prints the others too" if getattr(v, "told", 0) and len(v) > 1000 else str(v)

_prints = print

def _print(*x, sep=" ", end=""):
  """What a show of this turn gave whole stands there already, so a print of it alone adds nothing."""
  stands = lambda v: all(map(stands, v)) if type(v) in (list, tuple) and v else getattr(v, "told", 0) and any(v.strip("\n") in t for _, t in inbox)
  if len(whole := sep.join(map(_printed, x)) + end) > 40000:
    key = f"printed{loop().row}"
    while key in names: key += "b"
    names[key] = Out(key, whole)
    for old in [k for k in names if k[:7] == "printed" and type(names[k]) is Out and names[k].path == k][:-4]: del names[old]
    return _prints(_shown(names[key], span()))
  if not x or not all(map(stands, x)): return _prints(*x, sep=sep, end=end)
  if p := hearer(asking.get()): p.loud.add(program.get())

_print.__wrapped__, _print.__doc__, print = _prints, _prints.__doc__, _print

_START = ["""# furb wrote this program and it ran, as each of yours will. A thought stands in a comment, as this one. The kits bring what holds here, and you read it below
while looks := [a for a in calls.values() if a.before_reply]: await asyncio.wait(looks, timeout=1)  # some hold a reply for a moment alone""", """# One program does all that needs no judgment: look, pick, then read together all that it picked. You read what show picks
here = await read(".", span(1, 60))
await asyncio.gather(*[read(name, span(1, 12)) for name in here.lines if name.startswith("README")])"""]

def _opens():
  """The setup, while the programs with which each agent begins are not over. They come before all, also before a person: he waited for the same looks before them, and the rest of them takes no time."""
  p = asks.get("setup")
  begins = _START and p and (any(t[1] in _START and t[0] in running for t in history) or not any(t.ask is p for t in running.values()) and p.first_programs[:1] and p.first_programs[0] in (*_START, "answer()"))
  return p if begins else None

def _read_now(p):
  """What stands in this turn. While an agent begins it reads what others read too, the longest first, and what is its own alone waits for its first turn after that: so all that begin here find the same beginning in the cache."""
  took = sorted((t for t in inbox if t[0] == p.id or t[0].startswith("from ") or _stays(t)), key=lambda t: -len(t[1]) * _stays(t)) if p.id == "setup" else [*inbox]
  inbox[:] = [t for t in inbox if not any(t is one for one in took)]
  for t in took * (p.id == "setup"): t[0] = re.sub(r"^(from first_programs)\d+$", r"\1", t[0])  # the number of a row is its own too
  return took

def _clock(p):
  """The date and the model, for it has no other clock and does not know itself: told once, when another model takes over, again half an hour later, and after a forget(). Agents that begin alike read the same until their setup is over, so it waits for that."""
  now = loop().time()
  was, me.turned = getattr(me, "turned", now), now
  if p.first_programs or now - getattr(me, "clock", 0) < 1800 and getattr(me, "clocked", "") == me.model and any(t[0] == "turn" and " UTC" in t[1] for t in history): return ""
  me.clock, me.clocked, away, on = now, me.model, (now - was) / 60, getattr(me, "machine", "")
  return f" on {_time.strftime('%a %d %B %Y, %H:%M', _time.gmtime(now))} UTC{f', {away:.0f} min after your last turn' * (away >= 10)}{f', on {on}' * bool(on)}, you are {me.name} with the model {me.model}{' at its default effort' * (not re.search('/(none|minimal|low|medium|high|xhigh|max|ultra)$', me.model))}"

def _same():
  """How many of its turns the model was asked with before, which its provider has in its cache. A past that was cut keeps fewer, and a reply that was still written then is sent whole."""
  return next((n for n, (old, now) in enumerate(zip(sent, history)) if old is not now), min(len(sent), len(history)))

def _picked(keep):
  """The parts of history that keep picks: those that it names, or those that a function gives back."""
  if not callable(keep):
    if not isinstance(keep, (list, tuple, set)): raise Refused(f"keep takes names, or a function from history to what that stay, and not {keep!r}")
    return [t for t in history if any(one is t or one in (t[0], t[0].removeprefix("from ")) for one in keep)]
  stay, known = [*keep([*history])], {id(t) for t in history}
  if any(id(t) not in known for t in stay): raise Refused("a filter picks parts of the history that it is given, and makes none")
  return stay

def _changed(old, text):
  """What changed of a text, by its lines. A line of prose is a paragraph, so a long one that kept half of its words is told once and by its words, as `git diff --word-diff` does. What stayed shows only where that is."""
  a, b, out = old.splitlines(), text.splitlines(), []
  for group in _matcher(a, b).get_grouped_opcodes(1):
    out.append(f"@@ line {group[0][3] + 1} @@")
    for op, i, j, k, l in group:
      if op == "equal": out += [f" {row[:80]}{'…' * (len(row) > 80)}" for row in a[i:j]]
      else: out += _by_words("\n".join(a[i:j]), "\n".join(b[k:l])) or [f"-{row}" for row in a[i:j]] + [f"+{row}" for row in b[k:l]]
  return "\n".join(out)

def _by_words(old, new):
  """The time grows with the square of what is compared, so a very long part is told by its lines."""
  if not (old and new and 300 < len(old + new) < 40000): return
  x, y = (re.findall(r"\S+\s*|\s+", t) for t in (old, new))
  same = _matcher(x, y, False)
  if same.ratio() < .5: return
  out = ""
  for op, i, j, k, l in same.get_opcodes():
    gone, come = "".join(x[i:j]), "".join(y[k:l])
    if op == "equal": out += gone if len(gone) < 150 else f"{gone[:60]}…{gone[-60:]}"
    else: out += f"[-{gone}-]" * bool(gone) + f"{{+{come}+}}" * bool(come)
  return [f"~{out}"]

class _Part(list):
  """A part of the past, [name, text]. gives holds what it brought of each source, so the past itself says what you hold."""
  def __init__(self, name, text, gives=()): self[:], self.gives = (name, text), dict(gives)

def _gives(t): return getattr(t, "gives", {})
def _give(part, source, text, before=None, sha="", path=""):
  """This part, or the program of this name, brought a source as in text, whole or since before. sha is of a newer one that it named."""
  if isinstance(part, str): part = next((t for t in reversed(history + inbox) if t[0] == part), None)
  _gives(part)[source] = types.SimpleNamespace(n=loop().row, text=text, before=before, sha=sha, path=path)

def _knows():
  """Of each source the newest that the past gives with all that it builds on. No cut, copy or way back has to repair a note beside it."""
  found, whole = {}, {id(None)}
  notes = [(source, one) for t in history + inbox for source, one in _gives(t).items() if one]
  for source, one in sorted(notes, key=lambda it: it[1].n):  # those of one step stand in their order
    if id(one.before) in whole: found[source] = one; whole.add(id(one))
  return found
def _known(source): return getattr(_knows().get(source), "text", "")
def _void(source): [t.gives.update({source: None}) for t in history + inbox if source in _gives(t)]  # what was said of it counts no more

def _show(text, how):
  print(_shown(text, how))
  if text.base: _give(inbox[-1], f"lines {_place(text.path, text.at)}", f"{text}", path=text.path)

def stand(name, text):
  """A text that stays: you read it whole once, then what changed of it, and in one piece once a compaction took these changes. An empty text ends it. What a kit tells so needs no flag of its own, since the parts themselves say what you hold."""
  one = _knows().get(name)
  inbox[:] = [t for t in inbox if t[0] != f"from {name}" or not (it := _gives(t).get(name)) or one and it.n <= one.n]  # a change that nobody read, of a text that is gone
  old = one.text if one else ""
  if text != old:
    new = _changed(old, text) if old and text else ""
    if whole := bool(text) and not 0 < len(new) < len(text) + 300: _void(name)  # nearly all of it is new
    to_inbox("from " * (not whole) + name, text if whole else new or "It is gone, so what it said holds no more.", 1 << 30)
    _give(inbox[-1], name, text, None if whole else one)
  if text: stays[name] = None  # it outlives a forget() where it stands, in the cache, and what changed since is told once behind it
  else: stays.pop(name, None)

def _stays(t): return t[0] in stays and bool(_gives(t).get(t[0]))
def _lasts(t):
  """Whether a part outlives a forget() by itself. What each agent begins with does, up to what came of the last program of furb: then the past of all begins the same for good, and one that was cut still finds that in the cache."""
  begun = history[:max((n + 2 for n, one in enumerate(history[:50]) if one[1] in _START), default=0)]
  return t[0] in asks or t[0][0] == "@" or _stays(t) or t[0] not in _gives(t) and any(t is one for one in begun)

def _leave(stay, text):
  """The one place where a past changes. What stands before the first part that goes is still in the cache, so the text comes after it."""
  send("forget", [t[0] for t in stay], text, me.used)
  knows = _knows()
  own = {id(t) for t in stay}
  at = next((n for n, t in enumerate(history) if id(t) not in own), len(history))
  own -= {id(t) for t in history if _stays(t) and t.gives[t[0]] is not knows.get(t[0])}  # no cache holds what stands behind the cut: a text that changed comes there once, as it is now
  history[at:] = [_Part("past", text)] + [t for t in history[at:] if id(t) in own]
  me.used = 0
  for k, a in [*names.items()]:
    if isinstance(a, Call) and a.id == k and a.done() and not in_history(k): del names[k]  # its result goes with its name
  for name in [name for name in stays if name in knows]: stand(name, knows[name].text)
  for f in hooks["forget"] + hooks["look"]: start(f)

def _created(name, model, given=None, at=()):
  """An agent begins, fresh or as a copy, which leaves to its source all that runs and all that it was asked. The programs that its maker wrote for it run before anybody asks it, so agents that begin alike read the same at their start."""
  was, me.name, me.model, me.given = me.name, name, model or me.model, {k: v for k, v in getattr(me, "given", {}).items() if k == "bare"} | (given or {})
  random.seed()
  for k in kits.values():  # each session begins with the same texts, so only its birth says where it and furb keep the folders of its kits
    if at and (folder := k.settings.get("folder", "/"))[0] != "/": k.settings["folder"] = f"{at[folder[0] == 'k']}/{folder}"
  left = [] if not (begun := asks.get("setup")) else [*(t[1] for t in history if t[0] in [t.id for t in running.values() if t.ask is begun]), *(a.what[1][0] for a in calls.values() if a.what[0] == "first_programs"), *begun.first_programs][:-1]  # a copy of one that still begins does the rest itself
  for k, a in calls.items():
    a.lost = was if was != name else ""
    if names.get(k) is a: del names[k]
  for old in calls, asks, inbox: old.clear()
  if was == name: to_inbox("created", "You had ended, and a person opened you again with all that you know. What ran for you and what you were asked before is over.")
  elif was: to_inbox("created", f"You are {name} from here on, a copy of {was}. What {was} was asked stays with it{', and so does what runs: ' * bool(running)}{', '.join(running)}. Answer what you are asked after this.")
  detach()
  asks["room"] = Ask("room", None)
  _shared()
  if first_programs := [*([] if was or me.given.get("bare") else _START), *left, *me.given.get("first_programs", ())]: receive("ask", "setup", "None", "This is your start: programs that furb wrote, or who made you, and what came of each.", [*first_programs, "answer()"], name)

_offered = []

def members():
  """Who is here, and what each may do."""
  told = lambda p: "is here" if p["here"] else "never came" if p["gone"] is None else f"left {(loop().time() - p['gone']) / 60:.0f} min ago"
  return talk("main", lambda all: "\n".join(f"{p['name']} {told(p)}, and may {p['may']}" + ", as the owner of this machine" * p["owner"] for p in all), look="", people=True)

def allow(who, may):
  """Change what somebody may do: read, speak, command, or nothing, which ends his invitation."""
  return talk("main", command=f"/allow {who} {may}")

_seen = set()

def _new(p, *what):
  """What an ask never had before is progress, so its count of idle replies falls. The same call with the same end is none, and a call that fails again is none whatever it says."""
  key = hash(repr(what))
  if p and key not in _seen: p.idle = 0
  _seen.add(key)

def _nothing(p):
  """How many of the last replies for an ask called nothing, as `pass`, since something new came. One that waits on what runs does right."""
  codes = ["()" if "What runs: " in t[1] else history[n + 1][1] for n, t in enumerate(history[:-1]) if t[0] == "turn" and t[1].startswith("Your turn") and history[n + 1][0][:5] == "reply"]
  return next(n for n, code in enumerate([*codes[len(codes) - p.idle:][::-1], "()"]) if "(" in re.sub("#.*", "", code))

def _task(p):
  """What cannot go on when this ask cannot, or None when only the people can help. An agent that cannot go on with a part asks so by a number of his own. No answer to it is here either, so it is the task for which he was asked."""
  if not re.match(r"\w+ cannot go on: ", next((text for name, text in [*history, *inbox] if name == p.id), "")): return p
  return next((task for a in calls.values() if a.by and a.what[0] == "ask" and a.what[1][:1] == (p.asker,) and (task := asks.get(a.ask.id)) and task is not p), None)

def _stuck(p, idle):
  """A reply that did nothing, or three that brought nothing new, are told to the agent. Two that did nothing, six, three that failed, or one that was refused, are asked of who gave the task: another agent, or the people. What is missing outside, such as a login, is no question: the agent says so as its state, and no model is asked before it is there, somebody speaks to the agent or lets it try again."""
  if p.why.startswith("needs a person"):
    why, p.idle, p.why = p.why.removeprefix("needs a person").strip(": \n"), 0, ""
    a = call("ask", "@people", "None", f"{me.name} cannot go on: {why}", [{"state": "stuck", "why": why, "does": "try again", "wake": f"/model {me.model}"}], before_reply=True)
    a.needs, a.made = why, lambda got: setattr(hearer(a.by), "unread", True)
    return True
  nothing = 0 if p.why else _nothing(p)
  if nothing == 1: to_inbox("idle", f"That reply did nothing, and each reply is paid. Call, answer what you owe, or answer(Refused(why)). ask() an agent that you wait for: its answer wakes you.")
  if nothing > 1 or idle > 6 and not (_can_wake(p) and "(" not in history[-1][1]) or p.why and (idle > 3 or p.why.startswith("refused")):
    task = _task(asking.get())
    asker = "@people" if not task or not task.asker or "@" in task.asker or task.asker == me.name else task.asker
    task = task or asking.get()
    ask('typing.Literal["go on"] | str', f"{task.id if task.id != 'room' else 'I'} cannot go on: {p.why.strip() or ('two replies did nothing' if nothing > 1 else 'six replies brought nothing new')}. What now?", asker)
    p.idle, p.why = 0, ""
    return True
  if idle == 4: to_inbox("idle", f"Three replies brought nothing new, and nobody reads what you print. {'say() speaks to the room' if len(asks) == 1 else 'answer(value) gives who asked what he waits for, and ends his ask'}. Or try another way, wait in one program, or answer(Refused(why)).")

def _set(key, value):
  if key in ("machine", "places"): setattr(me, key, value)
  if key == "model" and "by" not in me.given: _take(value)  # a task keeps its model
  if key[:5] in ("kits.", "model"): _goes_on("no kit ")  # one may answer for the model now

def _take(name):
  """This model answers from now on, also what waits for the one before, such as at its limit. The same one again tries what was stuck."""
  new, me.model = name != me.model, name
  _goes_on()
  if new: _again()
  return name if new else f"{name}, as before"

def _goes_on(words=""):
  """What was stuck tries again, since what it waited for may be there. words stand in why it could not go on."""
  for a in [a for a in calls.values() if a.needs and words in a.needs]:
    if a.by: hearer(a.by).unread = True
    a.cancel()
  for p in asks.values():
    if p.why.startswith("needs a person") and words in p.why: p.why, p.unread = "", True  # nobody was asked yet, since other work of it ran

_older, _waits = [], []  # the replies that the last words of a person came after, while they are held, and what waits in them

def _replies(): return [a for a in calls.values() if a.id.startswith("reply")]
def _knew(names): return [x for name in names if name in calls or name in running for x in asks["room"].known.get(name, ())]
def _left(p):
  """The words of people that wait for a reply. What an older program was asked for stays with it while it lives, also one that waits for long."""
  return [x for x in p.words if x not in _knew(p.known)]

def _asked():
  """Your turns as the model is asked with them. One that still grows is a copy here, so _same() finds that it changed."""
  return [[*t] if t[0] in calls and calls[t[0]].what[0] == "reply" else t for t in history]

def _beside():
  """What the reply to new words of a person must know of one that goes on beside it."""
  if not (names := [name for name in _older if name in calls or name in running]): return ""
  return f". {' and '.join(names)} began before these words and goes on: what it says comes at once, and all else that it does waits for your first statement that is no say(). When these words change it, begin with {' and '.join(f'stop({name!r})' for name in names)}, and else do only what is new"

def _moved():
  """What was asked before the last words of a person is held until the reply to them begins to act, or is over."""
  if any(p.called and p.now for p in asks.values()) or any(a.before_reply and a.id not in _older and not getattr(a, "acts", 0) for a in _replies()): return
  _older.clear()
  while _waits: (one := _waits.pop(0)).done() or one.set_result(None)

async def _in_turn(name, text):
  """What a program says goes out at once. Each other statement waits here while its reply is held."""
  if name not in calls and name not in _older: return
  tree = ast.parse(text, name)
  if all(isinstance(one, ast.Expr) and isinstance(one.value, ast.Call) and getattr(one.value.func, "id", "") == "say" for one in tree.body) and sum(isinstance(one, (ast.Call, ast.Await)) for one in ast.walk(tree)) == len(tree.body): return
  while name in _older:
    _waits.append(one := loop().create_future())
    await one
  if name in calls: calls[name].acts = True
  _moved()  # these go on after this statement, so a stop() in it comes before what it stops

def _again(said=False):
  """Ask anew where a reply ran nothing yet. New words of a person let one go on beside theirs, and join those that were asked beside it before, while no answer to these came. What people had said before them stays with the older reply, as known."""
  for a in [a for a in _replies() if (_older and a.id not in _older and not a.got if said else not a.parts)]:
    if a.by: a.by.unread, a.by.idle = True, max(0, a.by.idle - 1)
    a.cancel()
  if said and (new := [a.id for a in _replies() if a.id not in _older]):
    _older.extend(new); asks["room"].known = asks["room"].known | dict.fromkeys(new, asks["room"].words[:-1])

_yours = set()

def _source(name, code):
  """The text of a program or of a kit, where inspect.getsource and a traceback look for it."""
  _yours.add(name)
  linecache.cache[name] = len(code), None, code.splitlines(True), name

class _Near(dict):
  """What Python itself brings, behind the names of a program. A function of furb or of a kit that begins with _ is found there too, since the code that a model reads calls it."""
  def __missing__(self, name):
    one = next((f for those in (globals(), *map(vars, kits.values())) if name[:1] == "_" and callable(f := those.get(name))), None)
    if one is None: raise KeyError(name)
    return one

names["__builtins__"] = _Near(vars(__import__("builtins")))

def _fault(x):
  """A fault as you read it: the lines of your programs and of kits that led there, and the place itself unless furb refused."""
  if getattr(x, "filename", "") == (program.get() or None): x.add_note("A reply is one Python program, with no prose" + ", and answer(value) ends your ask" * (len(asks) > 1))
  told = [traceback.TracebackException.from_exception(x)]
  for one in told:
    own = [f for f in one.stack if f.filename in _yours]
    own = [f for f in own[:-3] if f.filename not in kits][-1:] * all(f.filename in kits for f in own[-3:]) + own[-3:]  # a deep kit never hides the line that called it
    if one.stack and one.stack[-1] not in own and (not own or one.exc_type_str != f"{__name__}.Refused"): own.append(one.stack[-1])
    one.stack = traceback.StackSummary.from_list([_brief(f) for f in own])
    told += [y for y in (one.__cause__, one.__context__, *(one.exceptions or ())) if y]
  _inside(x, told[0].stack)
  text, out = "".join(told[0].format()), getattr(x, "out", "")
  if out and getattr(out, "told", 0) and (how := out.how):
    seen = {*(grep(how) if isinstance(how, str) else how)(out.lines)}
    text = text.replace(shorten(out, 8000), shorten("\n".join(row for n, row in enumerate(out.lines, 1) if n not in seen), 8000))
  return text

def _inside(x, rows):
  """What the names on the line held when a function of a program failed, since they are gone with it."""
  at, inner = x.__traceback__, None
  while at:
    if at.tb_frame.f_code.co_filename[:5] == "reply" and at.tb_frame.f_code.co_name != "<module>": inner = at
    at = at.tb_next
  for f in rows if inner else ():
    if (f.filename, f.lineno, f.name) == (inner.tb_frame.f_code.co_filename, inner.tb_lineno, inner.tb_frame.f_code.co_name):
      f.locals = {k: _short.repr(v) for k, v in inner.tb_frame.f_locals.items() if re.search(rf"\b{re.escape(k)}\b", f.line or "") and not callable(v)}

_short = _reprlib.Repr(maxstring=100, maxother=100, maxlong=100)

def _brief(f):
  """A place in a program without the marks below it, once its statement is long: you wrote it just before, and each mark is paid."""
  return f if max(len(f.line or ""), (f.end_lineno or f.lineno) - f.lineno and 200) < 200 else traceback.FrameSummary(f.filename, f.lineno, f.name, line=(f.line or "").split("\n")[0][:120] + " ...")

def _tasks(): return sorted(asyncio.all_tasks(), key=lambda t: (len(t.get_name()), t.get_name()))

def _maker():
  """The space whose code runs now: that of a kit, which takes what it made along when it goes, or yours."""
  f = inspect.currentframe()
  while f and f.f_globals.get("__name__") == __name__: f = f.f_back
  return f and f.f_globals.get("__name__")

def load(name, code, settings=None):
  """Run a kit, or its next version, over the names of furb, and give what it binds. When it raises, the version before stays."""
  old = {k: [*fs] for k, fs in hooks.items()}
  for fs in hooks.values(): fs[:] = [f for f in fs if f.__module__ != name]
  new = types.ModuleType(name)
  space = vars(new)
  space.update({**globals(), "__name__": name, "source": code, "settings": settings or {}, "COMMANDS": {}, "WORDS": {}})
  had = dict(space)
  try:
    exec(compile(code, name, "exec"), space)
    space.update({k: space[now] for k, now in _aliases(new).items()})
  except BaseException:
    hooks.clear()
    hooks.update(old)
    raise
  new.__all__ = [k for k, v in space.items() if k[0] != "_" and k not in ("COMMANDS", "WORDS") and had.get(k) is not v and not isinstance(v, types.ModuleType)]
  _swap(name, new)
  _source(name, code)
  if me.name: _shared()
  _offer()
  return {k: space[k] for k in new.__all__}

def _swap(name, new=None):
  """A kit takes the place of its version before, or goes. A name that two kits give is that of the later one, and the other has it again when that one goes. What you bound to a name yourself stays."""
  old = kits.get(name)
  if new: kits[name] = new
  else: kits.pop(name, None)
  for k in dict.fromkeys([*getattr(old, "__all__", ()), *getattr(new, "__all__", ())]):
    if k in names and names[k] is not globals().get(k) and not any(names[k] is getattr(one, k, None) for one in (old, *kits.values())):
      if new and k in _verbs(new) and not hasattr(old, k): to_inbox("kits", f"The kit {name} gives {k}(). The {k} that you bound stays, so that of the kit is kits[{name!r}].{k}")
      continue
    names.pop(k, None)
    if given := [getattr(one, k) for one in kits.values() if k in one.__all__]: names[k] = given[-1]
    elif k in globals(): names[k] = globals()[k]

_both = set()  # each verb that two kits give, as told

def _shared():
  """One of two kits with a verb of the same name hides the other. It is told once: by the first agent to the people, and to each agent."""
  now, by = set(), {}
  for name, one in kits.items():
    for k in _verbs(one):
      if k in by: now.add((*sorted((by[k], name)), k))
      by[k] = name
  for a, b, k in sorted(now - _both):
    text = f"The kits {a} and {b} both give {k}(), and that of {by[k]} answers. /config kits.{a if by[k] == b else b}.on false turns the other one off"
    if getattr(me, "given", None): to_inbox("kits", text)
    else: say(text)
  _both.clear(), _both.update(now)

def teach(name, code, settings=None):
  """Load a kit and say what each of its verbs does."""
  load(name, code, settings)
  told = "\n".join(f"{'await ' * inspect.iscoroutinefunction(v)}{k}{inspect.signature(v)}: {inspect.getdoc(v)}" for k, v in _verbs(kits[name]).items())
  if told or f"kit {name}" in stays: stand(f"kit {name}", told)

def _looks():
  """Kits look at the disk at "look": once a second after the last of them, since a landing gives an agent all, one after the other."""
  me.looks = mine = getattr(me, "looks", 0) + 1
  if me.name and hooks["look"]: loop().call_later(1, lambda: mine == me.looks and [start(f) for f in hooks["look"]])

def _change(name, code, settings=None):
  """A kit comes, changes, or goes when it has no code. New settings alone run nothing again."""
  old = kits.get(name)
  if code is None: _off(name) if old else None
  elif getattr(old, "source", None) == code: old.settings = settings or {}
  else:
    try: (load if old and f"kit {name}" not in stays else teach)(name, code, settings)  # what its verbs say now, for who read what they said
    except Exception as why:
      if old: raise  # each agent then goes on with the text before
      to_inbox(f"kit {name}", f"this text does not run, so it brings nothing: {why!r}")

def _off(name):
  """A kit goes with its hooks, its verbs, its programs and its calls. What it kept in me stays, for when it comes back."""
  old, gone = kits[name], [*_verbs(kits[name])]
  for fs in hooks.values(): fs[:] = [f for f in fs if f.__module__ != name]
  _swap(name)
  _shared()
  for t in _tasks():
    if name in (getattr(t, "kit", None), getattr(t.get_coro().cr_frame, "f_globals", {}).get("__name__")): t.cancel()
  vars(old)["__name__"] = ""  # what its programs still do as they stop, such as the end of an agent, is not taken from them
  for a in [a for a in calls.values() if a.kit == name]:
    send("stop", a.id)
    finish(calls.pop(a.id), None, f"the kit {name} was turned off")
  stays.pop(f"kit {name}", None), _void(f"kit {name}")
  to_inbox(f"kit {name}", f"it was turned off, so these are gone: {', '.join(k for k in gone if not any(k in one.__all__ for one in kits.values())) or 'its hooks'}")
  _offer()

people = members

# Whom each function is for, here and as COMMANDS of a kit: what a person reads of it, "" when it is for agents alone, or "/new" at an older name, which leads there. One that nothing names shows with its first line.
_COMMANDS = {"model": "Change the model", "effort": "Change how much it thinks", "config": "Change a setting", "cd": "Work in another folder", "stop": "Stop what runs", "members": "See who is here", "people": "/members", "allow": "Change what a person may do",
  **dict.fromkeys("bash read write files ask answer say forget kit reload".split(), "")}

async def cd(folder=""):
  """Work in another folder: a path from the one of now, also with ~ or .., and with none that of the session."""
  to = f"{me.cwd}/{folder}" if folder and folder[0] not in "/~" and me.cwd != "." else folder or "."
  script = 'unset CDPATH; to=$(cat); case $to in "~"|"~/"*) to=$HOME${to#"~"};; esac; pwd -P; (cd ~ && pwd -P); cd -- "$to" && pwd -P'
  code, said, *_ = await call("bash", script, to, 30, ".", made=list)  # from the folder of the session, since that of now can be gone
  if code: raise Refused(f"{folder or 'the folder of the session'}: {said.strip().rpartition(': ')[2]}. This agent stays in {'the folder of the session' if me.cwd == '.' else me.cwd}")
  base, home, there = said.splitlines()
  me.cwd = "." if there == base else there[len(base) + 1:] if there.startswith(base + "/") else "~" + there[len(home):] if f"{there}/".startswith(home + "/") else there
  await bash("pwd")  # the window shows where the last command ran
  return f"This agent works in {there} now, and so does each program of it that still runs"

# What a word of a command names, here and as WORDS of a kit: a kind that a window knows, such as "agent", the few values that it can be, or "" for what a person likes.
_WORDS = {"stop": {"name": "what runs"}, "cd": {"folder": "folder"}}

def _aliases(kit): return {k: now[1:] for k, now in getattr(kit, "COMMANDS", {}).items() if now[:1] == "/"}

def _verbs(kit):
  """What a kit gives to call: each function that is no hook, by its name of now."""
  hooked = [f for fs in hooks.values() for f in fs]
  return {k: f for k in getattr(kit, "__all__", ()) if isinstance(f := getattr(kit, k), types.FunctionType) and f not in hooked and k not in _aliases(kit)}

def _by_kit():
  """Each function that a person can call, by the kit that gives it."""
  return {"furb": {k: globals()[k] for k in _COMMANDS}} | {name: {k: getattr(one, k) for k in _aliases(one)} | _verbs(one) for name, one in kits.items()}

def _actions(of=""):
  """Those of one kit, or all: of two kits with one name the later one answers."""
  every = _by_kit()
  return every.get(of, {}) if of else {k: f for given in every.values() for k, f in given.items()}

def _kind(t):
  """What a person reads of a type."""
  return {str: "text", bool: "yes or no", int: "number", float: "number", list: "list of texts"}.get(t, "any")

def _words(f):
  """The words that a command takes, with the type of each: its annotation, else the type of its default, else a text."""
  return [(p, p.annotation if p.annotation is not p.empty else str if p.default is p.empty else type(p.default)) for p in _signature(f).parameters.values()]

def _offer():
  """Say what can be called as a command, when that changed. Each event ends here, so what waits for its turn looks again."""
  _moved()
  now = [me.name, source, *(getattr(k, "source", k) for k in kits.values())]
  if not me.name or now == _offered: return  # the texts of an agent that nobody made yet change with each kit, and a list for each took 2 MB of every agent
  _offered[:] = now
  def told(kit, k, f):
    """One command. The one that another kit hides has the name of its kit in front, by which each can be called."""
    says = (getattr(kits[kit], "COMMANDS", {}) if kit in kits else _COMMANDS).get(k)
    means = (getattr(kits[kit], "WORDS", {}) if kit in kits else _WORDS).get(k, {})
    about = f"/{says[1:]} is its name now." if says and says[0] == "/" else (inspect.getdoc(f) or "").partition("\n")[0]
    return {"name": k if all_[k] is f else f"{kit}:{k}", "kit": kit, "about": about, "words": [described(p, t) | ({"of": of} if (of := means.get(p.name)) else {}) for p, t in _words(f)]} | ({} if says is None else {"label": "", "now": says[1:]} if says[:1] == "/" else {"label": says})
  every, all_ = _by_kit(), _actions()
  described = lambda p, t: {"name": p.name, "type": _kind(t), "must": p.default is p.empty} | ({} if p.default is p.empty else {"default": p.default if isinstance(p.default, (str, int, float, list, dict, tuple, type(None))) else getattr(p.default, "__name__", repr(p.default))})
  send("commands", [{"name": "run", "kit": "furb", "label": "", "about": "Run Python in this agent.", "words": [{"name": "code", "type": "text", "must": True}]}] + [told(kit, k, f) for kit, given in every.items() for k, f in given.items() if kit != "furb" or all_[k] is f])

def _order(who, line, why=""):
  """A person calls a function. No model is asked, and you read of it in your next turn."""
  name = f"command{loop().row}"
  p = Ask(name, None)
  p.who = who
  to_inbox(name, f"{who} gave {line}")
  parts = _begin(p, name)
  for one in f"await __import__('sys').modules['furb']._called({who!r}, {line!r}, {why!r})", None: parts.put_nowait(one)

async def _called(who, line, why=""):
  """Run a command, and tell who gave it what came of it."""
  failed, own, (name, rest) = True, program.get(), (line.removeprefix("/").split(None, 1) + ["", ""])[:2]
  try:
    if why: raise Refused(why)
    got = await _play(own, rest) if name == "run" else _call(name, rest.strip())
    if inspect.isawaitable(got): got = await got
    told, failed = "" if got is None or got is True and name != "run" else got if isinstance(got, str) else repr(got), False
  except asyncio.CancelledError as x: told = f"it was stopped {x}".strip()
  except Refused as x: told = str(x)
  except BaseException as x: told = "".join(traceback.format_exception_only(x)).strip()
  seen = [t[1] for t in history + inbox if t[0] == f"from {own}"]
  if seen and ("\n" + seen[-1].rstrip()).endswith("\n" + told.strip("\n").rstrip()): told = ""  # its program or its call showed it already, such as an image
  if told: to_inbox(f"from {own}", shorten(told, 2000))
  said = shorten("\n".join([*seen, told]).strip())
  if said or "@" in who: send("say", who, own, said or "done", failed)  # an agent of this session knows by its call that it came

async def _play(name, code):
  """Run Python, and give the value of its last line."""
  tree = ast.parse(code, name)
  last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
  for part, how in (tree, "exec"), (last and ast.Expression(last.value), "eval"):
    got = part and eval(compile(part, name, how, ast.PyCF_ALLOW_TOP_LEVEL_AWAIT), names)
    if inspect.iscoroutine(got): got = await got
  return got

def _call(name, rest):
  """Call a function with the words of a line. key=value stands before or after the others. Each of the rest takes one word while another must follow, and so does a name or a number before a text. Else it takes all that is left."""
  of, _, own = name.rpartition(":")
  f = _actions(of).get(own)
  if not f: raise Refused(f"no command has the name /{name}")
  all_, given = [(p, t) for p, t in _words(f) if p.kind is not p.VAR_KEYWORD], {}
  key = "|".join(p.name for p, _ in all_) or "$^"
  while m := re.match(rf"({key})=(\S*)(\s+|$)", rest) or re.search(rf"(?:^|\s+)({key})=(\S*)()$", rest):
    given[m[1]] = m[2]
    rest = rest[m.end():] if m.start() == 0 else rest[:m.start()]
  plain = [(p, t) for p, t in all_ if p.name not in given and p.kind is not p.KEYWORD_ONLY]
  while rest:
    if not plain: raise Refused(f"/{name} takes no more words, and not {rest!r}")
    (p, t), *plain = plain
    more = any(q.default is q.empty or q.default is None and k is str for q, k in plain) or plain and plain[0][1] in (str, int, float) and (t in (bool, int, float) or p.name in ("id", "to", "name", "key", "label"))
    given[p.name], rest = (rest.split(None, 1) + [""])[:2] if more else (rest.removeprefix(p.name + "="), "")
  lacks = [p.name for p, _ in all_ if p.default is p.empty and p.name not in given and p.kind is not p.VAR_POSITIONAL]
  if lacks: raise Refused(f"/{name} needs {' and '.join(lacks)}: {(inspect.getdoc(f) or '').partition(chr(10))[0]}")
  for word, kind in (getattr(kits.get(f.__module__), "WORDS", None) or _WORDS).get(f.__name__, {}).items():  # a file or an agent can have the sign @ in front, as in a message: @src/log.rs or @"a shot.png"
    if word in given and isinstance(kind, str) and kind not in ("", "person"): given[word] = re.sub(r'(?<!\S)@(?:"([^"]+)"|(?=\S))', lambda m: m[1] or "", given[word])
  took = {p.name: tuple(_typed(p.name, t, one) for one in given[p.name].split()) if p.kind is p.VAR_POSITIONAL else _typed(p.name, t, given[p.name]) for p, t in all_ if p.name in given}
  if all(p.kind is not p.VAR_POSITIONAL for p, _ in all_): return f(**took)
  bound = _signature(f).bind_partial()
  bound.arguments = took
  bound.apply_defaults()  # what stands before *words goes by its place, so none of it can be left out
  return f(*bound.args, **bound.kwargs)

def _typed(name, kind, said):
  """A word of a command as the type that the function takes."""
  if kind is str: return said
  if kind is bool and said in ("yes", "on", "true", "True", "no", "off", "false", "False"): return said in ("yes", "on", "true", "True")
  if kind is list and said[:1] != "[": return said.split()
  try: got = ast.literal_eval(said)
  except (ValueError, SyntaxError): got = said
  if _kind(kind) != "any" and not isinstance(got, (int, float) if kind in (int, float) else kind): raise Refused(f"{name} takes {_kind(kind)}, and not {said!r}")
  return got

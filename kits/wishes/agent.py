"""wishes: what people want, on a list."""

# What follows is in no text that you read at your start. await read("furb://kits/wishes/agent.py", span()) shows it.
COMMANDS = {"goal": "Work until a command ends well. Each time the agent comes to rest the command runs, until it succeeds", "wishes": "See what was asked for. What is open, who has it, and what holds always", **dict.fromkeys("wish points progress prove_wish drop_wish reopen_wish assign_wish search_messages".split(), ""), "drop": "/drop_wish", "reopen": "/reopen_wish", "prove": "/prove_wish", "messages": "/search_messages"}
WORDS = {"goal": {"command": "", "words": ""}, "prove_wish": {"id": "open wish"}, "progress": {"id": "open wish"}, "drop_wish": {"id": "wish that stands"}, "reopen_wish": {"id": "wish that is over"}, "assign_wish": {"id": "open wish", "to": "agent"}}
import difflib as _difflib, functools as _functools, hashlib as _hashlib, json as _json, pickle as _pickle, posixpath as _posix, shlex as _shlex, time as _time, tomllib as _tomllib  # a name with _ is none of the agent, so it stays there when this kit goes
_FOLDER = ".furb/wishes"  # where the list stands of a project that has one there
_APART = "$FURB_HOME/wishes/at"  # where that of each other project stands, so that nobody finds a new folder in a repository of somebody else
_RULES = "$FURB_HOME/wishes/rules.toml"  # what holds in each folder of a person
_GIVEN = "$FURB_HOME/wishes/commands"  # a digest of each command that was given to a list on this machine, with its folder
_HEAD = "# What people want here, in their own words. furb writes this file, no commit holds it, and /wishes shows it.\n"
_HOW = """What people want of you stands on a list that outlives your past and this session, so nobody says a thing twice. Sort each message before you work on it:
- await wish("their words, copied") for each single thing that they want done. rule=True is for what holds in each later task too. What code can hold gets its code in the same reply, since a promise holds nothing: `await make_kit("double", double)` gives each agent here a function of yours, and `budget(2)` bounds the dollars. How to do the task that they give with it, as "do it alone", is no rule: it belongs to that wish and ends with it. everywhere=True beside it only when they say that it holds in all their projects. … may stand for words that you leave out. source="notes.txt" names the file when his words stand there.
- await points({"words copied from a point": "", "those of another": "why you refuse it"}, source="review.md") when they hand over a report, a review or a list of findings. Read it, judge each point, and put all of them there in one call before you begin: each is a wish then, open until prove_wish(), or refused with that reason, and they see which. drop_wish("wish3", "why it does not hold") refuses one later.
- await wish("their words", of="wish3") when they say more of one, or say it again: then it is open again.
- print(await search_messages("wish3")) gives all that they said of one, whole. Read it before you begin one that you did not hear yourself. search_messages("red door|blue gate") finds any other message.
- await wish("") once nothing more of it belongs there: a question, thanks and talk do not.
- An ask that names wish3, or holds the words of it, gives them to that agent and says on the list who works on it. An expert has it from then on until its proof holds, and you hear of its end alone. With the answer of any other agent it is yours again: an answer is no proof. await assign_wish("wish3", "look") gives it to another by name, also back after a mere question, and after="the new side has landed" names what starts one that begins later.
- await progress("wish3", ["Draw the panel", "Open a part", "Land it"], title="Views of the context") when the work on one takes more than some minutes, and progress("wish3", done=1) as each step ends: they see how far it is and need not ask.
- await prove_wish("wish3", "a command that fails while it is not done", "what they can try now, or where the result stands") runs it, and exit 0 ends the wish. The room then shows them its end with those last words, so say it nowhere else. await prove_wish("wish3") asks the person instead, for what no command can show.
- await goal("cargo test", "their words") when they want you to go on until something holds that a command shows. Work, and end your reply: furb runs it each time you rest, and wakes you with why it fails, until it ends well.
- await drop_wish("wish3", "their words") when they took it back. reopen_wish("wish3", why) and print(await wishes()) are there too."""
_own = vars(me).setdefault("wishes", {"said": [], "told": {}, "text": "", "asked": set()})
_own.setdefault("rules", ""), _own.setdefault("read", set())

# The list is a file, so it outlives a session, each agent and each window read the same one, and a person can change it by hand.
# All worktrees of a repository have the one of its main folder, and each agent goes on with what was asked in its own worktree.

def _flat(text): return " ".join(text.split())
def _id(name): return ("rule" if str(name)[:4] == "rule" else "wish") + re.sub(r"\D", "", str(name))
def _path(kind="wish"): return _RULES if kind == "rule" else _own.get("list", f"{_FOLDER}/list.toml")
def _quotes(r): return [r["words"], *r.get("also", [])]
def _counts(r, said):
  """For the numbers of the kit learn: the rounds until he takes a thing, and how often he came back to it with more words. A row from before has neither."""
  if "rounds" in r and r["state"] == "done": r["rounds"] += 1
  if "rounds" in r and said and loop().time() - r["at"] > 600: r["again"] = r.get("again", 0) + 1  # what he adds at once belongs to the first time
def _parts(words): return [p.strip() for p in re.split(r"…|\.\.\.", _flat(words)) if p.strip()]

def _rows(text, kind="wish"):
  """The wishes of a file, for the caller to change. An agent at rest looks at them at each event, and a list of 127 KB took it 35 ms each time, so a text is read once."""
  return _pickle.loads(_parsed(text, kind))

@_functools.lru_cache(2)  # the list and the rules
def _parsed(text, kind):
  """The wishes of a file. One that a person wrote there with no name gets one, and what is none is refused, since the next write would lose it."""
  try:
    got = _tomllib.loads(text)
    rows = [{"who": "@people", "agent": "main", "state": "open" if kind == "wish" else "rule", **r} for r in got.pop("wish", [])]
    if got: raise TypeError(f"`{next(iter(got))}` is no [[wish]]")
    for n, r in enumerate(rows, 1):
      if not isinstance(r.get("words"), str) or not r["words"].strip(): raise TypeError(f"{r.get('id') or f'[[wish]] number {n}'} has no `words`")
  except (_tomllib.TOMLDecodeError, AttributeError, TypeError) as why: raise Refused(f"{_path(kind)} cannot be read, so the list stands still until it is repaired: {why}") from None
  for r in rows:
    if not r.get("id"): r["id"] = _next(rows, kind)
  return _pickle.dumps(rows)

def _all(): return _rows(_own["text"]) + _rows(_own["rules"], "rule")

def _next(rows, kind): return f"{kind}{1 + max([int(_id(r.get('id') or '')[4:] or 0) for r in rows], default=0)}"

_MARKS = re.compile(r'''"""(?:\\.|[^\\])*?"""|\'{3}.*?\'{3}|"(?:\\.|[^"\\\n])*"|'[^'\n]*'|(?P<note>#[^\n]*)|(?P<head>^[ \t]*\[\[)|(?P<key>^[ \t]*[\w-]+[ \t]*=)''', re.S | re.M)  # a # in a text is no comment

def _notes(text):
  """What a person wrote beside the wishes of a file: for each one the comments above it and those in it, and those after the last."""
  each, loose = [], []
  for m in _MARKS.finditer(text):
    if m.lastgroup == "head": each.append((loose, [])); loose = []
    elif m.lastgroup == "key" and each: each[-1][1].extend(loose); loose = []
    elif m.lastgroup == "note" and m[0] != _HEAD.strip(): (loose if not each or not text[text.rfind("\n", 0, m.start()) + 1:m.start()].strip() else each[-1][1]).append(m[0].rstrip())
  return each, loose

def _text(rows, notes=None, last=()):
  put = lambda v: _json.dumps(v, ensure_ascii=False).replace("\x7f", "\\u007f")
  notes, said = notes or {}, lambda those: "".join(f"{one}\n" for one in those)
  text = ""
  for r in rows:
    above, within = notes.pop(r["id"], ((), ()))
    text += f"\n{said(above)}[[wish]]\n{said(within)}" + "".join(f"{k} = {put(v)}\n" for k, v in r.items())
  left = [one for pair in notes.values() for those in pair for one in those] + [*last]  # of a wish that is gone, his words stay
  return _HEAD + text + ("\n" + said(left) if left else "")

async def _sees():
  async with _own.setdefault("finds", asyncio.Lock()):  # one looks, and who comes meanwhile waits: the list is on its way then, and the older place is empty
    if "list" not in _own or loop().time() >= _own.get("again", 0): await _find(True)  # a folder can move below a session that goes on, so it looks again after a minute

async def _load(before_reply=False):
  read = lambda: call("files", [_RULES, _path()], {}, 0, ".", made=lambda got: dict(got), before_reply=before_reply)
  await _sees(); got = await read()
  if _path() not in got and _own.get("text"): _own["again"] = 0; await _sees(); got = await read()  # another agent took it along
  _own["text"], _own["rules"] = got.get(_path(), ""), got.get(_RULES, "")

async def _find(before_reply):
  """Where the list stands: in the project when one stands there, and else in the home of furb, by the name of the folder and a sign of its whole path."""
  _own.pop("home", None); _own["again"] = loop().time() + 60  # set before the look: one that fails is not made again at each word
  link = re.match(r"gitdir: (/.+)/\.git/worktrees/([^/\s]+)", dict(await call("files", [".git"], {}, 0, ".", before_reply=before_reply)).get(".git", ""))
  _own["top"], _own["tree"] = (link[1] + "/", link[2]) if link else ("", "")
  here = _own["top"] + _FOLDER
  if not await call("files", [f"{here}/list.toml", f"{here}/.gitignore"], {}, 1, ".", before_reply=before_reply):
    whole = await _whole(before_reply)
    here = f"{_APART}/{re.sub(r'[^A-Za-z0-9.-]', '-', whole.rpartition('/')[2])[:40]}-{_hashlib.sha256(whole.encode()).hexdigest()[:8]}"
    has = {path.rpartition("/")[2] for path, _ in await call("files", [f"{here}/list.toml", f"{here}/folder.json"], {}, 1, ".", before_reply=before_reply)}
    if "list.toml" not in has and _own["gone"]: await _along(here, before_reply)
    elif has == {"list.toml"}: start(_along, here)  # it says only whose the list is, so no reply waits for it
  _own["list"] = f"{here}/list.toml"

async def _along(here, before_reply=False):
  """The list of a project that was moved or renamed goes along, and whose it is stands beside each list."""
  was = await call("bash", f"python3 -B {_shlex.quote(settings['folder'] + '/moved.py')} {_shlex.quote(await _whole())} {here.rpartition('/')[2]}  # for {_GIVEN}", "", 20, ".", made=lambda got: got[1].strip(), before_reply=before_reply)
  if was[:1] == "/": send("say", "", "", f"This project stood in `{was}` before. Its list of wishes came along: /wishes shows it.")

# Whether a list has lost its folder: only then can one belong to a project that has none, and only then a reply waits for the start of a Python, 2 s on a busy machine. A name that JSON writes another way counts as lost.
_GONE = r"""{ sed -n 's/.*"folder": "\([^"]*\)".*/\1/p' "${FURB_HOME:-$HOME/.furb}"/wishes/at/*/folder.json 2>/dev/null | while IFS= read -r one || [ -n "$one" ]; do [ -d "$one" ] || { echo gone; break; }; done; }"""

async def _whole(before_reply=False):
  """The whole path of the project, for a worktree that of its main folder."""
  if "home" not in _own: _own["home"], _own["gone"] = await call("bash", f"cd {_shlex.quote(_own.get('top') or '.')} && pwd -P && {_GONE}  # for {_GIVEN}", "", 20, ".", made=lambda got: (got[1].strip().split("\n")[0], got[1].rstrip().endswith("\ngone")), before_reply=before_reply)
  return _own["home"]

async def _rewrite(how, kind="wish"):
  """Change a list. When somebody else changed it in the meantime, the change is made again on his."""
  while True:
    await _load()
    path, own = _path(kind), "rules" if kind == "rule" else "text"
    old = _own[own]
    rows, (notes, last) = _rows(old, kind), _notes(old)
    notes = {r["id"]: those for r, those in zip(rows, notes)}
    got = how(rows)
    new = _text(rows, notes, last)
    if rows == _rows(old, kind): return got
    if not old: await _hidden(path.rpartition("/")[0])
    try: await call("write", path, new, ".", _hashlib.sha256(old.encode()).hexdigest() if old else None)
    except Refused:
      await _load()
      if _own[own] == old: raise
      continue
    if not old and path[:len(_APART)] == _APART: await _along(path.rpartition("/")[0])
    _own[own] = new  # the last step, so no reply opens between the row and the word that tells of it
    return got

async def _hidden(folder):
  """Have git ignore the folder of the list. A write to a file that stands is refused, and everybody sees that refusal, so it is looked for first."""
  if folder[0] == "$" or await call("files", [f"{folder}/.gitignore"], {}, 0, "."): return  # the home of furb is no repository
  try: await call("write", f"{folder}/.gitignore", "*\n", ".", None)
  except Refused: pass  # another agent wrote it just now

def _human(name):
  """Whether a person said it: furb itself speaks to an agent as @furb, and a kit can bring words by the name of a person that he never said."""
  return name[:1] == "@" and name.split()[0] != "@furb" and (name.partition(" about ")[2].split() or [""])[0] not in getattr(me, "unsaid", ())

def _teller(t):
  """The person who said a part of the history, also by an ask, whose last line names who asks."""
  asks_ = re.search(r"\n\[(@\S+) asks: [^\n]*\]$", t[1]) if re.fullmatch(r"ask\d+", t[0]) else None
  return next((name for name in (t[0], asks_ and asks_[1]) if name and _human(name)), "")

def _person():
  """Who gave the command that runs now, or nobody when an agent calls."""
  who = getattr(asking.get(), "who", "")
  return who if _human(who) else ""

def _speaker(words, source=""):
  """The person who said these words, here or in the text of a source, so nothing stands on the list that nobody said."""
  parts = _parts(words)
  said = [(who, t[1]) for t in reversed(history + inbox) if (who := _teller(t))]
  for name, text in [((said or [["@people"]])[0][0], source)] if source else said:
    if parts and all(p in _flat(text) for p in parts): return name.split()[0]
  raise Refused(f"no person said this, so copy their words as they stand: {words[:200]!r}")

_IMAGE = r"!\[[^\]\n]*\]\([^)\n]*/furb/images/[^)\n]+\)"

def _pictures(words):
  """The images of the message that holds these words, when the words name none themselves: `make it like this one` says nothing without them."""
  text = next((t[1] for t in reversed(history + inbox) if _teller(t) and _parts(words) and all(p in _flat(t[1]) for p in _parts(words))), "")
  return [] if re.search(_IMAGE, words) else [*dict.fromkeys(re.findall(_IMAGE, text))]

def _with(rows):
  """The line of each wish, and behind it each image of it that this agent has not before it."""
  seen, lines = "\n".join(t[1] for t in history + inbox), []
  for r in rows: lines += [_line(r), *(one for one in r.get("images", []) if r["state"] in ("open", "rule") and one not in seen and one not in lines), *([_tried(r)] if r.get("tries") and _mine(r) and _tried(r) not in seen else [])]
  return lines

def _tried(r):
  """What the person will do with a wish first, for who works on it."""
  return f"{r['id']} is right once it stands this, which {r['who']} will do first, as somebody fresh reads his words. Do it yourself on the real thing before he does, since a case of your own making shows what you thought of alone:" + "".join(f"\n- {one}" for one in r["tries"])

def _line(r):
  state = {"open": "is open" + f", and begins after {r.get('after')}" * bool(r.get("after")) + f", and ends by itself once `{r.get('until')}` ends well" * bool(r.get("until")), "rule": "holds always", "done": "is done", "dropped": "was refused" if r.get("refused") else "was dropped"}[r["state"]]
  if _quotes(r) == [r.get("until")]: return f"{r['id']} {state}"  # its words are that command
  return f"{r['id']} {state}: {' … and: '.join(q if r['state'] in ('open', 'rule') else q[:80] for q in _quotes(r))}" + (f" ({r['why']})" if r.get("why") else "") + (f" ({r['writer']} wrote it at {r['source']})" if r.get("writer") else "")

def _here(r): return r["state"] == "open" and r.get("tree", "") == _own.get("tree", "")
def _mine(r):
  """An open ask says what this agent works on, and the list only repeats it a moment later. While others work on a wish it is not for who gave it to them."""
  return _here(r) and (_names(r) or r["agent"] == me.name and not {*r.get("with", [])} - {me.name})

def _names(r):
  """Who asks this agent for work on a wish, by its name or his words for it. What a yes or a no answers is no work."""
  asked = [(p.asker, " ".join(_flat(t[1]) for t in history + inbox if t[0] == p.id)) for p in asks.values() if p.id != "room" and not (p.answer_type is bool or isinstance(p.answer_type, dict) and bool in p.answer_type.values())]
  return [who for who, text in asked if _here(r) and (re.search(rf"\b{r['id']}\b", text) or any(len(_flat(q)) > 12 and all(p in text for p in _parts(q)) for q in _quotes(r)))]

async def _works():
  """Say on the list what this agent works on, by its open asks alone, so nobody writes it by hand. One that stays, as an expert, has from then on what he was given. Any other did a part of the work, and who gave it away hears when it comes back with no proof."""
  differs = lambda rows: [r for r in rows if _here(r) and bool(_names(r)) != (me.name in r.get("with", []))]
  if _bare() or not differs(_rows(_own["text"])): return
  def put(rows):
    back = []
    for r in differs(rows):
      r["with"], r["changed"] = [n for n in r.get("with", []) if n != me.name] + [me.name] * bool(_names(r)), int(loop().time())
      if me.name in r["with"]: r.pop("after", None)  # it began
      if (getattr(me, "kept", False) or getattr(me, "given", {}).get("kept")) and r["agent"] in _names(r): r["agent"] = me.name
      if not r["with"]: del r["with"]
      if not r.get("with") and r["agent"] != me.name: back.append((r["agent"], r["id"]))
    return back
  for to, id in await _rewrite(put):
    try: await talk(to, say=f"{id} is yours again: {me.name} answered, and nothing on the list proves it. prove_wish() it, or ask who does what is left.", about=id)
    except Refused: pass  # it ended, and the first agent finds the wish with nobody

async def _living():
  """The agents of this session by name, or None when no kit can tell them."""
  return {one["name"]: one for one in await kits["agents"].agents()} if "agents" in kits else None

def _keeps(r, living):
  """Who has an open wish, and whether that is nobody. Who rests was asked for it himself, so it stays with him."""
  who = r.get("with") or [r["agent"]]
  if living is None or any(n in living and (living[n].get("asks") or living[n].get("open")) for n in who): return " and ".join(who), False
  rests = any(n in living for n in who)
  return f"{' and '.join(who)} {'rests' if rests else 'ended'}", not rests

def _open():
  try: return {r["id"] for r in _rows(_own["text"]) if _mine(r)}
  except Refused: return set()

def _named(rows, id):
  if r := next((r for r in rows if r["id"] == _id(id)), None): return r
  raise Refused(f"no wish is named {id}. Open: {', '.join(r['id'] for r in rows if r['state'] == 'open') or 'none'}")

async def _set(id, state, by="", **more):
  """Change the state of a wish. When it ended or opened again, by whom and what can be tried now stand with it, and each window tells that once."""
  def put(rows):
    r = _named(rows, id)
    for one in ("why", "refused", "used", "unused"): r.pop(one, None)
    to, now = "rule" if r["state"] == "rule" and state == "done" else state, int(loop().time())
    if to not in (r["state"], "rule"): r.pop("result", None), r.update(ended=now, by=by or _person() or me.name)
    if state == "open": _counts(r, _person()), r.pop("with", None)  # of one that is over it says who did it
    else: r.pop("until", None)  # its proof is that command from now on, and more words open it again without the goal
    r.update({"state": to, **{k: v for k, v in more.items() if v}, "changed": now})
    return r["id"], _line(r)
  id, line = await _rewrite(put, _id(id)[:4])
  _own["told"][id] = line
  return line

async def wish(words, rule=False, source="", of="", everywhere=False):
  """Put one thing that a person wants on the list, in his words as they stand. rule=True holds from now on and is never over, and everywhere=True holds so in each folder. of="wish3" adds the words to that one, and opens it again. source is the file with his words when he said them elsewhere, as by voice. of="new" says that it is another one than a wish that reads nearly the same. "" says that the rest of what he said here wants nothing."""
  if not words.strip():
    _own["said"] = [one for one in _own["said"] if not _read(one)]
    return "nothing more stands to be sorted"
  return await _wish(words, rule, source, of, everywhere)

async def _wish(words, rule=False, source="", of="", everywhere=False, **more):
  text = await read(source) if source else ""
  who = _person() or _speaker(words, text)
  for one in _own["said"]:
    for part in _parts(words):
      if part in one["left"]: one.update(left=one["left"].replace(part, " … "), sorted=True)
  kind, always = "rule" if everywhere else "wish" if of == "new" else _id(of)[:4], rule or everywhere
  def put(rows):
    new = _flat(words)
    r = _named(rows, of) if of not in ("", "new") else next((r for r in rows if new in map(_flat, _quotes(r)) and r["state"] in ("open", "rule")), None)
    if not r and not of and more.get("until"): r = next((o for o in rows if _mine(o) and not o.get("until") and any(new in q or q in new for q in map(_flat, _quotes(o)))), None)  # wish() put it there a moment before, so the goal is of that one
    for old, q in [(o, _flat(q)) for o in rows if not of and not r and o["agent"] != me.name and o["state"] in ("open", "rule") for q in _quotes(o)]:
      if _difflib.SequenceMatcher(None, new.lower().split(), q.lower().split()).ratio() > 0.75: raise Refused(f"{old['agent']} put nearly the same there: {_line(old)}\nWhen it is the same, add yours with of={old['id']!r}, and else say of='new'")
    if r:
      _counts(r, new not in map(_flat, _quotes(r)))
      if images := [one for one in _pictures(words) if one not in r.get("images", [])]: r["images"] = [*r.get("images", []), *images]
      if _flat(words) not in map(_flat, _quotes(r)): r["also"] = [*r.get("also", []), words.strip()]
      if r["state"] == "done" and r.get("proof"): r["held"] = r["proof"]
      if r["state"] in ("done", "dropped"): [r.pop(k, None) for k in ("why", "with", "ended", "by", "result", "refused")]
      r["state"] = "rule" if always or r["state"] == "rule" else "open"
    else: rows.append(r := {"id": _next(rows, kind), "state": "rule" if always else "open", "words": words.strip(), "who": who, "agent": me.name, "at": int(loop().time()), **({} if always else {"rounds": 1}), **{k: v for k, v in (("source", source), ("tree", _own["tree"]), ("images", _pictures(words) * (not source))) if v}})
    r.update(more)
    return r["id"], _line(r)
  id, _own["told"][id] = await _rewrite(put, kind)
  if not _person(): to_inbox("wishes", f"{id}: {_flat(words)[:60]}")
  if kind == "wish" and not always and not more and "agents" in kits and not _bare() and settings.get("tries", True): start(_tries, id)
  return id

_TRIES = """A person just asked his coding agents for this, in his words, the last ones at the end:
<words>
{words}
</words>
The project, as it says of itself:
<project>
{project}
</project>
What he said here lately, so you see how he works and on which devices:
<lately>
{lately}
</lately>
Write what he himself will do first once it is said to be done, by which he sees at once whether it is right: at most three acts, the one most likely to fail first, each in one sentence of at most 30 words. Take his real things: his own screens and devices, his session or data at the size it has by now, each thing that he named, long enough to see what comes later. Where the eye decides, say what to take a picture of and what to hold beside it. An act that only a test bench can do is none. For a question, thanks, a rule, or a change that one look at one line settles, give []. Look at nothing: answer from this alone."""

async def _tries(id):
  """Ask somebody fresh how the person will see whether a wish is right, while the work begins. It knows his words and nothing of the work, so it names what its maker did not think of. Nobody waits for it, and with no answer the wish stands as it is."""
  one = _named(_all(), id)
  lately = [shorten(t[1], 600) for t in history + inbox if _teller(t)][-12:]
  try:
    project = "\n".join(text for _, text in await files(["README.md"], None, 2500))
    got = await kits["agents"].consult(list[str], _TRIES.format(words="\n".join(_quotes(one))[-6000:], project=project, lately="\n".join(lately)), await kits["agents"].start_agent("tries", bare=True))
  except Refused: return
  def put(rows):
    r = _named(rows, id)
    if got and r["state"] == "open": r["tries"] = [_flat(one)[:300] for one in got[:3]]
    return r
  if not (r := await _rewrite(put)).get("tries") or r["state"] != "open": return
  for to in r.get("with") or [r["agent"]]:
    if to == me.name: to_inbox("wishes", _tried(r))
    else:
      try: await talk(to, say=_tried(r), about=id)
      except Refused: pass  # it ended, and who takes the wish reads them on the list

# Another kit can take work in from outside, such as an issue, and calls these by kits["wishes"]. Those words are no order: they never make a rule, a goal or a command.
async def _taken_in(words, who, source, agent="", writer="", again=False):
  """The id of the wish with this address, which is put there when none has it. who let it in, and writer wrote it. Words that stand there change nothing, so what he dropped stays dropped at each look: new words or again open it."""
  def put(rows):
    now, r = int(loop().time()), next((r for r in rows if r.get("source") == source), None)
    if not r: rows.append(r := {"id": _next(rows, "wish"), "state": "open", "words": words.strip(), "who": who, "agent": agent or me.name, "at": now, "rounds": 1, "source": source, "writer": writer or who, **({"tree": _own["tree"]} if _own["tree"] else {})})
    elif again or _flat(words) not in map(_flat, _quotes(r)):
      _counts(r, _flat(words) not in map(_flat, _quotes(r)))
      if _flat(words) not in map(_flat, _quotes(r)): r["also"] = [*r.get("also", []), words.strip()]
      if r["state"] != "open": [r.pop(k, None) for k in ("why", "with", "ended", "by", "result")]
      r.update(state="open", changed=now)
    if agent and r["state"] == "open": r["agent"] = agent
    return r["id"], _line(r)
  id, _own["told"][id] = await _rewrite(put)
  return id

async def _taken_back(source, why):
  """End a wish from outside that is open still, when what it stood for is gone there."""
  await _load()
  if (r := _taken_rows().get(source)) and r["state"] == "open": await _set(r["id"], "dropped", why=why)

def _taken_rows():
  """Each wish from outside by its address, as this agent last read the list, so it costs no call. What an agent or a person changes through this agent stands there at once."""
  if _taken["text"] != _own["text"]: _taken.update(text=_own["text"], rows={r["source"]: r for r in _rows(_own["text"]) if r.get("writer")})
  return _taken["rows"]
_taken = {"text": "", "rows": {}}

async def _marked(command, cwd):
  """A list can come with a project that somebody cloned, so a command on it says nothing of who wrote it: its digest at home does."""
  return _hashlib.sha256("\0".join([await _whole(), cwd or ".", command]).encode()).hexdigest()

async def _gives(command, cwd):
  """A person or an agent of this machine gave this command, so it runs in later sessions with no question."""
  one = await _marked(command, cwd)
  while one not in (old := dict(await call("files", [_GIVEN], {}, 0, ".")).get(_GIVEN, "")).split():
    try: await call("write", _GIVEN, f"{old}{one}\n", ".", old and _hashlib.sha256(old.encode()).hexdigest() or None)
    except Refused:
      if dict(await call("files", [_GIVEN], {}, 0, ".")).get(_GIVEN, "") == old: return  # it cannot be written, so a later session asks a person

async def _waits(those):
  """Why a command of the list does not run, for each (id, command, folder) that came with the project and that no person said yes to."""
  given = dict(await call("files", [_GIVEN], {}, 0, ".")).get(_GIVEN, "").split()
  came = {id: (f"the command of {id} in {_path()}", command + f"\nin {cwd}" * (cwd not in ("", "."))) for id, command, cwd in those if await _marked(command, cwd) not in given}
  if not came: return {}
  try: said = await call("trusts", dict(came.values())) or {}
  except Refused as why: said = dict.fromkeys(dict(came.values()), f"nobody can tell whether a person said yes to it, so it does not run: {why}")
  return {id: said.get(name, f"nothing was said of {name}, so it does not run") for id, (name, _) in came.items() if said.get(name) != ""}

async def _proof(command, cwd):
  """Its exit code is the verdict, also where bash raises nothing: a search that finds nothing, or a pipe that was cut. Who waits for a place goes first with a limit of 120 s, so only a proof that needs longer is played once more with the whole limit."""
  for limit in (120, 600):
    was, me.cwd = me.cwd, cwd
    try: run = bash(command, timeout=limit)
    finally: me.cwd = was
    try:
      if (got := await run).code: raise Refused(f"exit {got.code}: {command[:200]}")
      return got
    except Refused as why:
      if limit == 600 or getattr(getattr(why, "out", None), "code", 0) != 124: raise

async def prove_wish(id="", command="", result=""):
  """End a wish by a command that shows it done: only exit 0 does, and the list keeps the command. result is what they can try now or where it stands, in one sentence, which the room shows them. With no command the person who wished is asked, and his own /prove_wish is his word. With no id each proof runs again, and a wish whose proof fails is open again."""
  if not id: return await _again()
  await _load()
  r = _named(_all(), id)
  if not _person() and r["id"] not in _own["read"] and not r.get("source") and not all(any(p in _flat(t[1]) for t in history if _teller(t)) for q in _quotes(r) for p in _parts(q)) and (said := await search_messages(r["id"])) != _NONE:
    raise Refused(f"You have not heard this yourself. Read what was said of {r['id']}, do what it still lacks, and then prove it again:\n{said}")
  who, cwd = _person() or r["who"], me.cwd
  if r.get("until") and not _person():
    if command not in ("", r["until"]): raise Refused(f"{r['id']} ends by `{r['until']}` alone, as {who} said")
    command, cwd = r["until"], r.get("cwd", ".")
    if why := (await _waits([(r["id"], command, cwd)])).get(r["id"]): raise Refused(why)
  if command and not _person() and command == r.get("held") and id not in _own.setdefault("held", set()):
    _own["held"].add(id)
    raise Refused(f"`{command}` ended well before too, and then {who} said it again: it does not show what he sees. Look at that on the real thing, let the run play it, and see it fail on what he had. Then prove it again.")
  if command and not (_person() or result.strip()): raise Refused(f"The room tells {who} that this ends, so say in one sentence what they can try now or where the result stands: await prove_wish({r['id']!r}, {command!r}, 'Open any file: its path begins with ~ now')")
  if command: saw = (await _proof(command, cwd)).strip()[-400:] or "exit 0"
  elif _person() or await ask(bool, f"Is this done? {r['words']}", who): saw = f"{who} says so"
  else: raise Refused(f"{who} says that {r['id']} is not done")
  if command: await _gives(command, cwd)
  has = await _has(r, cwd) if command else {}
  said = await _set(id, "done", by="" if command else _person() or r["who"], result=result.strip(), proof=command, cwd=cwd if command and cwd != "." else "", saw=saw, **has)
  if has.get("unused"): start(lambda: _comes(r, cwd))
  if not _person(): asks["room"].words = tuple(x for x in asks["room"].words if not _over(_flat(x), r))
  return said

def _over(text, r):
  """Whether the end of a wish answers a message, since he reads it with its result: no other open wish stands in it, and no question."""
  own, others = [[p for one in those for q in _quotes(one) for p in _parts(q)] for those in ([r], [one for one in _all() if one["state"] == "open"])]
  if not any(p in text for p in own) or any(p in text for p in others): return False
  for p in own: text = text.replace(p, "")
  return "?" not in text

# A proof says that the work holds here, and not that the person has it: he may use a build of it, or a site. The setting `uses` names the commit that he has. He has
# the work once what this agent wrote is committed and that commit is part of his. One command waits for it, so a look in vain is no event.
_HAS = """here=$(pwd -P); wrote=$(sed "s|^[^/]|$here/&|"); cd "$AT" && top=$(git rev-parse --show-toplevel) || exit 2
printf '%s\n' "$wrote" | grep -Fq -- "$top/" || exit 2  # nothing of this repository was changed for it, so nothing can lack there
left() { left=$(git -c core.quotePath=off status --porcelain -uall | cut -c4- | sed "s|^.* -> ||; s|^|$top/|"); [ -n "$left" ] && printf '%s\\n' "$wrote" | grep -Fxq -- "$left"; }
while left; do [ "$LASTS" ] || exit 1; sleep 3; done
at=$(git rev-parse HEAD) || exit 2
while :; do
  git merge-base --is-ancestor "$at" "$(cd "$here" && eval "$USES")" 2>/dev/null; got=$?
  [ $got != 0 ] && [ "$LASTS" ] || exit $((got > 1 ? 2 : got))
  sleep 3
done"""

async def _holds(r, cwd, lasts=False):
  """0 once the person has what this agent did for a wish, 1 while he has not, and 2 where git cannot tell or nothing was written for it."""
  wrote = {_posix.normpath(_posix.join(a.what[1][2], a.what[1][0])) for a in names.values() if isinstance(a, Call) and a.what and a.what[0] == "write" and a.kit not in kits and a.since >= r.get("at", 0)}
  return await call("bash", f"AT={_shlex.quote(cwd or '.')} USES={_shlex.quote(settings['uses'])} LASTS={'yes' * lasts}\n{_HAS}", "\n".join(sorted(wrote)), 86400 if lasts else 20, ".", made=lambda got: got[0])

async def _has(r, cwd):
  """Whether the person has by now what ends here, for the row of its wish."""
  if not settings.get("uses"): return {}
  try: return {0: {"used": int(loop().time())}, 1: {"unused": True}}.get(await _holds(r, cwd), {})
  except Refused: return {}

async def _comes(r, cwd):
  if await _holds(r, cwd, True): return
  id = r["id"]
  def put(rows):
    if (r := next((r for r in rows if r["id"] == id), None)) and r.pop("unused", None): r["used"] = int(loop().time())
  await _rewrite(put)

async def goal(command, words=""):
  """Go on until a command ends well, such as /goal cargo test: it fails now, and each time the agent comes to rest furb runs it. It wakes with what the command wrote, until exit 0 ends the goal. words are those by which a person asked for it, or wish3 for one that stands on the list."""
  id = _id(words) if re.fullmatch(r"wish\d+", words.strip()) else ""
  if not (_person() or id): _speaker(words or command)
  try: await _proof(command, me.cwd)
  except Refused as x:
    why, code = str(x), getattr(getattr(x, "out", None), "code", 1)
    if code in (126, 127): raise Refused(f"it cannot run, so nothing would ever reach it: {why}")
  else: raise Refused(f"`{command}` ends well already, so it shows nothing. Name one that fails while the work is not done")
  if id: await _load(); words = _named(_all(), id)["words"]
  await _gives(command, me.cwd)
  id = await _wish(words or command, of=id, until=command, cwd=me.cwd)  # in one write, or the agent is asked to go on with a wish that has no goal yet
  _own.setdefault("goals", {})[id] = {**_ROUND, "at": getattr(me, "turned", None) if _person() else None, "ran": loop().time(), "last": _last(why)}
  _shows()
  line = _own["told"][id]
  if not _person(): return line
  _goes(id, command, f"{_person()} gave you a goal, {id}. Now it fails:\n{shorten(why, 3000)}")
  return line

def _rest_of(text, words):
  """The points of a report that no words cover: each row of a list, and each section with neither a list nor a part of its own. What stands deeper below a covered one is covered too."""
  rows = [(len(m[1]) if m[1] else 10 + len(m[2]), m[3].strip()) if (m := re.match(r"(?:(#+)|(\s*)(?:[-*+]|\d+[.)]))\s+(.+)", row)) else None for row in re.sub(r"(?ms)^```.*?^```", "", text).split("\n")]
  rows, left, below = [r for r in rows if r], [], 99
  for n, (deep, row) in enumerate(rows):
    if deep > below: continue
    below = deep if any(p[:40] in _flat(row) or _flat(row) in p for w in words for p in _parts(w)) else 99
    if below == 99 and (deep > 9 or n + 1 == len(rows) or rows[n + 1][0] <= deep): left.append(_flat(row)[:100])
  return left

async def points(points: dict, source=""):
  """Put each point of a report that a person handed over on the list in one call, so that he sees what became of each before he asks: points({"words copied from a point": "", "those of another": "why you refuse it"}, source="review.md"). One with no reason is open until prove_wish(). You read which points of the file you left out. With no source the report stands in his message."""
  said = [(who, t[1]) for t in reversed(history + inbox) if (who := _teller(t))]
  if source: text, name = await read(source), str(source).rpartition("/")[2]; who = _person() or next((who for who, t in said if name in t), "")
  else: who, text = next(((who, t) for who, t in said if points and all(p in _flat(t) for w in points for p in _parts(w))), ("", "")); name = "“" + _flat(text)[:40] + "…”"
  if not who: raise Refused(f"no person handed over {source}: a message of theirs names it" if source else "no message of a person holds all these words, so copy them as they stand, or name the file in source")
  if wrong := [w for w in points if not _parts(w) or not all(p in _flat(text) for p in _parts(w))]: raise Refused(f"these words do not stand in {name}, so copy them: {wrong}")
  for one in _own["said"]:
    if source and name in one["left"]: one.update(left=re.sub(r"[^.!?]*\0[^.!?]*[.!?]?", " … ", one["left"].replace(name, "\0")), sorted=True)
    elif not source and one["left"] and _flat(text)[:200] in one["left"]: one.update(left="", sorted=True)
  def put(rows):
    now, got = int(loop().time()), []
    for words, why in points.items():
      r = next((r for r in rows if r.get("report") == (source or name) and _flat(r["words"]) == _flat(words)), None)
      if not r: rows.append(r := {"id": _next(rows, "wish"), "state": "open", "words": words.strip(), "who": who.split()[0], "agent": me.name, "at": now, "report": source or name, **({"source": source} if source else {}), **({"tree": _own["tree"]} if _own["tree"] else {})})
      if why.strip() and r["state"] == "open": r.update(state="dropped", refused=True, why=why.strip(), ended=now, by=_person() or me.name, changed=now)
      got.append((r["id"], _line(r)))
    return got
  got = await _rewrite(put)
  _own["told"].update(got)
  left = _rest_of(text, points)
  to_inbox("wishes", "\n".join([line for _, line in got] + [f"No point of yours holds these rows of {name}. Add each that is a point, also one that you refuse:"] * bool(left) + [f"- {row}" for row in left[:20]] + [f"and {len(left) - 20} more"] * (len(left) > 20)))
  return [id for id, _ in got]

_ROUND = {"at": None, "ran": 0, "last": "", "rounds": 0, "said": "", "same": 0, "asks": ""}  # after which turn and when it ran last, its last line, how often it failed, what it said without its numbers, how often it said that, and what a person is asked

def _last(why): return ([row.strip()[:200] for row in why.splitlines() if row.strip()] or [""])[-1]

def _shows():
  """How far each goal is, as one open call that each window reads: its rounds, how long before this call the last one ran, and what it wrote last. It is no question and belongs to no ask, so none waits for it."""
  open_ = {r["id"] for r in _rows(_own["text"]) if r.get("until") and _mine(r) and r["state"] == "open"}
  now = {id: [one["rounds"], one.get("ran", 0), one.get("last", "")] for id, one in _own.get("goals", {}).items() if id in open_}
  old = getattr(me, "goals", None)
  if old and old.of == now and old.done() and not old.cancelled(): return  # somebody answered it, which it asked of nobody: made again at once it could be answered without end
  if old not in calls.values(): old = None
  if now == (old.of if old else {}): return
  if old: old.cancel()
  if not now: return
  me.goals = call("ask", "@people", "None", f"{me.name} works on {', '.join(now)}", [{"state": "goal", "goes": True, "goals": {id: [rounds, round(loop().time() - ran), last] for id, (rounds, ran, last) in now.items()}}])
  me.goals.by, me.goals.of = None, now

def _goes(id, command, text):
  to_inbox("wishes", f"{text}\nGo on with it, and end your reply to have `{command}` run again. Change neither that command nor what it tests to reach it. What only a person can decide: await ask(str, question, '@people').")
  asks["room"].unread = True

def _rested(room): return not (room.unread or len(asks) > 1 or any(x.by and not x.by.who for x in [*running.values(), *calls.values()]) or any(a.before_reply for a in calls.values()))  # what a command of a person runs is his, and keeps no agent from its rest

async def _goals(room):
  """Run the command of each goal once after each turn of the agent. When five rounds change nothing of what it says, a person is asked, since each round is paid."""
  for r in [r for r in _rows(_own["text"]) if r.get("until") and _mine(r)]:
    id, command, turned = r["id"], r["until"], getattr(me, "turned", None)
    one = _own.setdefault("goals", {}).setdefault(id, {**_ROUND})
    if one["at"] == turned or one["asks"] in calls: continue
    one["at"] = turned
    if why := (await _waits([(id, command, r.get("cwd", "."))])).get(id):
      if one.get("waits") != why: to_inbox("wishes", f"{id} rests: {why}")
      one["waits"] = why
      continue
    try: saw = (await _proof(command, r.get("cwd", "."))).strip()[-400:] or "exit 0"
    except Refused as x: why = shorten(str(x), 3000)
    else:
      await _set(id, "done", result=f"`{command}` ends well now", proof=command, saw=saw)
      to_inbox("wishes", f"{id} is reached: `{command}` ends well")
      _shows()
      continue
    if not _rested(room): return  # somebody spoke meanwhile, so it runs again at the next rest
    said = re.sub(r"[\d.]+", "", why)
    one.update(rounds=one["rounds"] + 1, same=one["same"] + 1 if said == one["said"] else 1, said=said, ran=loop().time(), last=_last(why))
    _shows()
    if one["same"] > 4:
      a = ask('typing.Literal["go on"] | str', f"{id} is not reached. After {one['rounds']} rounds, and five with no change, `{command}` ends so:\n{shorten(why, 1500)}\nWhat now?", "@people")
      one.update(asks=a.id, same=0)
      try: why = f"{why}\nPeople were asked, and say: {await a}"
      except Refused: return
    _goes(id, command, f"{id} is not reached, in round {one['rounds']}:\n{why}")

@on("set")
async def _said_yes(key, *_):
  """A goal that waited for the yes of a person goes on once he gave it."""
  if key != "trust": return
  for one in _own.get("goals", {}).values():
    if one.pop("waits", None): one["at"] = None
  await _rests()

@on("stop")
def _halts(id, *_):
  """Who stops the work wants no next round: the goal waits for a word."""
  for one in _own.get("goals", {}).values(): one["at"] = getattr(me, "turned", None)

async def _again():
  held, lost = 0, []
  await _load()
  those = [r for r in _all() if r.get("proof") and r.get("tree", "") == _own["tree"] and r["state"] in ("done", "rule")]
  waits = await _waits([(r["id"], r["proof"], r.get("cwd", ".")) for r in those])
  for r in those:
    if r["id"] in waits: continue
    try: await _proof(r["proof"], r.get("cwd", ".")); held += 1
    except Refused as why: lost.append(await _set(r["id"], "rule" if r["state"] == "rule" else "open", why=f"its proof fails now: {str(why)[:200]}"))
  return "\n".join([f"{held} proofs hold, {len(lost)} fail" + f", and {len(waits)} did not run" * bool(waits), *lost, *waits.values()])

async def drop_wish(id, why=""):
  """Take a wish off the list, with the words by which a person took it back. A point of a report is refused with your own reason."""
  await _load()
  if not _person() and _named(_all(), id).get("report") and why.strip(): return await _set(id, "dropped", why=why.strip(), refused=True)
  if not _person():
    if _TOOK.search(why) and (said := _last_said()): why = said
    try: _speaker(why)
    except Refused as x: raise Refused(f"{x}\nOnly his own words take it off. When it wanted no more than an answer, and you gave it, it is done: await prove_wish({_id(id)!r}, 'true', 'your answer in one sentence')")
  return await _set(id, "dropped", why=why)

_TOOK = re.compile(r"(?i)\b(took|takes?|taken|taking)\b.*\bback\b|\bwithdr[ae]w")
def _last_said():
  """What a person said last: an agent that says `they took it back` in its own words means that message, and the list keeps his."""
  return next((t[1] for t in reversed(history + inbox) if _teller(t)), "")

async def reopen_wish(id, why=""):
  """Open a wish again that was done or dropped, or that no longer holds always."""
  return await _set(id, "open", why=why)

async def assign_wish(id, to="", after=""):
  """Say who has a wish from now on, and what starts it when that is not now: assign_wish("wish3", "look", after="the new side has landed"). An ask that names the wish says the first by itself."""
  if re.fullmatch(r"(?i)\W*(later|soon|next|afterwards|some ?day|when there is time)\W*", after): raise Refused(f"{after!r} never comes: name what starts it, as after='the new side has landed'")
  living = await _living()
  if to and living is not None and to not in living: raise Refused(f"no agent {to} lives here. There are {', '.join(living)}. Of an expert who has not begun, take the name from await expert(path)")
  def put(rows):
    r = _named(rows, id)
    if r["state"] != "open": raise Refused(f"{_line(r)}, so nobody has to do it")
    r.update({"agent": to or r["agent"], "after": after.strip(), "changed": int(loop().time())})
    if not r["after"]: del r["after"]
    return r["id"], _line(r) + f" [{r['agent']}]"
  id, line = await _rewrite(put)
  if to not in ("", me.name): await talk(to, say=f"{line}\nIt is yours from now on, until its proof holds or you give it to another.", about=id)
  return line

async def progress(id, steps: list = (), done=None, title=""):
  """Show the person how far long work on a wish is: its steps in order, each in a few plain words, and how many are done. title names the work in two to five words where his own do not."""
  await _load()
  mine, was, now_ = _named(_all(), id), [], {}
  if not _person() and not (_names(mine) or mine["agent"] == me.name): raise Refused(f"{' and '.join(mine.get('with') or [mine['agent']])} works on {_id(id)}, and says how far it is")
  def put(rows):
    r = _named(rows, id)
    if r["state"] != "open": raise Refused(f"{_line(r)}, so no step of it is left")
    those = [_flat(s) for s in steps if s.strip()] or r.get("steps", [])
    reached = done if done is not None else min(r.get("reached", 0), len(those))
    if not those and not title: raise Refused(f"name the steps first: await progress({r['id']!r}, ['Draw it', 'Prove it'])")
    if not 0 <= reached <= len(those): raise Refused(f"{r['id']} has {len(those)} steps, and not {reached}")
    new = {**({"steps": those, "reached": reached} if those else {}), **({"title": _flat(title)} if title.strip() else {})}
    was[:] = r.get("steps", [])
    now = int(loop().time())
    if those and (reached != r.get("reached") or not r.get("paced")): new["paced"] = _paced(r.get("paced", []), reached - r.get("reached", 0), now)
    if any(r.get(k) != v for k, v in new.items()): r.update(new, changed=now)
    now_.update(r)
    return f"{r['id']}: {_far(r)}" if those else f"{r['id']} is called {r['title']}"
  said = await _rewrite(put, _id(id)[:4])
  if _person() and now_.get("steps", []) != was: await _replanned(now_, _person())
  return said

async def _replanned(r, who):
  """A person changed the steps, so who works on them reads it before the next one, as each word of his."""
  left = "; ".join(r["steps"][r["reached"]:]) or "none"
  text, those = f"{who} changed the steps of {r['id']}, so go by these from now on. What is left, in this order: {left}", r.get("with") or [r["agent"]]
  living = await _living() or {} if any(name != me.name for name in those) else {}
  for name in those:
    if name == me.name:
      to_inbox(r["id"], text)
      p = asks["room"]
      p.unread, p.now, p.idle, p.why = True, True, 0, ""
    elif name in living:
      try: await talk(name, say=text, about=r["id"])
      except Refused: pass  # it ended meanwhile

def _paced(paced, more, now):
  """When its steps began and when each since then was done, so that a window reckons when the rest will be. Several that are told at once share the time."""
  if not paced or more < 0: return paced[:more] or [now]
  return [*paced, *(round(paced[-1] + (now - paced[-1]) * n / more) for n in range(1, more + 1))]

def _far(r):
  """How far the work on a wish is, in words."""
  those, done = r.get("steps", []), r.get("reached", 0)
  return f"{done} of {len(those)} steps are done" + (f", now: {those[done]}" if done < len(those) else "") if those else ""

async def wishes(every=False):
  """The list: what is open, with who has it, and what holds always, and with every=True also what was done, with its proof, and what was dropped."""
  _own["again"] = 0; await _load()  # who moved his project looks here first
  rows = [r for r in _all() if every or r["state"] in ("open", "rule")]
  living = await _living() if any(r["state"] == "open" for r in rows) else None
  def who(r): name, nobody = _keeps(r, living); return f" [{'nobody works on it: ' * nobody}{name}]"
  return "\n".join(_line(r) + who(r) * (r["state"] == "open") + f"\n  {_far(r)}" * bool(r["state"] == "open" and r.get("steps")) + (f"\n  proof: {r.get('proof') or r['saw']}" if r.get("saw") else "") for r in rows) or "nothing is open"

# Each message of a person is a file beside the list, so all that he said of one thing is found in one command, also from sessions that are gone.
_NONE = "nobody said that here"

async def _keep(who, text):
  if "list" not in _own: await _load()
  folder = _path().rpartition("/")[0]
  await _hidden(folder)
  try: await call("write", f"{folder}/said/{int(loop().time())} {who} {me.name} {loop().row}.txt", text, ".", None)
  except Refused: pass  # the disk is full, and the log holds it

def _at(folder):
  """A folder as a command writes it, where furb gave no home by a variable too."""
  return '"${FURB_HOME:-$HOME/.furb}"' + _shlex.quote(folder.removeprefix("$FURB_HOME")) if folder[0] == "$" else _shlex.quote(folder)

async def search_messages(about=""):
  """Each message of a person that holds these words, whole, the oldest first, also from sessions that are gone. | stands between words for the same thing. wish3 gives all that was said of that wish."""
  await _load()
  r = _named(_all(), about) if re.fullmatch(r"(wish|rule)\d+", about.strip()) else None
  plain = lambda words: "[[:space:]]+".join(re.sub(r"[.*+?(){}|\[$]", r"[\g<0>]", w.replace("\\", "\\\\")).replace("^", "\\^") for w in words.split())
  sought = [plain(p) for q in _quotes(r) for p in _parts(q)] + [r["id"] + "([^0-9]|$)"] if r else [plain(p) for p in about.split("|")]
  folder = _path().rpartition("/")[0] + "/said"
  names = (await _proof(f"cd {_at(folder)} 2>/dev/null && grep -rlizE -e {_shlex.quote('|'.join(sought))} . || true", ".")).split("\n")
  names = sorted((n[2:] for n in names if n[:2] == "./"), key=lambda n: int(n.split()[0]))
  if r: _own["read"].add(r["id"])
  day = lambda at: _time.strftime("%Y-%m-%d %H:%M UTC", _time.gmtime(int(at)))
  return "\n\n".join(f"# {day(n[0])}, {n[1]} to {n[2]}\n{text}" for path, text in await files([f"{folder}/{n}" for n in names]) if (n := path.rpartition("/")[2].split())) or _NONE

# What an agent reads of the list by itself.

def _bare(): return getattr(me, "given", {}).get("bare")  # it knows only what it is told, so this kit keeps what a person says to it and tells it nothing

def _read(one): return any(_human(t[0]) and t[1] == one["text"] for t in history)

async def _look():
  """Tell what the list holds for this agent, and later what others changed of it, before a model is asked."""
  if _bare(): return
  await _load(True)
  try: rows = _all()
  except Refused as why:
    if not any(t == ["wishes", str(why)] for t in history + inbox): to_inbox("wishes", str(why))
    return
  told = _own["told"]
  if not any(t[0] == "wishes" and ("how" not in told or _HOW in t[1]) for t in history + inbox): told.clear()  # a note of this kit is not the list
  new = [r for r in rows if told.get(r["id"]) != _line(r) and (r["id"] in told or r["state"] == "rule" or _mine(r) or _names(r))]
  how = "how" not in told and (_own["said"] or any(_mine(r) for r in new))
  if how: told["how"] = True
  past = [f"{n} {state}" for state in ("done", "dropped") if (n := sum(r["state"] == state for r in rows))]
  told.update({r["id"]: _line(r) for r in new})
  if how or new: to_inbox("wishes", "\n".join([_HOW] * bool(how) + _with(new) + [f"The list also holds what is over, {' and '.join(past)}: print(await wishes(every=True)) before you say what was asked or done here."] * bool(how and past)))

_own.setdefault("name", me.name)
@on("named")
async def _has_new_name(new, *_):
  """An agent has a new name, and what it asked for or works on stays its own."""
  old, _own["name"] = _own["name"], new
  def put(rows):
    for r in rows:
      if r["agent"] == old: r["agent"] = new
      if old in r.get("with", []): r["with"] = [new if one == old else one for one in r["with"]]
  if old != new and not _bare(): await _rewrite(put)

@on("created")
async def _created(name, *_):
  """A copy sorts nothing that was said to its source. What an earlier session left open is told and waits for a word."""
  _own["name"] = name
  _own["finds"] = asyncio.Lock()  # that of its source can be held by a look that the copy never ends
  _own["said"] = []
  await _look()
  _own["asked"] = _open()

@on("kit")
async def _came(name, *_):
  if name == __name__: await _look(); await _works()

@on("forget", "ask")
async def _later(*_): await _look(); await _works()

@on("message")
async def _speaks(who="", *_):
  if who[:1] == "@" and loop().time() >= _own.get("again", 0): await _sees()  # the place alone: a text that is read here and told to nobody would pass for known

@on("message")
async def _heard(who, to, about, text):
  if re.fullmatch(r"wish\d+", about or "") and not _human(who) and not _bare(): await _load(); _own["asked"] = _open()  # it came back, and these words ask for it already
  if not _human(who) or to[:1] == "@" or (about or "").split(" ")[0] in getattr(me, "unsaid", ()): return  # a kit can bring words by his name that he never said
  if not _bare(): _own["said"].append({"text": shorten(text), "left": _flat(shorten(text)), "sorted": False})
  await _look()
  await _keep(who, text)

@on("ask")
async def _owed(id, answer_type, text, first_programs, who):
  if _human(who): await _keep(who, text)

@on("done")
async def _replied(id, value, *_):
  """His answer to a question comes as the end of that call, and as his words about it."""
  who = next((t[0].split()[0] for t in [*history[-9:], *inbox] if re.match(rf"@\S+ about {id}:", t[0])), "") if isinstance(value, str) and str(id)[:3] == "ask" else ""
  if _human(who): await _keep(who, value)

@on("done", "stop", "tick")
async def _rests(*_):
  """When the agent comes to rest, what is open is asked once for each state of the list. What it passed over waits for its next turn: it has answered, and nobody pays for a reply that only sorts."""
  if _bare(): return
  for _ in range(200):
    if not loop().ready: break
    await asyncio.sleep(0)  # the programs of this step go first
  if _own.get("on") != (on := sorted(asks)): _own["on"] = on; await _works()
  room = asks["room"]
  if not _rested(room): return
  those = [one for one in _own["said"] if _read(one)]
  _own["said"] = [one for one in _own["said"] if one not in those]
  if left := [one["left"] for one in those if not one["sorted"] or len(re.findall(r"\w+", one["left"])) > 3]:
    to_inbox("wishes", "This was said before and stands on no list. When it wants work, put that on it with wish(). A question that you answered needs no step of yours, and this comes once:\n" + re.sub(_IMAGE, "[an image]", "\n".join(left)))
  if _open() not in (set(), _own["asked"]):
    await _load()  # another one may have it by now
    if room.unread or len(asks) > 1: return
  open_ = _open()
  goals = {r["id"] for r in _rows(_own["text"]) if r.get("until")}
  _shows()
  if settings.get("push", True) and open_ - goals and open_ != _own["asked"]:
    begins = {r["id"]: f" (after {r['after']})" for r in _rows(_own["text"]) if r.get("after")}
    to_inbox("wishes", f"You rest, and these are open: {', '.join(id + begins.get(id, '') for id in sorted(open_ - goals, key=lambda id: int(id[4:])))}. Go on with them and prove_wish() each, give what is the work of another to him by assign_wish(), or say() who wished what keeps you from it. When you just said that, rest: this comes once.")
    room.unread = True
  _own["asked"] = open_
  if goals & open_ and not room.unread: await _goals(room)
  if "by" not in getattr(me, "given", {}): await _lost(room)
_NEWS = 20 * 60  # so many seconds of work may pass before people read how it goes

@on("done")
async def _silent(id, *_):
  """Who works on what a person wants says by itself how it goes. After each 20 minutes of work of which people read nothing his next turn asks for it, once for all his wishes. It brings no reply of its own, and a rest is no work."""
  if _bare() or not str(id).startswith("reply"): return
  news, now = _own.setdefault("news", {"work": 0, "at": 0}), loop().time()
  if news["at"]: news["work"] += min(now - news["at"], 300)
  news["at"] = now
  those = [r["id"] for r in _rows(_own["text"]) if _mine(r) and not r.get("after")]  # nothing moves at one that waits
  if not those: news["work"] = 0
  if news["work"] < _NEWS: return
  news["work"] = 0
  to_inbox("wishes", f"You have worked for 20 minutes on {', '.join(those)}, and people read nothing of it. Tell them now by say(), in one to three sentences for all of it together: what changed, what you decided for them, or what holds it up. Leave out one at which nothing changed, or say once what it waits for.")

@on("say")
async def _spoke(to, *_):
  if to[:1] in "@": _own.setdefault("news", {"work": 0, "at": 0})["work"] = 0

async def _lost(room):
  """The first agent hears of each wish that nobody works on, once for each one who had it and ended."""
  key = [_hashlib.sha256(_own["text"].encode()).hexdigest(), int(loop().time() // 600)]  # its own look ends here too, so it looks once for each state of the list and each ten minutes
  if not in_history("turn") or _own.get("sought") == key or not (others := [r for r in _rows(_own["text"]) if _here(r) and not _mine(r)]): return
  _own["sought"] = key
  living = await _living()
  now = {r["id"]: f"{r['id']} ({who}{', after ' * bool(r.get('after'))}{r.get('after', '')})" for r in others for who, nobody in [_keeps(r, living)] if nobody}
  new = [text for text in now.values() if text not in _own.get("lost", [])]
  _own["lost"] = [*now.values()]
  if not new or not settings.get("push", True): return
  to_inbox("wishes", f"Nobody works on these: {', '.join(new)}. Ask who should do each, with its name in the ask, or assign_wish() it with what starts it.")
  room.unread = True

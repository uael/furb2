"""compact: when your past grows too long, you choose what stays of it."""

def compact(keep=""):
  """Compact your context: you choose what stays, and the rest goes. keep says in words what must. It also starts by itself near your limit, or before the cache ends at rest."""
  return _once(keep)

def filled():
  """How full your context is, and what fills it."""
  return _filled()

def remember(name, about="", on=True):
  """Name a def or a value of yours that you will use again: after each compaction you read its signature and use. The rest stays bound, but untold. on=False ends it. make_kit() shares a def."""
  _remember(name, about, on)

# What follows is in no text that you read at your start. await read("furb://kits/compact/agent.py", span()) shows it.
from fnmatch import fnmatchcase as _fnmatch
COMMANDS = {"compact": "Compact the context. The agent chooses what stays of its past, and the rest goes", "filled": "", "remember": ""}
WORDS = {"compact": {"keep": ""}}
SHARE = 0.6  # of what the model can read, since the choice itself needs room
PROSE, DENSE = 3.1, 2.2  # characters in a token of a text that stays or that a person wrote, and of all else, as measured: AGENTS.md beside this says how
IMAGE = 1200  # tokens of an image, which a turn holds as a line or a link
_IMAGES = re.compile(r"(?:^\[image |/furb/images/)[0-9a-f]{64}\.", re.M)
_LINK = re.compile(r"!\[([^\n]{0,300}?)\]\([^)\n]*/furb/images/[0-9a-f]{64}\.[^)\n]*\)")
SURE = 0.9  # of the bound of a start that is filled, since a size is known within 10 % only before the model counts it
NAMES = 6000  # characters of the names that are remembered with their use. Of the older ones the name alone
_KEYS = re.compile(r"\b(?:sk|pk|rk|hf|npm|glpat|gh[pousr]|github_pat|xox[abprs])[-_](?=[\w-]*\d)[\w-]{12,}|\b(?:AKIA|AIza|eyJ)[\w.-]{12,}|-----BEGIN ([A-Z ]*PRIVATE KEY)-----.*?(?:-----END \1-----|\Z)", re.S)  # a key by its form, as widgets/recall.py of the window knows it
_ASKED = re.compile(r"\n\[(\S+) asks: answer with ")
_OVER = "\n[This is over: nobody waits for an answer]"
def _own_question(part):
  """What this agent asked itself and answered, as the question of a compaction or of what a past taught. With no answer behind it the next reply would answer it again, for whoever waits then."""
  return part[0] not in asks and part[0][:3] == "ask" and _ASKED.findall(part[1])[-1:] == [me.name]

def _hides(text): return _KEYS.sub("[a key: read it again where it came from]", text)
SAID, SHOWN = 8000, 6  # tokens of the words of people that stay, the newest first, and how many of their images. All of it stands in the log

def _remember(name, about="", on=True):
  name = getattr(name, "__name__", name)
  if not on: return stays.pop(name, None)
  if name not in names: raise Refused(f"you bound no name {name}")
  stays[name] = about or (inspect.getdoc(names[name]) or "").partition("\n")[0] * isinstance(names[name], (types.FunctionType, type))

def _once(keep=""):
  """One compaction at a time: who asks for one that runs already awaits that. What somebody says must stay is in its question, or behind its answer when he said it later."""
  if keep: me.must = [*getattr(me, "must", ()), keep]
  if not (one := getattr(me, "compact", None)) or one.done(): one = me.compact = loop().create_task(_shrink())
  return one

async def _shrink():
  """First what others ask of a past that is still whole, such as what it taught, then one question for all that stays and goes."""
  me.floor = me.used * 1.15
  more = await _before()
  must = [*getattr(me, "must", ())]
  got = await ask({"keep": list[str], "know": str} | {name: kind for name, kind, *_ in more}, _question(more, must))
  late, me.must = getattr(me, "must", [])[len(must):], []
  for name, _, _, then in more: then(got[name])
  for name in got["keep"]:
    if name in names and not in_history(name) and name not in stays: _remember(name)
  _cut(*_fitting(got["keep"], got["know"] + "".join(f"\nSaid after that choice, so look whether it stayed: {one}" for one in late)))

async def _before():
  """What another kit brings: work to wait for while the past is whole, or a part of the question as (its name, its type, its text, what takes the answer)."""
  more = []
  for f in [*hooks["compact"]]:
    work = None
    try:
      if inspect.isawaitable(got := f()): await asyncio.wait([work := asyncio.ensure_future(got)])
      elif got: more.append(got)
    except asyncio.CancelledError:
      if work: work.cancel()
      raise
    except Exception as e: to_inbox("compact", f"{f.__module__} asked nothing: {e!r}")
  return more

def _tokens(parts): return sum(len(text) / (PROSE if name[:1] == "@" or name in stays else DENSE) + IMAGE * len(_IMAGES.findall(text)) for name, text in parts)
def _part(name): return name.removeprefix("from ")
def _size(name):
  """About how many tokens the parts of this name have, with what the program of this name printed."""
  return _tokens(t for t in history if _part(t[0]) == name)

def _words(t): return len(t[1]) / PROSE

def _fade():
  """Of the images that people showed the newest stay, and of an older one its name: each is read again at every reply, as long as a page of words. How many went."""
  shown_, gone = [], 0
  for n in range(len(history) - 1, -1, -1):
    if history[n][0][0] != "@": continue
    kept = _LINK.sub(lambda m: m[0] if shown_.append(m) or len(shown_) <= SHOWN else f"[{m[1]}: an older image]", history[n][1])
    if kept != history[n][1]: gone += len(_LINK.findall(history[n][1])) - len(_LINK.findall(kept)); history[n] = [history[n][0], kept]
  return gone

def _said():
  """What people said, the newest first, as far as it stays."""
  stay, left = [], SAID
  for t in reversed(history):
    if t[0][0] == "@" and (left := left - _words(t)) > 0: stay.append(t)
  return stay

def _clip():
  """Of the newest message that passes what stays of people both ends stay, since it may be all that a person asked for."""
  left = SAID
  for n in range(len(history) - 1, -1, -1):
    name, text = history[n]
    if name[0] != "@" or (left := left - _words(history[n])) > 0: continue
    room = int((left + _words(history[n])) * PROSE) - 100
    if room > 1000: history[n] = [name, shorten(text, room)]  # another part, since a provider still has the whole one in its cache
    return room > 1000

def _standing():
  """What each request of this agent reads whatever it does: the texts that stay, the heaviest first."""
  return sorted(((_tokens([[name, one.text]]), name) for name, one in _knows().items() if name in stays), reverse=True)

def _fixed():
  """What the next request reads whatever is chosen: what stands before the first turn, what stays by itself, what waits for that turn, and what kits say behind each cut, such as what people want."""
  return getattr(me, "base", 20000) + getattr(me, "behind", 0) + len(_listed()) / DENSE + _tokens(t for t in history if t[0] in asks) + min(SAID, sum(_words(t) for t in history if t[0][0] == "@")) + IMAGE * min(SHOWN, sum(len(_LINK.findall(t[1])) for t in history if t[0][0] == "@")) + sum(size for size, _ in _standing()) + _tokens(t for t in inbox if _part(t[0]) not in stays)

def _filled():
  """The size of the past in tokens beside where it shrinks by itself, then each kind of what fills it, then the largest parts."""
  own = program.get()  # what asks counts for nothing, so a person and an agent read the same
  parts, stays_, base = [t for t in history if _part(t[0]) != own], {name for _, name in _standing()}, getattr(me, "base", 20000)
  by = lambda f: _tokens(t for t in parts if f(t[0]))
  kinds = {"instructions and code of furb": base, "skills, agent files and names, which every compaction keeps": by(lambda n: n in stays_), "messages of people": by(lambda n: n[0] == "@"), "programs of the agent, and what they read and printed": by(lambda n: _part(n).startswith("reply")), "results of commands and answers of agents": by(lambda n: n not in stays_ and n[0] != "@" and not _part(n).startswith("reply"))}
  largest = sorted(((_size(name), name) for name in {_part(name) for name, _ in parts}), reverse=True)[:12]
  last = max((n for n, t in enumerate(history) if t[0].startswith("reply")), default=0)
  share = me.used / (base + _tokens(history[:last]) or 1) if getattr(me, "used", 0) else 1  # the model counted what stood before its last reply, and that is the scale of all parts
  whole = share * sum(kinds.values())
  return f"The context holds about {whole:,.0f} tokens. At {_most():,.0f} it is compacted.\n" + "\n".join(f"{size * share:>9,.0f}  {kind}" for kind, size in kinds.items()) + "\nThe largest parts: " + ", ".join(f"{name} {size * share:,.0f}" for size, name in largest)

def _limit():
  """The limit of the model that answers: that of the longest name in the list that fits it, else the one of all."""
  own = [one for one in settings["limits"] if one.get("limit") and any(_fnmatch(me.model, one.get("name", "") + end) for end in ("", "/*"))]
  return max(own, key=lambda one: len(one["name"]))["limit"] if own else settings["limit"]

def _most(): return min(_limit(), SHARE * (getattr(me, "window", None) or 1e9))

def _start():
  """How much the first request after a compaction may hold. For a model that reads less it is less too, or each compaction would call for the next one."""
  return min(settings["start"], round(0.6 * _most()))

def _room():
  """How many tokens may stay word for word, beside what stays by itself and never past the bound of a start."""
  return max(0, min(max(20000, settings["keep"] - _fixed()), SURE * _start() - _fixed()))

def _lighten(text):
  """Skills go by themselves, the heaviest first, until the next request holds its bound with what is known. Then of what others asked at length both ends stay, the longest first."""
  off, row = [], loop().row
  for _, name in _standing():
    if _fixed() + len(text) / DENSE <= SURE * _start(): break
    if name.startswith("skill ") and "skills" in kits: off.append(name[6:]); kits["skills"]._let_go(name[6:])
  for n in sorted((n for n, t in enumerate(history) if t[0] in asks and len(t[1]) > 1500), key=lambda n: -len(history[n][1])):
    if _fixed() + len(text) / DENSE <= SURE * _start(): break
    name, whole = history[n]
    history[n] = [name, shorten(whole, 1000) + f"\n[await read('agent://{me.name}@{row}', grep(r'^#{name}$', 80)) has it whole: read it before you work on it]"]  # another part, as _clip() makes one
  return text + f"\nThese skills are off, since your next request would else begin with more than {_start():,} tokens: {', '.join(off)}. skill(name) brings one back when your next step needs it." * bool(off)

def _question(more, must=()):
  free = [*dict.fromkeys(_part(t[0]) for t in history if t[0] not in asks and t[0][0] != "@" and _part(t[0]) not in stays and not _own_question(t))]
  bound = [name for name in _own() if name not in stays and name not in getattr(me, "seen_names", ())]
  told = "\n".join(text for *_, text, _ in more)
  return f"""Your context is compacted now.{' You were told that this must stay, in keep or in know: ' * bool(must)}{'; '.join(must)}
keep: which parts of it, by name such as 'reply12', must stay word for word? They may have {_room():,.0f} tokens in all, and what you name beyond that goes, the oldest first. The longest parts: {', '.join(f'{name} {_size(name):,.0f}' for name in sorted(free, key=_size, reverse=True)[:12])}. Name here too what you bound and will use again{': ' * bool(bound)}{_few([_shown(name) for name in bound], 2000)}
know: what must you still know of the rest? Above all: what is under way and its next step, each rule that anyone gave, exact paths, numbers and errors, what is not proved yet, and what failed.
{told}
By itself stays what you must answer, the last {SAID:,} tokens of what people said, and {', '.join(name for _, name in _standing()) or 'no other text'}.""".replace("\n\n", "\n")

def _fitting(chosen, text):
  """The newest of the parts that were chosen, as far as they fit, and the text with the names of the others."""
  text = _lighten(shorten(text, 40000))
  left, stay = _room() - len(text) / DENSE, []
  chosen = {_part(name) for name in chosen} - {t[0] for t in history if _own_question(t)}
  for name in dict.fromkeys(_part(name) for name, _ in reversed(history) if _part(name) in chosen and name[0] != "@" and name not in asks and _part(name) not in stays):
    if _size(name) <= left: stay.append(name); left -= _size(name)
  gone = [name for name in chosen if any(_part(t[0]) == name for t in history) and name not in stay and name not in asks and name[0] != "@" and name not in stays]
  return stay, text + f"\nThese were too long to stay, so read again what you need of them: {', '.join(gone)}" * bool(gone)

def _cut(stay, text):
  """Let go of all but these parts and what stays by itself. Of what people said a long life keeps the newest, since it would else fill the past."""
  row, text = loop().row, _hides(text)
  for n, (name, whole) in enumerate(history):  # what a person said, what is asked and what stands in a file stays as it is
    if name[0] == "@" or name in asks or name in stays: continue
    safe = _hides(whole) + _OVER * bool(_ASKED.search(whole) and name[:3] == "ask" and _OVER not in whole)
    if safe != whole: history[n] = _Part(name, safe, _gives(history[n]))
  if faded := _fade(): text += f"\nOf {faded} older images of people the name alone is left. await read('agent://{me.name}@{row}', grep(r'/furb/images/')) shows them."
  if _clip(): text += f"\nOf a long message of a person the middle is hidden. await read('agent://{me.name}@{row}', grep(r'^#@', 3)) finds it whole."
  said = {id(t) for t in _said()}
  if old := sum(t[0][0] == "@" and id(t) not in said for t in history): text += f"\n{old} older messages of people are gone from here. await read('agent://{me.name}@{row}', grep(r'^#@', 3)) finds them."
  _leave([t for t in history if _part(t[0]) in stay or (id(t) in said if t[0][0] == "@" else _lasts(t))], text)

def _due(size):
  """Whether the past is longer than this and than what a choice left or a person stopped."""
  return me.used > max(size, getattr(me, "floor", None) or 0)

def _own():
  """What programs of this agent bound."""
  given = {*globals(), *(k for one in kits.values() for k in getattr(one, "__all__", ()))}
  return [k for k, v in names.items() if k[0] != "_" and k not in given and not isinstance(v, types.ModuleType) and getattr(v, "id", "") != k and getattr(v, "__module__", names["__name__"]) == names["__name__"]]

def _shown(name):
  """The signature of a def, or the type and the size of a value."""
  v = names[name]
  size = f", {len(v)}" if isinstance(v, (str, bytes, list, tuple, dict, set)) else ""
  return f"{name}{inspect.signature(v)}" if isinstance(v, types.FunctionType) else f"{name} ({type(v).__name__}{size})"

def _few(those, most):
  """The newest of these as far as they fit, and how many there are beside them."""
  kept = those[-200:]
  while sum(map(len, kept)) + 2 * len(kept) > most: kept.pop(0)
  return "; ".join(kept) + f"; and {len(those) - len(kept)} older" * (len(those) > len(kept))

def _listed():
  """What an agent reads of its names: the newest that it remembers with their use, the older ones and the newest others by name."""
  mine, left, told = [name for name, about in stays.items() if isinstance(about, str) and name in names], NAMES, []
  while mine and (left := left - len(line := f"{_shown(mine[-1])}{': ' * bool(stays[mine[-1]])}{stays[mine[-1]]}")) >= 0: told.insert(0, line); mine.pop()
  if told: told.insert(0, "You remember these. print(inspect.getsource(name)) shows a def whole:")
  if mine: told.append(f"Remembered before these: {_few(mine, 1500)}. remember(name, on=False) ends one that you need no more")
  if rest := [name for name in _own() if name not in stays]: told.append(f"Bound too, and not remembered: {_few(rest, 600)}")
  return "\n".join(told)

@on("forget")
def _held():
  """What programs bound outlives the text that made it. The names that this agent remembers stand behind each compaction with their use, and of the others the newest."""
  me.cut, me.floor, me.stale = len(history), None, [id for id in calls if id.startswith("reply")]  # the next answer says how much stayed, but not one that was asked with the past from before
  for name in [name for name, about in stays.items() if isinstance(about, str) and name not in names]: del stays[name]
  me.seen_names = _own()
  for those in history, inbox: those[:] = [t for t in those if t[0] != "names"]
  if told := _listed(): to_inbox("names", told)

@on("ask")
def _first(id, *_):
  """While the past must shrink its questions come before all but a person: other work would make it grow meanwhile."""
  if (one := getattr(me, "compact", None)) and not one.done() and id in calls and not calls[id].by: asks[id].first = True

@on("created")
def _begun(*_): me.compact, me.floor, me.must = None, 0, []  # a copy has none of the programs of its source

@on("call")
def _asked(kind, *_):
  if kind == "reply": me.asked = asyncio.get_running_loop().time()

@on("created", "kit")
async def _came(*_):
  """This kit, or a copy of an agent, can begin with a past that is too long already."""
  await _grown("")

def _weighs():
  """Tell once when what each request reads whatever the agent does is too much, and what of it is the heaviest. It is told again once a tenth more came."""
  whole, told = getattr(me, "base", 0) + sum(size for size, _ in _standing()), getattr(me, "told_size", 0)
  if whole <= _start() or not _standing(): me.told_size = 0
  if whole <= max(_start(), 1.1 * told) or not _standing(): return
  me.told_size = whole
  to_inbox("compact", f"{me.name} reads about {whole:,.0f} tokens again at each reply, whatever it does, and its bound is {_start():,}. The heaviest: {', '.join(f'{name} {size:,.0f}' for size, name in _standing()[:6])}. Turn off the skills that its work does not need, with skill(name, on=False), or make these texts shorter. A text that a person wrote is his: say to him what it costs.")

@on("done", "set")
async def _sized(*_):
  """Another model can read more or less. Its kit says how much before it answers, so the limit is right from its first reply on."""
  was, me.sized = getattr(me, "sized", me.model), me.model
  if was == me.model: return
  me.window, name, all_ = None, me.model, await talk("", look="", models=True)
  if name != me.model or me.window: return  # it answered meanwhile, and that is newer
  is_ = lambda one: name == one or name.startswith(one + "/")  # the effort can stand behind it
  has = [(whole, reads) for one in all_ for whole, reads in (one.get("has") or {}).items() if is_(whole)]
  short = [(whole, reads) for one in all_ if is_(one["name"]) for whole, reads in (one.get("has") or {}).items()]  # as sonnet, of which the newest answers and stands last
  me.window = max(has, key=lambda one: len(one[0]))[1] if has else short[-1][1] if short else None
  if _due(_most()): await compact()

@on("done", "stop")
async def _grown(id, value=None, error=None):
  """Past the limit of the model that answers you choose at once. An agent at rest chooses before its cache ends, since its next request writes all of it again."""
  if id in getattr(me, "stale", ()) and isinstance(value, list): me.used = 0; return
  if id.startswith("reply") and isinstance(value, list) and sum(name.startswith("reply") for name, _ in history) == 1: me.base = max(0, value[1] - _tokens(history[:-1]))  # what stands before the first turn
  if id.startswith("reply") and isinstance(value, list) and getattr(me, "cut", None) is not None:
    at = next((n for n, t in enumerate(history) if t[0] == id), len(history))
    me.behind, me.cut = _tokens(t for t in history[me.cut:at] if t[0][0] != "@" and t[0] not in asks and t[0] not in stays and t[0] != "names" and not _part(t[0]).startswith("reply")), None
  now, spent = asyncio.get_running_loop().time(), (value[2:] or [{}])[0] if id.startswith("reply") and isinstance(value, list) else None
  if spent is not None:
    me.window, me.keeps, me.over = spent.get("window"), spent.get("keeps"), 0
    if getattr(me, "floor", 0) is None: me.floor = me.used * 1.15
    _weighs()
  if id.startswith("reply") and error and error.startswith("too long"):
    me.over = getattr(me, "over", 0) + 1
    if (one := getattr(me, "compact", None)) and not one.done(): one.cancel()  # its questions need a past that is gone now
    last = history[max(0, len(history) - 6 // me.over ** 2):]
    heads = "\n".join(f"{name}: {' '.join(text[:300].split())}" for name, text in history)
    return _cut([_part(t[0]) for t in last if t[0][0] != "@" and not _own_question(t)], "The request was too long for the model, so of your past stand here the first words alone. What it taught was not written down: await read('agent://" + f"{me.name}@{loop().row}" + "', span(-400)) has it whole.\n" + shorten(heads, 40000 // me.over))
  if _due(_most()): return await compact()
  asked, keeps = getattr(me, "asked", now), getattr(me, "keeps", None)
  if spent is None or not keeps or not _due(settings["rest"]) or now > asked + keeps - 30: return
  await asyncio.sleep(asked + keeps - 30 - now)
  if getattr(me, "asked", asked) == asked and _due(settings["rest"]) and (len(asks) > 1 or any(t[0][0] == "@" for t in history)): await compact()

"""compact: when your past grows too long, you choose what stays of it."""

async def compact():
  """Ask yourself what must stay, then let go of the rest. It starts by itself when your past nears its limit, or when you rest and its cache is about to end."""
  me.compact, me.floor = asyncio.current_task(), me.used * 1.15
  await _before()
  forget(*_fitting(*await ask(tuple[list[str], str], _question())))

# What follows is in no text that you read at your start. await read("furb:kits/compact/agent.py", span()) shows it.
SHARE = 0.6  # of what the model can read, since the choice itself needs room
DENSE = 3.3  # characters in a token of code and prose together, rather too few than too many

def _size(*names):
  """About how many tokens the parts of these names have, with what the programs of these names printed."""
  return sum(len(text) for name, text in history if {name, name.removeprefix("from ")} & {*names}) / DENSE

def _room():
  """How many tokens may stay word for word, beside what each request begins with, and what people said and what is open, which stay by themselves."""
  own = sum(len(text) for name, text in history if name in asks or name[0] == "@") / DENSE
  return max(5000, settings["keep"] - getattr(me, "base", 25000) - own)

def _question():
  sizes = sorted({name.removeprefix("from ") for name, _ in history if name not in asks and name[0] != "@"}, key=_size, reverse=True)[:12]
  return f"""Your past must shrink now. Which parts of it, by name such as 'reply12', must stay word for word, and what must you still know of the rest? Above all: each rule that anyone gave, exact paths, numbers and errors, what is not proved yet, and what failed.
What stays word for word may have {_room():,.0f} tokens in all, and what you name beyond that goes, the oldest first. The longest parts: {', '.join(f'{name} {_size(name):,.0f}' for name in sizes)}"""

def _fitting(keep, text):
  """The newest of the parts that were chosen, as far as they fit, and the text with the names of the others."""
  text = shorten(text, 40000)
  left, stay = _room() - len(text) / DENSE, []
  for name in dict.fromkeys(name.removeprefix("from ") for name, _ in reversed(history) if {name, name.removeprefix("from ")} & {*keep}):
    if _size(name) <= left: stay.append(name); left -= _size(name)
  gone = [name for name in keep if in_history(name) and name.removeprefix("from ") not in stay and name not in asks and name[0] != "@"]
  return stay, text + f"\nThese were too long to stay, so read again what you need of them: {', '.join(gone)}" * bool(gone)

async def _before():
  """What another kit asks of a past that is still whole."""
  for f in hooks["compact"]:
    try: await asyncio.wait([f()])
    except Exception as e: to_inbox("compact", f"{f.__module__} asked nothing: {e!r}")

def _due(size):
  """Whether the past is longer than this and than what a choice left or a person stopped, and no choice is under way."""
  return me.used > max(size, getattr(me, "floor", None) or 0) and (not (one := getattr(me, "compact", None)) or one.done())

@on("forget")
def _held():
  """What programs bound outlives the text that made it, so the newest list of it stands behind each compaction."""
  me.floor = None  # the next answer says how much stayed
  given = {*globals(), *(k for one in kits.values() for k in getattr(one, "__all__", ()))}
  own = {k: v for k, v in names.items() if k[0] != "_" and k not in given and not isinstance(v, types.ModuleType) and getattr(v, "id", "") != k and getattr(v, "__module__", names["__name__"]) == names["__name__"]}
  size = lambda v: f", {len(v)}" if isinstance(v, (str, bytes, list, tuple, dict, set)) else ""
  told = [k + str(inspect.signature(v)) if isinstance(v, types.FunctionType) else f"{k} ({type(v).__name__}{size(v)})" for k, v in own.items()]
  for those in history, inbox: those[:] = [t for t in those if t[0] != "names"]
  kept = told[-200:]
  while sum(map(len, kept)) + 2 * len(kept) > 4000: kept.pop(0)
  if own: to_inbox("names", f"Your programs bound these, and they still stand. print(inspect.getsource(name)) shows a def whole: {'; '.join(kept)}" + f"; and {len(told) - len(kept)} older" * (len(told) > len(kept)))

@on("created")
def _begun(*_): me.compact, me.floor = None, 0  # a copy has none of the programs of its source

@on("call")
def _asked(kind, *_):
  if kind == "reply": me.asked = asyncio.get_running_loop().time()

@on("kit")
async def _came(*_):
  """This kit can come to a past that is too long already."""
  await _grown("")

@on("created", "done", "stop")
async def _grown(id, value=None, error=None):
  """Past the limit of the model that answers you choose at once. An agent at rest chooses before its cache ends, since its next request writes all of it again."""
  replies = sum(name.startswith("reply") for name, _ in history)
  if id.startswith("reply") and isinstance(value, list) and replies == 1 and history[0][0] != "past": me.base = value[1]  # what each request begins with
  now, spent = asyncio.get_running_loop().time(), (value[2:] or [{}])[0] if id.startswith("reply") and isinstance(value, list) else None
  if spent is not None:
    me.window, me.keeps, me.over = spent.get("window"), spent.get("keeps"), 0
    if getattr(me, "floor", 0) is None: me.floor = me.used * 1.15
  if id.startswith("reply") and error and error.startswith("too long"):
    me.over = getattr(me, "over", 0) + 1
    last = history[max(0, len(history) - 6 // me.over ** 2):]
    heads = "\n".join(f"{name}: {' '.join(text[:300].split())}" for name, text in history)
    return forget([t[0] for t in last], "The request was too long for the model, so of your past stand here the first words alone.\n" + shorten(heads, 40000 // me.over))
  if _due(min(settings["limit"], SHARE * (getattr(me, "window", None) or 1e9))): return await compact()
  asked, keeps = getattr(me, "asked", now), getattr(me, "keeps", None)
  if spent is None or not keeps or not _due(settings["rest"]) or now > asked + keeps - 30: return
  await asyncio.sleep(asked + keeps - 30 - now)
  if getattr(me, "asked", asked) == asked and _due(settings["rest"]) and (len(asks) > 1 or any(t[0][0] == "@" for t in history)): await compact()

@on("kit")
async def _back(*_):
  """This kit was off while the past grew."""
  await _grown("")

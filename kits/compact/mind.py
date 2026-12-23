"""compact: when your past grows too long, you choose what stays of it."""

async def shrink():
  """Ask yourself what must stay, then let go of the rest. It starts by itself when your past nears its limit, or when you rest and its cache is about to end."""
  me.shrink = asyncio.current_task()
  for ask in hooks["shrink"]:  # what another kit asks of a past that is still whole
    try: await asyncio.wait([ask()])
    except Exception as e: say("shrink", f"{ask.__module__} asked nothing: {e!r}")
  forget(*await prompt(tuple[list[str], str], "Your past must shrink now. Which parts of it, by name such as 'reply12', must stay word for word, and what must you still know of the rest? Above all: each rule that anyone gave, exact paths, numbers and errors, what is not proved yet, and what failed."))

# What follows is in no text that you read at your start. await read("furb:kits/compact/mind.py", span()) shows it.
SHARE = 0.6  # of what the model can read, since the choice itself needs room

def _due(size):
  """Whether the past is longer than this, and no choice is under way."""
  return me.used > size and (not (one := getattr(me, "shrink", None)) or one.done())

@on("forget")
def _held():
  """What programs bound outlives the text that made it, so the newest list of it stands behind each compaction."""
  given = {*globals(), *(k for one in kits.values() for k in getattr(one, "__all__", ()))}
  own = {k: v for k, v in names.items() if k[0] != "_" and k not in given and not isinstance(v, types.ModuleType) and getattr(v, "__module__", names["__name__"]) == names["__name__"]}
  size = lambda v: f", {len(v)}" if isinstance(v, (str, bytes, list, tuple, dict, set)) else ""
  told = [k + str(inspect.signature(v)) if isinstance(v, types.FunctionType) else f"{k} ({type(v).__name__}{size(v)})" for k, v in own.items()]
  for those in turns, news: those[:] = [t for t in those if t[0] != "names"]
  kept = told[-200:]
  while sum(map(len, kept)) + 2 * len(kept) > 4000: kept.pop(0)
  if own: say("names", f"Your programs bound these, and they still stand: {'; '.join(kept)}" + f"; and {len(told) - len(kept)} older" * (len(told) > len(kept)))

@on("born")
def _begun(*_): me.shrink = None  # a copy has none of the programs of its source

@on("act")
def _asked(kind, *_):
  if kind == "reply": me.asked = asyncio.get_running_loop().time()

@on("born", "done", "stop")
async def _grown(id, value=None, error=None):
  """Past the limit of the model that answers you choose at once. A chain at rest chooses before its cache ends, since its next request writes all of it again."""
  now, spent = asyncio.get_running_loop().time(), (value[2:] or [{}])[0] if id.startswith("reply") and isinstance(value, list) else None
  if spent is not None: me.window, me.keeps, me.over = spent.get("window"), spent.get("keeps"), 0
  if id.startswith("reply") and error and error.startswith("too long"):
    me.over = getattr(me, "over", 0) + 1
    last = turns[max(0, len(turns) - 6 // me.over ** 2):]
    heads = "\n".join(f"{name}: {' '.join(text[:300].split())}" for name, text in turns)
    return forget([t[0] for t in last], "The request was too long for the model, so of your past stand here the first words alone.\n" + cut(heads, 40000 // me.over))
  if _due(min(settings["limit"], SHARE * (getattr(me, "window", None) or 1e9))): return await shrink()
  asked, keeps = getattr(me, "asked", now), getattr(me, "keeps", None)
  if spent is None or not keeps or not _due(settings["rest"]) or now > asked + keeps - 30: return
  await asyncio.sleep(asked + keeps - 30 - now)
  if me.asked == asked and _due(settings["rest"]) and (len(prompts) > 1 or any(t[0][0] == "@" for t in turns)): await shrink()

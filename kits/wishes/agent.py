"""wishes: what people want, on a list."""

# What follows is in no text that you read at your start. await read("furb:kits/wishes/agent.py", span()) shows it.
import hashlib as _hashlib, json as _json, tomllib as _tomllib  # a name with _ is none of the agent, so it stays there when this kit goes
_FOLDER = ".furb/wishes"
_PATH = f"{_FOLDER}/list.toml"
_HEAD = "# What people want here, in their own words. furb writes this file, git ignores it, and /wishes shows it.\n"
_HOW = """What people want of you stands on a list that outlives your past and this session, so nobody says a thing twice. Sort each message before you work on it:
- await wish("their words, copied") for each single thing that they want done. rule=True is for what holds from now on, such as how to work. … may stand for words that you leave out. source="notes.txt" names the file when his words stand there.
- await wish("") once nothing more of it belongs there: a question, thanks and talk do not.
- await prove("wish3", "a command that fails while it is not done") runs it, and exit 0 ends the wish. await prove("wish3") asks the person instead, for what no command can show.
- await drop("wish3", "their words") when they took it back. reopen("wish3", why) and print(await wishes()) are there too."""
_own = vars(me).setdefault("wishes", {"said": [], "told": {}, "text": "", "asked": set()})

# The list is a file, so it outlives a session, each agent and each window read the same one, and a person can change it by hand.

def _flat(text): return " ".join(text.split())
def _id(name): return "wish" + re.sub(r"\D", "", str(name))

def _rows(text):
  """The wishes of the file. One that a person wrote there with no name gets one."""
  try: rows = [{"who": "@people", "agent": "main", "state": "open", **r} for r in _tomllib.loads(text).get("wish", []) if r.get("words")]
  except (_tomllib.TOMLDecodeError, AttributeError, TypeError) as why: raise Refused(f"{_PATH} cannot be read, so the list stands still until it is repaired: {why}") from None
  for r in rows:
    if not r.get("id"): r["id"] = _next(rows)
  return rows

def _next(rows): return f"wish{1 + max([int(_id(r.get('id') or '')[4:] or 0) for r in rows], default=0)}"

def _text(rows):
  put = lambda v: _json.dumps(v, ensure_ascii=False).replace("\x7f", "\\u007f")
  return _HEAD + "".join("\n[[wish]]\n" + "".join(f"{k} = {put(v)}\n" for k, v in r.items()) for r in rows)

async def _load(before_reply=False):
  got = await call("files", [_PATH], {}, 0, ".", before_reply=before_reply)
  _own["text"] = got[0][1] if got else ""
  return _own["text"]

async def _rewrite(how):
  """Change the list. When somebody else changed it in the meantime, the change is made again on his."""
  while True:
    old = await _load()
    rows = _rows(old)
    got = how(rows)
    new = _text(rows)
    if rows == _rows(old): return got
    if not old:
      try: await call("write", f"{_FOLDER}/.gitignore", "*\n", ".", None)
      except Refused: pass
    try: await call("write", _PATH, new, ".", _hashlib.sha256(old.encode()).hexdigest() if old else None)
    except Refused:
      if await _load() == old: raise
      continue
    _own["text"] = new
    return got

def _person():
  """Who gave the command that runs now, or nobody when an agent calls."""
  return getattr(asking.get(), "who", "")

def _speaker(words, source=""):
  """The person who said these words, here or in the text of a source, so nothing stands on the list that nobody said."""
  parts = [p.strip() for p in re.split(r"…|\.\.\.", _flat(words)) if p.strip()]
  said = [t for t in reversed(history + inbox) if t[0][0] == "@"]
  for name, text in [((said or [["@people"]])[0][0], source)] if source else said:
    if parts and all(p in _flat(text) for p in parts): return name.split()[0]
  raise Refused(f"no person said this, so copy their words as they stand: {words[:200]!r}")

def _line(r):
  state = {"open": "is open", "rule": "holds always", "done": "is done", "dropped": "was dropped"}[r["state"]]
  return f"{r['id']} {state}: {r['words'] if r['state'] in ('open', 'rule') else r['words'][:80]}" + (f" ({r['why']})" if r.get("why") else "")

def _open():
  try: return {r["id"] for r in _rows(_own["text"]) if r["state"] == "open" and r["agent"] == me.name}
  except Refused: return set()

async def _set(id, state, **more):
  def put(rows):
    r = next((r for r in rows if r["id"] == _id(id)), None)
    if not r: raise Refused(f"no wish is named {id}. Open: {', '.join(r['id'] for r in rows if r['state'] == 'open') or 'none'}")
    r.pop("why", None)
    r.update({"state": "rule" if r["state"] == "rule" and state == "done" else state, **{k: v for k, v in more.items() if v}, "changed": int(loop().time())})
    return r["id"], _line(r)
  id, line = await _rewrite(put)
  _own["told"][id] = line
  return line

async def wish(words, rule=False, source=""):
  """Put one thing that a person wants on the list, in his words as they stand. rule=True holds from now on and is never over. source is the file with his words when he said them elsewhere, as by voice. "" says that the rest of what he said here wants nothing."""
  if not words.strip():
    _own["said"] = [one for one in _own["said"] if not _read(one)]
    return "nothing more stands to be sorted"
  text = await read(source) if source else ""
  who = _person() or _speaker(words, text)
  for one in _own["said"]:
    for part in re.split(r"…|\.\.\.", _flat(words)):
      if part.strip() and part.strip() in one["left"]: one.update(left=one["left"].replace(part.strip(), " … "), sorted=True)
  def put(rows):
    r = next((r for r in rows if _flat(r["words"]) == _flat(words) and r["state"] in ("open", "rule")), None)
    if r: r["state"] = "rule" if rule else r["state"]
    else: rows.append(r := {"id": _next(rows), "state": "rule" if rule else "open", "words": words.strip(), "who": who, "agent": me.name, "at": int(loop().time()), **({"source": source} if source else {})})
    return r["id"], _line(r)
  id, _own["told"][id] = await _rewrite(put)
  if not _person(): to_inbox("wishes", f"{id}: {_flat(words)[:60]}")
  return id

def _proof(command, cwd):
  was, me.cwd = me.cwd, cwd
  try: return bash(command)
  finally: me.cwd = was

async def prove(id="", command=""):
  """End a wish by a command that shows it done: only exit 0 does, and the list keeps the command. With no command the person who wished is asked, and his own /prove is his word. With no id each proof runs again, and a wish whose proof fails is open again."""
  if not id: return await _again()
  r = next((r for r in _rows(await _load()) if r["id"] == _id(id)), None)
  if not r: return await _set(id, "done")
  who, cwd = _person() or r["who"], me.cwd
  if command: saw = (await _proof(command, cwd)).strip()[-400:] or "exit 0"
  elif _person() or await ask(bool, f"Is this done? {r['words']}", who): saw = f"{who} says so"
  else: raise Refused(f"{who} says that {r['id']} is not done")
  return await _set(id, "done", proof=command, cwd=cwd if command and cwd != "." else "", saw=saw)

async def _again():
  held, lost = 0, []
  for r in [r for r in _rows(await _load()) if r.get("proof") and r["state"] in ("done", "rule")]:
    try: await _proof(r["proof"], r.get("cwd", ".")); held += 1
    except Refused as why: lost.append(await _set(r["id"], "rule" if r["state"] == "rule" else "open", why=f"its proof fails now: {str(why)[:200]}"))
  return "\n".join([f"{held} proofs hold, {len(lost)} fail", *lost])

async def drop(id, why=""):
  """Take a wish off the list, with the words by which a person took it back."""
  return await _set(id, "dropped", why=why if _person() or _speaker(why) else "")

async def reopen(id, why=""):
  """Open a wish again that was done or dropped, or that no longer holds always."""
  return await _set(id, "open", why=why)

async def wishes(every=False):
  """The list: what is open and what holds always, and with every=True also what was done, with its proof, and what was dropped."""
  rows = [r for r in _rows(await _load()) if every or r["state"] in ("open", "rule")]
  return "\n".join(_line(r) + (f"\n  proof: {r.get('proof') or r['saw']}" if r.get("saw") else "") for r in rows) or "nothing is open"

# What an agent reads of the list by itself.

def _read(one): return any(t[0][0] == "@" and t[1] == one["text"] for t in history)

async def _look():
  """Tell what the list holds for this agent, and later what others changed of it, before a model is asked."""
  try: rows = _rows(await _load(True))
  except Refused as why:
    if not any(t == ["wishes", str(why)] for t in history + inbox): to_inbox("wishes", str(why))
    return
  told = _own["told"]
  if not any(t[0] == "wishes" and ("how" not in told or _HOW in t[1]) for t in history + inbox): told.clear()  # a note of this kit is not the list
  new = [r for r in rows if told.get(r["id"]) != _line(r) and (r["id"] in told or r["state"] == "rule" or r["state"] == "open" and r["agent"] == me.name)]
  how = "how" not in told and (_own["said"] or any(r["agent"] == me.name for r in new))
  if how: told["how"] = True
  past = [f"{n} {state}" for state in ("done", "dropped") if (n := sum(r["state"] == state for r in rows))]
  told.update({r["id"]: _line(r) for r in new})
  if how or new: to_inbox("wishes", "\n".join([_HOW] * bool(how) + [_line(r) for r in new] + [f"The list also holds what is over, {' and '.join(past)}: print(await wishes(True)) before you say what was asked or done here."] * bool(how and past)))

@on("created")
async def _created(*_):
  """A copy sorts nothing that was said to its source. What an earlier session left open is told and waits for a word."""
  _own["said"] = []
  await _look()
  _own["asked"] = _open()

@on("kit")
async def _came(name, *_):
  if name == __name__: await _look()

@on("forget", "ask")
async def _later(*_): await _look()

@on("message")
async def _heard(who, to, about, text):
  if who[0] != "@" or to == "@people": return
  _own["said"].append({"text": shorten(text), "left": _flat(shorten(text)), "sorted": False})
  await _look()

@on("done", "stop", "tick")
async def _rests(*_):
  """When the agent comes to rest, what is open is asked once for each state of the list. What it passed over waits for its next turn: it has answered, and nobody pays for a reply that only sorts."""
  for _ in range(200):
    if not loop().ready: break
    await asyncio.sleep(0)  # the programs of this step go first
  room = asks["room"]
  if room.unread or len(asks) > 1 or any(x.by and not x.by.who for x in [*running.values(), *calls.values()]) or any(a.before_reply for a in calls.values()): return  # what a command of a person runs is his, and keeps no agent from its rest
  those = [one for one in _own["said"] if _read(one)]
  _own["said"] = [one for one in _own["said"] if one not in those]
  if left := [one["left"] for one in those if not one["sorted"] or len(re.findall(r"\w+", one["left"])) > 3]:
    to_inbox("wishes", "This was said before and stands on no list. Put on it with wish() what it wants, and nothing when it wants nothing:\n" + "\n".join(left))
  open_ = _open()
  if settings.get("push", True) and open_ and open_ != _own["asked"]:
    to_inbox("wishes", f"You rest, and these are open: {', '.join(sorted(open_, key=lambda id: int(id[4:])))}. Go on with them and prove() each, or say() who wished what keeps you from it.")
    room.unread = True
  _own["asked"] = open_

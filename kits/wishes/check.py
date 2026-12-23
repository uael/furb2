"""What people want stands on one list, only in words that a person said, and nothing leaves it: each wish ends by a proof, by the word of
who wished it, or by his words that take it back. A mind that rests has sorted each message, and it knows each wish that is open for it."""
import json, re, tomllib
LAST = "said = [t[1] for t in turns if t[0][0] == '@'][-1:]\n"
PROGRAMS = [
  LAST + "for one in said: await wish(one[:12])\nawait wish('')", LAST + "for one in said: await asyncio.gather(wish(one[:9]), wish(one[-7:], rule=True), wish(one[:7] + ' … ' + one[-4:]))",
  "await wish('what nobody said')", "await wish('')", "await prove('wish1', 'proof')", "await prove('wish1')", "await prove()", "await drop('wish2', 'message 0')", "await drop('wish1', 'what nobody said')",
  "await reopen('wish1', 'it broke')", "print(await wishes(True))", LAST + "for one in said: close(await wish(one[:12]))",
]
COMMANDS = ["/wish the words of a command", "/prove wish1", "/drop wish2", "/reopen 1", "/wishes", "/prove"]
PATH = ".furb/wishes/list.toml"
# For check/commands.py: what stands before each command, the words that fit, and those that a mind cannot leave out though a person can.
BEGUN = "await wish('hello')"
OURS = {("wish", "words"): ("hell", "hell"), ("wish", "source"): ("hell", "hell"), ("prove", "id"): ("wish1", "wish1"), ("drop", "id"): ("wish1", "wish1"), ("drop", "why"): ("hello", "hello"), ("reopen", "id"): ("1", "1")}
ALWAYS = {("prove", "id"), ("prove", "command"), ("drop", "why")}
PLANTS = [
  ("a mind makes a wish up", "who = _person() or _speaker(words, text)", "who = _person() or '@ada'"),
  ("a command of a person is taken for one of a mind", getattr(mine.get(), "who", "")', 'getattr(running.get(word.get()), "who", "")'),
  ("a mind drops a wish by itself", 'why=why if _person() or _speaker(why) else ""', "why=why"),
  ("a wish is done though its command failed", "(await _proof(command, cwd)).strip()", "str((await asyncio.gather(_proof(command, cwd), return_exceptions=True))[0])"),
  ("a wish is done though the person says no", 'elif _person() or await prompt(bool, f"Is this done? {r[\'words\']}", who):', 'elif [_person() or await prompt(bool, f"Is this done? {r[\'words\']}", who)]:'),
  ("a change of another mind is lost", "_hashlib.sha256(old.encode()).hexdigest() if old else None", "_hashlib.sha256((await _load()).encode()).hexdigest() if old else None"),
  ("two wishes at once take one name", "      if await _load() == old: raise\n      continue\n", "      if await _load() == old: raise\n      return got\n"),
  ("a compaction loses the list", '@on("forget", "prompt")\n', '@on("prompt")\n'),
  ("a message is on no list and nobody says so", "  if left := [", "  if left := [] and ["),
  ("a mind rests with what is open", 'if settings.get("push", True) and', "if False and"),
  ("a command of a person keeps a mind from its rest, and its end wakes it", "any(x.by and not x.by.who for", "any(x.by for"),
  ("a mind that rests is asked for ever", '  _own["asked"] = open_\n', ""),
  ("a copy sorts what was said to its source", '  _own["said"] = []\n  await _look()\n', "  await _look()\n"),
]

def rows(walk): return [{"id": "", "state": "open", **r} for r in tomllib.loads(walk.disk.get(PATH, "")).get("wish", [])]

def laws(walk):
  now, was, law = {r["id"]: r for r in rows(walk)}, getattr(walk, "wishes", {}), walk.law
  faults = [t for t in walk.furb.turns + walk.furb.news if t[0] in ("_born", "_came", "_later", "_heard", "_rests")]
  law(not faults, "wishes", "a hook fails:", faults)
  law(len(now) == len(rows(walk)), "wishes", "two have one name", [r["id"] for r in rows(walk)])
  law(not was.keys() - now.keys(), "wishes", "gone from the list are", was.keys() - now.keys())
  heard = [" ".join(text.split()) for text in [e[4] for e in walk.told if e[0] == "say"] + [e[2] for e in walk.told if e[0] == "command"]]
  spoke = lambda words: any(all(p.strip() in text for p in words.split("…")) for text in heard)
  for id, r in now.items():
    law(r.get("source") or spoke(r["words"]), "wishes", "nobody said", r["words"])
    if r["state"] == "done":
      law(r.get("saw"), "wishes", id, "is done with no proof")
      law("it failed" not in r["saw"] and "Refused" not in r["saw"], "wishes", id, "is done, and its proof said", r["saw"])
      if "says so" in r["saw"]: law(any(kind == "command" or kind == "done" and words[0].startswith("prompt") and words[1] is True for kind, *words in walk.told), "wishes", id, "is done, and nobody said so")
    if r["state"] == "dropped" and r.get("why"): law(spoke(r["why"]), "wishes", id, "was dropped by", r["why"], "which nobody said")
  walk.wishes = now

def asked(walk):
  """Who is asked knows each wish that was open for it when it last looked, and once how the list works."""
  own = walk.furb.me.wishes
  if walk.told[-1][0] == "kit": return
  mine = [r for r in tomllib.loads(own["text"]).get("wish", []) if r["state"] == "open" and r["mind"] == walk.furb.me.name]
  read, told = ("\n".join(text for name, text in walk.furb.turns if name in names or not names) for names in ((), ("wishes",)))
  for r in mine: walk.law(re.search(rf"\b{r['id']}\b", read), "wishes", r["id"], "is open, and what is read names it nowhere")
  walk.law(told.count("What people want of you") < 2, "wishes", "how the list works is told twice")

def finish(walk):
  """At rest each message that was read is sorted, or its mind was told that it stands on no list, and no wish waits that it was not asked about."""
  own, furb = walk.furb.me.wishes, walk.furb
  walk.law(not [one["text"] for one in own["said"]], "wishes", "at rest these are not sorted:", own["said"])
  open_ = {r["id"] for r in tomllib.loads(own["text"]).get("wish", []) if r["state"] == "open" and r["mind"] == furb.me.name}
  walk.law(open_ == own["asked"], "wishes", "at rest there are open", open_, "and it was asked about", own["asked"])

def _begun(texts, Walk, *kits):
  w = Walk(texts, ["wishes", *kits])
  w.reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  def settle(proof=0, person=True):
    """End each act but a reply, a proof with that code and a question with that answer."""
    for _ in range(60):
      rest = [(n, a) for n, a in w.open.items() if a[0] != "reply"]
      if not rest: return
      name, (kind, _, words) = rest[0]
      w.give(name, person if kind == "prompt" else [proof, "it failed" if proof else "it holds"] if kind == "bash" else w.good(kind, words))
  def does(code, **how): w.give(w.reply(), [code, 100]); settle(**how)
  w.settle, w.does, w.replies_open = settle, does, lambda: [n for n, a in w.open.items() if a[0] == "reply"]
  return w

def proves(texts, Walk):
  """A wish ends by a command that holds or by the yes of who wished. A proof that fails later opens it again."""
  w = _begun(texts, Walk); state = lambda: [r["state"] for r in rows(w)]
  w.say(""); w.settle(); w.does("await wish('message 0'); await wish('of ada')")
  if state() != ["open", "open"]: return f"two wishes are {state()}"
  w.does("await prove('wish1', 'check')", proof=1)
  if state() != ["open", "open"]: return "a wish is done though its command failed"
  w.does("await prove('wish1', 'check')")
  if state() != ["done", "open"] or rows(w)[0]["proof"] != "check": return f"after a proof the list holds {rows(w)}"
  w.does("await prove('wish2')", person=False)
  if state() != ["done", "open"]: return "a wish is done though the person said no"
  w.does("await prove('wish2')", person=True)
  if state() != ["done", "done"]: return f"after the yes of the person they are {state()}"
  if not w.replies_open(): w.say(""); w.settle()
  w.does("await prove()", proof=1)
  if state() != ["open", "done"] or "fails now" not in rows(w)[0].get("why", ""): return f"after a proof that fails later the list holds {rows(w)}"

def rests(texts, Walk):
  """A mind that passes over a message is told so once. One that rests with a wish open is asked once, and then again only when the list changed."""
  w = _begun(texts, Walk); told = lambda sought: sum(sought in text for name, text in w.furb.turns if name == "wishes")
  w.say(""); w.settle(); w.does("tell('hello')")
  if told("stands on no list") != 1: return f"a message that was passed over is told {told('stands on no list')} times"
  w.does("tell('hello')")
  if w.replies_open(): return "a mind that sorted nothing twice is asked for ever"
  w.say(""); w.settle(); w.does("await wish('message 1'); await wish('of ada'); await wish('')")
  if told("You rest") != 1 or not w.replies_open(): return f"a mind that rests with two wishes open is asked {told('You rest')} times"
  w.does("tell('it is blocked')")
  if w.replies_open(): return "a mind that says what blocks it is asked again"
  w.command("/prove wish1"); w.settle()
  if told("You rest") != 2: return "a person ended one wish, and the mind does not go on with the other"

def apart(texts, Walk):
  """What a command of a person left to run keeps no mind from its rest, and its end wakes nobody."""
  w = _begun(texts, Walk); w.say(""); w.settle(); w.command("/run late = bash('late')")
  w.give(w.reply(), ["tell('hello')", 100])
  if not w.replies_open(): return "a mind that rests beside a command of a person is told nothing of what it passed over"
  w.give(w.reply(), ["tell('hello')", 100]); w.settle()
  if w.replies_open(): return "the end of a command of a person wakes the mind"

def lasts(texts, Walk):
  """What is open is read again after a compaction, by another session in the same folder, and a rule by each mind."""
  w = _begun(texts, Walk)
  w.say(""); w.settle(); w.does("await wish('message 0'); await wish('of ada', rule=True); await wish('')"); w.does("tell('noted')") if w.replies_open() else None
  w.say(""); w.settle(); w.does("await wish('')\nforget([], 'in short')\nprint('so')")
  told = [text for name, text in w.furb.turns if name == "wishes"]
  if len(told) != 1 or not all(x in told[0] for x in ("wish1 is open: message 0", "wish2 holds always: of ada", "await prove(")): return f"after a compaction there stands {told}"
  def other(disk):
    one = _begun(texts, Walk); one.disk = {PATH: disk}; one.told[:0] = [e for e in w.told if e[0] == "say"]; one.settle()
    return one
  again = other(w.disk[PATH])
  if again.replies_open(): return "a new session goes on by itself"
  again.say(""); again.settle()
  if "wish1 is open: message 0" not in str(again.furb.turns): return f"a new session reads {again.furb.turns}"
  over = other(w.disk[PATH].replace('state = "open"', 'state = "done"\nsaw = "exit 0"')); over.say(""); over.settle()
  if "what is over, 1 done" not in str(over.furb.turns): return f"a new session knows nothing of what was done: {over.furb.turns}"
  mind = other(w.disk[PATH].replace('mind = "mind1"', 'mind = "other"')); mind.step("prompt", "prompt9", "int", "work", []); mind.settle()
  if "wish2 holds always: of ada" not in str(mind.furb.turns) or "wish1" in str(mind.furb.turns): return f"another mind reads {mind.furb.turns}"

def owns(texts, Walk):
  """A mind puts nothing on the list that nobody said, and takes nothing off it by itself."""
  w = _begun(texts, Walk); w.say(""); w.settle(); w.does("await wish('message 0')\nawait wish('')")
  for code in "await wish('what nobody said')", "await drop('wish1', 'what nobody said')", "await drop('wish1')":
    if not w.replies_open(): w.say(""); w.settle()
    w.does(code)
    if [r["state"] for r in rows(w)] != ["open"]: return f"after {code} the list holds {rows(w)}"
  w.does("await drop('wish1', 'of ada')")
  if rows(w)[0]["state"] != "dropped": return "the words of a person take no wish back"
  w.command("/reopen wish1"); w.settle(); w.command("/drop wish1 not blue"); w.settle()
  if (rows(w)[0]["state"], rows(w)[0].get("why")) != ("dropped", "not blue"): return f"a command of a person is no word of his: {rows(w)}"
  for words, held in ("a door … in blue", 2), ("a red door", 2):
    if not w.replies_open(): w.say(""); w.settle()
    w.give(w.reply(), [f"await wish({words!r}, source='voice.txt')", 100])
    w.give(next(n for n, a in w.open.items() if a[0] == "read"), "euh a door\nand then all of it in blue"); w.settle()
    if len(rows(w)) != held: return f"after {words!r} from a file the list holds {rows(w)}"

def meets(texts, Walk):
  """Changes at once all stand on the list, and so does one that somebody else makes between the read and the write of a mind."""
  w = _begun(texts, Walk); w.say(""); w.settle()
  w.does("await asyncio.gather(wish('message 0'), wish('of ada'), wish('message'))")
  if [r["id"] for r in rows(w)] != ["wish1", "wish2", "wish3"]: return f"three wishes at once: {rows(w)}"
  w.say(""); w.settle(); w.give(w.reply(), ["await wish('message 1')", 100])
  w.give(*next((n, w.good(a[0], a[2])) for n, a in w.open.items() if a[0] == "files"))
  w.disk[PATH] += '\n[[wish]]\nid = "wish4"\nwords = "by hand"\n'
  w.told.append(("say", "@ada", "", "", "by hand")); w.settle()
  if [r["words"] for r in rows(w)][3:] != ["by hand", "message 1"]: return f"beside a change by hand: {rows(w)}"

def broken(texts, Walk):
  """A file that a person broke by hand is never written over, and he is told of it."""
  w = _begun(texts, Walk); w.disk[PATH] = bad = '[[wish]]\nwords = "never lost'
  w.checks_off = True
  w.furb.me.wishes["told"].clear(); w.on.clear(); w.say(""); w.settle(); w.does("await wish('message 0')")
  if w.disk[PATH] != bad: return f"the broken file became {w.disk[PATH]}"
  if "cannot be read" not in str(w.furb.turns): return "nobody is told that the file is broken"
  w.disk[PATH] = '[[wish]]\nwords = "by hand"\n'
  w.does("await wish('message 0')")
  if [(r["id"], r["words"]) for r in rows(w)] != [("wish1", "by hand"), ("wish2", "message 0")]: return f"a wish that was written by hand: {rows(w)}"

SCENES = {"a wish ends by a proof": proves, "a mind rests with a list": rests, "a mind rests beside a command": apart, "a list lasts": lasts, "only what a person said": owns, "changes at once": meets, "a broken list": broken}

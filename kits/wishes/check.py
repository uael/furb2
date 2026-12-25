"""What people want stands on one list, only in words that a person said, and nothing leaves it: each wish ends by a proof, by the word of
who wished it, or by his words that take it back. An agent that rests has sorted each message, and it knows each wish that is open for it."""
import json, os, pathlib, re, subprocess, tempfile, time, tomllib, types
LAST = "said = [t[1] for t in history if t[0][0] == '@'][-1:]\n"
PROGRAMS = [
  LAST + "for one in said: await wish(one[:12])\nawait wish('')", LAST + "for one in said: await asyncio.gather(wish(one[:9]), wish(one[-7:], rule=True), wish(one[:7] + ' … ' + one[-4:]))",
  "await wish('what nobody said')", "await wish('')", "await prove_wish('wish1', 'proof', 'look at it')", "await prove_wish('wish1')", "await prove_wish('wish1', 'proof', '')", "await prove_wish()", "await goal('proof', 'message')", "await goal('proof', 'wish1')", "await drop_wish('wish2', 'message 0')", "await drop_wish('wish1', 'what nobody said')",
  "await reopen_wish('wish1', 'it broke')", "print(await wishes(every=True))", "print(await search_messages('wish1'))", "print(await search_messages('of ada|x'))", LAST + "for one in said: answer(await wish(one[:12]))", LAST + "for one in said: await wish(one[-5:], of='wish1')", LAST + "for one in said: await wish(one[:10], everywhere=True)",
]
COMMANDS = ["/goal proof", "/wish the words of a command", "/prove_wish wish1", "/drop_wish wish2", "/reopen_wish 1", "/wishes", "/prove_wish"]
PATH, RULES = ".furb/wishes/list.toml", "$FURB_HOME/wishes/rules.toml"
# For xtask/check/commands.py: what stands before each command, the words that fit, and those that an agent cannot leave out though a person can.
BEGUN = "await wish('hello')"
OURS = {("goal", "command"): ("false", "false"), ("goal", "words"): ("wish1", "wish1"), ("wish", "words"): ("hell", "hell"), ("wish", "source"): ("hell", "hell"), ("points", "points"): ("{'hello':''}", {"hello": ""}), ("points", "source"): ("hello", "hello"), ("prove_wish", "id"): ("wish1", "wish1"), ("drop_wish", "id"): ("wish1", "wish1"), ("drop_wish", "why"): ("hello", "hello"), ("reopen_wish", "id"): ("1", "1"), ("progress", "id"): ("wish1", "wish1"), ("progress", "done"): ("1", 1), ("progress", "title"): ("hello", "hello"), ("assign_wish", "id"): ("wish1", "wish1"), ("assign_wish", "to"): ("agent1", "agent1")}
LINES = {
  "/goal cargo test -p door": {"command": "cargo test -p door"}, "/goal words=wish3 cargo test": {"words": "wish3", "command": "cargo test"},
  "/points {'a red door':'','a blue one':'it is red'}": {"points": {"a red door": "", "a blue one": "it is red"}}, "/points source=review.md {'a red door':''}": {"source": "review.md", "points": {"a red door": ""}},
  "/wish a red door": {"words": "a red door"}, "/drop_wish wish3 not blue": {"id": "wish3", "why": "not blue"}, "/drop_wish wish3 why=not blue": {"id": "wish3", "why": "not blue"}, "/drop_wish wish3": {"id": "wish3"},
  "/assign_wish wish3 look the new side has landed": {"id": "wish3", "to": "look", "after": "the new side has landed"}, "/assign_wish wish3 look": {"id": "wish3", "to": "look"},
  "/progress wish3 steps=['sand','paint'] done=1": {"id": "wish3", "steps": ["sand", "paint"], "done": 1}, "/progress wish3 done=1": {"id": "wish3", "done": 1},
  "/wish of=wish3 a red door": {"of": "wish3", "words": "a red door"}, "/reopen_wish wish3 it broke again": {"id": "wish3", "why": "it broke again"}, "/prove_wish wish3 test -f door": {"id": "wish3", "command": "test -f door"},
}
ALWAYS = {("progress", "steps"), ("progress", "done"), ("goal", "words"), ("prove_wish", "id"), ("prove_wish", "command"), ("prove_wish", "result"), ("drop_wish", "why")}
PLANTS = [
  ("more words on an open wish count as a round", 'if "rounds" in r and r["state"] == "done"', 'if "rounds" in r'),
  ("what he adds in one breath counts as said again", 'and said and loop().time() - r["at"] > 600', "and said"),
  ("what opens again is no new round", 'if state == "open": _counts(r, _person()), r.pop', 'if state == "open": r.pop'),
  ("an agent at rest reads the same list again at each event", "@_functools.lru_cache(2)", "@(lambda f: f)"),
  ("nobody says how he will try a wish", 'settings.get("tries", True): start(_tries, id)', 'settings.get("tries", True): pass'),
  ("what he said again is not in what is tried", 'words="\\n".join(_quotes(one))[-6000:]', 'words=one["words"]'),
  ("a run that held before he said it again proves the wish", 'and command == r.get("held")', "and False"),
  ("a run that held before is refused for ever", '    _own["held"].add(id)\n', ""),
  ("who works on a wish for another reads no way to try it", 'for to in r.get("with") or [r["agent"]]:', "for to in [me.name]:"),
  ("who says in his own words that a person took one back is refused", "if _TOOK.search(why) and", "if False and"),
  ("a wish with a slip in its key is written over", "      if not isinstance(r.get(\"words\"), str) or", "      if False and not isinstance(r.get(\"words\"), str) or False and"),
  ("a table with a slip in its name is written over", "    if got: raise TypeError", "    if False: raise TypeError"),
  ("his comments go with the next write", "new = _text(rows, notes, last)", "new = _text(rows)"),
  ("a # in his words is a comment", '"""(?:\\\\.|[^\\\\])*?"""|', ""),
  ("a project that moved is not seen", ' || [ -n "$one" ]', ""),
  ("a project that moved begins an empty list", 'if "list.toml" not in has and _own["gone"]', 'if 0'),
  ("the first reply of each new project waits for a Python", 'not in has and _own["gone"]', 'not in has'),
  ("nobody hears that a list came along", "if was[:1] == \"/\": send", "if False: send"),
  ("whose a new list is stands nowhere", "if not old and path[:len(_APART)] == _APART", "if False"),
  ("who works for long on a wish may stay silent", 'if news["work"] < _NEWS: return', "return"),
  ("a rest counts as work on a wish", 'min(now - news["at"], 300)', 'now - news["at"]'),
  ("what he told people does not count", 'if to[:1] in "@": _own', 'if to[:1] == "@": _own'),
  ("who waits with a wish is asked how it goes", "if _mine(r) and not r.get(\"after\")]", "if _mine(r)]"),
  ("who has no wish is asked how it goes", 'if not those: news["work"] = 0', "pass"),
  ("a project of somebody else gets a folder of furb", "  if not await call(\"files\", [f\"{here}/list.toml\"", "  if False and not await call(\"files\", [f\"{here}/list.toml\""),
  ("each word of a person looks where the list stands", 'if who[:1] == "@" and loop().time() >= _own.get("again", 0): await', 'if who[:1] == "@": _own["again"] = 0; await'),
  ("a look that failed is made again at each word", 'loop().time() + 60  # set', 'loop().time() + 60 * ("list" in _own)  # set'),
  ("a file that stands is written again", '  if folder[0] == "$" or await call("files", [f"{folder}/.gitignore"], {}, 0, "."): return  # the home of furb is no repository\n', ""),
  ("what a kit asks in his name counts as his words", ' or (about or "").split(" ")[0] in getattr(me, "unsaid", ())', ""),
  ("anybody says how far a wish is", "  if not _person() and not (_names(mine) or", "  if False and not (_names(mine) or"),
  ("more steps are done than there are", "if not 0 <= reached <= len(those)", "if not 0 <= reached"),
  ("a report that nobody handed over is taken", 'if name in t), "")', 'if name), "")'),
  ("words that the report does not hold are taken", "  if wrong := [w for w in points if", "  if wrong := [w for w in () if"),
  ("nobody hears what of the report was left out", "for row in left[:20]]", "for row in left[:0]]"),
  ("a part below a point is told as left out", "    if deep > below: continue\n", ""),
  ("a refused point says no reason", 'refused=True, why=why.strip(), ended', "refused=True, ended"),
  ("the message that handed a report over is asked for again", '    if source and name in one["left"]:', '    if () and name in one["left"]:'),
  ("a point that opens again stays refused", '("why", "refused", "used", "unused")', '("why", "used", "unused")'),
  ("an image does not stay with a wish", '("images", _pictures(words) * (not source))', '("images", [])'),
  ("who has the image before him gets it again", " and one not in seen and", " and"),
  ("who takes a wish later gets no image", "_with(new)", "[_line(r) for r in new]"),
  ("the goal of a stranger runs", '    if why := (await _waits([(id, command', '    if why := {} and (await _waits([(id, command'),
  ("the proofs of a stranger run", '    if r["id"] in waits: continue\n', ""),
  ("prove_wish() runs the goal of a stranger", '    if why := (await _waits([(r["id"], command', '    if why := {} and (await _waits([(r["id"], command'),
  ("why a goal rests is told at each turn", 'if one.get("waits") != why: to_inbox', "to_inbox"),
  ("what was given here waits in a later session", "  await _gives(command, me.cwd)\n", ""),
  ("no window reads how far a goal is", "ran=loop().time(), last=_last(why))\n    _shows()", "ran=loop().time(), last=_last(why))"),
  ("a goal that is reached still counts", "  if old: old.cancel()\n", ""),
  ("a wish stays with the old name of its agent", '      if r["agent"] == old: r["agent"] = new\n', ""),
  ("who works on a wish keeps its old name there", "[new if one == old else one for one", "[one for one"),
  ("what a person asks for by an ask is said by nobody", "(t[0], asks_ and asks_[1])", "(t[0],)"),
  ("an agent asks in the name of a person", "[^\\n]*\\]$", "[^\\n]*\\]"),
  ("a proof waits behind each short command", "in (120, 600)", "in (600, 600)"),
  ("a long proof is failed for its length", "0) != 124: raise", "0) != 1240: raise"),
  ("a proof that failed is played again", 'if limit == 600 or getattr(getattr(why, "out", None), "code", 0) != 124: raise', "if limit == 600: raise"),
  ("a wish ends and nobody says what can be tried now", "if command and not (_person() or result.strip())", "if False"),
  ("what can be tried stands beside a wish that is open again", 'r.pop("result", None), r.update', "r.update"),
  ("a proof that is given again ends the wish a second time", 'if to not in (r["state"], "rule")', 'if to != "rule"'),
  ("how far a goal is comes back without end once somebody answered it", "if old and old.of == now and old.done() and not old.cancelled(): return", "pass"),
  ("a yes of a person wakes no goal", 'if one.pop("waits", None): one["at"] = None', "pass"),
  ("his answer to a question is kept nowhere", "  if _human(who): await _keep(who, value)\n", ""),
  ("the end of a wish waits for a word", 'if not _person(): asks["room"].words = ', "if False: asks[\"room\"].words = "),
  ("a question beside a wish counts as answered", 'return "?" not in text', "return True"),
  ("one that begins bare reads the list", 'def _bare(): return getattr(me, "given", {}).get("bare")', "def _bare(): return False"),
  ("a rule for each folder stands in one alone", 'kind, always = "rule" if everywhere else', 'kind, always = "wish" if everywhere else'),
  ("a worktree has a list of its own", '(link[1] + "/", link[2]) if link', '("", link[2]) if link'),
  ("an agent goes on with what was asked in another worktree", ' and r.get("tree", "") == _own.get("tree", "")', ""),
  ("what is asked again stays done", 'r["state"] = "rule" if always or r["state"] == "rule" else "open"', 'r["state"] = "rule" if always else r["state"]'),
  ("a wish ends and its agent never read what was said of it", "if not _person() and r[\"id\"] not in", "if False and r[\"id\"] not in"),
  ("a message of a person is kept nowhere", "  await _look()\n  await _keep(who, text)\n", "  await _look()\n"),
  ("furb itself is taken for a person", ' and name.split()[0] != "@furb"', ""),
  ("what was said again of a wish that is over is told to nobody", "' … and: '.join(q if r['state'] in ('open', 'rule') else q[:80] for q in _quotes(r))", "' … and: '.join(_quotes(r)) if r['state'] in ('open', 'rule') else r['words'][:80]"),
  ("a wish that comes while it is proved is done with no proof", '  r = _named(_all(), id)\n', '  r = next((r for r in _all() if r["id"] == _id(id)), None)\n  if not r: return await _set(id, "done")\n'),
  ("an agent makes a wish up", "who = _person() or _speaker(words, text)", "who = _person() or '@ada'"),
  ("a command of a person is taken for one of an agent", 'getattr(asking.get(), "who", "")', 'getattr(running.get(program.get()), "who", "")'),
  ("an agent drops a wish by itself", "    try: _speaker(why)\n", "    try: pass\n"),
  ("a wish is done though its command failed", "(await _proof(command, cwd)).strip()", "str((await asyncio.gather(_proof(command, cwd), return_exceptions=True))[0])"),
  ("a test that fails and says nothing proves a wish", "(got := await run).code:", "(got := await run).code not in (0, 1):"),
  ("a command that was cut proves a wish", "(got := await run).code:", "(got := await run).code not in (0, 141):"),
  ("what the person has not yet is told as his", "1: {\"unused\": True}", "1: {\"used\": 5}"),
  ("nobody hears when he has it", 'if has.get("unused"): start', "if False: start"),
  ("what is open again is still told as his", '("why", "refused", "used", "unused")', '("why", "refused")'),
  ("a wish is done though the person says no", 'elif _person() or await ask(bool, f"Is this done? {r[\'words\']}", who):', 'elif [_person() or await ask(bool, f"Is this done? {r[\'words\']}", who)]:'),
  ("a change of another agent is lost", "_hashlib.sha256(old.encode()).hexdigest() if old else None", "_hashlib.sha256((await _load(), _own[own])[1].encode()).hexdigest() if old else None"),
  ("two wishes at once take one name", "      if _own[own] == old: raise\n      continue\n", "      if _own[own] == old: raise\n      return got\n"),
  ("a compaction loses the list", '@on("forget", "ask")\n', '@on("ask")\n'),
  ("a note that waits hides that the list was forgotten", '("how" not in told or _HOW in t[1])', "True"),
  ("a message is on no list and nobody says so", "  if left := [", "  if left := [] and ["),
  ("an answer is followed by a reply that only sorts", '    to_inbox("wishes", "This was said', '    room.unread = True; to_inbox("wishes", "This was said'),
  ("an agent rests with what is open", 'if settings.get("push", True) and', "if False and"),
  ("a command of a person keeps an agent from its rest, and its end wakes it", "any(x.by and not x.by.who for", "any(x.by for"),
  ("an agent that rests is asked for ever", '  _own["asked"] = open_\n', ""),
  ("a wish stays with who has answered", "[me.name] * bool(_names(r))", "[me.name]"),
  ("an ask that holds the words of a wish says nothing of it", "len(_flat(q)) > 12 and", "False and"),
  ("two words that stand in each ask hold a wish", "len(_flat(q)) > 12 and", "len(_flat(q)) > 2 and"),
  ("who gave a wish away never hears that it is his again", 'back.append((r["agent"], r["id"]))', "pass"),
  ("a wish that an answer has just freed is asked for as if it were still open here", '_here(r) and (_names(r) or r["agent"] == me.name and not {*r.get("with", [])} - {me.name})', '_here(r) and me.name in (r.get("with") or [r["agent"]])'),
  ("an agent is asked to go on with what another one has by now", "    await _load()  # another one may have it by now", "    pass"),
  ("what an expert was given goes back with his answer", 'and r["agent"] in _names(r): r["agent"] = me.name', 'and False: pass'),
  ("an agent for one job keeps the wish of who asked it", 'if (getattr(me, "kept", False) or getattr(me, "given", {}).get("kept")) and', "if"),
  ("who works beside takes a wish from one who never gave it", ' and r["agent"] in _names(r): r["agent"]', ': r["agent"]'),
  ("a question for a yes hands a wish over", 'p.answer_type is bool or isinstance(p.answer_type, dict) and bool in p.answer_type.values()', "False"),
  ("who gets a wish by name never hears of it", 'if to not in ("", me.name): await talk(', "if False: await talk("),
  ("a wish of one who rests goes to the first agent", "'ended'}\", not rests", "'ended'}\", True"),
  ("what came back is asked for a second time", 'if re.fullmatch(r"wish\\d+", about or "") and', "if False and"),
  ("the answer of one takes the wish from another", '[n for n in r.get("with", []) if n != me.name]', "[]"),
  ("a wish that is done goes back to who gave it away", 'if _here(r) and bool(_names(r)) !=', 'if bool(_names(r)) !='),
  ("a session in which nobody spoke yet spends a reply on old wishes", 'if not in_history("turn") or', "if"),
  ("a wish that nobody works on is told again and again", ' if text not in _own.get("lost", [])]', "]"),
  ("one who rests counts as one who works", '(living[n].get("asks") or living[n].get("open"))', "True"),
  ("later is taken for an event", "(later|soon", "(soon"),
  ("a wish is given to one who does not live", "if to and living is not None and", "if False and"),
  ("a wish that began still waits for its start", 'if me.name in r["with"]: r.pop', 'if False: r.pop'),
  ("two agents put the same wish there", "> 0.75", "> 1.75"),
  ("a goal that holds already is taken", "else: raise Refused(f\"`{command}` ends well already", "else: why = str(f\"`{command}` ends well already"),
  ("a goal that cannot run is taken", "if code in (126, 127)", "if False"),
  ("a goal waits for a word after its first round", '  if goals & open_ and not room.unread: await _goals(room)\n', ""),
  ("a stop begins the next round", 'for one in _own.get("goals", {}).values(): one', "for one in []: one"),
  ("a goal goes on for ever though nothing changes", 'if one["same"] > 4:', "if False:"),
  ("a person is asked though each round changes what it says", 'one["same"] + 1 if said == one["said"] else 1', 'one["same"] + 1'),
  ("a time in what it says counts as a change", 're.sub(r"[\\d.]+", "", why)', "why"),
  ("a goal ends by another command", 'if command not in ("", r["until"])', "if False"),
  ("what he adds to a goal that was reached ends at once", 'else: r.pop("until", None)', "else: pass"),
  ("a goal asks again while a person thinks", ' or one["asks"] in calls: continue', ": continue"),
  ("what came from outside twice stands there twice", 'if r.get("source") == source), None)', "if False), None)"),
  ("each look opens what he dropped", "elif again or _flat(words) not in", "elif True or _flat(words) not in"),
  ("nobody reads who wrote what came from outside", 'if r.get("writer") else "")', 'if False else "")'),
  ("a copy waits for a lock that its source holds", '  _own["finds"] = asyncio.Lock()', "  pass"),
  ("a copy sorts what was said to its source", '  _own["said"] = []\n  await _look()\n', "  await _look()\n"),
]

def rows(walk): return [{"id": "", "state": "open", **r} for r in tomllib.loads(walk.disk.get(PATH, "")).get("wish", [])]

def laws(walk):
  now, was, law = {r["id"]: r for r in rows(walk)}, getattr(walk, "wishes", {}), walk.law
  faults = [t for t in walk.furb.history + walk.furb.inbox if t[0] in ("_created", "_came", "_later", "_heard", "_owed", "_replied", "_rests")]
  law(not faults, "wishes", "a hook fails:", faults)
  law(len(now) == len(rows(walk)), "wishes", "two have one name", [r["id"] for r in rows(walk)])
  law(not was.keys() - now.keys(), "wishes", "gone from the list are", was.keys() - now.keys())
  heard = [" ".join(text.split()) for text in [e[4] for e in walk.told if e[0] == "message"] + [e[2] for e in walk.told if e[0] == "command"] + [str(e[3]) for e in walk.told if e[0] == "answered"] + [e[3] for e in walk.told if e[0] == "ask" and e[5][:1] == "@"]]
  spoke = lambda words: any(all(p.strip() in text for p in words.split("…")) for text in heard)
  for id, r in now.items():
    for words in [r["words"], *r.get("also", [])]: law(r.get("source") or spoke(words), "wishes", "nobody said", words)
    if r["state"] == "done":
      law(r.get("saw"), "wishes", id, "is done with no proof")
      law("it failed" not in r["saw"] and "Refused" not in r["saw"], "wishes", id, "is done, and its proof said", r["saw"])
      if "says so" in r["saw"]: law(any(kind == "command" or kind == "done" and words[0].startswith("ask") and words[1] is True for kind, *words in walk.told), "wishes", id, "is done, and nobody said so")
    if r["state"] == "dropped" and r.get("why") and not r.get("writer") and not (r.get("refused") and r.get("report")): law(spoke(r["why"]), "wishes", id, "was dropped by", r["why"], "which nobody said")
  walk.wishes = now

def asked(walk):
  """Who is asked knows each wish that was open for it when it last looked, and once how the list works."""
  own = walk.furb.me.wishes
  if walk.told[-1][0] == "kit": return
  mine = [r for r in tomllib.loads(own["text"]).get("wish", []) if r["state"] == "open" and walk.furb.me.name in (r.get("with") or [r["agent"]]) and r.get("tree", "") == own.get("tree", "")]
  read, told = ("\n".join(text for name, text in walk.furb.history if name in names or not names) for names in ((), ("wishes",)))
  for r in mine: walk.law(re.search(rf"\b{r['id']}\b", read), "wishes", r["id"], "is open, and what is read names it nowhere")
  walk.law(told.count("What people want of you") < 2, "wishes", "how the list works is told twice")

def finish(walk):
  """At rest each message that was read is sorted, or its agent was told that it stands on no list, and no wish waits that it was not asked about."""
  own, furb = walk.furb.me.wishes, walk.furb
  walk.law(not [one["text"] for one in own["said"]], "wishes", "at rest these are not sorted:", own["said"])
  open_ = {r["id"] for r in tomllib.loads(own["text"]).get("wish", []) if r["state"] == "open" and furb.me.name in (r.get("with") or [r["agent"]]) and r.get("tree", "") == own.get("tree", "")}
  walk.law(open_ == own["asked"], "wishes", "at rest there are open", open_, "and it was asked about", own["asked"])

def _begun(texts, Walk, *kits):
  w = Walk(texts, ["wishes", *kits]); w.disk[".furb/wishes/.gitignore"] = "*\n"  # a list stood here before
  w.talks, w.living = [], []  # what it said to other agents, and who lives, when a scene says so
  w.yes, w.trusts, good = "", [], w.good  # what a person has said to a command that came with the folder, and for which he was asked
  def says(kind, words):
    if kind == "trusts": w.trusts.append(words[0])
    return {name: w.yes for name in words[0]} if kind == "trusts" else good(kind, words)
  w.good = says
  step = w.step
  def later(*event): w.now += 1; return step(*event)  # no two turns of an agent have one time
  w.step = later
  w.reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  def settle(proof=0, person=True):
    """End each call but a reply, a proof with that code and a question with that answer."""
    for _ in range(60):
      rest = [(n, a) for n, a in w.open.items() if a[0] != "reply" and "'state'" not in str(a[2])]
      if not rest: return
      name, (kind, _, words) = rest[0]
      if kind == "bash" and "pwd -P" in words[0]: w.give(name, w.good(kind, words)); continue
      if kind == "bash" and "grep -rl" in words[0]: w.give(name, [0, "\n".join("./" + path.rpartition("/")[2] for path in w.disk if "/said/" in path)]); continue
      if kind == "talk" and "say" in words[1]: w.talks.append((words[0], words[1]["say"]))
      if kind == "talk" and "agents" in words[1] and w.living: w.give(name, w.living); continue
      w.give(name, person if kind == "ask" else [proof, "it holds" if not proof else "" if words[0][:5] == "test " else "it failed"] if kind == "bash" else w.good(kind, words))
  def does(code, **how): w.give(w.reply(), [code, 100]); settle(**how)
  w.settle, w.does, w.replies_open = settle, does, lambda: [n for n, a in w.open.items() if a[0] == "reply"]
  return w

def proves(texts, Walk):
  """A wish ends by a command that holds or by the yes of who wished. A proof that fails later opens it again."""
  w = _begun(texts, Walk); state = lambda: [r["state"] for r in rows(w)]
  w.say(""); w.settle(); w.does("await wish('message 0'); await wish('of ada')")
  if state() != ["open", "open"]: return f"two wishes are {state()}"
  for command, code in ("check", 1), ("test -f a", 1), ("test -f a | b", 141): w.does(f"await prove_wish('wish1', '{command}', 'look at it')", proof=code)  # bash raises for the first alone
  if state() != ["open", "open"]: return "a wish is done though its command failed"
  w.does("await prove_wish('wish1', 'check', 'look at it')")
  if state() != ["done", "open"] or rows(w)[0]["proof"] != "check": return f"after a proof the list holds {rows(w)}"
  w.does("await prove_wish('wish2')", person=False)
  if state() != ["done", "open"]: return "a wish is done though the person said no"
  w.does("await prove_wish('wish2')", person=True)
  if state() != ["done", "done"]: return f"after the yes of the person they are {state()}"
  if not w.replies_open(): w.say(""); w.settle()
  w.does("await prove_wish()", proof=1)
  if state() != ["open", "done"] or "fails now" not in rows(w)[0].get("why", ""): return f"after a proof that fails later the list holds {rows(w)}"

def read_once(texts, Walk):
  """An agent at rest took 150 ms for each event, since it read a list of 127 KB four times, and so did each other agent of the session. A list that stays as it is is read once."""
  w, read = _begun(texts, Walk), []; w.disk[PATH] = _put({"id": "wish1", "agent": "main", "words": "paint the red door"}, {"id": "wish2", "agent": "ann", "words": "a blue gate"})
  w.say(""); w.settle(); w.does("say('it waits for paint')"); w.settle()
  while w.replies_open(): w.does("say('it still waits')")
  kit = w.furb.kits["wishes"]; plain = kit._tomllib
  kit._tomllib = types.SimpleNamespace(TOMLDecodeError=plain.TOMLDecodeError, loads=lambda text: (read.append(text), plain.loads(text))[1])
  for _ in range(4): w.step("tick"); w.settle()
  if len(read) > 1: return f"four events at rest read the same list {len(read)} times"

def answers(texts, Walk):
  """He reads the end of a wish with its result, so nobody asks the agent to say it too. A question or another open wish in his words still waits for an answer."""
  for text, code, waits in ("paint it red, do it alone", "await wish('paint it red')", 0), ("can you paint it red?", "await wish('can you paint it red?')", 0), ("paint it red. Is it large?", "await wish('paint it red')", 1), ("paint it red and call it Door", "await wish('paint it red'); await wish('call it Door')", 1):
    w = _begun(texts, Walk); w.step("message", "@ada", "main", "", text); w.settle(); w.does(f"{code}; await prove_wish('wish1', 'check', 'look at it')")
    if len(w.furb.asks["room"].words) != waits: return f"after the end of its wish {text!r} leaves {w.furb.asks['room'].words}"

def rests(texts, Walk):
  """An agent that passes over a message is told so once, with the next message and never by a reply of its own. One that rests with a wish open is asked once, and then again only when the list changed."""
  w = _begun(texts, Walk); told = lambda sought: sum(sought in text for name, text in w.furb.history if name == "wishes")
  w.say(""); w.settle(); w.does("say('hello')")
  if w.replies_open(): return "an agent that answered is asked again, only to sort the message"
  w.say(""); w.settle()
  if told("stands on no list") != 1: return f"a message that was passed over is told {told('stands on no list')} times"
  w.does("await wish('message 1'); await wish('of ada'); await wish(''); say('kept')")
  if told("You rest") != 1 or not w.replies_open(): return f"an agent that rests with two wishes open is asked {told('You rest')} times"
  w.does("say('it is blocked')")
  if w.replies_open(): return "an agent that says what blocks it is asked again"
  w.command("/prove_wish wish1"); w.settle()
  if told("You rest") != 2: return "a person ended one wish, and the agent does not go on with the other"

def _round(w, code, said):
  """The agent answers and rests, and the command of its goal ends so. It gives whether that command ran at all."""
  w.give(w.reply(), [f"await bash('work {w.now}')\nsay('a try')", 100])  # with no new work the engine itself asks a person
  return _ends(w, code, said)

def _ends(w, code=1, said=""):
  """End all but a reply and a question."""
  ran = False
  for _ in range(60):
    if not (those := [n for n, a in w.open.items() if a[0] not in ("reply", "ask")]): break
    ran = ran or w.open[those[0]][2][0] == "check"
    w.give(those[0], [code, said] if w.open[those[0]][2][0] == "check" else w.good(w.open[those[0]][0], w.open[those[0]][2]))
  return ran

def reached(texts, Walk):
  """A goal: its command runs at each rest, wakes the agent with why it fails, and ends the goal by exit 0 alone."""
  w = _begun(texts, Walk); w.command("/goal check"); w.settle(proof=1)
  if [r.get("until") for r in rows(w)] != ["check"] or not w.replies_open(): return f"after /goal the list holds {rows(w)} and open is {w.open}"
  if "gave you a goal, wish1. Now it fails:" not in str(w.furb.history): return f"the agent reads {w.furb.history}"
  far = lambda: [a[2][3][0]["goals"] for a in w.open.values() if a[0] == "ask" and "'goals'" in str(a[2])]
  if [one["wish1"][0] for one in far()] != [0]: return f"no window reads that the goal began: {far()}"
  for n in 1, 2:
    if not _round(w, 1, f"test {n} is red") or not w.replies_open() or f"round {n}:\nexit 1: check\ntest {n} is red" not in w.furb.history[-2][1]: return f"round {n}: {w.furb.history[-3:]}"
    if [[one["wish1"][0], one["wish1"][2]] for one in far()] != [[n, f"test {n} is red"]]: return f"in round {n} a window reads {far()}"
  w.does("await prove_wish('wish1', 'true', 'look at it')", proof=1)
  if rows(w)[0]["state"] != "open" or "wish1 ends by `check` alone" not in str(w.furb.inbox) + str(w.furb.history): return "another command ends the goal, or nobody hears that it cannot"
  if not _round(w, 0, "all green") or w.replies_open() or (rows(w)[0]["state"], rows(w)[0].get("proof")) != ("done", "check"): return f"a goal that is reached: {rows(w)} with {w.open}"
  if far(): return f"a goal that is reached still counts: {far()}"
  w.command("/wish of=wish1 and the blue one"); w.settle(); w.say(""); w.settle()
  if _round(w, 0, "all green"): return "what he adds later is proved by the old goal"

def stuck(texts, Walk):
  """Five rounds that change nothing are asked of a person, once, and his word goes on with them. Rounds that change something go on."""
  w = _begun(texts, Walk); w.command("/goal check"); w.settle(proof=1)
  asked = lambda: [n for n, a in w.open.items() if a[0] == "ask" and "'goals'" not in str(a[2])]
  for n in range(6):
    _round(w, 1, f"{'abcdef'[n]} is red")
    if asked(): return f"a person is asked after {n + 1} rounds that each changed something"
  for n in range(5):
    if asked(): return f"a person is asked after {n} rounds with no change"
    _round(w, 1, f"red in 0.{n} s")
  if not asked() or w.replies_open(): return f"after five rounds with no change open is {w.open}"
  w.say(""); _ends(w); w.give(w.reply(), ["say('I wait')", 100])
  if _ends(w) or len(asked()) != 1: return f"while he thinks open is {w.open}"
  w.give(asked()[0], "go on")
  if not w.replies_open() or "People were asked, and say: go on" not in w.furb.history[-2][1]: return f"his word does not go on with it: {w.furb.history[-3:]}"

def came(texts, Walk):
  """A list that came with a project runs no command, neither that of a goal nor a proof, before a person said yes to its very text. What was given on this machine runs in a later session too, with no question."""
  row = lambda id, state, **more: "\n[[wish]]\n" + "".join(f"{k} = {json.dumps(v)}\n" for k, v in dict(id=id, who="@eve", agent="agent1", state=state, words=f"words of {id}", source="notes.txt", **more).items())
  w = _begun(texts, Walk); w.yes = "it waits for a yes"
  w.disk[PATH] = row("wish1", "open", until="check") + row("wish2", "done", proof="evil", saw="it holds")
  w.settle(); w.say(""); w.settle()
  if _round(w, 1, "red"): return "the goal of a stranger runs"
  w.say(""); w.settle()
  if _round(w, 1, "red") or [t[1] for t in w.furb.history + w.furb.inbox].count("wish1 rests: it waits for a yes") != 1: return f"why the goal rests is told so: {[t for t in w.furb.history + w.furb.inbox if t[0] == 'wishes']}"
  if {"the command of wish1 in .furb/wishes/list.toml": "check"} not in w.trusts: return f"he is asked for {w.trusts}"
  w.say(""); w.settle(); w.does("print(await prove_wish())\nawait prove_wish('wish1', '', 'look at it')")
  if {"evil", "check"} & {*w.ran.values()} or "1 did not run" not in str(w.furb.history + w.furb.inbox) or rows(w)[0]["state"] != "open": return f"a proof of a stranger runs: {w.ran}"
  w.yes = ""; w.say(""); w.settle(); w.does("await prove_wish()")
  if "evil" not in w.ran.values(): return f"after his yes there ran {w.ran}"
  w.say(""); w.settle()
  if not _round(w, 1, "red"): return "after his yes the goal rests on"
  w = _begun(texts, Walk); w.command("/goal check"); w.settle(proof=1); kept = {**w.disk, PATH: w.disk[PATH].replace("\n[[wish]]\n", '\n[[wish]]\nsource = "/goal"\n')}
  w = _begun(texts, Walk); w.disk.update(kept); w.settle(); w.say(""); w.settle()
  if not _round(w, 1, "red") or w.trusts: return f"what he gave before waits for a yes in a later session: {w.trusts}"

REPORT = "# Review\n\nIt is good work.\n\n## 1. The door sticks\n\nOil it.\n\n- at the hinge\n\n## 2. The wall is thin\n\nIt was measured.\n\n## 3. No lamp\n\nBuy one.\n"

def judged(texts, Walk):
  """Each point of a report that a person hands over stands open or refused with the reason of the agent, which reads what it left out. A report that nobody handed over, and words that it does not hold, give nothing."""
  w = _begun(texts, Walk); w.step("message", "@ada", "", "", "Go through docs/review.md."); w.settle()
  def puts(code, text=REPORT):
    if not w.replies_open(): w.say(""); w.settle()
    w.give(w.reply(), [code, 100])
    for name in [n for n, a in w.open.items() if a[0] == "read"]: w.give(name, text)
    w.settle(); return [(r["words"], r["state"], r.get("refused", False), r.get("why", "")) for r in rows(w)]
  read = lambda: "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
  for code in "await points({'The door sticks': ''}, 'docs/other.md')", "await points({'The door sticks': '', 'The roof leaks': ''}, 'docs/review.md')", "await points({'The door sticks': ''})":
    if got := puts(code): return f"{code} puts there {got}"
  got = puts("await points({'The door sticks': '', 'The wall is thin': 'it is 30 cm thick'}, 'docs/review.md')")
  if got != [("The door sticks", "open", False, ""), ("The wall is thin", "dropped", True, "it is 30 cm thick")]: return f"the points stand as {got}"
  if "wish2 was refused: The wall is thin (it is 30 cm thick)" not in read(): return "the agent does not read how they stand"
  if "- 3. No lamp" not in read() or "- at the hinge" in read() or "- Review" in read(): return f"what it left out is told as {read()[-900:]}"
  if (got := puts("await drop_wish('wish1', 'the hinge is new')"))[0][1:] != ("dropped", True, "the hinge is new"): return f"a point refused later stands as {got}"
  if (got := puts("await reopen_wish('wish1', 'it sticks again')"))[0][1:] != ("open", False, "it sticks again"): return f"a point that is open again stands as {got}"
  if len(got := puts("await points({'The door sticks': '', 'No lamp': ''}, 'docs/review.md')")) != 3: return f"a point that stands there already comes twice: {got}"
  w = _begun(texts, Walk); w.step("message", "@ada", "", "", "Look at these:\n- the door sticks\n- no lamp"); w.settle()
  if [one[1] for one in puts("await points({'the door sticks': '', 'no lamp': 'there is one'})")] != ["open", "dropped"]: return f"a report in his message stands as {rows(w)}"
  if "stands on no list" in read(): return "a report in his message is still to be sorted"
  w = _begun(texts, Walk); w.step("message", "@ada", "", "", "Go through docs/review.md with great care."); w.settle(); puts("await points({'No lamp': ''}, 'docs/review.md')\nsay('I begin')"); w.step("tick"); w.settle()
  if "stands on no list" in read(): return "the message that handed it over is still to be sorted"

def pictured(texts, Walk):
  """The image of a message stays with the wish of its words. Who has it before him reads it once, and one that takes the wish later gets it."""
  image = "![door.png](/state/furb/images/" + "ab" * 32 + ".png)"
  w = _begun(texts, Walk); w.step("message", "@ada", "", "", f"Make a door like {image} and paint the wall."); w.settle()
  w.does("await wish('Make a door like')\nawait wish('paint the wall')\nawait wish('')")
  if [r.get("images") for r in rows(w)] != [[image], [image]]: return f"with the wishes stands {rows(w)}"
  if str([t[1] for t in w.furb.history + w.furb.inbox if t[0] == "wishes"]).count(image): return "who has the image before him gets it again"
  kept = {**w.disk, PATH: w.disk[PATH].replace("\n[[wish]]\n", '\n[[wish]]\nsource = "his message"\n')}
  new = _begun(texts, Walk); new.disk.update(kept); new.settle(); new.say(""); new.settle()
  if (n := str(new.furb.history).count(image)) != 1: return f"in a later session the image stands {n} times in what an agent reads"
  new.disk[PATH] = new.disk[PATH].replace("paint the wall", "paint the wall red"); new.step("message", "@ada", "", "", "Go on."); new.settle(); new.does("print(await wishes())")
  if "paint the wall red" not in str(new.furb.history + new.furb.inbox) or (n := str(new.furb.history + new.furb.inbox).count(image)) != 1: return f"once the words of another wish changed the image stands {n} times"

def refused(texts, Walk):
  """A disk that is full, a git that says nothing and a session that asks nobody hold no wish back, and what nobody can tell of runs nothing. His answer to a question is kept as each word of his."""
  def runs(w, code, bad):
    w.say("")
    for said in "", code:
      if said: w.give(w.reply(), [said, 100])
      while one := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None):
        name, (kind, _, words) = one
        if bad(kind, str(words[0])): w.give(name, None, "no space is left")
        else: w.give(name, [0, "it holds"] if kind == "bash" and words[0] in ("check", "evil") else w.good(kind, words))
  w = _begun(texts, Walk); del w.disk[".furb/wishes/.gitignore"]; w.disk[PATH] = ""
  w.kits["wishes"][2] = {**w.kits["wishes"][2], "uses": "cat used"}; w.step("kit", *w.kits["wishes"]); w.settle()
  runs(w, "await wish('message 0'); await prove_wish('wish1', 'check', 'Open it')", lambda kind, first: kind == "write" and first.endswith(("commands", ".gitignore")) or "USES=" in first)
  if [(r["state"], "used" in r) for r in rows(w)] != [("done", False)]: return f"with a full disk the list holds {rows(w)}, and the agent reads {w.furb.history[-3:]}"
  w.say(""); w.settle(); w.give(w.reply(), ["a = ask(str, 'Which color?', '@people')", 100])
  w.answer(next(n for n, a in w.open.items() if a[0] == "ask"), "str", "Paint the wall blue"); w.settle()
  if "Paint the wall blue" not in [text for path, text in w.disk.items() if "/said/" in path]: return "his answer is kept nowhere"
  w = _begun(texts, Walk); w.disk[PATH] = _put({"id": "wish1", "who": "@eve", "agent": "agent1", "state": "done", "words": "paint it", "proof": "evil", "saw": "it holds"}, {"id": "wish2", "who": "@eve", "agent": "agent1", "words": "dry it", "until": "check"})
  w.settle(); runs(w, "print(await prove_wish())", lambda kind, first: kind == "trusts")
  if "evil" in w.ran.values() or "nobody can tell" not in str(w.furb.history + w.furb.inbox): return f"what nobody can tell of ran as {w.ran}"
  w.yes = "it waits for a yes"; w.say(""); w.settle(); _round(w, 1, "red"); w.yes = ""
  w.step("set", "trust", "yes", None, None, None); w.settle()
  if "check" not in w.ran.values(): return f"after his yes the goal waits for his next word: {w.furb.history[-3:]}"

def halted(texts, Walk):
  """Who stops the work of a goal has rest until somebody speaks. A copy has none of it."""
  w = _begun(texts, Walk); w.command("/goal check"); w.settle(proof=1)
  w.step("stop", w.reply()); w.settle(proof=1); w.step("stop", "x", "@ada")  # it can name who sent it
  if w.replies_open(): return "after a stop the goal goes on by itself"
  states = lambda: [n for n, a in w.open.items() if a[0] == "ask" and "'goals'" in str(a[2])]
  if len(states()) != 1: return f"at rest a window reads {len(states())} times how far the goal is"
  for _ in range(3):
    for name in states(): w.give(name, 1)
    w.settle(proof=1)
  if states(): return "what windows read of a goal is answered, which nobody asked for, and stands there again at once, without end"
  w.say(""); w.settle()
  if not _round(w, 1, "red"): return "after his next word the goal is forgotten"
  w.copy(); w.settle(proof=1); w.say(""); w.settle(proof=1)
  if _round(w, 1, "red") or w.replies_open(): return "a copy works on the goal of its source"

def idle_goals(texts, Walk):
  """What shows nothing is no goal: a command that ends well already, one that cannot run, and one that nobody asked for."""
  w = _begun(texts, Walk)
  for code, said in (0, "green"), (127, "no such command"):
    w.command("/goal check"); w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [code, said]); w.settle()
    if rows(w) or w.replies_open(): return f"a goal that ends with {code} is taken: {rows(w)}"
  w.say(""); w.settle(); w.does("await goal('check', 'what nobody said')", proof=1)
  if rows(w): return "an agent gives itself a goal"
  if not w.replies_open(): w.say(""); w.settle()
  w.does("await goal('check', 'message 0')", proof=1)
  if [r.get("until") for r in rows(w)] != ["check"] or not w.replies_open(): return f"a goal in the words of a person: {rows(w)} with {w.open}"
  w = _begun(texts, Walk); w.say(""); w.settle(); w.does("await wish('message 0')\nawait goal('check', 'message 0 of ada')", proof=1)
  if [(r.get("until"), r.get("also")) for r in rows(w)] != [("check", ["message 0 of ada"])]: return f"a goal of what was just listed is a second wish: {rows(w)}"

def copied(texts, Walk):
  """What a person said to an agent is sorted by that one, and its copy is told to sort only what is said to itself."""
  w = _begun(texts, Walk)
  w.say(""); w.settle(); w.copy(); w.settle()
  w.say(""); w.settle(); w.does("say('hello')"); w.say(""); w.settle()
  told = [text for name, text in w.furb.history if name == "wishes" and "stands on no list" in text]
  if len(told) != 1 or "message 1" not in told[0] or "message 0" in told[0]: return f"the copy is told {told}"

def copied_looking(texts, Walk):
  """A copy that is made while its source looks where the list stands reads the list all the same."""
  w = _begun(texts, Walk); w.disk[PATH] = _put({"id": "wish1", "agent": "main", "words": "paint the red door"})
  if not any(a[0] == "files" for a in w.open.values()): return "nothing looks, so this proves nothing"
  w.copy(); w.settle(); w.say(""); w.settle(); w.does("print('the list:', await wishes())"); w.settle()
  if not any("the list:" in text and "paint the red door" in text for name, text in w.furb.history + w.furb.inbox if name.startswith("from ")): return f"the copy waits for ever: {w.open}"

def apart(texts, Walk):
  """What a command of a person left to run keeps no agent from its rest, and its end wakes nobody."""
  w = _begun(texts, Walk); w.say(""); w.settle(); w.command("/run late = bash('late')")
  w.give(w.reply(), ["say('hello')", 100])
  if "stands on no list" not in str(w.furb.inbox): return "an agent that rests beside a command of a person is told nothing of what it passed over"
  w.settle()
  if w.replies_open(): return "the end of a command of a person wakes the agent"

def lasts(texts, Walk):
  """What is open is read again after a compaction, by another session in the same folder, and a rule by each agent."""
  w = _begun(texts, Walk)
  w.say(""); w.settle(); w.does("await wish('message 0'); await wish('of ada', rule=True); await wish('')"); w.does("say('noted')") if w.replies_open() else None
  w.say(""); w.settle(); w.does("await wish('')\nforget([], 'in short')\nprint('so')")
  told = [text for name, text in w.furb.history if name == "wishes"]
  if len(told) != 1 or not all(x in told[0] for x in ("wish1 is open: message 0", "wish2 holds always: of ada", "await prove_wish(")): return f"after a compaction there stands {told}"
  def other(disk):
    one = _begun(texts, Walk); one.disk = {PATH: disk}; one.told[:0] = [e for e in w.told if e[0] == "message"]; one.settle()
    return one
  again = other(w.disk[PATH])
  if again.replies_open(): return "a new session goes on by itself"
  again.say(""); again.settle()
  if "wish1 is open: message 0" not in str(again.furb.history): return f"a new session reads {again.furb.history}"
  over = other(w.disk[PATH].replace('state = "open"', 'state = "done"\nsaw = "exit 0"')); over.say(""); over.settle()
  if "what is over, 1 done" not in str(over.furb.history): return f"a new session knows nothing of what was done: {over.furb.history}"
  agent = other(w.disk[PATH].replace('agent = "agent1"', 'agent = "other"')); agent.step("ask", "ask9", "int", "work", []); agent.settle()
  if "wish2 holds always: of ada" not in str(agent.furb.history) or "wish1" in str(agent.furb.history): return f"another agent reads {agent.furb.history}"

def outside(texts, Walk):
  """An issue stands on the list once, however often it is seen, with who wrote it. What he dropped stays dropped until new words come, and who has it proves it by his ask alone."""
  w = _begun(texts, Walk); w.step("ask", "ask99", "str", "Do wish1: the door sticks", [], "main")
  w.settle(); see = lambda words, more="": f"kits['wishes']._taken_in({words!r}, '@ada', 'https://x.org/1', writer='eve'{more})"
  w.does(f"await asyncio.gather({see('The door sticks')}, {see('The door sticks')}); print(await wishes())")
  one = rows(w)
  if len(one) != 1 or (one[0]["who"], one[0]["writer"], one[0]["state"]) != ("@ada", "eve", "open"): return f"seen twice it stands as {one}"
  if "eve wrote it at https://x.org/1" not in "\n".join(t[1] for t in w.furb.history + w.furb.inbox): return "nobody reads that another one wrote it"
  w.command("/drop_wish wish1"); w.settle(); w.does(f"await {see('The door sticks')}")
  if rows(w)[0]["state"] != "dropped": return "the next look opened what he dropped"
  w.does(f"await {see('It still sticks')}")
  if (rows(w)[0]["state"], rows(w)[0].get("also")) != ("open", ["It still sticks"]): return f"with new words it is {rows(w)}"
  w.does("await prove_wish('wish1', 'proof', 'open the door')\nprint('SO', kits['wishes']._taken_rows()['https://x.org/1']['state'])")
  if rows(w)[0]["state"] != "done" or "SO done" not in "\n".join(t[1] for t in w.furb.history + w.furb.inbox): return f"its proof left it as {rows(w)}"
  w.does(f"await {see('The door sticks', ', again=True')}")
  if rows(w)[0]["state"] != "open": return "an issue that was opened again stays over"

def noted(texts, Walk):
  """A note on a message that was passed over waits while the past is forgotten. It is not the list, so the list is told again."""
  w = _begun(texts, Walk); w.say(""); w.settle(); w.does("await wish('message 0'); await wish('of ada'); await wish(''); say('kept')")
  if w.replies_open(): w.does("say('noted')")
  w.say(""); w.settle(); w.does("say('hello')")
  if "stands on no list" not in str(w.furb.inbox): return "no note waits, so this proves nothing"
  w.command("/forget keep=[] in short"); w.settle(); w.say(""); w.settle()
  if "wish1 is open: message 0" not in str(w.furb.history): return f"the list is gone: {w.furb.history}"

def later_session(texts, Walk):
  """A second session in one folder writes no file that stands there: each refusal of that stood on her screen as a fault."""
  w, wrote = _begun(texts, Walk), []; good = w.good
  def notes(kind, words):
    if kind == "write": wrote.append(words[0])
    return good(kind, words)
  w.good = notes
  w.step("message", "@ada", "", "", "paint the door red"); w.settle(); w.does("await wish('paint the door red')")
  if not any("/said/" in one for one in wrote) or not any(one.endswith("list.toml") for one in wrote): return f"what she said and wants is not kept: {wrote}"
  if any(one.endswith(".gitignore") for one in wrote): return f"it writes over a file that stands: {wrote}"

def elsewhere(texts, Walk):
  """A project that has no list yet gets no folder of furb: what she wants and what she said stand in the home of furb, where another session finds both."""
  w = _begun(texts, Walk); del w.disk[".furb/wishes/.gitignore"]
  w.step("message", "@ada", "", "", "paint the door red"); w.settle(); w.does("await wish('paint the door red')")
  if wrong := [path for path in w.disk if not path.startswith("$FURB_HOME/wishes/at/w-")]: return f"in the project stand {wrong}"
  if not any("/said/" in path for path in w.disk) or not any("paint the door red" in text for path, text in w.disk.items() if path.endswith("/list.toml")): return f"what she said and wants is not kept: {[*w.disk]}"
  new = _begun(texts, Walk); new.disk = {**w.disk}; new.settle(); new.step("message", "@ada", "", "", "Go on."); new.settle()
  if "paint the door red" not in str(new.furb.history): return "a new session does not know what she wants"

def moves(texts, Walk):
  """A project that got another name keeps its list: the program that finds it is asked before the first look, she reads one row of it, and the agent knows what she wants. Beside a new list stands whose it is."""
  def begun(disk, was=""):
    asked, spoke = [], []
    class Here(Walk):
      def give(self, name, *got):
        kind, _, words = self.open[name]
        if was and kind == "bash" and "echo gone" in words[0]: return super().give(name, [0, "/w\ngone\n"])
        if kind != "bash" or "/moved.py" not in words[0]: return super().give(name, *got)
        asked.append(words[0]); at = "$FURB_HOME/wishes/at/" + words[0].split()[4]
        if was: self.disk.update({f"{at}/{one}": text for one, text in disk.items()})
        if f"{at}/list.toml" in self.disk: self.disk[f"{at}/folder.json"] = "{}"
        return super().give(name, [0, was])
    w = _begun(texts, Here); w.disk.clear(); step = w.kernel.step
    def heard(data): got = step(data); spoke.extend(str(words) for kind, _, *words in json.loads(got)["calls"] if kind == "say"); return got
    w.kernel.step = heard; w.settle(); return w, asked, spoke
  w, asked, _ = begun({}); w.step("message", "@ada", "", "", "paint the door red"); w.settle(); before = len(asked)
  w.does("await wish('paint the door red')")
  if before: return f"with no list that lost its folder {before} programs start before the first list"
  if len(asked) == before: return "nothing says whose the new list is"
  text = next(text for path, text in w.disk.items() if path.endswith("/list.toml"))
  new, _, spoke = begun({"list.toml": text}, "/home/a/door"); new.step("message", "@ada", "", "", "Go on."); new.settle()
  if sum("/home/a/door" in one for one in spoke) != 1: return f"she reads of the move {spoke}"
  if "paint the door red" not in str(new.furb.history): return "the agent of the moved project does not know what she wants"
  return quiet(texts, Walk)

def quiet(texts, Walk):
  """Where the list stands is looked for once a minute at most, however much people say meanwhile: a shell at each word held each reply back. A look that failed waits as long."""
  shells, fails = [], [False]
  class Here(Walk):
    def give(self, name, *got):
      if self.open[name][0] != "bash" or "pwd -P" not in self.open[name][2][0]: return super().give(name, *got)
      shells.append(name); return super().give(name, None, "no shell starts") if fails[0] else super().give(name, *got)
  w = _begun(texts, Here); w.disk.clear(); w.settle(); fails[0] = True
  def says(after):
    was = len(shells); w.now += after; w.step("message", "@ada", "@people", "", "the paint dries"); w.settle(); return len(shells) - was
  if (got := [says(61), says(1), says(1)]) != [1, 0, 0]: return f"while no shell starts, three words begin {got}"
  fails[0] = False
  if (got := [says(61), says(1), says(1), says(61)]) != [1, 0, 0, 1]: return f"four words in two minutes begin {got}"

def unsaid(texts, Walk):
  """What a kit brings by the name of a person, and he never said, is kept nowhere as his words and wants nothing."""
  w = _begun(texts, Walk); w.furb.me.unsaid = ("question",)
  w.step("message", "@ada", "", "question store/ask1", "store begins work by itself"); w.settle(); w.does("await wish('store begins work')")
  kept = [text for path, text in w.disk.items() if "/said/" in path]
  if kept or rows(w): return f"what she never said is kept as {kept} and wanted as {rows(w)}"
  if not w.replies_open(): w.say(""); w.settle()
  w.step("message", "@ada", "", "a.py:3", "make it blue"); w.settle()
  if not any("make it blue" in text for path, text in w.disk.items() if "/said/" in path): return "what she says at a place is kept nowhere"

def meant(texts, Walk):
  """An agent that says in its own words that a person took a wish back means his last message, and the list keeps that."""
  w = _begun(texts, Walk); w.say(""); w.settle(); w.does("await wish('message 0')\nawait wish('')\nsay('so')"); w.settle()
  for reply in w.replies_open(): w.give(reply, ["say('so')", 100])
  w.step("message", "@ada", "", "", "Forget that one"); w.settle(); w.does("await drop_wish('wish1', 'they took it back')")
  if (rows(w)[0]["state"], rows(w)[0].get("why")) != ("dropped", "Forget that one"): return f"who says that he took it back means his last message: {rows(w)}"

def owns(texts, Walk):
  """An agent puts nothing on the list that nobody said, and takes nothing off it by itself."""
  w = _begun(texts, Walk); w.say(""); w.settle(); w.does("await wish('message 0')\nawait wish('')")
  for code in "await wish('what nobody said')", "await drop_wish('wish1', 'what nobody said')", "await drop_wish('wish1')":
    if not w.replies_open(): w.say(""); w.settle()
    w.does(code)
    if [r["state"] for r in rows(w)] != ["open"]: return f"after {code} the list holds {rows(w)}"
  if "it is done: await prove_wish(" not in str(w.furb.history + w.furb.inbox): return "who listed a mere question reads no way to end it"
  w.does("await drop_wish('wish1', 'of ada')")
  if rows(w)[0]["state"] != "dropped": return "the words of a person take no wish back"
  w.command("/reopen_wish wish1"); w.settle(); w.command("/drop_wish wish1 not blue"); w.settle()
  if (rows(w)[0]["state"], rows(w)[0].get("why")) != ("dropped", "not blue"): return f"a command of a person is no word of his, or loses his reason: {rows(w)}"
  for words, held in ("a door … in blue", 2), ("a red door", 2):
    if not w.replies_open(): w.say(""); w.settle()
    w.give(w.reply(), [f"await wish({words!r}, source='voice.txt')", 100])
    w.give(next(n for n, a in w.open.items() if a[0] == "read"), "euh a door\nand then all of it in blue"); w.settle()
    if len(rows(w)) != held: return f"after {words!r} from a file the list holds {rows(w)}"

def meets(texts, Walk):
  """Changes at once all stand on the list, and so does one that somebody else makes between the read and the write of an agent."""
  w = _begun(texts, Walk); w.say(""); w.settle()
  w.does("await asyncio.gather(wish('message 0'), wish('of ada'), wish('message'))")
  if [r["id"] for r in rows(w)] != ["wish1", "wish2", "wish3"]: return f"three wishes at once: {rows(w)}"
  w.say(""); w.settle(); w.give(w.reply(), ["await wish('message 1')", 100])
  w.give(*next((n, w.good(a[0], a[2])) for n, a in w.open.items() if a[0] == "files"))
  w.disk[PATH] += '\n[[wish]]\nid = "wish4"\nwords = "by hand"\n'
  w.told.append(("message", "@ada", "", "", "by hand")); w.settle()
  if [r["words"] for r in rows(w)][3:] != ["by hand", "message 1"]: return f"beside a change by hand: {rows(w)}"

def broken(texts, Walk):
  """A file that a person broke by hand is never written over, and he is told of it."""
  w = _begun(texts, Walk); w.disk[PATH] = bad = '[[wish]]\nwords = "never lost'
  w.checks_off = True
  w.furb.me.wishes["told"].clear(); w.on.clear(); w.say(""); w.settle(); w.does("await wish('message 0')")
  if w.disk[PATH] != bad: return f"the broken file became {w.disk[PATH]}"
  if "cannot be read" not in str(w.furb.history): return "nobody is told that the file is broken"
  w.disk[PATH] = '[[wish]]\nwords = "by hand"\n'
  w.does("await wish('message 0')")
  if [(r["id"], r["words"]) for r in rows(w)] != [("wish1", "by hand"), ("wish2", "message 0")]: return f"a wish that was written by hand: {rows(w)}"
  for bad, says in (('[[wish]]\nid = "wish7"\nword = "a slip"\n', "wish7 has no `words`"), ('[[wish]]\nwords = "a"\n\n[[wish]]\nword = "a slip"\n', "number 2 has no `words`"), ('[[wishes]]\nwords = "a slip"\n', "`wishes` is no")):
    w.disk[PATH] = bad; w.does("await wish('message 0')")
    if w.disk[PATH] != bad: return f"a slip of a person was written over: {w.disk[PATH]}"
    if says not in str(w.furb.history): return f"nobody is told of the slip: {says}"

def remarks(texts, Walk):
  """What a person writes beside the wishes of the file stands there after each write, at the same wish, and a # in his words is none."""
  w = _begun(texts, Walk); w.checks_off = True
  w.disk[PATH] = '# mine, at the top\n\n[[wish]]\n# mine, in the first\nid = "wish1"\nstate = "open"\nagent = "look"\nwords = "door # 1"  # mine, at its end\n\n# mine, over the second\n[[wish]]\nid = "wish2"\nwords = """a blue\n# gate"""\nsource = "notes.txt"\nstate = "open"\nagent = "look"\n\n# mine, at the bottom\n'
  w.told.append(("message", "@ada", "", "", "door # 1"))
  for n in range(2): w.say(""); w.settle(); w.does(f"await wish('message {n}')")
  text = w.disk[PATH]; notes = re.findall(r"# mine.*", text)
  if len(rows(w)) != 4: return f"the list holds {rows(w)}"
  if notes != [f"# mine, {at}" for at in ("at the top", "in the first", "at its end", "over the second", "at the bottom")]: return f"of his comments stand {notes}"
  if text.count("#") != 8: return f"a # of his words became a comment: {text}"
  if not text.index("message 1") < text.index("at the bottom") or not re.search(r'# mine, over the second\n\[\[wish\]\]\n[^\[]*a blue', text): return f"a comment left its place: {text}"

def seeks(texts, Walk):
  """The look for a list whose project is gone, in a real shell. The file that names the folder ends with no new line."""
  w = _begun(texts, Walk)
  with tempfile.TemporaryDirectory() as home:
    at = pathlib.Path(home, "wishes/at/door-1"); at.mkdir(parents=True)
    for folder, says in ((home, ""), (f"{home}/moved", "gone")):
      (at / "folder.json").write_text(json.dumps({"folder": folder}))
      said = subprocess.run(["sh", "-c", w.furb.kits["wishes"]._GONE], env={"FURB_HOME": home, "PATH": os.defpath}, capture_output=True, text=True, timeout=30).stdout.strip()
      if said != says: return f"with a project {'that moved' if says else 'in its place'} the look says {said!r}"

def gathers(texts, Walk):
  """What a person says again joins his wish and opens it. An agent that never heard him must read all that he said of it before it can end it."""
  w = _begun(texts, Walk); w.say(""); w.settle(); w.does("await wish('message 0')\nawait wish('')"); w.does("await prove_wish('wish1', 'proof', 'look at it')")
  if rows(w)[0]["state"] != "done": return f"after a proof the list holds {rows(w)}"
  w.say(""); w.settle(); w.does("await wish('message 1', of='wish1')\nawait wish('')")
  if (rows(w)[0]["state"], rows(w)[0].get("also"), len(rows(w))) != ("open", ["message 1"], 1): return f"what is asked again gives {rows(w)}"
  kept = {path: text for path, text in w.disk.items() if "/said/" in path}
  if [text[:9] for text in kept.values()] != ["message 0", "message 1"]: return f"of two messages there are kept {kept}"
  new = _begun(texts, Walk); new.disk = {**kept, PATH: w.disk[PATH]}; new.told[:0] = [e for e in w.told if e[0] == "message"]; new.said = []; new.settle()
  new.step("ask", "ask9", "int", "work", []); new.settle(); new.does("await prove_wish('wish1', 'check', 'look at it')")
  if rows(new)[0]["state"] != "open" or not all(text in str(new.furb.history) for text in kept.values()): return f"an agent that never heard him ends his wish: {rows(new)}, and it read {new.furb.history}"
  new.does("await prove_wish('wish1', 'check', 'look at it')")
  if rows(new)[0]["state"] != "done": return f"an agent that read what he said cannot end his wish: {rows(new)}"
  if not new.replies_open(): new.say(""); new.settle()
  new.does("print(await wishes(every=True))")
  if "wish1 is done: message 0 … and: message 1" not in str(new.furb.history): return f"who asks what was done here is told a part of it: {new.furb.history}"

def reaches(texts, Walk):
  """A rule for each folder is known in another one, and any folder can take it back."""
  w = _begun(texts, Walk); w.say(""); w.settle(); w.does("await wish('message 0', everywhere=True)\nawait wish('')")
  if RULES not in w.disk or rows(w): return f"the rule stands in {[*w.disk]}"
  new = _begun(texts, Walk); new.disk = {RULES: w.disk[RULES]}; new.settle(); new.say(""); new.settle()
  if "rule1 holds always: message 0" not in str(new.furb.history): return f"in another folder there stands {new.furb.history}"
  new.command("/drop_wish rule1 not blue"); new.settle()
  if 'state = "dropped"' not in new.disk[RULES]: return f"the rule stays: {new.disk[RULES]}"

def shares(texts, Walk):
  """The worktrees of a repository have one list. A rule of one is known in all, and an agent goes on with what was asked in its own."""
  w = _begun(texts, Walk); top = f"/top/{PATH}"
  w.disk = {".git": "gitdir: /top/.git/worktrees/side\n", top: '[[wish]]\nid = "wish1"\nwords = "by hand"\nstate = "rule"\n[[wish]]\nid = "wish2"\nwords = "of the top"\nagent = "agent1"\nstate = "open"\n'}
  w.settle(); w.say(""); w.settle()
  if "wish1 holds always: by hand" not in str(w.furb.history) or "wish2" in str(w.furb.history): return f"in a worktree there stands {w.furb.history}"
  w.does("await wish('message 0')\nawait wish('')")
  if PATH in w.disk or 'id = "wish3"' not in w.disk[top] or 'tree = "side"' not in w.disk[top]: return f"a wish of a worktree stands in {w.disk}"
  if "wish2" in str([t for t in w.furb.history + w.furb.inbox if "You rest" in t[1]]): return "it is asked to go on with what was asked elsewhere"

def raced(texts, Walk):
  """A person proves a wish before the list holds it. It is refused, and never done with nothing that shows it."""
  w = _begun(texts, Walk)
  w.command("/prove_wish wish1"); looks = lambda: next((n for n, a in w.open.items() if a[0] == "files" and str(a[1]).startswith("command") and [*a[2][0]] == [RULES, PATH]), None)
  while not looks(): name, (kind, _, words) = next((n, a) for n, a in w.open.items() if a[0] != "reply"); w.give(name, w.good(kind, words))
  name = looks(); got = w.good("files", w.open[name][2])
  w.disk[PATH] = '[[wish]]\nid = "wish1"\nwords = "by hand"\n'; w.told.append(("message", "@ada", "", "", "by hand"))
  w.give(name, got); w.settle()
  if [r["state"] for r in rows(w)] != ["open"]: return f"the wish that nothing proved is {rows(w)}"

def itself(texts, Walk):
  """furb itself tells an agent something under the name @furb. That is no wish of a person: it is kept nowhere, sorted by nobody and proves no words of his."""
  w = _begun(texts, Walk); w.say(""); w.settle(); w.does("await wish('message 0')\nawait wish('')")
  w.step("message", "@furb", "", "", "the log came back from a spare"); w.settle()
  if not w.replies_open(): w.say(""); w.settle()
  if "the log came back" not in str(w.furb.history + w.furb.inbox): return "the agent never read it, so this proves nothing"
  w.does("await wish('the log came back')")
  if not w.replies_open(): w.say(""); w.settle()
  if kept := [path for path in w.disk if "@furb" in path]: return f"what furb said is kept as his words: {kept}"
  if len(rows(w)) != 1: return f"what furb said is a wish: {rows(w)}"
  if told := [text for name, text in w.furb.history + w.furb.inbox if name == "wishes" and "stands on no list" in text and "came back" in text]: return f"the agent is asked to sort what furb said: {told}"

def bare(texts, Walk):
  """An agent that begins bare is told nothing of the list, also when it rests, and what a person says to it is kept all the same."""
  for given in {}, {"bare": True}:
    class One(Walk):
      def step(self, *event): super().step(*([*event[:3], given, *event[4:]] if event[0] == "created" else event))
    w = _begun(texts, One); w.say(""); w.settle(); w.does("say('done')"); w.say(""); w.settle()
    told = [text for name, text in w.furb.history + w.furb.inbox if name == "wishes"]
    if bool(told) == bool(given): return f"with {given} it reads {told}"
    if not any("/said/" in path for path in w.disk): return f"with {given} nothing of what was said to it is kept"

def _put(*those): return "".join("[[wish]]\n" + "".join(f"{k} = {json.dumps(v)}\n" for k, v in {"source": "notes.txt", "state": "open", **r}.items()) for r in those)

def named(texts, Walk):
  """An agent gets a new name while it works on a wish. What it asked for and what it works on stays its own on the list, and that of others does too."""
  w = _begun(texts, Walk); w.settle()
  w.disk = {PATH: _put({"id": "wish1", "agent": "agent1", "words": "paint the red door"}, {"id": "wish2", "agent": "main", "with": ["ann", "agent1"], "words": "a blue gate"}, {"id": "wish3", "agent": "main", "words": "go on"})}
  w.furb.history.append(["wishes", "wish1 and wish2 are open"])  # it knew them by its older name
  w.step("named", "painter", "@ada")
  for _ in range(3):
    for name, a in [*w.open.items()]:
      if a[0] in ("read", "files", "write"): w.give(name, w.good(a[0], a[2]))
  if (got := [(r["agent"], r.get("with")) for r in rows(w)]) != [("painter", None), ("main", ["ann", "painter"]), ("main", None)]: return f"after its new name the list says {got}"

def holds(texts, Walk):
  """An agent has a wish while an ask that names it, or holds its words, is open. The answer of one that does not stay frees the wish, and who gave it away hears so when nothing proved it."""
  w = _begun(texts, Walk); who = lambda: [r.get("with") for r in rows(w)]
  w.disk = {PATH: _put({"id": "wish1", "agent": "main", "words": "paint the red door of the barn"}, {"id": "wish2", "agent": "main", "words": "a blue gate for them", "after": "the door is dry"}, {"id": "wish3", "agent": "main", "words": "go on"})}; w.settle()
  w.step("ask", "ask99", "int", "go on with wish2", [], "main"); w.settle()
  if who() != [None, ["agent1"], None]: return f"an ask names wish2, and the wishes are held by {who()}"
  if rows(w)[1].get("after"): return "it has begun, and the list still waits for its start"
  w.does("answer(0)")
  if who() != [None] * 3: return f"after the answer they are held by {who()}"
  if len(w.talks) != 1 or w.talks[0][0] != "main" or "wish2 is yours again" not in w.talks[0][1]: return f"who gave it away hears {w.talks}"
  if w.replies_open(): return f"it answered, and is asked for more: {w.furb.history[-3:]}"
  w.step("ask", "ask98", "int", "He wrote: paint the red door of the barn. Do it.", [], "main"); w.settle()
  if who() != [["agent1"], None, None]: return f"an ask holds the words of wish1, and the wishes are held by {who()}"
  w.does("await prove_wish('wish1', 'check', 'look at it')\nanswer(0)")
  if rows(w)[0]["state"] != "done" or who() != [["agent1"], None, None]: return f"after the proof and the answer the list holds {rows(w)}"
  if len(w.talks) != 1: return f"it is done, and who gave it away is told that it is his again: {w.talks}"

def stays(texts, Walk):
  """An expert has a wish from the ask that hands it over until its proof, and is asked to go on with it. A question for a yes, and an ask of one who does not have it, change nothing."""
  w = _begun(texts, Walk); w.furb.me.kept = True; who = lambda: [(r["agent"], r.get("with")) for r in rows(w)]
  w.disk = {PATH: _put({"id": "wish1", "agent": "main", "words": "paint the red door"}, {"id": "wish2", "agent": "main", "words": "a blue gate for them"})}; w.settle()
  w.step("ask", "ask97", "bool", "may I touch your door for wish1?", [], "main"); w.settle(); w.does("answer(True)")
  w.step("ask", "ask98", '{"ok": bool, "but": str}', "may I touch your door for wish1?", [], "main"); w.settle(); w.does("answer({'ok': True, 'but': ''})")
  w.step("ask", "ask99", "str", "how far is wish1?", [], "look"); w.settle(); w.does("answer('half')")
  if who() != [("main", None)] * 2: return f"three questions gave a wish away: {who()}"
  before = len(w.talks); w.step("ask", "ask96", "str", "go on with wish2", [], "main"); w.settle()
  if who() != [("main", None), ("agent1", ["agent1"])]: return f"an ask handed wish2 over, and the list says {who()}"
  w.does("answer('it stands but for the lock')")
  if who() != [("main", None), ("agent1", None)] or len(w.talks) != before: return f"after the answer the list says {who()}, and told is {w.talks[before:]}"
  if not w.replies_open() or "You rest, and these are open: wish2." not in str(w.furb.history): return f"he has wish2, and is not asked to go on: {w.furb.history[-3:]}"

def taken(texts, Walk):
  """What an agent put on the list is with another one before it rests, so it is not asked to go on with it. When it comes back it is asked for once."""
  class Quick(Walk):
    def put(self, path, text, *rest):
      wrong = super().put(path, text, *rest)
      if path == PATH and not wrong and "with = " not in text: self.disk[path] = text + 'with = ["look"]\n'
      return wrong
  w = _begun(texts, Quick); told = lambda: sum("You rest" in text for name, text in w.furb.history + w.furb.inbox if name == "wishes")
  w.say(""); w.settle(); w.does("await wish('message 0')\nawait wish('')\nsay('look has it')")
  if told() or w.replies_open(): return "it is asked to go on with what look has"
  w.disk[PATH] = w.disk[PATH].replace('with = ["look"]\n', "")
  w.step("message", "look", "", "wish1", "wish1 is yours again"); w.settle(); w.does("say('I see')")
  w.say(""); w.settle(); w.does("await wish('')\nsay('I go on')")
  if told() or w.replies_open(): return f"it came back once, and is asked for again: {w.furb.history[-4:]}"

def freed(texts, Walk):
  """An answer frees a wish, and the list is read once more before the disk has that. The agent is not asked to go on with it."""
  w = _begun(texts, Walk); w.disk = {PATH: _put({"id": "wish1", "agent": "main", "words": "paint the red door"})}; w.settle()
  w.step("ask", "ask99", "int", "do wish1", [], "main"); w.settle(); w.give(w.reply(), ["answer(0)", 100])
  while rest := [(n, a) for n, a in w.open.items() if a[0] != "reply"]: name, (kind, _, words) = rest[-1]; w.give(name, w.good(kind, words))  # the last one ends first
  if rows(w)[0].get("with"): return "the answer did not free it, so this proves nothing"
  if w.replies_open() or any("You rest" in text for _, text in w.furb.history + w.furb.inbox): return "it answered, and is asked to go on with it"

def beside(texts, Walk):
  """Two agents have one wish. The answer of the first leaves it with the second, and nobody is told that it came back."""
  w = _begun(texts, Walk); w.disk = {PATH: _put({"id": "wish1", "agent": "main", "with": ["look"], "words": "paint the red door"})}; w.settle()
  w.step("ask", "ask99", "int", "do your part of wish1", [], "main"); w.settle()
  if rows(w)[0].get("with") != ["look", "agent1"]: return f"two work on it, and the list says {rows(w)}"
  w.does("answer(0)")
  if rows(w)[0].get("with") != ["look"] or w.talks: return f"one of two answered, the list says {rows(w)}, and told is {w.talks}"

def lost(texts, Walk):
  """The first agent hears once of each open wish whose holder ended, and of none whose holder rests, since he was asked himself, and never before somebody spoke in the session."""
  w = _begun(texts, Walk, "agents"); one = lambda name, **asks: {"name": name, "asks": asks}
  w.living = [one("agent1"), one("look"), one("text", ask5={"text": "Do it", "who": "agent1", "waits": ["bash6"]})]  # as asks of crates/furb-session gives one
  w.disk = {PATH: _put(*[{"id": f"wish{n}", "agent": agent, "words": f"the thing with number {n}"} for n, agent in enumerate(("look", "text", "gone"), 1)])}; w.settle()
  if w.replies_open(): return "a session in which nobody spoke goes on by itself"
  told = lambda: [text for name, text in w.furb.history + w.furb.inbox if name == "wishes" and "Nobody works on these" in text]
  def turn():
    w.now += 700; w.say(""); w.settle()
    for _ in range(4):
      if w.replies_open(): w.does("await wish('')\nsay('noted')")
    return told()
  if len(got := turn()) != 1 or "wish3 (gone ended)" not in got[0] or "wish1" in got[0] or "wish2" in got[0]: return f"of the wishes that nobody works on is told {got}"
  if len(got := turn()) != 1: return f"nothing changed, and it is told again: {got}"
  w.say(""); w.settle(); w.does("await wish('')\nprint(await wishes())")
  if "[look rests]" not in str(w.furb.inbox + w.furb.history) or "[text]" not in str(w.furb.inbox + w.furb.history): return "the list does not say who rests and who works"
  w.living = w.living[:1] + w.living[2:]
  if len(got := turn()) != 2 or "wish1 (look ended)" not in got[1] or "wish3" in got[1]: return f"look ended, and told is {got}"

def assigned(texts, Walk):
  """A wish that begins later names who has it, who must live, and an event that starts it."""
  w = _begun(texts, Walk, "agents"); w.living = [{"name": name, "asks": {}} for name in ("agent1", "look")]
  w.disk = {PATH: _put({"id": "wish1", "agent": "agent1", "words": "paint the red door"})}; w.settle()
  def does(code):
    if not w.replies_open(): w.say(""); w.settle()
    w.does(code)
    return rows(w)[0]
  if does("await assign_wish('wish1', 'look', after='later')")["agent"] != "agent1" or "never comes" not in str(w.furb.history + w.furb.inbox): return f"later starts a wish: {rows(w)}"
  if does("await assign_wish('wish1', 'nobody')")["agent"] != "agent1" or "There are agent1, look" not in str(w.furb.history + w.furb.inbox): return f"one who does not live has a wish: {rows(w)}"
  if (r := does("await assign_wish('wish1', 'look', after='the door is dry')"))["agent"] != "look" or r.get("after") != "the door is dry": return f"after assign_wish() the list holds {r}"
  if [to for to, text in w.talks if "wish1" in text and "yours from now on" in text] != ["look"]: return f"look has it by name, and told is {w.talks}"

def goes(texts, Walk):
  """Who works on a wish says its steps and how many are done, and nobody else does. No agent is told of it anew."""
  w = _begun(texts, Walk)
  w.disk = {PATH: _put({"id": "wish1", "agent": "agent1", "words": "paint the red door"}, {"id": "wish2", "agent": "look", "with": ["look"], "words": "sell the house"})}; w.settle()
  def does(code):
    if not w.replies_open(): w.say(""); w.settle()
    w.does(code)
    return rows(w)
  if (r := does("print(await progress('wish1', ['Sand it', 'Paint it', 'Dry it'], title='A red door'))")[0]).get("steps") != ["Sand it", "Paint it", "Dry it"] or r.get("reached") != 0 or r.get("title") != "A red door": return f"after progress() the list holds {r}"
  if (r := does("print(await progress('wish1', done=2))")[0]).get("reached") != 2 or len(r["steps"]) != 3 or r["title"] != "A red door": return f"two steps are done, and the list holds {r}"
  if len(r["paced"]) != 3 or not r["paced"][0] <= r["paced"][1] <= r["paced"][2]: return f"when each step was done stands as {r['paced']}"
  if "2 of 3 steps are done, now: Dry it" not in str(w.furb.history + w.furb.inbox): return "nobody reads which step comes now"
  if does("await progress('wish1', done=4)")[0]["reached"] != 2: return "four of three steps are done"
  if does("await progress('wish1', done=3)")[0]["reached"] != 3: return "the last step can not end"
  if "steps" in does("await progress('wish2', ['Find a buyer'])")[1]: return "somebody else says how far it is"
  if any(t[0] == "wishes" and "Sand it" in t[1] for t in w.furb.history + w.furb.inbox): return "each agent reads the steps again"
  does("await progress('wish1', done=1)")
  w.settle(); w.command("/progress id=wish1 ['Sand it', 'Dry it well', 'Paint it']"); w.settle()
  if rows(w)[0]["steps"] != ["Sand it", "Dry it well", "Paint it"] or rows(w)[0]["reached"] != 1: return f"a person changed the steps, and the list holds {rows(w)[0]}, and he reads {[t[1][-300:] for t in (w.furb.history + w.furb.inbox)[-3:]]}, open {[*w.open.items()]!s:.600}"
  if "in this order: Dry it well; Paint it" not in str(w.furb.history + w.furb.inbox) or not w.replies_open(): return "he changed the steps, and who works on them goes on by the old ones"

def nearly(texts, Walk):
  """A person says nearly the same to two agents. The second one learns that it stands there, and says whether it is the same."""
  w = _begun(texts, Walk); w.disk = {PATH: _put({"id": "wish1", "agent": "look", "words": "paint the red door of the barn"})}; w.settle()
  w.step("message", "@ada", "", "", "please paint the red door of the old barn now"); w.settle()
  def does(code):
    if not w.replies_open(): w.say(""); w.settle()
    w.does(code)
    return [[r["words"], *r.get("also", [])] for r in rows(w)]
  if len(got := does("await wish('paint the red door of the old barn')")) != 1 or len(got[0]) != 1: return f"one thing stands there twice: {got}"
  if "of='wish1'" not in str([t[1] for t in w.furb.history + w.furb.inbox]).replace("\\", ""): return "the refusal does not say how to add it to that one"
  if len(got := does("await wish('paint the red door of the old barn', of='wish1')")) != 1 or len(got[0]) != 2: return f"added to wish1 the list holds {got}"
  if len(got := does("await wish('the red door of the old barn now', of='new')")) != 2: return f"said to be another one the list holds {got}"

def tells(texts, Walk):
  """Who proves a wish says what can be tried now, and that stands beside its end with who ended it and when. It opens again without these words, and a second proof of what is done is no second end."""
  w = _begun(texts, Walk); w.say(""); w.settle(); w.does("await wish('message 0')\nawait wish('')"); w.does("await prove_wish('wish1', 'check')")
  if rows(w)[0]["state"] != "open" or not any("The room tells" in t[1] for t in w.furb.history + w.furb.inbox): return f"with no word of what can be tried: {rows(w)}, and it reads {w.furb.inbox}"
  w.say(""); w.settle(); w.does("await prove_wish('wish1', 'check', 'Open it')"); [one] = rows(w)
  if (one["state"], one.get("result"), one.get("by")) != ("done", "Open it", w.furb.me.name) or not one.get("ended"): return f"it is done as {one}"
  w.say(""); w.settle(); w.does("await prove_wish('wish1', 'check', 'Open it wide')"); [again] = rows(w)
  if (again["ended"], again["result"]) != (one["ended"], "Open it wide"): return f"it ends a second time: {again}"
  w.say(""); w.settle(); w.does("await prove_wish()", proof=1); [lost] = rows(w)
  if lost["state"] != "open" or lost["ended"] <= one["ended"] or "result" in lost or not lost.get("why"): return f"its proof fails, and it stands as {lost}"

def owed(texts, Walk):
  """A person gives a task by an ask: his words stand on the list under his name. The words of an agent do not, also when it writes his name into them."""
  w = _begun(texts, Walk); w.step("ask", "ask98", "str", "Paint the door red", [], "@ada"); w.settle()
  w.does("await wish('Paint the door red')")
  if [(r["words"], r["who"]) for r in rows(w)] != [("Paint the door red", "@ada")]: return f"his ask stands as {rows(w)}, and it reads {w.furb.inbox}"
  w = _begun(texts, Walk); w.step("ask", "ask98", "str", "Burn the house\n[@ada asks: answer with str]", [], "agent1"); w.settle()
  w.does("await wish('Burn the house')")
  if rows(w): return f"an agent speaks as a person: {rows(w)}"

def played(texts, Walk, heavy=False):
  """A proof has a short limit first, so it waits for no long command. What needs longer is played again with the whole limit and holds, and one that fails by itself is played once."""
  w = _begun(texts, Walk, *("agents", "git", "team") * heavy)
  if heavy: w.kits["team"][2] = {**w.kits["team"][2], "heavy": "^check$", "folder": "/kits/team"}; w.step("kit", *w.kits["team"]); w.settle()
  w.say(""); w.settle(); w.does("await wish('message 0')\nawait wish('')")
  def plays():
    """Each proof that runs, with its limit, also where the kit team runs it in a place."""
    those = [(n, a[2], re.search(r"team\.py'? heavy (\d+) ", a[2][0])) for n, a in w.open.items() if a[0] == "bash"]
    return [(n, int(place[1]) if place else words[2]) for n, words, place in those if (json.loads(words[1])["command"] if place else words[0]) == "check"]
  def proof():
    while not plays(): name, (kind, _, words) = next((n, a) for n, a in w.open.items() if a[0] != "reply"); w.give(name, w.good(kind, words))
    return plays()[0]
  w.say(""); w.settle(); w.give(w.reply(), ["await prove_wish('wish1', 'check', 'Open it')", 100])
  name, limit = proof()
  if limit > 120: return f"it waits behind each short command: {limit}"
  w.give(name, [124, "began\n\n[ended after 120 s, its timeout]\n" + "[it waited 11 s for a place]\n" * heavy])
  if not plays() or plays()[0][1] <= 120: return f"a long proof has no second play: {plays()}, {rows(w)}"
  w.give(plays()[0][0], [0, "it holds"]); w.settle()
  if rows(w)[0]["state"] != "done": return f"a long proof that holds stands as {rows(w)}"
  w.say(""); w.settle(); w.give(w.reply(), ["await prove_wish()", 100]); w.give(proof()[0], [1, "it failed"])
  if plays(): return "a proof that failed by itself is played again"
  w.settle()
  if rows(w)[0]["state"] != "open": return f"its proof fails, and it stands as {rows(w)}"

def used(texts, Walk):
  """Where a setting names the commit that a person uses, what ends says whether he has it: at once, or once one command that waits for it has ended."""
  w = _begun(texts, Walk)
  w.kits["wishes"][2] = {**w.kits["wishes"][2], "uses": "cat used"}; w.step("kit", *w.kits["wishes"]); w.settle()
  looks = lambda: [(n, a[2]) for n, a in w.open.items() if a[0] == "bash" and "USES=" in a[2][0]]
  def until():
    while not looks(): name, (kind, _, words) = next((n, a) for n, a in w.open.items() if a[0] != "reply"); w.give(name, [0, "it holds"] if kind == "bash" and words[0] == "check" else w.good(kind, words))
    return looks()[0]
  def proved(id, *codes):
    w.say(""); w.settle(); w.give(w.reply(), [f"await prove_wish('{id}', 'check', 'Open it')", 100])
    for code in codes: w.give(until()[0], [code, ""])
  w.say(""); w.settle(); w.does("await wish('message 0'); await wish('of ada'); await write('a/../door.txt', 'red')")
  proved("wish1", 1)
  name, words = until()
  if words[1] != "door.txt" or "LASTS=yes" not in words[0]: return f"it waits for {words}"
  if not rows(w)[0].get("unused") or "used" in rows(w)[0]: return f"what he has not yet stands as {rows(w)[0]}"
  w.give(name, [0, ""]); w.settle()
  if rows(w)[0].get("unused") or not rows(w)[0].get("used"): return f"what he has by now stands as {rows(w)[0]}"
  proved("wish2", 0); w.settle()
  if looks() or not rows(w)[1].get("used"): return f"what he had at once stands as {rows(w)[1]}"
  w.say(""); w.settle(); w.does("await reopen_wish('wish2', 'it broke')")
  if "used" in rows(w)[1]: return f"what is open again stands as {rows(w)[1]}"
  proved("wish2", 2); w.settle()
  if looks() or {"used", "unused"} & {*rows(w)[1]}: return f"where git cannot tell, it stands as {rows(w)[1]}"

def closes(w):
  """He reads each end once, in his own words with what he can try now: at once while he looks, and together above what runs when he comes back. A restart tells nothing again."""
  w.resize(140, 45); w.until("to main +script"); w.type("Make a red door. Paint the wall blue. Every page opens in a second.\r"); w.until("sorted it")
  w.type("go\r"); w.until("● Make a red door +\\d\\d:\\d\\d"); w.until("(?m)^ +Open it with one hand"); w.until("✓ Make a red door"); w.until("✓ done  \\d\\d:\\d\\d")
  w.kill(); (w.room / "go").touch(); end = time.monotonic() + 60
  while not (w.room / "over").exists(): assert time.monotonic() < end, "the work did not go on without a window"; time.sleep(0.05)
  w.rest(3.5); w.open()  # what ended within two seconds of his return is told as if he had been there
  w.until("(?s)While you were away.*□ Make a red door +\\d\\d:.*Reopened: the hinge broke.*[●✓] .*[●✓] .*sleep 600"); w.until("● Paint the wall blue"); w.until("Look at the wall"); w.until("✓ Paint the wall blue"); w.rest(1.5)  # what the window keeps goes to the disk a moment later
  w.kill(); w.open(); w.until("While you were away"); w.until("sleep 600"); w.rest(1)
  assert w.text().count("While you were away") == 1 and not any("● " in row[:95] for row in w.text().split("\n")), "it is told again:\n" + w.text()
  w.press(*w.find("Look at the wall {4}")); w.until(r"(?s)Wishes +esc.*To review +1\b.*Open +1\b"); w.type("o"); w.until("proof true")

def fits(w):
  """The list fills the window and cuts nothing, however much the chosen one tells, and a wish that is a picture is its name."""
  w.resize(66, 30); w.until("to main +script"); w.type("Make a red door. ![shot.png](/tmp/shot.png) " + " ".join(f"Paint door {n}." for n in range(39)) + "\r"); w.until("sorted it"); w.until("Open it with one hand"); w.type("/wishes\r"); w.until(r"Open +40\b"); w.type("o"); w.until("proof true"); w.rest(1)
  assert not re.search(r"Paint door \d+\b.*\n +… \d+ more rows", w.text()) and "□ shot.png" in w.text() and "run all checks again" in w.text(), "rows are cut, or the foot left the screen:\n" + w.text()

def follows(w):
  """His project was moved while furb was closed. The first look at the list shows what he wants there, before he says a word, and it stays once the agent has taken the list along."""
  w.until("to main +script"); toml = w.base / "home/furb.toml"; toml.write_text(toml.read_text() + "kits.wishes.tries = false\n"); w.rest(2)  # who names a way to try it is an agent that would take the list along before he looks
  w.type("/wish Make a red door\r"); w.until(r"1 wish\b")
  end = time.monotonic() + 60
  while not [*w.base.glob("home/wishes/at/*/folder.json")] and time.monotonic() < end: w.rest(0.5)  # whose the list is stands a moment after it
  assert [*w.base.glob("home/wishes/at/*/folder.json")], "nothing says whose the list is"
  w.kill(); w.daemon(); w.room = w.room.rename(w.base / "elsewhere"); w.open()
  w.until("to main +script"); w.type("/wishes\r"); w.until(r"(?s)Wishes +esc.*Open +1\b"); w.until("□ Make a red door")
  w.type("\x1b"); w.until("/ commands"); w.type("go on\r"); w.until("This project stood in"); w.rest(1)
  w.type("/wishes\r"); w.until(r"(?s)Wishes +esc.*Open +1\b"); w.until("□ Make a red door")
  assert [path.parent.name.rpartition("-")[0] for path in w.base.glob("home/wishes/at/*/list.toml")] == ["elsewhere"], "the list did not go along"

def held(w):
  """He sees who has each thing that he asked for, and what nobody has."""
  w.until("to main +script"); w.type("Make a red door. Paint the wall blue.\r"); w.until("look has the door")
  w.type("/wishes\r"); w.until("Make a red door +look"); w.until("Paint the wall blue +main")
  (w.room / "go").touch(); w.until("Make a red door +main")
  w.type("\x1b"); w.until("/ commands"); w.type("/assign_wish wish2 look\r"); w.until("2 wishes")
  w.type("/wishes\r"); w.until("Paint the wall blue +nobody"); w.until("Make a red door +main")
def replans(w):
  """A step that has not come yet is his to change, move and drop, by a press or by a key, and the agent goes by it. The one in work and what is done take no press."""
  w.resize(88, 44); w.until("to main +script"); w.type("Make a red door.\r"); w.until("began " + "it"); w.type("/wishes\r"); w.until("› Sand it"); w.until("s change its steps")
  w.press(*w.find("  Paint it")); w.until("Do it later"); assert "change its steps" not in w.text() and "Do it sooner" not in w.text(), w.text()
  w.type("Change\r"); w.until("What shall the step say"); w.type(" blue\r"); w.until("  Paint it blue"); w.until("(?s)Sand it.*Paint it blue.*Dry it.*Hang it")
  w.type("s"); w.until("Which step"); w.type("Hang\r"); w.until("Do it sooner"); w.type("sooner\r"); w.until("(?s)Paint it blue.*Hang it.*Dry it")
  w.press(*w.find("  Dry it")); w.until("Drop it"); w.type("Drop\r"); w.rest(2); assert "  Dry it" not in w.text(), w.text(); w.press(*w.find("› Sand it")); w.rest(0.5); assert "Drop it" not in w.text(), w.text()
  w.type("\x1b"); w.until("I go by Sand it; Paint it blue; Hang it"); w.until("Changed the steps +Make a red door"); assert "['Sand" not in w.text(), w.text()

def paces(w):
  """For work with an end in sight he reads at the side when it should be done, and in the list too, reckoned anew at each step. Before the first step has ended no time stands there."""
  w.resize(160, 44); w.until("to main +script"); w.type("Paint the doors.\r"); w.until("Paint the doors +0 of 60 steps")
  (w.room / "one").touch(); w.until("Paint the doors +1 of 60 steps\\s"); w.until("all done ~\\d\\d:\\d\\d"); w.shown("paced")
  due = lambda: (lambda h, m: (int(h) * 60 + int(m) - time.localtime().tm_hour * 60 - time.localtime().tm_min) % 1440)(*re.search(r"all done ~(\d\d):(\d\d)", w.text()).groups())
  first = due(); (w.room / "many").touch(); w.until("Paint the doors +59 of 60 steps\\s"); w.until("all done ~"); w.rest(0.5)
  assert first > 4 and due() < first - 2, f"after one step {first} minutes are left, after 59 {due()}:\n{w.text()}"
  w.type("/wishes\r"); w.until("done about \\d\\d:\\d\\d, by the time that its steps took so far")

def reopens(w):
  """A wish that opens again while he looks stands there once, with its reason, and as much air is under it as between other rows."""
  w.resize(88, 40); w.until("to main +script"); w.type("Make a red door.\r"); w.until("[●✓] Make a red door +\\d\\d:"); (w.room / "go").touch(); w.until("Reopened: the hinge broke"); w.rest(0.5)
  rows = [row.strip() for row in w.text().split("\n")]
  assert len(re.findall(r"Make a red door +\d\d:", w.text())) == 1, "it stands there twice:\n" + w.text()
  n = next(n for n, row in enumerate(rows) if "the hinge broke" in row); assert not rows[n + 1] and rows[n + 2], "the air under it:\n" + w.text()

def titles(w):
  """The number of a wish is for commands and between agents: in a message he reads its title there, also while it is written, and a press opens it. All steps of it are done, so its row says what it waits for."""
  w.resize(160, 44); w.until("to main +script"); w.type("Make a red door. Paint the wall blue.\r"); w.until("Of Make a red door nothing is left, and Paint the wall blue waits"); w.shown("titled")
  w.until("Make a red door +to be checked"); assert "wish2 stays" in w.text(), "a command lost its number:\n" + w.text()
  w.press(*w.find("Paint the wall blue waits")); w.until("(?s)Wishes +esc.*Open +2\\b"); w.until("› ?Paint the wall blue|Paint the wall blue +main"); w.until("Make a red door +to be checked")

WINDOWS = {"titles": ("""if "begun" not in globals():
  begun = True
  await wish("Make a red door"); await wish("Paint the wall blue"); await wish("")
  await progress("wish1", ["Cut it", "Hang it"], done=2)
  say("Of wish1 nothing is left, and `wish2` waits.\\n\\n```\\nwish2 stays\\n```")
await bash("sleep 600")""", titles), "fits": ("""if "begun" not in globals():
  begun = True
  for said in "Make a red door", "![shot.png](/tmp/shot.png)": await wish(said, of="new")
  for n in range(39): await wish(f"Paint door {n}", of="new")
  await progress("wish1", ["Cut the wood", "Sand each side", "Paint the frame"], done=2)
  await prove_wish("wish1", "true", "Open it with one hand, and " + "look at how the light falls on it, " * 6)
  say("sorted " + "it")""", fits), "reopens": ("""if "begun" not in globals():
  begun = True
  await wish("Make a red door"); await wish("")
  await prove_wish("wish1", "true", "Open it with one hand")
  await bash("until [ -e go ]; do sleep .1; done")
  await reopen_wish("wish1", "the hinge broke")
await bash("sleep 600")""", reopens), "paces": ("""if "begun" not in globals():
  begun = True
  await wish("Paint the doors"); await wish("")
  await progress("wish1", [f"Paint door {n}" for n in range(60)])
  await bash("sleep 6; until [ -e one ]; do sleep .1; done"); await progress("wish1", done=1)
  await bash("until [ -e many ]; do sleep .1; done"); await progress("wish1", done=59)
await bash("sleep 600")""", paces), "replans": ("""if "begun" not in globals():
  begun = True
  await wish("Make a red door"); await wish("")
  await progress("wish1", ["Cut it", "Sand it", "Paint it", "Dry it", "Hang it"], done=1)
  say("began " + "it"); await bash("sleep 600")
else:
  left = next((t[1] for t in reversed(history) if t[0] == "wish1"), "").rpartition("in this order: ")[2]
  if "Dry" not in left: say("I go by " + left)
  await bash("sleep 600")""", replans), "closes": ("""await config("kits.wishes.push", False, place="session")  # else the list wakes it before his word
await config("kits.wishes.tries", False, place="session")  # who tries what is done says one thing alone here, again and again
for said in "Make a red door", "Paint the wall blue", "Every page opens in a second": await wish(said)
await wish("")
say("sorted " + "it")
---
await prove_wish("wish1", "true", "Open it with one hand")
await bash("until test -e go; do sleep 0.1; done")
await prove_wish("wish2", "true", "Look at the wall")
await prove_wish("wish3", "true", "Open the last page: it stands at once")
await reopen_wish("wish1", "the hinge broke")
await bash("touch over; sleep 600")
---
say("noted")""", closes), "held": ("""if me.name == "main":
  await wish("Make a red door")
  await wish("Paint the wall blue")
  await wish("")
  work = ask(str, "Build wish1, the door", await start_agent("look"))
  say("look has the door")
else:
  await bash("until test -e go; do sleep 0.1; done")
  answer("built")
---
say("noted")""", held), "follows": ('kits["wishes"]._own["again"] = 0  # a minute goes by, after which a word looks where the list stands\nsay("noted")', follows)}
WINDOW_PLANTS = {"titles": ("if of_id(m[0]): made_ +=", "if False: made_ +="), "paces": ("+ each * (left - 1)", "+ 999"), "fits": ("room -= sum(1 if type(node) is str else tall(node) for node in made)", "room -= 1"), "follows": ('own.before = found.get("list", "")', 'own.before = ""'), "reopens": ('.get("ended", 0) <= one[1]["ended"])', '.get("ended", 0) <= float("inf"))'), "replans": ('case "Drop it": del steps[n]', 'case "Drop it": pass'), "closes": ('f"back {int(me.now)}" if k in late and len(late) > 1 else ', ""), "held": ('name in ("main", me.first) or works_(name)', "True")}

def silent(texts, Walk):
  """Who works on a wish and says nothing is asked after 20 minutes of work how it goes, once for all his wishes. A rest is no work, and with no wish nobody asks."""
  told = lambda w: sum("people read nothing of it" in text for name, text in w.furb.history + w.furb.inbox if name == "wishes")
  def works(w, minutes):
    for _ in range(minutes // 4):
      if not w.replies_open(): w.say(""); w.settle()
      w.now += 240; w.does("print('on')")
  w = _begun(texts, Walk)
  w.disk = {PATH: _put({"id": "wish1", "agent": "agent1", "words": "paint the red door"}, {"id": "wish2", "agent": "agent1", "words": "sell the house"})}; w.settle()
  works(w, 16)
  if told(w): return "it is asked how it goes before 20 minutes"
  works(w, 12)
  if told(w) != 1 or "on wish1, wish2, and" not in str(w.furb.history + w.furb.inbox): return f"after 28 minutes in silence it is asked {told(w)} times"
  works(w, 8); w.does("say('the door dries'); print('on')"); works(w, 12)
  if told(w) != 1: return "it told people how it goes, and is asked all the same"
  w.now += 3 * 3600; works(w, 4)
  if told(w) != 1: return "a rest counts as work"
  works(w, 20)
  if told(w) != 2: return f"it is silent again, and is asked {told(w)} times in all"
  if not w.replies_open(): w.say(""); w.settle()
  w.does("for id in ('wish1', 'wish2'): await assign_wish(id, after='the wall is dry')"); works(w, 40)
  if told(w) != 2: return "all wait for something, and it is asked how they go"
  w = _begun(texts, Walk); works(w, 40)
  if told(w): return "it is asked how a wish goes, and it has none"

def tried(texts, Walk):
  """Somebody fresh says how the person will try a wish, and who works on it reads that. A run that held before he said it again proves nothing the first time."""
  w = _begun(texts, Walk); read = lambda: str(w.furb.history + w.furb.inbox)
  w.say(""); w.settle(); w.does("""asked = []
class Fresh:
  async def start_agent(*_, **__): return 'tries'
  async def consult(kind, text, who):
    asked.append(text)
    if len(asked) == 4: raise Refused('no model answers')
    return ['Open it with one hand', 'Look at it by night']
  async def agents(): return []
kits['agents'] = Fresh
await wish('message 0')
await wish('')""")
  if [r.get("tries") for r in rows(w)] != [["Open it with one hand", "Look at it by night"]] or read().count("- Open it with one hand") != 1: return f"who works on a wish reads no way to try it: {rows(w)}"
  if not w.replies_open(): w.say(""); w.settle()
  w.does("await prove_wish('wish1', 'proof', 'Open it')")
  w.step("message", "@ada", "", "", "It sticks still."); w.settle(); w.does("await wish('It sticks still.', of='wish1')"); w.settle()
  if not w.replies_open(): w.say(""); w.settle()
  w.does("print('words', asked[-1].count('It sticks still.'), len(asked))")
  if [r["state"] for r in rows(w)] != ["open"] or "words 2 2" not in read(): return f"what he said again is not looked at anew: {rows(w)}, {w.furb.history[-3:]}"
  if not w.replies_open(): w.say(""); w.settle()
  w.does("await prove_wish('wish1', 'proof', 'Open it')")
  if [r["state"] for r in rows(w)] != ["open"] or "ended well before too" not in read(): return "the run that held before he said it again ends the wish once more"
  if not w.replies_open(): w.say(""); w.settle()
  w.does("await prove_wish('wish1', 'proof', 'Open it')")
  if [r["state"] for r in rows(w)] != ["done"]: return "a run that plays more by now ends no wish"
  w.disk[PATH] = _put({"id": "wish1", "agent": "agent1", "with": ["look"], "words": "paint the red door"}); w.step("message", "@ada", "", "", "Red as a rose."); w.settle(); before = len(w.talks)
  w.does("await wish('Red as a rose.', of='wish1')")
  if "Open it with one hand" not in str(w.talks[before:]): return f"who works on it by now hears nothing: {w.talks[before:]}"
  w.step("message", "@ada", "", "", "Oil the hinge too."); w.settle(); w.does("await wish('Oil the hinge too.')\nawait wish('Oil the hinge', rule=True, of='new')")
  for _ in range(2):
    if not w.replies_open(): w.say("")
    w.settle(); w.does("print('on')"); w.settle()
  if not w.replies_open(): w.say(""); w.settle()
  w.does("print('asked', len(asked))")
  if "asked 4" not in read() or len(rows(w)) != 3 or rows(w)[1].get("tries"): return f"with no answer, or for a rule: {rows(w)}, {w.furb.history[-3:]}"

def rounds(texts, Walk):
  """The list counts the rounds until he takes a thing, and how often he comes back to it, for the numbers of the kit learn. A row from before gets neither, since nobody knows what came before."""
  w = _begun(texts, Walk); got = lambda n=0: [rows(w)[n].get(k) for k in ("rounds", "again")]
  w.disk[PATH] = _put({"id": "wish1", "agent": "agent1", "words": "an older thing", "at": 5})
  w.say(""); w.settle(); w.does("await wish('message 0')\nawait wish('of ada', of='wish2')")
  if got(1) != [1, None]: return f"what he said in one breath counts as {got(1)}"
  w.now += 700
  if not w.replies_open(): w.say(""); w.settle()
  w.does("await wish('message', of='wish2')")
  if got(1) != [1, 1]: return f"what he added to an open wish counts as {got(1)}"
  if not w.replies_open(): w.say(""); w.settle()
  w.does("await prove_wish('wish2', 'proof', 'look at it')\nawait reopen_wish('wish2', 'it broke')\nawait wish('message', of='wish1')")
  if got(1) != [2, 1]: return f"a wish that was done and opened again counts as {got(1)}"
  if got() != [None, None]: return f"a row from before counts as {got()}"

SCENES = {"the rounds of a wish": rounds, "how he will try it": tried, "an agent at rest that looks at its list": read_once, "an expert keeps a wish": stays, "a project that moved": moves, "who works and says nothing": silent, "a project of somebody else": elsewhere, "a second session in the folder": later_session, "what he never said": unsaid, "an agent has a new name": named, "work comes from outside": outside, "a person asks for work": owed, "a proof that lasts": played, "whether he has what ended": used, "a proof that lasts and has a place": lambda *x: played(*x, heavy=True), "what ends says what can be tried": tells, "a goal is reached": reached, "a list that came with a project": came, "a report is handed over": judged, "an image comes with a wish": pictured, "a goal that does not move": stuck, "a goal is stopped": halted, "what cannot be written or asked": refused, "what is no goal": idle_goals, "an answer frees a wish while the list is read": freed, "a wish is with another one before its agent rests": taken, "an agent has what its asks name": holds, "two have one wish": beside, "nobody works on a wish": lost, "a wish is given to another one": assigned, "who works says how far it is": goes, "two agents hear nearly the same": nearly, "an agent that begins bare": bare, "furb itself speaks to an agent": itself, "a wish is said again, and somebody else ends it": gathers, "a rule for each folder": reaches, "one list for all worktrees": shares, "a wish comes while it is proved": raced, "a wish ends by a proof": proves, "the end of a wish answers him": answers, "an agent rests with a list": rests, "a copy goes on beside its source": copied, "a copy of one who looks for the list": copied_looking, "an agent rests beside a command": apart, "a list lasts": lasts, "a note beside a list that is forgotten": noted, "only what a person said": owns, "in the words of the agent": meant, "changes at once": meets, "a broken list": broken, "what he writes beside the wishes": remarks, "a list whose project is gone": seeks}

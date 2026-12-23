"""What people want stands on one list, only in words that a person said, and nothing leaves it: each wish ends by a proof, by the word of
who wished it, or by his words that take it back. An agent that rests has sorted each message, and it knows each wish that is open for it."""
import json, re, tomllib
LAST = "said = [t[1] for t in history if t[0][0] == '@'][-1:]\n"
PROGRAMS = [
  LAST + "for one in said: await wish(one[:12])\nawait wish('')", LAST + "for one in said: await asyncio.gather(wish(one[:9]), wish(one[-7:], rule=True), wish(one[:7] + ' … ' + one[-4:]))",
  "await wish('what nobody said')", "await wish('')", "await prove('wish1', 'proof')", "await prove('wish1')", "await prove()", "await drop('wish2', 'message 0')", "await drop('wish1', 'what nobody said')",
  "await reopen('wish1', 'it broke')", "print(await wishes(every=True))", "print(await messages('wish1'))", "print(await messages('of ada|x'))", LAST + "for one in said: answer(await wish(one[:12]))", LAST + "for one in said: await wish(one[-5:], of='wish1')", LAST + "for one in said: await wish(one[:10], everywhere=True)",
]
COMMANDS = ["/wish the words of a command", "/prove wish1", "/drop wish2", "/reopen 1", "/wishes", "/prove"]
PATH, RULES = ".furb/wishes/list.toml", "$FURB_HOME/wishes/rules.toml"
# For check/commands.py: what stands before each command, the words that fit, and those that an agent cannot leave out though a person can.
BEGUN = "await wish('hello')"
OURS = {("wish", "words"): ("hell", "hell"), ("wish", "source"): ("hell", "hell"), ("prove", "id"): ("wish1", "wish1"), ("drop", "id"): ("wish1", "wish1"), ("drop", "why"): ("hello", "hello"), ("reopen", "id"): ("1", "1")}
LINES = {
  "/wish a red door": {"words": "a red door"}, "/drop wish3 not blue": {"id": "wish3", "why": "not blue"}, "/drop wish3 why=not blue": {"id": "wish3", "why": "not blue"}, "/drop wish3": {"id": "wish3"},
  "/wish of=wish3 a red door": {"of": "wish3", "words": "a red door"}, "/reopen wish3 it broke again": {"id": "wish3", "why": "it broke again"}, "/prove wish3 test -f door": {"id": "wish3", "command": "test -f door"},
}
ALWAYS = {("prove", "id"), ("prove", "command"), ("drop", "why")}
PLANTS = [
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
  ("an agent drops a wish by itself", 'why=why if _person() or _speaker(why) else ""', "why=why"),
  ("a wish is done though its command failed", "(await _proof(command, cwd)).strip()", "str((await asyncio.gather(_proof(command, cwd), return_exceptions=True))[0])"),
  ("a test that fails and says nothing proves a wish", "(got := await run).code:", "(got := await run).code not in (0, 1):"),
  ("a command that was cut proves a wish", "(got := await run).code:", "(got := await run).code not in (0, 141):"),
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
  ("a copy sorts what was said to its source", '  _own["said"] = []\n  await _look()\n', "  await _look()\n"),
]

def rows(walk): return [{"id": "", "state": "open", **r} for r in tomllib.loads(walk.disk.get(PATH, "")).get("wish", [])]

def laws(walk):
  now, was, law = {r["id"]: r for r in rows(walk)}, getattr(walk, "wishes", {}), walk.law
  faults = [t for t in walk.furb.history + walk.furb.inbox if t[0] in ("_created", "_came", "_later", "_heard", "_replied", "_rests")]
  law(not faults, "wishes", "a hook fails:", faults)
  law(len(now) == len(rows(walk)), "wishes", "two have one name", [r["id"] for r in rows(walk)])
  law(not was.keys() - now.keys(), "wishes", "gone from the list are", was.keys() - now.keys())
  heard = [" ".join(text.split()) for text in [e[4] for e in walk.told if e[0] == "message"] + [e[2] for e in walk.told if e[0] == "command"] + [str(e[3]) for e in walk.told if e[0] == "answered"]]
  spoke = lambda words: any(all(p.strip() in text for p in words.split("…")) for text in heard)
  for id, r in now.items():
    for words in [r["words"], *r.get("also", [])]: law(r.get("source") or spoke(words), "wishes", "nobody said", words)
    if r["state"] == "done":
      law(r.get("saw"), "wishes", id, "is done with no proof")
      law("it failed" not in r["saw"] and "Refused" not in r["saw"], "wishes", id, "is done, and its proof said", r["saw"])
      if "says so" in r["saw"]: law(any(kind == "command" or kind == "done" and words[0].startswith("ask") and words[1] is True for kind, *words in walk.told), "wishes", id, "is done, and nobody said so")
    if r["state"] == "dropped" and r.get("why"): law(spoke(r["why"]), "wishes", id, "was dropped by", r["why"], "which nobody said")
  walk.wishes = now

def asked(walk):
  """Who is asked knows each wish that was open for it when it last looked, and once how the list works."""
  own = walk.furb.me.wishes
  if walk.told[-1][0] == "kit": return
  mine = [r for r in tomllib.loads(own["text"]).get("wish", []) if r["state"] == "open" and r["agent"] == walk.furb.me.name and r.get("tree", "") == own.get("tree", "")]
  read, told = ("\n".join(text for name, text in walk.furb.history if name in names or not names) for names in ((), ("wishes",)))
  for r in mine: walk.law(re.search(rf"\b{r['id']}\b", read), "wishes", r["id"], "is open, and what is read names it nowhere")
  walk.law(told.count("What people want of you") < 2, "wishes", "how the list works is told twice")

def finish(walk):
  """At rest each message that was read is sorted, or its agent was told that it stands on no list, and no wish waits that it was not asked about."""
  own, furb = walk.furb.me.wishes, walk.furb
  walk.law(not [one["text"] for one in own["said"]], "wishes", "at rest these are not sorted:", own["said"])
  open_ = {r["id"] for r in tomllib.loads(own["text"]).get("wish", []) if r["state"] == "open" and r["agent"] == furb.me.name and r.get("tree", "") == own.get("tree", "")}
  walk.law(open_ == own["asked"], "wishes", "at rest there are open", open_, "and it was asked about", own["asked"])

def _begun(texts, Walk, *kits):
  w = Walk(texts, ["wishes", *kits])
  w.reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  def settle(proof=0, person=True):
    """End each call but a reply, a proof with that code and a question with that answer."""
    for _ in range(60):
      rest = [(n, a) for n, a in w.open.items() if a[0] != "reply"]
      if not rest: return
      name, (kind, _, words) = rest[0]
      if kind == "bash" and "grep -rl" in words[0]: w.give(name, [0, "\n".join("./" + path.rpartition("/")[2] for path in w.disk if "/said/" in path)]); continue
      w.give(name, person if kind == "ask" else [proof, "it holds" if not proof else "" if words[0][:5] == "test " else "it failed"] if kind == "bash" else w.good(kind, words))
  def does(code, **how): w.give(w.reply(), [code, 100]); settle(**how)
  w.settle, w.does, w.replies_open = settle, does, lambda: [n for n, a in w.open.items() if a[0] == "reply"]
  return w

def proves(texts, Walk):
  """A wish ends by a command that holds or by the yes of who wished. A proof that fails later opens it again."""
  w = _begun(texts, Walk); state = lambda: [r["state"] for r in rows(w)]
  w.say(""); w.settle(); w.does("await wish('message 0'); await wish('of ada')")
  if state() != ["open", "open"]: return f"two wishes are {state()}"
  for command, code in ("check", 1), ("test -f a", 1), ("test -f a | b", 141): w.does(f"await prove('wish1', '{command}')", proof=code)  # bash raises for the first alone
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
  w.command("/prove wish1"); w.settle()
  if told("You rest") != 2: return "a person ended one wish, and the agent does not go on with the other"

def copied(texts, Walk):
  """What a person said to an agent is sorted by that one, and its copy is told to sort only what is said to itself."""
  w = _begun(texts, Walk)
  w.say(""); w.settle(); w.copy(); w.settle()
  w.say(""); w.settle(); w.does("say('hello')"); w.say(""); w.settle()
  told = [text for name, text in w.furb.history if name == "wishes" and "stands on no list" in text]
  if len(told) != 1 or "message 1" not in told[0] or "message 0" in told[0]: return f"the copy is told {told}"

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
  if len(told) != 1 or not all(x in told[0] for x in ("wish1 is open: message 0", "wish2 holds always: of ada", "await prove(")): return f"after a compaction there stands {told}"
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

def noted(texts, Walk):
  """A note on a message that was passed over waits while the past is forgotten. It is not the list, so the list is told again."""
  w = _begun(texts, Walk); w.say(""); w.settle(); w.does("await wish('message 0'); await wish('of ada'); await wish(''); say('kept')")
  if w.replies_open(): w.does("say('noted')")
  w.say(""); w.settle(); w.does("say('hello')")
  if "stands on no list" not in str(w.furb.inbox): return "no note waits, so this proves nothing"
  w.command("/forget keep=[] in short"); w.settle(); w.say(""); w.settle()
  if "wish1 is open: message 0" not in str(w.furb.history): return f"the list is gone: {w.furb.history}"

def owns(texts, Walk):
  """An agent puts nothing on the list that nobody said, and takes nothing off it by itself."""
  w = _begun(texts, Walk); w.say(""); w.settle(); w.does("await wish('message 0')\nawait wish('')")
  for code in "await wish('what nobody said')", "await drop('wish1', 'what nobody said')", "await drop('wish1')":
    if not w.replies_open(): w.say(""); w.settle()
    w.does(code)
    if [r["state"] for r in rows(w)] != ["open"]: return f"after {code} the list holds {rows(w)}"
  w.does("await drop('wish1', 'of ada')")
  if rows(w)[0]["state"] != "dropped": return "the words of a person take no wish back"
  w.command("/reopen wish1"); w.settle(); w.command("/drop wish1 not blue"); w.settle()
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

def gathers(texts, Walk):
  """What a person says again joins his wish and opens it. An agent that never heard him must read all that he said of it before it can end it."""
  w = _begun(texts, Walk); w.say(""); w.settle(); w.does("await wish('message 0')\nawait wish('')"); w.does("await prove('wish1', 'check')")
  if rows(w)[0]["state"] != "done": return f"after a proof the list holds {rows(w)}"
  w.say(""); w.settle(); w.does("await wish('message 1', of='wish1')\nawait wish('')")
  if (rows(w)[0]["state"], rows(w)[0].get("also"), len(rows(w))) != ("open", ["message 1"], 1): return f"what is asked again gives {rows(w)}"
  kept = {path: text for path, text in w.disk.items() if "/said/" in path}
  if [text[:9] for text in kept.values()] != ["message 0", "message 1"]: return f"of two messages there are kept {kept}"
  new = _begun(texts, Walk); new.disk = {**kept, PATH: w.disk[PATH]}; new.told[:0] = [e for e in w.told if e[0] == "message"]; new.said = []; new.settle()
  new.step("ask", "ask9", "int", "work", []); new.settle(); new.does("await prove('wish1', 'check')")
  if rows(new)[0]["state"] != "open" or not all(text in str(new.furb.history) for text in kept.values()): return f"an agent that never heard him ends his wish: {rows(new)}, and it read {new.furb.history}"
  new.does("await prove('wish1', 'check')")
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
  new.command("/drop rule1 not blue"); new.settle()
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
  w.command("/prove wish1"); [name] = [n for n, a in w.open.items() if a[0] == "files" and str(a[1]).startswith("command")]; got = w.good("files", w.open[name][2])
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

SCENES = {"an agent that begins bare": bare, "furb itself speaks to an agent": itself, "a wish is said again, and somebody else ends it": gathers, "a rule for each folder": reaches, "one list for all worktrees": shares, "a wish comes while it is proved": raced, "a wish ends by a proof": proves, "an agent rests with a list": rests, "a copy goes on beside its source": copied, "an agent rests beside a command": apart, "a list lasts": lasts, "a note beside a list that is forgotten": noted, "only what a person said": owns, "changes at once": meets, "a broken list": broken}

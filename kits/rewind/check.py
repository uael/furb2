"""The files of a moment come back with it, and what another hand changed stays."""
import json, os, re, signal, struct, subprocess, time
PROGRAMS = ["print(await rewind())", "await rewind('none')"]
LINES = {"/rewind reply45 that way fails": {"to": "reply45", "note": "that way fails"}, "/unsay 3": {"row": 3}, "/revert back=yes write1": {"back": True, "name": "write1"}}
class Waits:
  """The row of words that wait at this moment, as a program writes it: those that a person said before are read once a program runs."""
  def __repr__(self): return "waits_(asking.get().who)"
WORDS = {("revert", "name"): ("write1", "write1"), ("unsay", "row"): ("903", Waits())}
ALWAYS = {("unsay", "row")}
BEGUN = """me.rewind["wrote"] = {"write1": ["a.txt", ".", False, [[0, ["a.txt text"], 0, ["a.txt text"]]]]}
def waits_(who, row=904):
  inbox.append(["said", "red"])
  me.rewind.setdefault("new", {})[row] = [who, inbox[-1], "room", "red"]
  return row
waits_("@ada", 903)"""  # a change to take back, and words that nobody read: behind each reply that ran
PLANTS = [
  ("a copy waits for a lock that its source holds", "  _coming = asyncio.Lock()\n", "  pass\n"),
  ("the files are read again at each program with which furb begins an agent", 'kind == "first_programs" and words[0] not in (*_START, "answer()")', 'kind == "first_programs"'),
  ("words that he took back are read", "if t is not turn and t[0] != program.get()]", "if t[0] != program.get()]"),
  ("words that a reply answers are taken back", " and not any(_row(one) > row for one in read)", ""),
  ("what waited for words that he took back waits for ever", "  _moved()  # what waited", "  # what waited"),
  ("nobody else is answered once one took his words back", "  p.unread = bool(left)\n", "  p.unread = False\n"),
  ("what he wrote right after a command counts as its work", "0.05 if at % 1 else 2", "2"),
  ("words on which every reply failed stay for good", ' - {*me.rewind.get("failed", [])}', ""),
  ("a reply that broke in its middle read nothing", 'not getattr(names.get(id), "parts", True)', "True"),
  ("what asked for his words still names them", 't[0] != "turn" and (t[0][:5] != "reply" or t[0] in read)', "True"),
  ("no kit hears that words were taken back", '  for f in hooks["unsaid"]: start(f, row, who, text)\n', ""),
  ("a row where nothing waits is taken as one", "if row not in b or b[row][0] != who", 'if b.get(row, [""])[0] != who'),
  ("a change is taken back over a later one", "if spot not in spots and len(spots) != 1:", "if False:"),
  ("several changes are taken back in the order in which they came", "reverse=not back)", "reverse=False)"),
  ("a new file that changed since goes", "if now is not None and now.splitlines(True) != hunks[0][3]: raise", "if False: raise"),
  ("a new file is taken for a change of an old one", "b[id] = [path, at, before is None, None]", "b[id] = [path, at, False, None]"),
  ("a write that was refused counts as one that made its file", 'pop(id, None)) or error: return', 'pop(id, None)): return'),
  ("a write over a file that stood there counts as one that made it", 'else "unknown"\n', 'else None\n  before = None\n'),
  ("a file whose text of before is not known is taken back", "if hunks is None: raise", "if False: raise"),
  ("a file that rm could not delete counts as gone", "      if got[0]: raise", "      if False: raise"),
  ("what one change after the other took back is not undone", 'if (now := _there(id)) != _there(id, to)', 'if _there(id) and not (now := _there(id, to)) and (now := True)'),
  ("the room waits for an answer to words that he took back", "  if text in p.words:", "  if False:"),
  ("what another hand changed is taken back", "for path, how in change.items() if path not in others}", "for path, how in change.items()}"),
  ("the model is asked before its files are back", "stdin=there, before_reply=True)", "stdin=there)"),
  ("the model is asked before the files of a message are kept", ', hold=int(len(b["off"].get(me.cwd, "yes")) > 2))', ')'),
  ("files that take long to read are read again at each reply", "- began) > 1 else 0", "- began) > 99 else 0"),
  ("one slow look has the files read seldom also once they are read at once again", "- began) > 1 else 0", '- began) > 1 else b.get("next", 0)'),
  ("the files of a word of a person are not kept, since they were read a short time before", 'if kind != "ask" and began', 'if began'),
  ("a message of an agent has the files read at once, however long that takes", '"ask" if by[:1] == "@" else "reply"', '"ask"'),
  ("the files of an ask of a person are not kept, since it is taken for one of an agent", "by = who if len(text) == 1 else text[-1]", "by = who"),
  ("the first answer waits until all files are read", "before_reply=hold)", "before_reply=bool(hold))"),
  ("files that were read while a program worked count for the moment before it", 'if a.before_reply or works == b["works"]:', "if True:"),
  ("a command that a kit runs for itself counts as work", "if a.by and a.what == (kind, words)), None)", "if a.what == (kind, words)), None)"),
  ("files that were not kept come back as another moment had them", " or then and not then[0][0]:", ":"),
  ("a person reads a row in place of his words", "if said else", "if 0 else"),
  ("who brings back what he left reads a row", 'if to in given.get("undos", ()) else', "if 0 else"),
  ("who brings back a way that he left before the last one reads a row", '[*me.rewind.get("undos", []), undo]', "[undo]"),
  ("a copy begins after its moment", '"before": row}', '"row": row}'),
  ("an agent whose files stayed does not know that its work is done", "[*told, DONE]", "told"),
  ("an agent whose files stayed loses them", "    if not put:\n", "    if False:\n"),
  ("the note of a going back is lost", "undoes it.\\n{given['note']}", "undoes it."),
  ("the files are kept again at each reply", '  b["dirty"] = any(', '  b["dirty"] = True or any('),
  ("a large file that changed is named to nobody", "    if large: told", "    if 0: told"),
  ("who goes back does not read how many commands ran", '.append(loop().row)\n', '\n'),
  ("the commands that an agent went back from are forgotten", '"ran": ran,', ""),
  ("a repository that a command began is seen a minute later", 'off[1] > began and (kind != "ask" or off[2:] in ([], [b["works"]]))', "off[1] > began"),
  ("a folder that is never kept is looked at after each command", '(kind != "ask" or off[2:] in', '(off[2:] in'),
  ("what a command changed is lost when the files were read too late for a moment", '    b["base"] = [', '    b["other"] = ['),
  ("what changed at rest is taken for work", '    if works == me.rewind["works"]: await _keep("rest")', "    pass"),
  ("what he sends while a look runs goes with what he left", "  if not past: await asyncio.gather", "  await asyncio.gather"),
  ("what changed while no command ran is taken back", "    for path in away: del mine[path]\n", ""),
  ("what a command wrote that went on until he went back stays", "one[1:] = [_now()]  # what ran", "one[1:] = one[:1]  # what ran"),
  ("the times of its commands are lost with what it goes back from", '"spans": given.get("spans", [])', '"spans": []'),
  ("files that nobody could copy are written over", 'unread[place] = now[4]', 'pass'),
  ("what he set by a command goes with the talk", '  await _switched(given.get("stays", {}))\n', ""),
  ("the model is asked before the kits that he turned on are back", 'call("kit", name, before_reply=True)', 'call("kit", name)'),
  ("a rest while the files come back makes them the change of another hand", "  works = me.rewind[\"works\"]\n  async with", "  return await _keep(\"rest\")\n  async with"),
]

def files(walk): return {".git/HEAD": "ref: refs/heads/main"}

def follows(texts, Walk):
  """A person speaks, the agent works, a person changes a file while it rests, the agent works again, and then it goes back to the start."""
  w = Walk(texts, ["rewind"]); done = []
  def git(tree, differs=()):
    """Do what git does until none of it is asked any more."""
    differs = [*differs]
    while one := next(((n, a[2]) for n, a in w.open.items() if a[0] == "files" or a[0] == "bash" and "furb keeps the files" in a[2][0]), None):
      name, (what, given, *_) = one
      if "keep.sh keep" in what: got = f"\n{w.rows} 30000000 huge\t\n{tree}\nhead\n/top\n"
      elif "keep.sh differs" in what: got = differs.pop(0)
      elif "keep.sh times" in what: got = "".join(f"{at - {'peer': 500, 'late': 50}.get(path, 1000)}\n" for path in given.split("\0")[:-1])
      elif type(what) is list: w.give(name, w.good("files", w.open[name][2])); continue
      else: got = ""
      done.append(("keep" if "keep.sh keep" in what else "differ" if "keep.sh differs" in what else "times" if "keep.sh times" in what else "drop" if "keep.sh drop" in what else "put", " ".join(what.partition("  #")[0].split()[6:]), given))
      if done[-1][0] in ("drop", "put") and any(a[0] == "reply" for a in w.open.values()): return "the model is asked before the files are back"
      w.give(name, [0, got])
  def works(tree):
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('work'); say('done')", 100])
    w.give(next(n for n, a in w.open.items() if a[2][:1] == ["work"]), [0, "ok"])
    git(tree)
  first = w.rows + 1
  w.say("")
  if any(a[0] == "reply" for a in w.open.values()): return "the model is asked before the files are kept"
  git("t1"); works("t2"); w.say(""); git("t3"); works("t4")
  w.say(""); git("t4"); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('late')", 100])  # it runs when the agent goes back
  if (kept := [what for what, *_ in done]) != ["keep"] * 5: return f"for five moments of the files there ran {kept}"
  done.clear(); w.open.clear()
  ran, w.furb.me.rewind["ran"] = w.furb.me.rewind["ran"], []  # the log is played again up to the moment, where none had run
  at = w.furb.kits["rewind"]._now()  # the commands ran 1,000 seconds ago, the last one began 100 seconds ago, and somebody else wrote between
  spans = [[at - 100, *ends] if len(ends) > 1 else [at - 1000, at - 1000] for _, *ends in w.furb.me.rewind["spans"]]
  w.step("back", first, "script", [*w.open], {"to": first, "undo": w.rows, "note": "that way fails", "files": True, "spans": spans, "watch": at - 2000, "marks": w.furb.me.rewind["marks"], "ran": ran, "who": "", "about": "", "by": "room"})
  if fault := git("t4", ["M\0own\0", "M\0a\0M\0own\0D\0made\0M\0peer\0M\0late\0A\0gone\0"]): return fault
  want = [("keep", "t4", ""), ("differ", "t2 t3", ""), ("differ", "t4 t1", ""), ("times", "/top", "a\0made\0peer\0late\0"), ("drop", "/top", "made\0"), ("put", "t1", "a\0late\0gone\0"), ("keep", "", "")]
  if done != want: return f"git is asked for {done}"
  told = " ".join(text for name, text in w.furb.history if name == "back")
  if not all(one in told for one in ("that way fails", "a, made, late, gone", "at rest: own", "ran when they last changed: peer", "as they are: huge", "3 commands ran since. What they changed elsewhere stays.")): return f"the agent reads {told}"
  if len(w.furb.me.rewind["ran"]) != 3: return "it went back, and the commands that ran are counted no more"

def spares(texts, Walk):
  """The files take ten seconds to read. Then a reply, a rest and a word of another agent read none for some minutes, and a word of a person does."""
  w = Walk(texts, ["rewind"])
  looks = lambda: [n for n, a in w.open.items() if a[0] == "bash" and "keep.sh keep" in a[2][0]]
  def answers():
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('work')", 100])
    w.give(next(n for n, a in w.open.items() if a[2][:1] == ["work"]), [0, "ok"])
  def read(took=10): w.now += took; w.give(looks()[0], [0, "\n\nt1\nhead\n/top\n"])
  w.say(""); read()
  while w.clock is not None and w.clock <= w.now: w.tick()
  answers()
  if looks(): return "a reply reads the files again right after a look that took ten seconds"
  w.step("message", "judge", "", "", "news")
  if looks(): return "a word of another agent reads the files again right after a look that took ten seconds"
  if len(w.furb.me.rewind["marks"][-1][2]) < 5 or w.furb.me.rewind["marks"][-1][2][0]: return "a moment whose files nobody read has the files of another one"
  w.say("")
  if len(looks()) != 1: return "the files of a word of a person are not kept"
  read(0.2); w.step("message", "judge", "", "", "news")
  if not looks(): return "the files that are read at once again are read seldom, since one look before took long"
  while looks(): read()
  w.now += 300; answers(); w.step("message", "judge", "", "", "news")
  if not looks(): return "the files are never read again for the work of the agent"
  while looks(): read()
  w.step("ask", "ask900", "str", "the work", [], "judge")
  if looks(): return "an ask of another agent reads the files again right after a look that took ten seconds"
  w.step("ask", "ask901", "str", "the work", [], "@ada")
  if len(looks()) != 1: return "the files of an ask of a person are not kept"

def comes(texts, Walk):
  """The agent comes to rest while its files go back. What went back is no change of another hand, so to bring back what was left brings the files too."""
  w = Walk(texts, ["rewind"]); w.say(""); w.open.clear(); disk, first, undo = ["t2"], w.rows, w.rows + 9; w.rows = undo
  kept = lambda tree: [tree, "head", "/top", w.furb.me.cwd, ""]
  def back(to, undo, marks):
    w.open.clear(); w.step("back", to, "script", [], {"to": to, "undo": undo, "note": "", "files": True, "marks": marks, "ran": [], "who": "", "about": "", "by": "room"}); rests = True
    while one := next(((n, a[2]) for n, a in w.open.items() if a[0] == "bash" and "furb keeps the files" in a[2][0]), None):
      name, (what, *_) = one
      if "keep.sh put" in what: disk[0] = " ".join(what.partition("  #")[0].split()[6:])
      w.give(name, [0, f"\n\n{disk[0]}\nhead\n/top\n" if "keep.sh keep" in what else "M\0a\0" if "keep.sh differs" in what else ""])
      if rests: w.step("rest"); rests = False
  back(first, undo, [[first, "ask", kept("t1")], [first + 1, "rest", kept("t2")]])
  if disk != ["t1"]: return f"it goes back, and the files are {disk}"
  if [kind for _, kind, _ in w.furb.me.rewind["marks"]][2:5] != ["ask", "ask", "rest"]: return f"nobody knows that it rests now: {w.furb.me.rewind['marks']}"
  back(undo, w.rows, w.furb.me.rewind["marks"])
  if disk != ["t2"]: return f"what was left comes back without its files: {[text for name, text in w.furb.history + w.furb.inbox if name == 'back']}"

def unread(texts, Walk):
  """The files cannot be read as it goes back: none is put back, and he reads why. After a rest whose files could not be read the time of a change still tells his from those of the agent."""
  for now, rest in ("", None), ("t4", ["", "", "", "", "20001 files are new"]), ("t4", ["", "", "", "", "work began", "t9"]):
    w = Walk(texts, ["rewind"]); w.say(""); w.open.clear(); first, asked = w.rows, []; w.rows += 9
    at = w.furb.kits["rewind"]._now()
    kept = lambda tree: [tree, "head", "/top", w.furb.me.cwd, ""]
    marks = [[first, "ask", kept("t1")], [first + 1, "reply", kept("t2")], *([[first + 2, "rest", [*rest[:3], w.furb.me.cwd, *rest[4:]]]] if rest else []), [first + 3, "ask", kept("t3")]]
    w.step("back", first, "script", [], {"to": first, "undo": w.rows, "note": "", "files": True, "marks": marks, "spans": [[at - 1000, at - 1000]], "watch": at - 2000, "ran": [], "who": "", "about": "", "by": "room"})
    while one := next(((n, a[2][0]) for n, a in w.open.items() if a[0] == "bash" and "furb keeps the files" in a[2][0]), None):
      asked.append(one[1])
      w.give(one[0], [0, f"\n\n{now}\nhead\n/top\n"] if "keep.sh keep" in one[1] and now else [1, "20001 files are new"] if "keep.sh keep" in one[1] else [0, "M\0a\0M\0his\0" if "keep.sh differs" in one[1] else f"{at - 1000}\n{at - 500}\n" if "keep.sh times" in one[1] else ""])
    told = " ".join(text for name, text in w.furb.history + w.furb.inbox if name == "back")
    if not now and (any("keep.sh put" in one or "keep.sh drop" in one for one in asked) or "stay as they are" not in told or "20001 files are new" not in told): return f"files of which no copy exists are written over, and the agent reads {told}"
    if now and ("in /top: a." not in told or "last changed: his" not in told): return f"after a rest that nobody could read the agent reads {told}"

def sends(texts, Walk):
  """He goes back while a look at the files still runs. The way back begins in that very step, so what he sends next is heard behind it, and not left with the rest."""
  w = Walk(texts, ["rewind"]); w.step("message", "@ada", "", "", "Write two"); row = w.rows
  if not any(a[0] == "bash" and "furb keeps the files" in a[2][0] for a in w.open.values()): return "no look runs, so this proves nothing"
  w.command(f"/rewind {row}")
  if not any(a[0] == "back" for a in w.open.values()): return f"the way back waits for {[a[0] for a in w.open.values()]}"

def stays(texts, Walk):
  """The talk goes back and the files stay: the agent reads which of them changed since, and that this work is done. None is put back."""
  for changed in True, False:
    w = Walk(texts, ["rewind"]); trees, first, asked = ["t1", "t2", "t2"] if changed else ["t1"] * 3, w.rows + 1, []
    def git():
      while one := next(((n, a[2]) for n, a in w.open.items() if a[0] == "files" or a[0] == "bash" and "furb keeps the files" in a[2][0]), None):
        name, (what, *_) = one
        if type(what) is list: w.give(name, w.good("files", w.open[name][2])); continue
        asked.append(what)
        tree = trees.pop(0) if "keep.sh keep" in what else ""
        w.give(name, [0, f"\n\n{tree}\nhead of {tree}\n/top\n" if tree else "M\0a\0A\0made\0D\0old\0"])
    w.say(""); git(); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('work')", 100])
    w.give(next(n for n, a in w.open.items() if a[2][:1] == ["work"]), [0, "ok"]); git(); w.open.clear(); asked.clear()
    w.step("back", first, "script", [], {"to": first, "undo": w.rows, "note": "", "files": False, "marks": w.furb.me.rewind["marks"], "ran": w.furb.me.rewind["ran"], "who": "", "about": "", "by": "room"}); git()
    if any("keep.sh drop" in one or "keep.sh put" in one for one in asked): return "files that should stay are put back"
    told = " ".join(text for name, text in w.furb.history + w.furb.inbox if name == "back")
    wants = ("in /top since then: a, made (new), old (deleted).", "HEAD was head of t1 then and is head of t2", "this work is done", "1 command ran since") if changed else ("none changed since then",)
    if not all(one in told for one in wants) or not changed and "work is done" in told: return f"the agent reads {told}"

def switches(texts, Walk):
  """What a person set by a command is no part of the talk: he goes back to before it, and the kits that he turned on, a plan, his absence, a bound and what he forbids stand as he left them. What he had ended comes not again."""
  every = ["choose", "guard", "plan", "rewind", "spending"]
  def moment(*lines):
    w = Walk(texts, every)
    for line in lines: w.command(line)
    return w
  def goes(w, on):
    """The step of the real call, at an agent as the log makes it again up to the moment: with the kits of that moment, and nothing that was set since."""
    w.say(""); w.command(f"/rewind {w.rows} files=no"); given = next(a[2][2] for a in w.open.values() if a[0] == "back")
    given = json.loads(json.dumps(given)); new = Walk(texts, on)
    new.kits = w.kits | new.kits
    new.step("back", 1, "script", [*new.open], given)
    while one := next((n for n, a in new.open.items() if a[0] == "kit"), None):
      name = new.open[one][2][0]
      if not new.furb.calls[one].before_reply: return new, "the model is asked before the kits are there"
      new.step("kit", *new.kits[name]); new.give(one, None)
    return new, ""
  states = lambda w: sorted(x["state"] for a in w.open.values() if a[0] == "ask" and a[2][0] == "@people" for x in a[2][3] if isinstance(x, dict) and "state" in x)
  for on in every, ["rewind"]:
    w, fault = goes(moment("/plan", "/away", "/read_only", "/budget 5"), on); me = w.furb.me
    if fault: return fault
    if (missing := {*every} - {*w.furb.kits}): return f"he goes back, and the kits {missing} are off"
    if not {"away", "budget", "plan"} <= {*states(w)} or me.read_only is not True or me.may != [5, 0]: return f"he goes back with {on} and there stand {states(w)}, read_only is {me.read_only} and it may spend {me.may}"
    if me.plan.of != "@ada" or me.away.of != "@ada": return f"the plan is of {me.plan.of}, and {me.away.of} is away"
  w, fault = goes(moment("/plan", "/plan no", "/away build it", "/read_only", "/read_only no"), every)
  if fault or {"away", "plan"} & {*states(w)} or w.furb.me.read_only: return f"what he had ended, or gave with a task, is there again: {fault}{states(w)}"

def copied_back(texts, Walk):
  """A copy that is made while the files of its source go back keeps files of its own all the same."""
  w = Walk(texts, ["rewind"]); w.say(""); w.open.clear(); row = w.rows; w.rows += 9; kept = lambda tree: [tree, "head", "/top", w.furb.me.cwd, ""]
  w.step("back", row, "script", [], {"to": row, "undo": w.rows, "note": "", "files": True, "marks": [[row, "ask", kept("t1")], [row + 1, "rest", kept("t2")]], "ran": [], "who": "", "about": "", "by": "room"})
  if not any(a[0] == "bash" for a in w.open.values()): return "no file goes back, so this proves nothing"
  w.copy(); before = w.rows; w.step("rest")
  while one := next(((n, a[2][0]) for n, a in w.open.items() if a[0] == "bash"), None): w.give(one[0], [0, "\n\nt3\nhead\n/top\n" if "keep.sh keep" in one[1] else ""])
  if not any(kind == "rest" and row > before for row, kind, _ in w.furb.me.rewind["marks"]): return f"the copy waits for ever for what its source holds: {w.furb.me.rewind['marks']}"
def copies(texts, Walk):
  """An agent begins a copy of itself at a moment, and stays where it is."""
  w = Walk(texts, ["rewind"]); row = w.rows + 1; w.step("ask", f"ask{row}", "str", "work", [])
  def give(kind, value): w.give(next(n for n, a in w.open.items() if a[0] == kind), value)
  while rest := [a for a in w.open.values() if a[0] != "reply"]: give(rest[0][0], w.good(rest[0][0], rest[0][2]) if rest[0][0] == "files" else [1, "no git"])
  give("reply", ["answer(await rewind('ask%d', copy='old'))" % row, 100])
  asked = [a[2] for a in w.open.values() if a[0] == "talk"]
  if [(to, line["begin"]["source"], line["begin"]["before"]) for to, line in asked] != [("old", w.furb.me.name, row)]: return f"it asks for {asked}, and reads {w.furb.inbox}"

def slow(texts, Walk):
  """A repository that takes long to read holds the model for one second. What was read after the work began counts for no moment, and the agent says so."""
  w = Walk(texts, ["rewind"]); first = w.rows + 1; w.say("")
  one = lambda word: next((n for n, a in w.open.items() if a[0] == "bash" and word in a[2][0]), None)
  replies = lambda: [n for n, a in w.open.items() if a[0] == "reply"]
  while found := next((n for n, a in w.open.items() if a[0] == "files"), None): w.give(found, w.good("files", w.open[found][2]))
  began = w.now
  if replies() or not one("keep.sh keep"): return f"the first answer waits for no files: {w.open}"
  while not replies() and w.clock is not None: w.tick()
  if not replies() or w.now != began + 1: return f"after {w.now - began} seconds the model is asked: {replies()}"
  w.give(replies()[0], ["await bash('work')", 100])
  w.give(one("keep.sh keep"), [0, "\n\nt1\nhead\n/top\n"])
  given = {"to": first, "undo": w.rows, "note": "", "files": True, "marks": w.furb.me.rewind["marks"], "who": "", "about": "", "by": "room"}
  w.open.clear(); w.step("back", first, "script", [], given)
  told = " ".join(text for name, text in w.furb.history + w.furb.inbox if name == "back")
  if "no copy of them from then: work began" not in told or one("keep.sh put"): return f"the agent reads {told}, and there run {w.open}"

def quick(texts, Walk):
  """An agent begins in a repository that takes long to read. The programs of furb before its first reply only look, so the files are read for the ask and for his words alone, and the model is asked after one second."""
  w = Walk({**texts, "looks": "@on('call')\ndef _l(kind, *_):\n  if kind == 'first_programs': bash('status')"}, ["rewind", "looks"], starts="ada"); w.say("")
  began, looks = w.now, set()
  while not any(a[0] == "reply" for a in w.open.values()) and w.now < began + 10:
    looks |= {n for n, a in w.open.items() if a[0] == "bash" and "keep.sh keep" in a[2][0]}
    if name := next((n for n, a in w.open.items() if n not in looks), None): w.give(name, w.good(w.open[name][0], w.open[name][2]))
    elif w.clock is None: break
    else: w.tick()
  if len(looks) != 2 or w.now > began + 1.5: return f"until the first reply {len(looks)} looks began in {w.now - began} s"

def beside(texts, Walk):
  """The files are read for longer than the model is held, and meanwhile a kit runs a command of its own, or a program waits for them before it works. They count for the moment."""
  for code in "pass", "for a in [*calls.values()]:\n  if 'furb keeps the files' in str(a.what): await a\nawait bash('work')":
    w = Walk(texts, ["rewind"]); w.kits["looks"] = ["looks", '"""looks: looks."""\n@on("call")\ndef _l(kind, *_):\n  if kind == "reply": bash("status")', {}]; w.step("kit", *w.kits["looks"]); w.say("")
    one = lambda word: next((n for n, a in w.open.items() if word in str(a[2][:1])), None)
    while found := next((n for n, a in w.open.items() if a[0] == "files"), None): w.give(found, w.good("files", w.open[found][2]))
    while not one("script") and not [a for a in w.open.values() if a[0] == "reply"] and w.clock is not None: w.tick()
    if not one("status"): return f"no kit looks: {w.open}"
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100]); w.give(one("keep.sh keep"), [0, "\n\nt1\nhead\n/top\n"])
    if (kept := [kept[0] for _, _, kept in w.furb.me.rewind["marks"]])[0] != "t1": return f"after {code!r} the moments hold {kept}"

def speaks(texts, Walk):
  """A person reads in his own words what he went back to, with no row and no call of an agent. The agent reads how it is undone."""
  w, said = Walk(texts, ["rewind"]), []
  step = w.kernel.step
  def heard(data):
    got = step(data)
    said.extend(words[2] for kind, _, *words in json.loads(got)["calls"] if kind == "say")
    return got
  w.kernel.step = heard
  w.say(""); w.open.clear(); w.furb.me.rewind["since"] = 1  # so no file is looked at
  w.step("back", 1, "script", [], {"to": 1, "undo": 9, "note": "", "files": False, "marks": [], "who": "@someone", "said": "make it blue", "undos": [9], "about": "", "by": "room"})
  if said != ["Rewound to before “make it blue”. The files stay as they are."]: return f"he reads {said}"
  if w.furb.me.rewind["undo"] != 9: return "nobody knows what brings it back"
  w.open.clear(); w.step("back", 9, "script", [], {"to": 9, "undo": 12, "note": "", "files": False, "marks": [], "who": "@someone", "said": "", "again": True, "undos": [9, 12], "about": "", "by": "room"})
  if said[1:] != ["Restored what was rewound. The files stay as they are."]: return f"after he brought it back he reads {said[1:]}"
  other = Walk(texts, ["rewind"]); row = other.rows + 1; other.step("ask", f"ask{row}", "str", "work", [])
  def give(kind, value): other.give(next(n for n, a in other.open.items() if a[0] == kind), value)
  while rest := [a for a in other.open.values() if a[0] != "reply"]: give(rest[0][0], other.good(rest[0][0], rest[0][2]) if rest[0][0] == "files" else [1, "no git"])
  other.furb.me.rewind |= {"undo": 12, "undos": [row, 12]}; give("reply", [f"await rewind({row}, files=False)", 100])
  [given] = [a[2][-1] for a in other.open.values() if a[0] == "back"]
  if (told := other.furb.kits["rewind"]._stood_at(row, given)) != "Restored what was rewound": return f"after he brought back a way that he left before the last one he reads {told}"
  if "rewind(9) undoes it" not in " ".join(text for name, text in w.furb.history + w.furb.inbox if name == "back"): return "the agent does not read how it is undone"

def by_hand(texts, Walk):
  """What a person writes half a second after a command is his, where the disk tells the fraction of a second. By whole seconds alone nobody knows, so two are left."""
  w = Walk(texts, ["rewind"]); told = lambda at, *spans: (w.furb.me.rewind.update(watch=90.5, spans=[*spans]), w.furb.kits["rewind"]._elsewhere(at))[1]
  got = [told(at, [110.5, 111.25]) for at in (110.48, 110.7, 111.28, 111.9, 110.1, 112.0, 114.0, 80.2)] + [told(111.9, [110, 111]), told(300.5, [110.5, 0, "bash1"])]
  if got != [False, False, False, True, True, False, True, False, False, False]: return f"whose the changes are is told as {got}"

def unsaid(texts, Walk):
  """A person takes back words that no reply has begun on: nobody reads them, and what they held goes on. Once a reply has begun, or for the words of another, he reads why not."""
  w = Walk(texts, ["rewind"]); w.furb.me.rewind["off"][w.furb.me.cwd] = ["no git", 9e9]; heard = []
  w.furb.hooks["unsaid"].append(lambda *x: heard.append(x))
  replies = lambda: [n for n, a in w.open.items() if a[0] == "reply"]
  def quiet():
    while one := next((n for n, a in w.open.items() if a[0] in ("files", "bash") and "furb keeps" in f"{a[2]}"), None): w.give(one, [1, "no git"])
  def says(text, who="@ada"): w.step("message", who, "", "", text); quiet(); return max(w.furb.me.rewind["new"])
  def takes(row=""): name = f"command{w.rows + 1}"; w.command(f"/unsay {row}"); quiet(); return " ".join(f"{x}" for x in w.asks[name][1])
  reads = lambda text: any(text in t[1] for t in w.furb.history + w.furb.inbox)
  row = says("paint the dor"); takes(row)
  if replies() or reads("paint the dor") or reads("unsay") or w.furb.asks["room"].words: return f"taken back while the model thinks, {replies()} run and it reads {w.furb.history + w.furb.inbox}"
  if [x[0] for x in heard] != [row]: return f"the kits hear {heard}"
  says("paint the door in red")
  if len(replies()) != 1 or not reads("in red"): return "what he sent in its place is not asked"
  w.wrote[replies()[0]] = ["say('It is red')\nawait bash('hold')\n", 17]; w.step("wrote", replies()[0], 0, "say('It is red')\n")
  if "Too late" not in takes(max(w.furb.me.rewind["new"], default=0)): return "words that were answered are taken back"
  w = Walk(texts, ["rewind"]); w.furb.me.rewind["off"][w.furb.me.cwd] = ["no git", 9e9]
  says("the first words"); first = replies()[0]; says("the second words")
  if len(replies()) != 2: return f"two messages have {replies()}"
  w.give(first, ["await bash('at once')", 100])
  if any(a[2][:1] == ["at once"] for a in w.open.values()): return "what he sent holds nothing back"
  takes()
  if replies() or reads("second words") or not reads("first words"): return f"of two messages the last is taken back, and {replies()} go on"
  if not any(a[2][:1] == ["at once"] for a in w.open.values()): return "what waited for the words that he took back waits for ever"
  if "Nothing that you said" not in takes("1"): return "a row that is no message of his is taken back"
  w = Walk(texts, ["rewind"]); w.furb.me.rewind["off"][w.furb.me.cwd] = ["no git", 9e9]
  says("words before"); says("words of bob", "@bob"); says("words of ada"); takes()
  if len(replies()) != 2 or not reads("words of bob") or reads("words of ada"): return f"beside the words of another, {replies()} run"
  w = Walk(texts, ["rewind"]); w.furb.me.rewind["off"][w.furb.me.cwd] = ["no git", 9e9]
  says("words of bob", "@bob"); w.give(replies()[0], None, "sign in first"); quiet(); says("words of ada"); w.give(replies()[0], None, "sign in first"); quiet(); w.give(replies()[0], None, "sign in first"); quiet(); said = takes()
  if "Too late" in said or reads("words of ada") or not reads("words of bob") or len(replies()) != 1: return f"when no model answered, the words that nobody read stay: {said}, and {replies()} run"
  w = Walk(texts, ["rewind"]); w.furb.me.rewind["off"][w.furb.me.cwd] = ["no git", 9e9]
  says("alone"); w.give(replies()[0], None, "sign in first"); quiet(); takes()
  if replies() or reads("alone"): return f"words that no model answered are asked again after he took them back: {replies()}"
  says("half"); one = replies()[0]; w.step("wrote", one, 0, "say('It is')\n"); w.give(one, None, "the line broke"); quiet()
  if "Too late" not in takes(): return "words that a model had begun to answer are taken back"
  w = Walk(texts, ["rewind"]); w.furb.me.rewind["off"][w.furb.me.cwd] = ["no git", 9e9]
  says("go"); w.give(replies()[0], ["await unsay(90)", 100]); quiet()
  if not reads("Nothing that you said waits there") or reads("KeyError"): return "an agent that names a row where nothing waits reads no reason"

def reverts(texts, Walk):
  """One change of a file is taken back and made again, with the talk and all later changes kept, also once a compaction took the texts. Where a later change took its lines it says which one."""
  w = Walk(texts, ["rewind"]); w.furb.me.rewind["off"][w.furb.me.cwd] = ["no git", 9e9]; first = "".join(f"line {n}\n" for n in range(30)); disk, wrote = {"a": first}, []
  def settle():
    while one := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None):
      name, (kind, _, words) = one
      if kind == "write": disk[words[0]] = f"{words[1]}"; wrote.append(name)
      if kind == "bash" and "keep.sh gone" in words[0]: disk.pop(words[1])
      if kind == "read" and words[0] not in disk: w.give(name, None, "no such file"); continue
      w.give(name, disk[words[0]] if kind == "read" else [0, ""] if kind == "bash" else w.good(kind, words))
  def do(code): w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code + "\nprint('on')", 100]); settle()
  def takes(line): name = f"command{w.rows + 1}"; w.command(line); settle(); return " ".join(f"{x}" for x in w.asks[name][1])
  w.say(""); settle()
  do("t = await read('a')\nt = await write(t.replace('line 3\\n', 'three\\n'))\nt = await write(t.replace('line 20\\n', 'twenty\\nmore\\n'))\nawait write(t.replace('more\\n', 'most\\n'))\nawait write('new', 'made\\n')")
  last = disk["a"]; do("del t\nforget([], 'in short')")
  takes(f"/revert {wrote[0]}")
  if disk["a"] != last.replace("three", "line 3"): return f"the first change is taken back, and the file is {disk['a'][:60]!r}"
  if "later" in (said := takes(f"/revert {wrote[1]}")) or wrote[2] not in said or "twenty" not in disk["a"]: return f"a change whose lines another one changed later is taken back, or he reads {said}"
  takes(f"/revert {wrote[0]} back=yes")
  if disk["a"] != last: return "what was taken back does not come again"
  every, was = " ".join(wrote[:4]), dict(disk); takes(f"/revert {every}")
  if disk != {"a": first}: return f"four changes are taken back in one step, and the files are {[*disk]} with {disk['a'][:60]!r}"
  takes(f"/revert {every} back=yes")
  if disk != was: return f"what was taken back in one step does not come again: {[*disk]}"
  if wrote[2] not in takes(f"/revert {wrote[1]} {wrote[3]}") or disk != was: return "of two changes one cannot be taken back, and the other went alone"
  made = wrote[3]; takes(f"/revert {made}")
  if "new" in disk: return "a file that the change had made stays"
  takes(f"/revert {made} back=yes")
  if disk.get("new") != "made\n": return "a new file does not come again"
  disk["new"] = "made\nby hand\n"; takes(f"/revert {made}")
  if "new" not in disk: return "a new file that changed since is deleted"
  if "is not known here" not in takes("/revert write9999"): return "a change that nobody kept is taken back"

def unkept(texts, Walk):
  """No copy of all files can be made, so each write is taken back by itself. No file goes that another hand made or that the agent only wrote over, one that stays is named, and going back is undone."""
  import hashlib
  def tried(disk, code, refuses=(), stuck=(), knows=True):
    """An agent works with a disk of its own, then it goes back, and then it undoes that."""
    w, seen = Walk(texts, ["rewind"]), []
    def settle():
      while one := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None):
        name, (kind, _, words) = one; held = disk.get(words[0]) if kind in ("read", "write") else None
        if kind == "write" and words[0] in refuses: w.give(name, None, f"{words[0]} is read-only: chmod u+w it first, if you may")
        elif kind == "write": disk[words[0]] = f"{words[1]}"; w.give(name, {"before": None if held is None else hashlib.sha256(held.encode()).hexdigest()} if knows else {})
        elif kind == "read": w.give(name, held, None if held is not None else "no such file")
        elif kind == "bash" and "keep.sh gone" in words[0]: w.give(name, [1, "rm: Permission denied"] if words[1] in stuck else [0, disk.pop(words[1], "") and ""])
        else: w.give(name, [1, "20001 files are new to it"] if kind == "bash" else w.good(kind, words))
    def takes(row): name = f"command{w.rows + 1}"; w.command(f"/rewind {row} talk=no"); settle(); seen.append({**disk}); return " ".join(f"{x}" for x in w.asks[name][1])
    w.say(""); settle(); to = w.furb.me.rewind["said"][-1][0]
    for one in code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [one + "\nprint('on')", 100]); settle()
    seen.append({**disk}); said = takes(to); stuck = ()
    undo = re.search(r"rewind\((\d+), talk=False\) undoes", said)
    again = takes(undo[1]) if undo else ""
    return seen, said, again, takes, to
  for name, disk, code, more, goes, word in (
    ("a write that was refused", {"i": ""}, ["try: await write('i', '')\nexcept Refused as x: print(x)"], {"refuses": ["i"]}, {"i": ""}, "stay as they are"),
    ("a plain text over a file that it read", {"a": "old\n"}, ["print(await read('a', span()))", "await write('a', 'new\\n')"], {}, {"a": "old\n"}, "Files restored: a"),
    ("a text over a file whose name it knew otherwise", {"a": "old\n"}, ["await write('a', 'new\\n')"], {}, {"a": "new\n"}, "a stays as it is"),
    ("a machine that says nothing of what stood there", {}, ["await write('a', 'new\\n')"], {"knows": False}, {"a": "new\n"}, "a stays as it is"),
    ("two writes of a new file", {}, ["await write('b', 'first')\nawait write('b', 'second')"], {}, {}, "Files restored: b"),
    ("one change of a file", {"a": "old\n"}, ["await write((await read('a')).replace('old', 'new'))"], {}, {"a": "old\n"}, "Files restored: a"),
    ("a file that nobody may delete", {}, ["await write('b', 'first')"], {"stuck": ["b"]}, {"b": "first"}, "b stays: rm")):
    was = {**disk}; seen, said, again, takes, to = tried(disk, code, **more)
    if seen[1] != goes or word not in said: return f"after {name} it goes back from {was}, the files are {seen[1]}, and it reads {said}"
    if "Files restored" in said and (seen[2] != seen[0] or "Files restored" not in again): return f"after {name} that is undone, the files are {seen[2]} and not {seen[0]}, and it reads {again}"
    if "Files restored" in said and (takes(to) and seen[-1]) != goes: return f"after {name} it goes back once more, and the files are {seen[-1]}"

def begins(texts, Walk):
  """A folder that is too much to keep is looked at again once the agent worked there, as after it began a repository, with the next word of a person and no minute to wait."""
  w = Walk(texts, ["rewind"]); w.say(""); got = [1, "no git repository holds them, and it is large"]
  def git():
    kept = 0
    while one := next((n for n, a in w.open.items() if a[0] == "bash" and "furb keeps the files" in a[2][0]), None): kept += 1; w.give(one, got)
    return kept
  if git() != 1: return "nobody looks whether the files can be kept"
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["print('look')", 100])
  if git(): return "with no work since it looks again whether the files can be kept"
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["print(await bash('git init'))", 100]); got = [0, "\n\ntree\n\n/room\n"]
  w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, ""])
  if git(): return "it looks again after a command whether the files can be kept"
  w.say("")
  if not (n := git()) or [m[2][0] for m in w.furb.me.rewind["marks"]][-1] != "tree": return f"after git init the files are kept {n} times, and the moments are {w.furb.me.rewind['marks']}"
  w.furb.me.rewind["marks"][-1][2][0] = ""  # as when the work began before all of them were read
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["print(await bash('make'))", 100]); w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, ""])
  if [a[2][0].split("  #")[0].split()[6:] for a in w.open.values() if a[0] == "bash"] != [["tree"]]: return f"what the command changed is compared with nothing: {[a[2][0][:80] for a in w.open.values()]}"

def counted(texts, Walk):
  """The window counts what commands changed, and no more what a rewind took back with the files, or a step that was undone after it was seen."""
  import pathlib, types
  got, same = {}, lambda *_, **__: lambda f: f
  def named(*names): return lambda f: got.setdefault(names[0], f)
  window = {"on": named, "widget": named, "wrap": same, "key": same, "click": same, "tip": same, "command": lambda f: f, "state": lambda name, **more: types.SimpleNamespace(**more), "me": types.SimpleNamespace(folder="/room", who="ada"), "types": types, "re": re, "known_as": lambda *_: None}
  exec(pathlib.Path("kits/rewind/window.py").read_text(), window)
  hears = lambda row, *said, **more: got["line"]({"entry": {"agent": "main", "row": row, "cause": 0, "at": 1.0, "said": [*said], **more}})
  def kept(row, *rows, **more): hears(row, "done", f"bash{row}", [0, "\n".join(["changed by commands", *rows, "", "", "tree", "", "/room", ""])], None, **more)
  kept(5, "2\t0\ta.csv"); kept(9, "1\t1\ta.csv", "-\t-\tb.png"); kept(12, *(f"1\t0\t{n}" for n in range(201)))
  for step, want in (lambda: None, {"a.csv": (3, 1), "b.png": (0, 0)}), (lambda: hears(20, "back", 8, 0, "m", {"undo": 19, "files": True}), {"a.csv": (2, 0)}), (lambda: hears(30, "back", 19, 0, "m", {"undo": 29, "files": True}), {"a.csv": (3, 1), "b.png": (0, 0)}), (lambda: hears(40, "back", 8, 0, "m", {"undo": 39, "files": False}), {"a.csv": (3, 1), "b.png": (0, 0)}), (lambda: kept(9, undone="a fault"), {"a.csv": (2, 0)}):
    step()
    if (seen := eval("commanded()", window)) != want: return f"it counts {seen} and not {want}"

SCENES = {"what he set stays when he goes back": switches, "a person writes right after a command": by_hand, "an agent begins where files take long to read": quick, "files that take long to read are read seldom": spares, "one change of a file is taken back": reverts, "the talk goes back and the files stay": stays, "a person takes back words that nobody read": unsaid, "a person reads what he went back to": speaks, "the files go back too": follows, "a rest comes while the files go back": comes, "the files cannot be read as it goes back": unread, "he sends the next message as he goes back": sends, "a copy begins at a moment": copies, "a copy begins while the files go back": copied_back, "a repository is slow to read": slow, "a command of a kit runs beside": beside, "the window counts what commands changed": counted, "an agent begins a repository": begins, "files of which no copy could be made go back": unkept}

def wrote(w, file):
  """Until the agent wrote the file."""
  end = time.monotonic() + 90
  while file.read_text() != "two\n":  # his words stand in the program too, which the window shows while it runs
    assert time.monotonic() < end, w.text()
    w.rest(0.2)

def rewinds(w, git=True, name="main"):
  """Esc twice takes a message back with the files, in a repository or in a folder that is none. What was left folds into one line, which a click opens and /rewind brings back."""
  file = w.base / "room/a"; file.write_text("one\n")
  if git: subprocess.run("git init -q && git add a", shell=True, cwd=file.parent, check=True)
  w.until("to main +script")
  if name != "main": w.type(f"/rename main {name}\r"); w.until(f"to {name} +script")
  w.type("Write two\r"); w.until("wrote it")
  wrote(w, file)
  w.until("wrote it"); w.until("(?m)^ +Done"); w.rest(0.5)
  w.type("\x1b"); w.until("esc again to rewind"); w.type("\x1b")
  w.until("Rewind to before[^│]*(.|\n)*Write two"); w.type("\r")
  w.until("Rewind to before “Write two”"); w.until("1 command ran since. What it changed elsewhere"); w.shown("asked"); w.type("\r")
  w.until("1 message rewound"); w.until("┃ Write two")
  w.until("Rewound to before “Write two”"); w.until("1 command ran since"); w.rest(0.5)
  assert file.read_text() == "one\n" and "wrote it" not in w.text() and "echo two" not in w.text(), w.text()
  w.shown("back")
  at = next(n for n, line in enumerate(w.text().split("\n")) if "message rewound" in line)
  w.type(f"\x1b[<0;10;{at + 1}M\x1b[<0;10;{at + 1}m"); w.until("wrote it")
  w.shown("open")
  at, line = next((n, line) for n, line in enumerate(w.text().split("\n")) if "restore" in line)
  x = line.index("restore") + 3
  w.type(f"\x1b[<0;{x};{at + 1}M\x1b[<0;{x};{at + 1}m")
  end = time.monotonic() + 90
  while file.read_text() != "two\n":
    assert time.monotonic() < end, w.text()
    w.rest(0.2)
  w.until("wrote it"); w.rest(0.5)
  w.until("Restored what was rewound"); w.until(r"(?s)\A(?!.*(Working|esc esc stop))"); assert "0 messages" not in w.text()
  assert w.text().partition("\n")[2].count("Write two") == 1, w.text()  # it stands in the page again, and no more in the input. The first line names the session by it
  w.shown("undone")

def rewinds_on(w):
  """He goes back and sends the next message at once, while furb still reads the files. It is answered there, and what he left holds the one message before it."""
  file = w.base / "room/a"; file.write_text("one\n")
  subprocess.run("git init -q && git add a && git config filter.slow.clean 'sleep 1; cat' && mkdir -p .git/info && echo 'a filter=slow' > .git/info/attributes", shell=True, cwd=file.parent, check=True)  # so each look at a changed file takes seconds
  w.until("to main +script"); w.type("Write two\r"); w.until("I read Write two"); w.until("(?m)^ +Done")
  w.type("\x1b"); w.until("esc again to rewind"); w.type("\x1b"); w.until("Rewind to before[^│]*(.|\n)*Write two"); w.type("\r")
  w.until("Rewind to before “Write two”"); w.type("\r"); w.until("┃ Write two")
  w.type("\x15And the orchard\r"); w.until("I read And the orchard"); w.rest(0.5)
  assert "1 message rewound" in w.text(), w.text()
  w.shown("on")

def rewinds_unkept(w):
  """A file was changed before furb had read the files of that moment, as on a busy machine. Going back takes away what the agent wrote there, says that no copy was, and brings it again."""
  file = w.base / "room/a"; file.write_text("one\n")
  subprocess.run("git init -q && git config filter.slow.clean 'sleep 4; cat' && mkdir -p .git/info && echo 'a filter=slow' > .git/info/attributes", shell=True, cwd=file.parent, check=True)
  w.until("to main +script"); w.type("Write two\r"); w.until("wrote it"); w.until("(?m)^ +Done"); assert file.read_text() == "two\n", w.text()
  w.type("\x1b"); w.until("esc again to rewind"); w.type("\x1b"); w.until("Rewind to before[^│]*(.|\n)*Write two"); w.type("\r")
  w.until("Rewind to before “Write two”: changes of 1 file go"); w.type("only the files\r"); w.until("Files restored: a"); w.rest(0.5)
  assert file.read_text() == "one\n" and "stay as they are" not in w.text(), w.text()
  w.shown("unkept")

def rewinds_slow(w):
  """The files take seconds to come back, as on a busy machine. The window says so until they stand there, and so for the way back."""
  file = w.base / "room/a"; file.write_text("one\n")
  subprocess.run("git init -q && git add a && git config filter.slow.smudge 'sleep 4; cat' && mkdir -p .git/info && echo 'a filter=slow' > .git/info/attributes", shell=True, cwd=file.parent, check=True)
  w.until("to main +script"); w.type("Write two\r"); wrote(w, file); w.until("wrote it"); w.until("(?m)^ +Done"); w.rest(0.5)
  w.type("\x1b"); w.until("esc again to rewind"); w.type("\x1b"); w.until("Rewind to before[^│]*(.|\n)*Write two"); w.type("\r")
  w.until("Rewind to before “Write two”"); w.type("\r"); w.until(r"Putting the files back +\ds"); w.shown("slow")
  w.until("Rewound to before “Write two”"); w.until(r"(?s)\A(?!.*Putting the files back)"); assert file.read_text() == "one\n", w.text()
  at, line = next((n, line) for n, line in enumerate(w.text().split("\n")) if "restore" in line)
  w.press(line.index("restore") + 3, at + 1); w.until(r"Putting the files back +\ds")
  w.until("Restored what was rewound"); w.until(r"(?s)\A(?!.*Putting the files back)"); assert file.read_text() == "two\n", w.text()

def rewinds_anew(w):
  """The window begins anew after a rewind, as each time that a new furb lands. The undo still takes the message out of the input, where it was about to go out twice."""
  file = w.base / "room/a"; file.write_text("one\n")
  w.until("to main +script"); w.type("Write two\r"); w.until("wrote it"); w.until("(?m)^ +Done")
  w.type("\x1b"); w.until("esc again to rewind"); w.type("\x1b"); w.until("Rewind to before[^│]*(.|\n)*Write two"); w.type("\r")
  w.until("Rewind to before “Write two”"); w.type("\r"); w.until("┃ Write two"); w.until("Rewound to before “Write two”"); w.rest(1)
  before = w.raw.count(b"\x1b[>3u"); w.type("\x1b[18~")
  while w.raw.count(b"\x1b[>3u") == before: w.read(0.05)  # the bound of the check ends it
  w.until("┃ Write two"); w.until("Rewound to before “Write two”"); w.rest(0.5)
  at, line = next((n, line) for n, line in enumerate(w.text().split("\n")) if "restore" in line)
  w.press(line.index("restore") + 3, at + 1); w.until("Restored what was rewound"); w.until(r"(?s)\A(?!.*(Working|esc esc stop))")
  assert w.text().partition("\n")[2].count("Write two") == 1, w.text()
  w.shown("anew")

def rewinds_over(w):
  """What lies over a narrow window goes by one esc, and what the model reads too. That one is no first step of going back."""
  w.until("to main +script"); w.resize(66, 32); w.type("go\r"); w.until("I read go"); w.until("(?m)^ +Done")
  w.type("/context\r"); w.until("Everything"); w.until("esc ×"); w.shown("over"); w.type("\x1b"); w.until(r"(?s)\A(?!.*esc ×)")
  assert "esc again to rewind" not in w.text(), w.text()
  w.type("/context\r"); w.until("Everything"); w.press(*w.find("Everything")); w.until("esc back to the"); w.shown("reads")
  w.type("\x1b"); w.until(r"(?s)\A(?!.*esc back to the)"); assert "esc again to rewind" not in w.text(), w.text()
  w.type("\x1b"); w.until("esc again to rewind"); w.type("\x1b"); w.until("Rewind to before")

def rewinds_late(w):
  """While a reply is being written, esc twice stops it: no message goes back, and the foot never says that one would."""
  script = w.base / "home/kits/script/script.py"; said = script.read_text(); at = "text = words["; assert said.count(at) == 1, "the script takes its words at another place"
  w.until("to main +script"); w.type("one\r"); w.until("I read one"); w.until("(?m)^ +Done"); w.rest(0.5)
  script.write_text(said.replace(at, "time.sleep(90)\n" + at)); w.type("two\r"); w.until("┃ two"); late = time.monotonic() + 30
  while "Press esc again to stop main" not in w.text():  # also before the reply begins, for some tenths of a second
    assert time.monotonic() < late and not re.search("Rewind to before|esc (again to|esc) rewind", w.text()), w.text()
    w.type("\x1b"); w.rest(0.15)
  w.type("\x1b"); w.until("(?s)\\A(?!.*esc esc stop)"); w.until("(?m)^ +(Done|Stopped)"); assert "Rewind to before" not in w.text(), w.text()
  w.shown("late")

def reverts(w):
  """A press under a change that he reads takes back this one alone, another brings it again, and no command stands in the talk. One that a later change holds stays, and he reads why with no name that he never saw."""
  file = w.base / "room/a.py"
  def holds(text, words):
    w.until(words)
    assert file.read_text() == text, (file.read_text(), w.text())
  w.until("to main +script"); w.type("go\r"); w.until("wrote it"); w.rest(1)
  w.press(*w.find("Changed a.py")); w.until("Revert a.py(.|\n)*Revert a.py")
  w.press(*w.find("Revert a.py")); holds("one\n22\nthree\n", "a.py stays as it is.*(.|\n)*by a(.|\n)*Revert a.py")
  assert w.text().count("stays as it is") == 1, w.text()
  below = max(n + 1 for n, line in enumerate(w.text().split("\n")) if "Revert a.py" in line)
  w.press(w.find("Revert a.py")[0], below); holds("one\n2\nthree\n", "Reverted   bring it back")
  w.shown("reverted")
  w.press(*w.find("bring it back")); holds("one\n22\nthree\n", "Revert a.py(.|\n)*Revert a.py")
  w.type("\x1b[1;5F"); w.until("(?m)^ +wrote it( |$)")
  assert "/revert" not in w.text() and not re.search(r"write\d", w.text()), w.text()

def reverts_all(w):
  """While the work is folded one press at the end of its row takes back all that it wrote, and another brings it again. When a file changed since, all stays and he reads why. Once he speaks again the press is gone."""
  a, b = w.base / "room/a.py", w.base / "room/b.py"
  w.until("to main +script"); w.type("go\r"); w.until("wrote it"); w.until("revert 2 files")
  assert "Revert a.py" not in w.text(), w.text()
  at, head = w.find("revert 2 files"), w.find("Changed ")
  w.press(*head); w.until("▾"); w.press(*head); w.until("revert 2 files"); w.press(*at); w.until("▾"); w.press(*head); w.until("revert 2 files"); w.rest(1.7)
  assert a.read_text() == "two\n", w.text()  # the pointer of who folds the work can rest on that press, and a second one there opens the work again and takes nothing back
  w.shown("folded"); w.press(*w.find("revert 2 files")); w.until("reverted   bring back")
  assert a.read_text() == "one\n" and not b.exists(), w.text()
  w.press(*w.find("bring back")); w.until("revert 2 files")
  assert (a.read_text(), b.read_text()) == ("two\n", "new\n"), w.text()
  b.write_text("by hand\n"); w.press(*w.find("revert 2 files")); w.until("b.py was new.*it stays")
  assert (a.read_text(), b.read_text()) == ("two\n", "by hand\n") and not re.search(r"write\d", w.text()), w.text()
  w.shown("refused"); w.type("thanks\r"); w.until("glad to")
  assert "revert 2 files" not in w.text() and "/revert" not in w.text(), w.text()

# A real model takes longer than git, and on a busy machine this one would begin its command before the files were kept.
_TWO = 'await asyncio.gather(*[a for a in calls.values() if a.kit == "rewind"])\nawait bash("echo two > a")\nsay("wrote it")'
def hung(w):
  """Holds the program of the session still, and gives the function that lets it go on."""
  [one] = struct.unpack("<I", (w.session() / "lock").read_bytes()[:4]); os.kill(one, signal.SIGSTOP)
  return lambda how=signal.SIGCONT: os.kill(one, how)

def unstarts(w):
  """What he takes back while the session has not heard it yet never starts: it stands in the input alone, and only what he sends then is read."""
  w.until("to main +script"); w.type("one\r"); w.until("read 1: ONE"); w.until("Done"); goes = hung(w)
  try:
    w.type("paint the dor\r"); w.until("paint the dor +sending"); w.rest(0.3); w.type("\x1b[A"); w.until("┃ paint the dor"); w.rest(0.3)
    assert w.text().count("paint the dor") == 1, w.text()
  finally: goes()
  w.rest(3); assert w.text().count("paint the dor") == 1 and "DOR" not in w.text() and "/unsay" not in w.text(), w.text()
  w.type("\x7for\r"); w.until("read 2: PAINT THE DOOR"); w.rest(0.5); assert not re.search(r"paint the dor\s", w.text()), w.text()

WINDOWS = {"unstarts": ("""said = [t for w, t in history if w[0] == "@"]
say(f"read {len(said)}: {said[-1].split(chr(10))[0].upper()}")""", unstarts), "rewinds": (_TWO, rewinds), "rewinds_on": ('await bash("echo two > a")\nsay("I read " + [text for name, text in history if name[0] == "@"][-1])', rewinds_on), "rewinds_late": ('say("I read " + [text for name, text in history if name[0] == "@"][-1])', rewinds_late), "rewinds_unkept": ('await write((await read("a")).replace("one", "two"))\nsay("wrote it")', rewinds_unkept), "rewinds_slow": (_TWO, rewinds_slow), "rewinds_anew": ('await write((await read("a")).replace("one", "two"))\nsay("wrote it")', rewinds_anew), "rewinds_over": ('say("I read " + [text for name, text in history if name[0] == "@"][-1])', rewinds_over), "rewinds_bare": (_TWO, lambda w: rewinds(w, False)), "rewinds_led": (_TWO, lambda w: rewinds(w, name="lead")), "reverts": ("""await bash("printf 'one\\\\ntwo\\\\nthree\\\\n' > a.py")
t = await write((await read("a.py")).replace("two", "2"))
await write(t.replace("2", "22"))
say("wrote it")""", reverts),
  "reverts_all": ("""if "done" in dir(): say("glad to")
else:
  await bash("printf 'one\\n' > a.py"); done = await asyncio.gather(write((await read("a.py")).replace("one", "two")), write("b.py", "new\\n"))
  say("wrote it")""", reverts_all)}
WINDOW_PLANTS = {"rewinds_unkept": ('  if not (one := me.rewind.get("going", {}).pop(id, None)) or error: return', "  return", "agent.py"), "rewinds_over": ("or view.read or begins()", "or begins()"), "rewinds_slow": ('puts[agent] = f["at"]', 'puts[""] = f["at"]'), "rewinds_anew": ('state("stays", why={}, put=None)', "types.SimpleNamespace(why={}, put=None)"), "rewinds_late": ("begins() or any(", "any("), "unstarts": ('send(command="/unsay 0", to=i.agent)', "None"), "rewinds_on": ('  await call("back", row', '  await asyncio.sleep(3)\n  await call("back", row', "agent.py"), "reverts_all": ('@wrap("undoes")', '@wrap("undoes_not")'), "rewinds": (" and bool(a.by)", ""), "rewinds_led": ('view.agent != me.first', 'view.agent != "main"'), "reverts": ("turned.rows[a.agent, name] = not m[2]", "pass")}

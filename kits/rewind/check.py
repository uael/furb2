"""The files of a moment come back with it, and what another hand changed stays."""
import json, re, subprocess, time
PROGRAMS = ["print(await rewind())", "await rewind('none')"]
LINES = {"/rewind reply45 that way fails": {"to": "reply45", "note": "that way fails"}}
PLANTS = [
  ("words that he took back are read", "if t is not turn and t[0] != program.get()]", "if t[0] != program.get()]"),
  ("words that a reply answers are taken back", "elif a and not a.parts:", "elif a:"),
  ("what waited for words that he took back waits for ever", "  _moved()  # what waited", "  # what waited"),
  ("nobody else is answered once one took his words back", "  p.unread = bool(left)\n", "  p.unread = False\n"),
  ("no kit hears that words were taken back", '  for f in hooks["unsaid"]: start(f, row, who, text)\n', ""),
  ("a row where nothing waits is taken as one", "if row not in b or b[row][0] != who", 'if b.get(row, [""])[0] != who'),
  ("the room waits for an answer to words that he took back", "  if text in p.words:", "  if False:"),
  ("what another hand changed is taken back", "for path, how in change.items() if path not in others}", "for path, how in change.items()}"),
  ("the model is asked before its files are back", "stdin=there, before_reply=True)", "stdin=there)"),
  ("the model is asked before the files of a message are kept", 'await _keep("ask", hold=int(me.cwd not in b["off"]))', 'await _keep("ask")'),
  ("the first answer waits until all files are read", "loop().call_later(hold,", "loop().call_later(99,"),
  ("files that were read while a program worked count for the moment before it", 'if a.before_reply or works == b["works"]:', "if True:"),
  ("a command that a kit runs for itself counts as work", "if any(a.by and a.what == (kind, words)", "if any(a.what == (kind, words)"),
  ("files that were not kept come back as another moment had them", "  if then and not then[0][0]:", "  if False:"),
  ("a person reads a row in place of his words", "if said else", "if 0 else"),
  ("who brings back what he left reads a row", 'if given.get("again") else', "if 0 else"),
  ("a copy begins after its moment", '"before": row}', '"row": row}'),
  ("an agent whose files stayed does not know that its work is done", "[*told, DONE]", "told"),
  ("an agent whose files stayed loses them", "    if not put:\n", "    if False:\n"),
  ("the note of a going back is lost", "undoes it.\\n{given['note']}", "undoes it."),
  ("the files are kept again at each reply", '  b["dirty"] = any(', '  b["dirty"] = True or any('),
  ("a large file that changed is named to nobody", "    if large: told", "    if 0: told"),
  ("who goes back does not read how many commands ran", '.append(loop().row)\n', '\n'),
  ("the commands that an agent went back from are forgotten", '"ran": ran,', ""),
  ("what changed at rest is taken for work", 'async def _rests(): await _keep("rest")', "async def _rests(): pass"),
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
      if "write-tree" in what: got = f"\n{w.rows} 30000000 huge\t\n{tree}\nhead\n/top\n"
      elif "diff-tree" in what: got = differs.pop(0)
      elif type(what) is list: w.give(name, w.good("files", w.open[name][2])); continue
      else: got = ""
      done.append(("keep" if "write-tree" in what else "differ" if "diff-tree" in what else "drop" if "rmdir" in what else "put", what.split("\n")[0][7:], given))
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
  w.step("back", first, "script", [*w.open], {"to": first, "undo": w.rows, "note": "that way fails", "files": True, "marks": w.furb.me.rewind["marks"], "ran": ran, "who": "", "about": "", "by": "room"})
  if fault := git("t4", ["M\0own\0", "M\0a\0M\0own\0D\0made\0"]): return fault
  want = [("keep", "", ""), ("differ", "t2 t3", ""), ("differ", "t4 t1", ""), ("drop", "/top", "made\0"), ("put", "t1", "a\0"), ("keep", "", "")]
  if done != want: return f"git is asked for {done}"
  told = " ".join(text for name, text in w.furb.history if name == "back")
  if not all(one in told for one in ("that way fails", "a, made", "at rest: own", "as they are: huge", "3 commands ran since. What they changed elsewhere stays.")): return f"the agent reads {told}"
  if len(w.furb.me.rewind["ran"]) != 3: return "it went back, and the commands that ran are counted no more"

def stays(texts, Walk):
  """The talk goes back and the files stay: the agent reads which of them changed since, and that this work is done. None is put back."""
  for changed in True, False:
    w = Walk(texts, ["rewind"]); trees, first, asked = ["t1", "t2", "t2"] if changed else ["t1"] * 3, w.rows + 1, []
    def git():
      while one := next(((n, a[2]) for n, a in w.open.items() if a[0] == "files" or a[0] == "bash" and "furb keeps the files" in a[2][0]), None):
        name, (what, *_) = one
        if type(what) is list: w.give(name, w.good("files", w.open[name][2])); continue
        asked.append(what)
        tree = trees.pop(0) if "write-tree" in what else ""
        w.give(name, [0, f"\n\n{tree}\nhead of {tree}\n/top\n" if tree else "M\0a\0A\0made\0D\0old\0"])
    w.say(""); git(); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('work')", 100])
    w.give(next(n for n, a in w.open.items() if a[2][:1] == ["work"]), [0, "ok"]); git(); w.open.clear(); asked.clear()
    w.step("back", first, "script", [], {"to": first, "undo": w.rows, "note": "", "files": False, "marks": w.furb.me.rewind["marks"], "ran": w.furb.me.rewind["ran"], "who": "", "about": "", "by": "room"}); git()
    if any("rm -f --" in one or "checkout-index" in one for one in asked): return "files that should stay are put back"
    told = " ".join(text for name, text in w.furb.history + w.furb.inbox if name == "back")
    wants = ("in /top since then: a, made (new), old (deleted).", "HEAD was head of t1 then and is head of t2", "this work is done", "1 command ran since") if changed else ("none changed since then",)
    if not all(one in told for one in wants) or not changed and "work is done" in told: return f"the agent reads {told}"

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
  if replies() or not one("write-tree"): return f"the first answer waits for no files: {w.open}"
  while not replies() and w.clock is not None: w.tick()
  if not replies() or w.now != began + 1: return f"after {w.now - began} seconds the model is asked: {replies()}"
  w.give(replies()[0], ["await bash('work')", 100])
  w.give(one("write-tree"), [0, "\n\nt1\nhead\n/top\n"])
  given = {"to": first, "undo": w.rows, "note": "", "files": True, "marks": w.furb.me.rewind["marks"], "who": "", "about": "", "by": "room"}
  w.open.clear(); w.step("back", first, "script", [], given)
  told = " ".join(text for name, text in w.furb.history + w.furb.inbox if name == "back")
  if "no copy of them from then: work began" not in told or one("read-tree"): return f"the agent reads {told}, and there run {w.open}"

def beside(texts, Walk):
  """The files are read for longer than the model is held, and meanwhile a kit runs a command of its own, or a program waits for them before it works. They count for the moment."""
  for code in "pass", "for a in [*calls.values()]:\n  if 'furb keeps the files' in str(a.what): await a\nawait bash('work')":
    w = Walk(texts, ["rewind"]); w.kits["looks"] = ["looks", '"""looks: looks."""\n@on("call")\ndef _l(kind, *_):\n  if kind == "reply": bash("status")', {}]; w.step("kit", *w.kits["looks"]); w.say("")
    one = lambda word: next((n for n, a in w.open.items() if word in str(a[2][:1])), None)
    while found := next((n for n, a in w.open.items() if a[0] == "files"), None): w.give(found, w.good("files", w.open[found][2]))
    while not one("script") and not [a for a in w.open.values() if a[0] == "reply"] and w.clock is not None: w.tick()
    if not one("status"): return f"no kit looks: {w.open}"
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100]); w.give(one("write-tree"), [0, "\n\nt1\nhead\n/top\n"])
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
  w.step("back", 1, "script", [], {"to": 1, "undo": 9, "note": "", "files": False, "marks": [], "who": "@someone", "said": "make it blue", "about": "", "by": "room"})
  if said != ["Rewound to before “make it blue”. The files stay as they are."]: return f"he reads {said}"
  if w.furb.me.rewind["undo"] != 9: return "nobody knows what brings it back"
  w.open.clear(); w.step("back", 9, "script", [], {"to": 9, "undo": 12, "note": "", "files": False, "marks": [], "who": "@someone", "said": "", "again": True, "about": "", "by": "room"})
  if said[1:] != ["Restored what was rewound. The files stay as they are."]: return f"after he brought it back he reads {said[1:]}"
  if "rewind(9) undoes it" not in " ".join(text for name, text in w.furb.history + w.furb.inbox if name == "back"): return "the agent does not read how it is undone"

def unsaid(texts, Walk):
  """A person takes back words that no reply has begun on: nobody reads them, and what they held goes on. Once a reply has begun, or for the words of another, he reads why not."""
  w = Walk(texts, ["rewind"]); w.furb.me.rewind["off"][w.furb.me.cwd] = ["no git", 9e9]; heard = []
  w.furb.hooks["unsaid"].append(lambda *x: heard.append(x))
  replies = lambda: [n for n, a in w.open.items() if a[0] == "reply"]
  def quiet():
    while one := next((n for n, a in w.open.items() if a[0] in ("files", "bash") and "furb keeps" in f"{a[2]}"), None): w.give(one, [1, "no git"])
  def says(text, who="@ada"): w.step("message", who, "", "", text); row = w.rows - len([n for n in w.open if int(re.sub(r"\D", "", n)) == w.rows]); quiet(); return max(w.furb.me.rewind["new"])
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
  says("the first words"); first = replies()[0]; second = says("the second words")
  if len(replies()) != 2: return f"two messages have {replies()}"
  w.give(first, ["await bash('at once')", 100])
  if any(a[2][:1] == ["at once"] for a in w.open.values()): return "what he sent holds nothing back"
  takes()
  if replies() or reads("second words") or not reads("first words"): return f"of two messages the last is taken back, and {replies()} go on"
  if not any(a[2][:1] == ["at once"] for a in w.open.values()): return "what waited for the words that he took back waits for ever"
  if "Nothing that you said" not in takes("3"): return "a row that is no message of his is taken back"
  w = Walk(texts, ["rewind"]); w.furb.me.rewind["off"][w.furb.me.cwd] = ["no git", 9e9]
  says("words before"); says("words of bob", "@bob"); says("words of ada"); takes()
  if len(replies()) != 2 or not reads("words of bob") or reads("words of ada"): return f"beside the words of another, {replies()} run"
  w = Walk(texts, ["rewind"]); w.furb.me.rewind["off"][w.furb.me.cwd] = ["no git", 9e9]
  says("go"); w.give(replies()[0], ["await unsay(90)", 100]); quiet()
  if not reads("Nothing that you said waits there") or reads("KeyError"): return "an agent that names a row where nothing waits reads no reason"

SCENES = {"the talk goes back and the files stay": stays, "a person takes back words that nobody read": unsaid, "a person reads what he went back to": speaks, "the files go back too": follows, "a copy begins at a moment": copies, "a repository is slow to read": slow, "a command of a kit runs beside": beside}

def rewinds(w):
  """Esc twice takes a message back with the files. What was left folds into one line, which a click opens and /rewind brings back."""
  file = w.base / "room/a"; file.write_text("one\n")
  subprocess.run("git init -q && git add a", shell=True, cwd=file.parent, check=True)
  w.until("to main +script")
  w.type("Write two\r"); w.until("wrote it"); w.rest(1)
  assert file.read_text() == "two\n"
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
  end = time.monotonic() + 10
  while file.read_text() != "two\n":
    assert time.monotonic() < end, w.text()
    w.rest(0.2)
  w.until("wrote it"); w.rest(0.5)
  w.until("esc esc rewind")  # nothing runs any more
  w.until("Restored what was rewound"); assert "0 messages" not in w.text()
  assert w.text().count("Write two") == 1, w.text()  # it stands in the page again, and no more in the input
  w.shown("undone")

WINDOWS = {"rewinds": ('await bash("echo two > a")\nsay("wrote it")', rewinds)}
WINDOW_PLANTS = {"rewinds": (" and bool(a.by)", "")}

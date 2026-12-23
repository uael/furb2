"""The files of a moment come back with it, and what another hand changed stays."""
import json, re, subprocess, time
PROGRAMS = ["print(await rewind())", "await rewind('none')"]
LINES = {"/rewind reply45 that way fails": {"to": "reply45", "note": "that way fails"}}
PLANTS = [
  ("what another hand changed is taken back", "for path, how in change.items() if path not in others}", "for path, how in change.items()}"),
  ("the model is asked before its files are back", "stdin=there, before_reply=True)", "stdin=there)"),
  ("the model is asked before the files of a message are kept", 'await _keep("ask", before_reply=me.cwd not in me.rewind["off"], most=5)', 'await _keep("ask")'),
  ("a copy begins after its moment", '"before": row}', '"row": row}'),
  ("the note of a going back is lost", "{told}\\n{given['note']}", "{told}"),
  ("the files are kept again at each reply", '  b["dirty"] = any(', '  b["dirty"] = True or any('),
  ("a large file that changed is named to nobody", "    if large: told", "    if 0: told"),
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
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('work')", 100])
    w.give(next(n for n, a in w.open.items() if a[2][:1] == ["work"]), [0, "ok"])
    git(tree)
  first = w.rows + 1
  w.say("")
  if any(a[0] == "reply" for a in w.open.values()): return "the model is asked before the files are kept"
  git("t1"); works("t2"); w.say(""); git("t3"); works("t4")
  w.say(""); git("t4"); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('late')", 100])  # it runs when the agent goes back
  if (kept := [what for what, *_ in done]) != ["keep"] * 5: return f"for five moments of the files there ran {kept}"
  done.clear(); w.open.clear()
  w.step("back", first, "script", [*w.open], {"to": first, "undo": w.rows, "note": "that way fails", "files": True, "marks": w.furb.me.rewind["marks"], "who": "", "about": "", "by": "room"})
  if fault := git("t4", ["M\0own\0", "M\0a\0M\0own\0D\0made\0"]): return fault
  want = [("keep", "", ""), ("differ", "t2 t3", ""), ("differ", "t4 t1", ""), ("drop", "/top", "made\0"), ("put", "t1", "a\0"), ("keep", "", "")]
  if done != want: return f"git is asked for {done}"
  told = " ".join(text for name, text in w.furb.history if name == "back")
  if not all(one in told for one in ("that way fails", "a, made", "at rest: own", "as they are: huge")): return f"the agent reads {told}"

def copies(texts, Walk):
  """An agent begins a copy of itself at a moment, and stays where it is."""
  w = Walk(texts, ["rewind"]); row = w.rows + 1; w.step("ask", f"ask{row}", "str", "work", [])
  def give(kind, value): w.give(next(n for n, a in w.open.items() if a[0] == kind), value)
  while rest := [a for a in w.open.values() if a[0] != "reply"]: give(rest[0][0], w.good(rest[0][0], rest[0][2]) if rest[0][0] == "files" else [1, "no git"])
  give("reply", ["answer(await rewind('ask%d', copy='old'))" % row, 100])
  asked = [a[2] for a in w.open.values() if a[0] == "talk"]
  if [(to, line["begin"]["source"], line["begin"]["before"]) for to, line in asked] != [("old", w.furb.me.name, row)]: return f"it asks for {asked}, and reads {w.furb.inbox}"

SCENES = {"the files go back too": follows, "a copy begins at a moment": copies}

def rewinds(w):
  """Esc twice takes a message back with the files. What was left folds into one line, which a click opens and /rewind brings back."""
  file = w.base / "room/a"; file.write_text("one\n")
  subprocess.run("git init -q && git add a", shell=True, cwd=file.parent, check=True)
  w.until("● script")
  w.type("Write two\r"); w.until("wrote it"); w.rest(1)
  assert file.read_text() == "two\n"
  w.type("\x1b"); w.until("esc again takes a message back"); w.type("\x1b")
  w.until("Go back to before[^│]*(.|\n)*Write two"); w.type("\r")
  w.until("Take back, from Write two"); w.type("\r")
  w.until("message set aside"); w.until("▎ Write two")
  w.until("are as they were"); w.rest(0.5)
  assert file.read_text() == "one\n" and "wrote it" not in w.text() and "echo two" not in w.text(), w.text()
  w.shown("back")
  at = next(n for n, line in enumerate(w.text().split("\n")) if "set aside" in line)
  w.type(f"\x1b[<0;10;{at + 1}M\x1b[<0;10;{at + 1}m"); w.until("wrote it")
  w.shown("open")
  w.type("\x15" + re.search(r"/rewind \d+", w.text())[0] + "\r")
  end = time.monotonic() + 10
  while file.read_text() != "two\n":
    assert time.monotonic() < end, w.text()
    w.rest(0.2)
  w.until("wrote it"); w.rest(0.5)
  w.shown("undone")

WINDOWS = {"rewinds": ('await bash("echo two > a")\nsay("wrote it")', rewinds)}

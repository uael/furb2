"""The scenes of xtask/bench/duo.py. `both` writes the same work in the words of furb and of furb-land, and a step that ends with `::NAME` keeps that moment.
A text that a step waits for breaks into two rows at 66 columns, so take three words that stand on one. An agent of furb gets its program by the words of its ask
(`# agents`), since an `if me.name` in a program shows in the window and no real agent writes one."""
LOG = """import pathlib

folder = pathlib.Path("logs")


def keep(row):
  path = folder / f"{row.day}.log"
  with open(path, "a") as log:
    log.write(row.text)
  return path
"""
MAKE = "mkdir -p src && printf %s " + repr(LOG).replace("\\n", "\n").replace("'", "'\\''", 0) + " > src/log.py"
TEST = "echo 'test_keep (test_log.LogTest) ... ok'; echo 'test_two_rows (test_log.LogTest) ... FAIL'; echo; echo 'AssertionError: 2 rows were written and 1 line came back'; echo 'Ran 2 tests in 0.004s'; echo 'FAILED (failures=1)'"
LONG = """`keep` writes a row with **no line end**, so two rows of one day stand on one line. I looked at three ways to repair it.

| Way | What changes | Old files |
|---|---|---|
| A line end behind each row | one line of `src/log.py` | their last row joins the next one |
| A line end before each row | one line, and a first empty row | stay right |
| A file for each row | the reader too | must be moved |

## What I would take

1. Write `row.text + "\\n"`, since each reader here splits at the line end.
2. Open the file with `encoding="utf-8"`, or a name with an accent fails on Windows.
3. Mend the old files once:

```python
for path in folder.glob("*.log"):
  text = path.read_text()
  if text and not text.endswith("\\n"):
    path.write_text(text + "\\n")
```

> [!NOTE]
> The rows of today are not lost. They only stand on one line.

- The test `test_two_rows` fails now and holds after it.
- `keep` is called in 4 places, and none of them needs a change:
  - `src/server.py:41`
  - `src/import.py:12` and `:58`
  - `tests/test_log.py:9`

Say **go** and I write it."""
import json
q = json.dumps
def both(*pairs):
  """The same work in the words of each: ("say", text), ("run", command), ("fail", command), ("edit", path, old, new)."""
  ours, theirs = [], []
  for turn in pairs:
    a, b = [], []
    for kind, *w in turn:
      if kind == "say": a.append(f"say({w[0]!r})"); b.append(f"prompt(None, {w[0]!r}, to=OPERATOR)")
      if kind == "end": a.append(f"say({w[0]!r})"); b.append(f"close({w[0]!r})")
      if kind == "run": a.append(f"await bash({w[0]!r}, ok=(0, 1), show=span())"); b.append(f"await bash({w[0]!r}, ok=True)")
      if kind == "fail": a.append(f"await bash({w[0]!r})"); b.append(f"await bash({w[0]!r})")
      if kind == "edit": a.append(f"log = await read({w[0]!r}, span())\nawait write(log.replace({w[1]!r}, {w[2]!r}))"); b.append(f"log = read({w[0]!r})\nwrite(log.replace({w[1]!r}, {w[2]!r}))")
      if kind == "both": a.append(w[0]); b.append(w[1])
    ours.append("\n".join(a)); theirs.append(("advance on prompt", "\n".join(b)))
  return {"ours": "\n---\n".join(ours), "theirs": theirs}
FILE = {"files": {"src/log.py": LOG}}
ASKS = "Two rows of one day stand on one line in the log. Find out why and repair it"
TYPE = [f"type={ASKS}", "wait=0.3", "keys=<enter>"]
DOOR = ["type=Paint the door", "wait=0.3", "keys=<enter>", "until=Done", "wait=0.5", "keys=<ctrl+n>", "wait=0.7"]
make = ("run", "mkdir -p src; [ -e src/log.py ] || printf '" + LOG.replace("\n", "\\n").replace("%", "%%") + "' > src/log.py; wc -l src/log.py")
look = ("run", "grep -rn 'keep(' src; ls -la src")
SCENES = {
 "provider": {"ours": "# waits The service of the model is overloaded, 529. It is asked again then", "theirs": [("advance", "HTTP 529 Overloaded")] * 9, "us": [*TYPE, "wait=6::provider"], "them": [*TYPE, "wait=6::provider"]},
 "empty": {"ours": 'say("heard")', "theirs": [], "us": ["wait=0::empty"], "them": ["wait=0::empty"]},
 "works": {**both([("say", "I look at what writes the log, and then I run its tests."), make, look, ("run", TEST), ("run", "for n in 1 2 3 4 5 6; do echo \"tests/test_$n.py ... ok\"; sleep 0.2; done; sleep 60")]), "us": [*TYPE, "until=test_6", "wait=2::works"], "them": [*TYPE, "until=test_6", "wait=2::works"]},
 "question": {**both([("say", "`keep` writes no line end behind a row. The files of the last weeks have the same fault, so one thing is yours to decide."), make, ("both", 'got = await ask(typing.Literal["Mend the old files too", "Only the new rows", "Show me one file first"], "Shall I also mend the 212 log files that stand on the disk? It takes a minute, and I keep a copy of each.", to="@people")\nsay(f"You said: {got}.")', 'got = await prompt(Literal["Mend the old files too", "Only the new rows", "Show me one file first"], "Shall I also mend the 212 log files that stand on the disk? It takes a minute, and I keep a copy of each.", to=OPERATOR)\nclose(f"You said: {got}.")')]), "us": [*TYPE, "until=Only the new rows", "wait=1::question"], "them": [*TYPE, "until=Only the new rows", "wait=1::question"]},
 "fails": {**both([("say", "I run the tests first."), make, ("fail", TEST + "; echo 'cannot open logs/2026-12-24.log: Permission denied' >&2; exit 2")], [("end", "The tests cannot write into `logs`: this folder belongs to root. Give it to your user with `sudo chown -R $USER logs`, then I go on.")]), "us": [*TYPE, "until=this folder belongs", "wait=1::fails"], "them": [*TYPE, "until=this folder belongs", "wait=1::fails"]},
 "stop": {**both([("say", "I run all the tests."), make, ("run", "echo 'test_1 ok'; echo 'test_2 ok'; sleep 60")]), "us": [*TYPE, "until=test_2 ok", "wait=1", "keys=<esc>", "wait=0.4::stop-once", "wait=6", "keys=<esc><esc>", "wait=2::stopped"], "them": [*TYPE, "until=test_2 ok", "wait=1", "keys=<esc>", "wait=0.4::stop-once", "keys=<esc>", "wait=2::stopped"]},
 "answer": {**both([make, look, ("end", LONG)]), "us": [*TYPE, "until=Say go", "wait=1::answer"], "them": [*TYPE, "until=Say go", "wait=1::answer"]},
 "edits": {**both([make, ("edit", "src/log.py", '  with open(path, "a") as log:\n    log.write(row.text)', '  with open(path, "a", encoding="utf-8") as log:\n    log.write(row.text + "\\n")'), ("run", "echo 'Ran 2 tests in 0.004s'; echo OK"), ("end", "Each row ends its line now, and both tests hold.")]), "us": [*TYPE, "until=▸ Changed", "wait=1::edits"], "them": [*TYPE, "until=both tests hold", "wait=1::edits"]},
 "rest": {**both([("say", "I look at what writes the log."), make, look, ("run", TEST), ("end", "`keep` writes a row with no line end, so two rows of one day stand on one line. `test_two_rows` shows it.\n\nShall I repair it in `src/log.py`, or in who calls it?")], [("say", "Then in `src/log.py`, once."), ("edit", "src/log.py", "log.write(row.text)", 'log.write(row.text + "\\n")'), ("run", "echo 'Ran 2 tests in 0.004s'; echo OK"), ("end", "It is repaired in `src/log.py`, one line, and both tests hold. Old files keep their joined rows.")], [("run", "ls logs 2>/dev/null | wc -l; echo '212 files, 9 of them with joined rows'"), ("end", "9 of 212 files have joined rows, all from the week of 14 December:\n\n- 2026-12-14 to 2026-12-18: 41 rows\n- 2026-12-19 to 2026-12-22: 17 rows\n\nI can part them, since each row begins with its time.")]),
   "us": [*TYPE, "until=who calls it", "wait=0.5", "keys=in src/log.py, once<enter>", "until=joined rows", "wait=0.5", "keys=how many old files are hit?<enter>", "until=begins with its time", "wait=1::rest"], "them": [*TYPE, "until=who calls it", "wait=0.5", "keys=in src/log.py, once<enter>", "until=joined rows", "wait=0.5", "keys=how many old files are hit?<enter>", "until=begins with its time", "wait=1::rest"]},
 "many": {"ours": """# agents
=== Two rows of one day
say("Three of us work on it: one reads the log, one writes the test, one asks you.")
ann, bob, cat = await asyncio.gather(*[start_agent(name) for name in ("reads-the-log", "writes-the-test", "moves-old-files")])
one = ask(str, "Read the log and say what fails", ann)
two = ask(str, "Write the test of it", bob)
three = ask(str, "Find how the old files are moved", cat)
await bash("echo 12 of 40; sleep 60")
=== Find how the old
answer(await ask(typing.Literal["Move them now", "Leave them"], "Shall the old files go into logs/old?", to="@people"))
=== Read the log and
await bash("echo 3 files; sleep 60")
=== Write the test of
await bash("echo 3 files; sleep 60")
""",
  "theirs": [("Two rows of one day", """prompt(None, "Three of us work on it: one reads the log, one writes the test, one asks you.", to=OPERATOR)
ann, bob, cat = chain("reads the log"), chain("writes the test"), chain("moves old files")
one = prompt(str, "Read the log and say what fails", on=ann)
two = prompt(str, "Write the test of it", on=bob)
three = prompt(str, "Find how the old files are moved", on=cat)
await bash("echo 12 of 40; sleep 60")"""), ("Find how the old", """got = await prompt(Literal["Move them now", "Leave them"], "Shall the old files go into logs/old?", to=OPERATOR)"""), ("Read the log and", """await bash("echo 3 files; sleep 60")"""), ("Write the test of", """await bash("echo 3 files; sleep 60")""")],
  "us": [*TYPE, "until=12 of 40", "until=Shall the old files", "wait=2::many", "press=4 agents", "wait=0.6", "press=reads-the-log +[a-z\\d]", "wait=1::agent", "keys=<esc>", "wait=1::agent-back"], "them": [*TYPE, "until=12 of 40", "until=Input", "wait=2::many", "keys=<ctrl+x><down>", "wait=1::agent", "keys=<ctrl+x><left>", "wait=1::agent-back"]},
 "settings": {"ours": 'say("The log is right again.")', "theirs": [("advance", "close('The log is right again.')")], "us": [*TYPE, "until=is right again", "keys=/config<enter>", "wait=1.5::settings"], "them": [*TYPE, "until=is right again", "keys=/config<enter>", "wait=1.5::settings"]},
 "sessions": {"ours": 'say("The log is right again.")', "theirs": [("Paint the door", "close('Done.')"), ("advance", "close('The log is right again.')")], "elsewhere": [("room", "Paint the door")], "outside": ["projects"], "us": [*TYPE, "until=is right again", "keys=<ctrl+p>", "wait=0.5", "type=session", "wait=1.5::sessions"], "them": [*DOOR, *TYPE, "until=is right again", "keys=<ctrl+p>", "wait=0.5", "type=session", "wait=1.5::sessions"]},
 "switch": {"ours": 'say("The log is right again.")', "theirs": [("Paint the door", "close('Done.')"), ("advance", "close('The log is right again.')")], "elsewhere": [("room", "Paint the door")], "outside": ["projects"], "us": [*TYPE, "until=is right again", "keys=<ctrl+p>", "wait=0.5", "type=paint", "wait=1.5::sessions-find", "keys=<enter>", "wait=2::sessions-other"], "them": [*DOOR, *TYPE, "until=is right again", "keys=<ctrl+p>", "wait=0.5", "type=paint", "wait=1.5::sessions-find", "keys=<down><down><enter>", "wait=2::sessions-other"]},
}
DONE, RUNS = [*TYPE, "until=both tests hold", "wait=1"], [*TYPE, "until=test_6", "wait=2"]
CALM = [*TYPE, "until=is right again", "wait=1"]
WISH = "Read the three newest logs first, then write me which days are joined, how many rows each of them has, and what a reader of the file would see. Change nothing yet, and say which of the old files you would leave as they are"
SCENES |= {
 "typing": {**both([make, ("end", "The log is right again.")]), **{side: [*CALM, "type=/", "wait=1::commands", "keys=<esc><backspace>", "wait=0.3", "type=@lo", "wait=1::files", "keys=<esc><backspace><backspace><backspace>", "wait=0.3", f"type={WISH}", "wait=0.5::draft"] for side in ("us", "them")}},
 "models": {**both([make, ("end", "The log is right again.")]), "outside": ("codex", "openai"), **{side: [*CALM, "keys=/model<enter>", "wait=1::models", "keys=<esc>", "wait=0.8::models-back"] for side in ("us", "them")}},
 "context": {**both([make, look, ("run", TEST), ("end", "The log is right again.")]), **{side: [*CALM, "keys=/context<enter>", "wait=1.5::context", "keys=<esc>", "wait=0.8::context-back"] for side in ("us", "them")}},
 "touch": {**SCENES["edits"], "us": [*DONE, "until=▸ Changed", "point=Changed src", "wait=0.3::hover-work", "press=Changed src", "wait=0.8::open-work", "press=changed 1 file", "wait=0.8::shut-work"], "them": [*DONE, "point=2 lines", "wait=0.3::hover-work", "press=2 lines", "wait=0.8::open-work", "press=5 lines", "wait=0.8::shut-work"]},
 "hold": {**SCENES["works"], "us": [*RUNS, "point=stop", "wait=0.3::hover-stop", "press=stop", "wait=1.5::pressed-stop"], "them": [*RUNS, "point=stop", "wait=0.3::hover-stop", "press=stop", "wait=1.5::pressed-stop"]},
}
PAST = [step for step in SCENES["rest"]["us"][:-1]] + ["wait=1"]
SCENES |= {
 "reads": {**SCENES["rest"], "us": [*PAST, "keys=/context<enter>", "wait=1", "press=■ Talk", "wait=1::context-turns", "keys=<esc>", "wait=0.8", "keys=/context<enter>", "wait=1", "press=■ Engine", "wait=1::context-engine"], "them": [*PAST, "keys=/context<enter>", "wait=1", "press=■ Turns", "wait=1::context-turns", "keys=<esc>", "wait=0.8", "press=■ Engine", "wait=1::context-engine"]},
 "past": {**SCENES["rest"], "us": [*PAST, "press=Changed src/log.py", "wait=0.8::past-open", "press=Revert log.py", "wait=1::undo"], "them": [*PAST, "press=src/log.py  .1", "wait=0.8::past-open", "keys=<esc>", "wait=0.8", "press=Revert log.py", "wait=1::undo"]},
}

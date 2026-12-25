#!/usr/bin/env python3
"""try_sessions.py: what an agent of furb gets of a session of Claude Code, made up in the form of real ones: each word of the person and none that a program wrote in his place, what was done, what was left, and where the rest stands. Each planted fault must break a case."""
# /// script
# [tool.furb.import_sessions]
# when = "after"
# reads = ["kits/starters"]
# ///
import json, os, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from made import Talk, ledger

class Room:
  def __init__(self, base, plant=None):
    self.base, self.top, self.work, self.to = base, base / "claude", base / "a room", base / "from"
    self.work.mkdir(); (base / "kit/sessions").mkdir(parents=True)
    for name in "session.py", "sessions/claude_code.py":
      text = (HERE / name).read_text()
      if plant and plant[0] == name: text = text.replace(plant[2], plant[3])
      (base / "kit" / name).write_text(text)

  def asks(self, **words):
    ran = subprocess.run([sys.executable, "-B", str(self.base / "kit/session.py")], input=json.dumps(words), cwd=str(self.work), env={**os.environ, "CLAUDE_CONFIG_DIR": str(self.top), "TO": str(self.to)}, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    assert not ran.returncode, ran.stderr[-600:]
    return json.loads(ran.stdout)
  def takes(self, talk, since=""):
    talk.write(str(self.top))
    return self.asks(id=talk.id[:8], to="$TO", since=since)
  def talk(self, folder): return Talk(os.path.realpath(str(folder)))

def his(got): return [text for who, text in got["parts"] if who == "@"]

def words(r):
  """What he said comes whole and in its order, however it reached the agent. What a program wrote as if he had, and a way that he left, comes as nothing of his."""
  t = r.talk(r.work)
  t.program("<command-name>/model</command-name>\n<command-args>opus</command-args>"); t.program("<local-command-stdout>Set model</local-command-stdout>")
  t.him("Paint the door."); t.program("The skill says so", isMeta=True); at = t.says("Which color?")
  t.him("Blue, no, wait."); t.says("I paint it blue."); t.last = at  # he went back
  t.him([{"type": "text", "text": "Red."}, {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "aGk="}}])
  one, two = t.begins("Read", {"file_path": "/x/one"}, message="both"), t.begins("Read", {"file_path": "/x/two"}, message="both")
  t.ends(one, "the first of two", parentUuid=one[1]); t.ends(two, "the second of two", parentUuid=two[1])
  t.row("attachment", attachment={"type": "queued_command", "prompt": "And the frame.", "commandMode": "prompt", "origin": {"kind": "human"}, "source_uuid": "x"}); t.him("And the frame.", promptSource="queued")
  t.row("attachment", attachment={"type": "queued_command", "prompt": "<task-notification>done</task-notification>", "commandMode": "task-notification"})
  t.program("News of a peer", origin={"kind": "peer"}, turnOrigin="peer"); t.program("It is nine.", promptSource="system")
  t.uses("AskUserQuestion", {"questions": []}, "answered", {"questions": [], "answers": {"Matt or gloss?": "Matt"}})
  t.uses("Bash", {"command": "rm -r door"}, "The user doesn't want to proceed. To tell you how to proceed, the user said:\nKeep the old one", "User rejected tool use", True)
  t.program("[Request interrupted by user]"); t.program("<bash-input>ls</bash-input>"); t.program("<bash-stdout>door</bash-stdout>"); t.program("Say it older.", promptSource=None, origin={})
  got = r.takes(t); image = os.path.join(os.path.dirname(got["talk"]), "images")
  assert [re.sub(r"\n\[image: .*", " [image]", one) for one in his(got)] == ["/model opus", "Paint the door.", "Red. [image]", "And the frame.", "Matt or gloss?\n→ Matt", "Keep the old one", "! ls", "Say it older."], his(got)
  assert [pathlib.Path(image, name).read_text() for name in os.listdir(image)] == ["hi"] and got["his"] == 8 and got["waits"], got
  told = pathlib.Path(got["talk"]).read_text()
  assert "the first of two" in told and "the second of two" in told and "blue" not in told, told
  for one in "It is nine", "The skill says so", "News of a peer": assert one not in told, told

def done(r):
  """Which files it changed, what it asked others and what it left open stands there, each once."""
  t = ledger(os.path.realpath(str(r.work)))
  t.uses("Bash", {"command": "sed -i s/a/b/ b.py"}, "", {"stdout": "", "bashEditDiff": {"files": [{"filePath": t.folder + "/b.py", "hunks": []}], "changedFiles": [t.folder + "/b.py"], "moreFiles": 0}})
  t.uses("Edit", {"file_path": t.folder + "/no.py", "old_string": "a", "new_string": "b"}, "String not found", error=True)
  t.uses("Bash", {"command": "serve", "run_in_background": True}, "runs", {"backgroundTaskId": "b1"}); t.uses("Bash", {"command": "build", "run_in_background": True}, "runs", {"backgroundTaskId": "b2"})
  t.program("<task-notification>\n<task-id>b2</task-id>\n</task-notification>", origin={"kind": "task-notification"})
  t.uses("TaskCreate", {"subject": "Paint it"}, result={"task": {"id": "1", "subject": "Paint it"}}); t.uses("TaskCreate", {"subject": "Sell it"}, result={"task": {"id": "2", "subject": "Sell it"}}); t.uses("TaskUpdate", {"taskId": "2", "status": "completed"})
  t.uses("Agent", {"description": "Looks at the wall", "prompt": "Look at the wall"}, "It is dry", {"agentId": "a1", "status": "completed"}); t.begins("Bash", {"command": "sleep 9"})
  aside = Talk(t.folder); aside.him("Look at the wall"); aside.says("It is dry, by the hand."); path = t.write(str(r.top)); folder = pathlib.Path(path[:-6], "subagents"); folder.mkdir(parents=True)
  (folder / "agent-a1.jsonl").write_text("".join(json.dumps({**row, "isSidechain": True}) + "\n" for row in aside.rows)); (folder / "agent-a1.meta.json").write_text(json.dumps({"agentType": "x", "description": "Looks at the wall"}))
  stands = {str(one): one.read_bytes() for one in r.top.rglob("*") if one.is_file()}
  got = r.takes(t); end, head = got["parts"][-1][1], got["parts"][0][1]
  assert "changed: sum.py, b.py\n" in end and "no.py" not in end and got["files"] == 2, end
  assert "- Read a file with no header" in end and "- Paint it" in end and "Add up a file" not in end and "Sell it" not in end, end
  assert "told their end: serve\n" in end and "in the middle of: Bash sleep 9" in end, end
  assert "agent-a1.md (Looks at the wall)" in head and "It is dry, by the hand." in pathlib.Path(got["talk"]).with_name("agent-a1.md").read_text(), head
  assert {str(one): one.read_bytes() for one in r.top.rglob("*") if one.is_file()} == stands, "the files of Claude Code changed"
  assert not os.stat(got["talk"]).st_mode & 0o077, "others can read the talk"
  assert "- Bash python3 sum.py march.csv [failed]\n  Traceback: march.csv" in pathlib.Path(got["talk"]).read_text() and "`python3 sum.py march.csv` (failed)" in str(r.takes(ledger(t.folder, id="5" * 8))["parts"]), got["parts"]

def again(r):
  """He went on there after it was taken over: a second time brings what is new, and nothing where nothing is."""
  t = ledger(os.path.realpath(str(r.work))); got = r.takes(t)
  assert his(got) == ["Write a program that adds up my invoices.", "Good. The invoices are numbered from 7301 on.", "Now read the file of March."] and not got["waits"], got
  assert "Nothing new" in r.takes(t, got["last"]).get("why", ""), "nothing is new, and it comes again"
  t.him("Then April."); more = r.takes(t, got["last"])
  assert his(more) == ["Then April."] and more["waits"] and "7301" in pathlib.Path(more["talk"]).read_text(), more

def long(r):
  """A session longer than what an agent reads: each word of his is there, the summary that a model made stands at its place, and what is cut names the lines that hold it."""
  t = r.talk(r.work); fact = "the key hangs behind the clock"
  for n in range(400):
    t.him("Step %d, please." % n); t.says("In step %d I looked at the wall. " % n + "It took a while. " * 30 + "I found that %s. " % fact * (n == 150) + "It took a while. " * 30)
    if n == 200: t.cut("This session is being continued. So far 200 steps were done.")
  got = r.takes(t); parts = got["parts"]; said = [text for who, text in parts if who == "Claude Code"]
  assert his(got) == ["Step %d, please." % n for n in range(400)] and 100_000 < sum(len(text) for _, text in parts) < 125_000, (len(his(got)), sum(len(text) for _, text in parts))
  assert [who for who, _ in parts].index("Claude Code, its summary of what was before") == 1 + 2 * 201 and "In step 399" in said[-1] and "It took a while. " * 29 in said[-1], [who for who, _ in parts][400:406]
  lines = pathlib.Path(got["talk"]).read_text().split("\n"); lo, hi = map(int, re.search(r"talk\.md:(\d+)-(\d+)", said[150]).groups())
  assert fact not in str(parts) and fact in "\n".join(lines[lo - 1:hi]) and "step 149" not in "\n".join(lines[lo - 1:hi]), said[150]
  t = r.talk(r.work); [t.him("Look: " + str(n) + " paste" * 1500) for n in range(60)]; got = r.takes(t)
  assert len(his(got)) == 60 and 60_000 < sum(map(len, his(got))) < 90_000 and len(his(got)[-1]) > 5000 and all(one.startswith("Look: %d paste" % n) and "talk.md:" in one for n, one in enumerate(his(got))), [len(one) for one in his(got)]

def lists(r):
  """The list names the sessions that a person had in this very folder, the newest first, by his own name for them, and none that a program began."""
  room = os.path.realpath(str(r.work)); other = room.replace(" ", "-"); os.mkdir(other)
  one, two = ledger(room, id="1" * 8), ledger(room, id="2" * 8); one.told("custom-title", customTitle="Mine"); one.told("ai-title", aiTitle="Not mine")
  for n, talk in enumerate((one, two, ledger(room, id="3" * 8, entrypoint="sdk-cli"), ledger(other, id="4" * 8))): os.utime(talk.write(str(r.top)), (10**9 + n, 10**9 + n))
  got = r.asks(most=9)["sessions"]
  assert [(each["id"][0], each["title"], each["last"], each["program"]) for each in got] == [("2", "Add up the invoices", "Now read the file of March.", "Claude Code"), ("1", "Mine", "Now read the file of March.", "Claude Code")], got
  assert "No session" in r.asks(id="9", to="$TO")["why"] and len(r.asks(most=1)["sessions"]) == 1

CASES = words, done, again, long, lists
S, C = "session.py", "sessions/claude_code.py"
PLANTS = [
  (C, "a way that he left comes too", "[rows[id][0] for id in order if id in on]", "[rows[id][0] for id in order]"),
  (C, "what stands before a compaction is lost", 'row.get("parentUuid") or row.get("logicalParentUuid")', 'row.get("parentUuid")'),
  (C, "the first of two tools at once has no result", "  on |= {id for id in order if rows[id][3] is not False and", "  on |= {id for id in () if rows[id][3] is not False and"),
  (C, "what he sent meanwhile stands twice", 'and said in queued: queued.remove(said); continue', "and False: continue"),
  (C, "what a skill says counts as his", 'if row.get("isMeta") or', "if"),
  (C, "his answer to a question is lost", '    if answers: return', "    if False: return"),
  (C, "why he refused is lost", 'for one in results(row) if one.get("is_error")', "for one in ()"),
  (C, "a file whose change failed counts as changed", '  if turn["failed"]: return []\n', ""),
  (C, "what a command changed is not seen", 'one = part(result, "bashEditDiff")', "one = {}"),
  (C, "what ended counts as at work", 'if "<task-notification" in text else ()', "if False else ()"),
  (C, "a session of a program stands in the list", """if b'"entrypoint":"sdk-' in head: continue""", "if False: continue"),
  (C, "a folder of nearly the same name brings its sessions", "    if coded(at) in names and os.path.realpath(at) != os.path.realpath(folder): continue", "    if False: continue"),
  (C, "the name that he gave gives way", 'last("custom-title", "customTitle") or ', ""),
  (S, "others can read the talk", "  os.umask(0o077)", "  os.umask(0o022)"),
  (S, "a second time brings all of it", "  new = turns[at:]\n", "  new = turns\n"),
  (S, "the summary is lost", "for one in those if one is summary or one", "for one in those if one"),
  (S, "a cut names other lines", '    turn["lo"] = len(lines) + 1\n', '    turn["lo"] = len(lines) + 40\n'),
  (S, "his words are cut before those of the agent", "    for one in mine[:-3]:\n      if total <= most * HIS: break", "    for one in mine[:-3]:\n      if total <= 9: break"),
  (S, "all is read however long it is", "MOST = 120_000", "MOST = 9_000_000"),
]

def fault(case, plant=None):
  base = pathlib.Path(tempfile.mkdtemp(prefix="furb-sessions-"))
  try: case(Room(base, plant))
  except Exception as why: return "%s: %s: %s" % (case.__name__, type(why).__name__, str(why)[:1500])
  finally: shutil.rmtree(str(base), ignore_errors=True)

if __name__ == "__main__":
  bad = [*filter(None, map(fault, CASES))]
  for plant in PLANTS if not bad else ():
    if (HERE / plant[0]).read_text().count(plant[2]) != 1: bad.append("the place of a planted fault is gone: " + plant[1])
    elif not any(fault(case, plant) for case in CASES): bad.append("no case sees that " + plant[1])
  print("\n".join([*bad, "%d cases, %d planted faults, %d do not hold" % (len(CASES), len(PLANTS), len(bad))]))
  sys.exit(bool(bad))

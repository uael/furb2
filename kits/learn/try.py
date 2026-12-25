#!/usr/bin/env python3
"""try.py: does look.py count each commit of an agent once, at the context that made it, and only a fix of its very lines that came soon? A real log and a real repository, and each case has a planted fault."""
# /// script
# [tool.furb.learn]
# when = "after"
# reads = ["kits/learn", "crates/furb-log/src/tables.sql", "crates/furb-log/src/entry.sql"]
# ///
import json, os, pathlib, sqlite3, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
TABLES = "".join((HERE.parents[1] / "crates/furb-log/src" / name).read_text() for name in ("tables.sql", "entry.sql"))
HOUR = 3600

class Log:
  """The log of an agent, as furb makes one."""
  def __init__(self, path):
    self.db, self.row = sqlite3.connect(str(path)), 0
    self.db.executescript("pragma journal_mode = wal;" + TABLES)
  def put(self, at, kind, key, *said):
    self.row += 1
    self.db.execute("insert into log(row, cause, at, kind, key, said) values(?, 1, ?, ?, ?, ?)", (self.row, at, kind, key and key.replace("N", str(self.row)), json.dumps([kind, *said])))
    return self.row
  def ran(self, kind, at, took, value):
    row = self.put(at, kind, None, "room", "x")
    self.put(at + took, "done", "done %s%d" % (kind, row), "%s%d" % (kind, row), value, None)
  def reply(self, at, took, tokens): self.ran("reply", at, took, ["print(1)", 9, {"read": 5000000, "written": tokens, "new": 0, "out": 0}])
  def asked(self, at, text, value):
    row = self.put(at, "ask", None, None, "main", "list[str]", text)
    self.put(at, "done", "done ask%d" % row, "ask%d" % row, value, None)
  def born(self, made): self.db.execute("insert into life(one, base, chance, source, made, first) values(1, '', 1, '', ?, '[]')", (made,)); self.db.commit()

def commit(at, title, **files):
  for name, text in files.items(): pathlib.Path(name).write_text(text)
  subprocess.run(["git", "add", "."], check=True)
  subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b.c", "-c", "commit.gpgsign=false", "commit", "-qm", title], check=True, env=dict(os.environ, GIT_COMMITTER_DATE="@%d +0000" % at, GIT_AUTHOR_DATE="@%d +0000" % at))
  return subprocess.run(["git", "rev-parse", "HEAD"], check=True, stdout=subprocess.PIPE, universal_newlines=True).stdout.strip()

def look(program):
  got = subprocess.run([sys.executable, "-B", str(program), "log"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
  assert not got.returncode, got.stderr[-400:]
  return got.stdout, [[cell.strip() for cell in line.strip("|").split("|")][1:] for line in got.stdout.split("\n") if line[:2] == "| "][1:]

def commits(program, now):
  """A copy leaves out what its source did, a commit that a command only lists is of nobody, and a fix counts for the commit whose lines it takes away."""
  subprocess.run(["git", "init", "-q"], check=True)
  t, log = int(now) - 40 * HOUR, Log("log")
  source = commit(t, "feat: of the source", s="a line of the source\n")
  log.ran("bash", t - 9, 20, [0, "[main %s] x" % source[:7]]); log.put(t + 30, "forget", None, None, [])
  log.put(t + 40, "created", "born", "me", "opus")
  one, two = commit(t + 100, "feat: one", a="the first line of it\n"), commit(t + 900, "feat: two", b="another line of it\n")
  log.reply(t + 60, 60, 30000); log.ran("bash", t + 90, 30, [0, "[main %s] one\n" % one[:9]]); log.ran("bash", t + 880, 60, [0, two])
  log.asked(t + 950, "Your context is compacted after this. What", ["a.md", os.getcwd() + "/b.md"]); log.asked(t + 951, "What else?", ["no.md"]); log.put(t + 960, "forget", None, None, [])
  fix = commit(t + 2 * HOUR, "fix: One holds", a="the first line is right\n")
  log.ran("bash", t + 2 * HOUR - 60, 120, [0, "%s fix\n%s feat: one" % (fix, one)])
  late = commit(t + 20 * HOUR, "fix: Late", b="another line, and late\n"); log.ran("bash", t + 21 * HOUR, 60, [0, "%s fix: Late" % late]); commit(t + 3 * HOUR, "feat: No fix", c="a line that is new\n", a="the first line is new\n")
  log.put(t + 30 * HOUR, "forget", None, None, []); log.reply(int(now) - 200, 60, 8000)
  young = commit(int(now) - 90, "feat: young", d="a line that is young\n"); log.ran("bash", int(now) - 95, 10, [0, young])
  log.born("born")
  text, rows = look(program)
  assert rows == [["2", "15k", "1", "1 of 2", "`a.md`, `b.md`"], ["1", "0k", "3", "0 of 1", ""], ["1", "8k", "1", "", ""]], rows
  assert text.startswith("One commit took 15k tokens and 1 minutes in the first context, and 8k and 1 in the last. Of the commits that are 6 hours old, a fix came that soon to 1 of the first 1 and to 0 of the next 2."), text[:300]

def answers(program, now):
  """An agent with no commit is measured by the asks of others and the messages of people that it answered, and one context alone is compared with nothing."""
  log = Log("log"); log.put(now - 900, "created", "born", "me", "opus"); log.reply(now - 890, 60, 1000); log.born("born")
  assert look(program)[0].startswith("This agent has one context so far"), look(program)[0]
  log.put(now - 800, "message", None, "@ada", "", "", "hello"); log.put(now - 790, "answer", None, "ask7", "ask7", 1)
  log.asked(now - 780, "Step back. What", []); log.put(now - 779, "answer", None, "ask%d" % (log.row - 1), "ask%d" % (log.row - 1), []); log.put(now - 700, "forget", None, None, []); log.reply(now - 600, 60, 4000); log.db.commit()
  rows = look(program)[1]
  assert rows == [["2", "0k", "0", ""], ["0", "", "", ""]] or rows == [["2", "0k", "1", ""], ["0", "", "", ""]], rows

def grows(program, now):
  """A reply that ran when the look began ends while the log is read, so its end stands in a row that the first question to the log did not hold."""
  log = Log("log"); log.put(now - 900, "created", "born", "me", "opus"); log.reply(now - 890, 60, 1000); own = log.put(now - 20, "reply", None, "room", "x"); log.born("born")
  held = {"__name__": "look"}; exec(compile(program.read_text(), str(program), "exec"), held)
  db, more = held["opened"]("log"), []
  class Grown:
    def execute(self, sql, *words):
      if "'done reply*'" in sql: log.put(now - 9, "done", "done reply%d" % own, "reply%d" % own, ["print(1)", 9, {"written": 70}], None); log.db.commit(); more.append(1)
      return db.execute(sql, *words)
  try: got = [(len(one["ran"]), one["tokens"]) for one in held["spans"](Grown(), [])]
  except KeyError as why: got = "KeyError: %s" % why
  assert more and got == [(1, 1000)], got

CASES = commits, answers, grows
def played(case, text):
  with tempfile.TemporaryDirectory() as room:
    here, program = os.getcwd(), pathlib.Path(room) / "look.py"
    program.write_text(text); (pathlib.Path(room) / "work").mkdir(); os.chdir(str(pathlib.Path(room) / "work"))
    try: case(program, time.time())
    finally: os.chdir(here)

PLANTS = [
  (commits, "the past of the source counts", "where key = (select made from life)), 0)\").fetchone()[0]  # a copy", "where key = 'none'), 0)\").fetchone()[0]  # a copy"),
  (commits, "a commit that a command lists counts for it", "began - 1 <= when <= at[row] + 1", "True"),
  (commits, "a late fix counts", " and when[one] - when[wrote[line]] <= SOON", ""),
  (commits, "each change of a line is a fix", "if MEND.search(title): ", ""),
  (commits, "a feature that names a fix is one", "^(?!\\w+(\\([^)]*\\))?!?: ).*", ""),
  (commits, "a young commit is judged", "for one in those for c in one[\"commits\"] if now - when[c] >= SOON", "for one in those for c in one[\"commits\"]"),
  (commits, "the answer to any question is a change of how it works", 'own["ask%d" % row] = False', 'own["ask%d" % row] = True'),
  (commits, "two things at once count twice", "ended - max(began, end)", "ended - began + 60"),
  (answers, "a question of a kit is a piece of work", " and words[2] not in own", ""),
  (grows, "a row that came while the log was read breaks the look", 'db.execute("begin")', "pass"),
  (answers, "one context is compared with itself", "if len(every) < 2:", "if False:"),
]

if __name__ == "__main__":
  text, bad = (HERE / "look.py").read_text(), 0
  for case in CASES:
    try: played(case, text)
    except AssertionError as why: bad += 1; print("%s: %s" % (case.__name__, str(why)[:600]))
  for case, name, old, new in PLANTS:
    if text.count(old) != 1: bad += 1; print("planted: %s: its place is gone" % name); continue
    try: played(case, text.replace(old, new))
    except AssertionError: continue
    bad += 1; print("planted: %s: NOT SEEN" % name)
  print("%d cases, %d planted faults, %d do not hold" % (len(CASES), len(PLANTS), bad))
  sys.exit(bool(bad))

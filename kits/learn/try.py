#!/usr/bin/env python3
"""try.py: does look.py count each commit of an agent once, at the context that made it, and only a fix of its very lines that came soon? A real log and a real repository, and each case has a planted fault."""
# /// script
# [tool.furb.learn]
# when = "after"
# reads = ["kits/learn", "crates/furb-log/src/tables.sql", "crates/furb-log/src/entry.sql"]
# ///
import contextlib, io, json, os, pathlib, sqlite3, subprocess, sys, tempfile, time, types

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

def count(program, name, hours, things=()):
  got = subprocess.run([sys.executable, "-B", str(program), "log", name, str(hours)], input=json.dumps(things), stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
  return got.stdout.strip() if not got.returncode else got.stderr.strip()

def look(program, things=()):
  got = subprocess.run([sys.executable, "-B", str(program), "log"], input=json.dumps(things), stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
  assert not got.returncode, got.stderr[-400:]
  here, _, own = got.stdout.rpartition("**This agent**\n\n")
  table = lambda text: [[cell.strip() for cell in line.strip("|").split("|")] for line in text.split("\n") if line[:2] == "| "]
  look.here = table(here), here
  return own, [row[1:] for row in table(own)][1:]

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

def everybody(program, now):
  """The four numbers of all work, each on the day of its commit or of the thing that he took. After two weeks they are told by the week."""
  subprocess.run(["git", "init", "-q"], check=True)
  noon = time.mktime(time.strptime(time.strftime("%Y-%m-%d", time.localtime(now)), "%Y-%m-%d")) + 12 * HOUR
  log = Log("log"); log.put(now - 900, "created", "born", "me", "opus"); log.reply(now - 890, 60, 1000); log.born("born")
  t, y = noon - 48 * HOUR, noon - 24 * HOUR
  commit(t, "feat: one", a="the first line of it\n"); commit(t + 60, "feat: two", b="another line of it\n"); commit(t + HOUR, "fix: One holds", a="the first line is right\n"); commit(t + 2 * HOUR, "fix: One holds well", a="the first line is right at last\n")
  commit(y, "feat: three", c="a line that nobody repairs\n"); commit(now - 60, "feat: young", d="a line that is young\n")
  look(program); (days, *rows), text = look.here
  day = lambda at: time.strftime("%d %b", time.localtime(at))
  assert (days, rows) == (["", day(t), day(y), day(noon)], [["Commits repaired within 6 hours", "2 of 4", "0 of 1", ""], ["Minutes until that repair, the median", "60", "", ""]]), look.here
  assert "comes here with the first one that ends" in text, text
  look(program, [[t, 1, 0], [t + 9, 4, 2], [y, 2, 1]]); (_, *rows), text = look.here
  assert rows[:2] == [["Rounds until a thing is taken", "2.5", "2.0", ""], ["Things that he came back to", "1 of 2", "1 of 1", ""]] and "comes here" not in text, look.here
  look(program, [[noon - 20 * 24 * HOUR, 3, 0], [y, 1, 0]]); (weeks, *rows), text = look.here
  assert weeks == [""] + ["%s to %s" % (day(noon - (7 * n - 1) * 24 * HOUR), day(noon - 7 * (n - 1) * 24 * HOUR)) for n in (3, 2, 1)] and rows[0][1:] == ["3.0", "", "1.0"], look.here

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

def busy(program, now):
  """Where git takes too long, the answer says so and leaves the repairs out: it never says that none was needed."""
  subprocess.run(["git", "init", "-q"], check=True)
  t, log = int(now) - 40 * HOUR, Log("log"); log.put(t, "created", "born", "me", "opus")
  one = commit(t + 100, "feat: one", a="the first line of it\n"); log.ran("bash", t + 90, 30, [0, one]); log.put(t + 200, "forget", None, None, [])
  fix = commit(t + 900, "fix: One holds", a="the first line is right\n"); log.ran("bash", t + 890, 30, [0, fix]); log.born("born")
  def run(words, **how):
    if "-p" in words: raise subprocess.TimeoutExpired(words, how["timeout"])
    return subprocess.run(words, **how)
  held, out, before = {"__name__": "look"}, io.StringIO(), (sys.argv, sys.stdin); exec(compile(program.read_text(), str(program), "exec"), held)
  held["subprocess"] = types.SimpleNamespace(run=run, PIPE=subprocess.PIPE, DEVNULL=subprocess.DEVNULL, TimeoutExpired=subprocess.TimeoutExpired)
  sys.argv, sys.stdin = ["look.py", "log"], io.StringIO("[]")
  try:
    with contextlib.redirect_stdout(out): held["main"]()
  finally: sys.argv, sys.stdin = before
  text = out.getvalue()
  assert text.startswith("This machine is too busy") and "0 of" not in text and "Fixed soon" not in text and "| Commits | Tokens each | Minutes each | Changed" in text, text

def changed(program, now):
  """Each change of how all work stands there with its number before and after. One of the four numbers is counted over the hours that are asked for, and where nothing was counted it is no zero."""
  subprocess.run(["git", "init", "-q"], check=True)
  log = Log("log"); log.put(now - 900, "created", "born", "me", "opus"); log.reply(now - 890, 60, 1000); log.born("born")
  assert "Changes to how" not in subprocess.run([sys.executable, "-B", str(program), "log"], input="[]", stdout=subprocess.PIPE, universal_newlines=True).stdout
  t = int(now) - 20 * HOUR
  commit(t - 40 * HOUR, "feat: old", z="a line that is old\n"); commit(t, "feat: one", a="the first line of it\n"); commit(t + HOUR, "fix: One holds", a="the first line is right\n")
  got = [count(program, *words) for words in (("repaired", 24), ("repaired", 90), ("minutes", 24), ("rounds", 24, [[now - 9, 4, 0], [now - 9, 1, 2], [t - 9 * HOUR, 9, 9]]), ("again", 24, [[now - 9, 4, 0], [now - 9, 1, 2]]), ("rounds", 24), ("minutes", 2), ("repaired", 2))]
  assert got == ["50.0", "33.3", "60.0", "2.5", "50.0", "Nothing of this kind was counted in the last 24 hours.", *["Nothing of this kind was counted in the last 2 hours."] * 2], got
  row = lambda what, after, at, **more: json.dumps(dict({"what": what, "number": "repaired", "undo": "u", "hours": 48, "at": at, "before": 30, "after": after}, **more)) + "\n"
  pathlib.Path("../changes").write_text(row("a | b", None, now - 60) + row("c", None, 9) + row("d", None, 9) + row("d", 12.5, 9) + row("e", 30, 9) + row("f", 31, 9, gone=True, number="count `x`", called="Doors | that stick"))
  look(program); rows = look.here[0]
  due = time.strftime("looks again %d %b %H:%M", time.localtime(now - 60 + 48 * HOUR))
  assert [[one[0], *one[2:]] for one in rows[-5:]] == [["a b", "30", due], ["c", "30", "could not be counted"], ["d", "30", "12.5, so it stays"], ["e", "30", "30, to be taken away"], ["f", "30", "31, taken away"]] and [one[1] for one in rows[-2:]] == ["Commits repaired, of 100", "Doors that stick"], rows

CASES = commits, answers, grows, everybody, busy, changed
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
  (commits, "each change of a line is a fix", " if MEND.search(title) else ()", ""),
  (everybody, "a commit that is young counts as one that held", "in when.items() if now - at >= SOON}", "in when.items()}"),
  (everybody, "the last repair counts and not the first", "found.setdefault(wrote[line], when[one] - when[wrote[line]])", "found[wrote[line]] = 9999"),
  (everybody, "what is over is counted on each day", "if begin <= at < begin + long * DAY]", "if begin <= at]"),
  (everybody, "a month is told by its last four days", "7 if now - first > 14 * DAY else 1", "1"),
  (commits, "a feature that names a fix is one", "^(?!\\w+(\\([^)]*\\))?!?: ).*", ""),
  (commits, "a young commit is judged", "for one in those for c in one[\"commits\"] if now - when[c] >= SOON", "for one in those for c in one[\"commits\"]"),
  (commits, "the answer to any question is a change of how it works", 'own["ask%d" % row] = False', 'own["ask%d" % row] = True'),
  (commits, "two things at once count twice", "ended - max(began, end)", "ended - began + 60"),
  (answers, "a question of a kit is a piece of work", " and words[2] not in own", ""),
  (grows, "a row that came while the log was read breaks the look", 'db.execute("begin")', "pass"),
  (busy, "a git that took too long counts as no repair", "except OSError: return", "except (OSError, subprocess.TimeoutExpired): return"),
  (changed, "a change that left the number as it was stays", 'after < row["before"]', 'after <= row["before"]'),
  (changed, "what nobody counted is zero", "if made else None", "if made else 0"),
  (changed, "a number is taken over all that there is", "since = now - hours * 3600", "since = 0"),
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

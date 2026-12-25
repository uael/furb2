#!/usr/bin/env python3
"""try.py: does look.py tell a person what ended, what waits for him and what was committed since the moment that he names? Real files of SQLite, with the tables that furb makes. Each case has planted faults."""
# /// script
# [tool.furb.agents]
# when = "change"
# reads = ["kits/agents", "crates/furb-log/src/tables.sql", "crates/furb-log/src/entry.sql"]
# ///
import datetime, importlib.util, json, os, pathlib, shutil, sqlite3, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
TABLES = "".join((HERE.parents[1] / "crates/furb-log/src" / name).read_text() for name in ("tables.sql", "entry.sql"))
NOW = datetime.datetime(2026, 12, 24, 12, 0).timestamp()  # a Thursday, at noon

def log(home, session, agent, rows, folder="/work/one", born=0):
  """The log of an agent, with rows as (how many hours ago, kind, key, words). One with a born is a copy, whose first rows are of its source."""
  place = home / "sessions" / session / agent
  place.mkdir(parents=True, exist_ok=True)
  (place.parent / "folder").write_text(folder)
  db = sqlite3.connect(str(place / "log"))
  db.executescript("pragma journal_mode = wal;" + TABLES)
  put = lambda row, at, kind, key, said: db.execute("insert into log(row, cause, at, kind, key, said) values(?, 1, ?, ?, ?, ?)", (row, at, kind, key, json.dumps(said)))
  for n, (ago, kind, key, said) in enumerate(rows):
    put(10 * n + 10, NOW - 3600 * ago, kind, key, [kind, *said])
    if kind in ("ask", "bash", "reply") and key is None and "over" not in said: db.execute("insert into call(name, row) values(?, ?)", ("ask%d" % (10 * n + 10), 10 * n + 10))
  put(10 * born + 5, NOW - 3600 * 900, "created", "born", ["created", agent, "opus"])
  db.execute("insert into life(one, base, chance, source, made, first) values(1, '', 1, ?, 'born', '[]')", ("main" if born else "",))
  db.commit(); db.close()
  os.utime(str(place / "log"), (NOW, NOW))  # a log that nobody wrote to since then is not opened

def ended(ago, id, words, answer, who="main"): return [(ago + .5, "ask", "%s %s.%s" % (who, who, id), [id, "str", words, [], who]), (ago, "answer", None, [id, id, answer])]

def recap(home, program, since, session="s1", **asked):
  got = subprocess.run([sys.executable, "-B", str(program)], input=json.dumps(dict(asked, since=since, now=NOW)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, env=dict(os.environ, FURB_HOME=str(home), TMPDIR=str(home / "sessions" / session / "main/tmp")))
  return got.returncode, got.stdout

def lacks(said, *words): return next(("it lacks %r: %s" % (word, said) for word in words if word not in said), None)
def holds(said, *words): return next(("it tells %r: %s" % (word, said) for word in words if word in said), None)

def session(home, program):
  """What ended since then, by who did most, under the name of now. What he said before, another session and what a copy has from its source are not told."""
  work = [*ended(9, "ask1", "Dig the well", "It is dug."), *ended(2, "ask2", "Paint the red door\nwith care", "What stands:\n\n| Door | State |\n| --- | --- |\n\n- **Painted** by hand."), *ended(1, "ask3", "Hang the lamp", "It hangs.")]
  log(home, "s1", "main", [(1.5, "say", None, ["room", "", "", "The garden is ready."]), (1.4, "say", None, ["room", "smith", "", "Go on."]), (1.2, "ask", "ask ask9", ["ask9", "str", "What stays?", [], "main"]), (1.1, "answer", None, ["ask9", "ask9", "all"])])
  log(home, "s1", "forge", [*work, (.5, "named", "main main.talk1", ["smith", "main"])])
  log(home, "s1", "twin", [*work, *ended(.2, "ask4", "Try the bell", "It rings.")], born=6)
  log(home, "s1", "cook", ended(.1, "ask6", "Sweep the yard", "It is swept."))
  log(home, "s2", "main", ended(1, "ask5", "Mow the lawn", "It is mown."), folder="/work/two")
  code, said = recap(home, program, "3h")
  if code: return "it ends with %s: %s" % (code, said)
  if [row.split(" | ")[0] for row in said.split("\n") if row.startswith("| ")][2:] != ["| smith", "| cook", "| main", "| twin"]: return "the rows are %s" % said
  return lacks(said, "in this session: 4 tasks ended, 4 agents spoke.", "| smith | 2 | Hang the lamp → It hangs. |", "| main |  | The garden is ready. |", "| twin | 1 | Try the bell → It rings. |") or holds(said, "well", "lawn", "stays", "Go on") or lacks(recap(home, program, "09:45")[1], "| smith | 2 |", "Since Thu 24 Dec 09:45, in this")

def machine(home, program):
  """All sessions of the machine, each with its folder, and a log that is damaged hides no other and is named."""
  log(home, "s1", "main", ended(2, "ask2", "Paint the door", "What stands:\n\n| Door | State |\n| --- | --- |\n\n- **Painted** by hand.", who="kid"))
  log(home, "s2", "main", ended(1, "ask5", "Mow the lawn", "It is mown.", who="kid"), folder="/work/two")
  (home / "sessions/s1/torn").mkdir(); (home / "sessions/s1/torn/log").write_bytes(b"SQLite format 3\0" + b"x" * 5000); os.utime(str(home / "sessions/s1/torn/log"), (NOW, NOW))
  code, said = recap(home, program, "3h", everywhere=True)
  return lacks(said, "in all sessions of this machine: 2 tasks ended, 2 agents spoke", "| main | 1 | Paint the door → Painted by hand. |", "| main of two | 1 | Mow the lawn → It is mown. |", "Not read: s1/torn")

def waits(home, program):
  """What waits for him stands first, whenever it was asked. A pause is no question, and what is over asks nothing."""
  log(home, "s1", "main", [(30, "ask", None, ["room", "@people", "bool", "Shall the door be red?", []]), (1, "ask", None, ["room", "@people", "typing.Literal['go on'] | str", "main is paused, and /resume goes on", [{"state": "paused"}]]), (1, "ask", None, ["room", "@people", "bool", "Is it over?", [], "over"]), *ended(1, "ask3", "Hang the lamp", "It hangs.", who="kid")])
  log(home, "s1", "still", [(40, "ask", None, ["room", "@people", "bool", "May the old lamp go?", []]), *ended(40, "ask4", "Count the lamps", "Nine.", who="kid")])  # nothing happened to it since
  for one in (home / "sessions/s1/still").glob("log*"): os.utime(one, (NOW - 40 * 3600,) * 2)
  code, said = recap(home, program, "3h")
  if "Nine" in said: return "what ended long ago is told: " + said
  return lacks(said, "**Waits for you**\n- still, for 40 h 00 min: May the old lamp go?\n- main, for 30 h 00 min: Shall the door be red?\n\n| Who") or holds(said, "paused", "over?")

def stands(home, program):
  """His last wish comes first with what came of it, then what waits, then all that each agent has in work. What a command gave back is no word of an agent. A moment can be seconds."""
  log(home, "s1", "main", [(30, "ask", None, ["room", "@people", "bool", "Shall the door be red?", []]), (.005, "say", None, ["command7", "@ada", "command7", "What /recap told before."])])
  given = {"work": [["smith", ["Paint the door\nred", "Hang the lamp"]], ["cook", ["Bake"]]]}
  code, said = recap(home, program, NOW - 60, wish={"words": "a red door", "state": "done", "with": "", "result": "Go and see it."}, **given)
  if code or said != "Since Thu 24 Dec 11:59, in this session: nobody ended a task.\n\n**You asked last**: a red door\n\nIt is done. Go and see it.\n\n**Waits for you**\n- main, for 30 h 00 min: Shall the door be red?\n\n| Who | In work |\n| --- | --- |\n| smith | Paint the door; Hang the lamp |\n| cook | Bake |\n\n**Before you close this session**: 3 tasks not answered yet; 1 question that waits for you.\n": return "it says %s %s" % (code, said)
  return lacks(recap(home, program, "1h", wish={"words": "a red door", "state": "open", "with": "smith, cook", "result": ""})[1], "It is open, with smith, cook.")

def whose(home, program):
  """Where a piece of work is done: who has it since when, in whichever session, who ended it, and whom he told of it. Who was renamed stands there by his name of now, and a copy does not answer for its source."""
  door = ended(3, "ask3", "Look at the shed.\nPaint the red door", "It is painted.")
  log(home, "s1", "main", [(800, "ask", None, ["room", "forge", "str", "The RED door needs a lock", []]), (1, "ask", None, ["room", "cook", "str", "Paint the door blue", []]), (2, "ask", None, ["room", "@people", "bool", "Shall it be a red door?", []]), (4, "message", "ada", ["@ada", "", "", "I want a red door"]), (4, "message", "kid", ["kid", "", "", "The red door is a nice one"])])
  log(home, "s1", "forge", [*door, (.5, "named", "main main.talk1", ["smith", "main"])])
  log(home, "s1", "twin", [*door, *ended(.1, "ask9", "Which red door stays?", "all", who="twin")], born=2)
  log(home, "s2", "main", [(.5, "ask", None, ["room", "judge", "str", "Is the red door right?", []])], folder="/work/two")
  code, said = recap(home, program, "Red door")
  if code or said != 'Of "Red door", in all sessions of this machine since Tue 24 Nov: 4 pieces of work.\n\n**In work**\n- judge of two, for 30 min: Is the red door right?\n- smith, for 33 days 8 h: The RED door needs a lock\n\n**Done**\n- smith, 3 h 00 min ago: Paint the red door → It is painted.\n\n**You said**\n- to main, 4 h 00 min ago: I want a red door\n': return "it says %s %s" % (code, said)
  return lacks(recap(home, program, "lamp")[1], ": 0 pieces of work.\nA moment reads as 2h, 90m")

def quiet(home, program):
  """With nothing to tell it says so."""
  log(home, "s1", "main", ended(9, "ask1", "Dig the well", "It is dug.", who="kid"))
  code, said = recap(home, program, "1h")
  if code or said != "Nothing ended and nobody spoke to you since Thu 24 Dec 11:00.\n\n**This session can be closed**: nothing runs or waits.\n": return "it says %s %r" % (code, said)

def commit(place, hours, title, then="true"):
  """A commit of so many hours ago, and a command behind it."""
  place.mkdir(exist_ok=True)
  env = dict({name: value for name, value in os.environ.items() if not name.startswith("GIT_")}, GIT_COMMITTER_DATE="@%d +0000" % (NOW - 3600 * hours), GIT_AUTHOR_DATE="@%d +0000" % (NOW - 3600 * hours))
  subprocess.run("git init -q . 2> /dev/null; git -c user.name=a -c user.email=a@b -c core.hooksPath=/dev/null commit -q --allow-empty -m '%s' && %s" % (title, then), shell=True, cwd=str(place), env=env, check=True)

def closed(home, program):
  """Whether the session can be closed: yes only when nothing runs or waits and all that it made stands elsewhere too. What runs for a kit, a commit from before it and a worktree that is older hold nothing open."""
  place = home.parent / "shop"
  commit(place, 2000, "Dig", "git branch old && git worktree add -q ../older old && touch -t 202001010000 ../older/.git")
  log(home, "s1", "main", [(1, "say", None, ["room", "", "", "All is well."]), (3, "bash", None, [None, "watch the shop"]), (3, "bash", None, ["ask1", "python3 %s/team.py" % program.parent])], folder=str(place))
  if bad := lacks(recap(home, program, "3h")[1], "**This session can be closed**: nothing runs or waits, and all in shop is committed and pushed."): return bad
  log(home, "s1", "cook", [(1, "reply", None, ["ask1", "opus/high", 0, []])], folder=str(place))
  if bad := lacks(recap(home, program, "3h")[1], "**Before you close this session**: 1 agent in the middle of a reply."): return bad
  shutil.rmtree(str(home / "sessions/s1/cook"))
  commit(place, 1, "Paint", "git init -q --bare ../far && git remote add origin ../far && git push -q origin HEAD:main && git worktree add -q -b new ../newer"); commit(place, .5, "Hang", "echo red > door.txt")
  log(home, "s1", "smith", [(2, "bash", None, ["ask1", "cargo test"])], folder=str(place))
  code, said = recap(home, program, "3h")
  if bad := lacks(said, "**Before you close this session**: 1 command at work, the oldest for 2 h 00 min: cargo test; 1 file not committed: door.txt; 1 commit not pushed; 1 worktree that it made: ", "/newer.\n") or holds(recap(home, program, "3h", everywhere=True)[1], "close"): return bad
  subprocess.run(["git", "-C", str(place), "remote", "remove", "origin"], check=True)
  if bad := lacks(recap(home, program, "3h")[1], "2 commits not pushed, and there is no remote"): return bad
  (place / ".git/index").write_bytes(b"torn")
  return lacks(recap(home, program, "3h")[1], "what git holds of shop could not be read")

def commits(home, program):
  """The commits of the folder since then, with the last one."""
  place = home.parent / "shop"
  for hours, title in ((9, "Dig"), (2, "Paint"), (1, "Hang the lamp")): commit(place, hours, title)
  log(home, "s1", "main", ended(1, "ask3", "Hang the lamp", "It hangs.", who="kid"), folder=str(place))
  return lacks(recap(home, program, "3h")[1], "1 task ended, 2 commits, 1 agent spoke.", "2 commits in shop, the last: Hang the lamp")

def moments(home, program):
  """A moment as a person says it. One that nobody can read, or that is still to come, names those that he can say."""
  spec = importlib.util.spec_from_file_location("look_now", str(program)); made = importlib.util.module_from_spec(spec); spec.loader.exec_module(made)
  day = lambda d, h=0, m=0: datetime.datetime(2026, 12, d, h, m).timestamp()
  for words, want in (("90m", NOW - 5400), ("3 days", NOW - 3 * 86400), ("since 2 hours", NOW - 7200), ("09:15", day(24, 9, 15)), ("18:00", day(23, 18)), ("18h", NOW - 18 * 3600), ("9h30", day(24, 9, 30)), ("today", day(24)), ("yesterday", day(23)), ("yesterday 18:00", day(23, 18)), ("monday 18:00", day(21, 18)), ("thursday 18:00", day(17, 18)), ("2026-12-20 08:30", day(20, 8, 30)), ("today 18:00", None), ("2026-12-30", None), ("soon", None), ("25:00", None), ("", None)):
    if made.moment(words, NOW) != want: return "%r is %s and not %s" % (words, made.moment(words, NOW), want)

def results(home, program):
  """The last result of each agent: a change, an answer, a word to a person or a landing, and 0 for one that only looked. What a copy has from its source is none of its own, and one that was still for an hour is left out."""
  look_, brings = [(.1, "bash", None, ["bash", "ask1", "ls"])], lambda ago: (ago, "bash", None, ["bash", "ask1", "cargo xtask land 'a title'"])
  log(home, "s1", "main", [(3, "write", None, ["write", "ask1", "a.txt", "a"]), *look_]); log(home, "s1", "smith", [(5, "write", None, ["write", "ask1", "a.txt", "a"]), brings(2), *look_])
  log(home, "s1", "twin", [(3, "write", None, ["write", "ask1", "a.txt", "a"]), (2, "named", "main main.talk1", ["older", "main"]), *look_], born=2); log(home, "s1", "still", [brings(2)])
  for one in (home / "sessions/s1/still").glob("log*"): os.utime(str(one), (NOW - 7200, NOW - 7200))  # the SQLite of macOS leaves its journal, with the time of now
  got = json.loads(recap(home, program, 0, gave=True)[1])
  want = {"main": NOW - 3 * 3600, "smith": NOW - 2 * 3600, "twin": 0}
  return "" if got == want else "%r and not %r" % (got, want)

def begun(home, program):
  """What each agent was begun for: the first task of another, or the first words of a person, and never what a copy has from its source."""
  task = lambda ago, words: (ago, "ask", "main main.ask%d" % ago, ["ask1", "str", words, [], "main"])
  log(home, "s1", "smith", [task(3, "You are a copy of main. Take the red door: paint it by noon. Then rest.\n[main asks: answer with str]"), task(2, "Hang the lamp")])
  log(home, "s1", "twin", [task(3, "Dig the well"), (2, "ask", "main main.ask2", ["ask2", "str", "Read /work/one/doc/lamps.md whole", [], "main"])], born=1)
  log(home, "s1", "cook", [(2, "message", None, ["@kid", "", "", "Sweep the yard"]), (1, "ask", "main main.ask3", ["ask3", "str", "Mow the lawn", [], "main"])]); log(home, "s1", "idle", [(1, "bash", None, ["bash", "ask1", "ls"])])
  for name, rows in ("ash", "the bell"), ("elm", "the lock"): log(home, "s1", name, [(1, "ask", "main main.ask4", ["ask4", "str", "You are %s. Judge one piece with care.\nYour rows: %s" % (name, rows), [], "main"])])
  spec = importlib.util.spec_from_file_location("look_begun", str(program)); made = importlib.util.module_from_spec(spec); spec.loader.exec_module(made)
  got = made.begun(home / "sessions/s1", ["smith", "twin", "cook", "idle", "ash", "elm", "gone"])
  want = {"smith": "the red door: paint it by noon", "twin": "Read lamps.md whole", "cook": "Sweep the yard", "idle": "", "ash": "the bell", "elm": "the lock"}
  return "" if got == want else "%r and not %r" % (got, want)

CASES = {
  begun: [("if count[same(one)] < 2", "if count[same(one)] < 9"), ("while m := LEADS.match(one + \" \"): one = one[m.end():]", "pass"), ("words[:1], default", "words[:0], default"), ("is not null and row > ? and undone is null order by row limit 20", "is not null and ? >= 0 and undone is null order by row limit 20")],
  results: [("< now - 3600: continue", "< 0: continue"), ("*brought[:1]", "*brought[:0]"), ("kind = ? and row > ? and undone", "kind = ? and ? >= 0 and undone"), ("kind = 'named' and row > ?", "kind = 'named' and ? >= 0")],
  session: [("order by row\", (born,)): name = json.loads(said)[1]", "order by row\", (born,)): pass"), ("where at >= ? and row > ? and", "where at >= ? and ? >= 0 and"), ("where at >= ? and", "where ? > 0 and"), ('not in ("ask", ', "not in ("), ('str(said[2] or "@")[0] == "@"', "True"), ("rows.sort(key=lambda x: (-x[0], x[1]))", "rows.sort(key=lambda x: x[1])")],
  machine: [("append(one)\n    except (OSError, ValueError, sqlite3.Error) as no", "append(one)\n    except ZeroDivisionError as no"), ('"%s of %s" % (one["name"], place.name)', 'one["name"]'), ('if row[-1] != ":"', "if row"), (' and row.strip()[:1] != "|"', "")],
  waits: [("name, at, said from call join entry on entry.row = call.row", "name, at, said from entry left join call on entry.row = call.row"), ("if not re.search(r\"state", "if True or re.search(r\"state"), ('if fresh or one["waits"]', "if fresh")],
  stands: [("  if wish: out +=", "  if 0: out +="), ('"; ".join(first(text, 80) for text in those)', "first(those[0], 80)"), ("  if not isinstance(words, str): return words\n", ""), ('", with " + wish["with"]', '""'), (' and str(said[1])[:7] != "command"', "")],
  whose: [("named.get(who, who[1])", "who[1]"), ("* (who[0] != own)", "* 0"), ('if said[2][:1] != "@" and hit', "if hit"), ('if said[1][:1] == "@" and hit', "if hit"), (" or how == \"in work\"", ""), ("text.lower() for word", "text for word"), ("next((row for row in text.splitlines() if hit(row)), text)", "text"), ('if key.split()[0] in ("ask", log.parent.name, name): continue', "if 0: continue")],
  quiet: [("if not rows and not waits and not commits and not work and not wish: out", "if False: out")],
  commits: [('"--since=@%d" % since', '"--all"')],
  closed: [("where kind = 'reply' limit 1", "where kind = 'none' limit 1"), (" and KITS not in said[2]", ""), ("if said[1] and KITS", "if KITS"), ('"--since=@%d" % born, ', ""), (".st_mtime >= born", ".st_mtime >= 0"), ('"--not", "--remotes", ', ""), ("  if left: return", "  if 0: return"), ('  if not said.get("everywhere"): out +=', "  if 1: out +="), ('", and there is no remote"', '""'), ('[] if "not a git repository" in got.stderr or not os.path.isdir(place) else None', '[]')],
  moments: [("days=7 if named else 1", "days=1"), ("and not any(word in DAYS for word in words): return None", "and False: return None")],
}

def main():
  code = (HERE / "look.py").read_text()
  def play(one):
    case, (old, new) = one
    if old and code.count(old) != 1: return "%s: the place of %r is there %d times" % (case.__name__, old, code.count(old))
    with tempfile.TemporaryDirectory() as folder:
      program = pathlib.Path(folder, "look.py"); program.write_text(code.replace(old, new) if old else code)
      try: bad = case(pathlib.Path(folder, "home"), program)
      except Exception as no: bad = repr(no)
    if bool(bad) != bool(old): return "%s: %s" % (case.__name__, bad or "the planted fault %r was not seen" % old)
  plays = [(case, fault) for case, faults in CASES.items() for fault in [("", ""), *faults]]
  with ThreadPoolExecutor(8) as pool: failed = [no for no in pool.map(play, plays) if no]  # each one waits for the disk and for its program, and uses little of the processor
  print("%d cases, %d planted faults, %d do not hold" % (len(CASES), len(plays) - len(CASES), len(failed)), *failed, sep="\n")
  return bool(failed)

if __name__ == "__main__": sys.exit(main())

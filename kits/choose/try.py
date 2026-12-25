#!/usr/bin/env python3
"""try.py: does look.py tell what was decided, by whom, and what only went away? Real files of SQLite, with the tables that furb makes. Each case has planted faults."""
# /// script
# [tool.furb.choose]
# when = "change"
# reads = ["kits/choose", "crates/furb-log/src/tables.sql", "crates/furb-log/src/entry.sql"]
# ///
import json, os, pathlib, shutil, sqlite3, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
TABLES = "".join((HERE.parents[1] / "crates/furb-log/src" / name).read_text() for name in ("tables.sql", "entry.sql"))

def log(home, agent, rows, born=0):
  """The log of an agent, with rows as (when, kind, words), the first one row 1. One with a born is a copy, whose rows up to there are of its source."""
  place = home / "s1" / agent
  place.mkdir(parents=True)
  db = sqlite3.connect(str(place / "log"))
  db.executescript("pragma journal_mode = wal;" + TABLES)
  for n, (at, kind, *said) in enumerate(rows, 1): db.execute("insert into log(row, cause, at, kind, key, said) values(?, 1, ?, ?, ?, ?)", (n, at, kind, "born" if n == born else None, json.dumps([kind, *said])))
  db.execute("insert into life(one, base, chance, source, made, first) values(1, '', 1, ?, 'born', '[]')", ("main" if born else "",))
  db.commit(); db.close()

def look(home, program):
  got = subprocess.run([sys.executable, "-B", str(program)], input="{}", stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, env=dict(os.environ, FURB_SESSION=str(home / "s1")))
  if got.returncode: raise RuntimeError(got.stderr[-600:])
  return json.loads(got.stdout)

def asks(at, words, **more): return (at, "ask", "room", "@people", "str", words, [dict({"looks": {"a": ["", ""], "b": ["", ""]}, "best": ["a"], "weights": {}, "until": 0}, **more)])
def off(at, *those): return (at, "ask", None, "@people", "None", "put off", [{"state": "put off", "goes": True, "leaves": list(those)}])
def stop(at, name, *who): return (at, "stop", None, name, *who)

def ends(home, program):
  """Each stands at the time of its choice. A time that ran out decided it. A question that its agent took back decided nothing, also when it was put off and its time had passed by then."""
  log(home, "main", [
    asks(1, "left alone", until=50), asks(1, "put off to its end", until=50), asks(1, "taken up late", until=50), asks(1, "taken up soon", until=50), asks(1, "he answers"), asks(1, "still open"),
    off(10, "ask2", "ask3", "ask4"), stop(20, "ask7"), off(20, "ask2", "ask3"), (30, "answered", "@ada", "ask5", "b"),
    stop(50, "ask1", "@ada"), stop(50, "ask4"), stop(60, "ask2"), stop(60, "ask9"), off(60, "ask3"), stop(65, "ask15"), stop(70, "ask3"),
    asks(80, "nobody is asked", alone=True), stop(80, "ask18"), asks(85, "one leads", alone=True, led=55), stop(85, "ask20")])
  got = {row[3]: (row[2], row[6], row[7]) for row in look(home, program)["rows"]}
  want = {"left alone": (50, ["a"], "late"), "taken up soon": (50, ["a"], "late"), "he answers": (30, ["b"], "@ada"), "still open": (1, [], ""), "nobody is asked": (80, ["a"], ""), "one leads": (85, ["a"], "led")}
  if got != want: return "it tells %s and not %s" % (got, want)

def copied(home, program):
  """What a copy has from its source is told once, and a log that nobody can read is named and hides no other."""
  log(home, "main", [asks(1, "one")])
  log(home, "twin", [asks(1, "one"), (2, "created", "twin"), asks(3, "two")], born=2)
  (home / "s1/torn").mkdir(); (home / "s1/torn/log").write_bytes(b"SQLite format 3\0" + b"x" * 5000)
  got = look(home, program)
  if [(row[0], row[3]) for row in got["rows"]] != [("main", "one"), ("twin", "two")]: return "it tells %s" % got["rows"]
  if len(got["left"]) != 1 or got["left"][0][:5] != "torn:": return "not read is %s" % got["left"]

def kept(home, program):
  """What a look read of a log is kept, so the next one reads what came after. Another log at its place is read anew."""
  def told(): return [(row[3], row[6]) for row in look(home, program)["rows"]]
  place = home / "s1/main/log"
  log(home, "main", [asks(1, "one")])
  if told() != [("one", [])]: return "at first it tells %s" % told()
  db = sqlite3.connect(str(place)); db.execute("insert into log(row, cause, at, kind, said) values(2, 1, 2, 'answered', ?)", (json.dumps(["answered", "@ada", "ask1", "b"]),)); db.commit(); db.close()
  if told() != [("one", ["b"])]: return "after the answer it tells %s" % told()
  log(home, "other", [asks(5, "two"), asks(6, "three"), asks(7, "four")]); os.replace(str(home / "s1/other/log"), str(place)); shutil.rmtree(str(home / "s1/other"))
  if told() != [("two", []), ("three", []), ("four", [])]: return "of another log at its place it tells %s" % told()

CASES = {
  ends: [(" or [x for those in off.values() for x in those if x == name_]", " or []"), ("off.pop(name_, None) or", ""), (' and x[:1] != "@"', ""), ('if how.get("until") and at >= how["until"]: how["until"] = None', 'how["until"] = None'), ('at >= how["until"]: one[2]', 'at < how["until"]: one[2]'), ('"" if how.get("alone") else "late"', '"late"'), ("one = asks[said[2]][2]; one[2] = at", "one = asks[said[2]][2]"), ('"led" if how.get("led") else ', '')],
  kept: [("if had and had[0] == changed:", "if had:"), ("had[1] == mark and ", "")],
  copied: [("where row > ? and", "where ? >= 0 and"), ("except (OSError, ValueError, sqlite3.Error) as no: return", "except ZeroDivisionError as no: return")],
}

def main():
  code, failed, plants = (HERE / "look.py").read_text(), [], 0
  for case, faults in CASES.items():
    for old, new in [("", ""), *faults]:
      plants += bool(old)
      if old and code.count(old) != 1: failed.append("%s: the place of %r is there %d times" % (case.__name__, old, code.count(old))); continue
      with tempfile.TemporaryDirectory() as folder:
        program = pathlib.Path(folder, "look.py"); program.write_text(code.replace(old, new) if old else code)
        try: bad = case(pathlib.Path(folder, "home"), program)
        except Exception as no: bad = repr(no)
      if bool(bad) != bool(old): failed.append("%s: %s" % (case.__name__, bad or "the planted fault %r was not seen" % old))
  print("%d cases, %d planted faults, %d do not hold" % (len(CASES), plants, len(failed)), *failed, sep="\n")
  return bool(failed)

if __name__ == "__main__": sys.exit(main())

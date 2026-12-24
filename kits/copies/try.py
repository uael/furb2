#!/usr/bin/env python3
"""try.py: is an agent copied to a folder and to another machine so that its log is whole there? A program in place of ssh plays the other machine, and each case has a planted fault."""
# /// script
# [tool.furb.copies]
# when = "change"
# reads = ["kits/copies"]
# ///
import contextlib, os, pathlib, shutil, sqlite3, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
SSH = """#!/bin/sh
while [ "$1" = -o ]; do shift 2; done
[ "$1" = home ] || { echo "ssh: Could not resolve hostname $1" >&2; exit 255; }
shift; cd "$THERE" && exec sh -c "$*"
"""

class Session:
  """The folder of an agent whose last rows stand beside its log, as while its daemon runs."""
  def __init__(self, at, text):
    self.at, self.there = at, at / "there"
    self.agent, self.program = at / "sessions/s1/main", at / "copies.py"
    (self.agent / "tmp").mkdir(parents=True); self.there.mkdir(); (at / "bin").mkdir()
    self.program.write_text(text)
    ssh = at / "bin/ssh"; ssh.write_text(SSH); ssh.chmod(0o755)
    (self.agent / "words.jsonl").write_text("a word\n"); (self.agent / "pages").write_text("large")
    for name in "folder", "people.json", "build.json", "named.person", "archived", "lock": (self.agent.parent / name).write_text(name)
    self.db = sqlite3.connect(self.agent / "log"); self.db.execute("pragma journal_mode = wal"); self.db.execute("create table log(said)")
    self.adds("first")

  def adds(self, said): self.db.execute("insert into log values(?)", [said]); self.db.commit()

  def runs(self, to, *more):
    env = {**os.environ, "TMPDIR": str(self.agent / "tmp"), "THERE": str(self.there), "PATH": f"{self.at / 'bin'}:{os.environ['PATH']}"}
    got = subprocess.run([sys.executable, "-B", str(self.program), str(to), *more], env=env, capture_output=True, text=True, timeout=60)
    assert not got.stderr, f"it raised {got.stderr[-600:]}"
    return got.returncode, got.stdout.strip()

  def holds(self, below):
    """What the log of the copy holds, read with nothing beside it."""
    db = sqlite3.connect(f"{(below / 's1/main/spares/0').as_uri()}?mode=ro&immutable=1", uri=True)
    try: return [said for said, in db.execute("select said from log")]
    except sqlite3.Error as x: return str(x)
    finally: db.close()

def whole(s, to, below):
  assert s.runs(to) == (0, ""), "the first copy fails or says something"
  assert s.holds(below) == ["first"], "the copy lacks what stood beside the log"
  s.adds("second")
  assert s.runs(to) == (0, "") and s.holds(below) == ["first", "second"], "the next copy lacks the new row"
  names = {str(one.relative_to(below / "s1")) for one in (below / "s1").rglob("*")}
  assert names == {"main", "main/spares", "main/spares/0", "main/words.jsonl", "folder", "people.json", "named.person", "archived"}, f"the copy holds {sorted(names)}"
  assert (below / "s1").stat().st_mode & 0o077 == 0, "others can read the copy"
  assert not [*(s.agent / "tmp").iterdir()], "something of the copy stays behind"

def folder(s): whole(s, s.there, s.there)

def machine(s):
  (s.there / "furb").mkdir(); whole(s, "home:furb", s.there / "furb")

def opened(s):
  """The session was put away as it was copied, and he opened it again."""
  (s.there / "furb").mkdir()
  for to, below in (s.there, s.there), ("home:furb", s.there / "furb"):
    (s.agent.parent / "archived").write_text(""); s.runs(to); assert (below / "s1/archived").exists(), "the copy does not say that it is put away"
    (s.agent.parent / "archived").unlink(); s.runs(to)
    assert not (below / "s1/archived").exists() and (below / "s1/folder").exists(), "a session that he opened again comes back put away"

def kits(s):
  """A kit that was made in the session stands nowhere else, and one that went does not come back."""
  own = s.agent.parent / ".furb/kits"; (s.there / "furb").mkdir()
  for to, below in (s.there, s.there), ("home:furb", s.there / "furb"):
    for name in "one", "two": (own / name / "skills").mkdir(parents=True); (own / name / "agent.py").write_text(name); (own / name / "skills/a.md").write_text("words")
    assert s.runs(to) == (0, ""); shutil.rmtree(own / "two"); assert s.runs(to) == (0, "")
    left = sorted(str(one.relative_to(below / "s1/.furb")) for one in (below / "s1/.furb").rglob("*") if one.is_file())
    assert left == ["kits/one/agent.py", "kits/one/skills/a.md"], f"of the kits the copy holds {left}"
    shutil.rmtree(own)

def over(s):
  """An end is no event of the kit in the agent that ends: its last copy had its work open, and a past that a person deleted stayed there for good."""
  (s.there / "furb").mkdir()
  for to, below in (s.there, s.there), ("home:furb", s.there / "furb"):
    for name in "judge", "reader":
      s.agent = s.agent.parent / name; (s.agent / "tmp").mkdir(parents=True)
      with contextlib.closing(sqlite3.connect(s.agent / "log")) as db: db.executescript("create table life(ended); insert into life values(0)")
      assert s.runs(to) == (0, "")
    with contextlib.closing(sqlite3.connect(s.agent / "log")) as db: db.execute("update life set ended = 1"); db.commit()
    shutil.rmtree(s.agent.with_name("judge")); s.agent.with_name("judge").write_text("")
    s.agent = s.agent.with_name("main"); assert s.runs(to) == (0, "")
    assert (below / "s1/judge").is_file(), "the past that a person deleted stays in the copy"
    with contextlib.closing(sqlite3.connect(below / "s1/reader/spares/0")) as db: assert db.execute("select ended from life").fetchone() == (1,), "in the copy an agent that ended still works"
    (s.agent.with_name("judge")).unlink(); shutil.rmtree(s.agent.with_name("reader")); shutil.rmtree(below / "s1")

def gone(s):
  """A disk that is not there is told once for all agents, never made as a folder, and told again once it is back."""
  away = s.at / "away"
  code, told = s.runs(away)
  assert code == 3 and "Is the disk connected?" in told, f"a disk that is gone gives {code, told}"
  assert not away.exists(), "it made a folder in the place of the disk"
  assert s.runs(away) == (3, ""), "the same fault is told twice"
  assert "The last try failed" in s.runs(away, "--say")[1], "/copies hides a fault"
  away.mkdir()
  assert s.runs(away) == (0, f"This session is copied to {away} again."), "nobody reads that it is copied again"
  assert "main 0 minutes old" in s.runs(away, "--say")[1], "/copies says no age"

def itself(s):
  """The folder of the sessions as the place of the copies: it would take the log away under the daemon."""
  before = (s.agent / "log").stat().st_ino
  code, told = s.runs(s.agent.parent.parent)
  assert code == 3 and "Take another one" in told and (s.agent / "log").stat().st_ino == before, f"a copy over the session itself gives {code, told}"

def itself_far(s):
  (s.there / "s1").mkdir(); (s.there / "s1/lock").write_text("")
  code, told = s.runs("home:.")
  assert code == 3 and "Take another one" in told and not (s.there / "s1/main").exists(), f"a copy over a session of another machine gives {code, told}"

def another(s):
  """Another place holds nothing yet, whatever stands at the one before."""
  assert s.runs(s.there) == (0, "")
  empty = s.at / "empty"; empty.mkdir()
  told = s.runs(empty, "--say")[1]
  assert "nothing yet" in told, f"/copies says of an empty disk: {told}"
  assert "main 0 minutes old" in s.runs(s.there, "--say")[1], "a look at another place takes away what is known of this one"

def refuses(s):
  code, told = s.runs("nowhere:furb")
  assert code == 3 and "Could not resolve hostname" in told, f"a machine that is gone gives {code, told}"
  code, told = s.runs("home:furb; touch bad")
  assert code == 3 and not (s.there / "bad").exists(), "a name of a folder ran as a command"

CASES = {
  folder: ("a copy of the file alone", "old.backup(to)", "to.close(); shutil.copyfile(source, new); to = sqlite3.connect(str(new))"),
  machine: ("what it lays beside is left there", "finally: shutil.rmtree(stage, ignore_errors=True)", "finally: pass"),
  opened: ("a mark that went stays in the copy", "if not (SESSION / name).exists()]", "if False]"),
  kits: ("a kit that went comes back", "{' '.join(gone)} .furb/kits &&", "{' '.join(gone)} && mkdir -p .furb/kits && cp -R .furb/kits/. {NEW}/ && rm -rf .furb/kits &&"),
  over: ("the end of an agent is not copied", "if over: yield", "if False: yield"),
  gone: ("each try tells the fault", "if why and why not in was:", "if why:"),
  itself: ("a copy goes over the session itself", 'if (folder / SESSION.name / "lock").exists():', "if False:"),
  itself_far: ("a copy goes over a session of another machine", "[ -e {SESSION.name}/lock ]", "false"),
  another: ("the time of another place counts", "one[2:] == [to] and ", ""),
  refuses: ("a folder there takes each sign", 'if re.search(r"[^\\w.@%+~/-]", path):', "if False:"),
}

def main():
  text, faults = (HERE / "copies.py").read_text(), []
  for case, (fault, old, new) in CASES.items():
    assert text.count(old) == 1, f"{old!r} stands {text.count(old)} times in copies.py"
    for planted in False, True:
      with tempfile.TemporaryDirectory() as at:
        s = Session(pathlib.Path(at).resolve(), text.replace(old, new) if planted else text)
        try: case(s); why = ""
        except AssertionError as x: why = str(x)
        finally: s.db.close()
      if bool(why) != planted: faults.append(f"{case.__name__}: " + (f"nobody sees that {fault}" if planted else why))
      elif planted: print(f"seen by {case.__name__}: {fault}: {why[:120]}")
  print("\n".join(faults) or f"{len(CASES)} cases and as many planted faults"); return bool(faults)

if __name__ == "__main__": sys.exit(main())

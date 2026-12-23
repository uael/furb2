"""room: does an agent begin with a past that leaves it room to work, at its start and after each compaction?

  uv run -q --no-project -p 3.14 python -B check/room.py [--hours N] [folder...]    more folders of furb. ~/.furb is always read, and nothing is written

It reads the first request of each agent and the first one after each time that it let go of a part, in the last 24 hours, by the tokens that Claude
counted. None may pass kits.compact.start as kit.toml gives it. For one that does it names the agent, when, and its heaviest parts by their letters.
The first request of a copy is left out, since it reads the past of its source on purpose. Other models are not read.
The control is planted at each run: a log of an agent that begins well, passes the bound after a compaction and holds it after the next one."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.room]
# when = "asked"
# ///
import argparse, collections, json, pathlib, sqlite3, sys, time, tomllib
import cached

BOUND = tomllib.loads((pathlib.Path(__file__).parents[1] / "kits/compact/kit.toml").read_text())["settings"]["start"]["default"]

def firsts(db, since):
  """Each first request since then: when it was asked, whether a compaction came before it, its tokens and its heaviest parts."""
  source, born = db.execute("select source, (select row from log where key = made) from life").fetchone()
  own = []
  for done, at, _, used in cached.replies(db):
    said, = db.execute("select said from entry where row = ?", (done,)).fetchone()
    if (row := int(json.loads(said)[1].removeprefix("reply"))) > (born or 0): own.append((row, at, used))  # by when it was asked, since a compaction can come before its end
  cuts = [row for row, in db.execute("select row from entry where kind = 'forget' and row > ? order by row", (born or 0,))]
  found = {next((one[0] for one in own if one[0] > cut), None): True for cut in cuts}
  if own and not source: found.setdefault(own[0][0], False)
  for row, at, used in own:
    if row not in found or at < since: continue
    said, = db.execute("select said from entry where row = ?", (row,)).fetchone()
    parts = collections.Counter()
    for name, text in json.loads(said)[4]: parts[name] += len(text)
    yield at, found[row], cached.size(used), parts.most_common(5)

def judged(name, those):
  """A fault for each of these requests that passes the bound."""
  return [f"{name} {'after a compaction' if cut else 'at its start'} on {time.strftime('%d %b %H:%M', time.localtime(at))}: {size:,} tokens, and {BOUND:,} is the most. The heaviest: {', '.join(f'{part} {letters:,} letters' for part, letters in parts)}" for at, cut, size, parts in those if size > BOUND]

def planted():
  """The log of an agent with a start, a compaction that leaves too much, and one that holds."""
  db = sqlite3.connect(":memory:")
  db.executescript("create table entry (row, at, kind, said); create table log (key, row); create table life (source, first, made); insert into log values ('made', 1); insert into life values (null, '', 'made')")
  row = 1
  for size in 1000, BOUND + 900, None, BOUND + 1, BOUND + 2, None, BOUND:
    row += 1
    if size is None: db.execute("insert into entry values (?, 50, 'forget', '[]')", (row,)); continue
    db.execute("insert into entry values (?, 50, 'reply', ?)", (row, json.dumps(["reply", "ask1", "opus", 0, [["skill big", "x" * 90], ["ask1", "x"]]])))
    db.execute("insert into entry values (?, 51, 'done', ?)", (row + .5, json.dumps(["done", f"reply{row}", ["pass", size, {"read": size - 2, "written": 1, "new": 1}], None], separators=(",", ":"))))
  return db

def main():
  told = argparse.ArgumentParser(); told.add_argument("--hours", type=float, default=24); told.add_argument("folder", nargs="*", type=pathlib.Path)
  given = told.parse_args(); control = [*firsts(planted(), 0)]
  if [size for _, _, size, _ in control] != [1000, BOUND + 1, BOUND] or len(got := judged("a", control)) != 1 or "after a compaction" not in got[0] or "skill big 90" not in got[0] or [*firsts(planted(), 60)]: sys.exit(f"FAULT the judge does not tell a start that is too large: {control}")
  faults, sizes, agents = [], [], 0
  for home in [pathlib.Path.home() / ".furb", *given.folder]:
    for place in sorted(home.glob("sessions/*")):
      for log in cached.logs(place):
        db = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10)
        try: those = [*firsts(db, time.time() - 3600 * given.hours)]
        except sqlite3.OperationalError: continue  # a log from before each agent had its own
        finally: db.close()
        agents += bool(those); sizes += [size for _, _, size, _ in those]; faults += judged(f"{log.parent.name} of {place.name}", those)
  if not sizes: faults.append(f"no agent of Claude began in the last {given.hours:g} hours, so nothing is proven")
  print(f"{len(sizes)} first requests of {agents} agents were read, the largest with {max(sizes, default=0):,} tokens, and the control is seen", *(f"FAULT {fault}" for fault in faults), sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())

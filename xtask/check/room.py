"""room: does an agent begin with a past that leaves it room to work, at its start and after each compaction?

  uv run -q --no-project -p 3.14 python -B xtask/check/room.py [--hours N] [folder...]    more folders of furb. ~/.furb is always read, and nothing is written
  ... xtask/check/room.py --grows [--hours N]    what filled the past of each agent, one reply after the other: each kind of turn with its tokens, then the largest ones. It judges nothing

It reads the first request of each agent and the first one after each time that it let go of a part, in the last 24 hours, by the tokens that Claude
counted. None may pass kits.compact.start as kit.toml gives it. For one that does it names the agent, when, and its heaviest parts by their letters.
The first request of a copy is left out, since it reads the past of its source on purpose. Other models are not read.
The control is planted at each run: a log of an agent that begins well, passes the bound after a compaction and holds it after the next one."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.room]
# when = "asked"
# ///
import argparse, collections, json, pathlib, re, sqlite3, sys, time, tomllib
import cached

BOUND = tomllib.loads((pathlib.Path(__file__).parents[2] / "kits/compact/kit.toml").read_text())["settings"]["start"]["default"]

def firsts(db, since):
  """Each first request since then: when it was asked, whether a compaction came before it, its tokens and its heaviest parts."""
  source, born = db.execute("select source, (select row from log where key = made) from life").fetchone()
  own = []
  for done, at, _, used in cached.replies(db, cached.before(db, since)):
    said, = db.execute("select said from entry where row = ?", (done,)).fetchone()
    if (row := int(json.loads(said)[1].removeprefix("reply"))) > (born or 0): own.append((row, at, used))  # by when it was asked, since a compaction can come before its end
  last, = db.execute("select row from entry where kind = 'reply' and row <= ? order by row desc limit 1", (cached.before(db, since),)).fetchone() or (0,)  # a compaction before it had its first request before the moment from which this looks
  found = {}
  for cut, said in db.execute("select row, said from entry where kind = 'forget' and row > ? order by row", (max(born or 0, last),)).fetchall():  # a first request that was stopped has no count, and the next one holds work already
    found[db.execute("select min(row) from entry where kind = 'reply' and row > ?", (cut,)).fetchone()[0]] = cut, json.loads(said)[2]
  if own and not source and last <= (born or 0): found.setdefault(own[0][0], (0, []))
  for row, at, used in own:
    if row not in found or at < since: continue
    said, = db.execute("select said from entry where row = ?", (row,)).fetchone()
    (cut, kept), (_, _, _, same, turns), parts, later = found[row], json.loads(said), collections.Counter(), 0
    stays = collections.Counter(kept[same:])
    for name, text in turns:
      if cut and name.startswith("from reply") and not stays[name]: later += len(text); continue  # a program that went on after the cut printed it, and nobody could weigh it then
      stays[name] -= stays[name] > 0; parts[name] += len(text)
    yield at, bool(cut), cached.size(used) - round(later / 2.2), parts.most_common(5)

def kinds(name, text):
  """What a turn holds, each part with its kind, what it is and its tokens. Prose has 3.1 letters a token, and code and output 2.2."""
  if name.startswith("reply"): yield "its own program", "", len(text) / 2.2; return
  if ".md" in name or re.match(r"(from )?skill|rules$|kit ", name): yield "a skill or a file for agents, or its change", name, len(text) / 3.1; return
  if not name.startswith("from "): yield "a message" if name[0] == "@" else f"end of {re.sub(r'\d+', '', name)}", name, len(text) / (3.1 if name[0] == "@" else 2.2); return
  marks = [(m.start(), m[1]) for m in re.finditer(r"^(\$ .*|[^\n]{1,200}?), \d+ of \d+ lines$", text, re.M)]
  if first := marks[0][0] if marks else len(text): yield "printed", name, first / 2.2
  for (at, what), end in zip(marks, [at for at, _ in marks[1:]] + [len(text)]): yield "a command" if what[0] == "$" else "a file", what, (end - at) / 2.2

def grows(db, since):
  """The parts that each reply since then read for the first time. One that begins its past anew, as after a compaction, counts for nothing."""
  for row, said in db.execute("select row, said from entry where kind = 'reply' and row > ? order by row", (cached.before(db, since),)):
    _, _, _, same, turns = json.loads(said)
    for name, text in turns if same else (): yield from ((row, *one) for one in kinds(name, text))

def judged(name, those):
  """A fault for each of these requests that passes the bound."""
  return [f"{name} {'after a compaction' if cut else 'at its start'} on {time.strftime('%d %b %H:%M', time.localtime(at))}: {size:,} tokens, and {BOUND:,} is the most. The heaviest: {', '.join(f'{part} {letters:,} letters' for part, letters in parts)}" for at, cut, size, parts in those if size > BOUND]

def planted():
  """The log of an agent, at times far above its rows as in a real one, with a start, a compaction that leaves too much, one that holds, one after which an older program printed, and one whose first request was stopped."""
  db = sqlite3.connect(":memory:")
  db.executescript("create table entry (row, at, kind, said, key); create table log (key, row); create table life (source, first, made); insert into log values ('made', 1); insert into life values (null, '', 'made')")
  row = 1
  for size in 1000, BOUND + 900, ["from reply2"], BOUND + 1, BOUND + 2, [], BOUND, [], BOUND + 2000, [], None, BOUND + 3:
    row += 1; last = "from reply2" if size in (BOUND + 1, BOUND + 2000) else "ask1"
    if isinstance(size, list): db.execute("insert into entry values (?, 1000050, 'forget', ?, null)", (row, json.dumps(["forget", None, size, ""]))); continue
    db.execute("insert into entry values (?, 1000050, 'reply', ?, null)", (row, json.dumps(["reply", "ask1", "opus", 0, [["skill big", "x" * 90], [last, "x" * 4400]]])))
    if size is None: continue
    db.execute("insert into entry values (?, 1000051, 'done', ?, ?)", (row + .5, json.dumps(["done", f"reply{row}", ["pass", size, {"read": size - 2, "written": 1, "new": 1}], None], separators=(",", ":")), f"done reply{row}"))
  return db

def main():
  told = argparse.ArgumentParser(); told.add_argument("--hours", type=float, default=24); told.add_argument("--grows", action="store_true"); told.add_argument("folder", nargs="*", type=pathlib.Path)
  given = told.parse_args(); control = [*firsts(planted(), 1_000_000)]
  if [size for _, _, size, _ in control] != [1000, BOUND + 1, BOUND, BOUND] or len(got := judged("a", control)) != 1 or "after a compaction" not in got[0] or "skill big 90" not in got[0] or [*firsts(planted(), 1_000_060)]: sys.exit(f"FAULT the judge does not tell a start that is too large: {control}")
  faults, sizes, agents, read = [], [], 0, []
  for home in [pathlib.Path.home() / ".furb", *given.folder]:
    for place in sorted(home.glob("sessions/*")):
      for log in cached.logs(place):
        if max(one.stat().st_mtime for one in (log, log.with_name(log.name + "-wal")) if one.exists()) < time.time() - 3600 * given.hours: continue  # nothing was written since: hundreds of these held a look at two hours for over 300 s
        db = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10)
        try:
          if given.grows: read += [(log.parent.name, *one) for one in grows(db, time.time() - 3600 * given.hours)]
          those = [] if given.grows else [*firsts(db, time.time() - 3600 * given.hours)]
        except sqlite3.OperationalError: continue  # a log from before each agent had its own
        finally: db.close()
        agents += bool(those); sizes += [size for _, _, size, _ in those]; faults += judged(f"{log.parent.name} of {place.name}", those)
  if given.grows:
    of, whole = collections.defaultdict(collections.Counter), sum(tokens for *_, tokens in read)
    for who, _, kind, _, tokens in read: of["all"][kind] += tokens; of[who][kind] += tokens
    for who, those in sorted(of.items(), key=lambda one: -one[1].total())[:15]: print(f"{who}: {those.total():,.0f} tokens. {', '.join(f'{kind} {tokens / those.total():.0%}' for kind, tokens in those.most_common(5))}")
    large = sorted((one for one in read if one[4] > 4000), key=lambda one: -one[4])
    print(f"{len(large)} parts of more than 4,000 tokens are {sum(one[4] for one in large) / max(whole, 1):.0%} of all, the largest:", *(f"  {tokens:,.0f} {who} before reply{row}: {kind} {what[:100]}" for who, row, kind, what, tokens in large[:15]), sep="\n")
    return False
  if not sizes: faults.append(f"no agent of Claude began in the last {given.hours:g} hours, so nothing is proven")
  print(f"{len(sizes)} first requests of {agents} agents were read, the largest with {max(sizes, default=0):,} tokens, and the control is seen", *(f"FAULT {fault}" for fault in faults), sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())

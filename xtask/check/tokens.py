"""tokens: where the dollars of the replies of Claude go today, in the sessions that people and agents really had.

  python3 xtask/check/tokens.py [days]    1 is today since midnight, which is what stands without it

It reads the log of each agent below ~/.furb and writes nothing. It builds the past of each reply again from the log, so it tells what the reply paid
for: what it read from the cache, what was new, what was paid again since the cache had lost it, and what it wrote. What was read and what was new is
shared among the parts of the past by their length, so a share of a kind of text is close and not exact. A model with no price here is counted alone.
The control is planted at each run: a log of six replies whose dollars are known, with a compaction, a reply that found nothing new and a past that
the cache had lost, and a rest that one reply kept warm."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.tokens]
# when = "asked"
# ///
import collections, concurrent.futures, json, pathlib, re, sqlite3, sys, tempfile, time
from cached import account, logs, size

PRICES = {"opus": (4, 5, .2, 20), "sonnet": (2, 2.5, .1, 10), "haiku": (.1, .125, .01, .5), "fable": (8, 10, .2, 40)}  # dollars for a million tokens: new, written, read, output. https://platform.claude.com/docs/en/build-with-claude/prompt-caching, 24 December 2026
KINDS = {r"^@": "words of people", r"^reply\d": "own programs", r"^from ": "what programs print", r"^ask\d": "asks and answers", r"^kit ": "texts of kits", r"^skills$": "list of skills",
  r"^skill ": "skills", r"AGENTS|CLAUDE|^rules$": "rules", r"^(names|team|turn|past|wishes)$": "names, team, wishes, summary and turn"}

WARM = "replies that only kept the cache warm while an agent was at rest"  # by the setting `keep` of kits/claude. They say nothing, and to drop them costs what they spare

def kind(name): return next((what for how, what in KINDS.items() if re.search(how, name)), "the rest")

def agent(log, since):
  """The sums of one agent: dollars by use, by kind of text and by cause of a loss, and counts."""
  sums = {name: collections.Counter() for name in ("use", "text", "lost", "count")}
  db = sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=20)
  try:
    born = db.execute("select row from log where key = (select made from life)").fetchone()[0]
    said = (db.execute("select said from system").fetchone() or ["[]"])[0]
    engine = sum(len(text) for _, text in json.loads(said)) if said[:1] == "[" else len(said)
    ends = {int(key.removeprefix("done reply")): json.loads(said)[2] for key, said in db.execute("select key, said from entry where kind = 'done' and key glob 'done reply*' and at >= ?", (since - 86400,))}  # those of the day before too, for the reply before the first one
    past, before, programs, paid, kept, rests = [], None, {}, {}, set(), None  # rests: when the last ask of a rest was made that did more than keep the cache warm
    for row, at, said in db.execute("select row, at, said from entry where kind = 'reply' order by row"):
      _, _, model, same, turns, *_ = json.loads(said)
      new, old = [(name, len(text)) for name, text in turns], sum(n for _, n in past)
      programs |= {name: text for name, text in turns if re.match(r"reply\d+$", name)}
      cut, past = same < len(past), past[:same] + new
      used = next((part for part in ends.get(row) or [] if isinstance(part, dict) and "read" in part), None)
      if row < born or not used or not size(used): continue
      last, before = before, (at, model, used)
      if at < since: continue
      price = next((one for name, one in PRICES.items() if model.startswith((name, "claude/" + name))), None)
      if not price: sums["count"]["replies of a model with no price here"] += 1; continue
      fresh, write, read, out = (one / 1e6 for one in price)
      whole, came = engine + sum(n for _, n in past), used["written"] * write + used["new"] * fresh
      missed = min(size(last[2]), size(used)) - used["read"] if last else size(used) - used["read"]
      cut = cut and engine + sum(n for _, n in past) < .8 * (engine + old)
      why = "a first request" if not last else "a compaction" if cut else "another model" if last[1] != model else "a rest past the life of the cache" if at - last[0] > last[2].get("keeps", 300) else "another account" if account(last[2]) != account(used) else "a past that changed"
      again = min(missed, used["written"] + used["new"]) * (write - read) if missed > .02 * size(last[2] if last else used) else 0
      if again: sums["lost"][why] += again; sums["count"][why] += 1
      for name, usd in {"read from the cache": used["read"] * read, "new": came - again, "paid again": again, "written by the model": used["out"] * out}.items(): sums["use"][name] += usd
      parts = [("engine and instructions", engine), *((kind(name), n) for name, n in past)]
      for name, n in parts: sums["text"][name] += used["read"] * read * n / whole
      for name, n in parts if again else [(kind(name), n) for name, n in new]: sums["text"][name] += came * n / (whole if again else sum(n for _, n in new) or 1)
      sums["count"]["replies"] += 1; sums["count"]["tokens read"] += size(used)
      if cut: sums["count"]["tokens after a compaction"] += size(used)
      paid[f"reply{row}"] = used["read"] * read + came + used["out"] * out
      if any(name == "keep" for name, _ in new) and all(re.match(r"(reply\d+|turn|keep)$", name) for name, _ in new): kept.add(f"reply{row}"); sums["count"][WARM] += 1; sums["use"][f"of all these, by {WARM}"] += paid[f"reply{row}"]
      else:
        if rests and at - rests > 300 and used["read"] > .8 * size(last[2]): sums["count"]["rests that came back to a warm cache"] += 1; sums["count"]["cents spared"] += round(100 * used["read"] * (write - read))  # 300 s is how long Claude keeps it after one ask
        rests = at
      if all(re.match(r"(reply\d+|turn)$", name) for name, _ in new): sums["count"]["replies that found nothing new"] += 1; sums["use"]["of all these, by replies that found nothing new"] += paid[f"reply{row}"]
    for name, usd in paid.items():
      if name not in kept and programs.get(name, "?").strip() in ("", "pass"): sums["count"]["replies that did nothing"] += 1; sums["use"]["of all these, by replies that did nothing"] += usd
  except (sqlite3.OperationalError, TypeError): sums["count"]["logs of an older furb"] += 1
  finally: db.close()
  return sums

def total(those):
  those = [*those]
  return {name: sum((one[name] for one in those), collections.Counter()) for name in ("use", "text", "lost", "count")}

def told(sums):
  """The lines that a person reads."""
  usd, count = sum(n for name, n in sums["use"].items() if not name.startswith("of all")), sums["count"]
  if not count["replies"]: return ["no reply of Claude stands here"]
  lines = [f"{count['replies']:,} replies of Claude for ${usd:,.2f} at list price, each with {count['tokens read'] // count['replies']:,} tokens to read. {count['replies of a model with no price here']:,} more have no price here."]
  for head, name in ("What it went to", "use"), ("Which texts it paid for, without what the model wrote", "text"), ("Why something was paid again", "lost"):
    lines += [head + ":", *(f"  ${n:9,.2f}  {n / usd:5.1%}  {what}" + f", {count[what]:,} times" * (name == "lost") for what, n in sums[name].most_common())]
  if count["a compaction"]: lines.append(f"An agent begins again with {count['tokens after a compaction'] // count['a compaction']:,} tokens after a compaction, of which there were {count['a compaction']:,}.")
  if count[WARM]: lines.append(f"{count[WARM]:,} {WARM}, for ${sums['use'][f'of all these, by {WARM}']:,.2f}. {count['rests that came back to a warm cache']:,} rests of over 5 minutes came back to it and wrote nothing anew, which spared ${count['cents spared'] / 100:,.2f}.")
  return [*lines, f"{count['replies that found nothing new']:,} replies found nothing new, and {count['replies that did nothing']:,} did nothing."]

def planted():
  """What a log of six replies gives, whose dollars are known."""
  with tempfile.TemporaryDirectory() as folder:
    log = pathlib.Path(folder, "log"); db = sqlite3.connect(log)
    db.executescript("".join((pathlib.Path(__file__).parents[2] / "crates/furb-log/src" / name).read_text() for name in ("tables.sql", "entry.sql")))
    put = lambda row, at, kind, key, said: db.execute("insert into log(row, cause, at, kind, key, said) values(?, 0, ?, ?, ?, ?)", (row, at, kind, key, json.dumps(said)))
    db.execute("insert into life(base, chance, made, first) values('', 0, 'born', '')"); put(1, 0, "created", "born", ["created"])
    used = lambda read, written, out: ["", "", {"read": read, "written": written, "new": 0, "out": out, "keeps": 300}]
    for row, at, same, turns, spent in (2, 10, 0, [["skill rust", "a" * 100]], used(0, 10**6, 0)), (4, 20, 1, [["reply2", "pass"], ["turn", "go"]], used(10**6, 0, 0)), (6, 900, 3, [["@ada", "b" * 100]], used(0, 10**6, 10**6)), (8, 910, 0, [["past", "c"]], used(0, 10**5, 0)), (10, 1150, 1, [["reply8", "x = 1"], ["keep", ""]], used(10**5, 0, 0)), (12, 1390, 2, [["reply10", ""], ["@ada", "d"]], used(10**5, 0, 0)):
      put(row, at, "reply", f"reply {row}", ["reply", "ask1", "opus/high", same, turns]); put(row + 1, at + 1, "done", f"done reply{row}", ["done", f"reply{row}", spent, None])
    db.commit(); db.close()
    return agent(log, 5)

def main():
  sums = total(planted() for _ in range(1))
  got = {name: round(usd, 2) for name, usd in sums["use"].items() if not name.startswith("of all")}
  if round(sum(got.values()), 2) != 30.74 or got["written by the model"] != 20 or got["read from the cache"] != .24 or {*sums["lost"]} != {"a first request", "a rest past the life of the cache", "a compaction"} or sums["count"]["replies that found nothing new"] != 1 or sums["count"]["replies that did nothing"] != 1 or sums["count"][WARM] != 1 or sums["count"]["cents spared"] != 48: sys.exit(f"FAULT the planted log gives {sums}")
  days = float(sys.argv[1]) if len(sys.argv) > 1 else 1
  since = time.mktime((*time.localtime()[:3], 0, 0, 0, 0, 0, -1)) - (days - 1) * 86400
  those = [log for place in sorted((pathlib.Path.home() / ".furb/sessions").glob("*")) for log in logs(place) if max(one.stat().st_mtime for one in (log, log.with_name("log-wal")) if one.exists()) >= since]
  with concurrent.futures.ProcessPoolExecutor(12) as pool: sums = total(pool.map(agent, sorted(those, key=lambda log: -log.stat().st_size), [since] * len(those)))
  print(*told(sums), f"{len(those)} logs were read, {sums['count']['logs of an older furb']} of them from an older furb and left out, and the control is seen: the dollars of a planted log", sep="\n")

if __name__ == "__main__": main()

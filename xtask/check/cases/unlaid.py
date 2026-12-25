def unlaid(s):
  """A start opened the sandbox of each agent whose first reply was not laid yet: 40 of them held 1.1 GB, and 315 were ended for their memory before they said a word."""
  import shutil, sqlite3
  s.gives("/config memory 3 place=session")  # as in places.py
  kids, most, cut = [f"kid{n}" for n in range(30)], [], {}
  s.answer(s.ask("begin", """await asyncio.gather(*[call("talk", f"kid{n}", {"begin": {"model": "", "given": {}}}) for n in range(30)])
answer(30)"""), most=60)
  s.send(*[{"key": f"to {kid}", "to": kid, "ask": "x", "answer_type": "str"} for kid in kids])
  first = "select min(row) from log where kind = 'reply'"
  s.until("a reply of each", 120, lambda: all(s.rows(first, kid)[0][0] for kid in kids))
  s.end()
  for kid in kids:  # as a kill leaves it right after the step that asked the model
    [(row,)] = s.rows(first, kid); cut[kid] = row
    step = s.rows(f"select row, kind from log where row >= {row} and cause = (select cause from log where row = {row}) order by row", kid)  # a kit can keep the files beside the reply
    db = sqlite3.connect(s.place / kid / "log")
    # What was still open then ended later: without it the agent waits for what nothing brings, as on a quick machine that asked the model sooner.
    left = [(name, n) for name, in db.execute("select substr(key, 6) from log where key glob 'done *' and row > ?", (step[-1][0],)) if (n := int(name.lstrip("abcdefghijklmnopqrstuvwxyz_") or 0)) and n < row]
    with db:
      db.execute("delete from log where row > ?", (step[-1][0],)); db.execute("delete from system"); db.execute("delete from call"); db.executemany("insert into call(name, row) values(?, ?)", [*left, *((f"{kind}{n}", n) for n, kind in step)])
    db.close(); (s.place / kid / "pages").unlink(missing_ok=True); shutil.rmtree(s.place / kid / "jobs", ignore_errors=True)
  s.begin_again()
  def replied():
    held = int(os.popen(f"ps -o rss= -p {s.daemon.pid}").read()) >> 10
    ended = [bool(s.rows(f"select 1 from log where key = 'done reply{row}'", kid)) for kid, row in cut.items()]
    if not any(ended) or not most: most.append(held)  # who hears its reply opens its sandbox, and that is right
    return all(ended)
  s.until("the end of each reply", 120, replied)
  law(max(most) < 420, "30 agents with a reply that was not laid take", max(most), "MB")
  law(s.answer(s.ask("a", "answer(6 * 7)", to="kid29"), "kid29") == 42, "one that waited for its place does not answer")

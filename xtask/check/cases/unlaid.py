def unlaid(s):
  """A start opened the sandbox of each agent whose first reply was not laid yet: 40 of them held 1.1 GB, and 315 were ended for their memory before they said a word."""
  import shutil, sqlite3
  kids, most, cut = [f"kid{n}" for n in range(30)], [], {}
  s.answer(s.ask("begin", """await asyncio.gather(*[call("talk", f"kid{n}", {"begin": {"model": "", "given": {}}}) for n in range(30)])
answer(30)"""), most=60)
  s.send(*[{"key": f"to {kid}", "to": kid, "ask": "x", "answer_type": "str"} for kid in kids])
  first = "select min(row) from log as reply where kind = 'reply' and not exists (select 1 from log where cause = reply.cause and row > reply.row)"
  s.until("a reply of each", 120, lambda: all(s.rows(first, kid)[0][0] for kid in kids))
  s.end()
  for kid in kids:  # as a kill leaves it right after the step that asked the model
    [(row,)] = s.rows(first, kid); cut[kid] = row
    db = sqlite3.connect(s.place / kid / "log")
    with db:
      db.execute("delete from log where row > ?", (row,)); db.execute("delete from system"); db.execute("delete from call"); db.execute("insert into call(name, row) values(?, ?)", (f"reply{row}", row))
    db.close(); (s.place / kid / "pages").unlink(missing_ok=True); shutil.rmtree(s.place / kid / "jobs", ignore_errors=True)
  s.begin_again()
  def replied():
    most.append(int(os.popen(f"ps -o rss= -p {s.daemon.pid}").read()) >> 10)
    return all(s.rows(f"select 1 from log where key = 'done reply{row}'", kid) for kid, row in cut.items())
  s.until("the end of each reply", 120, replied)
  law(max(most) < 420, "30 agents with a reply that was not laid take", max(most), "MB")
  law(s.answer(s.ask("a", "answer(6 * 7)", to="kid29"), "kid29") == 42, "one that waited for its place does not answer")

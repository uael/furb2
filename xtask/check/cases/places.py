def places(s):
  """Each agent that began got a sandbox at once, so where agents begin agents the daemon held 1.5 GB after two minutes."""
  s.gives("/config memory 3 place=session")  # of a machine with 36 GB some 270 MB for the open ones
  kids, most = [f"kid{n}" for n in range(30)], []
  def began():
    most.append(int(os.popen(f"ps -o rss= -p {s.daemon.pid}").read()) >> 10)
    return all((s.place / kid / "log").exists() and s.rows("select 1 from entry where kind = 'created'", kid) for kid in kids)
  s.ask("begin", """await asyncio.gather(*[call("talk", f"kid{n}", {"begin": {"model": "", "given": {}}}) for n in range(30)])
answer(30)""")
  s.until("each of them began", 120, began)
  law(max(most) < 600, "30 agents that began take", max(most), "MB")
  law(s.answer(s.ask("a", "answer(6 * 7)", to="kid29"), "kid29") == 42, "one that waited for its place does not answer")

def undying(s):
  """An agent that was deleted while the end of its command was on the way to it stood there until the next start."""
  def met(n):
    """Whether it was deleted while the end of one command was in the step that ran, and that of another one waited behind it."""
    kid, ended = f"kid{n}", lambda call: (s.place / f"{kid}/jobs/{call}/end").exists()
    s.send({"key": kid, "to": kid, "begin": {"model": "", "given": {}}}); s.until(f"creation of {kid}", 40, lambda: s.created(kid) and s.quiet())
    s.ask(f"work{n}", f"one, two = [bash(f'until [ -e {kid}{{at}} ]; do sleep 0.02; done') for at in 'ab']\nawait one\nsum(i * i for i in range(4_000_000))\nawait two", to=kid)
    calls = s.until("both commands", 20, lambda: (rows := s.rows(f"select 'bash' || row from entry where kind = 'bash' and said like '%until [ -e {kid}%' order by row", kid))[1:] and [call for call, in rows])
    for at, call in zip("ab", calls):
      (s.work / f"{kid}{at}").touch(); s.until(f"end of {call}", 20, lambda: ended(call))
    time.sleep(0.1 * (n + 1))  # the daemon hears the second end while the first one is still computed with, which lasts longer in each try
    heard = [said[1] for said in s.said("done", kid, calls=False) if said[1] in calls]
    s.send({"key": f"end{n}", "to": kid, "end": "delete"})
    s.until(f"end of the folder of {kid}", 20, lambda: not (s.place / kid).is_dir())
    return not heard
  law(any(met(n) for n in range(5)), "each step was over before its agent was deleted, so this shows nothing")

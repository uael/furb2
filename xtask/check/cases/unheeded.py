def unheeded(s):
  """Who gave a command to an agent that was deleted while it computed that one heard nothing until the daemon began again."""
  import concurrent.futures
  def met(n):
    """Whether it was deleted while the step of the command ran."""
    kid = f"kid{n}"
    s.send({"key": kid, "to": kid, "begin": {"model": "", "given": {}}}); s.until(f"creation of {kid}", 40, lambda: s.created(kid) and s.quiet())
    with concurrent.futures.ThreadPoolExecutor() as pool:
      run = pool.submit(s.send, {"key": f"run{n}", "to": kid, "command": "/run sum(i * i for i in range(4_000_000))"}, most=30)
      s.send({"key": f"turn{n}", "to": "main", "stop": "none"})  # once main took a step, that of the command had begun
      s.send({"key": f"end{n}", "to": kid, "end": "delete"})
      [got] = run.result()
    s.until(f"end of the folder of {kid}", 20, lambda: not (s.place / kid).is_dir())
    return "refused" in got
  law(any([met(n) for n in range(3)]), "each step was over before its agent was deleted, so this shows nothing")

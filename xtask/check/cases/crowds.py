def crowds(s):
  """A session keeps some files open for each of its agents, and at the usual bound of the system the 60th one ended the whole daemon."""
  import resource
  soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
  resource.setrlimit(resource.RLIMIT_NOFILE, (100, hard))
  try: s.again()
  finally: resource.setrlimit(resource.RLIMIT_NOFILE, (soft, hard))
  names = [f"kid{n}" for n in range(40)]
  s.send(*[{"key": name, "to": name, "begin": {"model": "", "given": {}}} for name in names], most=120)
  law(not (gone := {*names} - {*s.agents()}), len(gone), "of 40 agents did not begin with a bound of 100 open files:", s.told())
  law(s.answer(s.ask("a", "answer(1)"), most=60) == 1, "with 40 agents main does not answer")
  # One that cannot begin is refused, and nothing of it comes at the next start.
  shut = s.place / "shut"; shut.mkdir(); shut.chmod(0o500)
  [got] = s.send({"key": "shut", "to": "shut", "begin": {"model": "", "given": {}}})
  law("no agent could begin" in str(got), "who asks for one that cannot begin hears", got, s.told()); shut.chmod(0o700)
  law(s.answer(s.ask("b", "answer(2)"), most=60) == 2, "after one that could not begin main does not answer")
  s.again(); law(not s.stands("shut"), "one that could not begin stands at the next start")

def afterlife(s):
  """What an agent still computed when it was ended came into the life that a word of a person opened right after it, so at the next start it stood still."""
  import concurrent.futures
  def met(n):
    """Whether it was ended while a step of it ran."""
    kid = f"kid{n}"
    s.send({"key": kid, "to": kid, "begin": {"model": "", "given": {}}}); s.until(f"creation of {kid}", 40, lambda: s.created(kid) and s.quiet())
    with concurrent.futures.ThreadPoolExecutor() as pool:
      run = pool.submit(s.send, {"key": f"run{n}", "to": kid, "command": "/run sum(i * i for i in range(4_000_000))"})
      s.send({"key": f"turn{n}", "to": "main", "stop": "none"})  # once main took a step, that of the command had begun
      [end, word] = [s.send(line)[0] for line in ({"key": f"end{n}", "to": kid, "end": "keep"}, {"key": f"word{n}", "to": kid, "say": "are you there"})]
      [got] = run.result()
    law("kept" in end and "kept" in word, "the end and the word after it give", end, word)
    law(s.answer(s.ask(f"one{n}", "answer(1)", to=kid), kid) == 1, "it does not answer")
    return "refused" in got
  law(any([met(n) for n in range(3)]), "each step was over before its agent ended, or it went into the next life")
  s.rest(); s.again()
  for n in range(3): law(s.answer(s.ask(f"two{n}", "answer(2)", to=f"kid{n}"), f"kid{n}", most=40) == 2, f"after a start kid{n} does not answer")

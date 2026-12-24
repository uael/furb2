def misnamed(s):
  """An agent that gave None or a number to bash read a sentence on line 1 column 82 of a JSON that it never saw, and not which argument was wrong."""
  why = lambda key, code: s.answer(s.ask(key, f"try: got = str(await {code})\nexcept Refused as why: got = str(why)\nanswer(got)"))
  for key, code, says in [("a", "bash('true', stdin=None)", "stdin of bash: "), ("b", "bash('true', timeout='10')", "timeout of bash: "), ("c", "bash(['ls'])", "command of bash: "), ("d", "bash('true', stdin=7)", "stdin of bash: ")]:
    got = why(key, code)
    law(got.startswith(says) and "expected" in got and "column" not in got, code, "reads as", got)

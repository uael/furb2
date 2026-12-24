def cased(s):
  """Two agents whose names differ in the case of a letter shared one folder on a disk that ignores it, so one got the output of the other."""
  got = s.answer(s.ask("a", """got = []
for n in ('Review', 'review'): got.append(await ask(str, 'x', await start_agent(n), first_programs=[f"answer((await bash('echo {n}')).strip())"]))
answer(got)"""), most=30)
  law(got == ["Review", "review"], "the two agents give", got)

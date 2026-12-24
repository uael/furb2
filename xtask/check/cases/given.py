def given(s):
  """One agent gives another one a function and a value of its own, before anybody asks it or with an ask. They come as they are, and nothing else of the giver does."""
  hands = "import inspect\nasync def twice(command):\n  got = await bash(command)\n  return got.strip() * 2\nrows, secret = {'red': [1, 2], 'blue': None}, 'walrus'\n"
  uses = "answer(await twice('echo ab') + str(rows) + str('secret' in globals()))"
  hands = hands.replace("* 2", "* 3") + "exec(inspect.getsource(twice).replace('* 3', '* 2'))\n"  # one that it changed by its words is given as well
  id = s.ask("a", hands + f"kid = await start_agent('kid', first_programs=[inspect.getsource(twice), f'rows = {{rows!r}}'])\nanswer([await ask(str, 'count', kid, [{uses!r}]), await ask(str, 'more', kid, [f'rows = {{len(rows)}}', {uses!r}])])")
  law((got := s.answer(id, most=60)) == ["abab{'red': [1, 2], 'blue': None}False", "abab2False"], "a function or a value came to the other agent as", got)

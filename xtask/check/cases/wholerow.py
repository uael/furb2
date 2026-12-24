def wholerow(s):
  """An answer that was a dict or a list stood cut in the turn of who asked, and the address that it gave for the whole held one word of it."""
  long = "[('w' * 30000), ('v' * 31000)]"
  for n, (kind, value) in enumerate((("dict", "{'ok': True, 'why': 'w' * 50000}"), ("list", long), ("str", "'w' * 50000"))):
    form = {"dict": '{"ok": bool, "why": str}', "list": "list[str]", "str": "str"}[kind]
    got = s.answer(s.ask(f"ask{n}", f"""got = await ask({form}, "go", "", ["answer({value})"])
answer(got == {value})"""))
    law(got is True, f"the {kind} came as", got)
    row = max(row for [row] in s.rows("select row from entry where kind = 'done' and said like '[\"done\",\"ask%' and length(said) > 40000"))
    whole = s.answer(s.ask(f"read{n}", f'answer(str(await read("agent://main/{row}")))'))
    law((whole if kind == "str" else whole[:1] in "[{" and json.loads(whole)) == eval(value), f"a {kind} at its row is not whole, but", whole[:80])
